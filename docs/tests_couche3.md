# Rapport de Tests et Validation - SmartDoorbell

## 1. Objectif

L'objectif de cette phase est de vérifier les composants de la couche 3 (Module IA), d'identifier les anomalies éventuelles et de documenter les résultats des tests réalisés.

## 2. Environnement de test

- Système : Windows
- Langage : Python
- Environnement virtuel : venv
- Base de données : SQLite
- Communication : MQTT
- Bibliothèques principales : NumPy, OpenCV-contrib, Paho MQTT

### Versions vérifiées

| Bibliothèque | Version |
|---|---|
| NumPy | 2.5.5 |
| OpenCV-contrib | 5.1.0.95 |
| Paho MQTT | 2.2.0 |

## 3. Tests effectués

### Test 1 : Vérification des dépendances principales

**Objectif :** Vérifier la disponibilité des principales bibliothèques Python.

**Composants vérifiés :**
- NumPy
- OpenCV-contrib
- Paho MQTT

**Résultat :** REUSSI

Les bibliothèques principales sont installées dans l'environnement virtuel et leurs versions ont été vérifiées à l'aide de la commande `pip list`.

### Test 2 : Vérification syntaxique des fichiers Python

**Objectif :** Vérifier la syntaxe des fichiers Python du module IA.

**Fichiers vérifiés :**
- `face_recognizer.py`
- `mqtt_handler.py`
- `main_ai.py`

**Outil :** `python -m py_compile`

**Résultat :** REUSSI

Les trois fichiers ont passé la vérification syntaxique sans afficher d'erreur.

Ce test valide uniquement la syntaxe des fichiers et ne garantit pas leur fonctionnement complet.

### Test 3 : Initialisation de la base de données

**Objectif :** Vérifier l'initialisation de la base de données SQLite.

**Résultat :** REUSSI

L'initialisation de la base de données a été exécutée sans erreur apparente. Le fichier `smartdoorbell.db` a été initialisé.

### Test 4 : Vérification des opérations SQLite

**Objectif :** Vérifier certaines opérations de base de données.

**Fonctions testées :**
- `init_db()`
- `add_user()`
- `get_all_users()`
- `log_access()`

**Résultat :** REUSSI

Un utilisateur de test a été ajouté, la liste des utilisateurs a été récupérée et une entrée de test a été enregistrée dans les logs d'accès.

Ces opérations ont été réalisées avec des données de test.

### Test 5 : Vérification de la disponibilité du module LBPH

**Objectif :** Vérifier la disponibilité de la fonction LBPH utilisée par OpenCV pour la reconnaissance faciale.

**Commande utilisée :**

`python -c "import cv2; print('OpenCV:', cv2.__version__); print('LBPH:', hasattr(cv2.face, 'LBPHFaceRecognizer_create'))"`

**Résultat :** REUSSI

- Version OpenCV : 5.1.0
- `LBPHFaceRecognizer_create` : disponible

Ce test confirme la disponibilité de l'API LBPH dans l'environnement Python.

Il ne valide pas la précision du système de reconnaissance faciale.

### Test 6 : Vérification de l'interface entre les modules de reconnaissance et MQTT

**Objectif :** Vérifier la cohérence de l'appel entre `face_recognizer.py` et `mqtt_handler.py`.

**Résultat :** COHERENCE VERIFIEE AU NIVEAU DU CODE

Le module `mqtt_handler.py` importe et utilise la fonction `recognize_visitor(image_path)`.

Le module `face_recognizer.py` contient également cette fonction.

Le résultat de la fonction est exploité par `mqtt_handler.py` à travers les champs `status` et `name`.

La cohérence de l'appel a été vérifiée par inspection du code. Le fonctionnement intégré n'a pas encore été testé.

### Test 7 : Vérification de la structure du module IA

**Objectif :** Vérifier l'organisation et le lancement du module IA.

**Fichier vérifié :** `main_ai.py`

**Résultat :** STRUCTURE VERIFIEE

Le fichier contient :
- La préparation des répertoires `known_faces` et `captures`.
- L'initialisation de la base de données.
- L'appel à `start_mqtt_listener()`.

La structure du lancement a été vérifiée par inspection du code et compilation syntaxique.

Le lancement complet du système n'a pas encore été validé.

## 4. Anomalies détectées

Aucune anomalie bloquante n'a été identifiée lors des vérifications réalisées sur les composants de la couche 3.

## 5. Tests restant à effectuer

Les tests suivants restent à réaliser :

- Vérification du fonctionnement du broker MQTT dans un environnement de simulation.
- Vérification des interactions entre les composants de la couche 3.
- Vérification du traitement des messages MQTT dans un environnement de test isolé.
- Tests intégrés de la couche 3 dans un environnement simulé et non-actuant.

## 6. Conclusion

Les tests réalisés ont permis de vérifier la disponibilité des bibliothèques Python principales, la syntaxe des fichiers `face_recognizer.py`, `mqtt_handler.py` et `main_ai.py`, ainsi que certaines opérations de la base de données SQLite.

La disponibilité de la fonction LBPH d'OpenCV a également été confirmée.

L'inspection du code a permis de vérifier la cohérence de l'appel à `recognize_visitor()` entre les modules de reconnaissance et MQTT.

Les tests intégrés et les validations fonctionnelles globales restent à effectuer.

Les résultats présentés dans ce document correspondent aux vérifications effectivement réalisées et ne constituent pas une validation complète du système.