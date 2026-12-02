# Phase 5, lot 5a : fondations du combat (schéma 1.5.0)

Règle : données du jeu d'abord (PKHeX, GAME_MASTER) ; sinon 2 des 3 encyclopédies (Bulbapedia, Serebii, Poképédia). PokeAPI et Showdown sont des points de départ sans voix. Un fait non confirmé par deux sources n'est pas publié : il devient un écart `open`.

## Volumes

| Table | Lignes |
|---|---:|
| type_chart | 4 |
| type_chart_game | 30 |
| type_efficacy | 432 |
| battle_constant | 367 |
| field_effect | 20 |
| field_effect_modifier | 166 |
| nature | 25 |
| status_condition | 9 |
| status_condition_effect | 192 |
| move_variant_link | 4944 |
| ability_effect | 112 |
| item_effect | 107 |
| translation (natures, 10 langues) | 250 |

`move_variant_link`, `ability_effect` et `item_effect` sont créées et vides (talents et objets : lot 5e).

## Tables des types : pokedata ↔ Pokédex

| Table | Cases ≠ 1 pokedata | Cases ≠ 1 Pokédex | Différences |
|---|---:|---:|---:|
| gen1 | 82 | 82 | 0 |
| gen2-5 | 110 | 110 | 0 |
| gen6+ | 120 | 120 | 0 |

Lecture des tableaux : gen1 = 82 cases ≠ 1, 0 désaccord entre wikis ; gen2-5 = 110 cases ≠ 1, 0 désaccord entre wikis ; gen6+ = 120 cases ≠ 1, 0 désaccord entre wikis. Bulbapedia et Poképédia concordent sur les trois tableaux, Serebii sur gen2-5 (Gén. V).

## Constantes GO : pokedata ↔ Pokédex (sim.js)

| Constante | pokedata | Pokédex |
|---|---:|---:|
| stab | 1.2 | 1.2 |
| SE | 1.6 | 1.6 |
| NVE | 0.625 | 0.625 |
| IMM | 0.390625 | 0.390625 |

## Exemples publiés

- `sv` / `crit_multiplier` = `1.5`
- `bw` / `crit_multiplier` = `2`
- `xy` / `crit_stage_rates` = `["1/16","1/8","1/2","1","1"]`
- `sv` / `stab_tera_same` = `2`
- `sv` / `stage_multipliers` = `{"-1":"2/3","-2":"1/2","-3":"2/5","-4":"1/3","-5":"2/7","-6":"1/4","0":"1","1":"3/2","2":"2","3":"5/2","4":"3","5":"7/2","6":"4"}`
- `go` / `stab` = `1.2`
- `go` / `pvp.max_energy` = `100`

## Faits non publiés (écarts `open`)

| Fait | Lignes | Sources qui l'énoncent |
|---|---:|---|
| Dégel : Bulbapedia seule pour les gén. III à IX (Poképédia ne donne que la valeur de Champions) : non publié | 21 | bulbapedia, pokepedia |
| 1 source(s) sur 3 : non publié | 19 | bulbapedia |
| Gén. V et suivantes : Bulbapedia 6840/4096, Poképédia 5/3 : non publié | 13 | bulbapedia, pokepedia |
| Précision gén. III-IV : Bulbapedia seule : non publié | 7 | bulbapedia |
| Gén. I-II : Bulbapedia seule (Serebii : table différente, 29 % au lieu de 28 %) : non publié | 4 | bulbapedia |
| Gén. I-II : Bulbapedia seule : non publié | 4 | bulbapedia |
| Gén. II : Bulbapedia 17/256 et 85/256, Poképédia et Serebii 1/16 et 1/3 (palier +0 et +3) : non publié | 2 | bulbapedia, pokepedia, serebii |
| Gén. I : Bulbapedia 1/16, Poképédia (1/8 avant la gén. VII) : non publié | 2 | bulbapedia, pokepedia |

Pages absentes : pokepedia:Distorsion (capacité). Bulbapedia n'a pas de page propre pour le givre (Frostbite redirige vers « Status condition ») ; Poképédia nomme « Zone Magique » ce que nous cherchions sous « Salle Magique » (page récupérée) ; « Distorsion » est une page d'homonymie.

## Hors lot

- Noms localisés des altérations d'état : aucun texte de jeu extrait, donc non publiés.
- Valeurs propres à Champions (Poképédia) : écartées. Légendes Arceus / Z-A : pas de constantes (mécaniques différentes).
- LGPE : formule de stats propre (AV) non publiée ; pas d'effets de terrain.
