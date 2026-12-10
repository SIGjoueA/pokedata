-- =============================================================================
-- pokedata : migration 0011 — schéma 1.9.0 → 1.10.0 (validée le 10/12/2026)
-- =============================================================================
-- Phase 5 (fin), lot 5f. Saisons, coupes et calendrier de la Ligue de Combat GO, depuis le GAME_MASTER
-- (photo alexelgt du 08/12/2026). Additive : quatre tables nouvelles, trois index ; aucune table existante
-- n'est modifiée. Règles de classement (rangs) et réglages de saison : lignes de go_setting (clés pvp.*).
-- Antres de distribution Épée/Bouclier (PKHeX EncounterStatic8ND) : lignes de raid_boss et de raid_tier
-- (palier 'event'), sans table nouvelle. battle_format reste réservé aux formats de la série principale
-- (Champions, séries classées) : les coupes GO ont leurs propres tables, versionnées par date de validité.
--
--   go_season          COMBAT_COMPETITIVE_SEASON_SETTINGS : les périodes entre deux fins de saison consécutives
--                      (ordinal = rang de la fin dans la liste ; starts_at NULL pour la première). number : numéro
--                      public (Serebii, Pokémon GO Wiki), NULL si aucune période publique (gap) ; gm_title :
--                      seasonTitle du calendrier, tel quel.
--   go_cup             COMBAT_LEAGUE_* : ligues par défaut, coupes du Chasseur de VS (VS_SEEKER) et ligues Safari.
--                      Conditions de l'équipe en colonnes (PC max, niveau max, espèces uniques, types, fenêtre de
--                      capture, Méga-Évolutions) ; condition de déblocage en JSON.
--   go_cup_pokemon     Listes de la coupe : whitelist (seules ces espèces), banlist (POKEMON_BANLIST) et banned
--                      (bannedPokemon). form_id NULL = toutes les formes de l'espèce.
--   go_cup_schedule    VS_SEEKER_SCHEDULE_SETTINGS : coupes ouvertes semaine par semaine.
CREATE TABLE go_season (
  ordinal     INTEGER NOT NULL CHECK (ordinal >= 0),
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  starts_at   TEXT,                       -- UTC, 'YYYY-MM-DDTHH:MM:SSZ'
  ends_at     TEXT NOT NULL,
  kind        TEXT NOT NULL CHECK (kind IN ('preseason','season','interlude','gap')),
  number      INTEGER CHECK (number IS NULL OR number >= 1),
  gm_title    TEXT,
  PRIMARY KEY (ordinal, valid_from)
) STRICT;

CREATE TABLE go_cup (
  id          TEXT NOT NULL,              -- gabarit COMBAT_LEAGUE_*
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  kind        TEXT NOT NULL CHECK (kind IN ('default','vs-seeker','safari')),
  title_key   TEXT NOT NULL,              -- clé de texte du jeu (le texte lui-même n'est pas dans le GAME_MASTER)
  league_type TEXT NOT NULL CHECK (league_type IN ('standard','premier')),
  badge       TEXT NOT NULL CHECK (badge IN ('great','ultra','master')),
  parent_id   TEXT,                       -- ligue par défaut dont la coupe dérive (battlePartyCombatLeagueTemplateId)
  enabled     INTEGER NOT NULL CHECK (enabled IN (0,1)),
  team_size   INTEGER NOT NULL CHECK (team_size > 0),
  cp_max      INTEGER NOT NULL,
  level_max   INTEGER,
  unique_species INTEGER NOT NULL DEFAULT 0 CHECK (unique_species IN (0,1)),
  types       TEXT CHECK (types IS NULL OR json_valid(types)),                 -- types admis (identifiants de type)
  caught_after  TEXT,                     -- capturés après / avant (UTC)
  caught_before TEXT,
  banned_classes TEXT CHECK (banned_classes IS NULL OR json_valid(banned_classes)), -- 'legendary','mythic','ultra-beast'
  allow_temp_evos INTEGER CHECK (allow_temp_evos IS NULL OR allow_temp_evos IN (0,1)),
  remove_temp_evo_cp_boost INTEGER CHECK (remove_temp_evo_cp_boost IS NULL OR remove_temp_evo_cp_boost IN (0,1)),
  temp_evo_cp_downscaling  INTEGER CHECK (temp_evo_cp_downscaling IS NULL OR temp_evo_cp_downscaling IN (0,1)),
  unlock      TEXT CHECK (unlock IS NULL OR json_valid(unlock)),               -- unlockCondition : [{type, min_pokemon, min_cp, max_cp}]
  PRIMARY KEY (id, valid_from)
) STRICT;

CREATE TABLE go_cup_pokemon (
  cup_id      TEXT NOT NULL,
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  list        TEXT NOT NULL CHECK (list IN ('whitelist','banlist','banned')),
  species_id  INTEGER NOT NULL REFERENCES species(id),
  form_id     TEXT REFERENCES form(id)
) STRICT;
CREATE UNIQUE INDEX go_cup_pokemon_key ON go_cup_pokemon (cup_id, list, species_id, ifnull(form_id, ''), valid_from);

CREATE TABLE go_cup_schedule (
  starts_at   TEXT NOT NULL,
  ends_at     TEXT NOT NULL,
  cup_id      TEXT NOT NULL,
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  season_ordinal INTEGER,                 -- go_season.ordinal de la période qui contient la semaine
  week        INTEGER NOT NULL CHECK (week >= 1),
  PRIMARY KEY (starts_at, cup_id, valid_from)
) STRICT;

CREATE INDEX go_cup_pokemon_species ON go_cup_pokemon(species_id);
CREATE INDEX go_cup_schedule_cup ON go_cup_schedule(cup_id);
