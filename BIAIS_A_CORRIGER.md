# Biais méthodologiques - Recherche de la date optimale de semis du soja

Analyse de `src/run_semis_soja.py` et des fichiers de configuration associés.

---

## CRITIQUE

### 1. Photopériode désactivée (sensiphot=0)

- **Fichier** : `soja_test/proto_soybean_plt.xml` (variétés 1 et 2, lignes 477 et 569)
- **Problème** : Le soja est déclaré plante photopériodique (`codephot=1`) mais `sensiphot=0` pour les deux variétés, ce qui désactive totalement l'effet de la photopériode sur le développement. Le soja est l'une des cultures les plus sensibles à la durée du jour : la floraison est déclenchée par des jours courts. Sans cet effet, les semis précoces accumulent des degrés-jours sans correction photopériodique, et le cycle phénologique est faussé.
- **Impact** : La date optimale trouvée ne reflète pas l'interaction réelle entre date de semis et photopériode. Les semis précoces (avril) apparaîtront artificiellement viables car le modèle ne pénalise pas le développement sous jours longs.
- **Correction** : Mettre `sensiphot` à une valeur réaliste (ex. 0.3–0.6 pour le soja). Adapter aussi `phobase` et `phosat` si besoin (actuellement `phobase=18h`, `phosat=15h`, ce qui est cohérent pour le soja).

### 2. Une seule année climatique

- **Fichier** : `soja_test/usms.xml` (`fclim1`/`fclim2` = `Castanet.1953`), `soja_test/climat.txt` (année 2010 uniquement, 365 lignes)
- **Problème** : Les simulations ne couvrent que l'année 2010. La date optimale de semis dépend fortement de la météo de l'année (températures, pluviométrie, stress thermique/hydrique). Une seule année ne permet pas de conclure.
- **Impact** : Résultats non généralisables. L'année 2010 peut être atypique.
- **Correction** : Utiliser des séries climatiques multi-années (ex. 30 ans). Générer un CSV de résultats par année, puis calculer la date optimale en moyenne et en année médiane.

### 3. Incohérence plage de dates de semis

- **Fichier** : `src/run_semis_soja.py` lignes 23-24 et 5
- **Problème** : Le docstring indique *"1er avril (jour julien 91) au 30 juin (jour julien 181)"*, mais `JOUR_DEBUT = 20` correspond au 20 janvier. Les résultats CSV confirment que la simulation commence au jour 20 (20/01/2010). Soit le commentaire est erroné, soit le paramètre est incorrect.
- **Impact** : Si le paramètre est correct (semis dès janvier), les simulations incluent des dates impossibles en pratique (gel, sol gélé). Si c'est le commentaire qui est correct, les résultats actuels sont basés sur une plage fausse.
- **Correction** : Clarifier l'intention. Si on cherche la date optimale de semis de soja en France, `JOUR_DEBUT` devrait être ~91 (1er avril) au minimum, idéalement ~100 (avril). Mettre à jour `JOUR_DEBUT` ou le docstring pour cohérence.

---

## MODÉRÉ

### 4. Irrigation automatique masque le stress hydrique

