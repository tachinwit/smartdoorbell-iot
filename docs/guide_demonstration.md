# Guide de Démonstration - SmartDoorbell IoT

## 1. Objectif

Ce guide présente l'organisation du projet SmartDoorbell IoT, les composants intégrés dans le Dashboard ainsi que les vérifications réalisées dans le cadre de l'intégration finale.

L'objectif est de présenter les différentes couches du système, leur communication à travers MQTT, leur intégration visuelle et les résultats de la revue effectuée.

Ce document présente également les anomalies initialement détectées, les corrections intégrées et les points nécessitant encore une validation fonctionnelle complémentaire.

## 2. Architecture du projet

Le projet SmartDoorbell IoT est organisé en quatre couches principales :

- Couche 1 : Système embarqué et simulation ESP32 sous Wokwi.
- Couche 2 : Jumeau numérique 3D.
- Couche 3 : Traitement intelligent et communication MQTT.
- Couche 4 : Dashboard web de supervision.

Chaque couche possède un rôle spécifique dans le fonctionnement global du système.

L'objectif de l'intégration finale est de réunir ces différents composants et de centraliser la visualisation des informations dans une interface web.

## 3. Présentation du Dashboard

Le Dashboard web constitue l'interface de supervision du projet SmartDoorbell IoT.

Il contient plusieurs composants :

- Un indicateur de connexion au broker MQTT.
- Des informations relatives à l'état du système.
- Une bannière de notification des événements de reconnaissance.
- Une zone de présentation de l'identité et du statut du visiteur.
- Une zone d'affichage des captures de visiteurs.
- Un journal des événements en temps réel.
- Une interface de décision.
- Une intégration de la visualisation 3D.

Les fichiers principaux de cette interface sont :

- `index.html` : structure de l'interface.
- `style.css` : mise en forme et présentation visuelle.
- `app.js` : connexion MQTT et gestion des informations affichées.
- `realtime_alerts.js` : gestion des notifications liées aux événements PIR et aux résultats de reconnaissance.
- `api_logs.py` : routes API permettant notamment de consulter les journaux et les informations des utilisateurs ainsi que de servir les captures.

Une revue statique des composants HTML et JavaScript a permis de vérifier la présence des principaux éléments utilisés par les scripts.

## 4. Intégration du Jumeau Numérique 3D

Le projet comporte une visualisation 3D destinée à représenter virtuellement le système SmartDoorbell.

Une scène visuelle indépendante a été intégrée au Dashboard à travers le fichier `scene_m5.js`.

Cette intégration comprend :

- Un Canvas dédié à la visualisation 3D.
- Une scène réalisée avec Three.js.
- Une caméra et un système de rendu.
- Un éclairage adapté à la scène.
- Une représentation visuelle de la porte.
- Un indicateur lumineux.
- Des styles dédiés dans `style.css`.
- L'intégration de la scène dans `index.html`.

Le projet comporte également les fichiers de la couche Jumeau Numérique dans le dossier `02_jumeau_3d/`.

La visualisation 3D a fait l'objet d'une vérification visuelle dans un environnement local.

Cette scène constitue une représentation visuelle du système. La synchronisation dynamique complète avec tous les événements du système reste à confirmer.

## 5. Vérifications réalisées

Une revue statique des composants de l'intégration finale a été réalisée après la récupération des dernières modifications du projet.

### 5.1. Firmware Wokwi

La revue du fichier `01_firmware_wokwi/sketch.ino` a porté sur les éléments suivants :

- Présence de la configuration Wi-Fi.
- Présence de la configuration du client MQTT avec le broker HiveMQ.
- Définition du topic de publication des événements d'approche.
- Vérification de la structure JSON publiée par le capteur PIR.
- Présence de l'abonnement au topic de réception des commandes.
- Présence du traitement des messages `OPEN` et `ALARM` dans le code.
- Présence de la configuration des composants ESP32 associés à la simulation.

Le topic utilisé pour les événements d'approche est :

`smartdoorbell/uca/home/door/approach`

La structure JSON prévue dans le firmware est :

```json
{
  "event": "approach",
  "source": "esp32_pir",
  "status": 1
}
```

Le topic de réception des commandes est :

`smartdoorbell/uca/home/door/cmd`

La revue du code a permis de constater la présence des traitements associés aux messages `OPEN` et `ALARM`.

### 5.2. Communication MQTT et intelligence artificielle

La revue du fichier `04_ia_python/mqtt_handler.py` a permis de vérifier :

- La définition du topic des événements d'approche.
- La définition du topic des commandes.
- La définition du topic de reconnaissance.
- La publication des résultats de reconnaissance sous forme de JSON.
- La présence des informations relatives au visiteur, à son statut, au score et à l'image.
- La cohérence du format des commandes publiées avec le firmware Wokwi.

Le topic utilisé pour les résultats de reconnaissance est :

`smartdoorbell/uca/home/door/recognition`

Le code prévoit une publication de la décision associée au visiteur reconnu et une prise de décision manuelle depuis le Dashboard pour les visiteurs non reconnus.

### 5.3. Dashboard et communication MQTT

