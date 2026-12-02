# Lot 5e : effets des talents et des objets tenus (données 2026.12.02.6, schéma 1.5.0)

Règle : pas de niveau « données du jeu » (les dumps ne contiennent que noms et textes) ; un effet n'est publié que si deux encyclopédies sur trois (Bulbapedia, Poképédia, Serebii) le confirment. PokeAPI et Showdown ne votent pas. Jeu : `sv`. Aucun texte de wiki n'est stocké.

## Lignes

- `ability_effect` : 112 lignes, 92 talents sur 307 (29 %).
- `item_effect` : 107 lignes, 100 objets tenus (sur 106 proposés).
- `item` : +96 objets tenus (lignes seulement ; la table ne contenait que les 44 objets d'évolution), noms en 10 langues.
- Talents proposés : 104 ; non écrits car portés par aucune forme de `sv` : gorilla-tactics, steelworker, normalize, refrigerate, aerilate, iron-barbs, zen-mode, stance-change.
- Confirmations par ligne proposée (nombre d'encyclopédies d'accord) : 3 → 179, 2 → 40, 1 → 14, 0 → 2.
- Effets `open` (moins de deux sources, non publiés) : 16.

## Vocabulaire utilisé

| table | effect | lignes |
|---|---|---|
| `ability_effect` | `stat_stage` | 24 |
| `ability_effect` | `status_immunity` | 12 |
| `ability_effect` | `power_mult` | 11 |
| `ability_effect` | `type_immunity` | 10 |
| `ability_effect` | `stat_mult` | 7 |
| `ability_effect` | `status_inflict` | 7 |
| `ability_effect` | `hp_fraction_heal` | 6 |
| `ability_effect` | `terrain_set` | 6 |
| `ability_effect` | `weather_set` | 6 |
| `ability_effect` | `form_change` | 5 |
| `ability_effect` | `type_resist` | 5 |
| `ability_effect` | `ignore_effect` | 4 |
| `ability_effect` | `hp_fraction_damage` | 3 |
| `ability_effect` | `type_change` | 3 |
| `ability_effect` | `accuracy_mult` | 1 |
| `ability_effect` | `crit_stage` | 1 |
| `ability_effect` | `survive_ko` | 1 |
| `item_effect` | `power_mult` | 39 |
| `item_effect` | `type_resist` | 18 |
| `item_effect` | `stat_mult` | 12 |
| `item_effect` | `stat_stage` | 9 |
| `item_effect` | `status_cure` | 7 |
| `item_effect` | `berry_threshold` | 6 |
| `item_effect` | `status_inflict` | 4 |
| `item_effect` | `accuracy_mult` | 2 |
| `item_effect` | `crit_stage` | 2 |
| `item_effect` | `hp_fraction_damage` | 2 |
| `item_effect` | `hp_fraction_heal` | 2 |
| `item_effect` | `survive_ko` | 2 |
| `item_effect` | `damage_mult` | 1 |
| `item_effect` | `type_immunity` | 1 |

## Statuts de vérification

- `ability_effect` : majority 17
- `ability_effect` : unanimous 95
- `item_effect` : majority 23
- `item_effect` : unanimous 84

## Effets non publiés (moins de deux sources, écart `open`)

- `ability_effect` flare-boost : effet `stat_mult` / `on_status` (spa) ; 1 source(s) l'énoncent
- `ability_effect` as-one-glastrier : effet `stat_stage` / `on_knock_out` (atk) ; 0 source(s) l'énoncent
- `ability_effect` as-one-spectrier : effet `stat_stage` / `on_knock_out` (spa) ; 0 source(s) l'énoncent
- `ability_effect` shed-skin : effet `status_cure` / `on_turn_end` ; 1 source(s) l'énoncent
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
