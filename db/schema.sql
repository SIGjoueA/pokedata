-- =============================================================================
-- pokedata : schéma SQLite v1 (1.12.0 ; 1.0.0 validé le 25/11/2026, 1.1.0 le 26/11/2026, 1.5.0 et 1.6.0 le 02/12/2026, 1.7.0 le 03/12/2026, 1.8.0 le 08/12/2026, 1.9.0, 1.10.0 et 1.11.0 le 10/12/2026, 1.12.0 le 15/12/2026)
-- =============================================================================
-- Projet de fans non officiel. Pokémon et tous les noms, textes et données de
-- jeu associés © Nintendo, Creatures Inc., GAME FREAK inc. et The Pokémon
-- Company. Ce schéma (le code) est sous licence MIT.
--
-- Conventions
--   * SQLite >= 3.37 (tables STRICT, json1 intégré). Charger avec
--     PRAGMA foreign_keys = ON.
--   * Capacités et talents : id = id du Pokédex / PokeAPI (option A). L'index
--     interne des jeux (identique jusqu'au talent 298) est rangé dans
--     external_id (system 'game-index').
--   * Identifiants :
--       - entiers « officiels » quand ils existent et sont stables dans les
--         jeux : n° national (espèce), n° de capacité, n° de talent ; ce sont
--         aussi les ids PokeAPI et ceux du Pokédex actuel ;
--       - slugs TEXT lisibles et stables ailleurs : jeu ('sv', 'svmask', 'za'),
--         version ('scarlet'), forme ('6-mega-x', même clé que le Pokédex),
--         type ('fire'), attaque GO ('FIRE_SPIN_FAST', template du GAME_MASTER),
--         langue (BCP 47 : 'fr', 'es-419', 'zh-Hans'…).
--     Ces ids apparaissent tels quels dans les URL de l'API (/api/v1/...) :
--     on ne les renumérote jamais.
--   * Valeurs « par jeu » : une ligne par (entité, jeu). Plus volumineux que des
--     plages de validité, mais explicite, simple à vérifier et à citer, et sans
--     piège pour les jeux hors lignée (Let's Go, Légendes, Champions).
--   * Données GO : elles changent dans le temps et non par jeu ; on utilise des
--     plages de dates valid_from / valid_to (NULL = toujours en vigueur).
--   * Booléens : INTEGER 0/1 avec CHECK. Dates : TEXT ISO 8601 (UTC pour les
--     horodatages, 'YYYY-MM-DD' pour les dates de sortie).
--   * Colonnes extra : TEXT JSON (json_valid) pour les mécaniques propres à un
--     seul jeu (style Rapide/Puissant de Légendes Arceus, recharge de Z-A…).
--   * Provenance : section 13. Chaque ligne d'une table de données est
--     identifiée par (table_name, row_key) où row_key est la clé primaire
--     sérialisée en tableau JSON compact, ex. '["6-mega-x","sv"]'.
--     Exception (1.1.0, migration 0002) : learnset est vérifiée par ensemble,
--     row_key = '[form_id, game_id, method_id]' (voir verification).
--     Même convention (phase 3) pour encounter : row_key = '[area_id, version_id, method_id]'.
--   * Fichiers CSV (1.1.0) : une table = un CSV trié dans db/data/, sauf
--     verification et citation, découpées par table décrite :
--     db/data/verification/<table_name>.csv, db/data/citation/<table_name>.csv.
-- =============================================================================

PRAGMA foreign_keys = ON;

-- -----------------------------------------------------------------------------
-- 0. Métadonnées de la base
-- -----------------------------------------------------------------------------
CREATE TABLE meta (
  key   TEXT PRIMARY KEY,          -- 'schema_version', 'data_version', 'generated_at', 'license_notice'
  value TEXT NOT NULL
) STRICT;

-- Rempli par scripts/build_sqlite.py (schema_version, data_version, generated_at, license_notice).

-- -----------------------------------------------------------------------------
-- 1. Langues (10 langues officielles + 2 écritures auxiliaires du japonais)
-- -----------------------------------------------------------------------------
CREATE TABLE language (
  id          TEXT PRIMARY KEY,    -- code BCP 47
  name_native TEXT NOT NULL,
  is_official INTEGER NOT NULL CHECK (is_official IN (0,1)), -- 1 = langue de jeu officielle
  sort_order  INTEGER NOT NULL,
  pokeapi_id  TEXT,                -- code PokeAPI correspondant (amorçage)
  note        TEXT
) STRICT;

-- Contenu : db/data/language.csv

-- -----------------------------------------------------------------------------
-- 2. Générations, jeux, versions, langues par jeu, Pokédex régionaux
-- -----------------------------------------------------------------------------
CREATE TABLE generation (
  id          INTEGER PRIMARY KEY, -- 1..9
  main_region TEXT                 -- slug de région (FK souple : region défini plus bas)
) STRICT;

CREATE TABLE region (
  id            TEXT PRIMARY KEY,  -- 'kanto', 'hisui', 'paldea', 'kitakami', 'blueberry', 'lumiose'…
  generation_id INTEGER REFERENCES generation(id)
) STRICT;

-- Un « jeu » = un jeu de données cohérent : jeu de base, DLC (cumulatif), remake,
-- service (HOME), jeu mobile (GO) ou jeu dérivé de combat (Champions).
-- Les slugs reprennent ceux du Pokédex actuel (core.json → games[].id).
CREATE TABLE game (
  id             TEXT PRIMARY KEY,  -- 'rb','y','gs',…,'sv','svmask','svdisk','la','za','zadlc','frlgsw','go','home','champions'
  kind           TEXT NOT NULL CHECK (kind IN ('main','remake','legends','dlc','rerelease','service','mobile','battle')),
  generation_id  INTEGER REFERENCES generation(id),  -- NULL pour GO / HOME (hors générations)
  base_game_id   TEXT REFERENCES game(id),           -- DLC → jeu de base ; 'frlgsw' → 'frlg'
  release_date   TEXT,                               -- première sortie mondiale, YYYY-MM-DD
  platform       TEXT,                               -- 'GB','GBA','DS','3DS','Switch','Switch 2','iOS/Android'…
  sort_order     INTEGER NOT NULL,                   -- ordre chronologique
  pokeapi_version_group TEXT,                        -- ex. 'scarlet-violet', 'the-teal-mask'
  is_active_service INTEGER NOT NULL DEFAULT 0 CHECK (is_active_service IN (0,1)), -- GO, HOME, Champions : données évolutives
  note           TEXT
) STRICT;

-- Cartouche / édition jouable (Écarlate, Violet…). ids = ids PokeAPI quand ils existent.
CREATE TABLE version (
  id          TEXT PRIMARY KEY,    -- 'scarlet', 'violet', 'legends-za', 'the-teal-mask-scarlet'…
  game_id     TEXT NOT NULL REFERENCES game(id),
  pokeapi_id  INTEGER UNIQUE,      -- 1..53 (Pokédex actuel : games[].ver[][0])
  sort_order  INTEGER NOT NULL
) STRICT;

-- Langues jouables par jeu (vérifiées : boutique Nintendo, sites officiels, wikis).
-- Répond à « quels jeux ont l'espagnol d'Amérique latine ? ».
CREATE TABLE game_language (
  game_id     TEXT NOT NULL REFERENCES game(id),
  language_id TEXT NOT NULL REFERENCES language(id),
  since_date  TEXT,                -- ajout en cours de vie (ex. HOME 4.0.0, GO 2024)
  since_game_version TEXT,         -- ex. '4.0.0'
  PRIMARY KEY (game_id, language_id)
) STRICT;

-- Mises à jour logicielles des jeux (patchs qui modifient les données).
CREATE TABLE game_patch (
  game_id      TEXT NOT NULL REFERENCES game(id),
  patch        TEXT NOT NULL,      -- '3.0.1', '0.305.0'
  release_date TEXT,
  note         TEXT,
  PRIMARY KEY (game_id, patch)
) STRICT;

-- Pokédex régionaux / listes ('paldea', 'kitakami', 'lumiose', 'hyperspace'…).
CREATE TABLE pokedex (
  id         TEXT PRIMARY KEY,
  game_id    TEXT NOT NULL REFERENCES game(id),
  region_id  TEXT REFERENCES region(id),
  sort_order INTEGER NOT NULL,
  pokeapi_id INTEGER
) STRICT;

-- -----------------------------------------------------------------------------
-- 3. Types et efficacité
-- -----------------------------------------------------------------------------
CREATE TABLE type (
  id            TEXT PRIMARY KEY,  -- 'normal'..'fairy', 'stellar', 'unknown' (???)
  generation_id INTEGER REFERENCES generation(id),
  pokeapi_id    INTEGER,
  go_template   TEXT               -- 'POKEMON_TYPE_FIRE'
) STRICT;

-- Tables d'efficacité : 'gen1', 'gen2-5', 'gen6+', 'go' (multiplicateurs GO 1.6 / 0.625 / 0.390625).
CREATE TABLE type_chart (
  id    TEXT PRIMARY KEY,
  note  TEXT
) STRICT;

CREATE TABLE type_chart_game (      -- quel tableau s'applique à quel jeu
  game_id       TEXT PRIMARY KEY REFERENCES game(id),
  type_chart_id TEXT NOT NULL REFERENCES type_chart(id)
) STRICT;

CREATE TABLE type_efficacy (       -- seules les paires ≠ 1 sont stockées
  type_chart_id  TEXT NOT NULL REFERENCES type_chart(id),
  attacking_type TEXT NOT NULL REFERENCES type(id),
  defending_type TEXT NOT NULL REFERENCES type(id),
  factor         REAL NOT NULL,     -- 0, 0.5, 2 ; GO : 0.390625, 0.625, 1.6
  PRIMARY KEY (type_chart_id, attacking_type, defending_type)
) STRICT;

-- -----------------------------------------------------------------------------
-- 4. Espèces et formes
-- -----------------------------------------------------------------------------
CREATE TABLE growth_rate (
  id      TEXT PRIMARY KEY,         -- 'medium-slow'… (Pokédex : sp.gw)
  formula TEXT
) STRICT;

CREATE TABLE egg_group (
  id TEXT PRIMARY KEY               -- 'monster', 'dragon'…
) STRICT;

CREATE TABLE species (
  id               INTEGER PRIMARY KEY,  -- n° national (Pokédex : core.e[].id, sp/{id}.json)
  slug             TEXT NOT NULL UNIQUE, -- 'pikachu'
  generation_id    INTEGER NOT NULL REFERENCES generation(id),
  evolution_chain_id INTEGER,            -- FK vers evolution_chain (Pokédex : core.chains)
  growth_rate_id   TEXT REFERENCES growth_rate(id),
  gender_rate      INTEGER,              -- -1 asexué, sinon femelles en huitièmes (0..8)
  hatch_cycles     INTEGER,
  is_baby          INTEGER NOT NULL DEFAULT 0 CHECK (is_baby IN (0,1)),
  is_legendary     INTEGER NOT NULL DEFAULT 0 CHECK (is_legendary IN (0,1)),
  is_mythical      INTEGER NOT NULL DEFAULT 0 CHECK (is_mythical IN (0,1)),
  is_ultra_beast   INTEGER NOT NULL DEFAULT 0 CHECK (is_ultra_beast IN (0,1)),
  is_paradox       INTEGER NOT NULL DEFAULT 0 CHECK (is_paradox IN (0,1)),
  has_gender_differences INTEGER NOT NULL DEFAULT 0 CHECK (has_gender_differences IN (0,1))
  -- noms, catégorie (« Pokémon Souris »), étymologies : table translation
) STRICT;

CREATE TABLE species_egg_group (
  species_id   INTEGER NOT NULL REFERENCES species(id),
  egg_group_id TEXT NOT NULL REFERENCES egg_group(id),
  PRIMARY KEY (species_id, egg_group_id)
) STRICT;

CREATE TABLE pokedex_entry (       -- numéros régionaux
  pokedex_id TEXT NOT NULL REFERENCES pokedex(id),
  species_id INTEGER NOT NULL REFERENCES species(id),
  number     INTEGER NOT NULL,
  PRIMARY KEY (pokedex_id, species_id)
) STRICT;

-- Forme = toute variante qui peut différer par ses données OU son apparence.
-- id = clé du Pokédex actuel : '{n° national}' pour la forme par défaut,
-- '{n°}-{suffixe}' sinon ('6-mega-x', '19-alola', '25-partner-cap', '3-gmax',
-- '3-female'). Les costumes GO sont des formes de category 'go-costume'.
CREATE TABLE form (
  id            TEXT PRIMARY KEY,
  species_id    INTEGER NOT NULL REFERENCES species(id),
  slug          TEXT NOT NULL UNIQUE,        -- 'charizard-mega-x'
  category      TEXT NOT NULL CHECK (category IN (
                  'default','regional','mega','primal','gigantamax','alternate',
                  'gender','battle-only','cosmetic','totem','alpha-only','go-costume','event')),
  is_default    INTEGER NOT NULL CHECK (is_default IN (0,1)),
  is_battle_only INTEGER NOT NULL DEFAULT 0 CHECK (is_battle_only IN (0,1)),
  base_form_id  TEXT REFERENCES form(id),    -- méga / gigamax / costume → forme de base (Pokédex : mb)
  introduced_game_id TEXT REFERENCES game(id),
  sort_order    INTEGER NOT NULL,
  pokeapi_pokemon_id INTEGER,                -- ex. 10034 (Pokédex : hs / as)
  pokeapi_form_id    INTEGER,
  note          TEXT
) STRICT;
CREATE INDEX form_species ON form(species_id);

-- Données d'une forme dans un jeu (types, stats, taille…) : une ligne par jeu.
CREATE TABLE form_game (
  form_id       TEXT NOT NULL REFERENCES form(id),
  game_id       TEXT NOT NULL REFERENCES game(id),
  type1_id      TEXT NOT NULL REFERENCES type(id),
  type2_id      TEXT REFERENCES type(id),
  hp            INTEGER, atk INTEGER, def INTEGER,
  spa           INTEGER, spd INTEGER, spe INTEGER,  -- Gén. 1 : spa = spd = Spécial
  height_dm     INTEGER,
  weight_hg     INTEGER,
  base_exp      INTEGER,
  catch_rate    INTEGER,
  base_friendship INTEGER,
  ev_hp INTEGER, ev_atk INTEGER, ev_def INTEGER, ev_spa INTEGER, ev_spd INTEGER, ev_spe INTEGER,
  in_game_data  INTEGER NOT NULL DEFAULT 1 CHECK (in_game_data IN (0,1)), -- présente dans les données du jeu
  extra         TEXT CHECK (extra IS NULL OR json_valid(extra)), -- ex. Légendes : spécimens Baron
  PRIMARY KEY (form_id, game_id)
) STRICT;
CREATE INDEX form_game_game ON form_game(game_id);

-- -----------------------------------------------------------------------------
-- 5. Talents et objets
-- -----------------------------------------------------------------------------
CREATE TABLE ability (
  id            INTEGER PRIMARY KEY, -- id Pokédex/PokeAPI (ref.ab) ; index des jeux dans external_id
  slug          TEXT NOT NULL UNIQUE,
  generation_id INTEGER REFERENCES generation(id)
  -- nom et descriptions par jeu : translation (field 'name', 'flavor', 'effect')
) STRICT;

CREATE TABLE form_ability (
  form_id    TEXT NOT NULL REFERENCES form(id),
  game_id    TEXT NOT NULL REFERENCES game(id),
  slot       TEXT NOT NULL CHECK (slot IN ('1','2','hidden')),
  ability_id INTEGER NOT NULL REFERENCES ability(id),
  PRIMARY KEY (form_id, game_id, slot)
) STRICT;

CREATE TABLE item (
  id           INTEGER PRIMARY KEY,  -- id PokeAPI (les index internes varient selon le jeu → external_id)
  slug         TEXT NOT NULL UNIQUE,
  category     TEXT,                 -- 'mega-stone', 'evolution', 'tm', 'berry', 'held'…
  go_template  TEXT                  -- ex. 'ITEM_SUN_STONE'
) STRICT;

CREATE TABLE item_game (             -- objet présent dans un jeu (+ prix, CT…)
  item_id INTEGER NOT NULL REFERENCES item(id),
  game_id TEXT NOT NULL REFERENCES game(id),
  game_index INTEGER,                -- index interne du jeu
  price   INTEGER,
  extra   TEXT CHECK (extra IS NULL OR json_valid(extra)),
  PRIMARY KEY (item_id, game_id)
) STRICT;

CREATE TABLE form_held_item (        -- objets tenus à l'état sauvage
  form_id    TEXT NOT NULL REFERENCES form(id),
  version_id TEXT NOT NULL REFERENCES version(id),
  item_id    INTEGER NOT NULL REFERENCES item(id),
  rarity_pct INTEGER,
  PRIMARY KEY (form_id, version_id, item_id)
) STRICT;

-- -----------------------------------------------------------------------------
-- 6. Capacités (par jeu) et movesets
-- -----------------------------------------------------------------------------
CREATE TABLE move (
  id            INTEGER PRIMARY KEY,  -- n° officiel (= PokeAPI, Pokédex : moves.json)
  slug          TEXT NOT NULL UNIQUE,
  generation_id INTEGER REFERENCES generation(id),
  kind          TEXT NOT NULL DEFAULT 'normal' CHECK (kind IN ('normal','z','max','gmax','shadow'))
) STRICT;

-- Valeurs d'une capacité dans un jeu (elles changent : Puissance, Précision, PP…).
CREATE TABLE move_game (
  move_id       INTEGER NOT NULL REFERENCES move(id),
  game_id       TEXT NOT NULL REFERENCES game(id),
  type_id       TEXT NOT NULL REFERENCES type(id),
  damage_class  TEXT NOT NULL CHECK (damage_class IN ('physical','special','status')),
  power         INTEGER,            -- NULL = « — » ; 1 = variable
  accuracy      INTEGER,            -- NULL = ne rate jamais
  pp            INTEGER,
  priority      INTEGER NOT NULL DEFAULT 0,
  effect_chance INTEGER,
  target        TEXT,               -- 'selected-pokemon', 'all-opponents'…
  makes_contact INTEGER CHECK (makes_contact IN (0,1)),
  is_usable     INTEGER NOT NULL DEFAULT 1 CHECK (is_usable IN (0,1)), -- 0 = capacité retirée (« ne peut pas être utilisée »)
  flags         TEXT CHECK (flags IS NULL OR json_valid(flags)),  -- ["sound","punch","protect"…]
  extra         TEXT CHECK (extra IS NULL OR json_valid(extra)),  -- Légendes Arceus : styles ; Z-A : recharge, portée…
  PRIMARY KEY (move_id, game_id)
) STRICT;

CREATE TABLE move_effect_stat (     -- variations de stats / altérations infligées, par jeu
  move_id    INTEGER NOT NULL,
  game_id    TEXT NOT NULL,
  target     TEXT NOT NULL CHECK (target IN ('user','target')),
  effect     TEXT NOT NULL,         -- 'atk','def',…,'burn','paralysis','flinch'
  amount     INTEGER,               -- crans (±1..±6) ou NULL pour une altération
  chance_pct INTEGER,
  PRIMARY KEY (move_id, game_id, target, effect),
  FOREIGN KEY (move_id, game_id) REFERENCES move_game(move_id, game_id)
) STRICT;

CREATE TABLE learn_method (
  id TEXT PRIMARY KEY  -- 'level-up','machine','egg','tutor','evolution','reminder','event',
                       -- 'form-change','mastery'(Légendes Arceus),'plus'(Z-A),'stadium-surfing-pikachu'…
) STRICT;

-- CT / CS / DT / CT Z-A : numéro par jeu (Pokédex : tm.json « CT108 »).
CREATE TABLE machine (
  game_id  TEXT NOT NULL REFERENCES game(id),
  label    TEXT NOT NULL,           -- 'TM108', 'TR12', 'HM03' (libellé neutre ; noms localisés via translation)
  move_id  INTEGER NOT NULL REFERENCES move(id),
  item_id  INTEGER REFERENCES item(id),
  PRIMARY KEY (game_id, label)
) STRICT;

CREATE TABLE learnset (
  form_id      TEXT NOT NULL REFERENCES form(id),
  game_id      TEXT NOT NULL REFERENCES game(id),
  move_id      INTEGER NOT NULL REFERENCES move(id),
  method_id    TEXT NOT NULL REFERENCES learn_method(id),
  level        INTEGER NOT NULL DEFAULT 0,  -- 0 si sans objet ; 1 + is_evolution… selon méthode
  version_id   TEXT REFERENCES version(id), -- NULL = toutes les versions du jeu (ex. tuteurs exclusifs)
  sort_order   INTEGER NOT NULL DEFAULT 0,  -- ordre d'apprentissage au même niveau
  extra        TEXT CHECK (extra IS NULL OR json_valid(extra)), -- Légendes : niveau de maîtrise ; Z-A : coût Plus
  PRIMARY KEY (form_id, game_id, move_id, method_id, level)
) STRICT;
CREATE INDEX learnset_move ON learnset(move_id, game_id);

-- -----------------------------------------------------------------------------
-- 7. Évolutions
-- -----------------------------------------------------------------------------
CREATE TABLE evolution_chain (
  id            INTEGER PRIMARY KEY, -- = PokeAPI evolution-chain id (Pokédex : core.chains)
  baby_item_id  INTEGER REFERENCES item(id)
) STRICT;

CREATE TABLE evolution (
  id            INTEGER PRIMARY KEY,
  from_form_id  TEXT NOT NULL REFERENCES form(id),
  to_form_id    TEXT NOT NULL REFERENCES form(id),
  UNIQUE (from_form_id, to_form_id)
) STRICT;

-- Méthode d'évolution, qui peut varier selon le jeu (Pokédex : evo.json, variantes « v »).
CREATE TABLE evolution_method (
  evolution_id  INTEGER NOT NULL REFERENCES evolution(id),
  game_id       TEXT NOT NULL REFERENCES game(id),
  variant       INTEGER NOT NULL DEFAULT 1,  -- plusieurs méthodes possibles dans un même jeu
  trigger       TEXT NOT NULL CHECK (trigger IN ('level-up','use-item','trade','shed','spin','tower','three-critical-hits',
                  'take-damage','agile-style','strong-style','recoil-damage','walk','other','go-candy')),
  min_level     INTEGER,
  item_id       INTEGER REFERENCES item(id),
  held_item_id  INTEGER REFERENCES item(id),
  known_move_id INTEGER REFERENCES move(id),
  known_move_type_id TEXT REFERENCES type(id),
  location_id   TEXT,                        -- FK souple vers location(id)
  time_of_day   TEXT CHECK (time_of_day IN ('day','night','dusk','morning','evening')),
  gender        TEXT CHECK (gender IN ('male','female')),
  min_friendship INTEGER,
  min_affection INTEGER,
  conditions    TEXT CHECK (conditions IS NULL OR json_valid(conditions)), -- météo, stats relatives, console renversée…
  PRIMARY KEY (evolution_id, game_id, variant)
) STRICT;

-- -----------------------------------------------------------------------------
-- 8. Lieux et disponibilité
-- -----------------------------------------------------------------------------
-- Lieu (stable entre jeux : « Route 1 » de Kanto existe dans RB, FRLG, LGPE, HGSS…).
CREATE TABLE location (
  id         TEXT PRIMARY KEY,       -- 'kanto-route-1', 'paldea-south-province-area-one'
  region_id  TEXT REFERENCES region(id),
  pokeapi_id INTEGER
) STRICT;

-- Sous-zone (étage d'une grotte, secteur, antre, zone sauvage de Z-A…).
CREATE TABLE location_area (
  id          TEXT PRIMARY KEY,      -- 'mt-moon-b1f'
  location_id TEXT NOT NULL REFERENCES location(id),
  pokeapi_id  INTEGER
) STRICT;

CREATE TABLE location_game (         -- lieu présent dans un jeu
  location_id TEXT NOT NULL REFERENCES location(id),
  game_id     TEXT NOT NULL REFERENCES game(id),
  PRIMARY KEY (location_id, game_id)
) STRICT;

CREATE TABLE encounter_method (
  id TEXT PRIMARY KEY  -- 'walk','surf','old-rod','headbutt','sos','gift','static','raid-max','raid-tera',
                       -- 'outbreak','alpha','wild-zone','rift'(Z-A),'roaming'… (Pokédex : loc.m)
) STRICT;

CREATE TABLE encounter_condition (
  id TEXT PRIMARY KEY  -- 'time-night','weather-rain','season-winter','radio-off','slot2-firered','post-game'…
                       -- (Pokédex : loc.c)
) STRICT;

CREATE TABLE encounter (
  id            INTEGER PRIMARY KEY,
  form_id       TEXT NOT NULL REFERENCES form(id),
  version_id    TEXT NOT NULL REFERENCES version(id),
  area_id       TEXT NOT NULL REFERENCES location_area(id),
  method_id     TEXT NOT NULL REFERENCES encounter_method(id),
  min_level     INTEGER,
  max_level     INTEGER,
  rate_pct      REAL,                -- taux d'apparition si connu
  is_alpha      INTEGER NOT NULL DEFAULT 0 CHECK (is_alpha IN (0,1)),
  shiny_locked  INTEGER NOT NULL DEFAULT 0 CHECK (shiny_locked IN (0,1)),
  extra         TEXT CHECK (extra IS NULL OR json_valid(extra))
) STRICT;
CREATE INDEX encounter_form ON encounter(form_id, version_id);
CREATE INDEX encounter_area ON encounter(area_id);

CREATE TABLE encounter_condition_link (
  encounter_id INTEGER NOT NULL REFERENCES encounter(id) ON DELETE CASCADE,
  condition_id TEXT NOT NULL REFERENCES encounter_condition(id),
  PRIMARY KEY (encounter_id, condition_id)
) STRICT;

-- Comment obtenir une forme dans un jeu, au-delà des rencontres sauvages
-- (Pokédex : sp.pln, trade.json, « Hors dex »). 'npc-trade' : échange avec un
-- personnage du jeu (schéma 1.2.0, migration 0003). 'form-change' : forme obtenue en
-- changeant la forme d'un Pokémon obtenable dans la même version ; detail = type de
-- changement : gender, mega, primal, gigantamax, battle, item-or-action (schéma 1.3.0,
-- migration 0004).
CREATE TABLE availability (
  form_id    TEXT NOT NULL REFERENCES form(id),
  version_id TEXT NOT NULL REFERENCES version(id),
  status     TEXT NOT NULL CHECK (status IN ('wild','evolve','breed','gift','npc-trade','trade-version-exclusive',
                'transfer','event','unobtainable','storable-only','form-change')),
  detail     TEXT,                   -- clé de texte libre, traduite via translation (entity 'availability')
  in_regional_dex INTEGER CHECK (in_regional_dex IN (0,1)),
  PRIMARY KEY (form_id, version_id, status)
) STRICT;

-- Chromatiques : taux et verrous par jeu (Pokédex : shiny.json).
CREATE TABLE shiny_rule (
  game_id    TEXT NOT NULL REFERENCES game(id),
  method     TEXT NOT NULL,          -- 'base','masuda','charm','outbreak','sandwich-lvl3'…
  odds       TEXT NOT NULL,          -- '1/4096'
  conditions TEXT CHECK (conditions IS NULL OR json_valid(conditions)),
  PRIMARY KEY (game_id, method)
) STRICT;

CREATE TABLE shiny_lock (
  form_id TEXT NOT NULL REFERENCES form(id),
  game_id TEXT NOT NULL REFERENCES game(id),
  note    TEXT,
  PRIMARY KEY (form_id, game_id)
) STRICT;

-- -----------------------------------------------------------------------------
-- 9. Pokémon GO
-- -----------------------------------------------------------------------------
CREATE TABLE go_cp_multiplier (      -- CPM par niveau (1 à 55, demi-niveaux)
  level REAL PRIMARY KEY,
  cpm   REAL NOT NULL
) STRICT;

-- Stats et paramètres GO d'une forme, versionnés dans le temps (ajustements de stats).
CREATE TABLE go_pokemon (
  form_id        TEXT NOT NULL REFERENCES form(id),
  valid_from     TEXT NOT NULL,       -- date d'effet (YYYY-MM-DD)
  valid_to       TEXT,                -- NULL = en vigueur
  template_id    TEXT,                -- 'V0006_POKEMON_CHARIZARD'
  base_atk       INTEGER NOT NULL,
  base_def       INTEGER NOT NULL,
  base_sta       INTEGER NOT NULL,
  type1_id       TEXT NOT NULL REFERENCES type(id),
  type2_id       TEXT REFERENCES type(id),
  buddy_km       REAL,
  candy_to_evolve INTEGER,
  third_move_stardust INTEGER,
  third_move_candy    INTEGER,
  purify_stardust INTEGER,
  purify_candy    INTEGER,
  base_capture_rate REAL,
  base_flee_rate    REAL,
  extra          TEXT CHECK (extra IS NULL OR json_valid(extra)), -- énergie méga, Dynamax…
  is_tradable    INTEGER CHECK (is_tradable IN (0,1)),      -- 1.4.0 : GAME_MASTER isTradable (absent = 0)
  is_transferable INTEGER CHECK (is_transferable IN (0,1)), -- 1.4.0 : GAME_MASTER isTransferable (absent = 0)
  PRIMARY KEY (form_id, valid_from)
) STRICT;

-- Sorties GO par variante (normale, chromatique, Obscur, Dynamax, Gigamax, costume…).
CREATE TABLE go_release (
  form_id     TEXT NOT NULL REFERENCES form(id),
  variant     TEXT NOT NULL CHECK (variant IN ('normal','shiny','shadow','shadow-shiny','purified',
                'dynamax','gigantamax','dynamax-shiny','gigantamax-shiny','mega','lucky-only')),
  released_on TEXT,                   -- NULL = pas encore sortie
  methods     TEXT CHECK (methods IS NULL OR json_valid(methods)), -- ["wild","raid","egg","research","rocket"…]
  is_regional INTEGER NOT NULL DEFAULT 0 CHECK (is_regional IN (0,1)),
  region_note TEXT,
  release_status TEXT CHECK (release_status IN ('released','not-released')), -- 1.4.0 : 'released' + released_on NULL = sorti, date non vérifiée
  PRIMARY KEY (form_id, variant)
) STRICT;

CREATE TABLE go_move (
  id         TEXT PRIMARY KEY,        -- 'FIRE_SPIN_FAST', 'BLAST_BURN' (Pokédex : go.json moves)
  move_id    INTEGER REFERENCES move(id), -- capacité équivalente de la série principale
  kind       TEXT NOT NULL CHECK (kind IN ('fast','charged','max'))
) STRICT;

-- Valeurs PvE et PvP d'une attaque, versionnées dans le temps (rééquilibrages).
CREATE TABLE go_move_stats (
  go_move_id     TEXT NOT NULL REFERENCES go_move(id),
  valid_from     TEXT NOT NULL,
  valid_to       TEXT,
  type_id        TEXT NOT NULL REFERENCES type(id),
  pve_power      INTEGER,
  pve_energy     INTEGER,             -- gain (rapide) ou coût (chargée, négatif dans le GAME_MASTER)
  pve_duration_ms INTEGER,
  pve_damage_window_start_ms INTEGER,
  pve_damage_window_end_ms   INTEGER,
  pvp_power      INTEGER,
  pvp_energy     INTEGER,
  pvp_turns      INTEGER,             -- attaques rapides : durée en tours
  pvp_buffs      TEXT CHECK (pvp_buffs IS NULL OR json_valid(pvp_buffs)), -- {"chance":0.3,"self_atk":1…}
  PRIMARY KEY (go_move_id, valid_from)
) STRICT;

CREATE TABLE go_learnset (
  form_id    TEXT NOT NULL REFERENCES form(id),
  go_move_id TEXT NOT NULL REFERENCES go_move(id),
  status     TEXT NOT NULL CHECK (status IN ('normal','elite','legacy','shadow-only','purified-only','event')),
  valid_from TEXT NOT NULL DEFAULT '2016-07-06',
  valid_to   TEXT,
  PRIMARY KEY (form_id, go_move_id, valid_from)
) STRICT;

CREATE TABLE go_costume (            -- détails des costumes (la forme est dans form, category 'go-costume')
  form_id     TEXT PRIMARY KEY REFERENCES form(id),
  event_key   TEXT,                   -- 'Fall2019', 'Jan2020' (Pokédex : costumes.json x)
  first_seen  TEXT,
  shiny       INTEGER CHECK (shiny IN (0,1))
) STRICT;

-- Ajouts du schéma 1.4.0 (migration 0005)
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

-- Ajouts du schéma 1.9.0 (migration 0010, lot 4f) : niveaux de Méga et combats Max de GO
-- go_mega_level : MEGA_EVOLUTION_LEVEL_<n>[_V####_POKEMON_*] ; species_id NULL = gabarit générique.
-- go_max_type_move : BREAD_MOVE_MAPPING_SETTINGS ; go_max_form_move : SOURDOUGH_MOVE_MAPPING_SETTINGS
-- (emplacement a = attaque, b et c = remplacements optionnels) ; go_max_move_level :
-- BREAD_MOVE_LEVEL_SETTINGS_GROUP_* (coûts, pas de puissance) ; go_max_form : breadTierGroup ;
-- go_max_visual : BREAD_POKEMON_SCALING_SETTINGS (JSON brut). Attaques Max : go_move kind 'max'.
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

-- Saisons, coupes et calendrier de la Ligue de Combat (GAME_MASTER ; migration 0011, schéma 1.10.0).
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

-- -----------------------------------------------------------------------------
-- 10. Combats, raids et formats
-- -----------------------------------------------------------------------------
-- Constantes de combat par jeu (critique, STAB, Téra, météo…).
CREATE TABLE battle_constant (
  game_id TEXT NOT NULL REFERENCES game(id),
  key     TEXT NOT NULL,              -- 'crit_multiplier','stab','stab_tera_same','stage_multipliers','weather_boost_go'…
  value   TEXT NOT NULL,              -- nombre ou JSON
  unit    TEXT,
  note    TEXT,
  PRIMARY KEY (game_id, key)
) STRICT;

-- Effets de terrain : météo, champs, salles, Gravité… et leurs modificateurs.
CREATE TABLE field_effect (
  id   TEXT PRIMARY KEY,              -- 'rain','sun','sandstorm','snow','hail','electric-terrain','gravity','go-weather-windy'…
  kind TEXT NOT NULL CHECK (kind IN ('weather','terrain','room','other','go-weather'))
) STRICT;

CREATE TABLE field_effect_modifier (
  field_effect_id TEXT NOT NULL REFERENCES field_effect(id),
  game_id         TEXT NOT NULL REFERENCES game(id),
  target          TEXT NOT NULL,      -- 'type:fire', 'stat:spd:type:rock', 'move:solar-beam'…
  multiplier      REAL,
  note            TEXT,
  PRIMARY KEY (field_effect_id, game_id, target)
) STRICT;

-- --- Schéma 1.5.0 (migration 0006) : altérations, liens de capacités, effets de talents et d'objets ---
-- Altérations ----------------------------------------------------------------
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

-- Liens Z / Max / G-Max ------------------------------------------------------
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

-- Effets structurés des talents et des objets (option C, validée) ------------
-- Vocabulaire CONTRAINT par des CHECK, sans table de référence : codes d'effet,
-- déclencheur, cible, statistique, valeur numérique, unité et jeu. Aucune prose
-- copiée d'un wiki ; les descriptions de jeu restent dans translation (field
-- 'effect', textes du jeu). Un talent ou un objet dont l'effet ne se range pas
-- dans ce vocabulaire n'a pas de ligne (on n'invente pas de code).
-- Ces tables sont créées en 1.5.0 (remplies au lot 5e) ; 1.6.0 (migration 0007) y ajoute la condition structurée (condition_kind, condition_field_effect_id,
-- condition_ref, condition_value : voir db/migrations/0007_effect_condition.sql et docs/plan.md § 34).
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
  unit       TEXT CHECK (unit IS NULL OR unit IN ('multiplier','stages','fraction','percent','turns','flag')) ,
  condition_kind TEXT CHECK (condition_kind IS NULL OR condition_kind IN (
    'weather','terrain','move_category','move_type','effectiveness','hp_at_most','hp_at_least','species','form','holder_type','contact')),
  condition_field_effect_id TEXT REFERENCES field_effect(id),
  condition_ref TEXT,
  condition_value REAL CHECK (
    (condition_kind IS NULL AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind IN ('weather','terrain') AND condition_field_effect_id IS NOT NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind = 'move_category' AND condition_field_effect_id IS NULL AND condition_ref IN ('physical','special','status') AND condition_value IS NULL)
    OR (condition_kind = 'effectiveness' AND condition_field_effect_id IS NULL AND condition_ref IN ('super-effective','not-very-effective') AND condition_value IS NULL)
    OR (condition_kind IN ('move_type','holder_type','species','form') AND condition_field_effect_id IS NULL AND condition_ref IS NOT NULL AND condition_value IS NULL)
    OR (condition_kind IN ('hp_at_most','hp_at_least') AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value > 0 AND condition_value <= 1)
    OR (condition_kind = 'contact' AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL))) STRICT;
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
  unit    TEXT CHECK (unit IS NULL OR unit IN ('multiplier','stages','fraction','percent','turns','flag')) ,
  condition_kind TEXT CHECK (condition_kind IS NULL OR condition_kind IN (
    'weather','terrain','move_category','move_type','effectiveness','hp_at_most','hp_at_least','species','form','holder_type','contact')),
  condition_field_effect_id TEXT REFERENCES field_effect(id),
  condition_ref TEXT,
  condition_value REAL CHECK (
    (condition_kind IS NULL AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind IN ('weather','terrain') AND condition_field_effect_id IS NOT NULL AND condition_ref IS NULL AND condition_value IS NULL)
    OR (condition_kind = 'move_category' AND condition_field_effect_id IS NULL AND condition_ref IN ('physical','special','status') AND condition_value IS NULL)
    OR (condition_kind = 'effectiveness' AND condition_field_effect_id IS NULL AND condition_ref IN ('super-effective','not-very-effective') AND condition_value IS NULL)
    OR (condition_kind IN ('move_type','holder_type','species','form') AND condition_field_effect_id IS NULL AND condition_ref IS NOT NULL AND condition_value IS NULL)
    OR (condition_kind IN ('hp_at_most','hp_at_least') AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value > 0 AND condition_value <= 1)
    OR (condition_kind = 'contact' AND condition_field_effect_id IS NULL AND condition_ref IS NULL AND condition_value IS NULL))) STRICT;
