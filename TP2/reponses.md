# TP2 : Réplication et tolérance aux pannes

La réplication consiste à garder plusieurs copies des mêmes données sur plusieurs serveurs. Si un serveur tombe en panne, un autre possède encore les données et peut prendre le relais. Dans MongoDB, ces serveurs forment un replica set. Un seul membre, le Primary, reçoit les écritures. Les autres, les Secondaries, recopient ses opérations dans le même ordre. Par exemple, avec trois membres, si le Primary s’arrête, les deux restants votent et élisent l’un d’eux comme nouveau Primary. L’application peut alors continuer à écrire après une courte interruption.

Dans ce TP, on lance trois serveurs MongoDB sur la même machine, chacun sur son port, pour simuler trois machines. On les regroupe en replica set, on vérifie qu’une écriture faite sur le Primary se retrouve sur un Secondary, puis on provoque une bascule. Les questions portent ensuite sur les élections et la majorité, les arbitres, les membres retardés ou cachés, et les options qui règlent où l’on lit (`readPreference`) et combien de membres doivent confirmer une écriture (`writeConcern`).

## Mettre en place le replica set

Démarrer trois serveurs locaux depuis la racine du dépôt. Les ports 27117 à 27119 laissent disponibles les ports du MongoDB du premier TP. Chaque membre a son propre dossier de données et son propre journal.

```bash
mkdir -p .nosql-local/tp2/{n1,n2,n3}
mongod --replSet rsTP2 --port 27117 --bind_ip localhost --dbpath .nosql-local/tp2/n1 --logpath .nosql-local/tp2/n1/mongod.log --fork
mongod --replSet rsTP2 --port 27118 --bind_ip localhost --dbpath .nosql-local/tp2/n2 --logpath .nosql-local/tp2/n2/mongod.log --fork
mongod --replSet rsTP2 --port 27119 --bind_ip localhost --dbpath .nosql-local/tp2/n3 --logpath .nosql-local/tp2/n3/mongod.log --fork
mongosh --port 27117
```

Dans `mongosh`, initialiser la configuration une seule fois.

```javascript
rs.initiate({
  _id: "rsTP2",
  members: [
    { _id: 0, host: "localhost:27117" },
    { _id: 1, host: "localhost:27118" },
    { _id: 2, host: "localhost:27119" }
  ]
})
```

Attendre l’élection, puis ouvrir une connexion qui suit le Primary lors des bascules.

```bash
mongosh 'mongodb://localhost:27117,localhost:27118,localhost:27119/?replicaSet=rsTP2'
```

```javascript
rs.status().members.map(({ name, stateStr }) => ({ name, stateStr }))
db.getSiblingDB("tp2").films.updateOne(
  { _id: 1 },
  { $set: { titre: "Film de test" } },
  { upsert: true, writeConcern: { w: "majority", wtimeout: 5000 } }
)
```

La première commande affiche les rôles. La seconde écrit un film de test et attend la confirmation de la majorité, dans la limite de cinq secondes. On peut ensuite vérifier la réplication en se connectant à un membre affiché comme Secondary. Adapter le port d’après `rs.status()`.

```bash
mongosh 'mongodb://localhost:27118/tp2?directConnection=true&readPreference=secondary'
```

```javascript
db.films.findOne({ _id: 1 })
```

De retour sur la connexion au replica set, noter le Primary, lancer `rs.stepDown(60)`, puis vérifier le nouveau Primary après l’élection. Pendant la bascule, une commande peut échouer et devoir être relancée.

## Partie 1. Compréhension