La revue du fichier `05_dashboard_app/app.js` a permis de vérifier :

- La connexion au broker HiveMQ à travers WebSocket.
- La définition du topic de commande.
- La souscription au topic des commandes.
- La publication des commandes sous forme de texte.
- La présence du traitement des informations relatives aux commandes reçues.
- L'intégration du module `realtime_alerts.js`.

Le format de commande utilisé par le Dashboard est compatible, au niveau du code, avec le traitement des messages prévu dans le firmware Wokwi.

### 5.4. Notifications en temps réel

Le fichier `05_dashboard_app/realtime_alerts.js` a été examiné.

Les vérifications ont porté sur :

- La souscription au topic `approach`.
- La souscription au topic `recognition`.
- Le traitement des messages JSON reçus.
- L'affichage des notifications liées à la détection d'approche.
- L'affichage des informations de reconnaissance.
- La gestion de la bannière de notification.
- L'affichage des informations et des photos des visiteurs.
- L'ajout des événements dans le journal du Dashboard.

La vérification des identifiants HTML dans `index.html` a également permis de confirmer la présence des principaux éléments utilisés par le module JavaScript.

### 5.5. Vérification de la structure HTML

La revue de `05_dashboard_app/index.html` a permis de vérifier la présence des éléments suivants :

- Bannière de notification du visiteur.
- Image du visiteur.
- Carte de décision.
- Informations relatives à l'identité détectée.
- Statut d'accès.
- État du capteur PIR.
- État du visiteur.
- Journal des événements.
- Éléments nécessaires à l'intégration du Jumeau Numérique 3D.

Ces vérifications confirment la cohérence structurelle des composants examinés.

Elles ne constituent pas, à elles seules, une validation fonctionnelle complète du système.

## 6. Anomalies détectées et corrections

Lors des premières vérifications de l'intégration, des marqueurs de conflits Git avaient été détectés dans les fichiers suivants :

- `04_ia_python/mqtt_handler.py`
- `05_dashboard_app/app.js`

Ces anomalies concernaient notamment la construction du payload de reconnaissance et le traitement des messages MQTT dans le Dashboard.

Les conflits ont ensuite été corrigés dans les versions mises à jour du projet.

Les dernières modifications intégrées ont également permis :

- La mise à jour du firmware Wokwi.
- L'intégration de la communication MQTT dans le firmware.
- L'harmonisation du nom du fichier firmware en `sketch.ino`.
- La correction des fichiers Python et JavaScript concernés.
- La mise à jour des composants du Dashboard et du Jumeau Numérique 3D.

Une recherche des marqueurs de conflits dans les répertoires concernés de la branche principale n'a plus retourné de résultat après les corrections.

Les modifications ont ensuite été intégrées dans la branche dédiée à l'intégration finale.

Certaines vérifications fonctionnelles restent néanmoins nécessaires avant de confirmer le fonctionnement global du système.

## 7. Déroulement de la présentation

### Étape 1 : Présentation de l'architecture

Présenter les quatre couches du projet et expliquer brièvement le rôle de chacune.

### Étape 2 : Présentation du firmware Wokwi

Présenter l'organisation du firmware ESP32, sa configuration Wi-Fi et MQTT ainsi que les topics utilisés pour les échanges avec les autres composants.

### Étape 3 : Présentation de l'intelligence artificielle

Présenter le rôle du module Python dans le traitement des informations de reconnaissance et la publication des résultats via MQTT.

### Étape 4 : Présentation du Dashboard

Présenter la structure de l'interface web, les notifications, les informations relatives aux visiteurs et le journal des événements.

### Étape 5 : Présentation du Jumeau Numérique 3D

Présenter la visualisation 3D intégrée au projet et expliquer son rôle dans la représentation virtuelle du système.

### Étape 6 : Présentation des vérifications

Présenter les vérifications réalisées sur les fichiers, la cohérence des topics MQTT, les formats des messages et les corrections apportées.

Préciser les différences entre les vérifications statiques et les tests fonctionnels réellement effectués.

### Étape 7 : Perspectives d'amélioration

Présenter les points nécessitant une validation complémentaire, notamment le fonctionnement simultané des quatre couches et la validation complète des scénarios du système.

## 8. Conclusion

L'intégration finale a permis de réunir les dernières modifications du firmware Wokwi, du Jumeau Numérique 3D, du traitement intelligent et du Dashboard web dans la branche dédiée à l'intégration finale.

La revue statique a permis de vérifier la présence des principaux composants, la cohérence des topics MQTT, les formats des messages échangés ainsi que la compatibilité structurelle entre les fichiers HTML et JavaScript examinés.

Les conflits Git identifiés lors des premières vérifications ont été corrigés et les modifications correspondantes ont été intégrées.

Le Dashboard dispose des composants nécessaires à la présentation des événements et des informations de reconnaissance. Le Jumeau Numérique 3D apporte également une représentation visuelle du système.

La revue effectuée constitue une vérification structurelle et documentaire des composants.

La validation fonctionnelle complète des quatre couches, leur fonctionnement simultané et la démonstration complète des scénarios restent à confirmer par des tests d'intégration documentés.