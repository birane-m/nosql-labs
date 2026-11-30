# TP1, exercice 1 : Premiers pas avec MongoDB

MongoDB est une base de données NoSQL orientée documents. Un document regroupe des champs et leurs valeurs. Par exemple, un film peut contenir un titre, une année, une liste de genres et un champ `imdb` qui contient la note et le nombre de votes. Les documents sont stockés au format BSON et regroupés dans des collections. Dans ce TP, on utilise la collection `movies` de la base `sample_mflix`.

## Démarrer MongoDB et ouvrir mongosh

Une fois MongoDB installé, on démarre le serveur depuis le terminal Ubuntu.

```bash
sudo systemctl start mongod
```

Si les données du TP sont déjà importées, on peut passer directement à `mongosh`. Sinon, on télécharge l’archive depuis la racine du dépôt, dans le dossier de l’exercice. L’archive pèse environ 400 Mo et n’est pas versionnée : le fichier `.gitignore` l’exclut du dépôt.

```bash
curl -fL https://atlas-education.s3.amazonaws.com/sampledata.archive -o TP1/mongodb/exercice1/sampledata.archive
```

Puis on importe les collections de `sample_mflix` avec `mongorestore`.

```bash
mongorestore --port=27017 --archive=TP1/mongodb/exercice1/sampledata.archive --nsInclude='sample_mflix.*'
```

On ouvre ensuite le client `mongosh` depuis le terminal.

```bash
mongosh
```

À partir d’ici, on tape les commandes dans `mongosh`. La première sélectionne la base, la deuxième affiche ses collections et la troisième permet de voir à quoi ressemble un document de `movies`.

```javascript
use sample_mflix
show collections
db.movies.findOne()
```

## Partie 1. Filtrer et choisir les champs à afficher

### 1. Afficher cinq films sortis depuis 2015

```javascript
db.movies.find({ year: { $gte: 2015 } }).limit(5)
```

`find()` sélectionne les films qui respectent le filtre. `$gte` signifie « supérieur ou égal à », donc 2015 est inclus. `limit(5)` limite le résultat à cinq films. Aucun tri particulier n’est demandé ici.

### 2. Trouver les comédies

```javascript
db.movies.find({ genres: "Comedy" })
```

`genres` est un tableau. Ce filtre garde les films dont le tableau contient `"Comedy"`, même s’ils ont aussi d’autres genres.

### 3. Afficher les films sortis de 2000 à 2005

```javascript
db.movies.find(
  { year: { $gte: 2000, $lte: 2005 } },
  { title: 1, year: 1, _id: 0 }
)
```

`$gte` fixe la borne du bas et `$lte` signifie « inférieur ou égal à ». Les deux années sont incluses. Le deuxième objet est la projection. `1` demande d’afficher un champ et `_id: 0` masque l’identifiant que MongoDB affiche par défaut.

### 4. Trouver les films à la fois Drama et Romance

```javascript
db.movies.find(
  { genres: { $all: ["Drama", "Romance"] } },
  { title: 1, genres: 1, _id: 0 }
)
```

`$all` demande que le tableau contienne les deux genres. La requête affiche le titre et la liste des genres.

### 5. Afficher les films sans champ rated

```javascript
db.movies.find({ rated: { $exists: false } }, { title: 1, _id: 0 })
```

`$exists: false` garde les documents où le champ `rated` est absent. Un champ présent avec la valeur `null` ne correspond pas à ce filtre. On affiche le titre des films trouvés.

## Partie 2. Agréger les données

`aggregate()` reçoit une liste d’étapes. Le résultat de chaque étape passe à la suivante.

### 6. Compter les films par année

```javascript
db.movies.aggregate([
  { $group: { _id: "$year", total: { $sum: 1 } } },
  { $sort: { _id: 1 } }
])
```

`$group` forme un groupe par année. `$year` désigne la valeur du champ `year`. `$sum: 1` ajoute 1 pour chaque film du groupe. Dans le résultat, `_id` contient l’année et le tri `1` les classe dans l’ordre croissant.

### 7. Calculer la note IMDb moyenne par genre

```javascript
db.movies.aggregate([
  { $unwind: "$genres" },
  { $group: { _id: "$genres", moyenne: { $avg: "$imdb.rating" } } },
  { $sort: { moyenne: -1 } }
])
```

`$unwind` sépare les genres d’un film, de sorte qu’il compte dans chacun de ses genres. `$avg` calcule la moyenne des notes numériques dans chaque groupe. Le tri `-1` place les moyennes les plus élevées en premier.

### 8. Compter les films par pays

```javascript
db.movies.aggregate([
  { $unwind: "$countries" },
  { $group: { _id: "$countries", total: { $sum: 1 } } },
  { $sort: { total: -1 } }
])
```

`$unwind` permet à un film associé à plusieurs pays de compter pour chacun d’eux. On regroupe ensuite par pays, on compte les films et on trie du plus grand total au plus petit.

### 9. Afficher les cinq réalisateurs ayant le plus de films

```javascript
db.movies.aggregate([
  { $unwind: "$directors" },
  { $group: { _id: "$directors", total: { $sum: 1 } } },
  { $sort: { total: -1 } },
  { $limit: 5 }
])
```

On sépare les réalisateurs, puis on compte les films de chacun. Après le tri par nombre de films décroissant, `$limit` garde les cinq premiers résultats.

### 10. Trier les films par note IMDb

