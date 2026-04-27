# stics_py — automatisation Python de simulations STICS soja

Ce dépôt contient des scripts Python pour préparer des fichiers météo au format STICS, lancer des simulations soja avec JavaSTICS, agréger les résultats et générer des graphiques comparables entre runs.

Le dépôt est pensé pour être utilisé avec **UV**.

---

## 1. Objectif du dépôt

Le pipeline permet principalement de :

1. convertir des données météo journalières en fichiers STICS `station.année` ;
2. lancer des simulations STICS pour différentes dates de semis du soja ;
3. lancer ces simulations sur plusieurs années avec parallélisation ;
4. agréger les CSV de résultats ;
5. produire des graphiques et heatmaps avec des échelles de couleurs fixes pour comparer les runs.

---

## 2. Prérequis

### Python / UV

Le projet demande Python `>=3.12` et s’installe avec **UV**.

Vérifier UV :

```bash
uv --version
```

Installation rapide d’UV si nécessaire :

| Système | Commande |
|---|---|
| Linux | `curl -LsSf https://astral.sh/uv/install.sh | sh` |
| macOS | `brew install uv` ou `curl -LsSf https://astral.sh/uv/install.sh | sh` |
| Windows PowerShell | `powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"` |

### Java / JavaSTICS

Java doit être disponible dans le `PATH` :

```bash
java -version
```

Les scripts lancent JavaSTICS avec :

```bash
java -jar JavaSticsCmd.exe --run <workspace> soja
```

Par défaut, le dépôt cherche JavaSTICS dans un dossier voisin :

```text
<dossier-parent>/
├── JavaSTICS-10.5.0-STICS-10.5.0/
│   ├── JavaSticsCmd.exe
│   └── ...
└── stics_py/
    ├── pyproject.toml
    ├── src/
    └── ...
```

Si JavaSTICS est ailleurs, définir `STICS_JAVASTICS_DIR`.

---

## 3. Installation selon le système d’exploitation

### Linux

```bash
git clone <URL_DU_DEPOT>
cd stics_py
uv sync
export STICS_JAVASTICS_DIR="$HOME/stics/JavaSTICS-10.5.0-STICS-10.5.0"
uv run pytest -q
```

### macOS

```bash
git clone <URL_DU_DEPOT>
cd stics_py
uv sync
export STICS_JAVASTICS_DIR="$HOME/stics/JavaSTICS-10.5.0-STICS-10.5.0"
uv run pytest -q
```

### Windows PowerShell

```powershell
git clone <URL_DU_DEPOT>
cd stics_py
uv sync
$env:STICS_JAVASTICS_DIR = "C:\stics\JavaSTICS-10.5.0-STICS-10.5.0"
uv run pytest -q
```

Notes Windows :

- utiliser PowerShell ou Windows Terminal ;
- garder JavaSTICS dans un chemin simple, sans caractères spéciaux ;
- si `java` n’est pas dans le `PATH`, définir aussi `STICS_JAVA_BIN`, par exemple `$env:STICS_JAVA_BIN = "C:\Program Files\Java\jdk-21\bin\java.exe"`.

Vérifier que les commandes CLI sont disponibles :

```bash
uv run format-meteo-stics --help
uv run run-semis-soja --help
uv run run-annees-soja --help
```

---

## 4. Structure utile du dépôt

```text
stics_py/
├── pyproject.toml                 # dépendances, scripts CLI, config pytest
├── uv.lock                        # lockfile UV
├── src/
│   ├── format_meteo_stics.py      # conversion CSV météo -> fichiers STICS
│   ├── run_semis_soja.py          # simulations soja sur plusieurs dates de semis
│   ├── run_annees_soja.py         # simulations multi-années parallélisées
│   ├── scripts/
│   │   └── merge_results.py       # fusion des CSV annuels
│   └── scripts_chart/
│       ├── color_scales.py        # bornes fixes des échelles couleur
│       ├── heat_map.py            # heatmap rendement Plotly
│       ├── heat_map_stress.py     # heatmaps stress
│       ├── heat_map_culture.py    # heatmaps variables culture
│       ├── heat_map_climate.py    # heatmaps variables climat/phénologie
│       ├── graph.py               # graphe global
│       ├── graph_light.py         # graphe allégé
│       └── check_meteo_boundary.py# comparaison météo passé/futur
├── tests/                         # tests unitaires
├── soja_test/                     # workspace STICS de référence pour le soja
├── data/
│   ├── climat_drias/              # météo future au format STICS
│   ├── meteo_stics/               # météo historique au format STICS
│   └── resultats/                 # CSV annuels générés
├── charts/                        # sorties HTML Plotly
└── plot/                          # sorties PNG Matplotlib/Seaborn
```

---

## 5. Commandes principales

### 5.1 Convertir un CSV météo en fichiers STICS

Commande :

