#!/usr/bin/env python3
"""Simulation STICS soja multi-années avec parallélisation par workspaces isolés.

Pour chaque année :
  1. prépare N workspaces workers (copies de soja_test/) avec le fichier météo
     de l'année et les références dans usms.xml mises à jour,
  2. distribue les 91 dates de semis sur un pool de N workers,
  3. écrit un CSV par année (format compatible avec l'ancien pipeline).
"""

import argparse
import csv
import multiprocessing as mp
import os
import re
import shutil
import time
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from run_semis_soja import (
        JOUR_DEBUT,
        JOUR_FIN,
        ALL_KEYS,
        run_one_sim,
    )
except ImportError:  # pragma: no cover - utile en exécution module/package
    from .run_semis_soja import (
        JOUR_DEBUT,
        JOUR_FIN,
        ALL_KEYS,
        run_one_sim,
    )

STICS_PY_ROOT = Path(__file__).resolve().parent.parent
SOURCE_WORKSPACE = STICS_PY_ROOT / "soja_test"
RESULTS_DIR = STICS_PY_ROOT / "data" / "resultats"
STATION = "3920"
METEO_DIRS = [STICS_PY_ROOT / "data" / "climat_drias"]


# Globaux par worker (peuplés via initializer).
_WORKER_WORKSPACE: Path | None = None


def _worker_workspace_for(i: int) -> Path:
    """Retourne le chemin du workspace dédié au worker d'index ``i``."""
    return STICS_PY_ROOT / f"soja_test_w{i}"


def _remove_old_meteo(workspace: Path) -> None:
    """Supprime tous les fichiers météo (suffixe ``.YYYY``) du workspace."""
    for f in workspace.iterdir():
        if re.search(r"\.\d{4}$", f.name):
            f.unlink()


def _resolve_meteo_file(year: int) -> Path:
    """Localise le fichier météo ``STATION.year`` dans ``METEO_DIRS``."""
    fname = f"{STATION}.{year}"
    for d in METEO_DIRS:
        candidate = d / fname
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Fichier météo introuvable pour {year} dans {[str(d) for d in METEO_DIRS]}"
    )


def _copy_meteo(workspace: Path, year: int) -> None:
    """Copie le fichier météo de l'année ``year`` dans ``workspace``."""
    src = _resolve_meteo_file(year)
    (workspace / src.name).write_bytes(src.read_bytes())


def _update_usms_meteo(workspace: Path, year: int) -> None:
    """Met à jour les balises ``fclim1``/``fclim2`` de ``usms.xml`` pour ``year``."""
    usms_file = workspace / "usms.xml"
    tree = ET.parse(usms_file)
    root = tree.getroot()
    fname = f"{STATION}.{year}"
    for tag in ("fclim1", "fclim2"):
        for elem in root.iter(tag):
            elem.text = fname
    tree.write(usms_file, xml_declaration=True, encoding="UTF-8")


def _prepare_workspace_for_year(workspace: Path, year: int) -> None:
    """Prépare un workspace pour une année (purge météo, copie, maj usms)."""
    _remove_old_meteo(workspace)
    _copy_meteo(workspace, year)
    _update_usms_meteo(workspace, year)


def _rmtree(path: Path, retries: int = 3, delay: float = 0.5) -> None:
    """Supprime un dossier avec retry pour les verrous Windows."""
    for attempt in range(retries):
        try:
            shutil.rmtree(path)
            return
        except PermissionError:
            if attempt < retries - 1:
                time.sleep(delay)
    shutil.rmtree(path)


def _create_worker_workspaces(n: int) -> list[Path]:
    """Crée ``n`` copies isolées de ``SOURCE_WORKSPACE`` pour les workers."""
    workspaces = []
    for i in range(n):
        wdir = _worker_workspace_for(i)
        if wdir.exists():
            _rmtree(wdir)
        shutil.copytree(SOURCE_WORKSPACE, wdir)
        workspaces.append(wdir)
    return workspaces


