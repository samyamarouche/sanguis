# ROSA — Cahier des Charges

**Projet :** ROSA (Rohilat & Samy)  
**Nom du projet :** SANGUIS
**Type :** Jeu de cartes multijoueur en ligne  
**Version du document :** 2.0  
**Date :** Juin 2026

---

## Sommaire

1. [Concept et univers](#1-concept-et-univers)
2. [Boucle de gameplay](#2-boucle-de-gameplay)
3. [Règles du jeu — détail complet](#3-règles-du-jeu--détail-complet)
4. [Archétypes de monstres](#4-archétypes-de-monstres)
5. [Catalogue résumé des cartes](#5-catalogue-résumé-des-cartes)
6. [Principe de puissance selon les dés](#6-principe-de-puissance-selon-les-dés)
7. [Types d'effets](#7-types-deffets)
8. [Conditions de victoire](#8-conditions-de-victoire)
9. [Multijoueur en ligne](#9-multijoueur-en-ligne)
10. [Comptes, monnaie et collection](#10-comptes-monnaie-et-collection)
11. [Architecture technique — MVP API Python](#11-architecture-technique--mvp-api-python)
12. [Routes API HTTP](#12-routes-api-http)
13. [Structure du projet](#13-structure-du-projet)
14. [Évolutions futures](#14-évolutions-futures)

---

## 1. Concept et univers

ROSA : Sanguis est un jeu de stratégie au tour par tour mêlant **deckbuilding** et **dés**. L'univers est fantastique et sombre : chaque joueur incarne un **Invocateur** qui cherche à assembler une armée de créatures monstrueuses pour déclencher une **Grande Invocation** — un être d'une puissance démesurée — avant ses adversaires.

L'objectif est de construire le rituel le plus puissant possible en combinant :

- un **Grimoire** personnel (effets passifs permanents) ;
- des **Monstres** recrutés sur un marché commun appelé la **Fosse** en dépensant du **Sang** ;
- des **Grandes Invocations** réalisées en sacrifiant des monstres lors d'un **Rituel**.

La ressource centrale est le **Sang** : il sert à recruter des monstres et mesure la puissance rituelle accumulée. Pour gagner, il faut atteindre un seuil de Sang tout en ayant complété suffisamment de Grandes Invocations — ou déclencher une victoire instantanée via un effet rare.

---

## 2. Boucle de gameplay

```
[Début de partie]
  └── Attribution d'un Grimoire aléatoire à chaque Invocateur
  └── 8 Sang initial par Invocateur
  └── Fosse initialisée (5 monstres visibles)
  └── Tirage d'ordre : 1d6 par joueur, le plus petit commence

[Tour d'un Invocateur]
  ├── Phase 1 : Lancer les dés          (rollDice)
  │     └── 2d6 → déclenche les effets du Grimoire, des Monstres et des Grandes Invocations
  ├── Phase 2 : Recrutement ou passer   (recruitOrSkip)
  │     └── Acheter un ou plusieurs monstres à 4 Sang chacun
  │     └── La Fosse se recompléte immédiatement après chaque achat
  ├── Phase 3 : Rituel ou passer        (ritualOrSkip)
  │     └── Sacrifier des monstres pour compléter une Grande Invocation
  └── Phase 4 : Fin de tour             (endTurn)

[Fin de manche]
  └── Recalcul de l'ordre : le joueur ayant fait la plus petite somme joue en premier

[Condition de victoire]
  └── ≥ 40 Sang ET ≥ 15 points d'Invocation cumulés
  └── OU victoire instantanée sur effet spécial
```

---

## 3. Règles du jeu — détail complet

### 3.1 Constantes de partie

| Paramètre | Valeur | Description |
|---|---|---|
| Joueurs | 2 à 5 | Nombre d'Invocateurs par partie |
| Sang initial | 8 | Chaque Invocateur commence avec 8 Sang |
| Coût de recrutement | 4 Sang | Prix pour recruter un monstre depuis la Fosse |
| Victoire (Sang) | 40 | Seuil de Sang pour remplir la première condition |
| Victoire (Invocations) | 15 | Somme des coûts d'invocation requis |
| Monstres visibles (Fosse) | 5 | Taille du marché partagé |
| Dés par tour | 2d6 | Somme entre 2 et 12 |
| Exemplaires par monstre (pioche) | 3 | Chaque monstre existe en 3 copies |

### 3.2 Mise en place

1. Chaque Invocateur reçoit un **Grimoire** tiré aléatoirement.
2. Chaque Invocateur commence avec **8 Sang**.
3. La **Fosse** est constituée : 5 monstres visibles tirés depuis la pioche.
4. Chaque joueur lance **1d6** ; le plus petit score joue en premier (ex-aequo : identifiant joueur).

### 3.3 Phase 1 — Lancer les dés (`rollDice`)

L'Invocateur actif lance 2d6. La somme (2–12) déclenche les effets de :
- son Grimoire ;
- chaque Monstre recruté dans son armée ;
- chaque Grande Invocation complétée.

Les effets sont résolus dans l'ordre : Grimoire → Monstres (ordre de recrutement) → Grandes Invocations. Tout est consigné dans le journal de partie.

### 3.4 Phase 2 — Recrutement (`recruitOrSkip`)

L'Invocateur peut recruter autant de monstres qu'il le souhaite depuis la Fosse, à **4 Sang** par monstre, dans la limite de son Sang disponible. La Fosse se recompléte à 5 immédiatement après chaque achat. Si la pioche est vide, elle est reconstruite (catalogue × 3, mélangé).

### 3.5 Phase 3 — Rituel (`ritualOrSkip`)

L'Invocateur peut compléter une **Grande Invocation** en sacrifiant les monstres requis par sa recette. Contraintes :
- Une recette ne peut être complétée **qu'une seule fois** par Invocateur ;
- Le total des coûts d'invocation possédés ne peut **pas dépasser 15** ;
- Certaines recettes imposent un **archétype spécifique** pour les monstres sacrifiés ;
- Certaines recettes imposent une **Fusion** : deux monstres d'archétypes différents, libérant un effet bonus supplémentaire permanent.

Un rituel réussi envoie l'Invocateur directement en phase de fin de tour.

### 3.6 Phase 4 — Fin de tour (`endTurn`)

L'Invocateur confirme la fin de son tour. Le suivant commence à la phase de lancer de dés.

### 3.7 Fin de manche

Quand tous les Invocateurs ont joué, l'ordre est recalculé : celui ayant obtenu la **plus petite somme de dés** joue en premier la manche suivante.

### 3.8 Mécanique du Sang

| Source | Détail |
|---|---|
| Départ | 8 Sang |
| Gain | Effets des cartes sur un lancer de dés |
| Dépense | Recruter un monstre (−4 Sang) |

---

## 4. Archétypes de monstres

Chaque monstre appartient à un **archétype**. Les archétypes ouvrent des synergies et des conditions d'activation. Chaque Grimoire est affilié à un archétype et amplifie ses effets lorsque l'Invocateur possède des monstres du même type.

| Archétype | Thème | Particularité mécanique |
|---|---|---|
| **Démon** | Sombre, chaotique | Bonus forts sur lancers élevés (10–12) ; certains volent du Sang |
| **Ange** | Lumière, protection | Bonus stables sur lancers médians (5–8) ; synergies entre Anges |
| **Gobelin** | Quantitatif, fourbe | Bonus modestes actifs sur large plage ; bonus multiplicatifs par nombre de Gobelins |
| **Dragon** | Puissance brute | Effets rares mais dévastateurs sur valeurs extrêmes (2 ou 12) |
| **Mort-Vivant** | Résurrection | Bonus sur sacrifice ; peuvent revenir depuis le cimetière |
| **Élémentaire** | Équilibre naturel | Bonus selon parité du lancer (pair / impair) |
| **Chimère** | Hybride | Archétype exclusif aux monstres issus d'une Fusion ; effets mixtes des deux archétypes parents |

### Synergies d'archétype

- `+X Sang par [Archétype] recruté` : bonus multiplié par le nombre de monstres de cet archétype dans l'armée.
- **Condition d'activation** : un effet ne se déclenche que si ≥ N monstres d'un archétype sont présents.
- **Grande Invocation d'archétype** : certaines recettes exigent des monstres d'un type précis.
- **Fusion** : sacrifice de deux monstres d'archétypes différents pour créer une Grande Invocation Chimère avec un effet bonus unique.

---

## 5. Catalogue résumé des cartes

Le catalogue complet et détaillé est disponible dans le fichier **`CATALOGUE_CARTES.md`**. Ce document résume les grandes catégories.

| Catégorie | Nombre de cartes | Recrutement |
|---|---|---|
| Grimoires | 6 | Attribué aléatoirement en début de partie |
| Monstres communs | 24 | Recrutables depuis la Fosse (4 Sang) |
| Monstres rares | 18 | Recrutables depuis la Fosse (4 Sang) |
| Monstres épiques | 12 | Recrutables depuis la Fosse (4 Sang) |
| Grandes Invocations (standard) | 12 | Par Rituel (sacrifice de monstres) |
| Grandes Invocations (Fusion) | 8 | Par Fusion (2 archétypes différents requis) |
| Grandes Invocations (légendaires) | 4 | Par Rituel complexe (5+ monstres) |

---

## 6. Principe de puissance selon les dés

La puissance d'un effet est directement liée à la **distance de son déclencheur par rapport à 7** (valeur médiane du 2d6).

| Valeur déclencheur | Distance à 7 | Probabilité naturelle | Puissance de l'effet |
|---|---|---|---|
| 7 | 0 | ~16,7 % | Faible (+1 à +2 Sang) |
| 6 ou 8 | 1 | ~13,9 % | Modéré (+2 à +3 Sang) |
| 5 ou 9 | 2 | ~11,1 % | Moyen (+3 à +4 Sang) |
| 4 ou 10 | 3 | ~8,3 % | Fort (+4 à +5 Sang) |
| 3 ou 11 | 4 | ~5,6 % | Très fort (+5 à +7 Sang ou effet spécial) |
| 2 ou 12 | 5 | ~2,8 % | Extrême (+8 Sang, vol, résurrection, victoire) |

> **Règle de Fusion** : les monstres obtenus par Fusion ne respectent pas cette règle — ils ont des effets fixes puissants indépendants du déclencheur, car leur coût de création est déjà élevé.

---

## 7. Types d'effets

| Type | Comportement |
|---|---|
| `gainBlood` | Ajoute un montant fixe de Sang si le déclencheur correspond |
| `gainBloodPerSameArchetype` | Bonus × nombre de monstres du même archétype recruté |
| `gainBloodPerMonster` | Bonus × nombre total de monstres recrutés |
| `gainBloodPerSacrificed` | Bonus × nombre de monstres sacrifiés ce tour |
| `gainBloodPerInvocation` | Bonus × nombre de Grandes Invocations complétées |
| `activateOtherCards` | Force l'activation des effets d'autres cartes sans déclencheur |
| `stealBlood` | Vole du Sang à un adversaire (ciblé ou aléatoire) |
| `resurrectMonster` | Remet un monstre sacrifié en jeu depuis le cimetière |
| `fuseBonus` | Effet permanent bonus octroyé lors d'une Fusion réussie |
| `winInstantly` | Victoire immédiate de l'Invocateur actif |

---

## 8. Conditions de victoire

### 8.1 Victoire standard

L'Invocateur gagne si **les deux conditions sont remplies simultanément** à la fin de la phase de dés :

- **≥ 40 Sang** ;
- **≥ 15 points de coût d'invocation cumulé** sur ses Grandes Invocations.

### 8.2 Victoire instantanée

La Grande Invocation légendaire **L'Ancien — Ruine Absolue** possède l'effet `winInstantly` déclenché sur un lancer de **12**. Si actif et que l'Invocateur lance 12, il gagne immédiatement sans vérifier les seuils.

---

## 9. Multijoueur en ligne

### 9.1 Principe général

- Le serveur héberge les parties et fait **autorité absolue** sur l'état du jeu (`GameEngine`).
- Les clients envoient des actions ; le serveur valide et diffuse les mises à jour.
- Chaque connexion WebSocket est authentifiée par un **jeton JWT**.

### 9.2 Flux de connexion

```
Inscription / Connexion
        ↓
Accueil (profil, Gemmes, multijoueur, collection)
        ↓
Créer une partie  OU  Rejoindre (code ROSA-XXXX)
        ↓
Lobby (attente, partage du code, lancement par l'hôte)
        ↓
Partie (tours synchronisés via WebSocket)
        ↓
Victoire ou abandon → retour accueil
```

### 9.3 Salles et codes

- Code de salle au format `ROSA-XXXX` (4 caractères alphanumériques).
- L'hôte lance la partie dès qu'au moins 2 Invocateurs sont connectés.
- Reconnexion possible avec la session stockée tant que la salle est active.
- Salles vides supprimées après **30 minutes** d'inactivité.

### 9.4 Messages WebSocket

**Client → Serveur**

| Type | Payload | Rôle |
|---|---|---|
| `CREATE_ROOM` | `{ maxPlayers }` | Créer une salle |
| `JOIN_ROOM` | `{ code }` | Rejoindre par code |
| `LEAVE_ROOM` | — | Quitter la salle |
| `START_GAME` | — | Lancer (hôte uniquement) |
| `DISPATCH` | `{ action }` | Envoyer une action de jeu |
| `RECONNECT` | `{ code, sessionId }` | Reprendre une session |

**Serveur → Client**

| Type | Rôle |
|---|---|
| `ROOM_CREATED` | Salle créée (code + sessionId) |
| `ROOM_JOINED` | Rejoint ou reconnecté au lobby |
| `LOBBY_UPDATE` | Mise à jour des joueurs / statut |
| `GAME_STARTED` | Début de partie (état initial + actions légales) |
| `STATE_UPDATE` | Nouvel état après une action |
| `ERROR` | Erreur (code + message) |
| `KICKED` | Expulsion de la salle |

### 9.5 Codes d'erreur réseau

| Code | Signification |
|---|---|
| `ROOM_NOT_FOUND` | Code de partie invalide |
| `ROOM_FULL` | Salle complète |
| `ROOM_IN_GAME` | La partie a déjà commencé |
| `NOT_HOST` | Action réservée à l'hôte |
| `NOT_YOUR_TURN` | Ce n'est pas votre tour |
| `INVALID_ACTION` | Action non autorisée |
| `ALREADY_IN_ROOM` | Déjà dans une autre salle |
| `UNAUTHORIZED` | Session expirée ou invalide |

---

## 10. Comptes, monnaie et collection

### 10.1 Compte utilisateur

- Inscription : identifiant (3–24 caractères alphanum. + `_`), mot de passe (≥ 8 caractères), pseudo (2–20 caractères).
- Le pseudo est modifiable depuis l'accueil.

### 10.2 Gemmes (monnaie méta)

| Événement | Montant |
|---|---|
| Victoire en multijoueur | +150 Gemmes |
| Tirage Gacha | −60 Gemmes |
| Doublon au Gacha | +20 % du coût remboursé |

Les Gemmes ne sont jamais visibles pendant une partie.

### 10.3 Gacha et collection

- **Booster** : 60 Gemmes — révèle une carte aléatoire selon les raretés.
- **Collection** : toutes les cartes du pool, regroupées par rareté et archétype.
- Cartes non possédées : silhouette grisée.
- Les cartes collectionnées sont à terme des **skins cosmétiques** pour les cartes en jeu.

### 10.4 Raretés et poids de tirage

| Rareté | Poids de tirage |
|---|---|
| Commun | 50 % |
| Rare | 30 % |
| Épique | 15 % |
| Légendaire | 5 % |

---

## 11. Architecture technique — MVP API Python

### 11.1 Philosophie du MVP

Le premier livrable est une **API Python pure** sans interface graphique. Elle expose l'intégralité de la logique de jeu via des endpoints HTTP et un canal WebSocket. L'interface graphique est découplée et viendra dans une phase ultérieure.

### 11.2 Stack technique

| Composant | Technologie |
|---|---|
| Moteur de jeu | Python 3.12+ (`rosa_engine`) |
| Serveur HTTP + WS | FastAPI + `websockets` |
| Persistance | SQLite (`aiosqlite`) |
| Authentification | JWT (`PyJWT`) + `bcrypt` |
| Tests | `pytest` |
| Containerisation | Docker + Docker Compose |

### 11.3 Modules du moteur (`rosa_engine`)

| Module | Responsabilité |
|---|---|
| `engine.py` | `GameEngine` — état, actions, validation |
| `dice.py` | Tirage de dés, graine debug |
| `effects.py` | Résolution de tous les types d'effets |
| `fusion.py` | Logique de Fusion (archétypes mixtes) |
| `victory.py` | Vérification des conditions de victoire |
| `types.py` | `GameState`, `GameAction`, types partagés |
| `catalog/grimoires.py` | Définitions des Grimoires |
| `catalog/monsters.py` | Définitions des Monstres + archétypes |
| `catalog/invocations.py` | Définitions des Grandes Invocations |
| `catalog/collectibles.py` | Pool gacha et raretés |

### 11.4 Contraintes

- Le moteur est **sans I/O** (testable en isolation totale).
- L'état du jeu (`GameState`) est transmis en intégralité après chaque action.
- Les actions sont des objets JSON sérialisables.

---

## 12. Routes API HTTP

### 12.1 Authentification

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/health` | Santé du serveur |
| `POST` | `/api/auth/register` | Inscription → `{ token, user }` |
| `POST` | `/api/auth/login` | Connexion → `{ token, user }` |
| `GET` | `/api/auth/me` | Profil courant (Bearer JWT) |
| `PATCH` | `/api/auth/profile` | Modifier le pseudo |

### 12.2 Collection et Gacha

| Méthode | Route | Description |
|---|---|---|
| `GET` | `/api/collection` | Collection + solde Gemmes |
| `POST` | `/api/gacha/pull` | Ouvrir un booster |

### 12.3 WebSocket

**Connexion** : `ws(s)://<hôte>/ws?token=<JWT>`

---

## 13. Structure du projet

```
rosa/
├── rosa_engine/
│   ├── engine.py
│   ├── dice.py
│   ├── effects.py
│   ├── fusion.py
│   ├── victory.py
│   ├── types.py
│   └── catalog/
│       ├── grimoires.py
│       ├── monsters.py
│       ├── invocations.py
│       └── collectibles.py
├── server/
│   ├── main.py
│   ├── auth/
│   ├── db/
│   ├── gacha/
│   ├── room.py
│   └── ws_handler.py
├── tests/
│   ├── test_engine.py
│   ├── test_fusion.py
│   ├── test_auth.py
│   ├── test_gacha.py
│   └── test_ws.py
├── CATALOGUE_CARTES.md
├── docker-compose.yml
├── docker-compose.dev.yml
├── Dockerfile
├── .env.example
└── README.md
```

### 13.1 Variables d'environnement

| Variable | Défaut | Description |
|---|---|---|
| `ROSA_HOST_PORT` | `9010` | Port du serveur |
| `JWT_SECRET` | *(à changer)* | Secret JWT |
| `DATABASE_PATH` | `/app/data/rosa.db` | SQLite |
| `WIN_REWARD_GEMS` | `150` | Gemmes au vainqueur |
| `GACHA_PULL_COST` | `60` | Coût d'un booster |
| `GACHA_DUPLICATE_REFUND_PERCENT` | `20` | % remboursé sur doublon |
| `ROSA_GAME_SEED` | *(vide)* | Graine debug |

---

## 14. Évolutions futures

### 14.1 Interface graphique

- **Three.js** : dés 3D, animations d'invocation, arènes de combat par archétype.
- Framework web au choix (React, Svelte) pour l'UI des cartes.

### 14.2 Mécaniques à explorer

- **Mode solo** : campagne contre des Invocateurs IA.
- **Cartes événements** : effets globaux actifs pendant une manche entière.
- **Évolution de monstres** : dépenser du Sang pour faire monter en puissance un monstre recruté.
- **Artefacts** : équipements passifs attachés à un monstre, sans déclencheur de dés.
- **Classement ELO** : rang basé sur les victoires multijoueur.

### 14.3 Roadmap

| Phase | Livrable |
|---|---|
| Phase 0 | `rosa_engine` + tests unitaires |
| Phase 1 | API FastAPI + WebSocket + auth + SQLite |
| Phase 2 | Gacha + collection + Gemmes |
| Phase 3 | Interface graphique |
| Phase 4 | Mode solo IA + ELO |

---

*ROSA (Rohilat & Samy) — Juin 2026*
