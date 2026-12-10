-- =============================================================================
-- pokedata : migration 0010 — schéma 1.8.0 → 1.9.0 (validée le 10/12/2026)
-- =============================================================================
-- Phase 4, lot 4f. Niveaux de Méga et combats Max (Dynamax / Gigamax) de Pokémon GO, depuis le GAME_MASTER.
-- Additive : six tables nouvelles, deux index ; aucune table existante n'est modifiée. Les attaques Max
-- (gabarits VN_BM_###) vont dans go_move (kind 'max', déjà accepté depuis 1.4.0) et go_move_stats.
--
--   go_mega_level      MEGA_EVOLUTION_LEVEL_<n>[_V####_POKEMON_*] : progression, délai, coût en énergie, bonus.
--                      species_id NULL = gabarit générique (sans pokemonId). Lien vers les Méga : species_id.
--   go_max_type_move   BREAD_MOVE_MAPPING_SETTINGS : attaque Max de chaque type.
--   go_max_form_move   SOURDOUGH_MOVE_MAPPING_SETTINGS : attaque Max propre à une forme (G-Max, Lame/Bouclier
--                      Gigantesque, Canon Dynamax) dans l'emplacement a, et remplacements des emplacements b et c.
--   go_max_move_level  BREAD_MOVE_LEVEL_SETTINGS_GROUP_* : coût de chaque niveau des trois emplacements
--                      (aSettings, bSettings, cSettings) par groupe ; Particules Max (mpCost), bonbons, XL,
--                      poussière, XP gagnée. Le GAME_MASTER ne donne pas la puissance des attaques Max.
--   go_max_form        breadTierGroup de chaque forme (groupe de coûts ci-dessus).
--   go_max_visual      BREAD_POKEMON_SCALING_SETTINGS : réglages d'affichage par forme et mode (JSON brut).
CREATE TABLE go_mega_level (
  template_id   TEXT NOT NULL,
  valid_from    TEXT NOT NULL,
  valid_to      TEXT,
  species_id    INTEGER REFERENCES species(id),
  level         INTEGER NOT NULL CHECK (level BETWEEN 0 AND 4),
  points_required          INTEGER,
  points_per_mega_evolution INTEGER,
  points_limit_per_period  INTEGER,
  cooldown_ms              INTEGER,
  cooldown_bypass_cost     INTEGER,
  cooldown_bypass_rounding INTEGER,
  mega_energy_cost_per_point INTEGER,
  mega_energy_cost_to_unlock INTEGER,
  same_type_attack_boost      REAL,
  different_type_attack_boost REAL,
  same_type_extra_catch_candy INTEGER,
  same_type_extra_catch_xp    INTEGER,
  same_type_extra_catch_xl_chance REAL,
  self_cp_boost_additional_level INTEGER,
  extra         TEXT CHECK (extra IS NULL OR json_valid(extra)),
  PRIMARY KEY (template_id, valid_from)
) STRICT;
CREATE UNIQUE INDEX go_mega_level_unique ON go_mega_level (ifnull(species_id, 0), level, valid_from);

CREATE TABLE go_max_type_move (
  type_id     TEXT NOT NULL REFERENCES type(id),
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  go_move_id  TEXT NOT NULL REFERENCES go_move(id),
  PRIMARY KEY (type_id, valid_from)
) STRICT;

CREATE TABLE go_max_form_move (
  form_id     TEXT NOT NULL REFERENCES form(id),
  slot        TEXT NOT NULL CHECK (slot IN ('a','b','c')),
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  go_move_id  TEXT NOT NULL REFERENCES go_move(id),
  PRIMARY KEY (form_id, slot, valid_from)
) STRICT;

CREATE TABLE go_max_move_level (
  tier_group  TEXT NOT NULL,
  slot        TEXT NOT NULL CHECK (slot IN ('a','b','c')),
  level       INTEGER NOT NULL CHECK (level BETWEEN 1 AND 3),
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  max_particles INTEGER,
  candy       INTEGER,
  xl_candy    INTEGER,
  stardust    INTEGER,
  xp_reward   INTEGER,
  PRIMARY KEY (tier_group, slot, level, valid_from)
) STRICT;

CREATE TABLE go_max_form (
  form_id     TEXT NOT NULL REFERENCES form(id),
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  tier_group  TEXT NOT NULL,
  PRIMARY KEY (form_id, valid_from)
) STRICT;

CREATE TABLE go_max_visual (
  form_id     TEXT NOT NULL REFERENCES form(id),
  mode        TEXT NOT NULL CHECK (mode IN ('BREAD_MODE','BREAD_DOUGH_MODE','BREAD_DOUGH_MODE_2','BREAD_SPECIAL_MODE')),
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  visual      TEXT NOT NULL CHECK (json_valid(visual)),
  PRIMARY KEY (form_id, mode, valid_from)
) STRICT;

CREATE INDEX go_max_form_move_move ON go_max_form_move(go_move_id);
CREATE INDEX go_max_form_tier ON go_max_form(tier_group);
