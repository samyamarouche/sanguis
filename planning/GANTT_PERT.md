# ROSA — Planning : Gantt & PERT

**Projet :** ROSA (Rohilat & Samy)  
**Base :** Cahier des charges v2  
**Date :** Juin 2026

---

## 1. Hypothèses

- Équipe de 2 personnes (Rohilat & Samy)
- Horizon : 10 semaines
- MVP : API Python jouable, sans interface graphique
- Les tâches indépendantes sont parallélisées au maximum

---

## 2. Phases et couleurs

| Phase | Couleur | Contenu |
|---|---|---|
| Cadrage | Violet | Règles, chiffres, spec. catalogue |
| Moteur | Rouge | `rosa_engine` : dés, effets, fusion, victoire |
| Serveur | Bleu | FastAPI, SQLite, salles, WebSocket |
| Contenu | Vert | Grimoires, monstres, grandes invocations, catalogue |
| Finition | Orange | Tests, équilibrage, documentation |

---

## 3. Diagramme de Gantt

![Gantt ROSA](rosa_gantt.png)

| ID | Tâche | Phase | Début | Durée | Dépend de |
|---|---|---|---|---|---|
| A | Cadrage des règles | Cadrage | S1 | 1 sem. | — |
| B | Verrouil. des chiffres | Cadrage | S2 | 1 sem. | A |
| C | Spec. catalogue | Cadrage | S2 | 1 sem. | A |
| D | Moteur de base | Moteur | S3 | 2 sem. | B |
| E | Gestion des dés | Moteur | S5 | 1 sem. | D |
| F | Résolution des effets | Moteur | S5 | 2 sem. | D |
| G | Système de fusion | Moteur | S7 | 1 sem. | F |
| H | Victoire / fin de partie | Moteur | S7 | 1 sem. | F |
| I | API auth | Serveur | S2 | 1 sem. | A |
| J | Persistance SQLite | Serveur | S3 | 1 sem. | I |
| K | Salles multijoueur | Serveur | S4 | 1 sem. | J |
| L | WebSocket | Serveur | S5 | 1 sem. | K |
| M | Grimoires | Contenu | S2 | 1 sem. | C |
| N | Monstres | Contenu | S3 | 2 sem. | C |
| O | Grandes invocations | Contenu | S5 | 2 sem. | N |
| P | Catalogue final | Contenu | S7 | 1 sem. | M, N, O |
| Q | Tests moteur | Finition | S8 | 1 sem. | E, G, H, P |
| R | Tests serveur | Finition | S6 | 1 sem. | L, J |
| S | Équilibrage global | Finition | S9 | 1 sem. | Q, R |
| T | Documentation finale | Finition | S10 | 1 sem. | S |

---

## 4. Diagramme PERT

![PERT ROSA](rosa_pert.png)

### Chemins critiques

| Chemin | Durée totale |
|---|---|
| **A → B → D → F → G → Q → S → T** | 10 sem. (**critique**) |
| A → C → N → O → P → Q → S → T | 10 sem. (**critique ex-aequo**) |
| A → I → J → K → L → R → S → T | 8 sem. (marge : 2 sem.) |

### Marges libres

| Tâche | Marge libre |
|---|---|
| E — Gestion des dés | 1 sem. |
| H — Victoire/fin | 0 sem. (critique) |
| R — Tests serveur | 2 sem. |
| M — Grimoires | 2 sem. |

---

## 5. Jalons

| Jalon | Semaine | Condition |
|---|---|---|
| J1 — Règles verrouillées | S2 | Cadrage complet |
| J2 — Moteur jouable | S8 | Dés + effets + victoire |
| J3 — API fonctionnelle | S6 | Auth + WebSocket |
| J4 — Catalogue intégré | S8 | Catalogue final prêt |
| J5 — Tests passants | S9 | Moteur + serveur testés |
| J6 — MVP documenté | S10 | Prêt pour interface |

---

*ROSA (Rohilat & Samy) — Juin 2026*
