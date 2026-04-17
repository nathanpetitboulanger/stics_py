"""
Script pour télécharger CMIP6 depuis ESGF (alternative à CDS)
Utilise l'API ESGF-Py ou wget directement
"""

import requests
import os
from urllib.parse import quote

# Configuration
MODEL = "CNRM-CM6-1"  # ou "MPI-ESM1-2-LR", "MIROC6", etc.
EXPERIMENT = "ssp245"  # ssp126, ssp245, ssp585
VARIABLE = "tas"  # tas = near_surface_air_temperature
YEARS = "205101-205112"  # Format: YYYYMM-YYYYMM
OUTPUT_DIR = "./cmip6_data"

# URL de recherche ESGF
ESGF_SEARCH_URL = "https://esgf-node.llnl.gov/esg-search/search"


def search_cmip6_files():
    """
    Recherche les fichiers CMIP6 sur ESGF.
    """
    params = {
        "type": "File",
        "project": "CMIP6",
        "source_id": MODEL,
        "experiment_id": EXPERIMENT,
        "variable": VARIABLE,
        "variant_label": "r1i1p1f1",  # Variante par défaut
        "table_id": "day",  # daily data
        "format": "application/solr+json",
        "limit": 100,
    }

    print(f"Recherche des fichiers sur ESGF...")
    print(f"  Modèle: {MODEL}")
    print(f"  Scénario: {EXPERIMENT}")
    print(f"  Variable: {VARIABLE}")

    try:
        response = requests.get(ESGF_SEARCH_URL, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()

        files = []
        if "response" in data and "docs" in data["response"]:
            for doc in data["response"]["docs"]:
                if "url" in doc:
                    # Extraire l'URL HTTP
                    for url_entry in doc["url"]:
                        if "|application/netcdf|" in url_entry:
                            url = url_entry.split("|")[0]
                            files.append(
                                {
                                    "url": url,
                                    "filename": doc.get("title", url.split("/")[-1]),
                                    "size": doc.get("size", 0),
                                }
                            )

        print(f"  {len(files)} fichier(s) trouvé(s)")
        return files

    except Exception as e:
        print(f"  Erreur: {e}")
        return []


def download_file(url, output_path):
    """
    Télécharge un fichier depuis ESGF.
    """
    print(f"Téléchargement: {os.path.basename(output_path)}")

    try:
        response = requests.get(url, stream=True, timeout=300)
        response.raise_for_status()

        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        print(f"  ✓ Sauvegardé ({os.path.getsize(output_path) / 1024 / 1024:.1f} MB)")
        return True

    except Exception as e:
        print(f"  ✗ Erreur: {e}")
        return False


def download_from_esgf():
    """
    Fonction principale de téléchargement.
    """
    files = search_cmip6_files()

    if not files:
        print("\nAucun fichier trouvé. Essayez avec:")
        print(f"  - Un autre modèle (ex: MPI-ESM1-2-LR)")
        print(f"  - Une autre variante (r2i1p1f1, etc.)")
        return

    print(f"\nTéléchargement dans: {OUTPUT_DIR}")

    for file_info in files:
        output_path = os.path.join(OUTPUT_DIR, file_info["filename"])

        if os.path.exists(output_path):
            print(f"\nLe fichier existe déjà: {file_info['filename']}")
            continue

        download_file(file_info["url"], output_path)

    print("\nTerminé!")


# Alternative simple avec wget
def wget_example():
    """
    Exemple de commande wget pour télécharger directement.
    """
    print("""
# Alternative: Utiliser wget directement
# 1. Chercher l'URL sur https://esgf-node.llnl.gov/search/cmip6/
# 2. Télécharger avec:

wget --user=nathan --password=STICS2025 \\
     --content-disposition \\
     --trust-server-names \\
     "https://esgf-node.llnl.gov/esgf-idp/..."

# Ou avec authentification ESGF OpenID:
wget --user=nathan --password=STICS2025 \\
     --content-disposition \\
     "https://esgdata.gfdl.noaa.gov/..."
    """)


if __name__ == "__main__":
    print("=" * 60)
    print("Téléchargement CMIP6 depuis ESGF")
    print("=" * 60)

    # Option 1: API Python
    download_from_esgf()

    # Option 2: Commande wget
    print("\n" + "=" * 60)
    wget_example()
