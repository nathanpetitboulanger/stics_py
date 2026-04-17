"""
Accès aux données CMIP6 via Pangeo Cloud
Pas besoin de télécharger - accès direct en cloud!
"""

import xarray as xr
import intake
import pandas as pd

# Catalogue Pangeo CMIP6
CATALOG_URL = "https://storage.googleapis.com/cmip6/pangeo-cmip6.json"


def access_cmip6_pangeo():
    """
    Accède aux données CMIP6 via Pangeo Cloud.
    Aucun téléchargement nécessaire!
    """
    print("Connexion au catalogue Pangeo CMIP6...")

    try:
        # Ouvrir le catalogue
        catalog = intake.open_esm_datastore(CATALOG_URL)
        print(f"✓ Catalogue chargé: {len(catalog.df)} entrées")

        # Recherche des données
        print("\nRecherche: CNRM-CM6-1, ssp245, tas (daily)")

        cat = catalog.search(
            source_id="CNRM-CM6-1",
            experiment_id="ssp245",
            variable_id="tas",
            table_id="day",
            member_id="r1i1p1f2",
        )

        print(f"  {len(cat.df)} dataset(s) trouvé(s)")

        if len(cat.df) == 0:
            print("\nPas de données trouvées. Essayez avec:")
            print("  - Un autre member_id (r1i1p1f1, r2i1p1f1...)")
            print("  - Un autre modèle")
            return

        # Charger les données
        print("\nChargement des données (format Zarr)...")
        dsets = cat.to_dataset_dict(zarr_kwargs={"consolidated": True})

        print(f"✓ {len(dsets)} dataset(s) chargé(s)")

        # Afficher les datasets disponibles
        for key, ds in dsets.items():
            print(f"\nDataset: {key}")
            print(f"  Variables: {list(ds.data_vars)}")
            print(f"  Dimensions: {dict(ds.dims)}")
            print(
                f"  Période: {pd.to_datetime(ds.time.values[0])} à {pd.to_datetime(ds.time.values[-1])}"
            )

            # Exemple: extraire pour une zone autour de Toulouse
            lat_toulouse, lon_toulouse = 43.6, 1.44

            # Sélection du point le plus proche
            tas_local = ds.tas.sel(
                lat=lat_toulouse,
                lon=lon_toulouse % 360,  # CMIP6 utilise 0-360°
                method="nearest",
            )

            print(f"\n  Extraction pour Toulouse ({lat_toulouse}°N, {lon_toulouse}°E)")
            print(
                f"  Point sélectionné: {tas_local.lat.values:.2f}°N, {tas_local.lon.values:.2f}°E"
            )
            print(f"  Température moyenne: {tas_local.mean().values - 273.15:.1f}°C")

            # Sauvegarder en CSV pour STICS
            df = tas_local.to_dataframe()
            df["tas_celsius"] = df["tas"] - 273.15
            df.to_csv("cmip6_toulouse_tas.csv")
            print(f"  ✓ Données sauvegardées: cmip6_toulouse_tas.csv")

    except ImportError as e:
        print(f"✗ Module manquant: {e}")
        print("\nInstallez les dépendances:")
        print("  pip install intake intake-esm xarray zarr fsspec gcsfs")

    except Exception as e:
        print(f"✗ Erreur: {e}")
        import traceback

        traceback.print_exc()


def list_available_models():
    """
    Liste les modèles et expériences disponibles.
    """
    print("\n" + "=" * 60)
    print("Liste des modèles disponibles (échantillon)")
    print("=" * 60)

    try:
        catalog = intake.open_esm_datastore(CATALOG_URL)

        # Comptage par modèle
        print("\nTop 10 modèles:")
        model_counts = catalog.df["source_id"].value_counts().head(10)
        for model, count in model_counts.items():
            print(f"  - {model}: {count} datasets")

        # Expériences disponibles
        print("\nExpériences disponibles:")
        exp_counts = catalog.df["experiment_id"].value_counts()
        for exp, count in exp_counts.items():
            print(f"  - {exp}: {count} datasets")

    except Exception as e:
        print(f"Erreur: {e}")


if __name__ == "__main__":
    print("=" * 60)
    print("Accès CMIP6 via Pangeo Cloud")
    print("=" * 60)

    access_cmip6_pangeo()
    # list_available_models()

    print("\n" + "=" * 60)
    print("AVANTAGES de Pangeo:")
    print("  ✓ Pas de téléchargement (accès cloud)")
    print("  ✓ Pas de file d'attente CDS")
    print("  ✓ Subsetting spatial/temporel instantané")
    print("  ✓ Format Zarr optimisé")
    print("\nINCONVÉNIENTS:")
    print("  ✗ Nécessite une connexion internet")
    print("  ✗ Pas toutes les données CMIP6 disponibles")
    print("=" * 60)