```javascript
db.movies.aggregate([
  { $sort: { "imdb.rating": -1 } },
  { $project: { _id: 0, title: 1, "imdb.rating": 1 } }
])
```

`imdb.rating` désigne le champ `rating` à l’intérieur de `imdb`. `$sort` trie les films par note décroissante. `$project` garde le titre et la note.

## Partie 3. Mettre à jour les documents

### 11. Ajouter un champ etat

```javascript
db.movies.updateOne({ title: "Jaws" }, { $set: { etat: "culte" } })
```

`updateOne()` modifie un seul document correspondant au titre. `$set` crée le champ `etat` s’il est absent ou remplace sa valeur s’il existe déjà.

### 12. Ajouter 100 aux votes IMDb

```javascript
db.movies.updateOne({ title: "Inception" }, { $inc: { "imdb.votes": 100 } })
```

`$inc` ajoute 100 à la valeur actuelle de `imdb.votes`. Chaque nouvelle exécution ajoute 100 votes supplémentaires.

### 13. Supprimer le champ poster

```javascript
db.movies.updateMany({}, { $unset: { poster: "" } })
```

Le filtre vide `{}` sélectionne tous les films. `updateMany()` applique la modification à tous les documents sélectionnés et `$unset` enlève le champ `poster` là où il existe.

### 14. Modifier le réalisateur de Titanic

```javascript
db.movies.updateOne(
  { title: "Titanic" },
  { $set: { directors: ["James Cameron"] } }
)
```

`$set` remplace le tableau `directors` d’un document dont le titre est `Titanic`. Le nouveau tableau contient uniquement James Cameron.

## Partie 4. Requêtes complexes

### 15. Afficher le film le mieux noté par décennie

```javascript
db.movies.aggregate([
  { $match: { year: { $type: "number" }, "imdb.rating": { $type: "number" } } },
  { $project: {
    title: 1,
    note: "$imdb.rating",
    decade: { $subtract: ["$year", { $mod: ["$year", 10] }] }
  } },
  { $sort: { note: -1, title: 1, _id: 1 } },
  { $group: { _id: "$decade", titre: { $first: "$title" }, note: { $first: "$note" } } },
  { $sort: { _id: 1 } }
])
```

`$match` garde les films dont l’année et la note sont numériques. `$mod` calcule le reste de la division par 10. `$subtract` enlève ce reste pour obtenir le début de la décennie, par exemple `1997 - 7 = 1990`. Après avoir trié par note, `$first` garde le titre et la note du premier film de chaque décennie. En cas d’égalité, on prend le premier titre dans l’ordre alphabétique, puis l’identifiant départage les titres identiques. La requête du sujet utilise `$max` et renvoie seulement la note maximale.

### 16. Trouver les titres qui commencent par Star

```javascript
db.movies.find({ title: /^Star/ }, { title: 1, _id: 0 })
```

`/^Star/` est une expression régulière. Le caractère `^` impose que `Star` soit au début du titre.

### 17. Trouver les films avec plus de deux genres

```javascript
db.movies.find({ "genres.2": { $exists: true } }, { title: 1, genres: 1, _id: 0 })
```

Les indices d’un tableau commencent à zéro. `genres.2` désigne donc le troisième genre. S’il existe, le film a au moins trois genres. Dans le sujet, `$where` vérifie la même condition en évaluant `this.genres.length > 2` en JavaScript.

### 18. Afficher les films de Christopher Nolan

```javascript
db.movies.find(
  { directors: "Christopher Nolan" },
  { title: 1, year: 1, "imdb.rating": 1, _id: 0 }
)
```

Le filtre vérifie que Christopher Nolan figure dans le tableau `directors`. On affiche le titre, l’année de sortie et la note IMDb.

## Partie 5. Indexer les données

### 19. Créer un index sur l’année

```javascript
db.movies.createIndex({ year: 1 })
```

`createIndex()` crée un index sur `year` en ordre croissant. MongoDB peut s’en servir pour chercher une année sans parcourir toute la collection.

### 20. Vérifier les index existants

```javascript
db.movies.getIndexes()
```

`getIndexes()` affiche les index de `movies`, avec leur nom et les champs qu’ils contiennent. On peut ainsi vérifier que l’index sur `year` est présent.

### 21. Comparer la même recherche avec et sans index

```javascript
db.movies.find({ year: 1995 }).hint({ $natural: 1 }).explain("executionStats")
```

`hint({ $natural: 1 })` force le parcours de la collection sans utiliser l’index sur l’année. `explain("executionStats")` donne le plan et les statistiques d’exécution.

```javascript
db.movies.find({ year: 1995 }).hint({ year: 1 }).explain("executionStats")
```

Cette fois, `hint({ year: 1 })` impose l’index créé à la question 19. On compare `nReturned` pour vérifier que les deux commandes renvoient le même nombre de films, puis `totalDocsExamined` pour voir combien de documents ont été lus. `executionTimeMillis` donne la durée mesurée, qui peut varier d’un essai à l’autre.

### 22. Supprimer l’index sur l’année

```javascript
db.movies.dropIndex({ year: 1 })
```

`dropIndex()` retire l’index simple sur `year`. Les documents de la collection sont conservés.

### 23. Créer un index sur l’année et la note IMDb

```javascript
db.movies.createIndex({ year: 1, "imdb.rating": -1 })
```

L’index est composé de deux champs. Il classe d’abord les entrées par année croissante, puis par note décroissante pour une même année. Il peut servir à chercher les films d’une année et à les afficher de la meilleure note à la moins bonne.

