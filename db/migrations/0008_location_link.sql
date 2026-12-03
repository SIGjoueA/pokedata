-- =============================================================================
-- pokedata : migration 0008 — schéma 1.6.0 → 1.7.0 (validée le 03/12/2026 : « ajoute la table location_link »)
-- =============================================================================
-- Phase 6 (cartes, liens seulement). Ajout seulement : une table et ses index, aucune colonne, aucune ligne,
-- aucun index ni aucune contrainte existants modifiés. L'API v1 reste compatible (fichiers et champs en plus).
--
-- Une ligne = un lien vérifié vers la page d'un lieu (ou une carte) sur un site source. On ne stocke que l'URL et
-- le titre de la page : ni image, ni texte de wiki. Règle de publication (lot 6a et suivants) : l'URL répond HTTP 200
-- sans redirection (pas de page d'homonymie) et deux sources sur trois (Bulbapedia, Serebii, Poképédia) confirment
-- que la page correspond au lieu ; sinon pas de ligne et un écart `open` dans discrepancy.
--   kind        page = page de lieu ; map = page d'une carte statique ; interactive = carte interactive
--   language_id langue de la page ('en' Bulbapedia et Serebii, 'fr' Poképédia)
--   game_id     NULL = page commune à tous les jeux du lieu ; sinon page propre à un jeu
--   title       titre de la page tel que le site le donne (nom du lieu, pas un extrait)
--   checked_at  date (UTC, ISO 8601) du dernier GET qui a répondu 200
CREATE TABLE location_link (
  id           INTEGER PRIMARY KEY,
  location_id  TEXT NOT NULL REFERENCES location(id),
  source_id    TEXT NOT NULL REFERENCES source(id),
  kind         TEXT NOT NULL CHECK (kind IN ('page','map','interactive')),
  language_id  TEXT NOT NULL REFERENCES language(id),
  url          TEXT NOT NULL CHECK (url LIKE 'https://%'),
  game_id      TEXT REFERENCES game(id),
  title        TEXT,
  checked_at   TEXT NOT NULL CHECK (checked_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T*'),
  UNIQUE (location_id, source_id, kind, language_id, url)
) STRICT;
CREATE INDEX location_link_location ON location_link(location_id);
CREATE INDEX location_link_game ON location_link(game_id);