```bash
uv run format-meteo-stics \
  --input data/future_climat_raw/future_climate_Toulouse_2025-01-01_2050-12-31_MRI_AGCM3_2_S.csv \
  --output-dir data/meteo_future_stics \
  --station-name Castanet \
  --co2 421
```

Le script produit un fichier par année :

```text
data/meteo_future_stics/Castanet.2025
data/meteo_future_stics/Castanet.2026
...
```

Colonnes météo attendues dans le CSV :

| Colonne | Rôle |
|---|---|
| `date` | date journalière |
| `temperature_2m_min` | température minimale |
| `temperature_2m_max` | température maximale |
| `shortwave_radiation_sum` | rayonnement global |
| `et0_fao_evapotranspiration` | ETP Penman/FAO |
| `precipitation_sum` | pluie |
| `wind_speed_10m_mean` | vent |
| `vapour_pressure_mbar` | pression vapeur |

Le convertisseur vérifie maintenant :

- dates invalides ;
- dates dupliquées ;
- trous dans les séries journalières ;
- années incomplètes.

---

### 5.2 Lancer les simulations de dates de semis pour une année

Commande :

```bash
uv run run-semis-soja --workspace soja_test
```

Si JavaSTICS n’est pas dans le dossier voisin par défaut, utiliser au choix :

```bash
STICS_JAVASTICS_DIR="/chemin/vers/JavaSTICS-10.5.0-STICS-10.5.0" uv run run-semis-soja --workspace soja_test
```

ou :

```bash
uv run run-semis-soja --workspace soja_test --javastics-dir /chemin/vers/JavaSTICS-10.5.0-STICS-10.5.0
```

Sous Windows PowerShell :

```powershell
$env:STICS_JAVASTICS_DIR = "C:\stics\JavaSTICS-10.5.0-STICS-10.5.0"
uv run run-semis-soja --workspace soja_test
```

Le script :

1. détecte l’année météo présente dans le workspace `soja_test/` ;
2. modifie `Soja_tec.xml` pour chaque jour de semis ;
3. modifie `usms.xml` pour ajuster les dates de simulation ;
4. lance JavaSTICS ;
5. parse les fichiers de sortie STICS ;
6. écrit un CSV annuel dans :

```text
data/resultats/resultats_semis_soja_<année>.csv
```

Par défaut, les jours de semis testés sont définis dans `src/run_semis_soja.py` :

```python
JOUR_DEBUT = 20
JOUR_FIN = 181
```

---

### 5.3 Lancer les simulations multi-années en parallèle

Commande :

```bash
uv run run-annees-soja 2006 2100 --workers 7
```

Le script :

1. copie `soja_test/` en workspaces isolés `soja_test_w0`, `soja_test_w1`, etc. ;
2. copie le fichier météo de chaque année dans chaque workspace worker ;
3. met à jour `usms.xml` ;
4. distribue les dates de semis entre les workers ;
5. produit un CSV par année dans `data/resultats/`.

Pour conserver les workspaces workers après exécution :

```bash
uv run run-annees-soja 2006 2100 --workers 7 --keep-workspaces
```

Les fichiers météo sont actuellement recherchés dans :

```python
METEO_DIRS = [STICS_PY_ROOT / "data" / "climat_drias"]
STATION = "3920"
```

Donc le script cherche des fichiers du type :

```text
data/climat_drias/3920.2006
data/climat_drias/3920.2007
...
```

---

### 5.4 Fusionner les résultats annuels

Commande :

```bash
uv run python src/scripts/merge_results.py
```

Entrée :

```text
data/resultats/resultats_semis_soja_*.csv
```

Sortie :

```text
data/all_results.csv
```

Le script garde une colonne `was_error` pour conserver la trace des simulations initialement en erreur.

Les erreurs sont interpolées uniquement si elles sont encadrées par des valeurs valides. Les bords ne sont pas remplis artificiellement par `bfill/ffill`.

---

## 6. Générer les graphiques

### Heatmap principale du rendement

```bash
uv run python src/scripts_chart/heat_map.py
```

Sortie :

```text
charts/heatmap_soja.html
```

### Graphique allégé des variables clés

```bash
uv run python src/scripts_chart/graph_light.py
```

Sortie :

```text
charts/graph_light.html
```

### Heatmaps de stress

```bash
uv run python src/scripts_chart/heat_map_stress.py
```

Sorties :

```text
plot/heatmaps_stress/*.png
```

### Heatmaps culture

```bash
uv run python src/scripts_chart/heat_map_culture.py
```

Sorties :

```text
plot/heatmaps_culture/*.png
```

### Heatmaps climat / phénologie

```bash
uv run python src/scripts_chart/heat_map_climate.py
```

Sorties :

```text
plot/heatmaps_climate/*.png
```

### Tous les graphes du dossier `scripts_chart`

```bash
uv run python src/scripts_chart/run_all_graph.py
```

---

## 7. Échelles de couleurs fixes

Les heatmaps utilisent des bornes fixes définies dans :

```text
src/scripts_chart/color_scales.py
```