1. **Replica Set.** Groupe de serveurs MongoDB qui répliquent les mêmes données et peuvent élire un Primary.
2. **Primary.** Il traite les écritures, tient le journal des opérations appelé oplog et répond par défaut aux lectures.
3. **Secondaries.** Ils copient et appliquent les opérations du Primary. Un Secondary éligible peut prendre sa place.
4. **Écritures sur un Secondary.** Les écritures applicatives passent par le Primary afin de garder un ordre commun des opérations. Le Secondary applique ensuite ces opérations.
5. **Cohérence forte.** Une lecture linéarisable reflète les écritures à la majorité terminées avant son lancement. MongoDB permet ce niveau pour les lectures ciblant un seul document, sur le Primary, avec les options de la question 23.
6. **Préférences de lecture.** `primary` lit sur le Primary. `secondary` lit sur un Secondary et peut voir des données en retard.
7. **Lecture secondaire.** Elle peut servir à répartir les lectures d’un tableau de bord ou d’un traitement analytique qui accepte un léger retard.

## Partie 2. Commandes et configuration

### 8. Initialiser

```javascript
rs.initiate()
```

La commande sans argument initialise un membre seul avec la configuration par défaut. La commande de démarrage ci-dessus fournit les trois membres explicitement.

### 9. Ajouter un membre

```javascript
rs.add("localhost:27120")
```

Lancer d’abord un nouveau `mongod` avec `--replSet rsTP2`, un dossier différent et ce port. Exécuter ensuite `rs.add()` depuis le Primary.

### 10. Consulter l’état

```javascript
rs.status()
```

Affiche les membres, leur état, leur santé et les informations de réplication.

### 11. Identifier les rôles

```javascript
rs.status().members.map(({ name, stateStr }) => ({ name, stateStr }))
```

Le champ `stateStr` indique notamment `PRIMARY`, `SECONDARY` ou `ARBITER`.

### 12. Demander au Primary de céder sa place

```javascript
rs.stepDown(60)
```

Le Primary se retire pendant 60 secondes si les conditions de bascule sont réunies. Un Secondary éligible et suffisamment à jour peut être élu. La commande standard évite de dégrader la disponibilité si aucun candidat prêt ne peut prendre la relève.

### 13. Ajouter un arbitre

```javascript
rs.addArb("localhost:27121")
```

Démarrer ce membre avec le même nom de replica set avant de l’ajouter. Il vote sans héberger les données. Pour reproduire la topologie de la question 21, utiliser une configuration de test séparée avec exactement deux membres de données et un arbitre. Ajouter un arbitre au groupe de trois membres déjà créé donnerait quatre votants.

### 14. Configurer un secondaire retardé

```javascript
{
  const cfg = rs.conf();
  const membre = cfg.members.find(m => m.host === "localhost:27119");
  membre.priority = 0;
  membre.hidden = true;
  membre.votes = 0;
  membre.secondaryDelaySecs = 120;
  rs.reconfig(cfg);
}
```

Sur le Primary, choisir un membre qui est actuellement Secondary. `secondaryDelaySecs` est le nom actuel du paramètre `slaveDelay` cité dans le sujet. Le retard est volontaire. Le membre est caché, inéligible et sans vote, pour éviter de faire attendre les écritures à la majorité à cause de cette copie.

## Partie 3. Résilience

15. **Panne sans majorité.** Aucun candidat ne peut être élu. Les écritures attendent le retour d’une majorité. Selon la préférence de lecture et les membres encore accessibles, des lectures sur un Secondary peuvent rester possibles.
16. **Choix du Primary.** Il faut un candidat éligible et une majorité des votes. L’état de réplication et la priorité des membres influencent l’élection. Un membre de priorité 0 ne peut pas être élu.
17. **Élection.** Les membres votants se mettent d’accord sur un nouveau Primary, par exemple après une panne ou un retrait volontaire.
18. **Auto-dégradation.** Si le Primary perd le contact avec la majorité des votants, il finit par céder son rôle. Le terme désigne ici ce retrait automatique.
19. **Nombre impair.** Trois votants exigent deux votes et supportent la perte d’un votant. Quatre exigent trois votes et supportent aussi la perte d’un seul. C’est le nombre de votants qui compte.
20. **Partition réseau.** Seul le côté qui réunit une majorité peut élire ou conserver durablement un Primary. Le côté minoritaire peut servir des lectures secondaires selon sa configuration, avec un risque de retard.

## Partie 4. Scénarios pratiques