CREATE UNIQUE INDEX item_effect_key ON item_effect(
  item_id, game_id, effect, trigger, target, IFNULL(stat,''), IFNULL(type_id,''), IFNULL(status_id,''));
CREATE INDEX item_effect_lookup ON item_effect(item_id, game_id);

-- Index de lecture -----------------------------------------------------------
CREATE INDEX status_condition_effect_game ON status_condition_effect(game_id);

-- Règles générales d'un palier de raid (étoiles SV, antre É/B, niveau GO, Combat Max GO).
CREATE TABLE raid_tier (
  game_id      TEXT NOT NULL REFERENCES game(id),
  tier         TEXT NOT NULL,         -- '5','6','7' ; GO : '1','3','5','mega','shadow-5','max-6'…
  kind         TEXT NOT NULL CHECK (kind IN ('max-raid','tera-raid','go-raid','go-max-battle','go-shadow-raid')),
  boss_level   INTEGER,
  boss_hp      INTEGER,               -- GO : PV du boss
  boss_cpm     REAL,                  -- GO
  time_limit_s INTEGER,
  rules        TEXT CHECK (rules IS NULL OR json_valid(rules)), -- boucliers, actions spéciales…
  PRIMARY KEY (game_id, tier, kind)
) STRICT;

-- Un boss précis (Pokédex : raids.json, raid-bosses.json, tera7.json).
CREATE TABLE raid_boss (
  id           INTEGER PRIMARY KEY,
  game_id      TEXT NOT NULL,
  tier         TEXT NOT NULL,
  kind         TEXT NOT NULL,
  form_id      TEXT NOT NULL REFERENCES form(id),
  version_id   TEXT REFERENCES version(id),   -- exclusivité de version
  location_id  TEXT REFERENCES location(id),  -- antre / lieu fixe
  tera_type_id TEXT REFERENCES type(id),
  is_gigantamax INTEGER NOT NULL DEFAULT 0 CHECK (is_gigantamax IN (0,1)),
  rate_pct     REAL,
  start_at     TEXT,                  -- événements datés (raids 7★, GO)
  end_at       TEXT,
  shiny_possible INTEGER CHECK (shiny_possible IN (0,1)),
  moves        TEXT CHECK (moves IS NULL OR json_valid(moves)),
  extra        TEXT CHECK (extra IS NULL OR json_valid(extra)), -- actions spéciales, récompenses
  FOREIGN KEY (game_id, tier, kind) REFERENCES raid_tier(game_id, tier, kind)
) STRICT;
CREATE INDEX raid_boss_form ON raid_boss(form_id);

