# Correction : capacités Psy manquantes dans `move_game` (données 2026.12.02.3)

Pas de changement de schéma (1.5.0). Correction séparée après le lot 5b (`data-2026.12.02.2`). Les learnsets sont inchangés (645 613 lignes).

## Cause

À partir de la Gen. III, Serebii nomme la liste du type Psy `psychict.shtml`, parce que `psychic.shtml` est la page de la capacité Psychic (seule collision type / nom de capacité). Le collecteur ne reconnaissait que `psychic.shtml` et `type/psychic.shtml`. Les attackdex Gen. III à IX n'avaient donc **aucune** capacité Psy.

Sans source de rang 2, la phase 2 reportait toutes les capacités Psy (`mg_noserebii`) pour rs, frlg, e, dp, pt, hgss, bw, b2w2, xy, oras, sm, usum et sw. Les données PKHeX (octet de type 13 = Psy, PP) étaient déjà là. rb, y, gs, c avaient une partie des capacités Psy (listes RBY/GS au bon URL) ; sv en avait 70 via Poképédia.

Aucun autre type n'avait de trou inattendu (les zéros restants sont ceux attendus : ténèbres / acier / fée absents en Gen. I, fée absente avant la Gen. VI). lgpe, bdsp, la et za restent hors périmètre (pas de mapping Serebii, report préexistant).

## Correction

Le collecteur (`scripts/fetch/fetch_more.py`) accepte aussi `{type}t.shtml`. Les listes gen3, dp, bw, xy, sm, swsh et sv ont été rechargées. L'import (phase 2 + lot 5b) publie les lignes `move_game` (type et PP : PKHeX ; puissance / précision / catégorie : Serebii, en accord) et recrée les liens Z typé 648/649, Max Psy 769, Gardomax 743, et G-Max Gravitas 20016 (forme `826-gmax`).

Effet collatéral du repli déjà prévu dans `serebii_move` : les pages Gen. I–III impriment une précision 100 pour les capacités de statut sans test de précision ; le code se cale sur la liste DP (`--`). Cette liste DP, désormais complète, débloque 8 capacités Psy de statut sur rb, y, gs et c (Méditation, Hâte, Téléport, Bouclier, Mur Lumière, Protection, Amnésie, Repos). Sur sv, 7 lignes absentes réapparaissent, dont Barrier (112), qui manquait de **tous** les jeux.

## Capacités Psy officielles dans `move_game` (move_id < 10 000)

| Jeu | Avant (.2) | Après (.3) | Écart |
|---|---:|---:|---:|
| rb | 7 | 15 | +8 |
| y | 7 | 15 | +8 |
| gs | 9 | 17 | +8 |
| c | 9 | 17 | +8 |
| rs | 0 | 28 | +28 |
| e | 0 | 28 | +28 |
| frlg | 0 | 28 | +28 |
| dp | 0 | 41 | +41 |
| pt | 0 | 40 | +40 |
| hgss | 0 | 40 | +40 |
| bw | 0 | 53 | +53 |
| b2w2 | 0 | 53 | +53 |
| xy | 0 | 54 | +54 |
| oras | 0 | 54 | +54 |
| sm | 0 | 62 | +62 |
| usum | 0 | 62 | +62 |
| sw | 0 | 67 | +67 |
| sv | 70 | 77 | +7 |
| **total** | **102** | **751** | **+649** |

Les 649 lignes ajoutées sont toutes de type `psychic`. Aucune ligne `move_game` n'a été retirée. pt/hgss ont une capacité de moins que dp (écart déjà présent dans les listes / dumps, pas un oubli du collecteur).

## Volumes (par rapport à 2026.12.02.2)

| Table | Avant | Après | Écart |
|---|---:|---:|---:|
| move | 953 | 953 | 0 |
| move_game | 7916 | 8565 | +649 |
| move_effect_stat | 1018 | 1074 | +56 |
| move_variant_link | 4683 | 4944 | +261 |
| translation | 61431 | 62019 | +588 (textes de flavour EN des capacités retrouvées) |
| discrepancy | 6568 | 6608 | +40 |
| learnset | 645613 | 645613 | 0 |

Liens ajoutés (261, aucun retrait) : 40 Z typés (8×648 physique, 32×649 spécial), 65 Max (26×769 Psychomax / Max Mindstorm, 39×743 Gardomax / Max Guard pour les capacités de statut), 156 G-Max (26 Gravitas 20016 → `826-gmax`, plus le même socle de 26 capacités offensives vers Drum Solo / Fireball / Hydrosnipe et les deux formes d'Urshifu, comme déjà pour les autres types au lot 5b).

Psychic (94) sur sm/usum prend le Z exclusif de Mew, Supernova Originelle (703), et non le Z typé 649 : c'est la règle déjà en place au lot 5b (le Z exclusif occupe l'unique emplacement `kind=z` ; le conflit Thunderbolt 700/719 reste ouvert, Z typé 647 conservé). Le Z typé 649 couvre les autres capacités Psy spéciales.

Exemples : Psychic (94) sur sw est Psy, spéciale, 90/100/10, `protect`, pas de contact, cible `selected-pokemon` ; liens sw : Max 769, G-Max Gravitas 20016 / `826-gmax`. Hâte (97) est publiée sur rb (statut, PP 30).

## Contrôle Pokédex

Écarts de contenu G-Max (nom ou type) : 0. Gravitas a 26 liens de base sur sw. Entrées officielles du Pokédex absentes de `move_game` : 3 (contre 8 dans la release .2).
