#!/usr/bin/env python3
"""
Automatisation STICS - Variation de la date de semis (soja).

Fournit `run_one_sim(workspace, year, iplt0)` comme unité de simulation
parallélisable. Le mode CLI (séquentiel sur un seul workspace) reste
disponible pour compatibilité.
"""

import argparse
import csv
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path

# --- Chemins ---
STICS_PY_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JAVASTICS_DIR = STICS_PY_ROOT.parent / "JavaSTICS-10.5.0-STICS-10.5.0"
JAVASTICS_DIR = DEFAULT_JAVASTICS_DIR
JAVASTICS_DIR_ENV = "STICS_JAVASTICS_DIR"
JAVA_BIN_ENV = "STICS_JAVA_BIN"
DEFAULT_WORKSPACE = STICS_PY_ROOT / "soja_test"
USM_NAME = "soja"

# --- Plage de dates de semis ---
JOUR_DEBUT = 20
JOUR_FIN = 181
WARMUP_JOURS = 10
DATEFIN = 365

REQUIRED_OK_KEYS = (
    "grain_yield_0pct_t_ha",
    "aerial_biomass_0pct_t_ha",
    "date_harvest",
)


# --- Variables à parser depuis le fichier bilan ---
def _stage_pattern(prefix: str) -> str:
    return prefix + r"\s+(?:-?\d+\s+)?(\d{1,2}-[a-z]{3}-\d{4})\s+[-\d.]+\s+([-\d.]+)"


_STAGES = {
    "sowing": "sowing",
    "ger": "ger calculated",
    "lev": "lev calculated",
    "amf": "amf calculated",
    "lax": "lax calculated",
    "lan": "lan calculated",
    "flo": "flo calculated",
    "drp": "drp calculated",
    "debdes": "debdes calculated",
    "mat": "mat calculated",
    "harvest": "crop harvest",
}

# Section 3 + section 4 scalaires (tous en float)
PATTERNS_FLOAT = {
    # Section 3
    "aerial_biomass_0pct_t_ha": r"Aerial biomass at harvest \(0% water\)\s*=\s*([\d.]+)",
    "grain_yield_0pct_t_ha": r"Grain or fruit Yield\s+\(0% water\)\s*=\s*([\d.]+)",
    "grain_yield_Xpct_t_ha": r"Grain or fruit Yield\s+\(\d+\.% water\)\s*=\s*([\d.]+)",
    "senescent_biomass_t_ha": r"Senescent aerial biomass \(0% water\)\s*=\s*([\d.]+)",
    "nb_grains_m2": r"Number of grains or fruits\s*=\s*([\d.]+)",
    "plant_density_m2": r"Plant density\s*=\s*([\d.]+)",
    "grain_weight_g": r"Grain or fruit weight \([\d.]+% water\)\s*=\s*([\d.]+)",
    "growth_rate_mg_m2_j": r"Growth rate \(lag phase\)\s*=\s*([\d.]+)",
    "nb_emerged_leaves": r"Number of emerged leaves\s*=\s*([\d]+)",
    "nb_hot_cold_days": r"Number of hot or cold days\s*=\s*([\d]+)",
    "N_crop_kg_ha": r"Quantity of N in the crop\s*=\s*([\d.]+)",
    "N_grains_kg_ha": r"Quantity of N in grains or fruits\s*=\s*([\d.]+)",
    "N_roots_kg_ha": r"Quantity of N in roots\s*=\s*([\d.]+)",
    "N_content_whole_pct_DM": r"N content of whole plant\s*=\s*([\d.]+)",
    "N_conc_grains_pct_DM": r"N concentration of grains or fruits\s*=\s*([\d.]+)",
    "protein_content_pct_DM": r"Protein content of grains or fruits\s*=\s*([\d.]+)",
    "N_fertiliser_efficiency": r"Nitrogen fertiliser efficiency\s*=\s*([\d.]+)",
    "harvest_index": r"Harvest index\s*=\s*([\d.]+)",
    "dry_matter_content_pct_FW": r"Dry matter content\s*=\s*([\d.]+)",
    "N_content_pct_FW": r"Nitrogen content\s*=\s*([\d.]+)",
    # Section 2 — cycle
    "cycle_length_days": r"Length of cycle\s*=\s*(\d+)\s*days",
    # Section 4 — bilan hydrique
    "cum_etmax_mm": r"Cumulative ETMax \(eos\+eop\)\s*=\s*([\d.]+)",
    "cum_aet_mm": r"Cumulative AET\s*=\s*([\d.]+)",
    "cum_evap_mm": r"Cumulative Evaporation\s*=\s*([\d.]+)",
    "cum_transp_mm": r"Cumulative Transpiration\s*=\s*([\d.]+)",
    "cum_rain_irrig_mm": r"Cumulative Rainfall\+irrigation\s*=\s*([\d.]+)",
    "water_reserve_used_mm": r"Water reserve used by plant\s*=\s*([\d.]+)",
    "max_rooting_depth_cm": r"Maximum rooting depth\s*=\s*([\d.]+)",
    "frost_damage_before_amf_pct": r"before AMF\s+([\d.]+)%",
    "frost_damage_after_amf_pct": r"after AMF\s+([\d.]+)%",
}

