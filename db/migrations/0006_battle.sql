-- =============================================================================
-- pokedata : migration 0006 — schéma 1.4.0 → 1.5.0 (validée le 02/12/2026 : « A et C »)
-- =============================================================================
-- Phase 5 : mécaniques de combat et de raid. Ajout seulement : aucune table,
-- colonne, valeur ou ligne existante n'est supprimée ni renommée ; aucune
-- contrainte existante n'est modifiée. L'API v1 reste compatible (endpoints
-- et champs en plus).
--
-- Déjà présent dans 1.4.0 et réutilisé tel quel (à remplir, pas à recréer) :
--   type_chart / type_chart_game / type_efficacy (ids 'gen1', 'gen2-5', 'gen6+', 'go'),
--   battle_constant, field_effect / field_effect_modifier, raid_tier / raid_boss,
--   battle_format / battle_format_form, nature, move.kind (z, max, gmax),
--   move_game.priority et flags, move_effect_stat.
--
-- Ce que la migration ajoute :
--   1. status_condition, status_condition_effect (A) ;
--   2. move_variant_link : capacité de base → Z / Max / G-Max (A) ;
--   3. ability_effect, item_effect (C) : vocabulaire contraint, vides en 1.5.0
--      (remplies par le lot 5e, après 5d) ;
--   4. index de lecture.
--
-- 1. Altérations ----------------------------------------------------------------
-- kind 'nonvolatile' : un seul à la fois (brûlure, para, poison, poison grave,
-- gel, sommeil, givre…). 'volatile' : confusion, attraction, peur, encore…
-- Les noms localisés passent par translation (entity_type 'status_condition',
-- field 'name'), textes de jeu seulement.
CREATE TABLE status_condition (
  id   TEXT PRIMARY KEY,           -- 'burn','paralysis','poison','toxic',
                                   -- 'freeze','sleep','frostbite','confusion',
                                   -- 'infatuation','flinch'…
  kind TEXT NOT NULL CHECK (kind IN ('nonvolatile','volatile'))
) STRICT;

-- Effet chiffré d'une altération dans un jeu donné.
-- key : 'hp_fraction' (fraction des PV max perdue par tour : 0.125, 0.0625),
--       'physical_damage_multiplier', 'speed_multiplier', 'self_hit_pct',
--       'full_para_chance_pct', 'unable_to_act_turns'… (liste ouverte, une clé
--       par fait chiffré, jamais de phrase).
-- value : nombre ou JSON (ex. {"min":1,"max":3} pour un sommeil).
-- Pas de prose : une note courte, factuelle, est autorisée (unité, borne
-- de génération), jamais un texte d'encyclopédie.
CREATE TABLE status_condition_effect (
  status_id TEXT NOT NULL REFERENCES status_condition(id),
  game_id   TEXT NOT NULL REFERENCES game(id),
  key       TEXT NOT NULL,
  value     TEXT NOT NULL,
  unit      TEXT,
  note      TEXT,
  PRIMARY KEY (status_id, game_id, key)
) STRICT;

-- 2. Liens Z / Max / G-Max ------------------------------------------------------
-- Une capacité de base se transforme, dans un jeu, en une capacité variante.
-- kind 'gmax' : form_id obligatoire (Fouet G-Max est propre à Florizarre
-- Gigamax, etc.). kind 'z' ou 'max' : form_id NULL (lien typé / générique).
-- Les lignes move (kind 'gmax') restent à ajouter en données, le CHECK
-- move.kind les accepte déjà en 1.4.0.
CREATE TABLE move_variant_link (
  game_id          TEXT NOT NULL REFERENCES game(id),
  base_move_id     INTEGER NOT NULL REFERENCES move(id),
  variant_move_id  INTEGER NOT NULL REFERENCES move(id),
  kind             TEXT NOT NULL CHECK (kind IN ('z','max','gmax')),
  form_id          TEXT REFERENCES form(id),
  CHECK (
    (kind = 'gmax' AND form_id IS NOT NULL)
    OR (kind IN ('z','max') AND form_id IS NULL)
  )
) STRICT;
CREATE UNIQUE INDEX move_variant_link_key ON move_variant_link(
  game_id, base_move_id, kind, IFNULL(form_id, ''));
CREATE INDEX move_variant_link_variant ON move_variant_link(variant_move_id);

