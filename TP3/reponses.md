# TP3 : Partitionnement avec MongoDB

Le partitionnement, appelé sharding, consiste à répartir les documents d’une même collection entre plusieurs serveurs, les shards. Chaque shard ne stocke qu’une partie des données. On dépasse ainsi la capacité d’une seule machine et on répartit la charge. Par exemple, avec une clé de partitionnement sur `titre`, les films dont le titre commence par A à L peuvent se trouver sur un premier shard, et ceux de M à Z sur un second. La réplication du TP2 copie toutes les données sur chaque serveur. Le sharding, lui, les découpe.

Un cluster shardé a trois composants. Les shards stockent les documents. Le config server retient quelle plage de valeurs de la clé, appelée chunk, se trouve sur quel shard. Le routeur `mongos` reçoit les requêtes de l’application et les envoie au bon shard grâce à ces informations. Dans ce TP, on monte ce cluster sur une seule machine, on insère des films avec un script Python et on observe comment MongoDB répartit et déplace les chunks entre les deux shards. Les questions portent ensuite sur le choix de la clé, le rôle du balancer et le diagnostic d’un cluster.

## Démarrer le cluster

On utilise un replica set de configuration, deux replica sets qui servent de shards et un routeur `mongos`. Pour le TP, chaque replica set n’a qu’un membre. Cette configuration sert à observer le partitionnement sur une machine. Un cluster qui doit résister aux pannes utilise plusieurs membres répartis sur des machines distinctes.

Depuis la racine du dépôt, démarrer les trois serveurs dans des dossiers et sur des ports réservés au TP.

```bash
mkdir -p .nosql-local/tp3/{config,shard1,shard2}
mongod --configsvr --replSet replicaconfig --dbpath .nosql-local/tp3/config --port 27219 --bind_ip localhost --logpath .nosql-local/tp3/config/mongod.log --fork
mongod --shardsvr --replSet replicashard1 --dbpath .nosql-local/tp3/shard1 --port 27204 --bind_ip localhost --logpath .nosql-local/tp3/shard1/mongod.log --fork
mongod --shardsvr --replSet replicashard2 --dbpath .nosql-local/tp3/shard2 --port 27205 --bind_ip localhost --logpath .nosql-local/tp3/shard2/mongod.log --fork
```

`--configsvr` réserve le premier serveur aux métadonnées. `--shardsvr` désigne les deux serveurs qui stockeront les films.

```bash
mongosh --port 27219 --eval 'rs.initiate({_id:"replicaconfig",configsvr:true,members:[{_id:0,host:"localhost:27219"}]})'
mongosh --port 27204 --eval 'rs.initiate({_id:"replicashard1",members:[{_id:0,host:"localhost:27204"}]})'
mongosh --port 27205 --eval 'rs.initiate({_id:"replicashard2",members:[{_id:0,host:"localhost:27205"}]})'
```

Initialiser chaque groupe une seule fois. Avant de poursuivre, vérifier avec `db.hello().isWritablePrimary` sur chacun des trois ports que chaque membre est devenu Primary.

```bash
mongos --configdb replicaconfig/localhost:27219 --port 27217 --bind_ip localhost --logpath .nosql-local/tp3/mongos.log --fork
mongosh --port 27217
```

`mongos` lit la configuration auprès du replica set `replicaconfig`. Les clients se connectent au routeur sur le port 27217.

```javascript
sh.addShard("replicashard1/localhost:27204")
sh.addShard("replicashard2/localhost:27205")
sh.enableSharding("mabasefilms")
sh.shardCollection("mabasefilms.films", { titre: 1 })
sh.status()
```

Ajouter les deux shards, puis configurer la collection avec `titre` comme clé de partitionnement. Sur les versions actuelles, `sh.enableSharding()` peut créer la base explicitement et l’étape est facultative avant `sh.shardCollection()`.

## Générer des films et observer les migrations

Dans un autre terminal, depuis la racine du dépôt :

```bash
python3 -m venv .nosql-local/tp3/venv
.nosql-local/tp3/venv/bin/python -m pip install pymongo
.nosql-local/tp3/venv/bin/python TP3/monappunparun.py --uri mongodb://localhost:27217/ --nombre 10000
```

Les arguments permettent de viser `mongos` et de commencer avec 10 000 films. Sans `--nombre`, le script conserve le million d’insertions unitaires du sujet. Chaque exécution ajoute de nouveaux documents.

```javascript
db.getSiblingDB("mabasefilms").films.getShardDistribution()
sh.balancerCollectionStatus("mabasefilms.films")
db.getSiblingDB("config").changelog.find({ ns: "mabasefilms.films" })
  .sort({ time: -1 }).limit(10)
```

Depuis le routeur, ces commandes montrent la répartition des films, l’état de l’équilibrage et les événements de la collection. Répéter pendant et après l’insertion. Le générateur utilise seulement six titres et un petit volume peut ne déclencher aucune migration automatique.

Sur un cluster neuf dont la collection possède encore une seule plage, on peut montrer une division suivie d’une migration manuelle.

```javascript
sh.splitAt("mabasefilms.films", { titre: "Les Portes du Vent" })
sh.moveChunk("mabasefilms.films", { titre: "Rêves Perdus" }, "replicashard2")
db.getSiblingDB("mabasefilms").films.getShardDistribution()
```

`splitAt()` crée une frontière à la valeur indiquée. `moveChunk()` déplace vers le second shard la plage contenant `Rêves Perdus`. Consulter `sh.status()` avant de lancer ces commandes. Si la frontière existe déjà, passer directement à la migration. Si la plage visée est déjà sur le second shard, on peut migrer une plage située sur l’autre shard vers la destination appropriée. Les sorties et la durée restent à relever sur le cluster créé pour le TP.