# cumunits_<stage> (group 2 du pattern de stade)
PATTERNS_FLOAT_G2 = {f"cumunits_{k}": _stage_pattern(v) for k, v in _STAGES.items()}

# Section 2 — dates des stades (group 1 du pattern de stade)
PATTERNS_STR = {f"date_{k}": _stage_pattern(v) for k, v in _STAGES.items()}

_STRESS_COLS = ["swfac", "turfac", "inns", "tcult_tair", "exofac", "etr_etm", "etm_etr"]
PATTERNS_MULTI = {
    r"vegetative phase\s+\(lev-drp\)\s+" + r"\s+".join([r"([\d.]+)"] * 7): [
        f"stress_veg_{c}" for c in _STRESS_COLS
    ],
    r"reproductive phase\s+\(drp-mat\)\s+" + r"\s+".join([r"([\d.]+)"] * 7): [
        f"stress_rep_{c}" for c in _STRESS_COLS
    ],
}

DAILY_KEYS = ["swfac_after_floraison"]

ALL_KEYS = (
    list(PATTERNS_FLOAT)
    + list(PATTERNS_FLOAT_G2)
    + list(PATTERNS_STR)
    + [k for keys in PATTERNS_MULTI.values() for k in keys]
    + DAILY_KEYS
)


def get_meteo_year(workspace: Path) -> int:
    """Extrait l'année unique à partir des fichiers météo dans le workspace.

    Args:
        workspace: Chemin du workspace contenant les fichiers météo.

    Returns:
        L'année extraite du nom des fichiers météo.

    Raises:
        ValueError: Si zéro ou plusieurs années sont trouvées.
    """
    years = {
        int(m.group(1))
        for p in workspace.iterdir()
        if (m := re.search(r"\.(\d{4})$", p.name))
    }
    if len(years) != 1:
        raise ValueError(
            f"Exactement une année attendue dans {workspace}, trouvé : {years}"
        )
    return years.pop()


def julian_to_date_str(julian_day: int, year: int) -> str:
    """Convertit un jour julien en chaîne de date formatée.

    Args:
        julian_day: Jour julien (1-365/366).
        year: Année de référence.

    Returns:
        Date formatée au format DD/MM/YYYY.
    """
    d = date(year, 1, 1) + timedelta(days=julian_day - 1)
    return d.strftime("%d/%m/%Y")


def update_tec_xml(tec_file: Path, iplt0: int, jultrav: int) -> None:
    """Met à jour le fichier technique XML avec les dates de semis.

    Met à jour les paramètres iplt0 (jour de semis), irecbutoir (jour de
    récolte butoir), les dates de début/fin d'irrigation automatique, et
    le jour de travail du sol (jultrav).

    Args:
        tec_file: Chemin du fichier technique XML.
        iplt0: Jour julien du semis.
        jultrav: Jour julien du travail du sol.
    """
    tree = ET.parse(tec_file)
    root = tree.getroot()

    # Pas de limite de durée - laisse STICS gérer la récolte selon la maturité physiologique
    irecbutoir = 365
    datedeb_irrigauto = iplt0
    datefin_irrigauto = 365

    for param in root.iter("param"):
        nom = param.get("nom")
        if nom == "iplt0":
            param.text = str(iplt0)
        elif nom == "irecbutoir":
            param.text = str(irecbutoir)
        elif nom == "datedeb_irrigauto":
            param.text = str(datedeb_irrigauto)
        elif nom == "datefin_irrigauto":
            param.text = str(datefin_irrigauto)

    for colonne in root.iter("colonne"):
        if colonne.get("nom") == "jultrav":
            colonne.text = str(jultrav)

    tree.write(tec_file, xml_declaration=True, encoding="UTF-8")


