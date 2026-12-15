-- =============================================================================
-- pokedata : migration 0013 — schéma 1.11.0 → 1.12.0 (validée le 15/12/2026)
-- =============================================================================
-- Lot 8a (plan §60). Additive : une vue, aucune table ni colonne, aucune ligne modifiée.
--
--   v_form_game_obtainable   une ligne par ligne de form_game (forme × jeu) ; obtainable = 1 si la forme a au moins un statut
--                            autre que 'unobtainable' dans availability pour une version du jeu, 0 sinon ; NULL quand
--                            availability ne couvre pas le jeu (frlgsw).
--                            form_game dit seulement « présente dans les données du jeu » ; l'obtention se lit dans availability.
--                            L'API reprend ce booléen : api/v1/form/{id}.json et api/v1/pokemon/{id}.json, games.{jeu}.obtainable.
CREATE VIEW v_form_game_obtainable AS
SELECT fg.form_id, fg.game_id,
  CASE WHEN c.game_id IS NULL THEN NULL
       ELSE EXISTS (SELECT 1 FROM availability a JOIN version v ON v.id = a.version_id
                    WHERE a.form_id = fg.form_id AND v.game_id = fg.game_id AND a.status <> 'unobtainable') END AS obtainable
FROM form_game fg
LEFT JOIN (SELECT DISTINCT v.game_id FROM availability a JOIN version v ON v.id = a.version_id) c ON c.game_id = fg.game_id;
