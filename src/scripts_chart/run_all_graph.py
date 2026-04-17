#!/usr/bin/env python3
"""
Exécute tous les scripts de graphique dans ce dossier.
Résilient à l'ajout de nouveaux fichiers.
"""

import importlib.util
import sys
from pathlib import Path


def run_script(script_path: Path) -> None:
    spec = importlib.util.spec_from_file_location(script_path.stem, script_path)
    if spec and spec.loader:
        module = importlib.util.module_from_spec(spec)
        sys.modules[script_path.stem] = module
        spec.loader.exec_module(module)
        if hasattr(module, "main"):
            module.main()


def main():
    folder = Path(__file__).parent
    scripts = [f for f in sorted(folder.glob("*.py")) if f.stem != "run_all_graph"]

    if not scripts:
        print("Aucun script trouvé.")
        return

    for script in scripts:
        print(f"\n{'=' * 60}")
        print(f"Exécution de {script.name}")
        print(f"{'=' * 60}")
        try:
            run_script(script)
        except Exception as e:
            print(f"Erreur lors de l'exécution de {script.name}: {e}")


if __name__ == "__main__":
    main()