-- Formats / règlements (Champions, séries classées SV, ligues GO).
CREATE TABLE battle_format (
  id         TEXT PRIMARY KEY,        -- 'champions-reg-a','sv-reg-h','go-great-league'
  game_id    TEXT NOT NULL REFERENCES game(id),
  start_date TEXT,
  end_date   TEXT,
  rules      TEXT CHECK (rules IS NULL OR json_valid(rules)) -- plafond PC, clauses, niveau…
) STRICT;

CREATE TABLE battle_format_form (
  format_id TEXT NOT NULL REFERENCES battle_format(id),
  form_id   TEXT NOT NULL REFERENCES form(id),
  allowed   INTEGER NOT NULL CHECK (allowed IN (0,1)),
  PRIMARY KEY (format_id, form_id)
) STRICT;

-- -----------------------------------------------------------------------------
-- 11. Cartes (liens externes et coordonnées, AUCUNE image stockée)
-- -----------------------------------------------------------------------------
CREATE TABLE game_map (
  id          TEXT PRIMARY KEY,       -- 'serebii-sv-paldea', 'pokepedia-za-illumis'
  game_id     TEXT NOT NULL REFERENCES game(id),
  source_id   TEXT NOT NULL,          -- FK vers source(id) (section 13)
  url         TEXT NOT NULL,          -- page de la carte sur le site source (jamais d'image copiée)
  width_px    INTEGER,                -- dimensions de référence de la carte source
  height_px   INTEGER,
  coord_system TEXT NOT NULL DEFAULT 'pixel-top-left' CHECK (coord_system IN ('pixel-top-left','normalized','game-units')),
  retrieved_at TEXT,
  note        TEXT
, parent_map_id TEXT REFERENCES game_map(id),   -- 1.11.0 (migration 0012) : carte qui contient celle-ci (intérieur, souterrain, étage) ; NULL = carte de région
  layer_kind TEXT CHECK (layer_kind IS NULL OR layer_kind IN ('region','interior','underground','floor','dlc')),
  layer_order INTEGER,                          -- rang d'affichage parmi les cartes d'un même parent (0 = base), pas une altitude
  origin_x REAL, origin_z REAL,                 -- coordonnées du jeu du pixel (0, 0) de l'image de référence
  units_per_px REAL) STRICT;                    -- unités du jeu par pixel (négatif = axe inversé) : px = (x - origin_x) / units_per_px, py = (y - origin_z) / units_per_px

CREATE TABLE map_position (
  map_id      TEXT NOT NULL REFERENCES game_map(id),
  location_id TEXT NOT NULL REFERENCES location(id),
  area_id     TEXT REFERENCES location_area(id),
  x           REAL,                   -- point (centre) …
  y           REAL,
  shape       TEXT CHECK (shape IS NULL OR json_valid(shape)), z REAL, -- … ou polygone [[x,y],…], ou enveloppe dérivée {"derived": "convex-hull", "ring": [[x,y],…]} (1.11.0)
                                      -- z (1.11.0, migration 0012) : altitude en unités du jeu ; carte 'game-units' : x = X, y = Z, z = Y du jeu
  PRIMARY KEY (map_id, location_id, area_id)
) STRICT;

-- Lien vérifié vers la page d'un lieu (ou une carte) sur un site source (1.7.0, migration 0008, phase 6).
-- Liens seulement : ni image, ni texte de wiki. Publié si l'URL répond 200 sans redirection (pas d'homonymie)
-- et si deux sources sur trois (Bulbapedia, Serebii, Poképédia) confirment la correspondance avec le lieu.
-- game_id NULL = page commune aux jeux du lieu. language_id : langue de la page.
CREATE TABLE location_link (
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
-- 1.8.0 (migration 0009) : unicité élargie à game_id ; ifnull(game_id, '') traite NULL et '' comme « aucun jeu »
-- (dans une contrainte UNIQUE, deux NULL sont distincts).
CREATE UNIQUE INDEX location_link_unique ON location_link (location_id, source_id, kind, language_id, url, ifnull(game_id, ''));
CREATE INDEX location_link_location ON location_link(location_id);
CREATE INDEX location_link_game ON location_link(game_id);

-- -----------------------------------------------------------------------------
-- 12. Traductions (générique) et identifiants externes
-- -----------------------------------------------------------------------------
-- Un texte = (entité, champ, langue[, jeu ou version]).
-- entity_type : 'species','form','move','ability','item','type','location','location_area',
--   'game','version','region','pokedex','nature','go_move','availability','machine'…
-- field : 'name','genus','flavor','effect','short_effect','form_name'…
-- Textes de jeu uniquement : aucune prose rédigée par un wiki (décision du 25/11/2026).
-- Les textes qui varient selon le jeu (descriptions, Pokédex) portent game_id
-- ou version_id ; NULL = texte commun à tous les jeux.
CREATE TABLE translation (
  entity_type TEXT NOT NULL,
  entity_id   TEXT NOT NULL,          -- id sérialisé en texte ('25', '6-mega-x', 'fire')
  field       TEXT NOT NULL,
  language_id TEXT NOT NULL REFERENCES language(id),
  game_id     TEXT REFERENCES game(id),
  version_id  TEXT REFERENCES version(id),
  text        TEXT NOT NULL,
  is_official INTEGER NOT NULL DEFAULT 1 CHECK (is_official IN (0,1)) -- 0 = traduction de fan (ex. jeux jamais sortis dans la langue)
) STRICT;
CREATE UNIQUE INDEX translation_key ON translation(
  entity_type, entity_id, field, language_id, IFNULL(game_id, ''), IFNULL(version_id, ''));
CREATE INDEX translation_search ON translation(language_id, field, text);

CREATE TABLE external_id (
  entity_type TEXT NOT NULL,
  entity_id   TEXT NOT NULL,
  system      TEXT NOT NULL,          -- 'pokeapi','showdown','bulbapedia','serebii','pokepedia','go-template','game-index:sv','pokedex-legacy'
  value       TEXT NOT NULL,
  PRIMARY KEY (entity_type, entity_id, system)
) STRICT;

-- Petites tables de référence complémentaires
CREATE TABLE nature (
  id         TEXT PRIMARY KEY,        -- 'adamant'
  increased  TEXT,                    -- 'atk'
  decreased  TEXT                     -- 'spa'
) STRICT;

-- -----------------------------------------------------------------------------
-- 13. Provenance, vérification, désaccords, journal
-- -----------------------------------------------------------------------------
-- Source = site ou extraction ; tier fixe la règle de résolution :
--   1 = données extraites des jeux (datamines publics, dumps de texte) → font foi
--   2 = encyclopédies de référence (Bulbapedia, Serebii, Poképédia…) → vote 2 sur 3
--   3 = amorçage / agrégateurs (PokeAPI, veekun) → jamais seuls pour « vérifié »
--   4 = officiel non extrait (pokemon.com, boutique Nintendo, communiqués)
CREATE TABLE source (
  id        TEXT PRIMARY KEY,         -- 'game-sv-dump','pokeminers-gm','bulbapedia','serebii','pokepedia','pokeapi'…
  name      TEXT NOT NULL,
  tier      INTEGER NOT NULL CHECK (tier BETWEEN 1 AND 4),
  base_url  TEXT,
  license   TEXT,                     -- 'CC BY-NC-SA 2.5', 'CC BY-NC-SA 3.0 FR', 'BSD-3' …
  note      TEXT
) STRICT;

-- Document précis consulté (page de wiki à une révision, fichier de dump à un commit…).
-- content_sha256 = empreinte du contenu utile : si elle ne change pas, rien n'est revérifié.
CREATE TABLE source_document (
  id             INTEGER PRIMARY KEY,
  source_id      TEXT NOT NULL REFERENCES source(id),
  locator        TEXT NOT NULL,       -- URL ou chemin dans le dump
  revision       TEXT,                -- oldid de wiki, commit git, version du jeu
  retrieved_at   TEXT NOT NULL,
  content_sha256 TEXT NOT NULL,
  UNIQUE (source_id, locator, content_sha256)
) STRICT;
CREATE INDEX source_document_locator ON source_document(source_id, locator, retrieved_at);

-- Citation : telle source dit telle valeur pour telle ligne / colonne.
CREATE TABLE citation (
  id              INTEGER PRIMARY KEY,
  table_name      TEXT NOT NULL,
  row_key         TEXT NOT NULL,      -- clé primaire en JSON : '["6-mega-x","sv"]' ; learnset : '[form,jeu,méthode]'
  column_name     TEXT NOT NULL DEFAULT '*',  -- '*' = la ligne entière (learnset : l'ensemble)
  document_id     INTEGER NOT NULL REFERENCES source_document(id),
  observed_value  TEXT,               -- valeur lue (normalisée) ; learnset : {"n": taille, "sha256": empreinte de l'ensemble lu}
  agrees          INTEGER NOT NULL CHECK (agrees IN (0,1)), -- 1 = conforme à la valeur retenue
  UNIQUE (table_name, row_key, column_name, document_id)
) STRICT;
CREATE INDEX citation_row ON citation(table_name, row_key);

-- Statut de vérification courant d'une donnée.
-- learnset (1.1.0) : une ligne par ensemble (forme × jeu × méthode), row_key = '["25","sv","machine"]',
-- column_name '*', value_sha256 = empreinte de la liste triée [move_id, level, version_id] de l'ensemble.
-- Les capacités en plus / en moins selon chaque source sont dans discrepancy.alternatives (missing / extra).
-- encounter (même convention A) : une ligne par ensemble (zone × version × méthode), row_key = '["viridian-forest","red","walk"]',
-- value_sha256 = empreinte de la liste triée [form_id, min_level, max_level, condition, shiny_locked, extra] ;
-- les sources de contrôle sont projetées sur (forme, niveau min, niveau max, condition) et leurs écarts notés (missing / extra).
CREATE TABLE verification (
  table_name     TEXT NOT NULL,
  row_key        TEXT NOT NULL,
  column_name    TEXT NOT NULL DEFAULT '*',
  status         TEXT NOT NULL CHECK (status IN (
                   'seeded',            -- importée d'une amorce, pas encore croisée
                   'game-data',         -- confirmée par extraction des jeux
                   'majority',          -- 2 sources sur 3 concordantes
                   'unanimous',         -- toutes les sources consultées concordent
                   'disputed',          -- désaccord non tranché (voir discrepancy)
                   'single-source',     -- une seule source existe (indiqué dans l'API)
                   'manual')),          -- tranchée à la main, justification dans discrepancy
  value_sha256   TEXT NOT NULL,       -- empreinte de la valeur retenue
  sources_fingerprint TEXT NOT NULL,  -- sha256 des content_sha256 cités (triés) : change ⇒ revérifier
  verified_at    TEXT NOT NULL,
  update_id      INTEGER REFERENCES update_log(id),
  PRIMARY KEY (table_name, row_key, column_name)
) STRICT;
CREATE INDEX verification_status ON verification(status);

-- Désaccords entre sources (gardés même une fois tranchés).
CREATE TABLE discrepancy (
  id            INTEGER PRIMARY KEY,
  table_name    TEXT NOT NULL,
  row_key       TEXT NOT NULL,
  column_name   TEXT NOT NULL DEFAULT '*',
  chosen_value  TEXT,
  rule          TEXT NOT NULL CHECK (rule IN ('game-data','majority','manual','open')),
  alternatives  TEXT NOT NULL CHECK (json_valid(alternatives)), -- [{"source":"serebii","value":"90","document_id":12},…]
  note          TEXT,
  opened_update_id INTEGER REFERENCES update_log(id),
  closed_update_id INTEGER REFERENCES update_log(id)
) STRICT;
CREATE INDEX discrepancy_row ON discrepancy(table_name, row_key);

-- Journal des mises à jour (une entrée par passage du pipeline).
CREATE TABLE update_log (
  id             INTEGER PRIMARY KEY,
  started_at     TEXT NOT NULL,
  finished_at    TEXT,
  kind           TEXT NOT NULL CHECK (kind IN ('weekly','release','correction','schema','initial')),
  trigger        TEXT,                -- 'Légendes Z-A 2.0.0', 'GAME_MASTER 2026-11-24', 'hebdo S48'
  data_version   TEXT NOT NULL,       -- ex. '2026.11.25' (données)
  schema_version TEXT NOT NULL,
  git_commit     TEXT,
  summary        TEXT,                -- résumé lisible (repris dans CHANGELOG.md)
  stats          TEXT CHECK (stats IS NULL OR json_valid(stats)) -- {"inserted":12,"updated":3,"verified":420,"disputed":1}
) STRICT;

CREATE TABLE update_log_item (
  update_id   INTEGER NOT NULL REFERENCES update_log(id),
  table_name  TEXT NOT NULL,
  row_key     TEXT NOT NULL,
  column_name TEXT NOT NULL DEFAULT '*',
  action      TEXT NOT NULL CHECK (action IN ('insert','update','delete','verify','dispute','resolve')),
  old_value   TEXT,
  new_value   TEXT,
  document_ids TEXT CHECK (document_ids IS NULL OR json_valid(document_ids)), -- [12,57]
  PRIMARY KEY (update_id, table_name, row_key, column_name, action)
) STRICT;

-- -----------------------------------------------------------------------------
-- 14. Vues utiles (exports et migration du Pokédex)
-- -----------------------------------------------------------------------------
-- Noms d'espèces dans les 10 langues, une colonne par langue.
CREATE VIEW v_species_names AS
SELECT s.id AS species_id,
  MAX(CASE WHEN t.language_id = 'ja'      THEN t.text END) AS ja,
  MAX(CASE WHEN t.language_id = 'ja-Latn' THEN t.text END) AS ja_latn,
  MAX(CASE WHEN t.language_id = 'en'      THEN t.text END) AS en,
  MAX(CASE WHEN t.language_id = 'fr'      THEN t.text END) AS fr,
  MAX(CASE WHEN t.language_id = 'de'      THEN t.text END) AS de,
  MAX(CASE WHEN t.language_id = 'it'      THEN t.text END) AS it,
  MAX(CASE WHEN t.language_id = 'es'      THEN t.text END) AS es,
  MAX(CASE WHEN t.language_id = 'es-419'  THEN t.text END) AS es_419,
  MAX(CASE WHEN t.language_id = 'ko'      THEN t.text END) AS ko,
  MAX(CASE WHEN t.language_id = 'zh-Hans' THEN t.text END) AS zh_hans,
  MAX(CASE WHEN t.language_id = 'zh-Hant' THEN t.text END) AS zh_hant
FROM species s
LEFT JOIN translation t
  ON t.entity_type = 'species' AND t.entity_id = CAST(s.id AS TEXT)
 AND t.field = 'name' AND t.game_id IS NULL AND t.version_id IS NULL
GROUP BY s.id;

-- Données à revérifier : documents dont l'empreinte a changé depuis la vérification.
-- (Le pipeline calcule le nouveau sources_fingerprint et compare ; cette vue liste
--  les lignes jamais croisées ou en désaccord.)
CREATE VIEW v_needs_review AS
SELECT table_name, row_key, column_name, status, verified_at
FROM verification
WHERE status IN ('seeded','disputed');

-- Résumé de vérification par table (pour le journal et la page « état des données »).
CREATE VIEW v_verification_summary AS
SELECT table_name, status, COUNT(*) AS n
FROM verification
GROUP BY table_name, status;

-- « Obtenable » par jeu (1.12.0, migration 0013) : form_game dit seulement que la forme est présente dans les données du jeu ;
-- l'obtention se lit dans availability. obtainable = 1 si la forme a au moins un statut autre que 'unobtainable' dans une version
-- du jeu (une version DLC compte le jeu de base et les DLC précédents, comme availability), 0 sinon ; NULL quand availability ne
-- couvre pas du tout le jeu (frlgsw : aucune ligne de disponibilité).
CREATE VIEW v_form_game_obtainable AS
SELECT fg.form_id, fg.game_id,
  CASE WHEN c.game_id IS NULL THEN NULL
       ELSE EXISTS (SELECT 1 FROM availability a JOIN version v ON v.id = a.version_id
                    WHERE a.form_id = fg.form_id AND v.game_id = fg.game_id AND a.status <> 'unobtainable') END AS obtainable
FROM form_game fg
LEFT JOIN (SELECT DISTINCT v.game_id FROM availability a JOIN version v ON v.id = a.version_id) c ON c.game_id = fg.game_id;