def _cleanup_worker_workspaces(n: int) -> None:
    """Supprime les ``n`` workspaces workers créés pour l'exécution."""
    for i in range(n):
        wdir = _worker_workspace_for(i)
        if wdir.exists():
            _rmtree(wdir)


def _init_worker(workspace_paths: list[str], q: mp.Queue) -> None:
    """Chaque process worker dépile un index de workspace depuis la queue."""
    global _WORKER_WORKSPACE
    idx = q.get()
    _WORKER_WORKSPACE = Path(workspace_paths[idx])


def _worker_run(job: tuple[int, int]) -> dict:
    """Exécute une simulation ``(year, iplt0)`` dans le workspace du worker."""
    year, iplt0 = job
    if _WORKER_WORKSPACE is None:
        raise RuntimeError("Workspace worker non initialisé")
    return run_one_sim(_WORKER_WORKSPACE, year, iplt0)


def _write_year_csv(year: int, rows: list[dict]) -> Path:
    """Écrit le CSV de résultats d'une année et retourne son chemin."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"resultats_semis_soja_{year}.csv"
    fieldnames = ["jour_julien", "date_semis", "status"] + list(ALL_KEYS)
    rows = sorted(rows, key=lambda r: r["jour_julien"])
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=fieldnames, delimiter=";", extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)
    return out


def main():
    """Point d'entrée CLI : parallélise les simulations soja sur la plage d'années."""
    parser = argparse.ArgumentParser(
        description="Simulation STICS soja multi-années (parallèle)"
    )
    parser.add_argument("debut", type=int, help="Première année")
    parser.add_argument("fin", type=int, help="Dernière année (incluse)")
    parser.add_argument(
        "--workers",
        type=int,
        default=max(1, min((os.cpu_count() or 2) - 1, 7)),
        help="Nombre de workers parallèles (défaut: nproc-1, max 7)",
    )
    parser.add_argument(
        "--keep-workspaces",
        action="store_true",
        help="Ne pas supprimer les workspaces workers en fin d'exécution",
    )
    args = parser.parse_args()

    n_workers = max(1, args.workers)
    print(f"Workers : {n_workers}")

    workspaces = _create_worker_workspaces(n_workers)
    workspace_paths = [str(p) for p in workspaces]
    workspace_queue: mp.Queue = mp.Queue()
    for i in range(n_workers):
        workspace_queue.put(i)

    years = list(range(args.debut, args.fin + 1))
    errors = []
    t0 = time.time()

    try:
        with mp.Pool(
            processes=n_workers,
            initializer=_init_worker,
            initargs=(workspace_paths, workspace_queue),
        ) as pool:
            for year in years:
                print(f"\n{'=' * 60}\nAnnée {year}\n{'=' * 60}")
                try:
                    for w in workspaces:
                        _prepare_workspace_for_year(w, year)
                except FileNotFoundError as e:
                    print(f"SKIP {year}: {e}")
                    errors.append((year, str(e)))
                    continue

                jobs = [(year, iplt0) for iplt0 in range(JOUR_DEBUT, JOUR_FIN + 1)]
                rows = []
                n_done = 0
                total = len(jobs)
                for row in pool.imap_unordered(_worker_run, jobs):
                    rows.append(row)
                    n_done += 1
                    status = row["status"]
                    extra = (
                        f" yield={row.get('grain_yield_0pct_t_ha')}"
                        if status == "ok"
                        else ""
                    )
                    print(
                        f"[{n_done:3d}/{total}] year={year} iplt0={row['jour_julien']} {status}{extra}"
                    )

                out = _write_year_csv(year, rows)
                n_ok = sum(1 for r in rows if r["status"] == "ok")
                print(f"Année {year} : {n_ok}/{total} OK → {out}")
    finally:
        if not args.keep_workspaces:
            _cleanup_worker_workspaces(n_workers)

    elapsed = time.time() - t0
    print(f"\n{'=' * 60}")
    print(f"Terminé en {elapsed:.1f}s — {len(years)} années, {len(errors)} erreur(s).")
    for y, msg in errors:
        print(f"  {y}: {msg}")


if __name__ == "__main__":
    main()