-- 3. Effets structurés des talents et des objets (option C, validée) ------------
-- Vocabulaire CONTRAINT par des CHECK, sans table de référence : codes d'effet,
-- déclencheur, cible, statistique, valeur numérique, unité et jeu. Aucune prose
-- copiée d'un wiki ; les descriptions de jeu restent dans translation (field
-- 'effect', textes du jeu). Un talent ou un objet dont l'effet ne se range pas
-- dans ce vocabulaire n'a pas de ligne (on n'invente pas de code).
-- Ces tables sont créées en 1.5.0 mais vides : leur remplissage est le lot 5e.
--
-- effect (quoi)       : stat_mult, stat_stage, damage_mult, power_mult,
--   accuracy_mult, crit_stage, priority_change, type_immunity, type_resist,
--   type_weakness, type_change, status_immunity, status_inflict, status_cure,
--   weather_set, terrain_set, hp_fraction_heal, hp_fraction_damage,
--   speed_mult, ignore_effect, survive_ko, form_change, flag.
-- trigger (quand)     : passive, on_switch_in, on_attack, on_hit_taken,
--   on_contact, on_turn_end, on_hp_threshold, on_status, on_knock_out,
--   on_use (objets consommés).
-- target (sur qui)    : self, opponent, ally, all_allies, all_opponents,
--   field, all.
-- stat                : hp, atk, def, spa, spd, spe, accuracy, evasion, crit.
-- unit de value       : multiplier (×), stages (crans), fraction (0-1 des PV
--   max), percent (0-100, chance), turns, flag (1).
CREATE TABLE ability_effect (
  id         INTEGER PRIMARY KEY,
  ability_id INTEGER NOT NULL REFERENCES ability(id),
  game_id    TEXT NOT NULL REFERENCES game(id),
  effect     TEXT NOT NULL CHECK (effect IN (
    'stat_mult','stat_stage','damage_mult','power_mult','accuracy_mult','crit_stage','priority_change',
    'type_immunity','type_resist','type_weakness','type_change','status_immunity','status_inflict','status_cure',
    'weather_set','terrain_set','hp_fraction_heal','hp_fraction_damage','speed_mult','ignore_effect','survive_ko',
    'form_change','flag')),
  trigger    TEXT NOT NULL CHECK (trigger IN (
    'passive','on_switch_in','on_attack','on_hit_taken','on_contact','on_turn_end','on_hp_threshold','on_status','on_knock_out')),
  target     TEXT NOT NULL CHECK (target IN ('self','opponent','ally','all_allies','all_opponents','field','all')),
  stat       TEXT CHECK (stat IS NULL OR stat IN ('hp','atk','def','spa','spd','spe','accuracy','evasion','crit')),
  type_id    TEXT REFERENCES type(id),
  status_id  TEXT REFERENCES status_condition(id),
  field_effect_id TEXT REFERENCES field_effect(id),
  value      REAL,
  unit       TEXT CHECK (unit IS NULL OR unit IN ('multiplier','stages','fraction','percent','turns','flag'))
) STRICT;
CREATE UNIQUE INDEX ability_effect_key ON ability_effect(
  ability_id, game_id, effect, trigger, target, IFNULL(stat,''), IFNULL(type_id,''), IFNULL(status_id,''), IFNULL(field_effect_id,''));
CREATE INDEX ability_effect_lookup ON ability_effect(ability_id, game_id);

CREATE TABLE item_effect (
  id      INTEGER PRIMARY KEY,
  item_id INTEGER NOT NULL REFERENCES item(id),
  game_id TEXT NOT NULL REFERENCES game(id),
  effect  TEXT NOT NULL CHECK (effect IN (
    'stat_mult','stat_stage','damage_mult','power_mult','accuracy_mult','crit_stage','priority_change',
    'type_immunity','type_resist','type_weakness','type_change','status_immunity','status_inflict','status_cure',
    'weather_extend','terrain_extend','hp_fraction_heal','hp_fraction_damage','speed_mult','ignore_effect','survive_ko',
    'form_change','berry_threshold','flag')),
  trigger TEXT NOT NULL CHECK (trigger IN (
    'passive','on_switch_in','on_attack','on_hit_taken','on_contact','on_turn_end','on_hp_threshold','on_status','on_use','on_knock_out')),
  target  TEXT NOT NULL CHECK (target IN ('self','opponent','ally','all_allies','all_opponents','field','all')),
  stat    TEXT CHECK (stat IS NULL OR stat IN ('hp','atk','def','spa','spd','spe','accuracy','evasion','crit')),
  type_id TEXT REFERENCES type(id),
  status_id TEXT REFERENCES status_condition(id),
  value   REAL,
  unit    TEXT CHECK (unit IS NULL OR unit IN ('multiplier','stages','fraction','percent','turns','flag'))
) STRICT;
CREATE UNIQUE INDEX item_effect_key ON item_effect(
  item_id, game_id, effect, trigger, target, IFNULL(stat,''), IFNULL(type_id,''), IFNULL(status_id,''));
CREATE INDEX item_effect_lookup ON item_effect(item_id, game_id);

-- 4. Index de lecture -----------------------------------------------------------
CREATE INDEX status_condition_effect_game ON status_condition_effect(game_id);
