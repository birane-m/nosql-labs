# nosql-labs

Travaux pratiques du cours de bases de données NoSQL : Redis, puis MongoDB (requêtes, agrégation, réplication, partitionnement et MapReduce).

Chaque dossier contient le sujet (`sujet.pdf`), les réponses commentées (`reponses.md`) et, si besoin, les données ou le script fournis.

## Contenu

| Dossier | Thème | Fichiers |
| --- | --- | --- |
| [`TP1/redis`](TP1/redis/reponses.md) | Premiers pas avec Redis : clés, listes, ensembles, ensembles triés, hashes | `reponses.md` |
| [`TP1/mongodb/exercice1`](TP1/mongodb/exercice1/reponses.md) | Prise en main de MongoDB sur `sample_mflix` : filtres, agrégations, mises à jour, index | `sujet.pdf`, `reponses.md` |
| [`TP1/mongodb/exercice2`](TP1/mongodb/exercice2/reponses.md) | Requêtes sur la collection `lesfilms.films` | `sujet.pdf`, `reponses.md`, `films.json` |
| [`TP2`](TP2/reponses.md) | Réplication et tolérance aux pannes (replica set) | `sujet.pdf`, `reponses.md` |
| [`TP3`](TP3/reponses.md) | Partitionnement (sharding) | `sujet.pdf`, `reponses.md`, `monappunparun.py` |
| [`TP4`](TP4/reponses.md) | MapReduce sur la collection de films | `sujet.pdf`, `reponses.md`, `films_couchdb.json` |

## Prérequis

- MongoDB (`mongod`, `mongos`), `mongosh` et les MongoDB Database Tools (`mongoimport`, `mongorestore`)
- Docker pour Redis
- Python 3 et `pymongo` pour le générateur du TP3

Les commandes des réponses se lancent depuis la racine du dépôt.

## Fichiers non versionnés

- `TP1/mongodb/exercice1/sampledata.archive` (environ 400 Mo) : jeu de données `sample_mflix`, à télécharger avec la commande donnée dans les réponses de l’exercice 1.
- `.nosql-local/` : dossiers de données, journaux et environnement Python créés par les TP2 et TP3.
