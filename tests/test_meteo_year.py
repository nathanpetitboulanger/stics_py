import re
from pathlib import Path

WORKSPACE_DIR = Path(__file__).parent.parent / "soja_test"


def test_single_year_in_workspace():
    years = {
        int(m.group(1))
        for p in WORKSPACE_DIR.iterdir()
        if (m := re.search(r"\.(\d{4})$", p.name))
    }
    assert len(years) == 1, f"Exactement une année attendue dans soja_test/, trouvé : {years}"
