# Guide de Démonstration - SmartDoorbell IoT



## 1. Objectif



Ce guide présente l'organisation du projet SmartDoorbell IoT, les éléments intégrés dans le Dashboard ainsi que les résultats de la vérification réalisée dans le cadre de l'intégration finale.



L'objectif est de présenter les composants du système, leur intégration visuelle et les points nécessitant une validation complémentaire.



## 2. Architecture du projet



Le projet SmartDoorbell IoT est organisé en quatre couches principales :



- Couche 1 : Système embarqué et simulation ESP32.

- Couche 2 : Jumeau numérique 3D.

- Couche 3 : Traitement intelligent et communication MQTT.

- Couche 4 : Dashboard web de supervision.



L'objectif de l'intégration finale est de centraliser la visualisation des informations du système dans une interface web.



## 3. Présentation du Dashboard



Le Dashboard web contient plusieurs composants :



- Indicateur de connexion MQTT.

- Informations relatives à l'état du système.

- Bannière de notification des événements de reconnaissance.

- Journal des événements.

- Intégration d'une visualisation 3D.



Les composants ont été vérifiés à travers l'inspection des fichiers de l'interface.



## 4. Intégration du Jumeau Numérique 3D



Une visualisation 3D indépendante a été intégrée au Dashboard à travers le fichier `scene\_m5.js`.



Cette intégration comprend :



- Un Canvas dédié à la visualisation 3D.

- Une scène Three.js.

- Des styles dédiés dans `style.css`.

- L'intégration de la scène dans `index.html`.



La visualisation 3D a fait l'objet d'une vérification visuelle dans un environnement local.



Cette scène constitue une visualisation de présentation et ne pilote pas directement les équipements physiques.



## 5. Vérifications réalisées



Les vérifications documentaires ont porté sur les fichiers de l'intégration finale.



### Éléments vérifiés



- Présence des composants principaux dans `index.html`.

- Présence des styles du Dashboard dans `style.css`.

- Présence de `scene\_m5.js`.

- Intégration de la scène 3D dans l'interface.

- Vérification visuelle de l'affichage de la scène 3D dans un environnement local.

- Présence de `api\_logs.py`, qui fournit des routes API pour consulter les données SQLite.



### Éléments non validés



- Fonctionnement complet et simultané des quatre couches.

- Intégration effective de l'historique SQLite dans l'interface frontend.

- Validation complète de la communication entre les différents composants.

- Démonstration fonctionnelle complète des scénarios du système.



## 6. Anomalies détectées

Lors de la revue statique des fichiers de l'intégration, des marqueurs de conflits Git ont été identifiés dans les fichiers suivants :

- `05_dashboard_app/app.js`
- `04_ia_python/mqtt_handler.py`

Dans `app.js`, le conflit concerne un bloc de traitement des messages MQTT liés aux événements d'approche et de reconnaissance.

Dans `mqtt_handler.py`, deux zones de conflit ont été identifiées. La première ne contient pas de différence de code apparente entre les deux versions. La seconde concerne la construction du payload de reconnaissance.

Ces conflits nécessitent une revue et une résolution avant de considérer les fichiers concernés comme finalisés.

La revue statique effectuée ne permet pas de confirmer le fonctionnement complet de l'intégration.
## 7. Déroulement de la présentation



### Étape 1 : Présentation de l'architecture



Présenter les quatre couches du projet et expliquer brièvement le rôle de chacune.



### Étape 2 : Présentation du Dashboard



Présenter la structure de l'interface web et ses différents composants.



### Étape 3 : Présentation du Jumeau Numérique 3D



Présenter la visualisation 3D intégrée au Dashboard et expliquer son rôle dans la représentation virtuelle du système.



### Étape 4 : Présentation des vérifications



Présenter les éléments vérifiés, les résultats obtenus ainsi que les anomalies identifiées.



### Étape 5 : Perspectives d'amélioration



Présenter les points nécessitant une validation complémentaire après la résolution des anomalies détectées.



## 8. Conclusion



L'intégration finale a permis d'intégrer une visualisation 3D indépendante au Dashboard web et de vérifier son affichage dans un environnement local.



La vérification documentaire a également permis d'identifier des anomalies nécessitant une résolution avant la validation fonctionnelle complète des quatre couches.



La validation globale du système reste donc en attente de la résolution des anomalies détectées et de la vérification de l'intégration complète des composants.

