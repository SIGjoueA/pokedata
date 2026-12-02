# Lots 5e et 5e2 : effets des talents et des objets tenus, avec condition (données 2026.12.02.7, schéma 1.6.0)

Règle : pas de niveau « données du jeu » (les dumps ne contiennent que noms et textes) ; un effet n'est publié que si deux encyclopédies sur trois (Bulbapedia, Poképédia, Serebii) le confirment. PokeAPI et Showdown ne votent pas. Jeu : `sv`. Aucun texte de wiki n'est stocké.

## Lignes

- `ability_effect` : 144 lignes, 115 talents sur 307 (37 %).
- `item_effect` : 151 lignes, 138 objets tenus (sur 145 proposés).
- `item` : +132 objets tenus (lignes seulement ; la table ne contenait que les 44 objets d'évolution), noms en 10 langues.
- Talents proposés : 133 ; non écrits car portés par aucune forme de `sv` : gorilla-tactics, steelworker, normalize, refrigerate, aerilate, iron-barbs, zen-mode, stance-change, flower-gift, neuroforce, defeatist, schooling, power-construct.
- Confirmations par ligne proposée (nombre d'encyclopédies d'accord) : 3 → 212, 2 → 83, 1 → 17, 0 → 2.
- Effets `open` (moins de deux sources, non publiés) : 19.

## Vocabulaire utilisé

| table | effect | lignes |
|---|---|---|
| `ability_effect` | `stat_stage` | 25 |
| `ability_effect` | `power_mult` | 17 |
| `ability_effect` | `stat_mult` | 15 |
| `ability_effect` | `status_immunity` | 12 |
| `ability_effect` | `type_immunity` | 10 |
| `ability_effect` | `hp_fraction_heal` | 9 |
| `ability_effect` | `damage_mult` | 8 |
| `ability_effect` | `status_inflict` | 7 |
| `ability_effect` | `terrain_set` | 6 |
| `ability_effect` | `weather_set` | 6 |
| `ability_effect` | `form_change` | 5 |
| `ability_effect` | `hp_fraction_damage` | 5 |
| `ability_effect` | `type_resist` | 5 |
| `ability_effect` | `ignore_effect` | 4 |
| `ability_effect` | `type_change` | 3 |
| `ability_effect` | `accuracy_mult` | 2 |
| `ability_effect` | `crit_stage` | 1 |
| `ability_effect` | `priority_change` | 1 |
| `ability_effect` | `status_cure` | 1 |
| `ability_effect` | `survive_ko` | 1 |
| `ability_effect` | `type_weakness` | 1 |
| `item_effect` | `power_mult` | 67 |
| `item_effect` | `stat_mult` | 18 |
| `item_effect` | `type_resist` | 18 |
| `item_effect` | `stat_stage` | 11 |
| `item_effect` | `status_cure` | 7 |
| `item_effect` | `berry_threshold` | 6 |
| `item_effect` | `crit_stage` | 4 |
| `item_effect` | `status_inflict` | 4 |
| `item_effect` | `weather_extend` | 4 |
| `item_effect` | `hp_fraction_heal` | 3 |
| `item_effect` | `accuracy_mult` | 2 |
| `item_effect` | `damage_mult` | 2 |
| `item_effect` | `hp_fraction_damage` | 2 |
| `item_effect` | `survive_ko` | 2 |
| `item_effect` | `type_immunity` | 1 |

## Conditions (schéma 1.6.0)

| table | condition_kind | lignes |
|---|---|---|
| `ability_effect` | (aucune : toujours) | 102 |
| `ability_effect` | weather | 14 |
| `ability_effect` | move_category | 8 |
| `ability_effect` | hp_at_most | 6 |
| `ability_effect` | effectiveness | 4 |
| `ability_effect` | hp_at_least | 3 |
| `ability_effect` | terrain | 3 |
| `ability_effect` | contact | 2 |
| `ability_effect` | move_type | 2 |
| `item_effect` | (aucune : toujours) | 124 |
| `item_effect` | species | 16 |
| `item_effect` | weather | 4 |
| `item_effect` | effectiveness | 3 |
| `item_effect` | move_category | 2 |
| `item_effect` | holder_type | 1 |
| `item_effect` | hp_at_least | 1 |

## Test à vide (lignes fausses fabriquées : autre stat, autre type, signe ou valeur changés)

- Lecture de toute la section « Effet » : 29 fausses lignes confirmées par deux sources sur 374.
- Lecture restreinte à la génération IX : 28 sur 374.

## Statuts de vérification

- `ability_effect` : majority 35
- `ability_effect` : unanimous 109
- `item_effect` : majority 48
- `item_effect` : unanimous 103

## Effets non publiés (moins de deux sources, écart `open`)

- `ability_effect` as-one-glastrier : effet `stat_stage` / `on_knock_out` (atk) ; 0 source(s) l'énoncent
- `ability_effect` as-one-spectrier : effet `stat_stage` / `on_knock_out` (spa) ; 0 source(s) l'énoncent
- `ability_effect` orichalcum-pulse : effet `stat_mult` / `passive` (atk) [condition weather/sun] ; 1 source(s) l'énoncent
- `ability_effect` shed-skin : effet `status_cure` / `on_turn_end` ; 1 source(s) l'énoncent
- `ability_effect` sand-veil : effet `accuracy_mult` / `on_hit_taken` [condition weather/sandstorm] ; 1 source(s) l'énoncent
- `ability_effect` snow-cloak : effet `accuracy_mult` / `on_hit_taken` [condition weather/snow] ; 1 source(s) l'énoncent
- `ability_effect` dry-skin : effet `type_immunity` / `passive` ; 1 source(s) l'énoncent
- `item_effect` figy-berry : effet `berry_threshold` / `on_hp_threshold` (hp) ; 1 source(s) l'énoncent
- `item_effect` figy-berry : effet `hp_fraction_heal` / `on_use` ; 1 source(s) l'énoncent
- `item_effect` wiki-berry : effet `berry_threshold` / `on_hp_threshold` (hp) ; 1 source(s) l'énoncent
- `item_effect` wiki-berry : effet `hp_fraction_heal` / `on_use` ; 1 source(s) l'énoncent
- `item_effect` mago-berry : effet `berry_threshold` / `on_hp_threshold` (hp) ; 1 source(s) l'énoncent
- `item_effect` mago-berry : effet `hp_fraction_heal` / `on_use` ; 1 source(s) l'énoncent
- `item_effect` aguav-berry : effet `berry_threshold` / `on_hp_threshold` (hp) ; 1 source(s) l'énoncent
- `item_effect` aguav-berry : effet `hp_fraction_heal` / `on_use` ; 1 source(s) l'énoncent
- `item_effect` iapapa-berry : effet `berry_threshold` / `on_hp_threshold` (hp) ; 1 source(s) l'énoncent
- `item_effect` iapapa-berry : effet `hp_fraction_heal` / `on_use` ; 1 source(s) l'énoncent
- `item_effect` black-belt : effet `power_mult` / `on_attack` ; 1 source(s) l'énoncent
- `item_effect` metal-powder : effet `stat_mult` / `passive` (def) [condition species/132] ; 1 source(s) l'énoncent
