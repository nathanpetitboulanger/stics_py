# Guide : Simulation STICS Sans Interface Graphique

Ce guide explique comment réaliser une simulation STICS de A à Z **sans utiliser la GUI (JavaStics.exe)**.

## Résumé des étapes

1. Préparer le workspace avec tous les fichiers d'entrée
2. Lancer la simulation avec JavaSticsCmd.exe (CLI)
3. Récupérer et analyser les résultats

---

## Étape 1 : Structure du Workspace

Un workspace STICS doit contenir ces fichiers obligatoires :

| Fichier | Description | Format |
|---------|-------------|--------|
| `usms.xml` | Définition des USMs (Unités de Simulation) | XML |
| `sols.xml` | Profils de sol | XML |
| `*_tec.xml` | Itinéraires techniques (pratiques culturales) | XML |
| `*_ini.xml` | Initialisation du système sol-plante | XML |
| `*_sta.xml` | Paramètres de station météo | XML |
| `*.clim` ou `*.annee` | Données climatiques journalières | Texte |
| `plant/*_plt.xml` | Paramètres des plantes | XML (dans dossier `plant/`) |

---

## Étape 2 : Créer/Modifier les fichiers d'entrée

### 2.1 Fichier usms.xml (obligatoire)

Définit une ou plusieurs USMs. Exemple minimal pour du blé :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<usms version="10.0">
  <usm nom="mon_ble">
    <!-- Dates de simulation (jours julien) -->
    <datedebut>1</datedebut>      <!-- Début : 1er janvier -->
    <datefin>365</datefin>        <!-- Fin : 31 décembre -->
    
    <!-- Fichiers d'entrée -->
    <finit>mon_ble_ini.xml</finit>           <!-- Initialisation -->
    <nomsol>mon_sol</nomsol>                  <!-- Nom du sol dans sols.xml -->
    <fstation>ma_station_sta.xml</fstation>  <!-- Station météo -->
    <fclim1>mon_climat.2023</fclim1>        <!-- Fichier climat année 1 -->
    <fclim2>mon_climat.2023</fclim2>        <!-- Fichier climat année 2 -->
    
    <!-- Options -->
    <culturean>1</culturean>      <!-- 1 = 1 an, 2 = 2 ans -->
    <nbplantes>1</nbplantes>      <!-- 1 = monoculture -->
    <codesimul>0</codesimul>      <!-- 0 = simulation normale -->
    
    <!-- Définition de la plante -->
    <plante dominance="1">
      <fplt>../plant/wheat_plt.xml</fplt>    <!-- Paramètres plante -->
      <ftec>mon_ble_tec.xml</ftec>           <!-- Itinéraire technique -->
      <flai>null</flai>                      <!-- LAI forcé (optionnel) -->
      <fobs>null</fobs>                      <!-- Observations (optionnel) -->
    </plante>
  </usm>
