-- =============================================================================
-- pokedata : migration 0005 — schéma 1.3.0 → 1.4.0 (validée le 01/12/2026)
-- =============================================================================
-- Phase 4 : Pokémon GO. Ajout seulement : aucune table, colonne, valeur ou ligne
-- existante n'est supprimée ni renommée ; aucune contrainte existante n'est
-- modifiée. L'API v1 reste compatible (endpoints et champs en plus).
--
-- Déjà présent dans 1.3.0 et réutilisé tel quel (section 9 et 10 du schéma) :
--   go_cp_multiplier, go_pokemon, go_release, go_move, go_move_stats,
--   go_learnset, go_costume, raid_tier / raid_boss (kind 'go-raid',
--   'go-shadow-raid', 'go-max-battle'), battle_constant (game 'go'),
--   field_effect ('go-weather'), type_chart / type_efficacy ('go'),
--   battle_format (ligues GO), evolution_method (trigger 'go-candy'),
--   external_id (system 'go-template'), type.go_template, game/version 'go'.
--
-- Ce que la migration ajoute :
--   1. go_pokemon : échangeable / transférable (GAME_MASTER isTradable,
--      isTransferable ; absents = non, ex. Mew, Celebi, Jirachi).
--   2. go_release : statut de sortie explicite, pour distinguer « sorti, date non
--      vérifiée » de « pas sorti » (released_on NULL couvrait les deux cas).
--   3. go_power_up_cost : coût de montée en niveau (poussière, bonbons, bonbons XL).
--   4. go_friendship_level : niveaux d'amitié (bonus d'attaque, Poké Balls de
--      raid, réduction d'échange, plancher d'IV en échange, Ami chanceux).
--   5. go_trade_cost : coût en poussière d'un échange par catégorie et amitié.
--   6. go_iv_floor : plancher d'IV et plage de niveaux par mode d'obtention.
--   7. go_setting : constantes GO hors combat, datées (chanceux, Obscur/Purifié,
--      niveau max, bonbons XL…). Les constantes de combat restent dans
--      battle_constant (game 'go').
--   8. Index de lecture pour les nouveaux endpoints.
--
-- Valeurs datées : même convention que les tables GO existantes (valid_from
-- 'YYYY-MM-DD' obligatoire, valid_to NULL = en vigueur).

-- 1. go_pokemon : échanges et transfert ---------------------------------------
ALTER TABLE go_pokemon ADD COLUMN is_tradable INTEGER CHECK (is_tradable IN (0,1));
ALTER TABLE go_pokemon ADD COLUMN is_transferable INTEGER CHECK (is_transferable IN (0,1));