def update_usms_dates(usms_file: Path, datedebut: int, iplt0: int) -> None:
    """Met à jour les dates de début et fin de simulation dans usms.xml.

    Args:
        usms_file: Chemin du fichier usms.xml.
        datedebut: Jour julien de début de simulation.
        iplt0: Jour julien du semis (utilisé pour calculer la date de fin).
    """
    tree = ET.parse(usms_file)
    root = tree.getroot()

    # Pas de limite de date de fin - simulation jusqu'à la fin de l'année
    datefin = 365

    for elem in root.iter("datedebut"):
        elem.text = str(datedebut)
    for elem in root.iter("datefin"):
        elem.text = str(datefin)

    tree.write(usms_file, xml_declaration=True, encoding="UTF-8")


def get_javastics_dir() -> Path:
    """Retourne le répertoire JavaSTICS, configurable par variable d'environnement.

    Par défaut, le projet cherche JavaSTICS à côté de ce dépôt. Sur Windows,
    macOS ou Linux, définir ``STICS_JAVASTICS_DIR`` permet d'utiliser une autre
    installation sans modifier le code.
    """
    configured = os.environ.get(JAVASTICS_DIR_ENV)
    if configured:
        return Path(configured).expanduser().resolve()
    return JAVASTICS_DIR.expanduser().resolve()


def get_java_bin() -> str:
    """Retourne la commande Java à utiliser, configurable par ``STICS_JAVA_BIN``."""
    return os.environ.get(JAVA_BIN_ENV, "java")


def run_stics(workspace: Path) -> subprocess.CompletedProcess[str]:
    """Exécute STICS via JavaSticsCmd pour l'USM 'soja' dans le workspace.

    Le résultat complet est retourné pour que l'appelant puisse inspecter
    ``returncode``, ``stdout`` et ``stderr``. Ne pas ignorer ces informations
    évite de considérer comme valides des sorties partielles ou anciennes.
    """
    workspace = workspace.expanduser().resolve()
    javastics_dir = get_javastics_dir()
    if not javastics_dir.exists():
        raise FileNotFoundError(f"Répertoire JavaSTICS introuvable : {javastics_dir}")

    return subprocess.run(
        [get_java_bin(), "-jar", "JavaSticsCmd.exe", "--run", str(workspace), USM_NAME],
        cwd=javastics_dir,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )


def read_stics_errors(workspace: Path) -> str:
    """Lit le fichier d'erreurs STICS s'il existe."""
    errors_log = workspace / "stics_errors.log"
    return (
        errors_log.read_text(encoding="utf-8", errors="replace")
        if errors_log.exists()
        else ""
    )


def cleanup_stics_outputs(workspace: Path) -> None:
    """Supprime les fichiers de sortie STICS lus par le pipeline avant un run."""
    output_names = [
        "mod_rapport.sti",
        f"mod_b{USM_NAME}.sti",
        f"mod_s{USM_NAME}.sti",
        "stics_errors.log",
    ]
    for name in output_names:
        path = workspace / name
        if path.exists():
            path.unlink()


