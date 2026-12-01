# Phase 4, lot 4a : Pokémon GO face au Pokédex

Photo du GAME_MASTER du **2026-11-30** (miroir alexelgt, relu sur le miroir PokeMiners du 2026-08-28). Côté Pokédex, les données GO datent du **2026-10-18** et les valeurs PvP de PvPoke du **2026-11-24** : une partie des écarts ci-dessous vient simplement de ces dates (rééquilibrages d'attaques, nouveaux Pokémon), pas d'une erreur.

## Ce qui est chargé

| table | lignes |
|---|---|
| evolution_method_go | 567 |
| go_cp_multiplier | 109 |
| go_learnset | 7876 |
| go_move | 330 |
| go_move_stats | 330 |
| go_pokemon | 1394 |
| go_power_up_cost | 98 |
| go_setting | 13 |
| evolution_method (jeu go) | 567 (dont 8 paires d'évolution nouvelles) |

Movesets : 7542 normales, 215 élite, 119 legacy. Formes non reprises (costumes, motifs) : 140 gabarits ; elles relèvent du lot 4c.

## Couverture des formes

- Formes avec données GO : pokedata 1394 (1330 formes + 64 Méga/Primo), Pokédex 1452.
- Seulement dans le Pokédex (115) : 3-female, 3-gmax, 6-gmax, 9-gmax, 12-female, 12-gmax, 19-female, 20-female, 25-female, 25-gmax, 26-female, 41-female, 42-female, 44-female, 45-female, 52-gmax, 64-female, 65-female, 68-gmax, 84-female, 85-female, 94-gmax, 97-female, 99-gmax, 111-female, 112-female, 118-female, 119-female, 123-female, 129-female, 130-female, 131-gmax, 133-female, 143-gmax, 150-armored, 154-female, 165-female, 166-female, 178-female, 185-female, 186-female, 190-female, 194-female, 195-female, 198-female, 202-female, 203-female, 207-female, 208-female, 212-female, 214-female, 215-female, 217-female, 221-female, 224-female, 229-female, 232-female, 255-female, 256-female, 257-female, 267-female, 269-female, 272-female, 274-female, 275-female, 307-female, 308-female, 315-female, 316-female, 317-female, 322-female, 323-female, 332-female, 350-female, 369-female, 396-female, 397-female, 398-female, 399-female, 400-female ….
- Seulement dans pokedata (57) : 25-pop-star, 25-rock-star, 201-exclamation, 201-question, 555-galar-zen, 664-archipelago, 664-continental, 664-elegant, 664-fancy, 664-garden, 664-high-plains, 664-jungle, 664-marine, 664-meadow, 664-modern, 664-monsoon, 664-ocean, 664-poke-ball, 664-polar, 664-river, 664-sandstorm, 664-savanna, 664-sun, 664-tundra, 665-archipelago, 665-continental, 665-elegant, 665-fancy, 665-garden, 665-high-plains, 665-jungle, 665-marine, 665-meadow, 665-modern, 665-monsoon, 665-ocean, 665-poke-ball, 665-polar, 665-river, 665-sandstorm, 665-savanna, 665-sun, 665-tundra, 666-poke-ball, 744-own-tempo, 774-blue-meteor, 774-green-meteor, 774-indigo-meteor, 774-orange-meteor, 774-violet-meteor, 774-yellow-meteor, 801-original, 854-antique, 855-antique, 890-eternamax, 898-ice, 898-shadow.
  Le Pokédex recopie les stats GO sur des formes qui n'ont pas de gabarit propre (Gigamax, formes cosmétiques) ; pokedata ne met une ligne que là où le GAME_MASTER a un gabarit.

## Stats, types et PC max

Sur 1337 formes communes : 1337 stats identiques, 0 différentes ; 0 écarts de type ; 0 écarts de PC max (niv. 50/51, 15/15/15).

Distance de copain : 0 écarts. Coût de la 2e attaque chargée : 0 écarts.


## Attaques

- pokedata : 330 attaques (81 immédiates), dont 326 avec des valeurs PvP. Pokédex : 324.
- Seulement dans le Pokédex : ACID_SPRAY_PLUS, BRICK_BREAK_PLUS, DRILL_PECK_PLUS, DYNAMIC_PUNCH_PLUS, FUTURE_SIGHT_PLUS, LIQUIDATION_PLUS, MOONBLAST_PLUS, MYST_FIRE_PLUS, NIGHT_SHADE_PLUS, OMINOUS_WIND_PLUS, OUTRAGE_PLUS, PSYBEAM_PLUS, SEED_BOMB_PLUS, SURF_PLUS, VOLT_TACKLE_PLUS, ZAP_CANNON_PLUS.
- Seulement dans pokedata : AEROBLAST_PLUS, AEROBLAST_PLUS_PLUS, CRUSH_CLAW, FISSURE, GIGA_DRAIN, GULP_MISSILE_GORGING, GULP_MISSILE_GULPING, HEART_STAMP, HORN_DRILL, HYDRO_PUMP_BLASTOISE, KOWTOW_CLEAVE, LEECH_LIFE, MEGA_DRAIN, REST, SACRED_FIRE_PLUS, SACRED_FIRE_PLUS_PLUS, SCALD_BLASTOISE, SECRET_SWORD, SOAK_FAST, WATER_GUN_FAST_BLASTOISE, WRAP_GREEN, WRAP_PINK.
- PvE (puissance/énergie/durée) : 0 écarts. PvP (puissance/énergie/tours) : 0 écarts.

## Movesets

Sur 1273 formes communes (hors Méga) : 1247 movesets identiques ; 10 avec un pool normal différent, 16 avec une liste élite/legacy différente. Le Pokédex mélange élite et legacy dans fe/ce ; pokedata les sépare (legacy = retirée du pool, attesté par Bulbapedia et le Pokémon GO Wiki). Frustration et Retour (Obscur/Purifié) ne sont pas dans 4a.

- 61 — élite/legacy en plus côté pokedata : SCALD_BLASTOISE
- 88 — élite/legacy en plus côté pokedata : ACID_FAST
- 89 — élite/legacy en plus côté pokedata : ACID_FAST
- 109 — élite/legacy en plus côté pokedata : ACID_FAST
- 110 — élite/legacy en plus côté pokedata : ACID_FAST
- 113 — élite/legacy en plus côté pokedata : PSYBEAM
- 120 — élite/legacy en plus côté pokedata : QUICK_ATTACK_FAST
- 121 — élite/legacy en plus côté pokedata : QUICK_ATTACK_FAST
- 137 — élite/legacy en plus côté pokedata : QUICK_ATTACK_FAST
- 172 — élite/legacy en plus côté pokedata : QUICK_ATTACK_FAST
- 235 — normales en plus côté Pokédex : ACID_FAST, ACID_SPRAY, AERIAL_ACE, AEROBLAST, AIR_CUTTER, AIR_SLASH_FAST, ANCIENT_POWER, AQUA_JET, AQUA_TAIL, ASTONISH_FAST, AURA_SPHERE, AURORA_BEAM, AVALANCHE, BITE_FAST, BLAST_BURN, BLAZE_KICK, BLIZZARD, BODY_SLAM, BONE_CLUB, BRAVE_BIRD, BRICK_BREAK, BRINE, BUBBLE_BEAM, BUBBLE_FAST, BUG_BITE_FAST, BUG_BUZZ, BULLDOZE, BULLET_PUNCH_FAST, BULLET_SEED_FAST, CHARGE_BEAM_FAST, CHARM_FAST, CLOSE_COMBAT, CONFUSION_FAST, COUNTER_FAST, CRABHAMMER, CROSS_CHOP, CROSS_POISON, CRUNCH, CUT_FAST, DARK_PULSE, DAZZLING_GLEAM, DIG, DISARMING_VOICE, DISCHARGE, DOOM_DESIRE, DRACO_METEOR, DRAGON_BREATH_FAST, DRAGON_CLAW, DRAGON_PULSE, DRAGON_TAIL_FAST, DRAINING_KISS, DRILL_PECK, DRILL_RUN, DYNAMIC_PUNCH, EARTHQUAKE, EARTH_POWER, EMBER_FAST, ENERGY_BALL, EXTRASENSORY_FAST, FEINT_ATTACK_FAST, FELL_STINGER, FIRE_BLAST, FIRE_FANG_FAST, FIRE_PUNCH, FIRE_SPIN_FAST, FLAMETHROWER, FLAME_BURST, FLAME_CHARGE, FLAME_WHEEL, FLASH_CANNON, FLY, FLYING_PRESS, FOCUS_BLAST, FOUL_PLAY, FRENZY_PLANT, FROST_BREATH_FAST, FURY_CUTTER_FAST, GIGA_IMPACT, GRASS_KNOT, GUNK_SHOT, GUST_FAST, GYRO_BALL, HEAT_WAVE, HEAVY_SLAM, HEX_FAST, HORN_ATTACK, HURRICANE, HYDRO_CANNON, HYDRO_PUMP, HYPER_BEAM, HYPER_FANG, ICE_BEAM, ICE_FANG_FAST, ICE_PUNCH, ICE_SHARD_FAST, ICY_WIND, INCINERATE_FAST, INFESTATION_FAST, IRON_HEAD, IRON_TAIL_FAST, KARATE_CHOP_FAST, LAST_RESORT, LEAF_BLADE, LEAF_TORNADO, LICK_FAST, LOCK_ON_FAST, LOW_KICK_FAST, LOW_SWEEP, LUNGE, MAGNET_BOMB, MEGAHORN, METAL_CLAW_FAST, METEOR_MASH, MIRROR_COAT, MIRROR_SHOT, MOONBLAST, MUDDY_WATER, MUD_BOMB, MUD_SHOT_FAST, MUD_SLAP_FAST, NIGHT_SHADE, NIGHT_SLASH, OCTAZOOKA, OMINOUS_WIND, OUTRAGE, OVERHEAT, PAYBACK, PECK_FAST, PETAL_BLIZZARD, PLAY_ROUGH, POISON_FANG, POISON_JAB_FAST, POISON_STING_FAST, POUND_FAST, POWDER_SNOW_FAST, POWER_GEM, POWER_UP_PUNCH, POWER_WHIP, PRESENT_FAST, PSYBEAM, PSYCHIC, PSYCHO_BOOST, PSYCHO_CUT_FAST, PSYSHOCK, PSYSTRIKE, QUICK_ATTACK_FAST, RAZOR_LEAF_FAST, ROCK_BLAST, ROCK_SLIDE, ROCK_SMASH_FAST, ROCK_THROW_FAST, ROCK_TOMB, ROCK_WRECKER, SACRED_SWORD, SAND_TOMB, SCALD, SCRATCH_FAST, SEED_BOMB, SHADOW_BALL, SHADOW_BONE, SHADOW_CLAW_FAST, SHADOW_PUNCH, SHADOW_SNEAK, SIGNAL_BEAM, SILVER_WIND, SKULL_BASH, SKY_ATTACK, SLUDGE, SLUDGE_BOMB, SLUDGE_WAVE, SNARL_FAST, SOLAR_BEAM, SPARK_FAST, SPLASH_FAST, STEEL_WING_FAST, STOMP, STONE_EDGE, STRUGGLE, STRUGGLE_BUG_FAST, SUBMISSION, SUCKER_PUNCH_FAST, SUPER_POWER, SURF, SWIFT, SYNCHRONOISE, TACKLE_FAST, TAKE_DOWN_FAST, TECHNO_BLAST_BURN, TECHNO_BLAST_CHILL, TECHNO_BLAST_NORMAL, TECHNO_BLAST_SHOCK, THUNDER, THUNDERBOLT, THUNDER_FANG_FAST, THUNDER_PUNCH, THUNDER_SHOCK_FAST, TRI_ATTACK, TWISTER, VICE_GRIP, VINE_WHIP_FAST, VOLT_SWITCH_FAST, V_CREATE, WATERFALL_FAST, WATER_GUN_FAST, WATER_PULSE, WEATHER_BALL_FIRE, WEATHER_BALL_ICE, WEATHER_BALL_ROCK, WEATHER_BALL_WATER, WILD_CHARGE, WING_ATTACK_FAST, WRAP, X_SCISSOR, YAWN_FAST, ZAP_CANNON, ZEN_HEADBUTT_FAST
- 374 — élite/legacy en plus côté pokedata : STRUGGLE
- 384 — élite/legacy en plus côté Pokédex : DRAGON_ASCENT
- 462 — élite/legacy en plus côté pokedata : MAGNET_BOMB
- 483-origin — élite/legacy en plus côté Pokédex : ROAR_OF_TIME
- 484-origin — élite/legacy en plus côté Pokédex : SPACIAL_REND
- 646-black — normales en plus côté Pokédex : FREEZE_SHOCK
- 646-white — normales en plus côté Pokédex : ICE_BURN
- 800-dawn — normales en plus côté Pokédex : MOONGEIST_BEAM
- 800-dusk — normales en plus côté Pokédex : SUNSTEEL_STRIKE
- 849 — normales en plus côté pokedata : SWIFT
- 888-crowned — normales en plus côté Pokédex : BEHEMOTH_BLADE
- 889-crowned — normales en plus côté Pokédex : BEHEMOTH_BASH
- 942 — normales en plus côté Pokédex : PAYBACK
- 943 — normales en plus côté Pokédex : PAYBACK
- 983 — élite/legacy en plus côté pokedata : KOWTOW_CLEAVE

## Élite et legacy

119 attaques classées legacy (les deux wikis disent « retirée »), dont 11 absentes du GAME_MASTER actuel. Exemples : 100:SIGNAL_BEAM, 101:TACKLE_FAST, 103:ZEN_HEADBUTT_FAST, 106:STOMP, 107:BRICK_BREAK, 107:ROCK_SMASH_FAST, 109:ACID_FAST:absent-from-gm, 110:ACID_FAST:absent-from-gm, 112:MEGAHORN, 113:PSYBEAM:absent-from-gm, 114:POWER_WHIP, 115:BRICK_BREAK, 117:BLIZZARD, 119:DRILL_RUN, 119:ICY_WIND, 119:POISON_JAB_FAST, 12:BUG_BITE_FAST, 120:QUICK_ATTACK_FAST:absent-from-gm, 121:QUICK_ATTACK_FAST:absent-from-gm, 123:BUG_BUZZ, 123:STEEL_WING_FAST, 124:ICE_PUNCH, 124:POUND_FAST, 127:SUBMISSION, 130:DRAGON_PULSE.

## Écarts notés (table discrepancy)

| table : règle | nombre |
|---|---|
| go_learnset:game-data | 195 |
| go_learnset:majority | 11 |
| go_learnset:open | 9 |
| go_move_stats:game-data | 32 |
| go_pokemon:game-data | 2 |

**Stats contredites par Bulbapedia** (valeur du GAME_MASTER gardée) :

- 843 : GM 103/123/141, bulbapedia 103/112/141
- 121-mega : GM 276/229/155, bulbapedia 303/229/155

**Attaques : valeurs différentes ailleurs**. Côté go-gm, c'est la copie PokeMiners d'août : la différence est un rééquilibrage entre août et novembre. Côté Bulbapedia, ce sont des fiches d'attaques pas encore sorties (valeurs 0 ou 9000) ou une variante (Pistolet à O de Blastoise) :

- AIR_CUTTER — PokeMiners (août) : pvp_buffs {"attackerAttackStatStageChange":1,"buffActivationChance":0.3} → {"attackerAttackStatStageChange":1,"buffActivationChance":0.125}, pvp_energy -35 → -40, pvp_power 45 → 60
- BITE_FAST — PokeMiners (août) : pvp_energy 2 → 4, pvp_power 4 → 2
- BLAZE_KICK — PokeMiners (août) : pvp_energy -40 → -35
- BODY_SLAM — PokeMiners (août) : pvp_energy -35 → -40, pvp_power 55 → 65
- BRINE — PokeMiners (août) : pvp_energy -50 → -60, pvp_power 60 → 100
- BUBBLE_BEAM — PokeMiners (août) : pvp_energy -40 → -50, pvp_power 25 → 50
- BULLDOZE — PokeMiners (août) : pvp_buffs {"buffActivationChance":0.5,"targetDefenseStatStageChange":-1} → {"buffActivationChance":1.0,"targetDefenseStatStageChange":-1}, pvp_energy -45 → -55, pvp_power 45 → 80
- CHARGE_BEAM_FAST — PokeMiners (août) : pvp_power 5 → 6
- CRUSH_CLAW — bulbapedia : pvp_energy 0.0 → None, pvp_power 0.0 → None
- DARK_PULSE — PokeMiners (août) : pvp_energy -50 → -45
- DOUBLE_IRON_BASH — PokeMiners (août) : pvp_power 55 → 70
- DRAINING_KISS — PokeMiners (août) : pvp_buffs None → {"attackerDefenseStatStageChange":1,"buffActivationChance":1.0}, pvp_power 60 → 80
- FISSURE — bulbapedia : pve_energy 25.0 → -25, pvp_energy 0.0 → None, pvp_power 0.0 → None
- HIGH_HORSEPOWER — PokeMiners (août) : pvp_energy -60 → -55
- HORN_DRILL — bulbapedia : pve_energy 25.0 → -25, pvp_energy 0.0 → None, pvp_power 0.0 → None
- INFESTATION_FAST — PokeMiners (août) : pvp_power 6 → 10
- IRON_HEAD — PokeMiners (août) : pvp_power 70 → 85
- LEECH_LIFE — bulbapedia : pvp_energy 0.0 → None, pvp_power 0.0 → None
- LOW_KICK_FAST — PokeMiners (août) : pvp_power 5 → 6
- LUNGE — PokeMiners (août) : pvp_power 60 → 70
- MAGNET_BOMB — PokeMiners (août) : pvp_energy -45 → -40
- MIRROR_COAT — PokeMiners (août) : pvp_energy -55 → -45, pvp_power 60 → 75
- MOONBLAST — PokeMiners (août) : pvp_energy -60 → -50, pvp_power 110 → 90
- POISON_FANG — PokeMiners (août) : pvp_power 45 → 50
- PSYCHO_BOOST — PokeMiners (août) : pve_energy -50 → -33, pve_power 70 → 130, pvp_power 70 → 85
- RAGE_FIST — PokeMiners (août) : pvp_energy -35 → -40, pvp_power 50 → 55
- SAND_TOMB — PokeMiners (août) : pvp_energy -40 → -45, pvp_power 40 → 55
- SCRATCH_FAST — PokeMiners (août) : pvp_energy 2 → 4, pvp_power 4 → 3
- SHADOW_BALL — PokeMiners (août) : pvp_power 100 → 90
- SHADOW_FORCE — PokeMiners (août) : pvp_energy -90 → -65
- TAKE_DOWN_FAST — PokeMiners (août) : pvp_energy 8 → 9, pvp_power 5 → 14
- WATER_GUN_FAST_BLASTOISE — bulbapedia : pvp_turns 2.0 → None

**Legacy non confirmé** (un seul wiki sur deux dit « retirée » ; laissé en élite, règle open) :

- 106, BRICK_BREAK
- 115, STOMP
- 121, TACKLE_FAST
- 130, DRAGON_TAIL_FAST
- 150, HYPER_BEAM
- 150, SHADOW_BALL
- 173, PSYCHIC
- 65, PSYCHIC
- 89, LICK_FAST

**Movesets : attaque du GAME_MASTER absente des wikis** : 195 lignes (attaques ajoutées récemment, ou attaques provisoires Trempette/Lutte des Pokémon pas encore sortis).

## Correspondance gabarits ↔ formes

1330 gabarits reliés à une forme, 64 Méga/Primo tirées des tempEvoOverrides, 1024 doublons ignorés. Différences avec la table du Pokédex (build/go-templates.json) : 57, presque toutes parce que pokedata préfère le gabarit à forme explicite (…_ALTERED, …_PLANT) au gabarit nu :

- 29: pokedex V0029_POKEMON_NIDORAN / pokedata V0029_POKEMON_NIDORAN_NORMAL
- 32: pokedex V0032_POKEMON_NIDORAN / pokedata V0032_POKEMON_NIDORAN_NORMAL
- 201: pokedex V0201_POKEMON_UNOWN / pokedata V0201_POKEMON_UNOWN_A
- 412: pokedex V0412_POKEMON_BURMY / pokedata V0412_POKEMON_BURMY_PLANT
- 421: pokedex V0421_POKEMON_CHERRIM / pokedata V0421_POKEMON_CHERRIM_OVERCAST
- 422: pokedex V0422_POKEMON_SHELLOS / pokedata V0422_POKEMON_SHELLOS_WEST_SEA
- 423: pokedex V0423_POKEMON_GASTRODON / pokedata V0423_POKEMON_GASTRODON_WEST_SEA
- 487: pokedex V0487_POKEMON_GIRATINA / pokedata V0487_POKEMON_GIRATINA_ALTERED
- 492: pokedex V0492_POKEMON_SHAYMIN / pokedata V0492_POKEMON_SHAYMIN_LAND
- 550: pokedex V0550_POKEMON_BASCULIN / pokedata V0550_POKEMON_BASCULIN_RED_STRIPED
- 555: pokedex V0555_POKEMON_DARMANITAN / pokedata V0555_POKEMON_DARMANITAN_STANDARD
- 585: pokedex V0585_POKEMON_DEERLING / pokedata V0585_POKEMON_DEERLING_SPRING
- 586: pokedex V0586_POKEMON_SAWSBUCK / pokedata V0586_POKEMON_SAWSBUCK_SPRING
- 641: pokedex V0641_POKEMON_TORNADUS / pokedata V0641_POKEMON_TORNADUS_INCARNATE
- 642: pokedex V0642_POKEMON_THUNDURUS / pokedata V0642_POKEMON_THUNDURUS_INCARNATE
- 645: pokedex V0645_POKEMON_LANDORUS / pokedata V0645_POKEMON_LANDORUS_INCARNATE
- 647: pokedex V0647_POKEMON_KELDEO / pokedata V0647_POKEMON_KELDEO_ORDINARY
- 664: pokedex V0664_POKEMON_SCATTERBUG / pokedata V0664_POKEMON_SCATTERBUG_ICY_SNOW
- 665: pokedex V0665_POKEMON_SPEWPA / pokedata V0665_POKEMON_SPEWPA_ICY_SNOW
- 666: pokedex V0666_POKEMON_VIVILLON / pokedata V0666_POKEMON_VIVILLON_MEADOW
- 669: pokedex V0669_POKEMON_FLABEBE / pokedata V0669_POKEMON_FLABEBE_RED
- 670: pokedex V0670_POKEMON_FLOETTE / pokedata V0670_POKEMON_FLOETTE_RED
- 671: pokedex V0671_POKEMON_FLORGES / pokedata V0671_POKEMON_FLORGES_RED
- 676: pokedex V0676_POKEMON_FURFROU / pokedata V0676_POKEMON_FURFROU_NATURAL
- 681: pokedex V0681_POKEMON_AEGISLASH / pokedata V0681_POKEMON_AEGISLASH_SHIELD
- 718: pokedex V0718_POKEMON_ZYGARDE / pokedata V0718_POKEMON_ZYGARDE_FIFTY_PERCENT
- 720: pokedex V0720_POKEMON_HOOPA / pokedata V0720_POKEMON_HOOPA_CONFINED
- 741: pokedex V0741_POKEMON_ORICORIO / pokedata V0741_POKEMON_ORICORIO_BAILE
- 745: pokedex V0745_POKEMON_LYCANROC / pokedata V0745_POKEMON_LYCANROC_MIDDAY
- 746: pokedex V0746_POKEMON_WISHIWASHI / pokedata V0746_POKEMON_WISHIWASHI_SOLO
- 774: pokedex V0774_POKEMON_MINIOR_METEOR / pokedata V0774_POKEMON_MINIOR_METEOR_RED
- 778: pokedex V0778_POKEMON_MIMIKYU / pokedata V0778_POKEMON_MIMIKYU_DISGUISED
- 849: pokedex V0849_POKEMON_TOXTRICITY / pokedata V0849_POKEMON_TOXTRICITY_AMPED
- 854: pokedex V0854_POKEMON_SINISTEA / pokedata V0854_POKEMON_SINISTEA_PHONY
- 855: pokedex V0855_POKEMON_POLTEAGEIST / pokedata V0855_POKEMON_POLTEAGEIST_PHONY
- 875: pokedex V0875_POKEMON_EISCUE / pokedata V0875_POKEMON_EISCUE_ICE
- 876: pokedex V0876_POKEMON_INDEEDEE / pokedata V0876_POKEMON_INDEEDEE_MALE
- 877: pokedex V0877_POKEMON_MORPEKO / pokedata V0877_POKEMON_MORPEKO_FULL_BELLY
- 888: pokedex V0888_POKEMON_ZACIAN / pokedata V0888_POKEMON_ZACIAN_HERO
- 889: pokedex V0889_POKEMON_ZAMAZENTA / pokedata V0889_POKEMON_ZAMAZENTA_HERO
- 905: pokedex V0905_POKEMON_ENAMORUS / pokedata V0905_POKEMON_ENAMORUS_INCARNATE
- 925: pokedex V0925_POKEMON_MAUSHOLD / pokedata V0925_POKEMON_MAUSHOLD_FAMILY_OF_FOUR
- 931: pokedex V0931_POKEMON_SQUAWKABILLY / pokedata V0931_POKEMON_SQUAWKABILLY_GREEN
- 964: pokedex V0964_POKEMON_PALAFIN / pokedata V0964_POKEMON_PALAFIN_ZERO
- 978: pokedex V0978_POKEMON_TATSUGIRI / pokedata V0978_POKEMON_TATSUGIRI_CURLY
- 982: pokedex V0982_POKEMON_DUDUNSPARCE / pokedata V0982_POKEMON_DUDUNSPARCE_TWO
- 999: pokedex V0999_POKEMON_GIMMIGHOUL_NORMAL / pokedata None
- 1007: pokedex V1007_POKEMON_KORAIDON / pokedata V1007_POKEMON_KORAIDON_APEX
- 1008: pokedex V1008_POKEMON_MIRAIDON / pokedata V1008_POKEMON_MIRAIDON_ULTIMATE
- 1012: pokedex V1012_POKEMON_POLTCHAGEIST / pokedata V1012_POKEMON_POLTCHAGEIST_COUNTERFEIT
- 1013: pokedex V1013_POKEMON_SINISTCHA / pokedata V1013_POKEMON_SINISTCHA_UNREMARKABLE
- 422-east: pokedex V0422_POKEMON_SHELLOS / pokedata V0422_POKEMON_SHELLOS_EAST_SEA
- 423-east: pokedex V0423_POKEMON_GASTRODON / pokedata V0423_POKEMON_GASTRODON_EAST_SEA
- 931-blue-plumage: pokedex V0931_POKEMON_SQUAWKABILLY / pokedata V0931_POKEMON_SQUAWKABILLY_BLUE
- 931-white-plumage: pokedex V0931_POKEMON_SQUAWKABILLY / pokedata V0931_POKEMON_SQUAWKABILLY_WHITE
- 931-yellow-plumage: pokedex V0931_POKEMON_SQUAWKABILLY / pokedata V0931_POKEMON_SQUAWKABILLY_YELLOW
- 982-three-segment: pokedex V0982_POKEMON_DUDUNSPARCE / pokedata V0982_POKEMON_DUDUNSPARCE_THREE

## Points laissés de côté (à trancher, rien de publié)

- **Queulorior (235)** : le GAME_MASTER ne lui donne aucune attaque dans son gabarit ; ses attaques viennent de SMEARGLE_MOVES_SETTINGS (Gribouille). Le Pokédex les met toutes en « normales ». Les classer ainsi dans go_learnset serait une convention nouvelle : pas de ligne pour l'instant.
- **Attaques liées à un changement de forme** (Kyurem Noir / Blanc, Necrozma Crinière / Ailes, Zacian / Zamazenta Couronnés, Dialga / Palkia Originels) : le GAME_MASTER les donne dans formChanges.moveReassignment, pas dans le gabarit de la forme. Le Pokédex les compte en normales ou en élite. Même chose : convention à valider, pas de ligne.
- **Mewtwo Armure (150-armored)** et les formes femelles / Gigamax que le Pokédex couvre : pas de forme correspondante dans pokedata (Mewtwo Armure) ou pas de gabarit propre dans le GAME_MASTER (stats identiques à la forme de base). Mewtwo Armure relève des formes propres à GO (lot 4c).
- **Attaques _PLUS** du Pokédex (LIQUIDATION_PLUS…) : absentes du GAME_MASTER du 30/11 ; elles ne sont pas reprises.

