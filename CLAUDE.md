# JavaSTICS - Mode d'emploi

Le repo utilise UV comme gesionnaire de paquets

## Présentation

**JavaSTICS** est une interface Java pour le modèle de culture **STICS** (Soil-Crop Model) développée par INRAE. Elle permet de :

- Créer et modifier des USMs (Unit of Simulation) et leurs fichiers de paramètres
- Gérer les données d'entrée (climat, sol, pratiques culturales)
- Lancer des simulations
- Visualiser les résultats
- Optimiser les paramètres avec des données observées

## Prérequis

- **Java** : Version 17 minimum (votre Java 21 fonctionne parfaitement)
- **Système** : Linux, Windows, ou Mac OS

## Installation et configuration

### Extraction

```bash
cd /home/nathan/stics
unzip JavaSTICS-10.5.0-STICS-10.5.0.zip
cd JavaSTICS-10.5.0-STICS-10.5.0
```

### Lancement

**Interface graphique :**

```bash
java -jar JavaStics.exe
```

**Ligne de commande :**

```bash
java -jar JavaSticsCmd.exe [options]
```

## Utilisation en ligne de commande

### Options disponibles

| Option | Description | Exemple |
|--------|-------------|---------|
| `-h`, `--help` | Affiche l'aide | `java -jar JavaSticsCmd.exe --help` |
| `-v`, `--verbose` | Mode verbose (logs complets) | `java -jar JavaSticsCmd.exe -v --run example wheat` |
| `-d`, `--debug` | Mode debug | `java -jar JavaSticsCmd.exe -d --run example wheat` |
| `-V`, `--version` | Affiche les versions | `java -jar JavaSticsCmd.exe --version` |
| `--run [workspace]` | Lance toutes les USMs du workspace | `java -jar JavaSticsCmd.exe --run example` |
| `--run [workspace] [USM1] [USM2]...` | Lance des USMs spécifiques | `java -jar JavaSticsCmd.exe --run example wheat maize` |
| `--run-successive [workspace] [USM1] [USM2]...` | Lance les USMs successivement | `java -jar JavaSticsCmd.exe --run-successive example demo_Wheat1 demo_BareSoil2` |
| `--generate-txt [workspace] [USM]` | Génère les fichiers texte STICS | `java -jar JavaSticsCmd.exe --generate-txt example wheat` |

### Exemples concrets

```bash
# Se placer dans le répertoire JavaSTICS
cd JavaSTICS-10.5.0-STICS-10.5.0

# Lancer tous les USMs du répertoire example
java -jar JavaSticsCmd.exe --run example

# Lancer un USM spécifique (ex: wheat)
java -jar JavaSticsCmd.exe --run example wheat

# Lancer plusieurs USMs
java -jar JavaSticsCmd.exe --run example wheat maize SugarCane

# Lancer successivement plusieurs USMs
java -jar JavaSticsCmd.exe --run-successive example demo_Wheat1 demo_BareSoil2 demo_maize3

# Générer les fichiers texte STICS (pour usage sans JavaSTICS)
java -jar JavaSticsCmd.exe --generate-txt example wheat

# Mode verbose
java -jar JavaSticsCmd.exe --verbose --run example wheat
```

## Structure des dossiers

```
JavaSTICS-10.5.0-STICS-10.5.0/
├── JavaStics.exe          # Interface graphique
├── JavaSticsCmd.exe      # Ligne de commande
├── bin/                   # JRE intégré (Windows)
├── config/               # Configuration globale
├── default/              # Valeurs par défaut
├── doc/                  # Documentation
│   ├── JavaStics_documentation.html
│   └── RELEASE_NOTES.md
├── example/              # Exemples de simulations (workspace)
│   ├── usms.xml          # Liste des USMs
│   ├── *.ini             # Fichiers d'initialisation
│   ├── *_tec.xml         # Fichiers techniques (gestion)
│   ├── *_sta.xml         # Fichiers stations
│   ├── *.clim            # Données climatiques
│   └── sols.xml          # Données de sol
├── logs/                 # Fichiers de logs
├── plant/                # Paramètres des plantes
└── evaluations/          # Évaluations
```

## Création d'un nouveau workspace

### Via l'interface graphique

1. Lancer `java -jar JavaStics.exe`
2. Menu **File** → **New workspace**
3. Choisir le répertoire de destination
4. Cliquer **Open**

### Structure d'un workspace

Un workspace doit contenir :

| Fichier | Description |
|---------|-------------|
| `usms.xml` | Liste des USMs |
| `*_ini.xml` | Initialisation du système |
| `*_tec.xml` | Techniques culturales |
| `*_sta.xml` | Paramètres de la station |
| `*.clim` | Données climatiques |
| `sols.xml` | Paramètres du sol |

## Comprendre les USMs

Une **USM** (Unit of Simulation) est définie par :

- **Climat** : Données météorologiques (fichier `.clim`)
- **Sol** : Paramètres du sol (référence dans `sols.xml`)
- **Gestion** : Pratiques culturales (fichier `_tec.xml`)
- **Initialisation** : État initial du système (`_ini.xml`)

### Étapes phenologiques STICS

| Code | Phase | Description |
|------|-------|-------------|
| SNU | Végétatif | Sol nu |
| PLT | Végétatif | Semis/Plantation |
| LEV | Végétatif | Levée/Bourgeonnement |
| DOR | Végétatif | Début dormance |
| AMF | Végétatif | Croissance maximale feuilles |
| DRP | Reproductif | Début remplissage |
| LAX | Végétatif | LAI maximum |
| SEN | Végétatif | Début sénescence |

## Fichiers de sortie

Après une simulation, les fichiers générés :

```
workspace/
├── *.out         # Sorties principales
├── *.xls/.xlsx   # Format Excel (si configuré)
└── mod_*.sti     # Fichiers STICS binaires
```

## Interface graphique - Menu principal

- **File** : Choisir/créer un workspace
- **Model inputs** : Voir et modifier les fichiers d'entrée
- **Running model** : Lancer les simulations
- **Model outputs** : Visualiser les résultats
- **Observations** : Traiter les données observées
- **Tools** : Outils supplémentaires
- **Help** : Version et aide

## Pour utiliser STICS sans JavaSTICS

Pour lancer STICS directement (sans l'interface JavaSTICS), il faut d'abord générer les fichiers texte :

```bash
java -jar JavaSticsCmd.exe --generate-txt mon_workspace ma_usm
```

Puis lancer l'exécutable STICS directement avec les fichiers `.txt`, `.sti`, `.sol` et `.usm` générés.

## Documentation supplémentaire

- Documentation complète : `doc/JavaStics_documentation.html`
- Notes de version : `doc/RELEASE_NOTES.md`
- Site web : <https://stics.inrae.fr/>

## variables for the meteo files of stics, in the order of columns

column 1: name of weather file
column 2: year
column 3: month
column 4: day in month
column 5: Julian day
column 6: minimum temperature (degrees C)
column 7: maximum temperature (degrees C)
column 8: global radiation (MJ m-2 j-1)
column 9: Penman PET (mm j-1)
column 10: rainfall (mm j-1)
column 11: wind (m s-1)
column 12: vapour pressure (mbars)
column 13: CO2 content(ppm)