def parse_bilan(bilan_file: Path) -> dict:
    """Parse le fichier bilan CSV mod_rapport.sti.

    Extrait les rendements (mafruit, masec) depuis le format CSV
    généré par STICS.

    Args:
        bilan_file: Chemin du fichier mod_rapport.sti.

    Returns:
        Dictionnaire avec grain_yield_0pct_t_ha et aerial_biomass_0pct_t_ha.
    """
    if not bilan_file.exists() or bilan_file.stat().st_size == 0:
        return {}

    content = bilan_file.read_text(encoding="utf-8", errors="replace")
    lines = content.strip().split("\n")

    if len(lines) < 2:
        return {}

    last_record: dict[str, str] = {}
    header_line = None
    for line in lines:
        if line.startswith("P_usm"):
            header_line = line
            continue
        if header_line and line.strip() and not line.startswith("-"):
            headers = [h.strip() for h in header_line.strip().split(";")]
            values = [v.strip() for v in line.strip().split(";")]
            record = dict(zip(headers, values))
            if record.get("P_usm", "").strip() == USM_NAME:
                last_record = record

    if not last_record:
        return {}

    data = last_record

    return {
        "grain_yield_0pct_t_ha": float(data.get("mafruit", 0))
        if data.get("mafruit")
        else None,
        "aerial_biomass_0pct_t_ha": float(data.get("masec(n)", 0))
        if data.get("masec(n)")
        else None,
    }


def parse_bilan_text(bilan_file: Path) -> dict:
    if not bilan_file.exists() or bilan_file.stat().st_size == 0:
        return {}

    content = bilan_file.read_text(encoding="utf-8", errors="replace")
    results: dict = {}
    for key, pattern in PATTERNS_FLOAT.items():
        m = re.search(pattern, content, flags=re.IGNORECASE)
        try:
            results[key] = float(m.group(1)) if m else None
        except (ValueError, IndexError):
            results[key] = None
    for key, pattern in PATTERNS_FLOAT_G2.items():
        m = re.search(pattern, content, flags=re.IGNORECASE)
        try:
            results[key] = float(m.group(2)) if m else None
        except (ValueError, IndexError):
            results[key] = None
    for key, pattern in PATTERNS_STR.items():
        m = re.search(pattern, content, flags=re.IGNORECASE)
        results[key] = m.group(1) if m else None
    for pattern, keys in PATTERNS_MULTI.items():
        m = re.search(pattern, content, flags=re.IGNORECASE)
        for i, k in enumerate(keys):
            try:
                results[k] = float(m.group(i + 1)) if m else None
            except (ValueError, IndexError):
                results[k] = None
    return results


def date_str_to_julian(date_str: str | None) -> int | None:
    """Convertit "15-jun-2006" → jour julien."""
    try:
        return datetime.strptime(date_str, "%d-%b-%Y").timetuple().tm_yday
    except (ValueError, TypeError):
        return None


def parse_daily_swfac(
    daily_file: Path,
    flo_julian_day: int | None,
    harvest_julian_day: int | None,
) -> dict:
    """Compte les jours avec swfac < 0.4 entre floraison et récolte."""
    if not daily_file.exists() or flo_julian_day is None or harvest_julian_day is None:
        return {"swfac_after_floraison": None}

    content = daily_file.read_text(encoding="utf-8", errors="replace")
    lines = content.strip().split("\n")
    if len(lines) < 2:
        return {"swfac_after_floraison": None}

    headers = [h.strip() for h in lines[0].split(";")]
    try:
        jul_idx = headers.index("jul")
        swfac_idx = headers.index("swfac")
    except ValueError:
        return {"swfac_after_floraison": None}

    count = 0
    for line in lines[1:]:
        parts = line.split(";")
        if len(parts) <= max(jul_idx, swfac_idx):
            continue
        try:
            jul = int(parts[jul_idx].strip())
            swfac = float(parts[swfac_idx].strip())
        except ValueError:
            continue
        if flo_julian_day <= jul <= harvest_julian_day and swfac < 0.4:
            count += 1

    return {"swfac_after_floraison": count}