## Questions

1. **Sharding.** Il répartit les données d’une collection entre plusieurs shards. Cela permet d’augmenter la capacité de stockage et de répartir une partie des lectures et des écritures.
2. **Différence avec la réplication.** Le sharding répartit les documents. La réplication conserve des copies d’un même ensemble de documents. Chaque shard peut lui-même être répliqué.
3. **Composants.** Les shards stockent les documents. Les config servers conservent les métadonnées. `mongos` route les requêtes.
4. **Config servers.** Ils conservent notamment les clés, les plages et leur emplacement. Ils forment un replica set et hébergent le processus de rééquilibrage sur le Primary.
5. **Routeur.** `mongos` utilise les métadonnées pour choisir les shards à contacter et fusionner les réponses. On peut en démarrer plusieurs. Les routeurs ne forment pas un replica set.
6. **Choix du shard.** Le routeur calcule la valeur de clé du document, ou son hachage selon la configuration, puis utilise la plage qui la contient pour trouver son shard.
7. **Clé de sharding.** Champ ou combinaison de champs qui détermine comment les documents sont répartis et quelles requêtes peuvent viser des shards précis.
8. **Bonne clé.** Chercher une grande variété de valeurs, éviter qu’une valeur concentre une grande part des écritures et tenir compte des filtres habituels. Le champ `titre` du générateur illustre une faible cardinalité avec six valeurs.
9. **Chunk.** Plage de valeurs de la clé. Sa borne basse est incluse et sa borne haute est exclue. La plage appartient à un shard à un instant donné.
10. **Division.** Une frontière coupe une plage en deux. Une division ne déplace pas elle-même les documents. Depuis MongoDB 6.0.3, l’ancien mécanisme d’auto-split ne s’exécute plus. `sh.splitAt()` permet de faire une démonstration manuelle.
11. **Balancer.** Il choisit des migrations entre shards pour mieux répartir les données en respectant les zones et la configuration.
12. **Migrations.** Avec le balancer activé, un déséquilibre suffisant ou le placement imposé par une zone peut déclencher une migration. Le destinataire copie les données de la plage, récupère les modifications survenues pendant la copie, puis les métadonnées changent de propriétaire.
13. **Hot shard.** Shard qui reçoit une part excessive des opérations. Une clé plus diversifiée, une clé composée ou un hachage adapté aux filtres peuvent réduire la concentration.
14. **Clé monotone.** Avec une répartition par plages, des clés toujours croissantes envoient les nouvelles écritures vers la plage la plus haute, donc souvent vers un seul shard à la fois.

### 15. Activer le sharding

```javascript
sh.enableSharding("mabasefilms")
sh.shardCollection("mabasefilms.films", { titre: 1 })
```

Lancer sur `mongos`. La seconde commande définit la clé de la collection. Pour une collection déjà peuplée, vérifier d’abord qu’un index prend en charge la clé.

### 16. Ajouter un shard

```javascript
sh.addShard("replicashard3/localhost:27206")
```

Démarrer et initialiser au préalable ce troisième replica set avec `--shardsvr`. La commande est un exemple d’extension du cluster.

### 17. Vérifier l’état du cluster

```javascript
sh.status()
db.adminCommand({ listShards: 1 })
db.getSiblingDB("mabasefilms").films.getShardDistribution()
```

Ces commandes affichent la configuration, la liste des shards et la distribution de la collection.

18. **Clé hachée.** Elle est utile lorsque les valeurs sont assez variées mais arrivent dans un ordre monotone. Elle répartit les valeurs successives. Les recherches par intervalle sur le champ brut ciblent alors moins facilement un seul shard.
19. **Clé par plages.** Elle est adaptée si les requêtes filtrent souvent sur des intervalles de la clé et si la charge se répartit correctement entre les plages.
20. **Zones.** On associe une plage de clés à une zone et une zone à des shards. Cela permet par exemple de conserver les données d’une région sur les shards prévus pour cette région.
21. **Requêtes multi-shards.** Si le filtre permet de viser des plages précises, `mongos` interroge les shards correspondants. Sinon, il diffuse la requête à davantage de shards et rassemble les résultats.
22. **Optimisation.** Choisir une clé qui correspond aux filtres fréquents, indexer les champs utiles et regarder dans `explain()` le nombre de shards contactés et le nombre de documents examinés.
23. **Shard indisponible.** Les opérations qui ont besoin de ce shard peuvent échouer. Celles ciblant uniquement un shard disponible peuvent continuer. Un shard répliqué peut élire un Primary si ses votants conservent une majorité.

### 24. Partager une collection existante

```javascript
db.getSiblingDB("mabasefilms").films.createIndex({ titre: 1 })
sh.shardCollection("mabasefilms.films", { titre: 1 })
```

Sur une collection existante encore non shardée, choisir une clé compatible avec les index et contraintes, créer l’index nécessaire, activer le sharding et suivre la redistribution. Pour changer la clé d’une collection déjà shardée, étudier `reshardCollection`.

25. **Diagnostic.** Utiliser `sh.status()`, `sh.balancerCollectionStatus()`, `getShardDistribution()`, `explain("executionStats")` et les journaux. Observer la taille par shard, les migrations, les erreurs, le temps des requêtes et la concentration de la charge.

[Documentation MongoDB sur le sharding](https://www.mongodb.com/docs/manual/sharding/)
