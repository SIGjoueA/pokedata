-- =============================================================================
-- pokedata : migration 0007 — schéma 1.5.0 → 1.6.0 (validée le 02/12/2026 : « Oui, ajoute la colonne condition. »)
-- =============================================================================
-- Condition structurée des effets de talents et d'objets (lot 5e2). Ajout seulement :
-- 4 colonnes NULLables à la fin de ability_effect et de item_effect, aucune table, aucune
-- ligne, aucun index ni aucune contrainte existante modifiés. Une ligne existante garde une
-- condition NULL (« toujours »). L'API v1 reste compatible (champs en plus).
--
-- Une condition par ligne, vocabulaire fermé par CHECK :
--   condition_kind                 condition_field_effect_id  condition_ref                              condition_value
--   weather / terrain              field_effect(id) requis    —                                          —
--   move_category                  —                          physical | special | status                —
--   effectiveness                  —                          super-effective | not-very-effective       —
--   move_type / holder_type        —                          type.id (capacité utilisée / porteur)      —
--   species / form                 —                          species.id (liste « 104,105 ») / form.id   —
--   hp_at_most / hp_at_least       —                          —                                          fraction des PV max (0 < f ≤ 1)
--   contact                        —                          —                                          —
-- Pour weather_extend / terrain_extend, la condition désigne la météo ou le terrain prolongé.
-- Les index uniques ability_effect_key / item_effect_key sont inchangés (ils ignorent la condition) :
-- deux lignes qui ne diffèrent que par la condition sont donc refusées, ce qui reste cohérent avec 1.5.0.
-- Les références de move_type, holder_type, species et form ne peuvent pas porter de clé étrangère
-- (une colonne, plusieurs tables) : elles sont vérifiées par les tests.

-- ability_effect
ALTER TABLE ability_effect ADD COLUMN condition_kind TEXT CHECK (condition_kind IS NULL OR condition_kind IN (
    'weather','terrain','move_category','move_type','effectiveness','hp_at_most','hp_at_least','species','form','holder_type','contact'));
ALTER TABLE ability_effect ADD COLUMN condition_field_effect_id TEXT REFERENCES field_effect(id);
ALTER TABLE ability_effect ADD COLUMN condition_ref TEXT;
ALTER TABLE ability_effect ADD COLUMN condition_value REAL CHECK (
    (condition_kind IS NULL AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind IN ('weather','terrain') AND condition_field_effect_id IS NOT NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind = 'move_category' AND condition_field_effect_id IS NULL AND condition_ref IN ('physical','special','status') AND condition_value IS NULL)
    OR (condition_kind = 'effectiveness' AND condition_field_effect_id IS NULL AND condition_ref IN ('super-effective','not-very-effective') AND condition_value IS NULL)
    OR (condition_kind IN ('move_type','holder_type','species','form') AND condition_field_effect_id IS NULL AND condition_ref IS NOT NULL AND condition_value IS NULL)
    OR (condition_kind IN ('hp_at_most','hp_at_least') AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value > 0 AND condition_value <= 1)
    OR (condition_kind = 'contact' AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL));

-- item_effect
ALTER TABLE item_effect ADD COLUMN condition_kind TEXT CHECK (condition_kind IS NULL OR condition_kind IN (
    'weather','terrain','move_category','move_type','effectiveness','hp_at_most','hp_at_least','species','form','holder_type','contact'));
ALTER TABLE item_effect ADD COLUMN condition_field_effect_id TEXT REFERENCES field_effect(id);
ALTER TABLE item_effect ADD COLUMN condition_ref TEXT;
ALTER TABLE item_effect ADD COLUMN condition_value REAL CHECK (
    (condition_kind IS NULL AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind IN ('weather','terrain') AND condition_field_effect_id IS NOT NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind = 'move_category' AND condition_field_effect_id IS NULL AND condition_ref IN ('physical','special','status') AND condition_value IS NULL)
    OR (condition_kind = 'effectiveness' AND condition_field_effect_id IS NULL AND condition_ref IN ('super-effective','not-very-effective') AND condition_value IS NULL)
    OR (condition_kind IN ('move_type','holder_type','species','form') AND condition_field_effect_id IS NULL AND condition_ref IS NOT NULL AND condition_value IS NULL)
    OR (condition_kind IN ('hp_at_most','hp_at_least') AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value > 0 AND condition_value <= 1)
    OR (condition_kind = 'contact' AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL));
