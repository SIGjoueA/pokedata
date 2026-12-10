# Lot 5c-2 : antres Dynamax d'Épée/Bouclier (données 2026.12.02.8, schéma 1.6.0)

Pas de nouvelle table : les boss vont dans `raid_boss` (kind `max-raid`), les paliers manquants dans `raid_tier`. Espèce, forme, étoiles, version, Gigamax : données du jeu (PKHeX, `Encounters8Nest`). Taux et lieux : publiés seulement si Serebii et Bulbapedia s'accordent. Poképédia n'a pas de pages d'antres, donc elle ne vote pas. Aucun texte de wiki n'est stocké.

## Lignes

- `raid_boss` : 7142 au total, dont 930 Téra (inchangés) et 6212 max-raid.
- Antres 1–5★ (tables 1–197) : 4640 lignes.
- Antres Dynamax de la Couronneige (Max Lair, tier `lair`, lieu `max-lair`) : 273 lignes, données du jeu, sans taux.
- Cristaux de la Couronneige (tier `crystal`) : 13 lignes, données du jeu, sans taux.
- Taux publié (`rate_pct`) : 3959 lignes. Les autres restent vides (somme confirmée mais répartition inconnue, ou les deux sources divergent, ou une seule source).
- Lieu publié (`location_id`) : 1693 lignes (un seul lieu d'accord). Plusieurs lieux d'accord vont dans `extra.locations`.
- Gigamax : 320 lignes.
- `raid_tier` : 12 paliers ajoutés (jeux `swisle` et `swcrown`, et tiers `lair` / `crystal` ; les 1–5★ de `sw` existaient déjà). Règles vides : niveaux, PV et boucliers restent reportés.

## Couverture des sources

- Pages Serebii (Den 1 à 197) : 197 / 197.
- Blocs Bulbapedia (`<Lieu>/Dens`) : 512.
- Tables rapprochées des deux sources : 187 / 197.
- Blocs Bulbapedia sans table correspondante : 6.
- Lignes dont le taux (par entrée) est confirmé : 3959.

## Répartition par jeu et palier

| game_id | palier | lignes |
|---|---|---|
| `sw` | `1` | 378 |
| `sw` | `2` | 400 |
| `sw` | `3` | 459 |
| `sw` | `4` | 471 |
| `sw` | `5` | 605 |
| `sw` | `event` | 1286 |
| `swcrown` | `1` | 85 |
| `swcrown` | `2` | 160 |
| `swcrown` | `3` | 236 |
| `swcrown` | `4` | 287 |
| `swcrown` | `5` | 285 |
| `swcrown` | `crystal` | 13 |
| `swcrown` | `lair` | 273 |
| `swisle` | `1` | 93 |
| `swisle` | `2` | 189 |
| `swisle` | `3` | 294 |
| `swisle` | `4` | 347 |
| `swisle` | `5` | 351 |

## Écarts

- Tables dont les taux (espèce, étoiles) divergent : 85 (`open`, taux non publiés).
- Tables à une seule source (absentes de Bulbapedia) : 10 (`open`, lieux et taux non publiés).
- Tables dont les lieux diffèrent : 79 (intersection publiée, écart consigné).
- Tables dont la somme des taux est d'accord mais pas la répartition entre entrées : 83 (`open`, `rate_pct` vide).
- PKHeX contre les sources : {"no rate for this star in Serebii": 6, "rate sum confirmed but split between entries unknown": 553}.
- Écarts ajoutés : 257.

### Blocs Bulbapedia non rapprochés

- Giant's Bed C (common) : den 174 (0.7435897435897436), den 192 (0.125)
- Giant's Bed K (common) : den 174 (0.7435897435897436), den 192 (0.125)
- Giant's Bed R (common) : den 178 (0.7777777777777778), den 192 (0.13333333333333333)
- Giant's Bed R (rare) : den 179 (0.6904761904761905), den 193 (0.13953488372093023)
- Giant's Seat E (rare) : den 84 (0.9523809523809523), den 45 (0.8095238095238095)
- Stepping-Stone Sea E (rare) : den 118 (0.7857142857142857), den 153 (0.13953488372093023)

### Notes

- Pokepedia n'a pas de pages d'antres Dynamax : seules Serebii et Bulbapedia votent pour les taux et les lieux.
- Antres de distribution (EncounterStatic8ND / Dist_SW, Dist_SH) reportees.
- Pages Bulbapedia `/Dens` absentes du cache : Watchtower Lair, Master Dojo, Tower Summit, Lakeside Cave, Roaring-Sea Caves, Freezington.
- Serebii n'associe pas toujours le lieu d'une page d'encyclopédie (par ex. Axew's Eye, Brawlers' Cave, Giant's Bed) : le lieu n'est publié que s'il figure chez les deux.

## Exemples

- Antre 11 : Archéomire (436), 1★, jeu `sw`, lieu `dusty-bowl`, taux 20.0 %, Gigamax False, les deux versions.
- Antre 11 : Grindur (597), 1★, jeu `sw`, lieu `dusty-bowl`, taux 10.0 %, Gigamax False, les deux versions.
- Antre 11 : Tic (599), 1★, jeu `sw`, lieu `dusty-bowl`, taux 35.0 %, Gigamax False, les deux versions.
- Max Lair : Herbizarre (2), lieu `max-lair`.
- Cristal : Bébécaille (782), index PKHeX 0.

## Reporté

- Antres de distribution (`EncounterStatic8ND`, Dist_SW / Dist_SH).
- Niveaux, PV et boucliers des paliers max-raid (déjà reportés au lot 5c-1).

wrote /workspace/pokedata/reports/phase5c2-dens.md