</usms>
```

### 2.2 Fichier sols.xml (obligatoire)

Définit un ou plusieurs profils de sol. Exemple avec 3 horizons :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<sols version="10.0">
  <sol nom="mon_sol">
    <!-- Propriétés globales -->
    <param format="real" nom="argi">25.0</param>       <!-- % argile -->
    <param format="real" nom="norg">1.5</param>       <!-- % matière organique -->
    <param format="real" nom="profhum">30.0</param>   <!-- Profondeur d'humification -->
    <param format="real" nom="calc">0.0</param>       <!-- % CaCO3 -->
    <param format="real" nom="pH">7.0</param>         <!-- pH -->
    <param format="real" nom="albedo">0.18</param>    <!-- Albedo -->
    
    <!-- Options -->
    <option choix="2" nom="pebbles" nomParam="codecailloux">
      <choix code="1" nom="yes"/><choix code="2" nom="no"/>
    </option>
    <option choix="2" nom="nitrification" nomParam="codenitrif">
      <choix code="1" nom="yes"/><choix code="2" nom="no"/>
    </option>
    
    <!-- Tableau des horizons (max 5) -->
    <tableau_entete nb_colonnes="8">
      <colonne nom="epc"/>       <!-- Épaisseur (cm) -->
      <colonne nom="HCCF"/>      <!-- Humidité à capacité champ (%) -->
      <colonne nom="HMINF"/>     <!-- Humidité au point de flétrissement (%) -->
      <colonne nom="DAF"/>       <!-- Densité apparente -->
      <colonne nom="cailloux"/>  <!-- % cailloux -->
      <colonne nom="typecailloux"/>
      <colonne nom="infil"/>     <!-- Infiltrabilité -->
      <colonne nom="epd"/>
    </tableau_entete>
    
    <!-- Horizon 1 (0-30 cm) -->
    <tableau nb_colonnes="8" nom="layer 1">
      <colonne nom="epc">30.00</colonne>
      <colonne nom="HCCF">35.00</colonne>
      <colonne nom="HMINF">18.00</colonne>
      <colonne nom="DAF">1.30</colonne>
      <colonne nom="cailloux">0.00</colonne>
      <colonne nom="typecailloux">1</colonne>
      <colonne nom="infil">50.00</colonne>
      <colonne nom="epd">10</colonne>
    </tableau>
    
    <!-- Horizon 2 (30-60 cm) -->
    <tableau nb_colonnes="8" nom="layer 2">
      <colonne nom="epc">30.00</colonne>
      <colonne nom="HCCF">32.00</colonne>
      <colonne nom="HMINF">16.00</colonne>
      <colonne nom="DAF">1.35</colonne>
      <colonne nom="cailloux">0.00</colonne>
      <colonne nom="typecailloux">1</colonne>
      <colonne nom="infil">50.00</colonne>
      <colonne nom="epd">10</colonne>
    </tableau>
    
    <!-- Horizon 3 (60-100 cm) -->
    <tableau nb_colonnes="8" nom="layer 3">
      <colonne nom="epc">40.00</colonne>
      <colonne nom="HCCF">28.00</colonne>
      <colonne nom="HMINF">12.00</colonne>
      <colonne nom="DAF">1.40</colonne>
      <colonne nom="cailloux">0.00</colonne>
      <colonne nom="typecailloux">1</colonne>
      <colonne nom="infil">50.00</colonne>
      <colonne nom="epd">10</colonne>
    </tableau>
  </sol>
</sols>
```

### 2.3 Fichier d'initialisation (*_ini.xml)

État initial du système au début de la simulation :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<initialisations version="10.0">
  <nbplantes>1</nbplantes>
  
  <plante dominance="1">
    <stade0>snu</stade0>        <!-- Stade initial : sol nu -->
    <lai0>0.0</lai0>           <!-- LAI initial -->
    <magrain0>0.0</magrain0>   <!-- Masse grain initial -->
    <zrac0>0.0</zrac0>         <!-- Profondeur racinaire -->
    <option choix="2" nom="Simulation of Nitrogen and Carbon reserves" nomParam="code_acti_reserve">
      <choix code="2" nom="no">
        <masec0>0.0</masec0>
        <QNplante0>0.0</QNplante0>
        <restemp0>0.0</restemp0>
      </choix>
    </option>
    <densinitial>
      <horizon nh="1">0.0</horizon>
      <horizon nh="2">0.0</horizon>
      <horizon nh="3">0.0</horizon>
    </densinitial>
  </plante>
  
  <sol>
    <Hinitf>                    <!-- Humidité initiale par horizon -->
      <horizon nh="1">20.0</horizon>
      <horizon nh="2">25.0</horizon>
      <horizon nh="3">30.0</horizon>
    </Hinitf>
    <NO3initf>                  <!-- Nitrates initiaux (kg/ha) -->
      <horizon nh="1">10.0</horizon>
      <horizon nh="2">5.0</horizon>
      <horizon nh="3">2.0</horizon>
    </NO3initf>
    <NH4initf>                  <!-- Ammonium initial -->
      <horizon nh="1">0.0</horizon>
      <horizon nh="2">0.0</horizon>
      <horizon nh="3">0.0</horizon>
    </NH4initf>
  </sol>
  
  <snow>
    <Sdepth0>0.0</Sdepth0>      <!-- Épaisseur neige -->
    <Sdry0>0.0</Sdry0>          <!-- Masse neige sèche -->
    <Swet0>0.0</Swet0>          <!-- Masse neige humide -->
    <ps0>0.0</ps0>              <!-- Densité neige -->
  </snow>