21. **Primary injoignable avec un Secondary et un arbitre.** Les deux membres restants peuvent réunir deux votes sur trois et élire le Secondary, s’il est éligible. L’arbitre ne peut pas confirmer une écriture. Une écriture exigeant deux confirmations de membres de données attendra le retour de l’autre membre ou expirera.

Pour reproduire ce scénario sans modifier le premier groupe, démarrer trois autres membres depuis la racine du dépôt.

```bash
mkdir -p .nosql-local/tp2/{psa1,psa2,psa3}
mongod --replSet rsPSA --port 27317 --bind_ip localhost --dbpath .nosql-local/tp2/psa1 --logpath .nosql-local/tp2/psa1/mongod.log --fork
mongod --replSet rsPSA --port 27318 --bind_ip localhost --dbpath .nosql-local/tp2/psa2 --logpath .nosql-local/tp2/psa2/mongod.log --fork
mongod --replSet rsPSA --port 27319 --bind_ip localhost --dbpath .nosql-local/tp2/psa3 --logpath .nosql-local/tp2/psa3/mongod.log --fork
mongosh --port 27317
```

```javascript
rs.initiate({
  _id: "rsPSA",
  members: [
    { _id: 0, host: "localhost:27317", priority: 2 },
    { _id: 1, host: "localhost:27318" },
    { _id: 2, host: "localhost:27319", arbiterOnly: true }
  ]
})
```

Une fois le Primary confirmé sur 27317 et le Secondary sur 27318, arrêter le Primary de ce groupe local et interroger le membre restant.

```bash
mongosh 'mongodb://localhost:27317/admin?directConnection=true' --eval 'db.shutdownServer()'
mongosh --port 27318 --eval 'rs.status().members.map(m => ({ adresse: m.name, role: m.stateStr }))'
```

La connexion à 27317 se ferme au moment de l’arrêt. Attendre la fin de l’élection et répéter la commande d’état pour observer le nouveau Primary. Le serveur initial peut être relancé avec sa commande de démarrage et le même dossier de données.

22. **Retard de deux minutes.** Le membre applique les écritures avec le délai prévu. Il peut aider à récupérer la version d’un document avant une suppression accidentelle détectée rapidement.
23. **Lecture à jour après une bascule.** Utiliser `readPreference: "primary"` et, pour lire un document unique, `readConcern: { level: "linearizable" }` avec un `maxTimeMS`. Faire les écritures concernées avec `writeConcern: { w: "majority" }`. Une lecture peut attendre ou échouer pendant une bascule.
24. **Deux confirmations.** Utiliser `writeConcern: { w: 2, wtimeout: 5000 }`. Dans un groupe de trois membres de données votants, `w: "majority"` correspond aussi à deux confirmations. Un arbitre ne confirme pas les écritures.
25. **Donnée secondaire obsolète.** Le Secondary n’a pas encore appliqué l’écriture. Lire sur le Primary pour éviter le retard de cette copie. Pour la garantie stricte après bascule, appliquer la question 23.

### 26. Trouver le Primary actuel

```javascript
rs.status().members.find(m => m.stateStr === "PRIMARY")?.name
```

On récupère l’adresse du membre qui apparaît comme Primary.

### 27. Faire une bascule manuelle

```javascript
rs.printSecondaryReplicationInfo()
rs.stepDown(60)
```

Vérifier la majorité et la présence d’un Secondary éligible à jour avant la bascule. Le client se connecte au replica set avec plusieurs adresses et retrouve le nouveau Primary. Une courte interruption des écritures reste possible.

### 28. Ajouter un Secondary en fonctionnement

```javascript
rs.add("localhost:27120")
rs.status()
```

Démarrer le nouveau processus avec le nom du replica set et un dossier vide, l’ajouter depuis le Primary, puis attendre la fin de la synchronisation initiale et l’état `SECONDARY`. Si le membre a déjà été ajouté à la question 9, vérifier directement son état.

### 29. Retirer un membre

```javascript
rs.remove("localhost:27120")
```

