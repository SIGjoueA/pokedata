# Lot 5d : ligues PvP de GO

Règle : plafonds et règles de ligue = GAME_MASTER (données du jeu) ; boucliers et priorité des attaques chargées = 2 sources sur 3 parmi Bulbapedia, Serebii et le Pokémon GO Wiki (Poképédia n'a aucune page sur les combats de GO).

## Constantes `battle_constant` (game_id `go`, clés `pvp.*`)

| clé | valeur | unité | statut |
|---|---|---|---|
| `pvp.charge_attack_bonus` | `1.3` | multiplier | game-data |
| `pvp.faint_swap_seconds` | `12` | seconds | game-data |
| `pvp.fast_attack_bonus` | `1.3` | multiplier | game-data |
| `pvp.league.great.allow_temp_evos` | `1` | boolean | game-data |
| `pvp.league.great.banned_species` | `[132,292,638,639,640,646,716,717,785,786,787,791,792,888,889,905]` | species_id | game-data |
| `pvp.league.great.max_cp` | `1500` | CP | game-data |
| `pvp.league.great.team_size` | `3` | pokemon | game-data |
| `pvp.league.master.allow_temp_evos` | `1` | boolean | game-data |
| `pvp.league.master.banned_species` | `[132,292]` | species_id | game-data |
| `pvp.league.master.max_cp` | `10000` | CP | game-data |
| `pvp.league.master.team_size` | `3` | pokemon | game-data |
| `pvp.league.master.unlock_min_cp` | `2500` | CP | game-data |
| `pvp.league.ultra.allow_temp_evos` | `1` | boolean | game-data |
| `pvp.league.ultra.banned_species` | `[132,292]` | species_id | game-data |
| `pvp.league.ultra.max_cp` | `2500` | CP | game-data |
| `pvp.league.ultra.team_size` | `3` | pokemon | game-data |
| `pvp.league.ultra.unlock_min_cp` | `1500` | CP | game-data |
| `pvp.max_energy` | `100` | energy | game-data |
| `pvp.quick_swap_cooldown_seconds` | `45` | seconds | game-data |
| `pvp.round_seconds` | `270` | seconds | game-data |
| `pvp.shields_per_battle` | `2` | shields | majority |
| `pvp.stat_stage.attack_multipliers` | `[0.5,0.5714286,0.6666667,0.8,1.0,1.25,1.5,1.75,2.0]` | multiplier | game-data |
| `pvp.stat_stage.defense_multipliers` | `[0.5,0.5714286,0.6666667,0.8,1.0,1.25,1.5,1.75,2.0]` | multiplier | game-data |
| `pvp.stat_stage.max` | `4` | stage | game-data |
| `pvp.stat_stage.min` | `-4` | stage | game-data |
| `pvp.turn_seconds` | `0.5` | seconds | game-data |

26 constantes publiées.

## Écarts consignés (`discrepancy`)

- `pvp.charged_priority` (open) : Bulbapedia seule (Pokémon GO Wiki et Serebii ne disent rien de la priorité) ; le GAME_MASTER n'a pas de réglage : non publié
- `pvp.league.master.max_cp` (game-data) : Bulbapedia et le Pokémon GO Wiki disent « sans limite » ; le GAME_MASTER fixe 10000 (données du jeu)
- `pvp.round_seconds` (game-data) : le Pokémon GO Wiki parle d'une limite de 4 minutes ; le GAME_MASTER donne 270 s pour la manche (données du jeu)
- `pvp.shields_per_battle` (majority) : Serebii parle d'un nombre fini de boucliers sans le donner

## Énergie et tours des capacités PvP (`go_move_stats`, exposés par `go/moves.json` et `go/move/{id}.json`)

- Capacités avec stats PvP : 326 (rapides 81, chargées 245).
- Comparaison avec `pvp-moves.json` du Pokédex (puissance, énergie, tours) : 308 identiques, 0 différentes, 15 absentes de la base, 18 absentes du Pokédex.