- **Fichier** : `soja_test/Soja_tec.xml` (`codecalirrig=1`, `ratiol=0.5`, `dosimx=40mm`)
- **Problème** : L'irrigation automatique compense le stress hydrique de manière identique quelle que soit la date de semis. En conditions réelles, un semis tardif (juin) subit un été plus sec avec des besoins en irrigation différents d'un semis précoce (avril-mai).
- **Impact** : Le rendement sous irrigation automatique ne reflète pas les conditions réelles où la date de semis influence la disponibilité en eau. La date optimale trouvée peut être biaisée vers les semis tardifs si l'irrigation compense mieux les stress estivaux.
- **Correction** : Soit (a) simuler en conditions pluviales seules (désactiver l'irrigation automatique) pour capturer l'effet réel de la date de semis sur le bilan hydrique, soit (b) modéliser une stratégie d'irrigation réaliste qui dépend de la date de semis.

### 5. Durée de cycle fixe pour irecbutoir

- **Fichier** : `src/run_semis_soja.py` ligne 30 (`CROP_DURATION = IRECBUTOIR_REF - IPLT0_REF = 127j`)
- **Problème** : La date butoir de récolte est calculée comme `iplt0 + 127` jours, calquée sur la référence (semis au jour 183 → récolte au jour 310). Or, la durée réelle du cycle dépend de la photopériode et de la somme de températures. Un semis en juin sous jours longs peut fleurir plus vite (induction florale accélérée par les jours décroissants post-solstice), ou au contraire voir son cycle allongé si le modèle force une durée thermique fixe.
- **Impact** : Les semis tardifs ont une date butoir artificiellement fixée. Si le cycle réel est plus court, le rendement est sous-estimé (récolte trop tard). Si le cycle est plus long et dépasse `irecbutoir`, la culture est récoltée de force.
- **Correction** : Utiliser `codrecolte=1` (récolte à maturité physiologique) au lieu de `codrecolte=2` (teneur en eau), ou laisser STICS déterminer la date de récolte automatiquement. Alternativement, estimer `CROP_DURATION` par variété/scénario.

### 6. Variété unique

- **Fichier** : `soja_test/Soja_tec.xml` (`variete=1`)
- **Problème** : Seule la variété 1 est simulée. Différentes variétés de soja ont des durées de cycle et des sensibilités photopériodiques différentes (groupe de maturité I vs II, etc.).
- **Impact** : La date optimale trouvée est spécifique à cette variété. Elle peut ne pas s'appliquer aux variétés les plus cultivées dans la région.
- **Correction** : Tester au moins 2-3 variétés représentatives (variétés 1 et 2 du fichier plt, ou ajouter de nouvelles variétés). Comparer les dates optimales par variété.

### 7. Absence de fertilisation azotée

- **Fichier** : `soja_test/Soja_tec.xml` (`nb_interventions=0` pour les apports N minéraux)
- **Problème** : Aucun apport d'engrais azoté n'est prévu. C'est cohérent avec la fixation symbiotique du soja, mais le modèle doit simuler cette fixation correctement.
- **Impact** : Si la fixation symbiotique est sous-estimée par STICS, les rendements seront artificiellement bas par manque d'azote, et la date optimale sera biaisée. Si elle est surestimée, l'inverse.
- **Correction** : Vérifier dans les sorties STICS que la fixation de N est bien active et réaliste (quantités de N fixé). Consulter les paramètres de nodulation dans le fichier plt.

---

## MINEUR

### 8. Station/lieu unique

- **Problème** : Seul le climat de Castanet-Tolosan est utilisé. Les résultats ne sont pas transposables à d'autres régions (nord de la France, zones plus continentales, etc.).
- **Correction** : Multiplier les stations météo pour couvrir la diversité des conditions pédoclimatiques de la zone de culture du soja en France.

### 9. Conditions initiales du sol fixes

- **Fichier** : `soja_test/soja_ini.xml`
- **Problème** : Les conditions initiales (humidité, N minéral, densité racinaire) sont identiques pour toutes les simulations. En réalité, l'état du sol en début de campagne dépend de la culture précédente et de l'hiver (réserve en eau, minéralisation).
- **Impact** : Les semis précoces héritent d'un sol plus froid et potentiellement plus humide, ce qui n'est pas toujours capturé par un fichier d'initialisation unique.
- **Correction** : Générer des conditions initiales variables selon la date de semis (ex : humidité plus élevée en sortie d'hiver) ou utiliser le module de succession culturale de STICS.

### 10. Risque gel non évalué

- **Problème** : Les simulations incluent des semis en janvier-février (jours 20-90). Le modèle STICS peut ne pas pénaliser suffisamment la mortalité au gel pour les jeunes plantules de soja. Les résultats CSV montrent des rendements de 0 t/ha pour les semis précoces, mais sans distinction entre "la plante n'a pas pu se développer" et "la plante a été détruite par le gel".
- **Impact** : Les semis précoces apparaissent comme simplement improductifs (rendement 0), ce qui est correct qualitativement, mais le mécanisme peut être incomplet.
- **Correction** : Restreindre `JOUR_DEBUT` à ~91 (1er avril) minimum pour exclure les dates irréalistes. Vérifier que les paramètres de gel (`tgellev10`, `tgeljuv10`, `tgelveg10`) sont réalistes.

---

## Résumé des priorités

| Priorité | Biais | Impact sur la date optimale |
|----------|-------|-----------------------------|
| 1 | Photopériode désactivée | **Très fort** — fausse la phénologie et le cycle |
| 2 | Année climatique unique | **Fort** — non généralisable |
| 3 | Plage de dates incohérente | **Fort** — simulations hors domaine |
| 4 | Irrigation automatique | **Moyen** — lisse les différences hydriques |
| 5 | Cycle fixe (irecbutoir) | **Moyen** — contraint la durée du cycle |
| 6 | Variété unique | **Moyen** — limite la portée des résultats |
| 7 | Fertilisation azotée | **Faible** — si fixation OK dans STICS |
| 8 | Station unique | **Faible** — pour transférabilité |
| 9 | Conditions initiales fixes | **Faible** — impact secondaire |
| 10 | Risque gel | **Faible** — si plage de dates corrigée |