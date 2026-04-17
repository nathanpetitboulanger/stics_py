# Sources alternatives pour CMIP6

## 1. ESGF (Earth System Grid Federation) - RECOMMANDÉ

La source principale et officielle des données CMIP6.

- **URL** : https://esgf-node.llnl.gov/search/cmip6/
- **Avantages** : Données complètes, accès direct, pas de file d'attente
- **Inconvénients** : Interface moins user-friendly, nécessite de chercher les fichiers
- **Accès** : Sans inscription pour la plupart des données

### Utilisation
1. Rechercher le modèle + scénario + variable
2. Télécharger directement les fichiers NetCDF
3. Utiliser `wget` ou `curl` pour les scripts

## 2. Climate Data Store (CDS) - Actuel

- **URL** : https://cds.climate.copernicus.eu
- **Avantages** : Sous-échantillonnage spatial/temporel intégré, API Python
- **Inconvénients** : File d'attente, erreurs Roocs, limites de requêtes

## 3. Pangeo Cloud

Plateforme cloud pour l'analyse de données géoscientifiques.

- **URL** : https://pangeo.io/ ou https://pangeo-data.github.io/pangeo-cmip6-cloud/
- **Avantages** : Données en cloud (Zarr), accès rapide, pas de téléchargement
- **Inconvénients** : Nécessite de connaître Python/xarray, pas toutes les données

### Exemple d'accès
```python
import intake
catalog = intake.open_esm_datastore("https://storage.googleapis.com/cmip6/pangeo-cmip6.json")
```

## 4. Google Cloud Public Datasets

CMIP6 hébergé gratuitement sur Google Cloud.

- **URL** : https://console.cloud.google.com/marketplace/details/noaa-public/cmip6
- **Avantages** : Gratuit, accès via API Google Cloud
- **Inconvénients** : Nécessite un compte GCP

### Exemple
```bash
# Utiliser gsutil pour télécharger
gsutil ls gs://cmip6/CMIP6/
```

## 5. AWS Open Data

CMIP6 sur Amazon Web Services.

- **URL** : https://registry.opendata.aws/cmip6/
- **Avantages** : Accès via S3, intégration AWS
- **Inconvénients** : Nécessite de connaître AWS

## 6. DKRZ (Allemagne)

Node ESGF européen.

- **URL** : https://esgf-data.dkrz.de/search/cmip6-dkrz/
- **Avantages** : Bonne connexion depuis l'Europe

## Comparaison pour ton cas d'usage

| Source | Facilité | Vitesse | Subsetting spatial | API Python |
|--------|----------|---------|-------------------|------------|
| **ESGF direct** | ⭐⭐ | ⭐⭐⭐ | ❌ Non | ❌ |
| **CDS** | ⭐⭐⭐ | ⭐ | ✅ Oui | ✅ Oui |
| **Pangeo Cloud** | ⭐⭐ | ⭐⭐⭐ | ✅ Oui | ✅ Oui |
| **Google Cloud** | ⭐⭐ | ⭐⭐⭐ | ❌ Non | ✅ Oui |

## Recommandation

Pour un **point précis autour de Toulouse** :

### Option 1 : ESGF + traitement local (RECOMMANDÉ)
1. Télécharger une zone Europe/France depuis ESGF
2. Découper localement avec xarray/cdo

### Option 2 : Pangeo Cloud
Si tu veux éviter les téléchargements et travailler directement en Python.

### Option 3 : Persister avec CDS
Si tu veux le subsetting automatique (mais avec les limitations actuelles).

Tu veux que je t'aide à mettre en place l'une de ces alternatives ?
