-- =============================================================================
-- pokedata : migration 0012 — schéma 1.10.0 → 1.11.0 (validée le 10/12/2026)
-- =============================================================================
-- Phase 7, lot 7a (cartes des jeux 3D, plan §53 option A, §54). Additive : sept colonnes nullables, aucune table
-- nouvelle, aucune ligne modifiée.
--
--   map_position.z           altitude du point, en unités du jeu (coord_system 'game-units') ; NULL si inconnue.
--                            Pour une carte 'game-units' : x = X du jeu, y = Z du jeu (plan horizontal), z = Y du jeu.
--   game_map.parent_map_id   carte qui contient celle-ci (intérieur, souterrain, étage) ; NULL pour une carte de région.
--   game_map.layer_kind      'region', 'interior', 'underground', 'floor' ou 'dlc'.
--   game_map.layer_order     rang d'affichage parmi les cartes d'un même parent (0 = carte de base) ; pas une altitude.
--   game_map.origin_x/_z     coordonnées du jeu du pixel (0, 0) de l'image de référence de la carte ;
--   game_map.units_per_px    unités du jeu par pixel de cette image (négatif = axe inversé) :
--                            pixel_x = (x - origin_x) / units_per_px, pixel_y = (y - origin_z) / units_per_px.
ALTER TABLE map_position ADD COLUMN z REAL;
ALTER TABLE game_map ADD COLUMN parent_map_id TEXT REFERENCES game_map(id);
ALTER TABLE game_map ADD COLUMN layer_kind TEXT CHECK (layer_kind IS NULL OR layer_kind IN ('region','interior','underground','floor','dlc'));
ALTER TABLE game_map ADD COLUMN layer_order INTEGER;
ALTER TABLE game_map ADD COLUMN origin_x REAL;
ALTER TABLE game_map ADD COLUMN origin_z REAL;
ALTER TABLE game_map ADD COLUMN units_per_px REAL;