</initialisations>
```

### 2.4 Fichier station (*_sta.xml)

Paramètres de la station météorologique :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<fichiersta version="10.0">
  <formalisme nom="climate">
    <!-- Localisation -->
    <param format="real" nom="latitud">43.5</param>    <!-- Latitude (°) -->
    <param format="real" nom="altistation">150</param> <!-- Altitude (m) -->
    <param format="real" nom="patm">1013</param>       <!-- Pression atmosphérique -->
    
    <!-- Calcul de l'ETP -->
    <option choix="1" nom="Penman calculation" nomParam="codeetp">
      <choix code="1" nom="calculated">
        <option choix="1" nom="calculation of ETP" nomParam="codaltitude">
          <choix code="1" nom="computed from altitude"/>
        </option>
      </choix>
    </option>
    
    <!-- Autres options -->
    <param format="real" nom="alpharef">0.18</param>   <!-- Albedo de référence -->
    <param format="real" nom="coefwind">0.13</param>  <!-- Coefficient de vent -->
  </formalisme>
</fichiersta>
```

### 2.5 Fichier technique (*_tec.xml)

Définit les pratiques culturales. Exemple minimal :

```xml
<?xml version="1.0" encoding="UTF-8"?>
<fichiertec version="10.0">
  <!-- Apport de résidus (optionnel) -->
  <formalisme nom="supply of organic residues">
    <ta nb_interventions="0" nom="interventions">
      <ta_entete nb_colonnes="7">
        <colonne nom="julres"/><colonne nom="coderes"/><colonne nom="qres"/>
        <colonne nom="Crespc"/><colonne nom="CsurNres"/>
        <colonne nom="Nminres"/><colonne nom="eaures"/>
      </ta_entete>
    </ta>
  </formalisme>
  
  <!-- Travail du sol -->
  <formalisme nom="soil tillage">
    <ta nb_interventions="1" nom="interventions">
      <ta_entete nb_colonnes="3">
        <colonne nom="jultrav"/><colonne nom="profres"/><colonne nom="proftrav"/>
      </ta_entete>
      <intervention nb_colonnes="3">
        <colonne nom="jultrav">280</colonne>      <!-- Jour julien -->
        <colonne nom="profres">0.00</colonne>
        <colonne nom="proftrav">25.00</colonne>   <!-- Profondeur (cm) -->
      </intervention>
    </ta>
  </formalisme>
  
  <!-- Semis -->
  <formalisme nom="sowing">
    <param format="integer" nom="iplt0">298</param>     <!-- Date semis (j julien) -->
    <param format="real" nom="profsem">4.0</param>      <!-- Profondeur semis -->
    <param format="real" nom="densitesem">250</param>   <!-- Densité (pl/m²) -->
    <param format="integer" nom="variete">1</param>     <!-- Numéro variété -->
  </formalisme>
  
  <!-- Fertilisation -->
  <formalisme nom="fertilization">
    <ta nb_interventions="2" nom="interventions">
      <ta_entete nb_colonnes="9">
        <colonne nom="julapN"/><colonne nom="codefaN"/>
        <colonne nom="QtotN"/><colonne nom="formeN"/><colonne nom="deniN"/>
        <colonne nom="profN"/><colonne nom="resN"/><colonne nom="codeN"/>
        <colonne nom="CsurN"/>
      </ta_entete>
      <intervention nb_colonnes="9">
        <colonne nom="julapN">300</colonne>      <!-- Date -->
        <colonne nom="codefaN">1</colonne>
        <colonne nom="QtotN">80</colonne>        <!-- Quantité N (kg/ha) -->
        <colonne nom="formeN">1</colonne>        <!-- Forme : 1=NH4NO3 -->
        <colonne nom="deniN">1</colonne>
        <colonne nom="profN">5.0</colonne>       <!-- Profondeur -->
        <colonne nom="resN">0</colonne>
        <colonne nom="codeN">1</colonne>
        <colonne nom="CsurN">0</colonne>
      </intervention>
    </ta>
  </formalisme>
  
  <!-- Irrigation (optionnel) -->
  <formalisme nom="irrigation">
    <param format="real" nom="effirr">1.0</param>
    <option choix="2" nom="automatic calculation" nomParam="codecalirrig">
      <choix code="2" nom="no">
        <ta nb_interventions="0" nom="interventions">
          <ta_entete nb_colonnes="3">
            <colonne nom="julirrig"/><colonne nom="dosirrig"/><colonne nom="codeirrig"/>
          </ta_entete>
        </ta>
      </choix>
    </option>
  </formalisme>
  
  <!-- Récolte -->
  <formalisme nom="harvest">
    <param format="integer" nom="irecolte">2</param>   <!-- Type récolte -->
    <param format="integer" nom="irecoltepred">2</param>
    <param format="integer" nom="julfauche">200</param> <!-- Date (optionnel) -->
  </formalisme>
</fichiertec>
```

