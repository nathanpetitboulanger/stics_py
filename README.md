# z STICS - Simulateur mulTIdisciplinaire pour les Cultures Standard

> Version : **JavaSTICS 10.5.0 / STICS 10.5.0**
> Developpeur : **INRAE** (Institut national de recherche pour l'agriculture, l'alimentation et l'environnement)
> Licence : CeCILL-B
> Site officiel : <https://stics.inrae.fr/>

## Presentation

**STICS** (Simulateur mulTIdisciplinaire pour les Cultures Standard) est un modele de culture sol-plante developpe par INRAE. Il simule jour par jour le comportement du systeme sol-plante-atmosphere en prenant en compte :

- **Croissance et developpement des cultures** (biomasse, LAI, phenologie, rendement)
- **Bilan hydrique du sol** (evaporation, transpiration, drainage, remontees capillaires)
- **Bilan azote** (mineralisation, lixiviation, absorption, fertilisation)
- **Bilan carbone** (residus de culture, matiere organique, humification)
- **Stresses** hydriques, azotes et thermiques
- **Cultures associees et intercultures** (systemes de cultures plurispecifiques)
- **Cultures perennes** (vigne, miscanthus, luzerne) avec gestion des reserves C/N
- **Effet du CO2 atmospherique** sur la photosynthese

Le modele fonctionne au pas de temps journalier et integre des formalismes pour la neige, le microclimat, les cultures sous abri, et le changement climatique.

**JavaSTICS** est l'interface Java qui encapsule le moteur Fortran `stics_modulo` et fournit :

- Une **interface graphique** (JavaStics.exe) pour la creation et la modification des USMs, le lancement de simulations et la visualisation des resultats
- Une **interface en ligne de commande** (JavaSticsCmd.exe) pour l'automatisation et les traitements par lots

---

## Architecture du systeme

```
stics/
├── README.md                              # Ce fichier
├── AGENT.md                               # Guide d'utilisation rapide
├── sols.xml                               # Fichier de sol personnalise (Auz_TO)
├── JavaSTICS-10.5.0-STICS-10.5.0/         # Distribution complete
│   ├── JavaStics.exe                      # Interface graphique (jar executable)
│   ├── JavaSticsCmd.exe                   # Interface CLI (jar executable)
│   ├── bin/                               # Executables natifs et JRE
│   │   ├── stics_modulo(.exe)             # Moteur de simulation Fortran
│   │   ├── ajustJavaStics(.exe)           # Utilitaire d'ajustement
│   │   └── jre17/                         # Java Runtime Environment 17
│   ├── config/                            # Configuration globale du modele
│   │   ├── param_gen.xml                  # Parametres generaux du modele
│   │   ├── param_newform.xml              # Options des nouveaux formalismes
│   │   ├── var.mod                         # Variables de sortie par defaut
│   │   ├── var.def                         # Definitions des variables de sortie
│   │   ├── outputs.csv                    # Liste complete des variables de sortie (~813 variables)
│   │   ├── inputs.csv                     # Liste complete des parametres d'entree (~1696 parametres)
│   │   ├── internal_variables.csv          # Variables internes du modele
│   │   ├── profil.csv                     # Variables de profil de sol
│   │   ├── prof.mod                        # Variables de profil par defaut
│   │   ├── rap.mod                         # Variables de rapport par defaut
│   │   └── interpolation_lai.def          # Parametres d'interpolation du LAI
│   ├── default/                           # Donnees par defaut (USM maïs)
│   │   ├── usms.xml                       # Definition de l'USM maïs
│   │   ├── sols.xml                        # Sol par defaut (solmais)
│   │   ├── Mais_tec.xml                   # Itineraire technique maïs
│   │   ├── mais_ini.xml                   # Initialisation maïs
│   │   ├── climaisj_sta.xml               # Station meteo
│   │   ├── climaisj.1996                  # Donnees climatiques
│   │   ├── corn_plt.xml → ../plant/        # Reference plante
│   │   ├── mais.lai                        # LAI observe (interpolation)
│   │   ├── maize.obs                       # Donnees observees
│   │   ├── var.mod / prof.mod / rap.mod   # Sorties par defaut
│   │   └── ...                            
│   ├── example/                           # Workspace d'exemples (~350 fichiers)
│   │   ├── usms.xml                       # Liste de toutes les USMs
│   │   ├── *_tec.xml                      # Itineraires techniques
│   │   ├── *_ini.xml                      # Fichiers d'initialisation
│   │   ├── *_sta.xml                      # Parametres de station meteo
│   │   ├── *.obs                           # Donnees observees
│   │   ├── *.lai                           # LAI forces
│   │   ├── sols.xml                        # Profile de sols
│   │   └── ...                            
│   ├── plant/                             # Parametres plantes (50+ especes/varietes)
│   │   ├── corn_plt.xml                   # Maïs
│   │   ├── wheat_plt.xml                  # Ble tendre
│   │   ├── DurumWheat_*.xml               # Ble dur (9 varietes)
│   │   ├── proto_sunflower_plt.xml        # Tournesol
│   │   ├── proto_soybean_plt.xml          # Soja
│   │   ├── proto_potato_plt.xml           # Pomme de terre
│   │   ├── proto_sugarcane_plt.xml        # Canne a sucre
│   │   ├── vine_*.xml                     # Vigne (7 varietes/clones)
│   │   ├── proto_banana_plt.xml           # Bananier
│   │   ├── proto_rice_plt.xml             # Riz
│   │   ├── Miscanthus_plt.xml             # Miscanthus (perenne)
│   │   ├── proto_alfalfa_plt.xml          # Luzerne (perenne)
│   │   ├── *_CoverCrop_plt.xml            # Cultures intermediaires (moutarde, seigle, etc.)
│   │   └── baresoil_plt.xml               # Sol nu
│   ├── doc/                               # Documentation
│   │   ├── JavaStics_documentation.html    # Documentation complete HTML
│   │   ├── RELEASE_NOTES.md               # Notes de version detaillees
│   │   ├── Licenses/JavaSTICS_LICENSE.txt # Licence CeCILL-B
│   │   └── interpolation_lai.pdf           # Documentation LAI
│   ├── evaluations/                        # Rapports d'evaluation
│   ├── logs/                               # Fichiers de log
│   ├── example_batch.sh                   # Script d'exemple Linux
│   └── example_batch.bat                  # Script d'exemple Windows
```

---

## Concepts fondamentaux

### USM (Unite de Simulation)

L'USM est l'unite de base d'une simulation. Elle regroupe l'ensemble des donnees d'entree necessaires pour executer une simulation STICS. Chaque USM est definie dans `usms.xml` et reference :

| Element | Fichier | Description |
|---------|---------|-------------|
| **Plante** | `*_plt.xml` | Parametres varietes et phenologiques (croissance, developpement, rendement) |
| **Itineraire technique** | `*_tec.xml` | Pratiques culturales (semis, irrigation, fertilisation, residus, travail du sol) |
| **Station meteo** | `*_sta.xml` | Parametres de la station (latitude, altitude, calcul ET, neige) |
| **Initialisation** | `*_ini.xml` | Etat initial du systeme sol-plante-neige |
| **Climat** | `*.clim` ou `*.[annee]` | Donnees meteo journalieres (Tmin, Tmax, RG,ETP, precipev, vent, humidite) |
| **Sol** | `sols.xml` | Parametres du sol (texture, horizons, propriétés hydriques) |
| **LAI observe** | `*.lai` | Donnees de LAI force ou pour interpolation |
| **Observations** | `*.obs` | Donnees observees pour evaluation/optimisation |

```xml
<!-- Exemple de definition d'USM -->
<usm nom="maize">
  <datedebut>112</datedebut>           <!-- Jour de debut (jour julien) -->
  <datefin>360</datefin>              <!-- Jour de fin -->
  <finit>mais_ini.xml</finit>         <!-- Fichier d'initialisation -->
  <nomsol>solmais</nomsol>            <!-- Nom du profil de sol -->
  <fstation>climaisj_sta.xml</fstation><!-- Station meteo -->
  <fclim1>climaisj.1996</fclim1>     <!-- Fichier climat annee 1 -->
  <fclim2>climaisj.1996</fclim2>     <!-- Fichier climat annee 2 -->
  <culturean>1</culturean>            <!-- 1 ou 2 ans -->
  <nbplantes>1</nbplantes>            <!-- 1 ou 2 cultures (associees) -->
  <codesimul>0</codesimul>            <!-- 0=culture forcee, 1=culture forcee+lai -->
  <plante dominance="1">
    <fplt>corn_plt.xml</fplt>         <!-- Parametres plante -->
    <ftec>Mais_tec.xml</ftec>         <!-- Itineraire technique -->
    <flai>mais.lai</flai>             <!-- LAI observe -->
    <fobs>maize.obs</fobs>            <!-- Observations -->
  </plante>
</usm>
```

### Workspace

Un **workspace** est un repertoire contenant un ensemble complet de fichiers pour lancer des simulations. Il doit inclure :

- `usms.xml` : definition de toutes les USMs
- `sols.xml` : un ou plusieurs profils de sol
- Les fichiers `_tec.xml`, `_ini.xml`, `_sta.xml`, `.obs`, `.lai` references par les USMs
- Les fichiers climatiques (`.clim` ou `*.annee`)

Le workspace `default/` contient l'USM maïs, et `example/` contient un jeu d'exemples complet avec de nombreuses especes.

---

## Parametres du modele

### Parametres generaux (`param_gen.xml`)

Regroupe les options globales de simulation (~707 lignes) organisees en formalismes :

| Formalisme | Exemples d'options |
|-----------|-------------------|
| Options de simulation | Stress azote, stress hydrique, profils lisses |
| Developpement phenologique | Calcul des degres-jours, vernalisation, photoperiodisme |
| Croissance et rendement | Alloc. assimilats, indice de recolte, stress |
| Feuillage | LAI, senescence, densite foliaire |
| Racines | Croissance, distribution, mortalite |
| Eau et azote du sol | Evaporation, drainage, remontees capillaires, nitrification |
| Residus et matiere organique | Humification, decomposition, incorporation |
| Neige | Module de neige (3 modeles) |
| Microclimat | Temperature sous abri, rayonnement net |

### Parametres plante (`*_plt.xml`)

Chaque fichier plante (~1500-2000 lignes) contient tous les parametres varietes :

- **Identification** : code plante, monocot/dicot
- **Phenologie** : tempere minimum/maximum, stages de developpement, vernalisation, Dormance
- **Croissance** : efficience rayonnement, conversion, allocation, indice de recolte
- **Feuillage** : LAI, senescence, densite foliaire
- **Racines** : vitesse de croissance, allocation, profondeur maximale
- **Azote** : courbes de dilution, absorption, fixation
- **Stress** : tolerances hydriques et azotees
- **Varietes** : parametres specifiques par variete

### Parametres sol (`sols.xml`)

Chaque profil de sol definit :

- **Proprietes globales** : argile (`argi`), matiere organique (`norg`), pH, CaCO3, profondeur d'humification, albedo
- **Options** : cailloux, macroporosite, fentes de dessication, drainage, remontees capillaires, nitrification, denitrification
- **Horizons** (jusqu'a 5 couches) : epaisseur (`epc`), humidite capacite (`HCCF`), humidite flétrissement (`HMINF`), densite apparente (`DAF`), cailloux, infiltrabilite

### Parametres techniques (`*_tec.xml`)

Definit les pratiques culturales :

- **Apport de residus organiques** : type, quantite, C/N, profondeur d'incorporation
- **Travail du sol** : dates, profondeur
- **Semis** : date, densite, variete, profondeur
- **Fertilisation** : dates, quantite, type, localisation
- **Irrigation** : dates, doses, ou calcul automatique
- **Recolte** : date, type de recolte
- **Gestion des residus** : exportation, incorporation

### Station meteo (`*_sta.xml`)

Parametres de la station :

- **Geographie** : latitude, altitude, pression atmospherique
- **Calcul ET** : Penman (lecture ou calcul), Shuttleworth-Wallace, Priestley-Taylor
- **Microclimat** : albedo, coefficient d'aerodynamique, calcul temperature culture
- **Neige** : selection du modele de neige et ses parametres
- **Changement climatique** : option CO2 et altitude

### Fichier d'initialisation (`*_ini.xml`)

Etat initial du systeme au debut de la simulation :

- **Plante** : stade initial, LAI, biomasse, reserves (C/N)
- **Sol** : humidite initiale par horizon (Hinitf), nitrate (NO3initf), ammonium (NH4initf)
- **Neige** : profondeur, densite, humidite

---

## Utilisation

### Prerequis

- **Java 17+** (un JRE 17 est integre dans `bin/jre17/` pour Windows)
- **Systeme** : Linux, macOS, ou Windows

### Lancement de l'interface graphique

```bash
cd /home/nathan/stics/JavaSTICS-10.5.0-STICS-10.5.0
java -jar JavaStics.exe
```

### Lancement en ligne de commande

```bash
cd /home/nathan/stics/JavaSTICS-10.5.0-STICS-10.5.0

# Aide
java -jar JavaSticsCmd.exe --help

# Version
java -jar JavaSticsCmd.exe --version

# Lancer toutes les USMs d'un workspace
java -jar JavaSticsCmd.exe --run example

# Lancer des USMs specifiques
java -jar JavaSticsCmd.exe --run example wheat maize

# Lancer des USMs en succession (rotations)
java -jar JavaSticsCmd.exe --run-successive example demo_Wheat1 demo_BareSoil2

# Generer les fichiers texte STICS (pour usage direct du moteur Fortran)
java -jar JavaSticsCmd.exe --generate-txt example wheat

# Mode verbose/debug
java -jar JavaSticsCmd.exe --verbose --run example wheat
java -jar JavaSticsCmd.exe --debug --run example wheat
```

### Utilisation directe du moteur Fortran

```bash
# 1. Generer les fichiers texte depuis JavaSTICS
java -jar JavaSticsCmd.exe --generate-txt mon_workspace mon_usm

# 2. Lancer stics_modulo directement avec les fichiers genere
# (dans le repertoire genere contenant les fichiers .txt, .sti, .sol, .usm)
./bin/stics_modulo
```

---

## Etapes phenologiques STICS

| Code | Phase | Description |
|------|-------|-------------|
| SNU | Vegetatif | Sol nu (avant semis) |
| PLT | Vegetatif | Semis/Plantation |
| LEV | Vegetatif | Levee/Bourgeonnement |
| DOR | Vegetatif | Debut dormance (cultures perennes) |
| AMF | Vegetatif | Croissance maximale des feuilles |
| DRP | Productif | Debut remplissage des organes |
| LAX | Vegetatif | LAI maximum |
| SEN | Vegetatif | Debut senescence |
| MAT | Productif | Maturite |
| REC | Productif | Recolte |

---

## Fichiers de sortie

Apres une simulation STICS genere les fichiers suivants dans le workspace :

| Fichier | Description |
|---------|-------------|
| `mod_*.sti` | Sorties journalieres (variables definies dans `var.mod`) |
| `rap_*.sti` | Rapport de bilan (variables definies dans `rap.mod`) |
| `prof_*.sti` | Profils de sol (variables definies dans `prof.mod`) |
| `*.out` | Fichiers texte de sortie (format colonnes) |
| `history_*.sti` | Historique des parametres et options |
| `modhistory_*.sti` | Historique des modifications |

### Variables de sortie disponibles

Le fichier `config/outputs.csv` recense **813 variables de sortie**, notamment :

- **Bilan hydrique** : `et`, `esol`, `ep`, `drain`, `resmes`, `HR(n)`
- **Bilan azote** : `azomes`, `ammomes`, `QNplante`, `Qles`, `abso(n)`
- **Croissance** : `lai(n)`, `masec(n)`, `mafruit`, `zrac`
- **Stress** : `inn` (indice stress azote), `swfac` (stress hydrique)
- **Rendement** : `CNgrain`, `chargefruit`
- **Sol** : `AZnit(n)`, `AZamm(n)`, humidite par couche

Les variables de sortie sont selectionnees dans `var.mod`, `rap.mod` et `prof.mod`.

---

## Especes et varietes disponibles

Le repertoire `plant/` contient les parametres pour plus de **50 especes/varietes** :

| Categorie | Especes |
|-----------|---------|
| **Cereales** | Ble tendre, Ble dur (9 varietes), Orge, Mais, Riz, Sorgho |
| **Proteagineux** | Pois, Soja, Luzerne |
| **Oléagineux** | Tournesol, Colza |
| **Racines/tubercules** | Pomme de terre, Betterave sucriere, Radis, Manioc |
| **Cultures perennes** | Vigne (7 varietes/clones), Miscanthus, Luzerne, Timothy |
| **Fruits** | Banane, Fraise, Tomate |
| **Fibres** | Lin |
| **Cultures intermediaires** | Moutarde, Seigle, Avoine, Trefle, Vesce, Phaleole |
| **Special** | Sol nu (`baresoil`) |

---

## Architecture des fichiers XML

Tous les fichiers de parametres utilisent le format XML STICS v10.0 avec une structure commune :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<fichierXXX version="10.0">
  <formalisme nom="Nom du formalisme">
    <param format="real" max="2.0" min="0.0" nom="nomparam">1.50</param>
    <option choix="1" nom="Description de l'option" nomParam="codeOption">
      <choix code="1" nom="Option activee">
        <!-- sous-parametres -->
      </choix>
      <choix code="2" nom="Option desactivee"/>
    </option>
    <ta nb_interventions="N" nom="interventions">
      <ta_entete nb_colonnes="M">
        <colonne nom="col1"/>
      </ta_entete>
      <intervention nb_colonnes="M">
        <colonne nom="col1">valeur</colonne>
      </intervention>
    </ta>
  </formalisme>
</fichierXXX>
```

Les types de fichiers XML :

| Prefix | Type | Description |
|--------|------|-------------|
| `<fichierplt>` | Plante | Parametres de culture et variete |
| `<fichiertec>` | Technique | Pratiques culturales et gestion |
| `<fichiersta>` | Station | Parametres meteorologiques |
| `<initialisations>` | Init. | Etat initial sol-plante |
| `<usms>` | USMs | Liste des USMs |
| `<sols>` | Sols | Profils de sol |
| `<fichierpar>` | Parametres generaux | Options globales du modele |

---

## Donnees climatiques

Les fichiers climatiques journaliers contiennent les colonnes :

| Colonne | Variable | Unite |
|---------|----------|-------|
| 1 | Jour julien | jour |
| 2 | Rayonnement global | Mj.m-2 |
| 3 | Temperature minimale | degC |
| 4 | Temperature maximale | degC |
| 5 | Precipitations | mm |
| 6 | ETP Penman | mm |
| 7 | Vent | m.s-1 |
| 8 | Humidite de l'air matin | % |
| 9 | Humidite de l'air midi | % |

---

## Optimisation des parametres

JavaSTICS permet d'optimiser les parametres du modele en comparant les sorties simulees avec des donnees observees (fichiers `.obs`). L'interface graphique propose :

- Selection des parametres a optimiser
- Choix du criterie d'optimisation (SSQE, RMSE, etc.)
- Repetitions du processus d'optimisation
- Visualisation des resultats

L'executable `ajustJavaStics` (dans `bin/`) est l'utilitaire d'ajustement associe.

---

## Nouveautes de la version 10.5.0

- **Moteur STICS** : Correction du calcul d'approvisionnement en eau pour les cultures associees, calcul de la photoperiode, initialisations manquantes, calcul de rayonnement transmis
- **JavaSTICS** : Reecriture de composants en Java moderne, simplification du code XML
- **Pre-STICS** : Migration vers TypeScript, ajout d'un README
- **CI/CD** : Conteneur de developpement, split de la config GitLab CI
- **Documentation** : Amelioration de la documentation JavaSTICS et des notes de version

---

## Ressources

| Ressource | Emplacement |
|-----------|-------------|
| Documentation JavaSTICS | `doc/JavaStics_documentation.html` |
| Notes de version | `doc/RELEASE_NOTES.md` |
| Licence | `doc/Licenses/JavaSTICS_LICENSE.txt` |
| Bureau des evaluations | `evaluations/PerfEvaluationGrass.pdf` |
| Parametres d'entree | `config/inputs.csv` (~1696 parametres) |
| Variables de sortie | `config/outputs.csv` (~813 variables) |
| Parametres generaux | `config/param_gen.xml` |
| Nouveaux formalismes | `config/param_newform.xml` |
| Site officiel STICS | <https://stics.inrae.fr/> |
| Depot GitLab | <https://forgemia.inra.fr/stics-dev/modulostics> |

---

## Structure du projet local

```
/home/nathan/stics/
├── sols.xml                                        ← Profil de sol personnalise (Auz_TO)
├── JavaSTICS-10.5.0-STICS-10.5.0/                  ← Distribution complete
│   └── config/preferences.xml                       ← Workspace courant : example/
└── AGENT.md                                         ← Guide d'utilisation abrège
```

Le fichier `sols.xml` a la racine definit un profil de sol "**Auz_TO**" avec :

- Argile : 34.79%, Matiere organique : 0.092%, pH : 8.30, CaCO3 : 0.3%
- 5 horizons de 30 cm chacun (profondeur totale : 150 cm)
- Nitrification activee, denitrification activee
- Pas de cailloux, macroporosite, fentes ni drainage artificiel

Le workspace actif pointe vers `example/` (voir `config/preferences.xml`).

---

## Scripts d'automatisation

### `src/run_semis_soja.py` — Recherche de la date de semis optimale (soja)

Ce script fait varier la date de semis du soja sur une plage de jours juliens (par defaut 20 a 181) et lance une simulation STICS pour chaque date. Les resultats (rendement, biomasse, teneur en azote, etc.) sont exportes en CSV pour identifier la date de semis optimale.

**Workspace** : `soja_test/` (USM `soja`)

**Parametres ajustes dynamiquement pour chaque date de semis** :

| Parametre | Formule | Description |
|-----------|---------|-------------|
| `iplt0` | variable (20→181) | Date de semis |
| `jultrav` | `iplt0 - 1` | Labour la veille du semis |
| `datedebut` | `iplt0 - 10` | Debut simulation (warmup 10j) |
| `irecbutoir` | `iplt0 + 127` | Recolte butoir (cycle de 127j) |
| `datedeb_irrigauto` | `iplt0` | Debut irrigation automatique |
| `datefin_irrigauto` | `iplt0 + 127` | Fin irrigation automatique |
| `datefin` (usms) | `max(365, iplt0 + 157)` | Fin simulation (30j apres recolte) |

**Irrigation automatique** : le fichier technique `Soja_tec.xml` utilise l'irrigation automatique (`codecalirrig=1`) pilotee par le seuil de reserve utile (`ratiol=0.5`). STICS declenche une irrigation quand la reserve utile du sol descend sous 50%, entre le semis et la recolte butoir. Cela garantit un itineraire coherent quelle que soit la date de semis testee.

```bash
# Lancer les simulations
python src/run_semis_soja.py

# Resultats
ls data/resultats_semis_soja_*.csv
```
