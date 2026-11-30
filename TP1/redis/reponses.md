# TP1 : Premiers pas avec Redis

Ce TP est une première prise en main de Redis, une base de données NoSQL de type clé-valeur. Une clé est un nom qui permet de retrouver une valeur. Par exemple, la clé `macle` peut contenir du texte. Une valeur peut aussi être une liste, un ensemble, un ensemble trié ou un hash. Redis garde principalement ses données en mémoire vive pour y accéder rapidement.

## Lancer Redis avec Docker

```bash
docker run -d --name redis-tp redis
```

Cette commande crée et démarre le conteneur `redis-tp`.

```bash
docker exec -it redis-tp redis-cli
```

Cette commande ouvre `redis-cli`, le client dans lequel on tape les commandes du TP. Si le conteneur est déjà démarré, on passe directement à cette commande.

Les résultats indiqués ci-dessous supposent que les clés du TP sont absentes au départ et que les commandes sont exécutées dans l’ordre.

## Manipulation des clés

```text
SET macle "macle"
```

`SET` crée la clé ou remplace sa valeur. Ici, on y stocke le texte `macle`.

```text
GET macle
```

`GET` lit la valeur de la clé. On récupère ici le texte `macle`.

```text
SET macle 10
```

On remplace le texte par `10` pour pouvoir utiliser la clé comme compteur. Les quatre commandes qui suivent attendent une valeur entière.

```text
INCR macle
```

`INCR` ajoute 1. Le compteur passe à 11.

```text
INCRBY macle 5
```

`INCRBY` ajoute le nombre indiqué. Le compteur passe à 16.

```text
DECR macle
```

`DECR` retire 1. Le compteur passe à 15.

```text
DECRBY macle 3
```

`DECRBY` retire le nombre indiqué. Le compteur passe à 12.

```text
EXPIRE macle 120
```

`EXPIRE` fixe la durée de vie restante de la clé à 120 secondes.

```text
TTL macle
```

`TTL` indique le temps restant en secondes. Il renvoie `-1` si la clé existe sans expiration et `-2` si elle est absente.

```text
DEL macle
```

`DEL` supprime la clé et sa valeur. Il renvoie `1` si la clé a été supprimée.

## Manipulation des listes

Une liste garde ses éléments dans un ordre précis. Les indices commencent à `0` et `-1` désigne le dernier élément.

```text
LPUSH maliste "Aicha" "Yacine" "Amine"
```

`LPUSH` ajoute chaque élément au début, à gauche. La liste contient alors Amine, Yacine, Aicha.

```text
RPUSH maliste "Leonard" "Costa"
```

`RPUSH` ajoute les éléments à la fin, à droite. Leonard et Costa arrivent dans cet ordre.

```text
LRANGE maliste 0 -1
```

`LRANGE` lit les éléments entre deux indices inclus. Ici, on lit toute la liste.

```text
LPOP maliste
```

`LPOP` retire et renvoie le premier élément, ici Amine.

```text
RPOP maliste
```

`RPOP` retire et renvoie le dernier élément, ici Costa.

```text
LLEN maliste
```

`LLEN` donne le nombre d’éléments restants, ici 3.

```text
LRANGE maliste 0 -1
```

On relit la liste après les retraits. Il reste Yacine, Aicha et Leonard.

## Manipulation des ensembles

Un ensemble contient des éléments uniques. L’ordre dans lequel Redis les affiche peut varier.

```text
SADD monset "Anglais" "Francais" "Espagnol"
```

`SADD` ajoute les trois langues. Un élément déjà présent ne compte pas comme un nouvel ajout.

```text
SMEMBERS monset
```

`SMEMBERS` affiche tous les éléments de l’ensemble.

```text
SISMEMBER monset "Anglais"
```

`SISMEMBER` teste si un élément est présent. Il renvoie ici `1`, et renverrait `0` pour un élément absent.

```text
SREM monset "Allemand"
```

`SREM` retire l’élément indiqué s’il est présent. Ici, il renvoie `0` car Allemand n’a pas été ajouté.

```text
SCARD monset
```

`SCARD` compte les éléments de l’ensemble. Il y en a 3.

```text
SADD monsetpays "Angleterre" "France" "Espagne"
```

On ajoute les trois pays à un deuxième ensemble.

```text
SUNION monset monsetpays
```

`SUNION` renvoie les éléments présents dans au moins un des deux ensembles, une seule fois chacun. Les ensembles restent tels quels.

## Manipulation des ensembles triés

Dans un ensemble trié, chaque élément est unique et possède un score qui détermine sa position.

```text
ZADD monsetord 1 "Anglais" 2 "Francais" 3 "Espagnol"
```

`ZADD` ajoute chaque élément avec son score. Si un élément existe déjà, son score est mis à jour.

```text
ZRANGE monsetord 0 -1
```

`ZRANGE` affiche ici tous les éléments du plus petit au plus grand score.

```text
ZREM monsetord "Francais"
```

`ZREM` retire Francais de l’ensemble trié.

```text
ZSCORE monsetord "Anglais"
```

`ZSCORE` lit le score d’Anglais, ici `1`.

```text
ZRANK monsetord "Espagnol"
```

`ZRANK` donne la position dans l’ordre des scores, en commençant à `0`. Après le retrait de Francais, Espagnol est au rang `1`.

## Manipulation des hashes

Un hash regroupe plusieurs champs et leurs valeurs sous une même clé, comme les propriétés d’un objet.

```text
HSET monhachage elem1 "valeur1" elem2 "valeur2"
```

`HSET` crée ou modifie les champs indiqués. Ici, on crée deux champs dans `monhachage`.

```text
HGET monhachage elem1
```

`HGET` lit la valeur d’un champ. Ici, il renvoie `valeur1`.

```text
HGETALL monhachage
```

`HGETALL` renvoie tous les champs et leurs valeurs.

```text
HDEL monhachage elem1
```

`HDEL` retire le champ `elem1` et sa valeur.

```text
HLEN monhachage
```

`HLEN` compte les champs restants. Il en reste un.

```text
HEXISTS monhachage elem2
```

`HEXISTS` vérifie si le champ existe. Il renvoie ici `1` pour `elem2`.