Objectif : permettre la comparaison visuelle entre plusieurs runs. Par exemple, un rendement de `4 t/ha` doit avoir la même couleur quel que soit le run.

Exemples de bornes par défaut :

| Variable | Échelle |
|---|---:|
| `grain_yield_0pct_t_ha` | `0 → 8 t/ha` |
| `grain_yield_Xpct_t_ha` | `0 → 12 t/ha` |
| `aerial_biomass_0pct_t_ha` | `0 → 25 t/ha` |
| `harvest_index` | `0 → 0.7` |
| `swfac`, `turfac`, `inns`, `exofac` | `0 → 1` |
| `etm_etr` | `0 → 2.5` |
| `frost_damage_*` | `0 → 100 %` |
| `date_flo_doy`, `date_mat_doy` | `1 → 366` |

Pour surcharger une échelle sans modifier le code :

```bash
STICS_COLOR_RANGE_GRAIN_YIELD_0PCT_T_HA=0,10 \
uv run python src/scripts_chart/heat_map.py
```

Format :

```text
STICS_COLOR_RANGE_<NOM_VARIABLE_EN_MAJUSCULES>=min,max
```

Les caractères non alphanumériques sont remplacés par `_`.

---

## 8. Fichiers de sortie des simulations

Chaque CSV annuel contient au minimum :

| Colonne | Description |
|---|---|
| `jour_julien` | jour julien du semis testé |
| `date_semis` | date de semis au format `dd/mm/YYYY` |
| `status` | `ok`, `error`, `timeout` ou `interpolated` après fusion |
| `grain_yield_0pct_t_ha` | rendement grain à 0 % d’eau |
| `aerial_biomass_0pct_t_ha` | biomasse aérienne |
| `date_flo` | date de floraison |
| `date_harvest` | date de récolte |
| `stress_*` | indicateurs de stress |
| `cum_*` | cumuls hydriques, thermiques, etc. |

Une simulation est considérée `ok` uniquement si les variables obligatoires sont présentes :

```python
REQUIRED_OK_KEYS = (
    "grain_yield_0pct_t_ha",
    "aerial_biomass_0pct_t_ha",
    "date_harvest",
)
```

---

## 9. Workflow typique

Exemple complet :

```bash
# 1. Installer / mettre à jour l'environnement
uv sync

# 2. Vérifier le code
uv run pytest -q
uv run ruff check src tests

# 3. Lancer les simulations multi-années
uv run run-annees-soja 2006 2100 --workers 7

# 4. Fusionner les CSV annuels
uv run python src/scripts/merge_results.py

# 5. Générer les graphiques
uv run python src/scripts_chart/heat_map.py
uv run python src/scripts_chart/heat_map_stress.py
uv run python src/scripts_chart/heat_map_culture.py
uv run python src/scripts_chart/heat_map_climate.py
uv run python src/scripts_chart/graph_light.py
```

---

## 10. Tests et qualité

Lancer les tests :

```bash
uv run pytest -q
```

Vérifier le lint :

```bash
uv run ruff check src tests
```

Vérifier la compilation Python :

```bash
uv run python -m compileall -q src tests
```

Commandes de validation complète :

```bash
uv run python -m compileall -q src tests && \
uv run pytest -q && \
uv run ruff check src tests
```

---

## 11. Points d’attention

### Les scripts modifient les workspaces STICS

`run-semis-soja` modifie notamment :

- `Soja_tec.xml`
- `usms.xml`

Pour éviter d’abîmer un workspace de référence, utiliser des copies de workspace ou le mode multi-workers de `run-annees-soja`, qui crée des copies isolées.

### Les sorties STICS sont nettoyées avant chaque run

Avant chaque simulation, le script supprime les sorties lues ensuite :

- `mod_rapport.sti`
- `mod_bsoja.sti`
- `mod_ssoja.sti`
- `stics_errors.log`

Cela évite de parser de vieux fichiers après un échec de simulation.

### Les dossiers `data/`, `charts/` et `plot/` peuvent être volumineux

Ils contiennent des données et sorties générées. Ils ne doivent pas forcément être versionnés selon l’usage.

---

## 12. Format météo STICS attendu

Les fichiers météo STICS produits ont 13 colonnes :

| Colonne | Description |
|---:|---|
| 1 | nom de station / fichier météo |
| 2 | année |
| 3 | mois |
| 4 | jour du mois |
| 5 | jour julien |
| 6 | température minimale, °C |
| 7 | température maximale, °C |
| 8 | rayonnement global, MJ m⁻² j⁻¹ |
| 9 | ETP Penman, mm j⁻¹ |
| 10 | pluie, mm j⁻¹ |
| 11 | vent, m s⁻¹ |
| 12 | pression vapeur, mbars |
| 13 | CO₂, ppm |

Exemple :

```text
Castanet 2025 1 1 1 3.2 12.4 7.8 1.1 0.0 2.4 8.9 421.0
```