def run_one_sim(workspace: Path, year: int, iplt0: int) -> dict:
    """Exécute une simulation STICS dans `workspace` pour (year, iplt0).

    Retourne une ligne de résultat (dict) avec jour_julien, date_semis,
    status, et toutes les variables PATTERNS.
    """
    tec_file = workspace / "Soja_tec.xml"
    usms_file = workspace / "usms.xml"
    bilan_file = workspace / "mod_rapport.sti"
    bilan_text_file = workspace / f"mod_b{USM_NAME}.sti"

    jultrav = iplt0 - 1
    datedebut = max(1, iplt0 - WARMUP_JOURS)
    date_str = julian_to_date_str(iplt0, year)

    update_tec_xml(tec_file, iplt0, jultrav)
    update_usms_dates(usms_file, datedebut, iplt0)

    cleanup_stics_outputs(workspace)

    empty = {k: None for k in ALL_KEYS}

    try:
        completed = run_stics(workspace)
    except subprocess.TimeoutExpired:
        return {
            "jour_julien": iplt0,
            "date_semis": date_str,
            "status": "timeout",
            **empty,
        }
    except (FileNotFoundError, OSError):
        return {
            "jour_julien": iplt0,
            "date_semis": date_str,
            "status": "error",
            **empty,
        }

    stics_errors = read_stics_errors(workspace)
    data = parse_bilan(bilan_file)
    data_text = parse_bilan_text(bilan_text_file)
    for key in ALL_KEYS:
        if key not in data or data[key] is None:
            data[key] = data_text.get(key)

    daily_file = workspace / f"mod_s{USM_NAME}.sti"
    flo_julian_day = date_str_to_julian(data_text.get("date_flo"))
    harvest_julian_day = date_str_to_julian(data_text.get("date_harvest"))
    data.update(parse_daily_swfac(daily_file, flo_julian_day, harvest_julian_day))

    missing_required = [k for k in REQUIRED_OK_KEYS if data.get(k) is None]
    if completed.returncode != 0 or missing_required:
        status = "error"
        err_lines = [
            line.strip()
            for line in stics_errors.splitlines()
            if "ERROR" in line.upper()
        ]
        details = []
        if completed.returncode != 0:
            details.append(f"JavaSTICS returncode={completed.returncode}")
        if missing_required:
            details.append(f"variables obligatoires absentes={missing_required}")
        if completed.stderr.strip():
            details.append(completed.stderr.strip().splitlines()[-1])
        if err_lines:
            details.extend(err_lines)
        if details:
            data["_errors"] = " | ".join(details)
    else:
        status = "ok"

    row = {"jour_julien": iplt0, "date_semis": date_str, "status": status}
    for key in ALL_KEYS:
        row[key] = data.get(key)
    return row


def main():
    """Mode séquentiel legacy : simule toutes les dates de semis sur l'unique
    année présente dans `soja_test/`. Conservé pour compatibilité."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE)
    parser.add_argument(
        "--javastics-dir",
        type=Path,
        default=None,
        help=(
            "Répertoire JavaSTICS contenant JavaSticsCmd.exe. "
            f"Équivalent à la variable {JAVASTICS_DIR_ENV}."
        ),
    )
    args = parser.parse_args()

    if args.javastics_dir is not None:
        os.environ[JAVASTICS_DIR_ENV] = str(args.javastics_dir)

    workspace = args.workspace.expanduser().resolve()
    year = get_meteo_year(workspace)
    output_csv = (
        STICS_PY_ROOT / "data" / "resultats" / f"resultats_semis_soja_{year}.csv"
    )
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    fieldnames = ["jour_julien", "date_semis", "status"] + list(ALL_KEYS)
    total = JOUR_FIN - JOUR_DEBUT + 1
    all_rows = []

    for i, iplt0 in enumerate(range(JOUR_DEBUT, JOUR_FIN + 1), start=1):
        print(f"[{i:3d}/{total}] iplt0={iplt0}", end="  ", flush=True)
        row = run_one_sim(workspace, year, iplt0)
        print(
            f"{row['status']}"
            + (
                f"  (rendement grain 0%: {row.get('grain_yield_0pct_t_ha')} t/ha)"
                if row["status"] == "ok"
                else ""
            )
        )
        all_rows.append(row)

    with open(output_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=";")
        writer.writeheader()
        writer.writerows(all_rows)

    n_ok = sum(1 for r in all_rows if r["status"] == "ok")
    print(f"\nTerminé. {n_ok}/{total} simulations réussies.")
    print(f"Résultats → {output_csv}")


if __name__ == "__main__":
    main()