-- 2. go_release : statut de sortie --------------------------------------------
-- 'released' + released_on NULL = sorti, date non vérifiée (moins de 2 sources
-- d'accord) ; 'not-released' = pas encore sorti. NULL = ligne antérieure à 1.4.0
-- (aucune : la table est vide en 1.3.0).
ALTER TABLE go_release ADD COLUMN release_status TEXT
  CHECK (release_status IN ('released','not-released'));

-- 3. Coût de montée en niveau -------------------------------------------------
-- Une ligne par demi-niveau de départ (1 → 1,5 … 50 → 50,5 interdit au-delà du
-- maximum). GAME_MASTER : POKEMON_UPGRADE_SETTINGS (candyCost, stardustCost,
-- xlCandyCost ; upgradesPerLevel = 2). Multiplicateurs Obscur / Purifié dans
-- go_setting.
CREATE TABLE go_power_up_cost (
  level       REAL NOT NULL,            -- niveau de départ (1, 1.5, … 50)
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  stardust    INTEGER NOT NULL,
  candy       INTEGER NOT NULL,         -- 0 au-delà du niveau 40 (bonbons XL)
  xl_candy    INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (level, valid_from)
) STRICT;

-- 4. Niveaux d'amitié ---------------------------------------------------------
-- GAME_MASTER : FRIENDSHIP_LEVEL_0..5 (attackBonusPercentage, raidBallBonus,
-- tradingDiscount, unlockedTrading, unlockedLuckyFriendApplicator). Le nombre de
-- jours et le plancher d'IV d'échange viennent des wikis (2 sur 3).
CREATE TABLE go_friendship_level (
  level            INTEGER NOT NULL CHECK (level BETWEEN 0 AND 5), -- 0 = ami, 1 = bon ami… 4 = meilleur ami, 5 = meilleur ami ultime (Best Friends+)
  valid_from       TEXT NOT NULL,
  valid_to         TEXT,
  min_points       INTEGER,             -- minPointsToReach (jours d'interaction)
  attack_bonus     REAL,                -- 1.0, 1.03, 1.05, 1.07, 1.1, 1.12
  raid_ball_bonus  INTEGER,
  trading_discount REAL,                -- part retranchée du coût en poussière (ex. 0.96)
  lucky_friend_applicator INTEGER CHECK (lucky_friend_applicator IN (0,1)),
  unlocked_trading TEXT CHECK (unlocked_trading IS NULL OR json_valid(unlocked_trading)), -- ["REGULAR_IN_POKEDEX",…]
  PRIMARY KEY (level, valid_from)
) STRICT;

-- 5. Coût d'un échange --------------------------------------------------------
-- Catégorie de l'échange × niveau d'amitié → poussière. Spécial = légendaire,
-- fabuleux échangeable, chromatique, ou Pokémon absent du Pokédex du receveur.
CREATE TABLE go_trade_cost (
  category         TEXT NOT NULL CHECK (category IN ('regular-in-dex','regular-new','special-in-dex','special-new')),
  friendship_level INTEGER NOT NULL CHECK (friendship_level BETWEEN 0 AND 5),
  valid_from       TEXT NOT NULL,
  valid_to         TEXT,
  stardust         INTEGER,             -- NULL = échange impossible à ce niveau
  PRIMARY KEY (category, friendship_level, valid_from)
) STRICT;

-- 6. Planchers d'IV par mode d'obtention --------------------------------------
-- Utile pour juger un Pokémon à 91 % ou plus : quels IV et niveaux sont possibles
-- selon l'origine. Sources : wikis (2 sur 3) ; LUCKY_POKEMON_SETTINGS et
-- PLAYER_LEVEL_SETTINGS (maxEncounterPlayerLevel, maxEggPlayerLevel,
-- maxQuestEncounterPlayerLevel) pour les plafonds de niveau.
CREATE TABLE go_iv_floor (
  source      TEXT NOT NULL,            -- 'wild','wild-weather-boosted','raid','raid-weather-boosted','research','egg',
                                        -- 'rocket','max-battle','trade-0'…'trade-5','trade-lucky','purified-bonus'
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  min_iv      INTEGER CHECK (min_iv BETWEEN 0 AND 15),
  iv_bonus    INTEGER CHECK (iv_bonus BETWEEN 0 AND 15), -- purification : +2 par IV
  level_min   REAL,
  level_max   REAL,
  PRIMARY KEY (source, valid_from)
) STRICT;

-- 7. Constantes GO hors combat ------------------------------------------------
-- Clés (exemples) : 'lucky.powerup_stardust_discount' (0.5),
-- 'shadow.powerup_stardust_multiplier' (1.2), 'shadow.powerup_candy_multiplier',
-- 'purified.powerup_stardust_multiplier' (0.9), 'pokemon.max_level' (50),
-- 'best_buddy.level_boost' (1), 'xl_candy.min_pokemon_level' (40),
-- 'cpm.half_level_rule' (formule des demi-niveaux), 'cp.formula'.
CREATE TABLE go_setting (
  key         TEXT NOT NULL,
  valid_from  TEXT NOT NULL,
  valid_to    TEXT,
  value       TEXT NOT NULL CHECK (json_valid(value)),
  unit        TEXT,
  PRIMARY KEY (key, valid_from)
) STRICT;

-- 8. Index --------------------------------------------------------------------
CREATE INDEX go_learnset_move ON go_learnset(go_move_id);
CREATE INDEX go_release_variant ON go_release(variant, release_status);
CREATE INDEX go_pokemon_current ON go_pokemon(form_id, valid_to);

UPDATE meta SET value = '1.4.0' WHERE key = 'schema_version';