### 2.6 Données climatiques (*.clim ou *.annee)

Format : fichier texte avec 9 colonnes :

```
Station  Annee  Mois  Jour  JourJulien  RG(MJ/m²)  Tmin(°C)  Tmax(°C)  Pluie(mm)  ETP(mm)  Vent(m/s)  HRMatin(%)  HRMidi(%)
```

Exemple :

```
Auzeville  2023  1  1  1  5.2  -2.0  8.0  0.0  0.8  2.1  85  65
Auzeville  2023  1  2  2  6.1  -1.5  9.5  2.0  1.2  3.2  90  70
Auzeville  2023  1  3  3  4.8  0.0  7.0  5.5  0.5  1.8  95  80
```

---

## Étape 3 : Lancer la simulation

### Méthode 1 : Avec JavaSticsCmd.exe (recommandée)

Se placer dans le répertoire JavaSTICS :

```bash
cd /home/nathan/stics/JavaSTICS-10.5.0-STICS-10.5.0
```

**Lancer toutes les USMs d'un workspace :**

```bash
java -jar JavaSticsCmd.exe --run mon_workspace
```

**Lancer des USMs spécifiques :**

```bash
java -jar JavaSticsCmd.exe --run mon_workspace mon_ble mon_mais
```

**Lancer des USMs en succession (rotation) :**

```bash
java -jar JavaSticsCmd.exe --run-successive mon_workspace ble_2023 jachere_2024
```

**Mode verbose (pour debug) :**

```bash
java -jar JavaSticsCmd.exe --verbose --run mon_workspace mon_ble
```

### Méthode 2 : Avec le moteur Fortran directement

Pour utiliser `stics_modulo` directement (sans Java), il faut d'abord générer les fichiers texte :

```bash
# 1. Générer les fichiers texte STICS
cd /home/nathan/stics/JavaSTICS-10.5.0-STICS-10.5.0
java -jar JavaSticsCmd.exe --generate-txt mon_workspace mon_ble

# 2. Se déplacer dans le répertoire généré
cd mon_workspace/mon_ble_txt/

# 3. Lancer le moteur Fortran
../../bin/stics_modulo
```

---

## Étape 4 : Récupérer les résultats

