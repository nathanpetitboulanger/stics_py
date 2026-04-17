"""
Lazy load d'un petit cube CMIP6 depuis AWS S3 (Zarr) avec intake-esm
Plus propre que la recherche manuelle pandas - utilise le catalogue JSON intake
"""

import xarray as xr
import cftime
from intake_esm.core import esm_datastore
from pydantic import AnyUrl

# =========================================================
# CONFIGURATION
# =========================================================
VARS_STICS = ["tas", "tasmin", "tasmax", "pr", "rsds", "hurs", "sfcWind"]

# France : lat 41-51°N, lon -5° à 10°E (CMIP6: 355-360° et 0-10°)
LAT_MIN, LAT_MAX = 41, 51
LON_WEST, LON_EAST = 355, 10

T0 = cftime.Datetime360Day(2050, 1, 1)
T1 = cftime.Datetime360Day(2054, 12, 30)

CATALOG_URL = "https://storage.googleapis.com/cmip6/pangeo-cmip6.json"

# =========================================================
# CHARGEMENT DU CATALOGUE
# =========================================================
catalog = esm_datastore(AnyUrl(CATALOG_URL))
cat = catalog.search(
    source_id="CNRM-CM6-1",
    experiment_id="ssp245",
    variable_id=VARS_STICS,
    table_id="day",
    member_id="r1i1p1f2",
)
print(f"Variables trouvées : {cat.df['variable_id'].unique()}")
print(f"Nombre d'entrées : {len(cat.df)}")

# =========================================================
# OUVERTURE DES DATASETS
# =========================================================
dset_dict = cat.to_dataset_dict(
    zarr_kwargs={"consolidated": True},
    storage_options={"token": "anon"},
    aggregate=False,
)
print(f"Datasets chargés : {list(dset_dict.keys())}")

key = list(dset_dict.keys())[0]
ds = dset_dict[key]
print(f"\nDataset ouvert : {key}")
print(f"Dimensions : {dict(ds.dims)}")
print(f"Variables : {list(ds.data_vars)}")

var = [v for v in VARS_STICS if v in ds][0]
print(f"\n--- Subset France pour {var} ---")

# =========================================================
# SUBSET FRANCE (gère le chevauchement du méridien 0°)
# =========================================================
west = ds.sel(lat=slice(LAT_MIN, LAT_MAX), lon=slice(LON_WEST, 360))
east = ds.sel(lat=slice(LAT_MIN, LAT_MAX), lon=slice(0, LON_EAST))

if "lon" in west.dims and "lon" in east.dims:
    france_ds = xr.concat([west, east], dim="lon").sortby("lon")
else:
    france_ds = west if "lon" in west.dims else east

france_ds = france_ds.sel(time=slice(T0, T1))
print(f"Subset France shape : {france_ds[var].shape}")
print(f"Taille mémoire : {france_ds[var].nbytes / 1e6:.1f} MB")

# =========================================================
# EXTRACTION TOULOUSE (43.6°N, 1.4°E)
# =========================================================
tls = france_ds[var].sel(lat=43.6, lon=1.4 % 360, method="nearest").load()


if var.startswith("tas"):
    print(f"Toulouse 2050-2054 : {(tls.mean().values - 273.15):.1f}°C moyenne")
else:
    print(f"Toulouse 2050-2054 : {tls.mean().values:.2f} moyenne")
