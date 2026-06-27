# Sanguis — ROSA

Prototype jouable : moteur de cartes + API multijoueur + interface web rudimentaire.

## Démarrage rapide

```bash
cp .env.example .env
docker compose up --build
```

Ouvrir http://localhost:9020

## Jouer à 2 en ligne

1. Créer un compte sur la page d'accueil
2. Ouvrir un second navigateur (ou fenêtre privée) et créer un second compte
3. Joueur 1 : Multijoueur → Créer une salle
4. Joueur 2 : Multijoueur → Rejoindre avec le code `ROSA-XXXX`
5. Hôte : Lancer la partie
6. Jouer les tours : Lancer dés → Recruter/Passer → Rituel/Passer → Fin de tour

## Développement

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

## Tests

```bash
docker compose run --rm app pytest -q
```

## Structure

- `rosa_engine/` — moteur de jeu pur (sans I/O)
- `server/` — FastAPI, auth JWT, WebSocket, salles
- `client/` — UI HTML/CSS/JS rudimentaire
- `tests/` — pytest

## Variables d'environnement

Voir `.env.example`.

## Itérabilité

- Cartes : `rosa_engine/catalog/`
- Constantes : `rosa_engine/types.py`
- Effets : `rosa_engine/effects.py`