Exécuter depuis le Primary, si le membre a été ajouté. Vérifier que les membres restants forment un groupe suffisamment redondant.

### 30. Cacher un Secondary

```javascript
{
  const cfg = rs.conf();
  const membre = cfg.members.find(m => m.host === "localhost:27119");
  membre.priority = 0;
  membre.hidden = true;
  rs.reconfig(cfg);
}
```

Le membre caché est exclu de la sélection habituelle des clients. On peut l’utiliser pour une sauvegarde ou un traitement dédié via une connexion directe.

### 31. Donner la préférence à un membre éligible

```javascript
{
  const cfg = rs.conf();
  const membre = cfg.members.find(m => m.host === "localhost:27118");
  membre.priority = 2;
  rs.reconfig(cfg);
}
```

Si le membre est sain, visible et votant, cette priorité le rend préférable à un membre de priorité 1. L’élection dépend toujours de son état et du quorum.

### 32. Vérifier le retard

```javascript
rs.printSecondaryReplicationInfo()
```

Comparer le dernier temps de réplication de chaque Secondary au temps du Primary. Le retard est indiqué en secondes.

### 33. Empêcher temporairement l’élection d’un Secondary

```javascript
rs.freeze(120)
```

Exécuter sur le Secondary concerné via une connexion directe. Il devient inéligible pendant 120 secondes, par exemple lors d’une maintenance. `rs.freeze(0)` annule le délai.

34. **Redémarrer le replica set.** Redémarrer les membres un par un et attendre le retour de chacun avant de passer au suivant. Pour le Primary, demander une bascule d’abord. Reprendre les mêmes ports, le même `--replSet` et les mêmes `--dbpath`. La configuration est conservée sur disque et `rs.initiate()` ne doit pas être rejoué.

### 35. Surveiller la réplication

```bash
tail -f .nosql-local/tp2/{n1,n2,n3}/mongod.log
```

Les journaux montrent notamment les élections et les changements d’état. Dans `mongosh`, `rs.status()` et `rs.printSecondaryReplicationInfo()` complètent la surveillance.

## Questions complémentaires

La numérotation du sujet passe directement de 35 à 37.

37. **Arbitre.** Il apporte un vote au quorum. Il ne maintient pas de copie des données et ne peut pas remplacer le Primary.
38. **Latence de réplication.** Comparer dans `rs.status()` les temps de dernière opération des membres. Le temps réseau indiqué par les échanges entre membres est une autre mesure.
39. **Commande de retard.** `rs.printSecondaryReplicationInfo()` affiche le retard des Secondaries.
40. **Asynchrone ou synchrone.** Les Secondaries appliquent les opérations de façon asynchrone. Le client peut toutefois demander au Primary d’attendre plusieurs confirmations avant de valider l’écriture côté application.
41. **Modifier en fonctionnement.** `rs.reconfig()` applique une nouvelle configuration sans redémarrage des processus. Certaines modifications peuvent provoquer une élection.
42. **Secondary très en retard.** Il peut rattraper son retard si les opérations manquantes sont encore dans l’oplog. Au-delà de la fenêtre conservée, une resynchronisation peut être nécessaire.
43. **Conflits.** Les membres suivent l’historique du Primary élu. Après une bascule, les opérations divergentes d’un ancien Primary peuvent être annulées lors d’un rollback, notamment si elles n’avaient pas été confirmées à la majorité.
44. **Plusieurs Primarys.** Le déroulement d’une élection repose sur des majorités qui se recoupent. Lors d’une partition, un ancien Primary peut transitoirement se croire encore Primary, mais seul le côté majoritaire peut confirmer de nouvelles écritures à la majorité.
45. **Secondaries et écritures.** `readPreference` choisit où lire. Les écritures applicatives restent dirigées vers le Primary, même avec une préférence de lecture secondaire.
46. **Réseau instable.** Il peut provoquer des élections répétées, des retards de réplication et des délais d’attente d’écriture, surtout si les membres perdent leur majorité.

[Documentation MongoDB sur la réplication](https://www.mongodb.com/docs/manual/replication/)
