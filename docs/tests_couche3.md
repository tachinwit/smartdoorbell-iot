# Rapport de Tests et Validation - SmartDoorbell

## 1. Objectif

L'objectif de cette phase est de verifier le fonctionnement des composants du projet SmartDoorbell, d'identifier les anomalies et de documenter les resultats des tests effectues.

## 2. Environnement de test

- Systeme : Windows
- Langage : Python
- Environnement virtuel : venv
- Base de donnees : SQLite
- Communication : MQTT
- Bibliotheques principales : NumPy, OpenCV, Paho MQTT

## 3. Tests effectues

### Test 1 : Verification des dependances principales

**Objectif :** Verifier la disponibilite des principales bibliotheques Python.

**Composants verifies :**
- NumPy
- OpenCV
- Paho MQTT
- SQLite

**Resultat :** REUSSI

Les bibliotheques principales ont pu etre importees sans erreur.

### Test 2 : Verification syntaxique des fichiers Python

**Objectif :** Verifier la syntaxe des fichiers Python du module IA.

**Outil :** Python compileall

**Resultat :** REUSSI

La commande de compilation syntaxique s'est terminee avec un code de retour 0.

### Test 3 : Initialisation de la base de donnees

**Objectif :** Verifier l'initialisation de la base de donnees SQLite.

**Resultat :** REUSSI

L'initialisation s'est executee sans erreur apparente et le fichier smartdoorbell.db a ete cree ou initialise.

### Test 4 : Verification des tables SQLite

**Objectif :** Verifier la presence des tables de la base de donnees.

**Tables observees :**
- users
- access_logs
- sqlite_sequence

**Resultat :** REUSSI

Les tables attendues users et access_logs sont presentes dans la base de donnees.

### Test 5 : Import du module MQTT

**Objectif :** Verifier le chargement du module mqtt_handler.

**Resultat :** REUSSI

Le module mqtt_handler a pu etre importe sans erreur.

Ce test valide uniquement le chargement du module. Il ne valide pas une communication MQTT complete.

### Test 6 : Import du module de reconnaissance

**Objectif :** Verifier le chargement du module face_recognizer.

**Resultat :** REUSSI

Le module face_recognizer a pu etre importe sans erreur apparente.

Ce test ne valide pas la precision de la reconnaissance faciale.

### Test 7 : Import du Camera Server

**Objectif :** Verifier le chargement du module camera_server.

**Resultat :** ECHEC

**Erreur observee :**

ModuleNotFoundError: No module named 'flask'

La bibliotheque Flask n'est pas disponible dans l'environnement Python utilise lors du test.

La verification du Camera Server n'a donc pas pu etre poursuivie.

## 4. Anomalies detectees

### Anomalie 1 : Dependence Flask manquante

Le fichier camera_server.py utilise Flask pour la creation du serveur web et la gestion des routes.

Cependant, Flask n'est pas declare dans le fichier requirements.txt consulte.

Cette omission rend la liste des dependances incomplete pour le Camera Server.

**Impact :** L'importation du module camera_server echoue dans l'environnement de test en raison de l'absence de Flask.

**Statut :** Anomalie identifiee, correction a verifier.

## 5. Tests restant a effectuer

Les tests suivants n'ont pas encore ete valides :

- Verification du fonctionnement du broker MQTT et des communications en simulation.
- Verification des interactions entre les composants.
- Verification du Dashboard.
- Verification du jumeau 3D.
- Tests globaux en environnement simule et non-actuant.
- Verification du Camera Server apres resolution de la dependance manquante.

## 6. Conclusion

Les premiers tests ont permis de verifier la disponibilite des principales bibliotheques Python, la syntaxe des fichiers, l'initialisation de la base de donnees SQLite ainsi que le chargement des modules MQTT et de reconnaissance.

Une anomalie a ete identifiee concernant la dependance Flask, necessaire au Camera Server mais absente du fichier requirements.txt consulte.

Les tests de communication globale et d'integration restent a effectuer. Les resultats presentes dans ce document correspondent uniquement aux tests effectivement realises.
