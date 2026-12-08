-- =============================================================================
-- pokedata : migration 0009 — schéma 1.7.0 → 1.8.0 (validée le 08/12/2026)
-- =============================================================================
-- Phase 6, lot 6e-3. La clé UNIQUE de location_link n'incluait pas game_id : un même lien (lieu, source, kind, langue, URL)
-- ne pouvait exister qu'une fois, donc un lien « interactive » porté par un jeu (rb, gs, rs, frlg) ne pouvait pas être
-- répété pour un autre jeu qui partage la même page (y, c, e).
--
-- Changement : la clé d'unicité devient (location_id, source_id, kind, language_id, url, game_id). Additive : aucune ligne
-- n'est supprimée ni modifiée, aucune colonne n'est ajoutée ou retirée ; seule la contrainte d'unicité est élargie (une
-- contrainte élargie accepte tout ce que l'ancienne acceptait, et davantage). L'API v1 reste compatible.
--
-- SQLite ne sait pas modifier une contrainte UNIQUE : la table est reconstruite. Les index existants sont recréés.
--
-- NULL : dans une contrainte UNIQUE de SQLite, deux NULL sont distincts, donc deux lignes identiques avec game_id NULL
-- seraient acceptées. La nouvelle unicité est donc un index UNIQUE sur une expression : ifnull(game_id, ''), qui traite
-- NULL et la chaîne vide comme la même valeur « aucun jeu ». Les lignes existantes (game_id NULL) restent valides et
-- restent uniques entre elles comme avant.
PRAGMA foreign_keys = OFF;

CREATE TABLE location_link_new (
  id           INTEGER PRIMARY KEY,
  location_id  TEXT NOT NULL REFERENCES location(id),
  source_id    TEXT NOT NULL REFERENCES source(id),
  kind         TEXT NOT NULL CHECK (kind IN ('page','map','interactive')),
  language_id  TEXT NOT NULL REFERENCES language(id),
  url          TEXT NOT NULL CHECK (url LIKE 'https://%'),
  game_id      TEXT REFERENCES game(id),
  title        TEXT,
  checked_at   TEXT NOT NULL CHECK (checked_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T*')
) STRICT;

INSERT INTO location_link_new (id, location_id, source_id, kind, language_id, url, game_id, title, checked_at)
  SELECT id, location_id, source_id, kind, language_id, url, game_id, title, checked_at FROM location_link;

DROP TABLE location_link;
ALTER TABLE location_link_new RENAME TO location_link;

CREATE UNIQUE INDEX location_link_unique ON location_link (location_id, source_id, kind, language_id, url, ifnull(game_id, ''));
CREATE INDEX location_link_location ON location_link(location_id);
CREATE INDEX location_link_game ON location_link(game_id);

PRAGMA foreign_keys = ON;
