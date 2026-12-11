# TP4 : MapReduce avec MongoDB

MapReduce est une manière de calculer des résultats sur un grand ensemble de documents en deux étapes. La fonction map lit chaque document et émet des paires clé-valeur avec `emit(clé, valeur)`. MongoDB regroupe ensuite les valeurs qui ont la même clé, et la fonction reduce les combine en un seul résultat. Par exemple, pour compter les films par genre, map émet `("Action", 1)` pour chaque film d’action, puis reduce additionne tous les 1 reçus pour la clé `Action`. Chaque document est traité indépendamment des autres, si bien que le calcul peut être réparti entre plusieurs machines. C’est ce qui a fait le succès du modèle, notamment avec Hadoop.

MongoDB peut appeler reduce plusieurs fois, sur des résultats partiels. La fonction doit donc renvoyer une valeur de la même forme que celles qu’elle reçoit. C’est pourquoi, pour une moyenne, reduce cumule une somme et un nombre de notes, et c’est la fonction finalize, appliquée une fois à la fin pour chaque clé, qui fait la division. Dans ce TP, on écrit des fonctions map et reduce pour compter, calculer des moyennes et chercher des maxima dans la collection de films.

On reprend `lesfilms.films` de l’exercice 2 du TP1. Le fichier `TP1/mongodb/exercice2/films.json` contient les notes. Le fichier `TP4/films_couchdb.json` fourni avec ce TP contient les mêmes identifiants de films, mais aucun tableau `grades`. Si la collection n’existe pas encore, la créer avec l’import décrit dans `TP1/mongodb/exercice2/reponses.md`.

```bash
mongosh lesfilms
```

La commande ouvre directement la base `lesfilms`. Les blocs suivants se lancent dans le même `mongosh`, de haut en bas. MongoDB recommande aujourd’hui les pipelines d’agrégation, mais on utilise MapReduce ici pour suivre le sujet.

## Fonctions communes

```javascript
var mr = function (map, reduce, finalize) {
  const cmd = { mapReduce: "films", map, reduce, out: { inline: 1 } };
  if (finalize) cmd.finalize = finalize;
  return db.runCommand(cmd).results;
};

var somme = function (cle, valeurs) {
  return valeurs.reduce(function (total, valeur) { return total + valeur; }, 0);
};

var cumuler = function (cle, valeurs) {
  return valeurs.reduce(function (total, valeur) {
    total.somme += valeur.somme;
    total.nombre += valeur.nombre;
    return total;
  }, { somme: 0, nombre: 0 });
};

var moyenne = function (cle, valeur) {
  return valeur.somme / valeur.nombre;
};
```

`map` émet des paires clé-valeur avec `emit()`. `reduce` regroupe les valeurs d’une même clé. Pour une moyenne, `cumuler` additionne les sommes et les effectifs. `moyenne` fait la division à la fin, une fois que toutes les valeurs ont été réunies. `inline: 1` renvoie les résultats directement.

### 1. Compter tous les films

```javascript
printjson(mr(function () { emit("films", 1); }, somme));
```

Chaque film émet 1 sous la même clé. La somme donne 278.

### 2. Compter les films par genre

```javascript
printjson(mr(function () { emit(this.genre, 1); }, somme));
```

Chaque film émet 1 sous la clé de son genre. Par exemple, `Action` donne 36.

### 3. Compter les films par réalisateur

```javascript
printjson(mr(function () {
  emit(this.director._id, 1);
}, somme));
```

La clé correspond à l’identifiant du réalisateur. On additionne les films réalisés par chaque personne.

### 4. Compter les acteurs uniques

```javascript
printjson(mr(function () {
  this.actors.forEach(function (a) {
    emit({ prenom: a.first_name, nom: a.last_name, naissance: a.birth_date }, 1);
  });
}, somme).length);
```

Le regroupement produit une ligne par combinaison prénom, nom et année de naissance. Le nombre de lignes donne 1 210 acteurs distincts selon ces trois champs.

### 5. Compter les films par année

```javascript
printjson(mr(function () { emit(this.year, 1); }, somme)
  .sort((a, b) => a._id - b._id));
```

La clé est l’année de sortie. Une fois les films comptés, `mongosh` trie les résultats par année.

### 6. Calculer la note moyenne de chaque film

```javascript
printjson(mr(function () {
  const film = { id: this._id, titre: this.title };
  this.grades.forEach(function (g) {
    emit(film, { somme: g.note, nombre: 1 });
  });
}, cumuler, moyenne));
```

Chaque note contribue à la somme et au nombre de notes du film. On garde l’identifiant avec le titre pour distinguer deux films du même nom.

### 7. Calculer la note moyenne par genre

```javascript
printjson(mr(function () {
  const genre = this.genre;
  this.grades.forEach(function (g) {
    emit(genre, { somme: g.note, nombre: 1 });
  });
}, cumuler, moyenne));
```

On rassemble toutes les notes d’un même genre. Chaque note a le même poids.

### 8. Calculer la note moyenne par réalisateur

