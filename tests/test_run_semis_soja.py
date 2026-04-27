import subprocess
from pathlib import Path

import pytest

import run_semis_soja as rss


def _minimal_workspace(tmp_path: Path) -> Path:
    (tmp_path / "Soja_tec.xml").write_text(
        """<?xml version='1.0'?>
<root>
  <param nom="iplt0">1</param>
  <param nom="irecbutoir">365</param>
  <param nom="datedeb_irrigauto">1</param>
  <param nom="datefin_irrigauto">365</param>
  <colonne nom="jultrav">1</colonne>
</root>
""",
        encoding="utf-8",
    )
    (tmp_path / "usms.xml").write_text(
        """<?xml version='1.0'?>
<root><datedebut>1</datedebut><datefin>365</datefin></root>
""",
        encoding="utf-8",
    )
    return tmp_path


def test_parse_bilan_keeps_last_soja_record(tmp_path: Path):
    report = tmp_path / "mod_rapport.sti"
    report.write_text(
        "\n".join(
            [
                "P_usm;masec(n);mafruit",
                "other;1;2",
                "P_usm;masec(n);mafruit",
                "soja                                    ;10.5;3.2",
            ]
        ),
        encoding="utf-8",
    )

    parsed = rss.parse_bilan(report)

    assert parsed["aerial_biomass_0pct_t_ha"] == 10.5
    assert parsed["grain_yield_0pct_t_ha"] == 3.2


def test_run_one_sim_removes_stale_daily_output(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    workspace = _minimal_workspace(tmp_path)
    stale_daily = workspace / "mod_ssoja.sti"
    stale_daily.write_text("jul;swfac\n100;0.1\n", encoding="utf-8")

    def fake_run_stics(ws: Path) -> subprocess.CompletedProcess[str]:
        assert not stale_daily.exists()
        (ws / "mod_rapport.sti").write_text(
            "P_usm;masec(n);mafruit\nsoja;10.5;3.2\n", encoding="utf-8"
        )
        (ws / "mod_bsoja.sti").write_text(
            "crop harvest        99    24-aug-2006        0.     1448.       0.0\n",
            encoding="utf-8",
        )
        return subprocess.CompletedProcess(args=["java"], returncode=0, stdout="", stderr="")

    monkeypatch.setattr(rss, "run_stics", fake_run_stics)

    row = rss.run_one_sim(workspace, 2006, 74)

    assert row["status"] == "ok"
    assert row["grain_yield_0pct_t_ha"] == 3.2
    assert row["swfac_after_floraison"] is None


def test_run_one_sim_marks_missing_required_values_as_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    workspace = _minimal_workspace(tmp_path)

    def fake_run_stics(ws: Path) -> subprocess.CompletedProcess[str]:
        (ws / "mod_rapport.sti").write_text(
            "P_usm;masec(n);mafruit\nsoja;10.5;\n", encoding="utf-8"
        )
        return subprocess.CompletedProcess(args=["java"], returncode=0, stdout="", stderr="")

    monkeypatch.setattr(rss, "run_stics", fake_run_stics)

    row = rss.run_one_sim(workspace, 2006, 74)

    assert row["status"] == "error"


def test_run_stics_uses_configurable_javastics_dir_and_absolute_workspace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    javastics_dir = tmp_path / "JavaSTICS-10.5.0-STICS-10.5.0"
    javastics_dir.mkdir()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    calls = []

    def fake_run(*args, **kwargs) -> subprocess.CompletedProcess[str]:
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args=args[0], returncode=0, stdout="", stderr="")

    monkeypatch.setenv(rss.JAVASTICS_DIR_ENV, str(javastics_dir))
    monkeypatch.setenv(rss.JAVA_BIN_ENV, "java-test")
    monkeypatch.setattr(rss.subprocess, "run", fake_run)

    result = rss.run_stics(workspace)

    assert result.returncode == 0
    args, kwargs = calls[0]
    assert args[0] == [
        "java-test",
        "-jar",
        "JavaSticsCmd.exe",
        "--run",
        str(workspace.resolve()),
        rss.USM_NAME,
    ]
    assert kwargs["cwd"] == javastics_dir.resolve()
    assert kwargs["check"] is False
