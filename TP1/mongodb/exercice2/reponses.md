# TP1, exercice 2 : Requêtes sur la collection de films

Cet exercice continue la prise en main de MongoDB, cette fois avec une petite collection de films fournie dans un fichier JSON. MongoDB est une base de données orientée documents. Un document ressemble à un objet JSON : il regroupe des champs et leurs valeurs, qui peuvent être des textes, des nombres, des tableaux ou d’autres documents. Par exemple, un film de `films.json` contient un titre, une année, un genre, un réalisateur décrit par un sous-document, un tableau `actors` et un tableau `grades` qui associe des notes à des lettres. Contrairement aux lignes d’une table SQL, les documents d’une même collection n’ont pas besoin d’avoir exactement les mêmes champs.

On importe d’abord le fichier avec `mongoimport`, puis on interroge la collection avec `find()`. Le premier argument de `find()` est le filtre, qui choisit les documents. Le second est la projection, qui choisit les champs à afficher. L’exercice montre aussi comment chercher à l’intérieur d’un tableau, avec la notation pointée (`grades.note`) et les opérateurs `$elemMatch`, `$in` et `$or`.

Depuis la racine du dépôt, importer le tableau JSON dans la collection `lesfilms.films`. Faire l’import sur une collection vide.

```bash
mongoimport --db lesfilms --collection films --file TP1/mongodb/exercice2/films.json --jsonArray
mongosh
```

Dans `mongosh`, sélectionner la base.

```javascript
use lesfilms
```

### 1. Vérifier l’import

```javascript
db.films.countDocuments({})
```

Le filtre vide compte tous les documents. Le fichier fourni contient 278 films.

### 2. Examiner un document

```javascript
db.films.findOne()
```

On affiche un film pour repérer les champs. `genre` est une chaîne, `country` un code pays, `actors` un tableau d’acteurs et `grades` un tableau contenant des notes et des lettres.

### 3. Afficher les films d’action

```javascript
db.films.find({ genre: "Action" })
```

Le filtre garde les films dont le champ `genre` vaut `Action`.

### 4. Compter les films d’action

```javascript
db.films.countDocuments({ genre: "Action" })
```

On compte les 36 films correspondant au filtre.

### 5. Afficher les films d’action produits en France

```javascript
db.films.find({ genre: "Action", country: "FR" })
```

Les deux conditions doivent être vraies. Le fichier fourni contient trois films correspondants.

### 6. Afficher les films d’action français de 1963

```javascript
db.films.find({ genre: "Action", country: "FR", year: 1963 })
```

On ajoute une condition sur l’année. Le résultat attendu est *Les tontons flingueurs*.

### 7. Masquer les grades

```javascript
db.films.find({ genre: "Action", country: "FR" }, { grades: 0 })
```

Le premier objet filtre les films. Le deuxième indique les champs à afficher ou à masquer. Ici, `grades: 0` masque le tableau des notes.

### 8. Masquer les identifiants

```javascript
db.films.find({ genre: "Action", country: "FR" }, { _id: 0 })
```

`_id: 0` masque l’identifiant. Les autres champs sont affichés, y compris les grades.

### 9. Afficher uniquement les titres et les grades

```javascript
db.films.find(
  { genre: "Action", country: "FR" },
  { title: 1, grades: 1, _id: 0 }
)
```

`1` conserve le titre et les grades. `_id: 0` masque l’identifiant.

### 10. Trouver les films ayant au moins une note supérieure à 10

```javascript
db.films.find(
  { genre: "Action", country: "FR", "grades.note": { $gt: 10 } },
  { title: 1, "grades.note": 1, _id: 0 }
)
```

`$gt` signifie « strictement supérieur à ». Une seule note supérieure à 10 suffit pour retenir le film. La projection affiche ensuite toutes ses notes. Les trois films d’action français correspondent.

### 11. Trouver les films dont toutes les notes dépassent 10

```javascript
db.films.find(
  {
    genre: "Action",
    country: "FR",
    "grades.0": { $exists: true },
    grades: { $not: { $elemMatch: { note: { $lte: 10 } } } }
  },
  { title: 1, "grades.note": 1, _id: 0 }
)
```

On exige au moins une note et on écarte les films ayant une note inférieure ou égale à 10. Deux films correspondent. Le sujet mentionne aussi 40 au milieu de la question. Pour appliquer ce seuil, remplacer `$lte: 10` par `$lte: 40`.

### 12. Lister les genres

```javascript
db.films.distinct("genre")
```

`distinct()` renvoie chaque valeur de `genre` une seule fois. Les libellés différents dans le fichier, comme `Drame` et `Drama`, restent distincts.

### 13. Lister les lettres de grade

```javascript
db.films.distinct("grades.grade")
```

La notation avec un point va chercher les lettres dans le tableau `grades`. Pour lister les notes numériques, utiliser `grades.note`.

### 14. Trouver les films de trois acteurs à partir de leurs identifiants

```javascript
db.films.countDocuments({ "actors._id": { $exists: true } })
db.films.find({ "actors._id": { $in: ["artist:4", "artist:18", "artist:11"] } })
```

`$in` cherche au moins un des trois identifiants. Le premier résultat vaut 0 avec le fichier fourni. Les objets de `actors` contiennent uniquement le prénom, le nom et l’année de naissance. La seconde requête ne peut donc renvoyer les films demandés qu’avec un autre fichier ou une correspondance fiable entre identifiants et acteurs.

### 15. Trouver les films sans résumé

```javascript
db.films.find(
  { $or: [{ summary: null }, { summary: { $regex: "^\\s*$" } }] },
  { title: 1, _id: 0 }
)
```

Le premier filtre accepte un résumé absent ou nul. Le second accepte une chaîne vide ou composée uniquement d’espaces. Le fichier contient un résultat, *Star Wars, épisode IX*.

### 16. Trouver les films avec Leonardo DiCaprio en 1997

```javascript
db.films.find(
  { year: 1997, actors: { $elemMatch: { first_name: "Leonardo", last_name: "DiCaprio" } } },
  { title: 1, year: 1, _id: 0 }
)
```

`$elemMatch` exige que le même acteur possède ce prénom et ce nom. La condition sur l’année s’ajoute à celle sur l’acteur. Le film trouvé est *Titanic*.

### 17. Trouver les films avec Leonardo DiCaprio ou sortis en 1997

```javascript
db.films.find(
  {
    $or: [
      { actors: { $elemMatch: { first_name: "Leonardo", last_name: "DiCaprio" } } },
      { year: 1997 }
    ]
  },
  { title: 1, year: 1, _id: 0 }
)
```

`$or` garde un film dès qu’au moins une condition est vraie. Un film qui remplit les deux conditions apparaît une seule fois.