```javascript
printjson(mr(function () {
  const id = this.director._id;
  this.grades.forEach(function (g) {
    emit(id, { somme: g.note, nombre: 1 });
  });
}, cumuler, moyenne));
```

On rassemble les notes de tous les films de chaque réalisateur. Le calcul porte sur les notes individuelles.

### 9. Trouver la note maximale et les films qui l’ont obtenue

```javascript
{
  const maximum = function (cle, notes) {
    return notes.reduce(function (a, b) { return Math.max(a, b); });
  };
  const maxParFilm = mr(function () {
    const film = { id: this._id, titre: this.title };
    this.grades.forEach(function (g) { emit(film, g.note); });
  }, maximum);
  const meilleureNote = Math.max(...maxParFilm.map(film => film.value));
  printjson(maxParFilm.filter(film => film.value === meilleureNote));
}
```

MapReduce calcule la meilleure note de chaque film. Dans `mongosh`, on compare ces maxima et on garde tous les films à égalité. La note maximale du fichier est 100.

### 10. Compter les notes strictement supérieures à 70

```javascript
printjson(mr(function () {
  this.grades.forEach(function (g) {
    if (g.note > 70) emit("notes > 70", 1);
  });
}, somme));
```

On compte les notes et non les films. Une note égale à 70 est exclue. Le fichier contient 317 notes au-dessus de 70.

### 11. Lister les acteurs de chaque genre sans doublons

```javascript
{
  const lignes = mr(function () {
    const genre = this.genre;
    this.actors.forEach(function (a) {
      emit({ genre: genre, acteur: [a.first_name, a.last_name, a.birth_date] }, 1);
    });
  }, somme);
  const parGenre = new Map();
  for (const { _id } of lignes) {
    if (!parGenre.has(_id.genre)) parGenre.set(_id.genre, []);
    parGenre.get(_id.genre).push(_id.acteur);
  }
  printjson(Array.from(parGenre, ([genre, acteurs]) => ({ genre, acteurs })));
}
```

La clé contient le genre et l’identité de l’acteur. Chaque paire n’apparaît donc qu’une fois après le regroupement. On réunit ensuite dans `mongosh` les acteurs de chaque genre.

### 12. Trouver les acteurs qui apparaissent dans le plus de films

```javascript
{
  const acteurs = mr(function () {
    const dejaVus = new Set();
    this.actors.forEach(function (a) {
      const acteur = { prenom: a.first_name, nom: a.last_name, naissance: a.birth_date };
      const id = JSON.stringify(acteur);
      if (!dejaVus.has(id)) {
        emit(acteur, 1);
        dejaVus.add(id);
      }
    });
  }, somme);
  const maximum = Math.max(...acteurs.map(a => a.value));
  printjson(acteurs.filter(a => a.value === maximum));
}
```

On compte un acteur au plus une fois par film, puis on garde tous les acteurs qui atteignent le nombre maximal de films. Dans le fichier fourni, Harrison Ford arrive en tête avec 13 films.

### 13. Classer les films par lettre de grade majoritaire

```javascript
{
  const joindre = function (cle, listes) {
    return listes.reduce(function (films, liste) {
      return films.concat(liste);
    }, []);
  };
  printjson(mr(function () {
    const compte = {};
    this.grades.forEach(function (g) {
      compte[g.grade] = (compte[g.grade] || 0) + 1;
    });
    const lettres = Object.keys(compte).sort();
    if (lettres.length === 0) return;
    let majoritaire = lettres[0];
    lettres.forEach(function (lettre) {
      if (compte[lettre] > compte[majoritaire]) majoritaire = lettre;
    });
    emit(majoritaire, [{ id: this._id, titre: this.title }]);
  }, joindre));
}
```

Pour chaque film, on choisit la lettre qui revient le plus souvent. En cas d’égalité, on prend la première dans l’ordre alphabétique. MapReduce regroupe ensuite les films selon la lettre retenue.

### 14. Calculer la note moyenne par année

```javascript
printjson(mr(function () {
  const annee = this.year;
  this.grades.forEach(function (g) {
    emit(annee, { somme: g.note, nombre: 1 });
  });
}, cumuler, moyenne).sort((a, b) => a._id - b._id));
```

La moyenne est calculée sur les notes de chaque année de sortie. On trie ensuite les années.

### 15. Trouver les réalisateurs dont la note moyenne dépasse 80

```javascript
printjson(mr(function () {
  if (this.grades.length === 0) return;
  const total = this.grades.reduce(function (s, g) { return s + g.note; }, 0);
  emit(
    { id: this.director._id, prenom: this.director.first_name, nom: this.director.last_name },
    { somme: total / this.grades.length, nombre: 1 }
  );
}, cumuler, moyenne)
  .filter(r => r.value > 80)
  .sort((a, b) => b.value - a.value));
```

On calcule d’abord la moyenne de chaque film. Chaque film contribue ensuite pour le même poids à la moyenne du réalisateur. On garde les moyennes strictement supérieures à 80. Le résultat est vide avec le fichier fourni. La moyenne la plus élevée est 79,25.

[Documentation MongoDB sur la commande MapReduce](https://www.mongodb.com/docs/manual/reference/command/mapreduce/)