Après une simulation, les fichiers suivants sont créés dans le workspace :

| Fichier | Description |
|---------|-------------|
| `mod_*.sti` | Sorties journalières (binaires) |
| `rap_*.sti` | Rapport de bilan (binaires) |
| `prof_*.sti` | Profils de sol (binaires) |
| `*.out` | Sorties en format texte (colonnes) |
| `history_*.sti` | Historique des paramètres |

**Pour convertir les fichiers binaires en texte :**

Les fichiers `.sti` sont binaires. Pour les lire, utilisez l'interface graphique ou développez un script de lecture.

Les fichiers `.out` sont directement lisibles :

```bash
# Afficher les premières lignes
head -20 mon_ble.out

# Colonnes principales : jour, LAI, biomasse, etc.
```

---

## Exemple Complet : Simulation de Blé

### 1. Créer la structure

```bash
mkdir -p /home/nathan/stics/mon_simulation
cd /home/nathan/stics/mon_simulation
```

### 2. Créer les fichiers (voir modèles ci-dessus)

- `usms.xml`
- `sols.xml`
- `ble_ini.xml`
- `ble_tec.xml`
- `ma_station_sta.xml`
- `climat.2023`

### 3. Vérifier les liens symboliques vers les plantes

```bash
# Créer un lien vers le dossier plant
cd /home/nathan/stics/mon_simulation
ln -s ../JavaSTICS-10.5.0-STICS-10.5.0/plant plant
```

### 4. Lancer la simulation

```bash
cd /home/nathan/stics/JavaSTICS-10.5.0-STICS-10.5.0
java -jar JavaSticsCmd.exe --run /home/nathan/stics/mon_simulation mon_ble
```

### 5. Vérifier les résultats

```bash
cd /home/nathan/stics/mon_simulation
ls -la *.out *.sti
```

---

## Variables de sortie principales

Les principales variables à suivre (dans les fichiers `.out`) :

| Variable | Description | Unité |
|----------|-------------|-------|
| `jul` | Jour julien | jour |
| `lai` | Indice de surface foliaire | m²/m² |
| `masec` | Masse sèche aérienne | t/ha |
| `mafruit` | Masse des fruits/récolte | t/ha |
| `zrac` | Profondeur racinaire | cm |
| `resmes` | Réserve utile du sol | mm |
| `et` | Évapotranspiration | mm/jour |
| `drain` | Drainage | mm/jour |
| `azomes` | Azote minéral dans le sol | kg/ha |
| `QNplante` | Azote dans la plante | kg/ha |
| `swfac` | Facteur de stress hydrique | 0-1 |
| `inn` | Indice de nutrition azotée | 0-1 |

---

## Dépannage

### Erreur : "Workspace not found"

Vérifiez que le chemin vers le workspace est correct et absolu.

### Erreur : "USM not found"

Vérifiez que l'USM est bien définie dans `usms.xml`.

### Erreur : Fichier manquant

Vérifiez que tous les fichiers référencés dans `usms.xml` existent :
- `<finit>` → fichier d'initialisation
- `<nomsol>` → nom du sol dans `sols.xml`
- `<fstation>` → fichier station
- `<fclim1/2>` → fichiers climat
- `<fplt>` → fichier plante
- `<ftec>` → fichier technique

### Simulation qui échoue sans message

Lancez en mode verbose :
```bash
java -jar JavaSticsCmd.exe --verbose --run workspace usm
```

Vérifiez les logs dans le dossier `logs/`.

---

## Références

- Documentation : `JavaSTICS-10.5.0-STICS-10.5.0/doc/JavaStics_documentation.html`
- Variables de sortie : `JavaSTICS-10.5.0-STICS-10.5.0/config/outputs.csv`
- Paramètres d'entrée : `JavaSTICS-10.5.0-STICS-10.5.0/config/inputs.csv`
- Site officiel : https://stics.inrae.fr/
