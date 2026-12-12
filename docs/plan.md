# pokedata — plan de projet

Base de données Pokémon indépendante et réutilisable, qui deviendra aussi la source unique et vérifiée du Pokédex (sigjouea.github.io/pokedex).
Statut : **validé le 25/11/2026** (plan et schéma 1.0.0) ; schéma **1.1.0** validé le 26/11/2026 (options A + B de la section 18, migration 0002) ; schéma **1.2.0** validé le 26/11/2026 (statut de disponibilité `npc-trade`, migration 0003, section 21) ; schéma **1.3.0** validé le 26/11/2026 (statut de disponibilité `form-change`, migration 0004, section 22). Décisions prises : identifiants du Pokédex dans les adresses de l'API, alias lisibles en plus (option A) ; textes rédigés par les wikis **exclus** de la base. Phase 1 publiée (section 16), phase 1b publiée (section 17), phase 2 publiée sans les movesets (section 18), movesets publiés en phase 2b (section 19).

---

## 1. Principes

| Principe | Conséquence concrète |
|---|---|
| Les données extraites des jeux font foi | Chaque valeur cite sa source ; une extraction de jeu l'emporte sur les wikis. |
| Sinon, majorité 2 sur 3 | Bulbapedia, Serebii, Poképédia (et d'autres si besoin) ; l'écart est conservé dans `discrepancy`. |
| Pas de revérification en boucle | Une donnée vérifiée garde l'empreinte (sha256) de ses sources ; on ne la recontrôle que si cette empreinte change. |
| Vérifier avant de présenter | Pas de champ « non vérifié » publié quand un croisement est possible ; `single-source` seulement quand une seule source existe. |
| Gratuit, sans serveur | SQLite + JSON statiques sur GitHub Pages ; fichier `.sqlite` en pièce jointe de Release GitHub. |
| Aucun média copié | Ni sprites, ni cartes, ni cris : des liens et des coordonnées seulement. |

## 2. Choix clés (et options écartées)

1. **SQLite comme base, mais la source de vérité dans git est du texte.** `db/data/` contient une table par fichier (CSV trié, UTF-8). Le `.sqlite` et les JSON sont *construits* à partir de là.
   - Pourquoi : un binaire SQLite rend les diffs illisibles et alourdit l'historique à chaque mise à jour. Des CSV triés donnent des diffs relus en une seconde.
   - Écarté : commiter le `.sqlite` (diffs illisibles) ; Postgres/Supabase (il faudrait un serveur, donc des coûts) ; JSON comme source (trop de doublons et pas de contraintes).
2. **Une ligne par (entité, jeu)** pour les stats, types, talents, capacités et movesets.
   - Pourquoi : c'est explicite et simple à citer. Ça évite les pièges des plages « valable à partir de la génération N » avec Let's Go, Légendes Arceus, Z-A ou Champions.
   - Écarté : les plages de validité, plus compactes mais sources d'erreurs. Le volume reste faible : environ 1 500 formes × 30 jeux, soit moins de 50 000 lignes.
   - **Exception : GO.** Ses données changent dans le temps, pas d'un jeu à l'autre. Elles ont donc des dates `valid_from` / `valid_to`.
3. **Identifiants stables, repris de l'existant.**
   - N° national pour les espèces.
   - Ids du Pokédex / PokeAPI pour les capacités et les talents (pour les talents, l'index interne des jeux diverge à partir de 299 : il est rangé dans `external_id`, système `game-index`).
   - Clés du Pokédex actuel pour les formes (`6-mega-x`) et les jeux (`sv`, `za`).
   - Templates du GAME_MASTER pour les attaques GO.
   - Les autres systèmes (PokeAPI, Showdown, wikis, index internes des jeux) sont rangés dans `external_id`.
4. **Une seule table de traductions générique** : entité, champ, langue, avec un jeu ou une version en option. Elle couvre les 10 langues officielles et deux écritures auxiliaires (kanji, rōmaji).
   - Écarté : une colonne par langue dans chaque table (rigide, et la plupart des cellules seraient vides).
5. **Provenance générique.**
   - Chaque donnée est désignée par `(table_name, row_key, column_name)`, où `row_key` est sa clé en JSON.
   - Les tables `citation`, `verification`, `discrepancy` et `update_log` s'appliquent à toutes les données.
   - Écarté : des colonnes de source dans chaque table (insuffisant dès qu'on a 3 sources et un désaccord).
6. **Les calculs restent côté Pokédex.** Classements PvP, simulations de raids et PC max sont *calculés* à partir de la base ; ce ne sont pas des données sources. La base fournit les entrées : stats, CPM, attaques, tables de types.

## 3. Phases (dans l'ordre)

Chaque phase se termine par trois choses :
- un import vérifié ;
- un rapport de comparaison avec les données actuelles du Pokédex (`reports/compare-<domaine>.md`) ;
- une publication de l'API pour ce domaine.

La bascule du Pokédex vers la base, domaine par domaine, est faite côté Pokédex.

| # | Phase | Contenu | Sortie / critère de fin |
|---|---|---|---|
| 0 | Fondations | Validation du schéma, création du dépôt, licence, squelette du pipeline. Référentiels : langues, générations, régions, jeux, versions, `game_language`, types et tables d'efficacité, sources. | `make build` produit une base vide valide et une API d'index ; CI au vert. |
| 1 | Espèces et formes + noms multilingues | `species`, `form`, `form_game` (types, stats, taille, poids, EV, taux de capture), `form_ability`, `ability`, `pokedex`/`pokedex_entry`, `evolution*`, `egg_group`, `item` (de base). Noms, catégories, descriptions de talents et entrées du Pokédex en 10 langues. | 1 025 espèces et toutes leurs formes ; noms vérifiés dans chaque langue où ils existent. |
| 2 | Capacités et movesets | `move`, `move_game` (valeurs par jeu), `move_effect_stat`, `machine`, `learnset` (toutes méthodes, y compris maîtrise dans Légendes Arceus et Plus dans Z-A). Descriptions en 10 langues. | Comparaison avec `learn-index.json`, `moves.json` et `tm.json` du Pokédex. |
| 3 | Lieux et disponibilité | `location`, `location_area`, `encounter` (+ conditions), `availability` (évolution, échange, transfert, événement, hors dex), `form_held_item`, `shiny_rule`, `shiny_lock`. | Comparaison avec `loc.json`, `loc-index.json`, `trade.json`, `shiny.json` et `sp.pln`. |
| 4 | Pokémon GO | `go_pokemon`, `go_move` / `go_move_stats` (PvE et PvP), `go_learnset` (attaques élite et legacy), `go_release` (chromatique, Obscur, Dynamax, Gigamax…), `go_costume`, `go_cp_multiplier`, boss de raid GO. | Comparaison avec `go.json`, `pvp-moves.json`, `costumes.json`, `shadow.json` et `raid-bosses.json`. |
| 5 | Combat et raids | `battle_constant`, `field_effect*`, `raid_tier`, `raid_boss` (Dynamax, Téracristal dont 7★, raids GO, Combats Max), `battle_format` (Champions, séries SV, ligues GO). | Comparaison avec `raids.json`, `tera7.json`, `boss-schedule.json` et la logique météo/terrains de la v60.40. |
| 6 | Cartes | `game_map` (liens vers les cartes de Serebii, Bulbapedia, Poképédia…) et `map_position` (coordonnées ou polygone de chaque lieu, sur la carte de référence). | Au moins une carte référencée par jeu ; tous les lieux de la phase 3 positionnés. |

Les jeux sont tous traités dans chaque phase (de Rouge/Bleu à Champions, plus GO et HOME), en commençant par les plus récents.
Tant que le schéma ne change pas, chaque phase est publiée dès qu'elle est vérifiée.

## 4. Pipeline d'import

```
fetch → normalize → stage → crosscheck → resolve → load → export → publish
```

1. **fetch** (`scripts/fetch/*`) : télécharge chaque source dans `cache/` (non suivi par git), avec l'URL, la révision et le sha256 du contenu (`source_document`). Il est poli avec les wikis : API MediaWiki, cache local, débit limité, User-Agent identifiable.
2. **normalize** : convertit chaque source vers les ids et unités du schéma (dm, hg, slugs). Les tables de correspondance de noms passent par `external_id`.
3. **stage** : une base temporaire par source, avec le même schéma.
4. **crosscheck** : compare les valeurs champ par champ et écrit une `citation` par source consultée.
5. **resolve** : applique les règles de la section 5 et écrit `verification` et, s'il y a lieu, `discrepancy`.
6. **load** : écrit dans `db/data/*.csv` (tri stable), puis construit `build/pokedata.sqlite`.
7. **export** : génère `api/v1/**` (JSON stable : clés triées, sans horodatage dans les fichiers de données) et les index.
8. **publish** : commit, tag et Release (fichier `.sqlite`), déploiement Pages. Seulement pour les ajouts ou corrections vérifiés, ou une fois l'accord obtenu pour une structure ou un gros ajout.

### Sources par rôle

| Rôle (tier) | Sources | Usage |
|---|---|---|
| 1 — extraction des jeux | Datamines publics : tables personnelles, learnsets, rencontres et textes multilingues des jeux Switch/3DS (dumps publiés par la communauté de datamining, données de PKHeX/pkNX consultées comme référence), **GAME_MASTER GO** (PokeMiners), données d'Ultra-Soleil/Lune et d'avant pour l'historique. | Font foi. |
| 2 — encyclopédies | **Bulbapedia** (CC BY-NC-SA 2.5), **Serebii** (tous droits réservés : faits seulement), **Poképédia** (CC BY-NC-SA 3.0 FR) ; en renfort : Pokémon GO Wiki, Pokewiki (DE), WikiDex (ES). | Vote 2 sur 3 quand aucune extraction n'existe ou pour la confirmer. |
| 3 — amorces | **PokeAPI / CSV veekun** (`pokeapi/data/v2/csv`, code BSD-3), **Pokémon Showdown** (MIT) pour les mécaniques. | Remplissage initial et correspondance des ids ; jamais suffisantes seules pour le statut « vérifié ». |
| 4 — officiel | pokemon.com, press.pokemon.com, boutique Nintendo (langues, dates), pokemongo.com (événements). | Dates, langues, annonces. |

**Décision validée : aucun texte rédigé par un wiki (prose, notes, étymologies, distributions) n'entre dans la base**, ni dans une table à part. On n'en tire que des faits (valeurs, appartenance à une catégorie). Les textes (noms, descriptions) viennent uniquement des jeux (`translation` ne contient que des textes de jeu).

## 5. Règles de résolution des conflits

Pour chaque donnée, dans l'ordre :
1. **Une extraction de jeu existe** → elle fait foi (`status = game-data`). Si un wiki dit autre chose, l'écart est noté dans `discrepancy` (`rule = game-data`), sans bloquer.
2. **Sinon, au moins 2 sources concordantes dont une de rang 1–2** → `majority` (ou `unanimous` si toutes concordent ; en pratique « 2 sur 3 » quand 3 sources existent). La valeur minoritaire est conservée dans `discrepancy.alternatives`.
3. **Désaccord total ou égalité** → on cherche une quatrième source. Sinon `disputed` : non publié, signalé dans le journal.
4. **Une seule source existe** (événement récent, donnée confidentielle) → `single-source`, publié avec cette mention.
5. **Arbitrage manuel** (rare) → `manual`, avec justification écrite dans `discrepancy.note`.
6. **Valeurs différentes selon le jeu** : ce n'est pas un conflit. On garde une ligne par jeu, ou par période pour GO.
7. **Normalisation avant comparaison** : unités, arrondis, typographie (apostrophes ’ et ', espaces fines). Une différence purement typographique ne compte pas comme désaccord.

## 6. Vérification, empreintes et journal

- Une ligne de `verification` par ligne de données (ou par groupe de colonnes), sauf `learnset` (schéma 1.1.0) : une ligne par ensemble forme × jeu × méthode (section 19).
- `source_document.content_sha256` = empreinte de la partie utile du document (section de page, ligne de table du dump), pas de la page entière. On ignore ainsi le bruit : publicités, compteurs, mise en page.
- `verification.sources_fingerprint` = sha256 des empreintes citées, triées. Chaque semaine, le pipeline recalcule les empreintes. **Seules les données dont l'empreinte a changé sont recroisées**, plus les nouvelles données et celles en statut `seeded` ou `disputed`.
- `update_log` contient une entrée par passage : date, type (`weekly`, `release`, `correction`, `schema`), déclencheur (ex. « Z-A 2.0.0 »), version des données, commit et statistiques.
- `update_log_item` détaille chaque ajout, modification ou vérification, avec les documents utilisés.
- `CHANGELOG.md` et `api/v1/meta/changelog.json` sont générés depuis `update_log` : ce qui a été vérifié, d'après quelles sources.

## 7. Structure du dépôt `SIGjoueA/pokedata`

```
pokedata/
├── README.md               présentation, usage de l'API, mention légale
├── LICENSE                 MIT (code)
├── NOTICE.md               « Projet de fans non officiel. Pokémon © Nintendo, Creatures, GAME FREAK, The Pokémon Company. »
├── CHANGELOG.md            généré depuis update_log
├── db/
│   ├── schema.sql          schéma (source de vérité de la structure)
│   ├── migrations/         0001_init.sql, 0002_….sql
│   └── data/               une table = un CSV trié (source de vérité des données) ;
│                           verification/ et citation/ : un CSV par table décrite (schéma 1.1.0)
├── scripts/
│   ├── fetch/              fetch_sources.py, showdown_species.mjs, pkhex_dumper/ (C#, .NET 10)
│   ├── common.py, reference.py   utilitaires, référentiels (langues, jeux, versions, sources…)
│   ├── import_data.py      normalisation, croisement, règles de la section 5 → db/data/*.csv
│   ├── build_sqlite.py     CSV → build/pokedata.sqlite
│   ├── export_api.py       SQLite → site/api/v1/**
│   ├── compare_pokedex.py  rapports de comparaison avec le Pokédex
│   └── changelog.py        update_log → CHANGELOG.md
├── tests/                  intégrité (FK, CHECK), échantillons dorés (Pikachu, Dracaufeu, Motisma…)
├── docs/                   page d'accueil et plan ; le site (site/, avec api/) est généré par le workflow
├── reports/                rapports de comparaison et de vérification
└── .github/workflows/      build et déploiement Pages à chaque push sur main (gratuit en dépôt public)
```

`cache/`, `build/` et `site/` ne sont pas suivis par git. Le pipeline est en Python (bibliothèque standard) ; Node.js ne sert qu'à lire les fichiers TypeScript de Showdown.
L'API générée est déployée par le workflow Pages, sans être commitée : cela évite des dizaines de milliers de fichiers modifiés dans l'historique.

## 8. API statique (GitHub Pages)

Base : `https://sigjouea.github.io/pokedata/api/v1/`. GitHub Pages renvoie `Access-Control-Allow-Origin: *` et compresse en gzip.

```
api/v1/
├── index.json                      versions (données, schéma), comptes, liens vers tout le reste
├── meta/{sources,changelog,languages,verification}.json
├── pokemon/index.json              liste légère : id, slug, formes, types, noms ×10
├── pokemon/{id}.json               espèce + formes + données par jeu (types, stats, talents, évolutions, n° régionaux)
├── pokemon/{id}/moves.json         movesets par jeu et méthode
├── pokemon/{id}/locations.json     rencontres et disponibilité par version
├── pokemon/{id}/go.json            stats GO, attaques, sorties, costumes
├── form/{form_id}.json             ex. form/6-mega-x.json
├── move/index.json · move/{id}.json        valeurs par jeu + textes
├── ability/index.json · ability/{id}.json
├── item/index.json · item/{id}.json
├── type/index.json · type/charts.json      tables gen1, gen2-5, gen6+, go
├── game/index.json · game/{game_id}.json   versions, langues, Pokédex régionaux, CT
├── game/{game_id}/pokedex.json             ordre régional + hors dex
├── location/{game_id}.json                 lieux du jeu + rencontres
├── go/{moves,pokemon,raids,cpm}.json
├── raid/{game_id}.json
├── map/{game_id}.json                      liens vers les cartes + coordonnées des lieux
├── search/{lang}.json                      index de recherche prêts : nom normalisé → entité (par langue)
└── download.json                           lien vers le dernier pokedata-<version>.sqlite(.gz) en Release
```

- Le `.sqlite` est publié en **pièce jointe de Release GitHub**, et non dans Pages : la limite est de 2 Go par fichier contre 100 Mo dans git, et le dépôt reste léger.
- `download.json` et `index.json` pointent vers la dernière version.
- Les fichiers de données ne contiennent pas la version : seul `index.json` la porte. Une mise à jour ne modifie ainsi que les fichiers réellement changés, ce qui préserve le cache du service worker du Pokédex.

## 9. Versionnement

- **API** : `/api/v1/` est figée pour sa structure. On n'y fait que des ajouts : nouveaux champs, nouveaux fichiers. Un changement cassant crée `/api/v2/`, et `/api/v1/` reste servie au moins 6 mois.
- **Schéma** : SemVer (`1.0.0`), dans `meta.schema_version`. Toute modification passe par `db/migrations/` et demande un accord (c'est un changement de structure).
- **Données** : version calendaire `AAAA.MM.JJ` (`.n` si plusieurs publications le même jour), avec un tag git `data-AAAA.MM.JJ` et une Release qui contient le `.sqlite`.

## 10. Rythme

- **Chaque semaine** (routine) : `fetch` des sources dont l'empreinte change, recroisement des seules données touchées, publication automatique des ajouts et corrections vérifiés, entrée dans le journal.
- **À chaque sortie** (jeu, DLC, grosse mise à jour, nouveau GAME_MASTER GO avec changement d'équilibrage) : passage `release` dès que les extractions ou les wikis sont à jour. Les gros ajouts (nouveau jeu complet) attendent un accord avant publication.
- **Surveillance** : notes de patch officielles, dépôt GAME_MASTER, journaux de modifications récents des wikis (pages suivies).

## 11. Langues

10 langues officielles : `ja`, `en`, `fr`, `de`, `it`, `es` (Espagne), `es-419` (Amérique latine), `ko`, `zh-Hans`, `zh-Hant`.
Plus deux écritures auxiliaires non officielles :
- `ja-Jpan` : mode kanji des jeux ;
- `ja-Latn` : rōmaji, utilisé par la recherche du Pokédex.

La table `game_language` indique les langues réellement jouables dans chaque jeu. Par exemple, GO n'a pas le chinois simplifié et les vieux jeux n'ont pas le coréen. Un texte n'est donc attendu que là où il existe.

### Espagnol d'Amérique latine : liste vérifiée (au 25/11/2026)

Dans le périmètre (série principale, Légendes, GO, HOME, Champions), seuls ces jeux ont l'espagnol d'Amérique latine comme langue de jeu :

| Jeu | Depuis | Sources |
|---|---|---|
| **Pokémon GO** | v0.305.0 : déploiement à partir du 18 mars 2024 (Mexique), puis le 19 avril 2024 partout ; annonce officielle en mai 2024 | Bulbapedia, « Pokémon in Latin America » et « Pokémon GO » (langues : « Latin American Spanish since May 2024 ») |
| **Légendes Pokémon : Z-A** (Switch et Switch 2) | sortie, 16 oct. 2025 — premier jeu de la série principale avec cette traduction | Communiqué TPCi du 27/02/2025 (press.pokemon.com) ; pokemon.com/el (« el primer título… en español latinoamericano ») ; boutique Nintendo Mexique (`supportedLanguages` : « Latin American Spanish ») ; Bulbapedia |
| **Z-A : Méga-Dimension** (DLC) | 10 déc. 2025 | Hérite des langues de Z-A (contenu additionnel du même jeu). Non vu explicitement sur une fiche : à confirmer à l'extraction des textes. |
| **Pokémon Champions** (Switch, iOS, Android) | sortie : 8 avr. 2026 sur Switch (7 avr. en Amérique), 17 juin 2026 sur mobile | Communiqué TPCi du 27/02/2025 ; Bulbapedia (« playable in ten languages… European and Latin American Spanish ») ; boutique Nintendo Mexique |
| **Pokémon HOME** | version 4.0.0, 2 avr. 2026 | Bulbapedia, « Pokémon HOME » (notes de version : « Compatibility with Latin American Spanish ») ; boutique Nintendo Mexique |

N'ont **pas** l'espagnol d'Amérique latine :
- Écarlate/Violet et ses DLC, Légendes Arceus : la boutique Nintendo liste 9 langues sans lui ;
- Diamant Étincelant/Perle Scintillante, Épée/Bouclier, Let's Go et tous les jeux plus anciens ;
- Rouge Feu/Vert Feuille sur Switch (2026) : ce sont les ROM GBA d'origine, vendues par langue (japonais, anglais, français, espagnol d'Espagne, allemand, italien ; tableau Bulbapedia).

Hors périmètre, pour information : Pokémon UNITE ne l'a pas (Bulbapedia) ; TCG Pocket est exclu.
PokeAPI a désormais un code de langue `es-419`, utilisable comme amorce, mais pas comme preuve.

URL consultées :
- https://press.pokemon.com/en/POKEMON-EXPANDS-ENTERTAINMENT-OFFERINGS-WITH-NEW-WAYS-TO-PLAY-IN-THE-P
- https://www.pokemon.com/el/videojuegos-pokemon/leyendas-pokemon-z-a
- https://www.nintendo.com/es-mx/store/products/pokemon-legends-z-a-switch/ · …/pokemon-champions-switch/ · …/pokemon-home-switch/ · …/pokemon-scarlet-switch/ · …/pokemon-legends-arceus-switch/
- https://bulbapedia.bulbagarden.net/wiki/Pokémon_in_Latin_America · /wiki/Pokémon_HOME · /wiki/Pokémon_Champions · /wiki/Pokémon_GO · /wiki/Pokémon_FireRed_and_LeafGreen_Versions

## 12. Cartes

- `game_map` : une ligne par carte de référence et par site source. On stocke l'URL de la page (pas l'image), les dimensions de référence et le système de coordonnées.
- `map_position` : un point (x, y) ou un polygone par lieu ou sous-zone, mesuré sur la carte de référence.
- `location_link` (schéma 1.7.0, migration 0008, purement additive) : un lien vérifié par lieu, site source, type (`page`, `map` ou `interactive`) et langue, avec l'URL, le jeu si la page est propre à un jeu (sinon vide), le titre de la page et la date de contrôle (`checked_at`, UTC). Unicité sur (lieu, source, type, langue, URL), index sur le lieu et sur le jeu. Seul le lien est stocké : ni texte, ni image des wikis.
  - Ainsi, le Pokédex pourra plus tard afficher la carte depuis le site source (lien) ou une carte qu'il dessine lui-même.
  - Les coordonnées restent valables tant que la carte source ne change pas : son empreinte est suivie comme toute autre source.

## 13. Migration du Pokédex : points de correspondance

Analyse de `/workspace/pokedex/docs/data` (v60.40). Le schéma réutilise ses identifiants pour que la bascule se fasse sans table de traduction lourde.

| Pokédex actuel | Contenu | Correspondance pokedata |
|---|---|---|
| `core.e[].id`, `sp/{id}.json` | n° national | `species.id` (identique) |
| `core.e[].k` (`6`, `6-mega-x`, `3-female`, `25-partner-cap`, `3-gmax`) | clé de forme | `form.id` (identique) ; `e[].c` → `form.category` ; `e[].mb` → `form.base_form_id` |
| `core.mg` (`414-sandy` → `414`) | formes cosmétiques regroupées | `form.base_form_id` + `category='cosmetic'` |
| `e[].hs` / `e[].as` (ex. `10034`, `female/3`) | id PokeAPI / chemin du sprite HOME | `form.pokeapi_pokemon_id` ; chemin sprite → `external_id` (system `home-sprite`), aucune image stockée |
| `e[].n`, `en`, `ja`, `ro` | noms FR, EN, JA, rōmaji | `translation` (`fr`, `en`, `ja`, `ja-Latn`) ; `v_species_names` donne le même format à plat |
| `core.types` (`fire`…), `core.charts["1"…]` | types et tables d'efficacité par époque | `type.id` (identique) ; `type_chart` + `type_efficacy` |
| `core.games[].id` (`frlgsw`, `zadlc`, `za`, `svdisk`, `svmask`, `sv`, `la`, `bdsp`, … `rb`) | 28 jeux et DLC cumulatifs | `game.id` (identique) ; `base` → `game.base_game_id` ; `k` → `game.kind` ; `mv` → `game.pokeapi_version_group` ; on ajoute `go`, `home`, `champions` |
| `games[].ver` (`[40,"Écarlate"]`…) | ids PokeAPI des versions (1–53, y compris 50–53 pour les DLC Bouclier/Violet) | `version.pokeapi_id` |
| Listes « Méga-Dex Z-A », « Hors dex É/V », « Hors dex É/B » | listes calculées | non stockées comme jeux : dérivées de `availability` (`in_regional_dex = 0`) et de `form.category='mega'` |
| `dex/{game}.json` (`[espèce, forme, n°]`), `games[].dx` | Pokédex régionaux | `pokedex` + `pokedex_entry` |
| `sp.f[forme].ps` / `pa` / `av` | stats et talents passés, jeux de présence | `form_game` (une ligne par jeu) + `form_ability` |
| `moves.json` (clés 1–919) | capacités : nom FR, type, classe, puissance, précision, PP | `move.id` (identique) + `move_game` ; `desc.json.m` → `translation` (`flavor`) |
| `ref.ab`, `ref.it`, `ref.eg` | talents, objets (ids PokeAPI), groupes Œuf | `ability.id`, `item.id` (identiques), `egg_group.id` (`monster`, `water1`…) |
| `tm.json` (`{"4":"CT108"}` par jeu) | CT par jeu | `machine` (`label` neutre `TM108`, nom localisé dans `translation`) |
| `learn-index.json`, `sp.f.ls` | movesets par jeu | `learnset` (forme, jeu, capacité, méthode, niveau) |
| `evo.json`, `core.chains` | évolutions et variantes par jeu | `evolution` + `evolution_method` (par jeu) ; `evolution_chain.id` = PokeAPI |
| `loc.json` (`a` = noms de lieux FR, `m` = méthodes, `c` = conditions), `sp.f.en` | rencontres | `location` / `location_area` à **slugs stables** (le Pokédex utilise des noms FR, avec des doublons comme « Route 3 ») ; `encounter_method`, `encounter_condition` ; correspondance ancien nom → slug dans `external_id` (system `pokedex-legacy`). **Principal travail de migration.** |
| `loc-index.json`, `learn-index.json` | index inversés pour les filtres | à générer depuis l'API (`search/`, `location/{game}.json`) |
| `sp.pln`, `trade.json` | comment l'obtenir, exclusivités de version | `availability` (`status` + `detail` traduit) |
| `shiny.json` | taux et méthodes de chromatique par jeu, verrous | `shiny_rule`, `shiny_lock` |
| `sp.f.go` (`a/d/s`, `fm/cm`, `fe/ce`, `th`, `shm/pum`, `sh`), `e[].go`, `e[].dmx` | données GO | `go_pokemon`, `go_learnset` (`fe`/`ce` → `elite`), `go_release` (dont `dynamax` à la date `dmx`) |
| `go.json.moves` (`FIRE_SPIN_FAST`…), `pvp-moves.json` | attaques GO PvE et PvP | `go_move.id` (identique) + `go_move_stats` (datée) |
| `costumes.json` (`1-fall2019`…) | costumes GO | `form` (`category='go-costume'`, même id) + `go_costume` ; les URL d'images restent côté Pokédex |
| `shadow.json`, `raid-bosses.json`, `boss-schedule.json`, `mega-energy.json` | Obscur, boss, calendrier, énergie Méga | `go_release`, `raid_boss`, `go_pokemon.extra` |
| `raids.json`, `tera7.json`, `gmax-moves.json` | raids Dynamax et Téracristal | `raid_tier`, `raid_boss`, `move.kind='gmax'` |
| `mega-stones.json` | Méga-Gemmes | `item` (`category='mega-stone'`) + lien vers la forme méga dans `evolution_method` (`conditions`) |
| `sp.ft`, `sp.fv`, `sp.gn` | entrées du Pokédex FR par version, catégorie | `translation` (`flavor`, par `version_id` ; `genus`) |
| `sp.ety`, `sp.evd`, notes de wiki | étymologies et distributions (prose Poképédia) | **hors base** (décision du 25/11/2026) : restent côté Pokédex |
| `rank-*.json`, `pvp.json`, `sim.js` | classements et simulations | restent dans le Pokédex (calculs) |
| `pocket.json`, `cries/`, `img/` | TCG Pocket, cris, images | hors périmètre (TCG Pocket exclu, aucun média) |

Les champs compacts du Pokédex (`gb`, `zb`, `gbk`, bitmasks…) seront recalculés au moment de l'import côté Pokédex, à partir de l'API.

## 14. Décisions prises (25/11/2026)

1. **Identifiants publics de l'API (figés pour toute la v1).**
   - Proposition : garder les clés du Pokédex actuel. Ce sont des n° pour les espèces (`pokemon/25.json`) et `n°-suffixe` pour les formes (`form/6-mega-x.json`), et les slugs courts du Pokédex pour les jeux (`sv`, `za`, `zadlc`).
   - Avantages : migration directe, URL courtes. Inconvénient : moins lisibles que des slugs anglais (`charizard-mega-x`), qui restent disponibles en alias dans `external_id` et dans les fichiers.
   - **Retenu (option A).** Les slugs anglais sont fournis en alias (`aliases` dans les fichiers, `external_id` dans la base).
2. **Prose des wikis (étymologies, notes de distribution).**
   - **Retenu : hors de la base.** Aucune table ne leur est consacrée ; `translation` ne contient que des textes de jeu. Le Pokédex garde ses étymologies de son côté.

Autres choix pris par défaut (modifiables) :
- tous les jeux dès chaque phase ;
- `.sqlite` en Release ;
- API non commitée ;
- rōmaji et kanji comme écritures auxiliaires.

## 15. Licence

- Code (scripts, schéma) : **MIT**.
- Données : projet de fans non officiel. Les noms, textes et données de jeu appartiennent à **Nintendo, Creatures Inc., GAME FREAK inc. et The Pokémon Company**. Cette mention figure dans `NOTICE.md`, `README.md`, `api/v1/index.json` et `meta` de la base.
- Les sources consultées sont créditées dans `meta/sources.json`. Aucune image, aucun son, aucune carte n'est copié.

## 16. Phase 1 : règles appliquées et reports

Règles précisées pendant l'implémentation (sans changement de structure) :
- **Entrée propre** : une forme sans entrée propre dans la table d'un jeu (elle partage celle de la forme de base) n'a pas de ligne pour ce jeu, sauf forme purement cosmétique ou forme par défaut de l'espèce.
- **Formes cosmétiques non énumérées par le jeu** (lettres de Zarbi avant la génération 5, formes femelles, combinaisons de Charmilly) : elles reprennent les données de la forme par défaut dans chaque jeu de leur génération d'introduction ou après, où l'espèce a des données (`extra.derived_from`).
- **Talents** : aucun talent dans Let's Go, Légendes Arceus et Légendes Z-A (le jeu n'en a pas ; les valeurs du fichier sont factices). Talent caché ignoré quand il est identique au talent 1 ou 2.
- **DLC** : les lignes des DLC (`swisle`, `swcrown`, `svmask`, `svdisk`, `zadlc`) et de `frlgsw` sont copiées du dernier patch du jeu de base (`extra.derived_from`) ; la distinction « présent dès le jeu de base / ajouté par le DLC » relève de la disponibilité (phase 3).
- **Gigamax** : copie des données de la forme de base dans Épée/Bouclier et ses DLC.
- **Générations 1–2** : types via la table interne des jeux GB ; EV absents avant la génération 3, bonheur absent en génération 1.
- **Deoxys** : Rouge Feu = Attaque, Vert Feuille = Défense, Émeraude = Vitesse (tables propres à chaque version).
- **Ids de talents** : numérotation Pokédex/PokeAPI ; les 4 variantes « Embody Aspect » du jeu sont fusionnées sous l'id 303 ; index du jeu dans `external_id`.
- **Nouvelles formes (données, pas structure)** : téracristal d'Ogerpon (`1017-*-tera`) et Seigneurs/Dames de Légendes Arceus (`59-lord`, `101-lord`, `549-lady`, `713-lord`, `900-lord`, catégorie `totem`).

Reporté :
- formes propres à GO (Mewtwo armuré, costumes) → phase 4 ; aucune ligne `form_game` pour Champions, HOME et GO (pas d'extraction de rang 1) ;
- noms des formes en 10 langues (seule une source de rang 3 existe) ;
- évolutions et Pokédex régionaux → phase 1b ; catégories (genus) et descriptions de talents → phase 1b ;
- types des formes de combat sans entrée propre dans les anciens jeux (Morphéo en génération 3, Ceriflor en génération 4, Silvallié en génération 7) ;
- forme « Légende » d'Arceus dans Légendes Arceus (non associée à une forme connue) ;
- tables des types → phase 5.

## 17. Phase 1b : règles appliquées et reports

Même structure (schéma 1.0.0), mêmes règles de vérification. Précisions :
- **Évolutions** : méthodes lues dans les arbres d'évolution des jeux (PKHeX, rang 1) par contexte de jeu, appliquées à chaque jeu du contexte où les deux formes ont une ligne `form_game` ; DLC et `frlgsw` reprennent leur jeu de base. Une ligne `evolution_method` par jeu et par variante. Les identifiants `evolution.id` sont stables d'une mise à jour à l'autre (relus dans `evolution.csv`).
  Correspondances : amitié → `conditions.high_friendship` ; lieux (pierre mousse, pierre glacée, champ magnétique, mont Lanakila…) → `conditions.location` (pas de table des lieux avant la phase 3) ; capacité connue → `conditions.known_move` jusqu'à la phase 2 (la table `move` n'existe pas encore), puis `known_move_id` ; Pancham → `conditions.party_type = dark`.
  Contrôle croisé pour Écarlate/Violet avec PokeAPI et Showdown sur une signature simplifiée (déclencheur, niveau, objet) ; les écarts sont notés, la donnée du jeu est retenue.
- **Chaînes** : familles reconstituées depuis les évolutions des jeux ; identifiant = chaîne PokeAPI. Phione/Manaphy et Meltan/Melmetal (évolution GO seulement) : deux familles dans les jeux pour une chaîne PokeAPI, écart noté.
- **Objets** : seuls les objets utilisés par les évolutions sont importés en 1b (id PokeAPI, correspondance par nom anglais du jeu, index du jeu dans `external_id`, noms en 10 langues).
- **Pokédex régionaux** : identifiants `{jeu}-{pokédex}` ; numéros = PKHeX (Épée/Bouclier et DLC, DEPS, Légendes Arceus, Écarlate/Violet et DLC) + PokeAPI + Bulbapedia ; un index 0 dans les tables du jeu signifie « pas de donnée », pas « absent ». Pour Légendes Z-A, l'index des tables (`DexIndex`) se répète entre espèces hors Pokédex : il n'est pas utilisé, les numéros viennent de PokeAPI + Bulbapedia (concordants). Les îles d'Alola ont chacune leur Pokédex.
- **Catégories** : texte complet de PokeAPI (« Pokémon Souris »), contrôlé contre la liste Bulbapedia (mot seul) après retrait de « Pokémon » / ポケモン / 포켓몬 / 寶可夢 / 宝可梦 ; en allemand, la terminaison de composition est ignorée (Drache ↔ Drachen-Pokémon). Le mot de la liste n'est jamais stocké. Les écarts (anciens noms marqués d'un astérisque, coquilles) sont notés et la catégorie n'est pas publiée.
- **Noms de formes** : publiés seulement quand le libellé PKHeX et le nom PokeAPI sont identiques (après normalisation NFKC). Les libellés PKHeX sont souvent abrégés (« Alola » contre « Forme d'Alola ») : la plupart des langues latines ne sont donc pas publiées.

Reporté :
- Pokédex de `frlgsw` (Kanto à 150 entrées dans le Pokédex actuel) et de Champions ;
- catégories en espagnol d'Amérique latine (pas de seconde source) ;
- noms de formes non concordants (≈ 2 750 couples forme × langue ; ≈ 1 200 publiés, surtout japonais, coréen et chinois) ;
- objets hors évolutions, objet d'incubation des bébés (`evolution_chain.baby_item_id`).

## 18. Phase 2 : règles appliquées, reports et décision sur les movesets

Même structure (schéma 1.0.0). Précisions :
- **Capacités** : id = index du jeu (= PokeAPI) ; génération = premier contexte de jeu où la capacité existe (PKHeX, concordant avec PokeAPI) ; `kind` z / max / gmax d'après Showdown. Noms : PKHeX (rang 1) + PokeAPI, suffixes « (P) / (S) » des capacités Z retirés.
- **Valeurs par jeu** (`move_game`), vérifiées par groupes de colonnes :
  - `type_pp` (type, PP) et `is_usable` (capacités retirées) : tables des jeux (PKHeX, rang 1), autres sources citées ;
  - `power` (catégorie, puissance, précision) : Serebii (rang 2, une page par génération), Poképédia (rang 2, valeurs actuelles = Écarlate/Violet), PokeAPI (valeurs actuelles corrigées par `move_changelog`), Showdown (mod du jeu). La ligne n'est publiée que si ce groupe est vérifié ;
  - `priority` : tableau de Bulbapedia par génération (rang 2) + Poképédia + PokeAPI + Showdown ;
  - générations 1 à 3 : la catégorie physique/spéciale dépend du type (statut d'après PokeAPI/Showdown) ; seuls puissance et précision sont comparés. Précisions de la génération 1 en x/256 arrondies (74,6 → 75) ; « 100 » des pages Serebii 1–3 pour une capacité sans test de précision lu comme « — » quand la page de la génération 4 l'indique ;
  - puissance variable ou dégâts fixes = NULL ; `target`, `makes_contact`, `flags`, `effect_chance` laissés vides (seules des sources de rang 3 existent).
- **CT / CS / DT** : listes des jeux (PKHeX) contrôlées par PokeAPI ; libellés à 3 chiffres pour Écarlate/Violet et Légendes Z-A (`TM001`) ; la liste de PKHeX pour Écarlate/Violet commence par un emplacement inutilisé (TM000), ignoré. Légendes Z-A : les 160 CT de la version à jour (DLC compris) sont rattachées à `za`. `item_id` laissé vide (objets CT non importés).
- **Descriptions de jeu** : anglais (PokeAPI + Serebii) et français (PokeAPI + Poképédia, jeux Switch) publiées par jeu seulement si les deux textes sont identiques ; pas de description dans les jeux de génération 1.
- **Évolutions** : `known_move_id` est rempli à partir de cette phase (au lieu de `conditions.known_move`).

Reporté :
- valeurs par jeu pour Let's Go, DEPS, Légendes Arceus et Légendes Z-A (aucune source de rang 2 lue ; PKHeX ne donne que type et PP) ;
- ≈ 160 lignes capacité × jeu où les sources ne concordent pas (dégâts fixes affichés comme puissance, « 100 » contre « — », capacités Z) ;
- descriptions dans les 8 autres langues (une seule source de rang 3, PKHeX n'expose pas ces textes) ;
- `target`, contact, drapeaux, probabilité d'effet ; objets CT.

**Movesets : décision prise le 26/11/2026 — options A + B retenues, publiés en phase 2b (section 19).** Constat d'origine : L'extraction des jeux donne ≈ 614 000 lignes `learnset` (≈ 14 Mo en CSV, 32 000 ensembles forme × jeu × méthode). Avec la règle actuelle (une ligne de `verification` par ligne de données, citations par source), il faudrait ≈ 125 Mo de `verification.csv` et ≈ 100–150 Mo de `citation.csv`, au-delà de la limite de 100 Mo par fichier de GitHub ; après la phase 2, `verification.csv` fait déjà ≈ 36 Mo et `citation.csv` ≈ 33 Mo (alerte GitHub à 50 Mo). Options :
- **A (recommandée)** : vérification par ensemble — `row_key` = `[form_id, game_id, method_id]`, `column_name = '*'`, `value_sha256` = empreinte de la liste triée (capacité, niveau) ; citations au même niveau avec l'empreinte de l'ensemble observé par chaque source ; les écarts détaillés (capacités en plus ou en moins) dans `discrepancy.alternatives`. ≈ 32 000 vérifications (+7 Mo) et ≈ 100 000 citations (+15 Mo).
- **B** : découper les CSV de provenance par table (`db/data/verification/{table}.csv`, idem pour `citation`) — nécessaire aussi avec A à moyen terme pour rester sous 50 Mo par fichier.
- **C** : garder la provenance des movesets hors du dépôt (seulement dans la base SQLite de la Release).
Proposition : A + B. Défauts connus de l'extraction à corriger avant publication : tuteurs des générations 3 (Émeraude), 6 et 7 non lus (API non publique de PKHeX), DT d'Épée/Bouclier sous-comptés.

## 19. Phase 2b : movesets (schéma 1.1.0)

Changement de structure validé (options A + B de la section 18), migration `db/migrations/0002_learnset_set_verification.sql` : aucune table ni colonne modifiée ; seules changent les conventions suivantes et la version du schéma (1.1.0).
- **A — vérification par ensemble** pour `learnset` : `row_key` = `[form_id, game_id, method_id]`, `column_name = '*'`, `value_sha256` = sha256 de la liste triée `[move_id, level, version_id]`. Une citation par document : `observed_value` = `{"n": taille, "sha256": empreinte de l'ensemble lu}`. Les capacités en plus / en moins d'une source sont dans `discrepancy.alternatives` (`missing` = dans les données du jeu mais pas dans la source, `extra` = l'inverse).
- **B — provenance découpée par table** : `db/data/verification/{table}.csv` et `db/data/citation/{table}.csv` (contenu et ids inchangés par rapport aux fichiers uniques de la version 1.0.0). Les autres CSV restent un fichier par table.
- Les ids de `source_document`, `citation` et `discrepancy` déjà publiés sont conservés d'une version à l'autre (un document identique — même source, adresse et empreinte — garde son id et sa date de lecture) ; les nouvelles lignes prennent les ids suivants.

Règles appliquées :
- **Données** : extraction des jeux (PKHeX, rang 1) pour les 22 jeux de Rouge/Bleu à Légendes Z-A, DLC inclus (rangées sous le jeu de base, comme les valeurs par jeu). Méthodes : `level-up` (niveau ; 0 = à l'évolution ; attaques de départ de la génération 1 au niveau 1), `egg`, `machine` (CT, CS, DT), `tutor`, `reminder` (Écarlate/Violet), `mastery` (Légendes Arceus, niveau de maîtrise dans `level`), `plus` (Légendes Z-A, niveau dans `level`). `sort_order` = ordre des données du jeu au même niveau. `version_id` rempli quand une capacité n'existe que dans une version (Deoxys dans Rouge Feu / Vert Feuille).
- **Corrections de l'extraction** (avant publication) : DT d'Épée/Bouclier lues dans leur propre table (elles étaient lues dans les drapeaux des CT) ; CS de la génération 4 ; tuteurs de Cristal, Émeraude, Rouge Feu / Vert Feuille (les 15 tuteurs communs avec Émeraude + attaques ultimes), Diamant/Perle (tuteurs spéciaux), Platine (38 premiers tuteurs de la table commune avec HeartGold/SoulSilver, d'après l'ordre des données), HeartGold/SoulSilver (+ tuteurs spéciaux), Noir 2/Blanc 2, X/Y, Rubis Oméga/Saphir Alpha, Soleil/Lune et Ultra-Soleil/Ultra-Lune (tuteurs de type et spéciaux de PKHeX). Rubis/Saphir n'ont pas de tuteur (les tuteurs Colosseum/XD de PKHeX sont exclus).
- **Contrôles** : PokeAPI (`pokemon_moves.csv`, groupes de versions du jeu et de ses DLC ; maîtrise et Plus = `enhancement_level`) pour toutes les formes que PokeAPI a dans le jeu ; Showdown pour machine, tuteur et œuf seulement, et seulement là où ses données sont propres au jeu (Écarlate/Violet, Épée/Bouclier, DEPS, Légendes Arceus, Let's Go, Légendes Z-A) — ses listes par génération fusionnent les versions et ses niveaux mélangent les jeux d'une génération.
- Statut `game-data` pour chaque ensemble ; les écarts des sources de contrôle sont notés (`reports/compare-learnsets.md`).

Reporté :
- capacités apprises au changement de forme (Motisma, méthode `form-change`), capacités signature enseignées par des personnages (Lame Sainte de Keldeo, Chant Antique de Meloetta en Noir/Blanc et Noir 2/Blanc 2) ;
- movesets des variantes cosmétiques sans entrée propre dans les données du jeu (bonbons de Charmilly…) : le moveset est sur la forme de l'entrée du jeu ;
- écarts à examiner : tuteur Blabla Dodo (Sleep Talk) de Rubis Oméga/Saphir Alpha donné par PKHeX mais pas par PokeAPI ni Showdown (843 ensembles) ; capacités au niveau 0 de Légendes Z-A absentes de PokeAPI (117 ensembles) ; Aires d'Eau/de Feu de Silvallié dans Épée/Bouclier (PokeAPI).


## 20. Phase 3, lot 1 : lieux, rencontres, disponibilité, chromatiques (générations 1 et 2)

Aucune table ni colonne modifiée (schéma 1.1.0). La vérification par ensemble (convention A de la section 19) est appliquée à `encounter` : `row_key` = `[area_id, version_id, method_id]`, empreinte de la liste triée `[form_id, min_level, max_level, condition, shiny_locked, extra]` ; PokeAPI est cité avec l'empreinte de son ensemble projeté sur (forme, niveau min, niveau max, condition d'heure) et ses écarts sont notés (`missing` / `extra`). Provenance découpée par table (convention B).

Règles appliquées :
- **Lieux** : identifiants PokeAPI (`kanto-route-3`, `hoenn-route-3` : deux lieux distincts), une zone par lieu (`location_area.id` = `location.id`) dans ce lot. Noms de jeu par jeu pour Or/Argent et Cristal (textes du jeu extraits par PKHeX, contrôlés par PokeAPI), dans les langues de `game_language` ; nom générique (`game_id` vide) tiré du jeu le plus récent qui contient le lieu (HeartGold/SoulSilver, Rouge Feu/Vert Feuille, Or/Argent) dans les langues de ce jeu. Rouge/Bleu/Jaune n'ayant pas de texte de lieu extractible, ils utilisent ces noms génériques.
- **Ancien nom du Pokédex** : `external_id` système `pokedex-legacy` (liste JSON), rattaché par nom français identique dans le jeu, sinon par co-présence des Pokémon (au moins 3 Pokémon, 80 % d'entre eux trouvés au même lieu unique dans nos rencontres). Les noms homonymes (« Route 3 ») sont rattachés dans le contexte du jeu.
- **Rencontres sauvages** : tables extraites des jeux (PKHeX). Génération 2 : lieu = id de lieu de PKHeX ↔ index de jeu PokeAPI, sauf le Surf d'Or/Argent (ces jeux ne stockent pas le lieu de capture ; les tables de Surf de PKHeX y sont décalées d'un lieu — Cristal concorde avec PokeAPI et Bulbapedia) : chaque table est placée là où PokeAPI a une table identique. Génération 1 : numéro de table PKHeX ↔ lieu PokeAPI par tables identiques puis élimination ; Canne et Super Canne de la génération 1 (une table pour tout le jeu) placées à chaque point de pêche que PokeAPI connaît. Heure (Or/Argent/Cristal) : une ligne sans condition si les trois moments concordent, sinon `time-morning` / `time-day` / `time-night`. Coup d'Boule rare/fréquent fusionnés en `headbutt`. Taux (`rate_pct`) laissés vides.
- **Rencontres fixes, cadeaux, œufs, échanges** : les modèles de PKHeX pour ces générations sont des modèles de légalité aux versions fusionnées (un lot « RBY » pour un lot propre à Rouge) : une version n'est retenue que si PokeAPI y a le Pokémon avec une méthode de cadeau / rencontre fixe / échange ; méthode (gift, static, gift-egg) selon PokeAPI ; niveau selon PKHeX ; lieu : celui de PKHeX en génération 2 s'il concorde avec PokeAPI, sinon le lieu commun à PokeAPI et Bulbapedia (« In-game trade », « Gift Pokémon »), sinon disponibilité seule. Échanges : Pokémon demandé (`extra.gives_species_id`) quand Bulbapedia et PokeAPI concordent. Pokémon errants : disponibilité seule.
- **Disponibilité** (par forme et version) : `wild`, `gift` (`detail` : `gift-egg`), `npc-trade` (échange en jeu, schéma 1.2.0 ; avant : `gift` + `detail = npc-trade`), `evolve` (une pré-évolution est obtenable), `breed` (premier stade d'une famille dont un membre obtenable peut se reproduire), `trade-version-exclusive` (autre version du jeu, ou autre jeu de la génération : `detail` = `from:rb`…), `transfer` (Capsule Temporelle entre générations 1 et 2, espèces 1–151 : `detail` = `time-capsule:gs,c`…), `event` (distributions GB de PKHeX, par version quand PKHeX la précise), `unobtainable`. Zarbi : toutes les lettres partagent la disponibilité de la forme par défaut (lettre tirée à chaque rencontre).
- **Chromatiques** : règles (`shiny_rule`) en `manual` quand Bulbapedia (« Shiny Pokémon ») et Poképédia (« Pokémon chromatique ») donnent le même taux : Or/Argent/Cristal 1/8192, 1/64 avec un parent chromatique. Rencontres au chromatique imposé par le jeu : `encounter.extra.shiny = "always"` (Léviator du Lac Colère). Verrous (`shiny_lock`) : aucun dans ce lot (chaque Pokémon a un moyen chromatique : sauvage, reproduction ou Capsule Temporelle).
- **DLC** : sans objet pour ce lot.

Reporté (lot 1) :
- Bleu japonais (`blue-japan`) : PokeAPI n'a pas ses tables sauvages et PKHeX n'en garde qu'une partie : version laissée hors de ce lot.
- Taux d'apparition et sous-zones (étages, intérieur / extérieur) : PokeAPI seul les fournit (rang 3) ; à reprendre avec une deuxième source (pages de lieux Bulbapedia).
- Tables sans correspondance : Route 4 de la génération 1, Surf d'Or/Argent sans table identique dans PokeAPI (78 lignes de tables), 66 lignes de tables de la génération 1 ; prix du Casino et cadeaux sans lieu commun aux deux sources (disponibilité seule) ; lots de Porygon et d'autres prix écartés par PKHeX comme doublons de légalité.
- Œuf Bizarre de Cristal (14 % de chromatiques) : pas de règle publiée dans ce lot.
- ~~Statut de disponibilité propre aux échanges en jeu~~ : statut `npc-trade` ajouté par le schéma 1.2.0 (section 21), lignes reclassées.
- Raichu dans Jaune : corrigé au lot 2 (le Pikachu de départ refuse la Pierre Foudre → `trade-version-exclusive` `from:rb` et Capsule Temporelle).

## 21. Phase 3, lots 2 et suivants : générations 3 à 9, Légendes, DLC (schéma 1.2.0)

Changement de structure validé (26/11/2026), migration `db/migrations/0003_availability_npc_trade.sql` : `availability.status` accepte `npc-trade` (échange avec un personnage du jeu). Ajout seulement, API v1 compatible (une valeur d'énumération en plus) ; les lignes `gift` + `detail = npc-trade` du lot 1 sont reclassées (une ligne `npc-trade`, la ligne `gift` garde le reste de sa liste).

Publication par lots : lot 2 génération 3 (Rubis/Saphir, Émeraude, Rouge Feu/Vert Feuille), puis génération 4, 5, 6, 7 (+ Let's Go), 8 (Épée/Bouclier + DLC, DEPS, Légendes Arceus), 9 (Écarlate/Violet + DLC, Légendes Z-A + DLC).

Règles appliquées (générations 3 et suivantes, `scripts/phases/phase3_modern.py`) :
- **Lieux** : ces jeux enregistrent le lieu de rencontre ; l'id de lieu du jeu (liste de lieux du jeu extraite par PKHeX) fait foi. Identifiant : celui de PokeAPI quand PokeAPI a ce lieu au même index de jeu (nom proche dans la région du jeu ; plusieurs lieux PokeAPI au même index : celui que PokeAPI utilise pour ces versions), sinon par nom anglais identique, sinon un identifiant créé depuis le nom anglais du jeu (`pokeapi_id` vide, préfixe de région en cas d'homonymie). La provenance du placement est citée (`citation.observed_value.met` : liste, id, nom, méthode `pokeapi-index` / `pokeapi-name` / `created`). Un id dont le texte dépend de la version (index 66 de Rubis/Saphir : Planque Magma / Planque Aqua) est placé par version. Suffixes de PKHeX (« (1) », « (HG/SS) »…) retirés des noms.
- **Placement sans lieu enregistré** (échanges en jeu : le jeu note « échange » ; raids) : lieu commun à PokeAPI et Bulbapedia, noté `encounter.extra.placement = "pokeapi+bulbapedia"`, sinon disponibilité seule. Lot 1, même convention rétroactive : `extra.placement` = `table-match` (tables de la génération 1 et Surf d'Or/Argent placés par table identique), `pokeapi` (points de pêche de la génération 1), `pokeapi+bulbapedia` (cadeaux, fixes et échanges placés par les deux sources).
- **Rencontres** : méthodes du jeu (walk, surf, old-rod, good-rod, super-rod, rock-smash, headbutt, honey-tree, bug-contest, hidden-grotto, horde, friend-safari, sos, wild, overworld, fishing, berry-trees, distortion, outbreak, massive-outbreak, landmark, grand-underground, feebas-tile-fishing…), conditions : essaim (`swarm-yes`), météo (`weather-*`), moment (`time-*`) ; une dimension de condition disparaît quand toutes ses valeurs de l'ensemble donnent les mêmes niveaux. Comparaison avec PokeAPI par ensemble, sur (forme, niveau min, niveau max), méthodes regroupées par famille (variantes PokeAPI « dark-grass », « surf-spots »… ; générations 6–8 : toutes les rencontres sauvages ensemble). Alpha de Légendes : `is_alpha`.
- **Essaims de Noir/Blanc 1–2** : publiés avec la condition `swarm-yes` ; PokeAPI ne les a pas → laissés hors de la comparaison. Saisons de N/B : formes de Vivaldaim / Haydaim publiées selon le jeu (PokeAPI n'a que la forme par défaut).
- **Génération 6** : les tables « Standard » de PKHeX regroupent plusieurs méthodes, séparées par position dans la table (X/Y : herbes et fleurs, Surf, Éclate-Roc, cannes ; ROSA : herbes, Pokémon seulement visibles au PokéNav (`dexnav`), Surf, cannes) ; embuscades de X/Y : `ambush` (PokeAPI : ceiling-, ground-, sky-, trash-can-, rustling-bush-ambush). Les tables ROSA de PokeAPI sont incomplètes (Surf, cannes, nombreuses grottes absentes) : écarts `missing` sans valeur contraire.
- **Génération 7** : Soleil/Lune, USUL : rencontres « Standard » → `wild`, alliés appelés → `sos` ; PokeAPI réunit les deux et ne sépare pas les zones d'un même lieu → comparaison par famille entière (`wild` + `sos`), écarts dus aux sous-zones et aux niveaux. Lieux d'Ultra-Brèches (Ultra-Désert, Ultra-Jungle…) : identifiants créés depuis le nom du jeu (PokeAPI n'a qu'« ultra-space-wilds »). Sous-lieux PokeAPI (`hau-oli-city--shopping-district`) et routes maritimes (`kanto-sea-route-19`) reconnus par identifiant (`pokeapi-slug`). Let's Go : rencontres visibles → `wild`.
- **Génération 8** : Épée/Bouclier : les niveaux des rencontres de la Zone Sauvage et des DLC montent avec les badges (PKHeX et PokeAPI : jusqu'au niveau 60, bornes différentes) → comparaison avec PokeAPI sur les formes seulement pour ces jeux (rencontres fixes, cadeaux et échanges : niveaux comparés). Oiseaux légendaires de Galar : rencontrés dans des lieux du jeu de base mais après la quête de la Couronne Neigeuse → rangés sous la version DLC `the-crown-tundra-*`. DEPS et Légendes Arceus : PokeAPI n'a pas de rencontres pour ces jeux → données du jeu seules (sans comparaison) ; zones de Hisui et cavernes du Grand Souterrain : identifiants créés depuis le nom du jeu. « Mount Coronet » (DEPS) = `mt-coronet`.
- **Génération 9** : Écarlate/Violet et Légendes Z-A : PokeAPI n'a pas de rencontres pour ces jeux → données du jeu seules (sans comparaison avec PokeAPI) ; lieux de Paldea / Septentria repris de PokeAPI (index et nom), lieux de Z-A (zones sauvages, secteurs, Ultra-Dimension du DLC) créés depuis le nom anglais du jeu. Jeu de base / DLC par lieu (Septentria → Le Masque Turquoise, Myrtille → Le Disque Indigo, Ultra-Dimension → Méga-Dimension) ; exception : rencontres fixes placées dans des lieux du jeu de base ou de Septentria mais débloquées par Le Disque Indigo (légendaires d'Amaury, Feu-Perçant / Ire-Foudre / Roc-de-Fer / Chef-de-Fer, Pêchaminus) → version `the-indigo-disk-*`.
- **Accès par objet distribué** (tickets Éon / Aurora / Mystique / Vieille Carte, Carte Membre, Lettre du Prof, Flûte Azur, Pass Liberté : PKHeX marque ces rencontres « fateful » ; Île du Sud de Rubis/Saphir, Île Nouvellune, Ruines Sinjoh et Jardin Libertà ajoutés, non marqués par PKHeX) : rencontre publiée au lieu du jeu avec `extra.access = "event-item"`, disponibilité `event`.
- **Disponibilité** : `wild` (`detail` quand la seule voie sauvage est spéciale : `max-raid`, `tera-raid`, `roaming`, `dynamax-adventure`), `gift` (`detail` : `gift-egg`, `pokewalker`), `npc-trade`, `evolve`, `breed` (pas de reproduction dans Let's Go, Légendes Arceus, Légendes Z-A), `trade-version-exclusive` (autre version, ou jeu relié par échange : `from:` limité aux groupes R/B/J, O/A/C, Rubis/Saphir/Émeraude/RF/VF, Diamant/Perle/Platine/HG/SS, N/B/N2/B2, X/Y/ROSA, S/L/USUL), `transfer` (`detail` : `time-capsule:`, `pal-park:` (génération 4 ← 3), `poke-transfer:` (5 ← 4), `poke-bank:` (X/Y, ROSA ← 5–6 ; S/L, USUL ← 1, 2, 5–7), `home:` (Épée/Bouclier, DEPS, Légendes, Écarlate/Violet ← jeux reliés à HOME), sources transitives), `event`. Pas de mouvement du jeu vers lui-même.
- **DLC** : rencontres des lieux du DLC rangées sous la version DLC (`the-isle-of-armor-sword`…) ; la disponibilité d'une version DLC est celle du jeu avec le DLC (cumulative : jeu de base + DLC précédents + ce DLC). L'API ajoute `arrives_with` (jeu de base ou DLC qui apporte la forme) dans `pokemon/{id}/locations.json` pour chaque version DLC.
- **Évolution impossible** : le Pikachu de départ de Jaune (refuse la Pierre Foudre) ne compte pas pour `evolve` ; cas voisins vérifiés : Pikachu / Évoli partenaires de Let's Go, Pikachu Casquette et Pikachu Cosplay, Pichu Troizépi sont des formes à part sans évolution.
- **Événements des générations 4+** : base de cadeaux mystère de PKHeX (`EncounterEvent.MGDB_*`, extraite dans `events.json` par `scripts/fetch/pkhex_dumper`, argument `events`) : statut `event` pour chaque version des jeux de la génération de la carte (restreint aux versions que PKHeX nomme, Épée ou Bouclier pour les WC8 limités). Ranch Pokémon (DP) compté en `event`.
- **Changements de forme** : statut `form-change` depuis le schéma 1.3.0 (section 22). Avant : pas de ligne (comptées dans `form_change_omitted`).
- **Chromatiques** : taux de base des deux wikis (1/8192 générations 3–5, 1/4096 ensuite) ; Charme Chroma de N2/B2 (3/8192) ; méthode Masuda et Charme Chroma des générations 6+ : un seul des deux wikis donne le taux → non publiés. Verrou : tous les modèles hors événement de la forme dans le jeu « jamais chromatique » (rencontres fixes comprises) et aucune voie par reproduction ou évolution ; depuis le lot 6, une rencontre fixe verrouillée ne lève plus le verrou (lots 4–5 : Reshiram, Zekrom, Kyurem… manquaient).

Reporté (lots 2+) :
- Rouge Feu / Vert Feuille sur Switch (`frlgsw`) : pas de données propres extraites.
- Colosseum / XD (Pokémon obscurs, cadeaux) : jeux hors du référentiel ; leurs rencontres ne sont pas publiées.
- Lot 6 : Poké Loisirs (Poké Pelago, id 30016) sans lieu publié (disponibilité seule) ; lieux croisés de Let's Go (Parc Go) non placés ; Îles Scan d'USUL publiées en `special` sans condition de jour.
- Lot 7 : contenu de raids Dynamax ajouté par les DLC dans la Zone Sauvage non séparé du jeu de base (antres rangés selon leur lieu) ; alphas de Légendes Arceus : seulement ceux que PKHeX marque ; lieux précis des Pokémon des sous-zones de Hisui (camps, points de repère) ramenés à la zone.
- Lot 8 : raids Téracristal (7 étoiles, événements de raids) : disponibilité seulement quand PKHeX les donne ; points d'apparition de Paldea (coordonnées) non publiés ; rencontres fixes de Z-A débloquées par le DLC dans des lieux du jeu de base : non distinguées faute de source structurée.
- Taux d'apparition et sous-zones (comme au lot 1) ; conditions de la génération 4–5 non stockées par PKHeX (radio, saison, Poké Radar, essaims de DP).

## 22. Statut de disponibilité `form-change` (schéma 1.3.0)

Changement de structure validé (26/11/2026), migration `db/migrations/0004_availability_form_change.sql` : `availability.status` accepte `form-change`. Ajout seulement : aucune valeur, ligne, table ni colonne supprimée ou renommée ; la contrainte CHECK est élargie sur place (procédure SQLite pour assouplir une contrainte CHECK), API v1 compatible (une valeur d'énumération en plus).

Règle (`scripts/phases/phase3.py`, bloc « form changes ») :
- **Candidates** : formes non par défaut présentes dans les données du jeu (`form_game`), sans autre statut (ni rencontre, cadeau, échange, évolution, reproduction, transfert, événement), dont la forme de départ est obtenable dans la même version (y compris par `form-change`, ex. masques d'Ogerpon → formes Téracristal).
- **Types** (`detail`) : `gender` (formes femelles distinctes : Viskuse, Moyade, Némélios), `mega` (jeux dont les données ont la Méga : X/Y, ROSA, S/L, USUL, Let's Go, Légendes Z-A), `primal`, `gigantamax` (seulement si une rencontre de PKHeX donne le facteur Gigamax pour l'espèce dans la version ou le jeu de base du DLC), `battle` (formes de combat : Morphéo, Ceriflor, Darumacho Transe, Meloetta Danse, Exagide, Xerneas, Zygarde Parfait, Froussardine, Mimiqui, Necrozma Ultra, Nigosier, Bekaglaçon, Morpeko, Zacian / Zamazenta Couronnés, Superdofin, Ogerpon et Terapagos Téracristal…), `item-or-action` (Deoxys hors 3e génération, Cheniti, Motisma, Dialga / Palkia / Giratina Originels, Shaymin, Arceus, Vivaldaim / Haydaim en N/B 1–2, Fulguris / Boréas / Démétéros / Amovénus, Kyurem, Keldeo, Genesect, Couafarel, Hoopa, Plumeline, Silvallié, Necrozma Crinière / Ailes, Charmilly (crèmes et décorations), Sylveroy, masques d'Ogerpon, Pikachu Cosplay en ROSA).
- **Sources (2 sur 3)** : PKHeX (forme dans les données du jeu + forme de départ obtenable ; Gigamax : rencontre avec le facteur), Showdown (forme légale dans le mod du jeu, `formats-data`, `isNonstandard`), PokeAPI (`pokemon_form_generations` contient la génération du jeu). Publiée si PKHeX et au moins une autre source concordent : `unanimous` (3) ou `majority` (2, désaccord noté dans `discrepancy`) ; une source qui n'a pas la forme du tout ne vote pas. Sinon : pas de ligne, désaccord `open`.
- **Hors règle** (pas de ligne, `reports/phase3-details.json` → `form_change_left_forms`) : formes fixées à l'obtention (Cheniselle Sable / Déchet, Papilord, Floette Éternelle, Magearna Couleur du Passé, Lougaroc Crépusculaire, Mordudor Marche (GO), Éthernatos Infinimax, montures de Koraidon / Miraidon), formes dominantes et seigneurs, Deoxys de RF/VF (forme fixée par la version), Gigamax sans rencontre au facteur (Melmetal, starters de Galar, Shifours : Soupe Max ou GO).


## 23. Correctifs du 26/11/2026 (données 2026.11.26.10)

**Méga-Latias / Méga-Latios dans X/Y.** Showdown (mod `gen6xy`) les marque `Unobtainable` (tier `Unreleased`), ainsi que la Latiasite et la Latiosite, alors que PKHeX et PokeAPI les admettent. Vérification élargie à Bulbapedia, Poképédia, Serebii et au code de PKHeX (`ItemStorage6XY.cs`). Les deux Méga-Gemmes sont dans les données de X/Y (objets 684 et 685, objets tenus, absents de la liste « non distribués » de PKHeX) et fonctionnent dès la sortie des jeux. En revanche, aucun lieu de X/Y ne les donne. On les reçoit tenues par un Pokémon échangé depuis Rubis Oméga / Saphir Alpha. La Latiosite était aussi tenue par les Latios distribués au Japon (7-Eleven et Pokémon Center, août–septembre 2015, X/Y/ROSA). Le mod `gen6xy` de Showdown décrit la période X/Y avant ROSA. Décision : les 4 lignes `form-change` / `mega` (x, y) restent, vérification `manual` et discrepancy `manual` qui garde l'avis de Showdown et l'origine de la gemme. Un détail plus fin (du genre « mega + gemme venue de ROSA ») serait une nouvelle convention pour `detail`. Il n'est pas publié sans validation.

**Reproduction.** Il n'y a plus de ligne `breed` pour les formes qu'un œuf ne donne jamais :
- Pikachu Cosplay et ses costumes (ROSA), groupe d'œufs « Inconnu » dans les données du jeu : PKHeX, Showdown, Bulbapedia, Poképédia ;
- les formes appareil de Motisma (Épée/Bouclier et DLC), car un Motisma éclos a toujours sa forme normale : Bulbapedia, et Showdown `changesFrom`.

Chaque ligne retirée garde ses citations, une vérification `manual` et une discrepancy `manual` dont la valeur retenue est nulle.


## 24. Phase 4, lot 4a : Pokémon GO (schéma 1.4.0, données 2026.12.01)

Schéma validé le 01/12/2026, migration `db/migrations/0005_go.sql` (ajouts seulement) : colonnes `go_pokemon.is_tradable` / `is_transferable` et `go_release.release_status`, tables `go_power_up_cost`, `go_friendship_level`, `go_trade_cost`, `go_iv_floor`, `go_setting`, trois index. Les tables d'amitié, d'échange et de planchers d'IV restent vides jusqu'au lot 4b.

**Option A : une photo du GAME_MASTER.** Une seule version des données GO, datée du jour du GAME_MASTER lu (`valid_from` = 2026-11-30, `valid_to` NULL, clé `go_setting` `gm.snapshot_date`). Pas d'historique reconstitué : les prochaines photos fermeront les lignes qui changent (`valid_to`) et en ouvriront de nouvelles.

Règles (`scripts/phases/phase4.py`, téléchargement `scripts/fetch/fetch_go.py`) :
- **Sources.** GAME_MASTER (miroir alexelgt, rang 1, empreinte sha256 et commit dans `source_document`). Relu sur le miroir PokeMiners, plus ancien : un écart y est un rééquilibrage, noté `game-data`. Contrôles : Bulbapedia (liste des stats GO, liste des attaques GO, blocs `{{Spindata/GO}}` des fiches d'espèce) et Pokémon GO Wiki (Fandom, rang 2, sections « Possible attacks »). Serebii et Poképédia ne distinguent pas les attaques legacy ; ils ne sont pas lus pour ce lot.
- **Gabarits → formes.** Le gabarit à forme explicite (`…_ALTERED`, `…_PLANT`) passe avant `…_NORMAL`, qui passe avant le gabarit nu. Quelques alias écrits à la main (Zygarde, Necrozma, Shellos / Gastrodon, Hoopa, Zacian / Zamazenta, Gimmighoul Marche…). Costumes, formes Apex et Mewtwo armuré : lot 4c (données 2026.12.02). Motifs Spinda, Minior météore générique et Gimmighoul pièce : toujours non repris. Les Méga et Primo viennent des `tempEvoOverrides` (stats, types, énergie Méga dans `extra`) et n'ont pas de moveset propre.
- **Statuts.** Stats, coûts, attaques, CPM : `game-data`. Les CPM des demi-niveaux sont calculés (`cpm.half_level_rule`). Les coûts par demi-niveau viennent de `POKEMON_UPGRADE_SETTINGS` (bonbons XL à partir du niveau 40).
- **Movesets.** `normal` et `elite` viennent du GAME_MASTER (`game-data`). `legacy` : attaque de la liste élite ou absente du GAME_MASTER que Bulbapedia ET le Pokémon GO Wiki disent retirée du pool, vérification `majority`. L'appartenance à la liste élite reste dans la citation. Si un seul wiki dit « retirée » : reste `elite`, discrepancy `open`. Une attaque du GAME_MASTER absente des wikis est gardée (discrepancy `game-data`). Frustration et Retour : lot 4b.
- **Évolutions.** `evolution_method` avec le jeu `go` et le déclencheur `go-candy`. Moment de la journée et sexe dans les colonnes. Bonbons, objet GO, leurre, km de copain, quête, échange gratuit, pleine lune… dans `conditions`. Les paires d'évolution qui n'existent que dans GO sont ajoutées à `evolution`.
- **API.** `go/index.json`, `go/pokemon.json`, `pokemon/{id}/go.json`, `pokemon/{id}/go-cp.json` (35 combinaisons d'IV à 91 % ou plus, niveaux 15 à 51, et fourchette min–max par demi-niveau), `go/moves.json`, `go/move/{id}.json`, `go/cpm.json`.
- **Rapport.** `reports/phase4-go.md` (comparaison au Pokédex), détail dans `reports/phase4-details.json`.

Laissé de côté, en attente de décision (aucune ligne) : les attaques de Queulorior (`SMEARGLE_MOVES_SETTINGS`) ; les attaques données par un changement de forme (`formChanges.moveReassignment` : Kyurem, Necrozma, Zacian / Zamazenta, Dialga / Palkia Originels) ; Mewtwo Armure : lot 4c (`150-armored`).

## 25. Phase 4, lot 4b-1 : mécaniques GO (schéma 1.4.0, données 2026.12.01.1)

Script : `scripts/phases/phase4b.py`, après `phase4.py` (même espace de noms). Pages des wikis : `fetch_go.py go4b`.

- **Obscur / Purifié.** Frustration et Retour (shadowChargeMove / purifiedChargeMove du gabarit) dans `go_learnset` avec les statuts `shadow-only` et `purified-only`.
- **Attaques de Méga.** Gabarits `VM_MOVE_TEMP_EVOLUTION_*` : une ligne `go_move` (identifiant = movementId, `move_id` = attaque de base d'après vfxName) et `go_move_stats` (PvE seulement). La forme Méga y renvoie par `go_pokemon.extra.mega_move` ; pas de ligne de moveset pour les Méga. Ce sont les attaques `*_PLUS` du Pokédex.
- **Amitié.** `go_friendship_level`, niveaux 0 à 5, GAME_MASTER (FRIENDSHIP_LEVEL_*).
- **Échanges.** `go_trade_cost` : 4 catégories × 6 niveaux. Ce qui est impossible vient du GAME_MASTER (unlockedTrading, stardust NULL) ; les montants passent par la règle 2 sur 3 (Bulbapedia, Serebii, Pokémon GO Wiki), un wiki ne comptant qu'une voix même cité par deux pages.
- **IV minimum.** `go_iv_floor` : GAME_MASTER (météo, niveaux max) + règle 2 sur 3 pour le reste. Une absence de plancher dans la liste de Bulbapedia compte comme « 0 ».
- **Chanceux.** `go_setting` lucky.* ; la chance selon l'âge n'est pas publiée (wikis en désaccord).
- **Raids.** `raid_tier` (jeu `go`, kinds `go-raid` / `go-shadow-raid`) : PV et durée par la règle 2 sur 3 ; `rules.gm_raid_level` quand l'identifiant RAID_LEVEL_* existe dans le GAME_MASTER ; multiplicateur du boss vide (Bulbapedia seul).
- **Table des types GO.** `type_chart` « go », `type_chart_game` go → go, `type_efficacy` (couples ≠ 1) depuis POKEMON_TYPE_*.attackScalar.
- **API.** `go/trade.json` (amitié, coûts, IV minimum, chanceux, échange à distance, questions ouvertes), `go/raids.json`, `type/charts.json`.

Sous-lot 4b-2, à venir : `go_release` (sorties, formes présentes, chromatiques datés quand deux sources concordent, Obscur / Purifié, release_status).

## 26. Phase 4, lot 4b-2 : sorties GO (schéma 1.4.0, données 2026.12.01.2)

Script : `scripts/phases/phase4b2.py` (parseurs dans `scripts/phases/go_release_lib.py`), après le lot 4b-1. Pages : `fetch_go.py go4b2`.

- **Table.** `go_release` (form_id, variant, released_on, release_status, …). Variantes de ce lot : `normal`, `shiny`, `mega`, `shadow`, `shadow-shiny`, `purified`. Dynamax / Gigamax : plus tard. Costumes, Apex et Mewtwo armuré : lot 4c (données 2026.12.02).
- **Présence.** Deux sources au moins parmi Bulbapedia, le Pokémon GO Wiki, Poképédia (Serebii vote la présence, rarement la date). Le GAME_MASTER a des gabarits pour des espèces pas encore sorties : il ne décide pas du statut.
- **Dates.** Inscrites seulement si deux sources donnent le même jour. Sinon `released_on` est vide, `release_status` = released, écart ouvert.
- **Purifié.** Toute forme Obscure confirmée peut être purifiée (même date que l'Obscur, note explicite).
- **API.** `releases` dans `pokemon/{id}/go.json`, et `go/releases.json`.

## 27. Phase 4, lot 4c : costumes et formes d'événement GO (schéma 1.4.0, données 2026.12.02)

Script : `scripts/phases/phase4c.py` (parseurs dans `scripts/phases/costume_lib.py`), après le lot 4b-2. Pages : `fetch_go.py go4c` (Bulbapedia « Event Pokémon (GO) », Pokémon GO Wiki « List of Event Pokémon by release date » et « Event Pokémon ») ; chronologies Poképédia déjà chargées au lot 4b-2.

- **Formes.** 114 lignes ajoutées dans `form`, `introduced_game_id='go'`, aucune ligne `form_game` : 111 costumes (`category='go-costume'`), `249-apex`, `250-apex` et `150-armored` (`category='event'`). L'id du Pokédex (`costumes.json`) est repris quand la correspondance avec le gabarit GAME_MASTER est unique ; sinon l'id est dérivé du suffixe du gabarit (`25-gofest2026capred`).
- **Détail costume.** `go_costume` (event_key, first_seen, shiny) uniquement pour les 111 costumes. `first_seen` et `shiny` ne sont remplis que si deux wikis s'accordent.
- **Stats et attaques.** Une ligne `go_pokemon` par forme (stats du gabarit ; Mewtwo armuré a des stats propres, 182/278/214). Learnset `normal` / `elite` du GAME_MASTER. `AEROBLAST_PLUS` / `SACRED_FIRE_PLUS` (shadow-only) et versions `PLUS_PLUS` (purified-only) uniquement sur les deux formes Apex. Pas d'attaques Obscur / Purifié sur les costumes.
- **Sorties.** `go_release` (normal / shiny pour les costumes et Mewtwo armuré ; shadow / purified pour les Apex). Date publiée seulement si deux sources donnent le même jour. Lugia Apex : 2022-02-26 retenu (Pokémon GO Wiki + Poképédia) ; Bulbapedia 2022-03-26 consigné en écart.
- **Noms.** `translation.form_name` dans une langue seulement si deux wikis donnent le même texte. En pratique, anglais seulement (Bulbapedia + Pokémon GO Wiki) ; le français de Poképédia n'a pas de second avis.
- **Pokédex.** Les costumes de `costumes.json` absents du GAME_MASTER actuel vont en discrepancy, sans ligne `form`. Un `shiny=1` du Pokédex non confirmé par deux wikis est aussi consigné, la colonne reste vide.
- **API.** `go/costumes.json` ; les formes figurent aussi dans `go/pokemon.json` et `pokemon/{id}/go.json` (`form_category`, `costume`).

Reporté : les évolutions GO des costumes (17 gabarits ont une `evolutionBranch` dans le GAME_MASTER). Hors lot : les cinq autres gabarits `_S` (Raikou, Entei, Suicune, Latias, Latios), les 20 motifs Spinda, le Minior météore générique et les Gimmighoul « pièce ».



## 28. Phase 5, lot 5a : fondations du combat (schéma 1.5.0, données 2026.12.02.1)

Validation : plan et schéma proposés le 02/12/2026, options **A** (altérations d'état, liens de capacités) et **C** (effets de talents et d'objets) validées le même jour ; méthode (2 sources sur 3, écarts `open`, Champions écarté) confirmée. Script : `scripts/phases/phase5a.py` (utilitaires dans `battle_lib.py`), après le lot 4c. Pages : `scripts/fetch/fetch_battle.py` (Bulbapedia et Poképédia via l'API MediaWiki, six pages Serebii) ; noms des natures : `scripts/fetch/pkhex_dumper` mode `battle` (textes du jeu, 10 langues).

**Migration 0006 (ajout seulement, aucune table ni contrainte existante modifiée).**
- `status_condition(id, kind)` et `status_condition_effect(status_id, game_id, key, value, unit, note)` : altérations et effets chiffrés par jeu.
- `move_variant_link(game_id, base_move_id, variant_move_id, kind, form_id)` : capacité de base → Z / Max / G-Max ; `form_id` obligatoire pour `gmax`, interdit sinon (CHECK).
- `ability_effect` et `item_effect` : effets structurés des talents et objets. Créées vides en 1.5.0.
- Aucune table de référence de plus : le vocabulaire est fermé par des CHECK.

**Vocabulaire des effets (`ability_effect`, `item_effect`), sans prose de wiki.** Une ligne = un effet : (talent ou objet, jeu, `effect`, `trigger`, `target`, `stat`, `type_id`, `status_id`, `value`, `unit`).
- `effect` (quoi) : `stat_mult`, `stat_stage`, `damage_mult`, `power_mult`, `accuracy_mult`, `crit_stage`, `priority_change`, `type_immunity`, `type_resist`, `type_weakness`, `type_change`, `status_immunity`, `status_inflict`, `status_cure`, `hp_fraction_heal`, `hp_fraction_damage`, `speed_mult`, `ignore_effect`, `survive_ko`, `form_change`, `flag` ; talents : `weather_set`, `terrain_set` (colonne `field_effect_id`) ; objets : `weather_extend`, `terrain_extend`, `berry_threshold`.
- `trigger` (quand) : `passive`, `on_switch_in`, `on_attack`, `on_hit_taken`, `on_contact`, `on_turn_end`, `on_hp_threshold`, `on_status`, `on_knock_out` ; objets : aussi `on_use`.
- `target` (sur qui) : `self`, `opponent`, `ally`, `all_allies`, `all_opponents`, `field`, `all`.
- `stat` : `hp`, `atk`, `def`, `spa`, `spd`, `spe`, `accuracy`, `evasion`, `crit`. `unit` de `value` : `multiplier`, `stages`, `fraction` (des PV max), `percent`, `turns`, `flag`.
- Version de jeu : `game_id`. Un effet qui ne rentre pas dans le vocabulaire n'a pas de ligne : on n'invente pas de code. Le remplissage est le **lot 5e, à planifier après 5d**.

**Règles.** Données du jeu d'abord (PKHeX, GAME_MASTER). Sinon un fait n'est publié que si deux des trois encyclopédies (Bulbapedia, Serebii, Poképédia) le confirment par lecture structurée ou passage de texte ; PokeAPI et Showdown servent de point de départ et n'ont pas de voix. Un fait confirmé par moins de deux sources ne devient pas une ligne : un écart `open` garde la valeur revendiquée et les sources qui l'énoncent. Les valeurs propres à Champions (Poképédia) sont écartées. Aucune prose de wiki n'est stockée.

**Contenu.**
- **Tables des types** : `gen1` (15 types, 82 cases ≠ 1), `gen2-5` (17 types, 110), `gen6+` (18 types, 120) ; chaque case est confirmée par Bulbapedia et Poképédia (et Serebii pour gen2-5), PokeAPI et Showdown en citations sans voix pour gen6+. `type_chart_game` rattache les jeux (Légendes Arceus, Z-A et Champions à `gen6+` ; Home n'a pas de table).
- **Constantes** (`battle_constant`, une ligne par jeu et par clé) : `crit_multiplier` (2 en gén. II à V, 1,5 depuis la gén. VI, formule en gén. I), `crit_stage_rates` (gén. III à IX), `stab`, `stab_adaptability`, `stab_tera_same`, `stab_tera_other`, `stage_multipliers` (gén. III+), `stage_multipliers_accuracy` (gén. V+), `damage_base`, `damage_random` (gén. III+), `stat_formula` (hors LGPE), `duration.<effet>` (tours) et `residual.<effet>` (fraction des PV max). Constantes GO du GAME_MASTER (`stab` 1,2 ; `pvp.*`, `raid.*`, `shadow.*`, `weather.attack_bonus`), sans doublon avec `go_setting`.
- **Météo, terrains, salles** : 13 effets des jeux principaux et 7 météos GO. `field_effect_modifier` ne garde que des multiplicateurs (Soleil, Pluie, Tempête de sable, Neige, Champs 1,5 puis 1,3 depuis la gén. VIII, Gravité 5/3 en gén. IV, météos GO ×1,2). Les jeux concernés sont ceux où la capacité existe (génération d'introduction ; LGPE exclu ; BDSP seulement pour les capacités jusqu'à la gén. IV).
- **Natures** : 25 (5 neutres), effets confirmés par trois wikis ; noms en 10 langues depuis les textes du jeu.
- **Altérations** : 9 (brûlure, paralysie, poison, poison grave, gel, sommeil, confusion, attraction, peur) ; effets chiffrés publiés seulement s'ils sont confirmés (brûlure, paralysie, poison, poison grave, confusion, sommeil).

**Non publié (écarts `open`)** : critique gén. II (Bulbapedia 17/256 et 85/256 contre 1/16 et 1/3 chez Poképédia et Serebii), étages de stats gén. I-II, précision gén. III-IV, aléa des dégâts gén. I-II, Gravité depuis la gén. V (6840/4096 contre 5/3), STAB Téra + Adaptabilité (2,25), durée de Distorsion, brûlure gén. I (1/16 contre « 1/8 avant la gén. VII »), dégel (Poképédia ne donne que la valeur de Champions). Les noms localisés des altérations ne sont pas publiés (aucun texte de jeu extrait).

**API.** `battle/index.json`, `battle/constants.json`, `battle/constants/{game_id}.json`, `battle/field-effects.json`, `battle/status.json`, `battle/natures.json` ; `type/charts.json` contient désormais les quatre tables. Rapport : `reports/phase5-battle.md`.

Reportés : liens Z / Max / G-Max (`move_variant_link`, vide), talents et objets (lot 5e, après 5d), raids Max / Téra / GO détaillés, formats de combat.

## 29. Phase 5, lot 5b : drapeaux, effets de stats, G-Max, liens Z/Max/G-Max (schéma 1.5.0, données 2026.12.02.2)

Le schéma 1.5.0 n'est pas modifié. Le lot remplit `move_game.flags` / `target` / `makes_contact` / `effect_chance`, `move_effect_stat`, et `move_variant_link` (Z typé, Z exclusif, Max, G-Max).

**Identifiants G-Max (plage réservée, pas une nouvelle table).** PKHeX et les dumps de jeu n'attribuent pas de numéro officiel aux capacités G-Max (la liste Bulbapedia « List of G-Max Moves » recommence à 1 ; PokeAPI non plus). Les 33 capacités uniques reçoivent les identifiants **20001–20033**, dans l'ordre de cette liste, hors des numéros officiels 1–920 et des Shadow 10001–10018. Les 34 formes Gigamax sont couvertes : les deux formes de Salarsen partagent Choc G-Max (20013). Les lignes vont dans `move` (`kind=gmax`), `move_game` (jeux `sw`, `swisle`, `swcrown`), `translation` et `move_variant_link` (`form_id` obligatoire pour `kind=gmax`). Alias `external_id` : systèmes `showdown` et `gmax-reserved-index`.

**Z exclusifs et Tonnerre.** Les Z exclusifs rentrent dans le schéma comme unique lien `z` de la capacité de base (`form_id` interdit pour `kind=z`). Exception : Tonnerre (85) a deux Z exclusifs (700 Stoked Sparksurfer, 719 10,000,000 Volt Thunderbolt). L'index unique et le CHECK interdisent de les stocker sans changer la structure : ils restent en écart `open` ; le Z typé (647) est conservé. Un `form_id` (ou une autre clé) devra être validé plus tard. Gardien d'Alola (698) n'a pas été confirmé sur Poképédia au moment de l'import : non publié.

**Règle de publication.** Données du jeu d'abord ; sinon 2 des 3 encyclopédies. Showdown / PokeAPI : amorce sans voix. Drapeaux et noms d'une seule source : non publiés. Noms G-Max : ja/en/fr lorsqu'ils concordent. `extra` Légendes Arceus / Z-A : pas de dump au schéma clair, laissé vide.

**API.** `battle/gmax.json`, `battle/variants.json` ; `move/{id}.json` enrichi (flags, cible, contact, effets, variantes). Rapport : `reports/phase5b-battle.md`.

## 30. Correction des capacités Psy manquantes (données 2026.12.02.3)

Pas de changement de schéma. Cause : à partir de la Gen. III, Serebii nomme la liste du type Psy `psychict.shtml` (parce que `psychic.shtml` est la page de la capacité Psychic). Le collecteur ne prenait que `psychic.shtml` / `type/psychic.shtml`, donc **aucune** capacité Psy n'était dans les attackdex Gen. III à IX. Sans source de rang 2, `move_game` omettait toutes les capacités Psy pour rs, frlg, e, dp, pt, hgss, bw, b2w2, xy, oras, sm, usum et sw (rb, y, gs, c et sv n'étaient pas touchés : listes RBY/GS déjà au bon URL, sv s'appuie aussi sur Poképédia).

Correction : le collecteur accepte `{type}t.shtml`, les listes sont rechargées, l'import (y compris le lot 5b) recrée les lignes `move_game` à partir de PKHeX (types, PP) plus Serebii, et les liens Z typé 648/649, Max Psy (769) et G-Max Gravitas (20016, forme `826-gmax`). Effet collatéral attendu : les listes DP corrigent aussi la précision factice « 100 » des capacités de statut Gen. I–III (repli déjà prévu dans `serebii_move`), ce qui débloque 8 capacités Psy de statut sur rb, y, gs et c ; quelques lignes sv absentes (dont Barrier, complètement manquante) réapparaissent. Les learnsets ne sont pas modifiés.

## 31. Phase 5, lot 5c-1 : paliers et boss de raid (schéma 1.5.0, données 2026.12.02.4)

Tables `raid_tier` et `raid_boss` (déjà au schéma 1.5.0). Pas de nouvelle table. Les antres Épée/Bouclier restent reportées (lot 5c-2).

- Boss Téra 1–6★, de distribution et 7★ : 930 lignes depuis PKHeX (`EncounterTera9`, `EncounterDist9`, `EncounterMight9`).
- Paliers Téra : Paldea 1–7★, Septentria et Terra-Dôme 1–6★. Niveau en combat, niveau à la capture, multiplicateur de PV et Points de Ligue : 2 sources sur 3. Multiplicateur 7★ : ×30 (Serebii + Bulbapedia), écart Poképédia ×25. Exceptions par boss : seulement si deux sources s'accordent (aucune publiée). Bouclier 5★ de Paldea : ×0,2 / ×0,35 / ×0,75 (Bulbapedia + Serebii) ; les autres boucliers, une seule source, restent ouverts.
- Dates des 7★ : une fenêtre n'est publiée que si deux sources donnent les mêmes bornes. Les trois doublons PKHeX (Pikachu Eau, Roaring Moon Dragon, Iron Valiant Fée) n'ont pas de date, écart `open`.
- Paliers max-raid (Épée/Bouclier, 1–5★) : 10 tours et 4 K.O. (trois sources). Niveaux, PV et boucliers reportés avec les antres.
- Combats Max GO (paliers 1–6) : coût en particules, et XP quand deux sources s'accordent. PV, CPM et durée : Bulbapedia seule, non publiés. Les 13 paliers GO déjà publiés ne sont pas modifiés.

## 32. Phase 5, lot 5d : ligues PvP de GO (schéma 1.5.0, données 2026.12.02.5)

Pas de nouvelle table : tout est dans `battle_constant`, avec `game_id='go'` et des clés `pvp.*` (comme les clés `pvp.*` du lot 5a). `go-pvp` n'est pas une ligne de `game` (clé étrangère de `battle_constant`) : la vue `battle/constants/go-pvp.json` n'existe que comme endpoint.

- Ligues Super, Hyper et Master : plafond de PC (1500 / 2500 / 10000), PC minimum de déblocage (Hyper 1500, Master 2500 avec 3 Pokémon), taille d'équipe (3), espèces interdites et Méga-Évolutions autorisées viennent des gabarits `COMBAT_LEAGUE_DEFAULT_*` du GAME_MASTER (données du jeu). Les wikis servent de contrôle : leurs écarts sont consignés (Master « sans limite » côté wikis contre 10000 dans le jeu ; durée du combat 4 minutes côté Pokémon GO Wiki contre 270 s dans le jeu).
- Minuteurs et paliers de stats de combat : `COMBAT_SETTINGS` et `COMBAT_STAT_STAGE_SETTINGS` (manche 270 s, changement 45 s, remplacement après K.O. 12 s, paliers −4 à +4).
- Boucliers : 2 par combat, retenu parce que Bulbapedia et le Pokémon GO Wiki sont d'accord ; Serebii parle d'un nombre fini sans le donner (écart consigné, pas une voix contre).
- Priorité de l'attaque chargée (CMP) : seule Bulbapedia la décrit (Attaque la plus haute d'abord, égalité tirée au hasard) ; ni le Pokémon GO Wiki, ni Serebii, ni le GAME_MASTER ne la confirment. Non publiée, écart `open` `pvp.charged_priority`.
- Poképédia n'a aucune page sur les combats de GO : les trois voix sont Bulbapedia, Serebii et le Pokémon GO Wiki, comme pour les autres mécaniques GO (lot 4b).
- Énergie, puissance et tours des capacités PvP : déjà dans `go_move_stats` (lot 4a) et exposés par `go/moves.json` et `go/move/{id}.json` (champ `pvp`) ; contrôle contre `pvp-moves.json` du Pokédex dans `reports/phase5d-pvp.md`.
- Endpoints : `go/pvp.json` et `battle/constants/go-pvp.json`.
- Reporté : saisons et classements de la Ligue de Combat GO, coupes et formats spéciaux (Petite Coupe, Premier, Remix, Méga), règles de CP des Méga-Évolutions, dégâts des boucliers et IA des PNJ.

## 33. Phase 5, lot 5e : effets des talents et des objets tenus (schéma 1.5.0, données 2026.12.02.6)

Remplissage de `ability_effect` et `item_effect` (créées vides au lot 5a). Pas de nouvelle table, aucun CHECK élargi. Script : `scripts/phases/phase5e.py` (liste de départ dans `effects_data.py`, lecture des pages dans `effects_lib.py`), pages : `scripts/fetch/fetch_effects.py`.

- **Sources.** Les dumps du jeu (PKHeX) ne contiennent pas d'effets de combat, seulement des noms et des textes : pas de niveau « données du jeu ». Un effet n'est publié que si deux encyclopédies sur trois (Bulbapedia, Poképédia, Serebii) le confirment par lecture structurée du texte de la page (talent ou objet, statistique, type, statut, valeur) ; sinon, écart `open` (effet revendiqué et sources qui l'énoncent) et pas de ligne. PokeAPI et Showdown ne votent pas. Aucun texte de wiki n'est stocké : seules les valeurs structurées figurent dans la base et dans les citations.
- **Contrôle de la lecture.** Un test à vide avec des effets faux (autre statistique, autre type, signe inversé) n'a été confirmé par deux sources que 2 fois sur 145 : la lecture est stricte sans être exempte de faux positifs. Elle lit la section « Effet » en entier, toutes générations confondues : une valeur d'une ancienne génération peut donc confirmer une ligne.
- **Jeu.** Toutes les lignes sont pour `sv` (mécanique de la génération IX). Un talent que portent aucune forme de `sv` (par exemple Normalise, Épine de Fer) n'a pas de ligne. Pas de lignes pour les autres jeux : les effets qui ont changé de génération en restent à la valeur actuelle.
- **Objets.** `item_effect.item_id` référence `item(id)` et `item` ne contenait que les 44 objets d'évolution : les objets tenus qui ont au moins un effet publié sont ajoutés à `item` (lignes seulement, catégorie PokeAPI, noms en 10 langues PKHeX + PokeAPI comme au lot 1b). Un objet absent de la liste de `sv` n'est pas proposé.
- **Couverture.** Voir `reports/phase5e-effects.md` : talents et objets avec effets, effets par `effect`, effets `open`.
- **Ce qui ne rentre pas dans le vocabulaire (non publié, à décider par le propriétaire du projet).** Le vocabulaire décrit le quoi, le quand et sur qui, pas la condition. Sont donc exclus : (1) les effets conditionnés par la météo ou un terrain (Chlorophylle, Nage Libre, Force Sable, Cuvette, Peau Sèche en soleil, Force Soleil…), car `field_effect_id` est réservé à `weather_set` / `terrain_set` ; (2) les effets conditionnés par la catégorie ou la puissance de la capacité (Technicien, Poing de Fer, Sans Limite, Force Brute…) ; (3) l'efficacité du coup (Filtre, Solide Roc, Multiécaille, Lentille) ; (4) les seuils de PV autres que le tiers des talents « pinch » (Défaitiste, Berserk) ; (5) l'espèce du porteur (Orbes, Bâton, Poudre Métal) ; (6) les effets d'entrée ou de sortie (Régé-Force, Médic Nature), de piège (Marque Ombre, Piège) et de priorité conditionnelle (Farceur, Ailes Bourrasque) ; (7) pour les objets, `weather_extend` / `terrain_extend` : `item_effect` n'a pas de colonne pour dire quelle météo (Roche Humide, Roche Chaude…) ; (8) les Gemmes, Méga-Gemmes et Cristaux Z. Deux pistes, non engagées : lire `field_effect_id` comme condition de météo ou de terrain pour les talents, ou ajouter une colonne de condition (changement de structure).
- **Endpoints.** `battle/abilities.json` et `battle/items.json` (effets par talent ou objet, noms en 10 langues, statut de vérification, `open_questions`), listés dans `battle/index.json` et `index.json`.
- **Reporté.** Les autres talents et objets, les autres jeux, les effets des capacités (déjà aux lots 5a–5b) et les Gemmes.

## 34. Phase 5, lot 5e2 : condition structurée des effets (schéma 1.6.0, données 2026.12.02.7)

Migration `0007_effect_condition.sql` (validée par le propriétaire du projet : « Oui, ajoute la colonne condition. »). Elle ne fait qu'ajouter : 4 colonnes NULLables à la fin de `ability_effect` et de `item_effect`, aucune table, aucune ligne, aucun index ni aucune contrainte existante modifiés. Script : `scripts/phases/phase5e.py` (conditions dans `effects_data.py`, lecture dans `effects_lib.py`), rapport : `reports/phase5e-effects.md`.

- **Structure choisie.** `condition_kind` (vocabulaire fermé par CHECK), `condition_field_effect_id` (clé étrangère vers `field_effect`, seulement pour la météo et les terrains), `condition_ref` (texte : catégorie, efficacité, type, espèces ou forme) et `condition_value` (réel : fraction de PV). C'est la forme `condition_kind` / `condition_ref` / `condition_value` proposée, plus une colonne : une seule colonne `ref` ne peut pas porter une clé étrangère vers `field_effect`, et la demande était une référence vers cette table. Un CHECK sur `condition_value` impose la cohérence : condition NULL = les 4 colonnes NULL ; `weather`/`terrain` exigent `condition_field_effect_id` ; `move_category` n'accepte que physical, special, status ; `effectiveness` que super-effective, not-very-effective ; `move_type`, `holder_type`, `species`, `form` exigent `condition_ref` ; `hp_at_most` et `hp_at_least` exigent `0 < condition_value ≤ 1` ; `contact` n'a rien d'autre.
- **Une condition par ligne.** Plus simple que deux colonnes de conditions ; deux conditions à la fois (Gale Wings : Vol et PV pleins) n'ont pas de ligne. Pour `weather_extend`, la condition désigne la météo prolongée (Damp Rock : `weather` / `rain`, valeur 3 tours). Une espèce multiple s'écrit en liste d'identifiants (`104,105` pour Thick Club) : une ligne par espèce serait refusée par l'index unique.
- **Index uniques inchangés.** `ability_effect_key` et `item_effect_key` ignorent la condition, comme en 1.5.0 : deux lignes qui ne diffèrent que par la condition sont refusées. Conséquence : le Prolongateur de terrain (4 terrains, même effet) n'a pas de ligne ; le recréer avec la condition dans l'index n'est pas un ajout, donc à décider par le propriétaire du projet. Les références `move_type`, `holder_type`, `species` et `form` n'ont pas de clé étrangère (une colonne, plusieurs tables) : les tests les vérifient.
- **Lignes existantes.** Elles gardent une condition NULL, sauf quand la colonne les corrige : talents de seuil de PV (Blaze, Overgrow, Torrent, Swarm : `hp_at_most` 1/3), Sturdy et Focus Sash (`hp_at_least` 1), Weak Armor (physique), Aftermath (contact), Zen Mode et Shields Down (`hp_at_most` 0,5), Pixilate et alliés (capacité de type Normal).
- **Lecture des pages restreinte à la génération IX.** Les sous-sections « Generation … » de Bulbapedia et « Génération … » de Poképédia sont triées : on garde le texte hors sections, les blocs qui couvrent la IX (« onward », « à IX »), et les blocs qui suivent le premier bloc du groupe (ce sont les changements qui mènent aux règles actuelles) ; le premier bloc, qui énonce les règles les plus anciennes, est écarté. Serebii et les textes sans sous-sections sont lus en entier (limite : une valeur ancienne citée dans une phrase peut encore confirmer).
- **Test à vide refait.** 374 lignes fausses fabriquées (autre stat, autre type, signe ou valeur changés) : 29 confirmées par deux sources avec la lecture de toute la section, 28 avec la lecture génération IX. Ce taux (7,5 %) n'est pas comparable aux « 2 sur 145 » du lot 5e (jeu de lignes fausses différent, plus agressif) ; la restriction de génération ne change que peu, car la plupart des pages ne datent pas leurs sections. Le test à vide a aussi révélé deux champs que la lecture ignorait (type d'un `stat_stage`, stat d'un `berry_threshold`) : corrigés, ce qui a fait passer les faux positifs de 49 à 28.
- **Ce qui ne rentre pas dans la condition (non publié).** Drapeaux de capacités (poing, morsure, pulsation : Iron Fist, Strong Jaw, Mega Launcher, Tough Claws), puissance ≤ 60 (Technician), « joue après la cible » (Zoom Lens), type du porteur « pas Poison » (dégâts de la Black Sludge), Eviolite (non évolué), Gale Wings, Prolongateur de terrain (index unique), et les deux talents As One (les pages décrivent une combinaison de talents, pas un effet chiffré).
- **Reporté.** Les autres talents et objets, les autres jeux, la condition dans l'index unique, les drapeaux de capacités.

## 35. Phase 5, lot 5c-2 : antres Dynamax d'Épée/Bouclier (schéma 1.6.0, données 2026.12.02.8)

Pas de nouvelle table : les boss vont dans `raid_boss` (kind `max-raid`, déjà au schéma 1.5.0) et les paliers manquants dans `raid_tier`. Le schéma reste en 1.6.0.

- **Données du jeu (PKHeX, `Encounters8Nest`).** Espèce, forme, étoiles (MinRank–MaxRank, 1–5★), version (Épée / Bouclier), Gigamax, talent, IV parfaits, niveau Dynamax, numéro de table (`NestIndex` + 1, aligné sur les « Den N » de Serebii). 4 640 lignes pour les tables 1–197 (Zone Sauvage `sw` 1–93, Île Isolarmure `swisle` 99–157, Couronneige `swcrown` 158–197). Les tables 94 à 98 n'ont aucune entrée dans PKHeX.
- **Antres Dynamax de la Couronneige (Max Lair).** 273 lignes, jeu `swcrown`, palier `lair`, lieu `max-lair`, depuis `DynAdv_SWSH`. Sans taux (données du jeu seulement).
- **Cristaux de la Couronneige.** 13 lignes, palier `crystal`, depuis `Crystal_SWSH`.
- **Taux et lieux.** Absents de PKHeX. Un taux n'est publié que si Serebii et Bulbapedia donnent le même total par (espèce, étoiles). 3 959 lignes ont un `rate_pct`. Quand la somme est d'accord mais que plusieurs entrées (talent / IV) se partagent ce total sans répartition identifiable, `rate_pct` reste vide et un écart `open` est consigné (83 tables, 553 entrées PKHeX). Un lieu n'est publié que s'il figure chez les deux ; un seul lieu d'accord va dans `location_id`, plusieurs dans `extra.locations`. Poképédia n'a pas de pages d'antres : elle ne vote pas.
- **Paliers.** 12 lignes `raid_tier` ajoutées (`swisle` 1–5★, `swcrown` 1–5★, `lair` et `crystal`). Les 1–5★ de `sw` existaient déjà (10 tours, 4 K.O.). Règles, niveaux, PV et boucliers des nouveaux paliers restent vides (reportés).
- **Couverture.** 197 pages Serebii (Den 1 à 197). 512 blocs Bulbapedia (`<Lieu>/Dens`), dont 187 tables rapprochées et 6 blocs sans correspondance. 10 tables absentes de Bulbapedia (une seule source, lieux et taux non publiés). Pages `/Dens` absentes : Watchtower Lair, Master Dojo, Tower Summit, Lakeside Cave, Roaring-Sea Caves, Freezington.
- **Endpoint.** `raid/dens.json` (antres groupées par numéro de table, plus `max_lair` et `crystals`), listé dans `raid/index.json` et `index.json`. `raid/bosses.json` reste limité aux 930 boss Téra.
- **Reporté.** Antres de distribution (`EncounterStatic8ND`, Dist_SW / Dist_SH). Niveaux, PV et boucliers des paliers max-raid (déjà reportés au lot 5c-1).

## 36. Phase 6, lot 6a : liens vers les pages des lieux, Rouge/Bleu à HGSS (schéma 1.7.0, données 2026.12.03.1)

Nouvelle table `location_link` (migration 0008, additive). Le schéma passe en 1.7.0.

- **Périmètre.** Les 294 lieux de `location_game` pour `rb`, `y`, `gs`, `c`, `rs`, `e`, `frlg`, `dp`, `pt` et `hgss` (Kanto 86, Sinnoh 78, Hoenn 77, Johto 53). Un lien vaut pour le lieu, tous jeux confondus (`game_id` vide) ; un lieu partagé avec un jeu d'un autre lot garde le même lien.
- **Collecte (`scripts/fetch/fetch_location_links.py 6a`, cache `cache/maps/links_6a.json`).** Bulbapedia et Poképédia par leur API MediaWiki : titres candidats tirés des noms officiels anglais et français (préfixe ou suffixe de région d'abord, puis le nom seul ; noms en capitales des générations 1 à 4 ramenés en casse normale), redirections suivies jusqu'au titre canonique, homonymies écartées (`pageprops.disambiguation`, catégorie « Homonymie »), liens interlangues. Si une seule des deux wikis est trouvée par le nom, on suit son lien interlangue. Serebii : index Pokéarth de la région (liste déroulante), les variantes par génération (`/kanto/1st/`…) étant exclues. Puis un GET de chaque URL retenue. User-Agent honnête, une requête par seconde et par site. On garde le statut HTTP, l'URL finale, le titre, la révision et une empreinte, rien d'autre.
- **Règle de publication.** Un lien est publié s'il répond HTTP 200 sans redirection, n'est pas une page d'homonymie, et qu'au moins une autre source confirme qu'il s'agit du même lieu (deux sources sur trois). Confirmations : Bulbapedia ↔ Poképédia par lien interlangue (dans un sens au moins, sans contradiction dans l'autre) ; Bulbapedia ↔ Serebii par titre (préfixe de région retiré) égal au `<title>` Pokéarth, même région ; Poképédia ↔ Serebii par le lien interlangue anglais de Poképédia. `verification` : `unanimous` si les trois sources sont publiées pour le lieu, `majority` sinon ; `citation` : la page elle-même et les pages qui la confirment. Chaque source non publiée donne un écart `open` dans `discrepancy` (clé `["location", <lieu>, <source>]`) avec la raison.
- **Résultat.** 855 liens (Bulbapedia 293, Poképédia 292, Serebii 270) ; 807 `unanimous`, 48 `majority`. 293 lieux sur 294 ont au moins un lien. 27 écarts ouverts : 22 lieux absents de l'index Pokéarth (sous-lieux comme les sept chambres de Tanoby, les ruines de Sinnoh, Mont Couronné, Tohjo Falls, fonds marins), 2 pages Serebii non confirmées faute de titre identique (`Magma Hideout` contre `Team Magma Hideout`, `Battle Tower` contre `Battle Tower (Generation III)`), le Repaire Rocket (`team-rocket-hq` : Bulbapedia `Team Rocket HQ` et Poképédia `Repaire Rocket` → `Team Rocket Hideout` ne se confirment pas) et le Jardin Trophée côté Poképédia (redirigé vers `Manoir Pokémon (Sinnoh)`). Détail : `reports/phase6a-details.json`.
- **Endpoint.** `map/{game_id}.json` pour les dix jeux du lot (tous les lieux du jeu, avec leurs liens et, s'il y a lieu, les sources non résolues), `map/index.json`, et les entrées `map_index` / `map` dans `index.json`.
- **Reporté.** Cartes de région (`game_map`, kind `map`) et cartes interactives, positions (`map_position`), pages propres à une génération (Pokéarth `/1st/`…), liens par jeu (`game_id`), lots 6b et suivants (générations 5 à 9, LGPE, BDSP, Légendes).

## 37. Phase 6, lot 6b : liens vers les pages des lieux, Noir/Blanc à Let's Go (schéma 1.7.0, données 2026.12.03.2)

Aucun changement de schéma : les liens vont dans `location_link` (migration 0008, lot 6a). Mêmes règles que le 6a : HTTP 200 sans redirection, pas d'homonymie, deux sources sur trois d'accord, un lien par lieu et par site (`game_id` vide), seulement le lien (ni texte ni image), un écart `open` par source non résolue.

- **Périmètre.** Les 229 lieux de `bw`, `b2w2`, `xy`, `oras`, `sm`, `usum` et `lgpe` qui n'étaient pas déjà dans le 6a (Alola 90, Unova 78, Kalos 44, Hoenn 17). Un lieu partagé avec le 6a garde ses liens ; l'endpoint de chaque jeu les reprend.
- **Collecte.** `scripts/fetch/fetch_location_links.py 6b` (cache `cache/maps/links_6b.json`), même méthode que le 6a. Particularités : Pokéarth des générations 5 à 7 titre ses pages « `<Lieu> - <Région> - Serebii.net Pokéarth` » (les générations 1 à 4 : « Pokéarth - `<Région>` - `<Lieu>` ») ; les deux formes sont lues. Les noms avec apostrophe typographique (Hau’oli, Kala’e, Ula’ula) sont essayés avec l'apostrophe droite des wikis ; « Cold Storage/PWT » est ramené à « Cold Storage ». Quatre lieux n'ont aucun nom dans la base (`accumula-town`, `alola-route-1`, `malie-city`, `royal-avenue`) : le titre anglais est tiré de l'identifiant (région retirée, mots capitalisés), et la page Poképédia est trouvée par le lien interlangue de Bulbapedia.
- **Résultat.** 671 liens nouveaux (Bulbapedia 228, Poképédia 225, Serebii 218), 1 526 au total ; 1 452 `unanimous`, 74 `majority`. 16 écarts `open` pour le lot (43 au total avec le 6a). Détail : `reports/phase6b-details.json`.
- **Écarts typiques.** Lumiose City côté Serebii : la page de Kalos redirige vers le hub de Légendes Z-A (`/pokearth/lumiosecity/`), donc non publiée. Lieux absents de l'index Pokéarth (Safari Amis, Grotte Inconnue, QG secret de la Team Flare, Grotte Cachée, Chambre d'Épreuve). Pavés Mirage (Serebii `Mirage Cave` contre Bulbapedia `Mirage Caves` : pluriel, non confirmé). Bradley Prix (sous-lieu « Thrifty Megamart (Abandoned Site) » : trois titres différents). Poképédia sans page pour Megalo Tower ; Route Victoire côté Poképédia est une homonymie.
- **Endpoint.** `map/{game_id}.json` pour `bw`, `b2w2`, `xy`, `oras`, `sm`, `usum` et `lgpe` ; `map/index.json` liste les 17 jeux des lots 6a et 6b.
- **Reporté.** Cartes de région (`game_map`) et positions, pages propres à une génération, lots 6c (Galar, Hisui, BDSP) et 6d (Paldea, Z-A).

## 38. Phase 6, lot 6c : liens vers les pages des lieux, Épée/Bouclier, BDSP et Légendes Arceus (schéma 1.7.0, données 2026.12.03.3)

Aucun changement de schéma. Mêmes règles que les lots 6a et 6b (HTTP 200 sans redirection, pas d'homonymie, deux sources sur trois, un lien par lieu et par site avec `game_id` vide, liens seulement, écart `open` par source non résolue).

- **Périmètre.** Les 153 lieux de `sw`, `swisle`, `swcrown`, `bdsp` et `la` qui n'étaient pas dans les lots précédents (Galar 82, Hisui 46, Sinnoh 25). Les lieux de Sinnoh déjà traités au 6a (BDSP en réutilise une grande partie) ne sont pas recollectés ; l'endpoint de chaque jeu les reprend.
- **Collecte.** `scripts/fetch/fetch_location_links.py 6c` (cache `cache/maps/links_6c.json`), puis `--categories` pour ajouter les catégories Bulbapedia des pages retenues (l'option ne fait aucune requête de page).
- **Sous-lieux de Légendes Arceus.** Poképédia n'a pas de page pour la plupart des sous-lieux de Hisui : le nom français redirige vers la page de la zone qui les regroupe (Terres Immaculées, Côte Lazuli, Plaines Obsidiennes, Contrefort Couronné, Marais Carmin, Colonnes Lances). Ce lien vers la page de regroupement est publié si le lien interlangue anglais de cette zone est une catégorie de la page Bulbapedia du sous-lieu (« Coronet Highlands » pour « Ancient Quarry » par exemple). La citation le mentionne (« grouping page »). 29 lieux sont dans ce cas (liste dans `reports/phase6c-details.json`, `grouped_pages`).
- **Noms contenant la région.** « Galar Mine » : le préfixe de région n'est plus retiré quand le titre Pokéarth est égal au titre complet. Corrige le cas, sans reprise des lots 6a et 6b.
- **Résultat.** 455 liens nouveaux (Bulbapedia 153, Poképédia 151, Serebii 151), 1 981 au total ; 1 899 `unanimous`, 82 `majority`. 4 écarts `open` : Stade de Motorby et Sommet de la Tour absents de l'index Pokéarth, Poképédia sans page pour la Chambre de la Colonne de Glace, et Temple de Sinnoh côté Poképédia (page non confirmée).
- **Endpoint.** `map/{game_id}.json` pour `sw`, `swisle`, `swcrown`, `bdsp` et `la` ; `map/index.json` liste 22 jeux.
- **Reporté.** Cartes de région et interactives (`game_map`), positions (`map_position`), pages propres à une génération, lot 6d (Paldea, Z-A). Reprise éventuelle des lots 6a et 6b avec la règle de la page de regroupement et celle du nom complet.

## 39. Phase 6, lot 6d : liens vers les pages des lieux, Écarlate/Violet et Légendes Z-A (schéma 1.7.0, données 2026.12.03.4)

Aucun changement de schéma. Mêmes règles que les lots précédents, y compris celles du 6c (page de regroupement confirmée par une catégorie Bulbapedia, titre complet quand le nom contient la région). Dernier lot de liens de la phase 6.

- **Périmètre.** Les 167 lieux de `sv`, `svmask`, `svdisk`, `za` et `zadlc` (Kalos/Illumis 101, Paldea 64, Terarium 2). Les jeux `svmask` (Masque Turquoise) et `svdisk` (Disque Indigo) sont des jeux distincts de `sv` dans `game` (kind `dlc`, parent `sv`), de même `zadlc` (Méga-Dimension) pour `za` : ils ont chacun leur `map/{game_id}.json`. Aucun de ces lieux n'était traité avant.
- **Collecte.** `scripts/fetch/fetch_location_links.py 6d`. Particularités de Serebii : Légendes Z-A est dans son propre répertoire Pokéarth (`/pokearth/lumiosecity/`, titres « `<Lieu> - Lumiose City - Serebii.net Pokéarth` ») et non dans `/pokearth/kalos/` ; Écarlate/Violet est réparti en `paldea`, `kitakami` et `terarium` (« Terarium in Blueberry Academy »). Chaque lieu est cherché dans les répertoires qui lui correspondent (`dirs` dans le cache) et la confirmation vérifie le répertoire et la région affichée dans le titre.
- **Illumis.** La page Pokéarth « Lumiose City » de Kalos (XY) renvoie désormais vers le hub de Z-A (`/pokearth/lumiosecity/`). Ce hub n'est donné à aucun lieu : le lieu `lumiose-city` (XY, lot 6b) garde son écart `open` côté Serebii (la page demandée n'existe plus que sous forme de redirection) ; aucun lieu de Z-A ne porte le nom de la ville entière (ce sont des arrondissements, avenues, places et zones sauvages), et un lien vers le hub serait un lien de ville, non de lieu. Les pages de Z-A elles-mêmes (`wildzone1.shtml`, `vertdistrict.shtml`…) sont publiées sous `lumiosecity`. Un test vérifie qu'aucun lien ne pointe vers le hub ni vers le répertoire `lumiosecity` pour un lieu d'XY ou ORAS.
- **Arrondissements de Z-A (« Bleu Sector 1 » à « Vert Sector 9 », 45 lieux).** Les wikis et Serebii décrivent l'arrondissement (District), pas chaque secteur. Le secteur renvoie à la page qui le regroupe : « Bleu Sector 1 » → Bulbapedia `Bleu District`, Poképédia `Valcyan` (« 1ᵉʳ arrondissement de Valcyan »), Serebii `Bleu District`. Le lien est publié parce que le lien interlangue anglais de Poképédia (`Valcyan` → `Bleu District`) est le titre Bulbapedia et le titre Pokéarth. Poképédia n'a pas de page `Jaunemont` : les 12 secteurs Jaune n'ont donc que Bulbapedia et Serebii (`majority`).
- **Résultat.** 464 liens nouveaux (Bulbapedia 167, Poképédia 151, Serebii 146), 2 445 au total ; 2 289 `unanimous`, 156 `majority`. 37 écarts `open` pour le lot (84 en tout pour les lots 6a à 6d).
- **Écarts typiques.** Serebii : avenues, places et postes de Z-A absents de l'index, Égouts (deux pages « Main Access » et « Canal Access »), Vieil immeuble (`Old House` chez Serebii), Zone Zéro profonde. Poképédia : secteurs Jaune sans page, Académie Uva (la page française regroupe les deux versions et renvoie à `Naranja Academy`), et Hyperspace Desolate Land / Primordial Sea dont la page française est celle de la capacité.
- **Endpoint.** `map/{game_id}.json` pour `sv`, `svmask`, `svdisk`, `za` et `zadlc` ; `map/index.json` liste 27 jeux.

### Bilan de la phase cartes (liens)

| Lot | Jeux | Lieux nouveaux | Liens nouveaux | Total cumulé |
|---|---|---|---|---|
| 6a | RBY à HGSS | 294 | 855 | 855 |
| 6b | BW à LGPE | 229 | 671 | 1 526 |
| 6c | SwSh, BDSP, LA | 153 | 455 | 1 981 |
| 6d | SV (et DLC), Z-A (et DLC) | 167 | 464 | 2 445 |

843 lieux, 2 445 liens vérifiés, 27 jeux couverts par un endpoint `map`.

- **À faire ensuite.** Lot 6e : `game_map` (cartes de région, kind `map` et `interactive`) puis `map_position` (coordonnées), qui exigent une carte de référence stable et un relevé. Reprise des lots 6a et 6b avec les règles du 6c (page de regroupement par catégorie Bulbapedia, titre complet des noms qui contiennent la région) et celles du 6d (arrondissements) pour réduire leurs écarts ouverts. Pages propres à une génération (`game_id`).

## 40. Phase 4, lot 4d : Pokémon GO, delta du GAME_MASTER du 2026-12-08 (schéma 1.7.0, données 2026.12.08.1)

Aucun changement de schéma. Seconde photo du GAME_MASTER (miroir alexelgt, commit `a25e2d4f`, `uploadTime` 1796727329611, soit le 2026-12-08), conservée à côté de celle du lot 4a (`cache/go/gm-alexelgt-delta.json`, clé de manifeste `go-gm:alexelgt:delta`, `scripts/fetch/fetch_go.py gmdelta`). Seules les lignes demandées sont rouvertes ; le reste garde la photo du 2026-11-30. Une ligne qui change est fermée (`valid_to` = veille de la photo, 2026-12-07) et une ligne neuve s'ouvre au 2026-12-08 ; sa vérification est recalculée et l'ancienne valeur reste en citation dissidente (discrepancy `game-data`). Clés `go_setting` `gm.delta_date` et `gm.delta_upload_ms`.

- **Concombaffe (771).** Déjà publié (97 / 224 / 146, eau, planque d'échange et de transfert permis). Nouveauté du GAME_MASTER : `SOAK_FAST` rejoint ses attaques rapides (`go_learnset`, `normal`, depuis 2026-12-08). Détrempage inchangé depuis la photo du 11-30 : PvE puissance 6, énergie 18, 1 000 ms ; PvP puissance 6, énergie 8, 2 tours (donc 6 de puissance en PvP et en raid). Sa disponibilité en raid 3★ n'est pas dans le GAME_MASTER : en attente. Son chromatique est déjà suivi (sorti le 2026-12-01).
- **Méga-Flagadoss.** Le GAME_MASTER ajoute son attaque exclusive `TEMP_EVOLUTION_MEGA_V0080_POKEMON_SLOWBRO` (eau, PvE 160, énergie -100, 3 500 ms, fenêtre 2 050–3 100 ms) et la relie à la Méga (`go_pokemon` `80-mega`, `extra.mega_move`). Le nom (Douche Froide+ selon l'annonce) n'est pas dans le GAME_MASTER (pas de texte) : aucun libellé publié. Côté PvP, le même fichier donne puissance 45, énergie -40, baisse d'Attaque cible de 1 cran à 100 % ; comme pour les autres attaques de Méga (lot 4b), les valeurs PvP ne sont pas publiées (`reports/phase4d-details.json`). Le Super Niveau Max n'existe pas dans le GAME_MASTER.
- **Méga-Mélodelfe (Clefable).** Même fichier : puissance PvE de son attaque exclusive 160 → 192 (ligne fermée, ligne neuve). C'est la seule attaque de Méga qui change : une puissance qui augmente avec le Méga-Niveau n'est pas représentable (voir plus bas).
- **Costumes des Fêtes d'hiver 2026.** Quatre gabarits dans le GAME_MASTER (`WINTER_2026_01`) : Saquedeneu (`114-winter202601`, 183/169/163), Bouldeneu (`465-winter202601`, 207/184/225), Axoloto de Paldea (`194-paldeawinter202601`, 75/66/146, base `194-paldea`) et Terraiste (`980-winter202601`, 127/151/277), avec leurs attaques (`go_learnset`). Catégorie `go-costume`, `go_costume` sans date ni chromatique, aucune ligne `go_release`, un écart `open` chacun : la date et le chromatique viennent de l'annonce et ne sont pas dans le GAME_MASTER ; deux wikis devront les confirmer (règle du lot 4c). Le total passe à 115 costumes (118 formes GO).
- **Non appliqué.** Les autres ajouts d'attaques (une quarantaine d'espèces) et les rééquilibrages PvP (13 attaques) de la photo : à traiter dans une photo complète (lot 4e). Costumes Dedenne, Moumouton, Simularbre, Chrysapile et Cadoizo : aucun gabarit 2026 dans le GAME_MASTER. Méga-Oniglali et Laser Glace+ : absents du GAME_MASTER. Dynamax et Gigamax (Sabelette d'Alola, Ramoloss, Écrapince, Salarsen, Lézargus) : aucun gabarit de forme ni de Pokémon. Chromatiques : Charbi (déjà `released`, sans date), Korillon (2024-02-16), Lézargus (2026-07-04) sont déjà suivis, rien d'ajouté ; Gigamax chromatique et Salarsen Gigamax absents. Circuit Alola (non officiel) : rien de publié ; le GAME_MASTER contient déjà des attaques `MULTI_ATTACK_*` (Silvallié) et des éléments `GOTOUR`, volontairement laissés de côté.
- **Demanderait un changement de schéma.** Une puissance qui augmente avec le Méga-Niveau (Laser Glace+ de la Méga-Oniglali, annoncée à 80 en PvP et 170 en raid, absente du GAME_MASTER ; Clefable passe déjà de 160 à 192) : `go_move_stats.pve_power` est un entier unique. Proposition : table `go_move_scaling(go_move_id, level, valid_from, valid_to, pve_power, pvp_power)`. Le Super Niveau Max (Méga au-delà du niveau Max) : table `go_mega_level(level, valid_from, valid_to, label, …)` plus une colonne sur `go_pokemon` ou `go_move`. Le Dynamax et le Gigamax de GO demanderaient `go_pokemon.variant` (ou une catégorie de forme `go-max`) et des rangs de Dynamax : une migration additive 0009 quand le GAME_MASTER les contiendra.


## 41. Phase 6, lot 6e (pilote) : carte de référence et positions de Rouge/Bleu (schéma 1.7.0, données 2026.12.08.2)

Aucun changement de schéma ; nouvelle source `pokered` (rang 1, données du jeu) dans `source`.

- **Carte de référence.** La town map du jeu, décrite par le désassemblage pret/pokered (commit `1982c0c7c5`, épinglé) : `data/maps/town_map_entries.asm` donne la case de chaque carte extérieure (`ExternalMapEntries`) et de chaque groupe de cartes intérieures (`InternalMapEntries`). C'est publique, stable (commit figé), et c'est la donnée du jeu elle-même, plus sûre qu'une image de wiki redessinée. `game_map` : `pokered-rb-kanto-town-map`, URL du fichier sur GitHub, 160 × 144 px (écran entier, 20 × 18 cases), `coord_system` = `game-units` ; repère dans la note : x, y = case stockée par le jeu (unités de 8 px, origine en haut à gauche), curseur 16 × 16 dessiné au pixel écran (8x + 16, 8y + 8). Aucune image copiée ; rendu visible chez Bulbapedia (`File:Kanto_Town_Map_RBY.png`, 160 × 136).
- **Positions.** 42 lieux de rb sur 42 (`location_game`). Villes, routes et routes maritimes : entrée extérieure ; donjons et bâtiments (Grotte Azurée, Cave Taupiqueur, Centrale, Parc Safari, Route Victoire, Mont Sélénite, Manoir, Tour Pokémon, Grotte, Îles Écume, Forêt de Jade) : case du groupe intérieur (unique pour chacun). `area_id` fait partie de la clé primaire (NOT NULL en table STRICT) : chaque lieu de rb a exactement une sous-zone, qui le couvre en entier, et c'est elle qui est renseignée (vérifié à l'import). Vérification `game-data`.
- **Contrôle.** Rectangles `<area>` de la carte Pokéarth Kanto de Serebii (`/pokearth/kanto/1st/`, dessin de style RFVF, 200 × 618) : transformation affine par axe ajustée sur 38 points (x' = 8,68 x + 42,6 ; y' = 6,58 y + 32,8), puis test « point dans le rectangle, marge 8 px ». 31 accords, 7 écarts consignés (règle `game-data`, la donnée du jeu fait foi) : Cave Taupiqueur (pokered place l'entrée de la Route 2, Serebii celle de la Route 11), Routes 7 et 8 (inversées chez Serebii), Tour Pokémon, Route 23, Route Victoire et Route 19 (dessin différent). 4 lieux sans zone vers leur page Pokéarth (Grotte Azurée, Parc Safari, Manoir, Carmin sur Mer, écrit « vermillion » chez Serebii).
- **Liens.** 38 liens `interactive` (Serebii, `game_id` = rb) vers `https://www.serebii.net/pokearth/kanto/1st/` : HTTP 200 sans redirection, zone de la carte qui pointe vers la page Pokéarth déjà publiée du lieu (lot 6a), plus pokered qui place le lieu (2 sources). Pas de lien `map` : aucune page de carte n'a de correspondance par lieu confirmée par 2 sources. Les 4 lieux sans zone ont un écart `open`.
- **API.** `map/rb.json` : `maps` (la ligne `game_map`) et, par lieu, `positions` (`map_id`, `area_id`, `x`, `y`) ; les liens dont le `game_id` est un autre jeu sont filtrés (Jaune reste inchangé). `map/index.json` : `maps` et `positions` par jeu.
- **Suite (estimation).** Jaune : même méthode (pokeyellow), quelques minutes. Or/Argent/Cristal : pokecrystal (`data/maps/landmarks.asm`, positions en pixels), un lot léger. Hoenn et RFVF : pokeemerald/pokefirered (`region_map_entries.h` : x, y, largeur, hauteur), un lot léger avec des rectangles en `shape`. Génération 4 : désassemblages incomplets (pokeplatinum, pokeheartgold), un lot moyen, sinon 2 sources. Générations 5 à 7 : pas de désassemblage exploitable, relevé sur les cartes image de Serebii et Bulbapedia (majorité de 2, coordonnées `normalized`), un lot par génération. Jeux 3D (EB à Z-A) : pas de town map en cases ; deux voies : coordonnées monde extraites des fichiers (pkNX, données de placement des lieux ; `game-units` en x/z) ou coordonnées `normalized` relevées sur deux cartes de wiki, plus des polygones pour les zones sauvages ; 2 à 3 lots par jeu. Points de schéma à surveiller : un lieu à plusieurs sous-zones sans position propre (il faudrait une ligne par sous-zone ou une clé de substitution), une 3e coordonnée (altitude) et les jeux à plusieurs cartes (Kitakami, Myrtille, Z-A).

## 42. Phase 6, lot 6e-2 : cartes de région et positions de Jaune, Or/Argent, Cristal, Rubis/Saphir, Émeraude, Rouge Feu/Vert Feuille (schéma 1.7.0, données 2026.12.08.3)

Aucun changement de schéma. Même méthode que le pilote (§41) : la donnée du jeu, lue dans le désassemblage pret au commit épinglé, fait foi (vérification `game-data`, source de rang 1 dans `source` : `pokeyellow`, `pokegold`, `pokecrystal`, `pokeruby`, `pokeemerald`, `pokefirered`) ; la carte Pokéarth de Serebii ne sert qu'au contrôle ; aucun code ni image n'est repris. Récupération : `scripts/fetch/fetch_region_maps.py` (commits constants) ; phase `scripts/phases/phase6e2.py`.

| Jeu | Cartes (`game_map`) | Source dans le dépôt | Repère | Positions | Contrôle Serebii : accords / écarts / sans zone | Liens interactive |
|---|---|---|---|---|---|---|
| y | 1 (Kanto) | `data/maps/town_map_entries.asm` | case de la town map (comme rb) | 42 / 42 | 33 / 5 / 4 | 0 (même page que rb) |
| gs | 2 (Johto, Kanto) | pokegold `data/maps/landmarks.asm` | pixel écran 160 × 144 (arguments de la macro `landmark`) | 82 / 83 | 68 / 7 / 7 | 75 |
| c | 2 (Johto, Kanto) | pokecrystal `data/maps/landmarks.asm` | idem | 82 / 83 | 68 / 8 / 6 | 0 (même page que gs) |
| rs | 1 (Hoenn) | pokeruby `region_map_sections.json` + `region_map_layout.h` | case de la grille 28 × 15 (x, y, largeur, hauteur) | 67 / 67 | 42 / 4 / 21 | 46 |
| e | 1 (Hoenn) | pokeemerald, mêmes fichiers | idem | 73 / 78 | 43 / 4 / 26 | 0 (même page que rs) |
| frlg | 4 (Kanto, Sevii 1-3, 4-5, 6-7) | pokefirered `region_map_sections.json` + 4 `region_map_layout_*.h` | case de la grille 22 × 15 | 72 / 81 | 60 / 5 / 7 | 65 |

- **Repères.** Les cartes à cases : x, y = case en haut à gauche de la section, `shape` = rectangle en coins de cases quand la section fait plus d'une case. Or/Argent/Cristal : les landmarks Kanto commencent à l'indice 47 (`KANTO_LANDMARK`), le bateau rapide est ignoré. Rouge Feu/Vert Feuille : le JSON ne donne que l'emplacement par défaut (0, 0, 1, 1) pour les donjons ; ils sont placés d'après la grille du calque des donjons (case unique ou rectangle plein ; Cave Taupiqueur a deux cases non contiguës : première case, les deux cases sont dans la citation). `area_id` : la seule sous-zone du lieu.
- **Contrôle.** Pour chaque carte, transformation affine par axe ajustée par moindres carrés sur les lieux dont la page Pokéarth a une zone (deux passes, rejet des points aberrants), puis test « point dans le rectangle, marge d'une case ». Désaccords (donnée du jeu gardée, écart `game-data`) : routes 7 et 8 (inversées chez Serebii, Jaune, Or/Argent, Cristal et Rouge Feu), Cave Taupiqueur, Tour Pokémon, Route 19 (Jaune), Route 2 (Cristal), Route 22 et 28, Lake of Rage, Celadon City (Or/Argent, Cristal), Green Path (Rouge Feu), Fortree City, Route 122, Lilycove City, Southern Island (Hoenn). La carte Pokéarth de Kanto suit la grille de Rouge Feu/Vert Feuille, d'où un contrôle très net pour ces jeux (60 accords sur 65).
- **Liens.** Une ligne `interactive` par lieu et par URL (la clé UNIQUE de `location_link` n'inclut pas `game_id`) : elle est portée par le premier jeu de la génération (rb : `/kanto/1st/`, gs : `/johto/` et `/kanto/2nd/`, rs : `/hoenn/`, frlg : `/kanto/3rd/`) ; y, c et e partagent la même page et n'ont donc pas de ligne propre. Toutes les URL répondent 200 sans redirection ; une ligne n'existe que si la carte Pokéarth a une zone vers la page du lieu déjà publiée et si le jeu place le lieu (2 sources). Les autres lieux de gs, rs et frlg ont un écart `open` (35 au total, clé `serebii-interactive-<jeu>`). Pour que y, c et e portent leur propre lien, il faudrait ajouter `game_id` à la clé UNIQUE : migration additive triviale, non faite sans accord.
- **API.** `map/{jeu}.json` : `maps`, `maps_note` et `positions` par lieu comme pour rb ; les liens `interactive` et les écarts ouverts d'un autre jeu sont filtrés.
- **En attente.** Lieux sans case propre : Bell Tower (gs, c), Birth Island, Faraway Island, Marine Cave, Terra Cave, Navel Rock (e) ; Silph Co. (nom du bâtiment sans section), Salles des Tanoby (6 chambres, section de groupe), S.S. Anne (frlg). Pokéarth renvoie 403 sur `/hoenn/3rd/`, non utilisé.

## 43. Phase 6, lot 6e-3 : schéma 1.8.0 (game_id dans l'unicité de `location_link`) et liens interactive propres à Jaune, Cristal et Émeraude (données 2026.12.08.4)

- **Migration 0009** (`db/migrations/0009_location_link_game.sql`, validée le 08/12/2026). La clé UNIQUE de `location_link` devient `(location_id, source_id, kind, language_id, url, game_id)`. SQLite ne sait pas modifier une contrainte : la table est reconstruite (copie de toutes les lignes, recréation des deux index), aucune ligne supprimée ni modifiée. Dans une contrainte UNIQUE, deux NULL sont distincts : l'unicité est donc un index UNIQUE sur l'expression `ifnull(game_id, '')`, qui traite NULL et `''` comme « aucun jeu ». Les 2 445 liens `page` (game_id NULL) restent valides et uniques entre eux. Changement additif : une contrainte élargie accepte tout ce que l'ancienne acceptait.
- **Liens interactive.** Une ligne par jeu et par URL. Jaune (38, page Pokéarth `/kanto/1st/`, comme rb), Cristal (76, `/johto/` et `/kanto/2nd/`, comme gs), Émeraude (47, `/hoenn/`, comme rs) reçoivent leurs propres lignes, avec `game_id` = `y`, `c`, `e`. Même règle : HTTP 200 sans redirection, zone de la carte vers la page publiée du lieu, et le jeu place le lieu (2 sources). Les ids des lignes existantes sont inchangés (161 lignes ajoutées, ids 2670 à 2830). Liens interactive au total : rb 38, y 38, gs 75, c 76, rs 46, e 47, frlg 65.
- **Nettoyage.** La clé des écarts ouverts « pas de zone Pokéarth » de rb (`serebii-interactive`) devient `serebii-interactive-rb`, comme les autres jeux (`serebii-interactive-<jeu>`) : le filtre par jeu de l'export est une seule règle. Nouveaux écarts ouverts : y 4, c 6, e 26.
- **Ids d'écarts stables.** Les 42 écarts `availability` (règle `manual`, lignes « breed » retirées) changeaient d'id et d'`opened_update_id` à chaque import : `chosen_value` vaut NULL en mémoire et `''` dans le CSV, donc la ligne précédente n'était pas retrouvée. La comparaison normalise maintenant NULL et `''` ; les ids et dates d'ouverture restent stables (test `DiscrepancyStableIds`).
- **Tests.** Version de schéma 1.8.0 dans les tests, comptes de liens y/c/e, test du pilote rb sur y (liens interactive de y), `LocationLinkUnique180` (unicité avec NULL et `''`, lignes conservées).

## 44. Phase 6, lot 6e-4 : cartes de région et positions de la génération 4 (Platine : données du jeu ; Diamant/Perle, HeartGold/SoulSilver : repli Serebii) (schéma 1.8.0, données 2026.12.09.1)

Aucun changement de schéma. Même méthode que §41 à §43, avec une règle de repli là où le désassemblage n'a pas de données lisibles.

- **Recherche dans les désassemblages** (arbres complets aux commits `79f40c44` pokeplatinum, `b623abef` pokediamond, `1bb969ba` pokeheartgold) :
  - **Platine** : `res/town_map/town_map_data.json` (zones, repères et 182 blocs `x, z` avec leur zone et leur repère ; constantes `TOWN_MAP_GRID_*` : 7 px par case). Donnée du jeu, rang 1, source `pokeplatinum` ajoutée à `reference.py`.
  - **Diamant/Perle** : pokediamond n'a aucun module town map ; rien de lisible.
  - **HeartGold/SoulSilver** : pokeheartgold n'a pour la carte du Pokématos que des limites de défilement (`fly_map.c`) ; les positions sont dans des données graphiques binaires. Rien de lisible.
- **Platine (pt)** : 1 carte (`pokeplatinum-pt-sinnoh-town-map`, grille 29 × 29, `game-data`), 69 positions sur 78 lieux. x, y = case (x, z) ; `shape` = rectangle en coins de cases quand les cases forment un rectangle plein ; sinon première case (ligne puis colonne) et les autres cases sont dans la citation (Mt. Coronet, Route 205 : zones nord et sud réunies). Zone et repère de même nom (Ligue, Route Victoire, Mont Foré…) occupent la même case. Alias : Eterna City (`eternia_city` dans le JSON), Lake Verity (`verity_lakefront`), Snowpoint Temple (`snowpoint_temple_and_gym`), Mining Museum (`oreburgh_museum`). Sans entrée propre, donc sans position : Distortion World, Iceberg Ruins, Iron Ruins, Rock Peak Ruins, Lake Acuity, Lake Valor, Sendoff Spring, Maniac Tunnel, Trophy Garden.
- **Contrôle Serebii (pt)** : même ajustement affine par axe que §42 (échelle 7,0 px par case des deux côtés, 49 points retenus sur 54) : 53 accords, 1 désaccord, 15 lieux sans zone. Le désaccord est Resort Area : le rectangle Pokéarth de Resort Area est identique à celui de Twinleaf Town (erreur de Serebii) ; écart `game-data`, la donnée du jeu fait foi.
- **Repli Serebii (dp, hgss)** : positions lues dans les `<area>` de la carte Pokéarth (`/sinnoh/` pour Diamant/Perle ; `/johto/` et `/kanto/4th/` pour HeartGold/SoulSilver), une seule source : statut `single-source` pour les `game_map`, `map_position` et liens. Coordonnées en pixels de l'image Pokéarth (`pixel-top-left`), x, y = coin haut gauche de la première zone dont le lien est la page publiée du lieu, `shape` = rectangle de la zone ; la note de chaque carte dit qu'il s'agit d'un repli et que l'image est le dessin commun de Serebii, pas la carte du jeu. Aucune position inventée : un lieu sans zone vers sa page publiée reste sans position et reçoit un écart `open` (`serebii-interactive-<jeu>`). dp : 1 carte, 53 positions sur 71 lieux ; hgss : 2 cartes (Johto 41, Kanto 41), 82 positions sur 97 lieux.
- **Recoupement dp/Platine** : la carte de Sinnoh de Serebii est la même pour Diamant/Perle et Platine ; pour les 51 lieux de dp aussi placés par Platine, 50 concordent. Resort Area (rectangle de Twinleaf Town, contredit par Platine) n'est ni positionné ni lié pour dp ; écart `open`. Cette concordance ne change pas le statut : pour Diamant/Perle, la source de la position reste unique.
- **Liens interactive** : `/sinnoh/` (pt 54, dp 53), `/johto/` et `/kanto/4th/` (hgss 82), tous HTTP 200 sans redirection (vérifiés le 09/12/2026). Une ligne par jeu (`game_id`, schéma 1.8.0). pt : `majority` (zone Serebii + donnée du jeu) ; dp et hgss : `single-source`, une citation (les tests de liens l'admettent pour ces deux jeux seulement). Écarts ouverts : pt 15, dp 18, hgss 15. Total des liens interactive : 574.
- **API** : `map/{dp,pt,hgss}.json` portent `maps`, `maps_note`, `positions` et `unresolved` ; `map/index.json` : `maps` et `positions` par jeu. Ids d'écarts inchangés (49 lignes ajoutées, aucune modifiée). Données : `reports/phase6e4-details.json`, `scripts/fetch/fetch_region_maps_gen4.py`, `scripts/phases/phase6e4.py`.
- **En attente.** pt : les 9 lieux sans entrée ; dp et hgss : les lieux sans zone Pokéarth (dp 18, hgss 15, dont Pastoria City et Mt. Coronet pour dp, Vermilion City et Slowpoke Well pour hgss : pages différentes de celles de la carte) ; une position de jeu pour dp (données de pokediamond absentes) et hgss (données binaires du Pokématos) exigerait une extraction des ressources du jeu.

## 45. Phase 6, lot 6e-5 : carte de région et positions de la génération 5, Noir/Blanc et Noir 2/Blanc 2 (repli Serebii, schéma 1.8.0, données 2026.12.09.2)

Aucun changement de schéma. Même méthode que §44 (repli Serebii). Décision du 09/12/2026 : les positions `single-source` sont acceptables quand elles sont clairement marquées et citées.

- **Recherche de données de jeu** (rapide, 09/12/2026) : pas de désassemblage pret pour la génération 5. Les projets non officiels Project-Holon/aletheia (Noir/Blanc), danimesq/synaletheia et fuddlesworth/pokebw2 (Noir 2/Blanc 2) documentent la table de la town map (archive 85, 85 lieux, coordonnées x, y) mais ne contiennent pas les données : elles viennent de la ROM de l'utilisateur et aucun fichier de positions n'est dans leurs arbres. Rien de lisible, donc pas de donnée de jeu.
- **Deuxième source** : Bulbapedia (wikitext de `Unova` : image seulement, pas d'imagemap ni de coordonnées) et Poképédia (`Unys`) n'ont pas de coordonnées lisibles par machine ; aucune autre source n'en a. Les positions restent donc `single-source`, seule source Serebii, et ne passent pas en `majority`.
- **Carte** : la page Pokéarth `/unova/` (256 × 168 px, 90 zones) est une seule image pour les deux paires de jeux ; il n'existe pas de page propre à Noir/Blanc (`/unova/bw/`, `/5th/` : 404). Une ligne `game_map` par jeu, même URL : `serebii-bw-unova-pokearth` et `serebii-b2w2-unova-pokearth`, coordonnées `pixel-top-left`. Les notes disent que c'est un repli, une seule source, et que l'image est le dessin commun de Serebii, pas la town map du jeu. Noir 2/Blanc 2 : la note précise que la carte est celle de Noir 2/Blanc 2 et diffère de Noir/Blanc par les zones nouvelles (Aspertia, Floccesy, Virbank, routes 19 à 23, Humilau, Seaside Cave, Reversal Mountain, Nature Preserve…) ; pour Noir/Blanc, ces zones ne sont pas publiées.
- **Positions** : x, y = coin haut gauche de la première zone dont le lien est la page publiée du lieu ; `shape` = rectangle, ou polygone (sommets en pixels) pour les routes diagonales (6, 7, 13, 14). bw : 51 positions sur 53 lieux ; b2w2 : 63 sur 69. Sans zone Pokéarth vers la page publiée, donc sans position : bw Cold Storage, Trial Chamber ; b2w2 Hidden Grotto, Iceberg Chamber, Iron Chamber, Nature Preserve, Rock Peak Chamber, Underground Ruins (écart `open` `serebii-interactive-<jeu>` : 2 et 6). Aucun désaccord à enregistrer (une seule source).
- **Liens interactive** : `https://www.serebii.net/pokearth/unova/` (HTTP 200 sans redirection, vérifié le 09/12/2026), une ligne par jeu avec `game_id` : bw 51, b2w2 63, statut `single-source`, une citation. Total des liens interactive : 688. Les tests de liens admettent `single-source` pour dp, hgss, bw et b2w2 seulement.
- **Écarts** : 8 lignes `open` ajoutées, aucune modifiée (ids stables). Données : `reports/phase6e5-details.json`, `scripts/fetch/fetch_region_maps_gen5.py`, `scripts/phases/phase6e5.py`.
- **En attente** : positions de la town map du jeu (archive 85 de la ROM) : demanderait une extraction des ressources du jeu ; un recoupement par une deuxième carte, si une source avec coordonnées apparaît.

## 46. Phase 6, lot 6e-6 : cartes de région et positions de la génération 6, X/Y (Kalos) et Omega Rubis/Alpha Saphir (Hoenn) (repli Serebii, schéma 1.8.0, données 2026.12.09.3)

Aucun changement de schéma. Même méthode que §45 : pas de donnée de jeu lisible, Serebii seul (statut `single-source`, accepté le 09/12/2026 quand il est marqué et cité).

- **Recherche de données de jeu** (rapide) : aucun désassemblage publié avec une table de town map pour X/Y ; `lovinitvernon/oras-decomp` (Alpha Sapphire) est une décompilation par correspondance d'octets qui ne contient aucune table de jeu (elle se construit depuis la copie du jeu de l'utilisateur). Bulbapedia et Poképédia n'ont pas de coordonnées. Pas de deuxième source : aucune position n'atteint `majority`.
- **X/Y (xy)** : page `https://www.serebii.net/pokearth/kalos/` (HTTP 200, sans redirection ; 54 zones ; image 320 × 210 px, taille lue une fois dans l'en-tête du PNG car la balise `<img>` n'a pas de dimensions). Pas de variante propre à X/Y : `/kalos/xy/` 404, `/kalos/6th/` 403. 1 carte (`serebii-xy-kalos-pokearth`), 39 positions sur 44 lieux, 39 liens interactive. Les 40 pages de lieux de Kalos déjà publiées répondent toujours 200 sans redirection (revérifiées le 09/12/2026). Piège de redirection : la page de Lumiose City répond 301 vers `/pokearth/lumiosecity/` (déjà notée par l'écart `["location","lumiose-city","serebii"]`) ; Lumiose City n'a donc ni position ni lien et reçoit l'écart `open` `serebii-interactive-xy`. Sans zone vers une page publiée : Friend Safari, Team Flare Secret HQ, Tower of Mastery, Unknown Dungeon (écart `open`, 5 au total pour xy).
- **Omega Rubis/Alpha Saphir (oras)** : Serebii n'a pas de carte propre à ORAS (`/hoenn/6th/`, `/hoenn/oras/` : 404, `/hoenn/4th/` 404, `/hoenn/3rd/` 403). La page `https://www.serebii.net/pokearth/hoenn/` (HTTP 200, sans redirection, 306 × 221 px, 58 zones) est l'image de la génération 3 (Battle Frontier, Southern Island), la même que celle du contrôle de Rubis/Saphir/Émeraude (§42) ; ORAS en reprend la géographie mais pas le dessin. La note de la carte le dit. 1 carte (`serebii-oras-hoenn-pokearth`), 47 positions sur 80 lieux, 47 liens ; 33 lieux sans zone vers une page publiée (dont les lieux propres à ORAS : Battle Resort, Mirage Spots, Sea Mauville, Crescent Isle…), écart `open` `serebii-interactive-oras`. Les positions de jeu d'Émeraude ne sont pas reprises comme positions d'ORAS (la carte de région de la génération 3 n'est pas celle d'ORAS) ; elles ne servent qu'au contrôle.
- **Contrôle ORAS / Émeraude** : même ajustement affine par axe que §42 sur les 47 lieux communs (44 points retenus, échelle ≈ 8,7 et 11,2 px par case) : 42 concordances, 3 désaccords (Route 122, Lilycove City, Southern Island). Chaque désaccord est un écart `open` sur la ligne `map_position` (observation d'Émeraude non concordante) ; la position de repli de Serebii est gardée, le statut reste `single-source`.
- **Liens interactive** : une ligne par jeu avec `game_id`, uniquement vers des URL en HTTP 200 sans redirection (`/kalos/`, `/hoenn/`) : xy 39, oras 47, statut `single-source`, une citation. Total des liens interactive : 774. Les tests de liens admettent `single-source` pour dp, hgss, bw, b2w2, xy et oras seulement.
- **Écarts** : ajoutés seulement (aucune ligne modifiée, ids stables). Données : `reports/phase6e6-details.json`, `scripts/fetch/fetch_region_maps_gen6.py`, `scripts/phases/phase6e6.py`.
- **En attente** : positions de la vraie town map de X/Y et d'ORAS (extraction des ressources du jeu) ; une page Pokéarth propre à Kalos sans redirection pour Lumiose City ; un recoupement par une deuxième carte avec coordonnées si une telle source apparaît.

## 47. Phase 6, lot 6e-7 : positions de la génération 7, Soleil/Lune (points de vol de Project Pokémon) ; Ultra-Soleil/Ultra-Lune sans positions (données 2026.12.09.4)

Aucun changement de schéma. Même méthode que §46 ; ici Serebii n'a pas de positions, la seule source est une page communautaire de coordonnées extraites du jeu.

- **Données de jeu** : aucune décompilation ni table de town map lisible pour Soleil/Lune ni Ultra-Soleil/Ultra-Lune (recherche rapide le 09/12/2026).
- **Serebii** : `https://www.serebii.net/pokearth/alola/` répond 200 sans redirection mais n'est qu'une image (`alola.png`) et une liste déroulante, sans aucune zone `<area>` ; pas de page par île (`/alola/sm/`, `/usum/`, `/7th/`, `/melemele…` : 404). Il n'y a donc ni position ni lien `interactive` possibles : 0 lien pour sm et usum, et un écart `open` `serebii-interactive-<jeu>` par lieu (sm 72, usum 86).
- **Soleil/Lune (sm)** : page « SM - Map Dex » de Project Pokémon (`https://projectpokemon.org/home/docs/gen-7/sm-map-dex-r6/`, source `projectpokemon`, tier 3 ajoutée à `reference.py`) : identifiant de carte et coordonnées monde X, Y, Z des points de vol (Poképager) extraits du jeu. 49 points sur la page ; sont publiés ceux qui sont sur une carte d'île (0 Mele-Mele, 49 Akala, 97 Ula-Ula, 168 Poni) et uniques pour un lieu de la base : 19 positions sur 72 lieux. Une `game_map` par île (`projectpokemon-sm-{melemele,akala,ulaula,poni}-fly`, 6 + 6 + 4 + 3 positions), `coord_system` `game-units`, `width_px` et `height_px` vides (l'étendue de la carte n'est pas connue). x = X, y = Z de la page (Y est l'altitude). Ce sont des points d'atterrissage du vol, pas le centre du lieu ; l'origine et le sens des axes ne sont pas vérifiés (dit dans la note). Statut `single-source` (aucune deuxième source avec coordonnées). Non publiés : Route 1, 2, 5 et Royal Avenue (plusieurs points de vol), les points de cartes propres (ruines, Mount Lanakila, Mount Hokulani, Paniola Ranch, Exeggutor Island, Aether Paradise…), Heahea City, Po Town, Hano Grand Resort et Battle Tree (absents de la base pour sm).
- **Ultra-Soleil/Ultra-Lune (usum)** : aucune source de positions (la page Map Dex ne couvre que Soleil/Lune, les identifiants de cartes d'Ultra-Soleil/Ultra-Lune ont changé). Rien n'est copié depuis sm : aucune carte, aucune position, aucun lien. Zones nouvelles (Ultra Space Wilds, Ultra Mégalopole, etc.) : sans position.
- **Écarts** : ajoutés seulement (158 lignes `open`, ids existants inchangés). Données : `reports/phase6e7-details.json`, `scripts/fetch/fetch_region_maps_gen7.py`, `scripts/phases/phase6e7.py`.
- **En attente** : positions et liens de usum ; positions des lieux à plusieurs points de vol ; une vraie carte d'île cliquable (aucune source sans redirection) ; Let's Go Pikachu/Évoli avec le lot 3D.


## 48. Phase 4, lot 4e : Pokémon GO, rattrapage sur le GAME_MASTER du 2026-12-08 (schéma 1.8.0 inchangé, données 2026.12.10.1)

Aucun changement de schéma. Phase `scripts/phases/phase4e.py` (après `6e7`), qui lit la photo déjà en cache du lot 4d (miroir alexelgt, commit `a25e2d4f`, `uploadTime` 1796727329611). Le miroir n'a pas de commit plus récent à la date du lot : le « GAME_MASTER courant » est cette photo, et le rattrapage compare ce fichier au contenu de la base (photo du 2026-11-30 plus les lignes du lot 4d). Les nouvelles lignes s'ouvrent au 2026-12-08 ; une ligne qui change est fermée au 2026-12-07 (même règle que le lot 4d). Vérification `game-data` et citation (gm, fichier du 12-08) pour chaque ligne neuve ou rouverte ; la ligne fermée garde son ancienne citation, l'ancienne valeur de la photo du 11-30 est notée comme observation divergente (écart `game-data`, un par attaque rééquilibrée).

- **Attaques ajoutées : 18, pas une quarantaine.** L'écart entre le GAME_MASTER (348 attaques à gabarit `V####_MOVE_`) et `go_move` (351 lignes, dont 21 attaques de Méga hors de ce motif) ne laisse que les 18 variantes de type de Multi-Attaque (`MULTI_ATTACK_<TYPE>`, gabarits 597 à 614, attaques chargées, `move_id` 718). Le « quarantaine » de l'estimation était le nombre de lignes de répertoire (voir plus bas). Stats communes aux 18 : PvE puissance 125, énergie -33, 3 000 ms, fenêtre 1 600-2 000 ms ; PvP puissance 75, énergie -40, sans effet. Noms : ceux de la capacité 718 de la série principale (10 langues déjà dans `translation`, par exemple « Coup Varia-Type » en français) ; aucune traduction supplémentaire n'est créée, comme pour toutes les attaques GO qui ont un `move_id`. Aucun gabarit de Pokémon du GAME_MASTER ne les liste (le gabarit de Silvallié n'a que Charge, Bélier, Morsure, Triplattaque, Tête de Fer, Aéropique et Plaie-Croix) : aucune ligne `go_learnset`.
- **Rééquilibrages : 13 attaques, tous côté PvP (16 champs : 9 puissances, 7 énergies), aucun côté PvE.** Ancien → nouveau (puissance / énergie) : Rafale Cintrante (`BLEAKWIND_STORM`) 60/-45 → 70/-45 ; Swing Brutal (`BRUTAL_SWING`) 55/-35 → 60/-35 ; Coup-Croix (`CROSS_CHOP`) 55/-35 → 60/-35 ; Tunnel (`DIG`) 70/-50 → 70/-45 ; Canicule (`HEAT_WAVE`) 75/-45 → 85/-45 ; Boue-Bombe (`MUD_BOMB`) 65/-45 → 75/-50 ; Frappe Psy (`PSYSTRIKE`) 90/-45 → 90/-50 ; Éboulement (`ROCK_SLIDE`) 75/-45 → 70/-40 ; Jet-Pierres (`ROCK_THROW_FAST`) 8/5 → 8/4 ; Tempête Sablée (`SANDSEAR_STORM`) 60/-45 → 70/-45 ; Synchropeine (`SYNCHRONOISE`) 80/-50 → 65/-35 ; Triple Axel (`TRIPLE_AXEL`) 60/-45 → 60/-40 ; Fulguro-Tempête (`WILDBOLT_STORM`) 60/-45 → 70/-45. L'ancienne valeur concorde avec la liste Bulbapedia (révision 4645468) et le fichier `pvp-moves.json` du Pokédex : ces deux sources sont en retard sur le jeu, la donnée du jeu fait foi. Le contrôle `compare_phase5d` du Pokédex rapporte donc 13 « différentes » (et 36 « absentes du Pokédex » au lieu de 18), et `reports/phase5d-pvp.md` est regénéré. Les 21 attaques de Méga sont inchangées depuis le lot 4d.
- **Répertoire : 41 lignes `go_learnset` (`normal`), 0 retrait, 0 changement de statut.** Pour chaque forme qui a déjà un répertoire, tout mouvement du GAME_MASTER absent de `go_learnset` s'ajoute : 31 formes (espèces et variantes de costume ou de genre), liste complète forme par forme dans `reports/phase4e-details.json` (`learnset_added`). Exemples : 125 Coup-Croix, Poing-Karaté et Éclair Fou ; 836 Tunnel, Crocs Psy et Volt-Switch ; 75-alola et 76-alola Éboulement (et Telluriforce, Casse-Brique) ; 603 Lunge, Aqua-Queue et Volt-Switch ; 121 Triple Axel ; 780 Canicule. Ce sont les ajouts de la photo du 12-08 que le lot 4d n'avait pas repris (sauf Concombaffe et les costumes d'hiver, déjà faits). Les formes sans répertoire modélisé ne reçoivent rien : les Méga (le GAME_MASTER liste des ajouts pour 121-mega, 36-mega, 398-mega et 460-mega, mais une Méga n'a pas de répertoire propre dans la base) et Smeargle (`235`).
- **Écarts.** 13 nouveaux écarts `game-data` (un par attaque rééquilibrée, table `go_move_stats`), aucun autre. Le total passe de 7449 à 7462. Les identifiants des écarts, citations et documents existants ne bougent pas (test `DiscrepancyStableIds`).
- **API.** `go/moves.json` (18 entrées de plus), `go/move/MULTI_ATTACK_<TYPE>.json` (18 nouveaux fichiers, noms en 10 langues, `learners` vide), `go/move/<id>.json` des 13 attaques rééquilibrées (valeurs du 12-08, `valid_from` 2026-12-08), `pokemon/{id}/go.json` des 31 formes dont le répertoire grandit.
- **Ce qui reste hors périmètre (nécessite de nouvelles tables), vu dans le fichier.** Niveaux de Méga : 159 gabarits `MEGA_EVOLUTION_LEVEL_0` à `_3` et `MEGA_EVOLUTION_LEVEL_<n>_V####_POKEMON_*` (progression, délai, bonus d'attaque) → `go_mega_level` ; puissance d'attaque de Méga qui varie avec le niveau (non représentable dans `go_move_stats.pve_power`) → `go_move_scaling` ; Dynamax et Gigamax : `BREAD_MOVE_MAPPING_SETTINGS` (attaques `VN_BM_###` par type), `BREAD_MOVE_LEVEL_SETTINGS_GROUP_*` (coûts de montée de niveau), `BREAD_POKEMON_SCALING_SETTINGS` (échelle de rencontre et de combat par espèce) ; `DYNAMAX_CANNON` est déjà dans `go_move`. Pas de gabarit de forme Dynamax ni Gigamax. Méga-Oniglali et Laser Glace+ : le GAME_MASTER n'a toujours pas d'attaque exclusive pour `V0362` (le champ `tempEvoOverrides` n'a pas de `specialMove`). Costumes de Dedenne, Moumouton, Simularbre, Chrysapile et Cadoizo : aucun gabarit. Vu aussi sans traitement (hors GO moves) : événements, autocollants, badges, avatars.

## 49. Phase 4, lot 4f : niveaux de Méga et combats Max de Pokémon GO (schéma 1.9.0, migration 0010, données 2026.12.10.2)

Accord du propriétaire pour de nouvelles tables. Migration additive `db/migrations/0010_go_mega_max.sql` (six tables, deux index, aucune table existante modifiée), mêmes définitions dans `db/schema.sql` ; `SCHEMA_VERSION` 1.9.0. Phase `scripts/phases/phase4f.py` (après `4e`). Source unique : la photo du GAME_MASTER déjà en cache (miroir alexelgt, commit `a25e2d4f`, 2026-12-08 ; le miroir n'a pas de commit plus récent). Toutes les lignes s'ouvrent au 2026-12-08 ; chacune a une citation (la photo) et une vérification `game-data`.

- **`go_mega_level` (159 lignes).** Une ligne par gabarit `MEGA_EVOLUTION_LEVEL_<n>[_V####_POKEMON_*]` (clé : `template_id`, `valid_from`) : 4 génériques (`species_id` NULL, niveaux 0 à 3) et 155 propres à 34 espèces (niveaux 0 à 3, plus un niveau 4 pour 19 d'entre elles). Colonnes : points requis, points par Méga-Évolution, plafond par période, délai (ms), coût initial et arrondi pour écourter le délai, énergie Méga par point, énergie pour débloquer le niveau 4, bonus d'attaque même type (1,3) et autre type (1,1), bonbons, XP et chance de bonbon XL en plus à la capture du même type, niveaux de PC en plus (`selfCpBoostAdditionalLevel`, niveau 4) ; `extra` garde `ftueExpirationTimestamp` (18 gabarits, présentation du niveau 4). Lien vers les Méga : `species_id` (toutes les espèces des gabarits ont une forme Méga ou Primo dans `go_pokemon`). Exemple : Mélodelfe (36), niveau 4 : 30 points, délai 1 jour, coût 5 pour l'écourter, 5 000 d'énergie pour le débloquer, +3 bonbons, +200 XP, 30 % de bonbon XL à la capture du même type, +10 niveaux de PC. Générique niveau 3 : 30 points, délai 3 jours, 40 d'énergie par point, +2 bonbons, +100 XP, 25 % XL.
- **Attaques Max (pas de nouvelle table).** Les 62 gabarits `VN_BM_###` vont dans `go_move` (`kind` 'max', accepté depuis 1.4.0) et `go_move_stats` (type, durée 2 500 ms, fenêtre 2 000-3 400 ms ; puissance et énergie NULL : le fichier n'en donne pas). `move_id` : la capacité de la série principale dont le slug est le `vfxName` (sans tenir compte des tirets ; `gmax_` = `g-max-`, sinon sans `max_`) : 18 attaques Max de type, 33 attaques G-Max, Lame Gigantesque, Bouclier Gigantesque, Canon Dynamax. Les noms viennent ensuite de `move`, comme pour toute attaque GO : 10 langues pour les 21 premières, 3 (en, fr, ja, convention du lot 5b) pour les 33 G-Max. 8 gabarits sans correspondance (`max_shield` ×4, `max_heal` ×4, soit Gardomax et Dynamax-Esprit selon toute vraisemblance) : `move_id` et noms vides. `go/moves.json` et `go/move/{id}.json` restent sans attaques Max.
- **`go_max_type_move` (18)** : `BREAD_MOVE_MAPPING_SETTINGS`, attaque Max de chaque type. **`go_max_form_move` (46, 38 formes)** : `SOURDOUGH_MOVE_MAPPING_SETTINGS`, attaque propre à une forme dans l'emplacement `a` (G-Max, Lame / Bouclier Gigantesque, Canon Dynamax) et remplacements des emplacements `b` et `c` (Zacian Épée Suprême, Zamazenta Bouclier Suprême, Éthernatos et Éthernatos Infinimax : gabarits `max_shield` et `max_heal` dédiés). Une entrée sans forme vaut pour la forme par défaut ; les doublons (avec et sans `_NORMAL`) se confondent.
- **`go_max_move_level` (63)** : `BREAD_MOVE_LEVEL_SETTINGS_GROUP_<g>` × emplacements `a`, `b`, `c` (`aSettings`, `bSettings`, `cSettings`) × niveaux 1 à 3 : Particules Max (`mpCost`), bonbons, bonbons XL, poussière, XP gagnée. Ce sont des coûts de montée de niveau ; le fichier ne donne aucune puissance par niveau. Exemple, groupe 1, emplacement b : 400 particules et 50 bonbons, puis 600 et 100, puis 800 et 40 XL (4 000, 6 000, 8 000 XP). Groupes 7 et Z : poussière au lieu de particules ; le champ interne `group` du gabarit Z vaut 7 (le contenu est identique à celui du groupe 7) : la clé reste le suffixe du gabarit. Niveau 1 de l'emplacement a : 1 particule et 1 bonbon (valeur symbolique, gardée telle quelle).
- **`go_max_form` (1 434)** : `breadTierGroup` de chaque forme (1 : 447, 2 : 513, 3 : 291, 4 : 177, Z : 4, 8 : 2) ; 14 gabarits sans groupe ; les 64 formes Méga / Primo sont exclues (elles partagent le gabarit de leur forme de base). Le groupe 7 n'est porté par aucune forme.
- **`go_max_visual` (73)** : `BREAD_POKEMON_SCALING_SETTINGS`, réglages d'affichage par forme et mode (`BREAD_MODE` 60, `BREAD_DOUGH_MODE` 12, `BREAD_SPECIAL_MODE` 1), JSON brut. Le mode est gardé tel que le fichier l'écrit.
- **API.** `go/mega-levels.json` (générique + par espèce avec ses formes Méga), `go/max-moves.json` (attaques Max, type, formes, coûts par groupe, questions ouvertes), `go/max-forms.json` (1 434 formes : groupe, attaques propres, affichage) ; `pokemon/{id}/go.json` gagne `mega_levels` (formes Méga des 34 espèces) et `max` (formes non Méga), sans toucher aux champs existants ; `index.json` et `go/index.json` : nouveaux fichiers et compteurs `go_mega_levels`, `go_max_moves`, `go_max_forms`.
- **Écarts.** 41 nouveaux, tous `open`, table `go_move` : 8 `move_id` (gabarits `max_shield` / `max_heal` sans capacité correspondante) et 33 `names` (G-Max : 3 langues sur 10). Total 7 462 → 7 503 ; ids existants inchangés.
- **Non modélisé (le fichier ne le dit pas, ou trop ambigu).** Puissance des attaques Max par niveau (aucun champ de puissance dans `VN_BM_###`) ; puissance des attaques de Méga selon le Méga-Niveau (`go_move_scaling` non créée : aucune donnée) ; capacité Dynamax / Gigamax d'une forme (aucun drapeau : `breadTierGroup` est sur presque toutes les formes, et les `breadOverrides` des 414 gabarits `EXTENDED_*` existent aussi pour les Méga et les costumes de Pikachu) ; ces `breadOverrides` eux-mêmes (affichage par gabarit, `BREAD_DOUGH_MODE_2` d'Urshifu) ; quel niveau générique s'applique aux Méga sans gabarit propre (pas de lien écrit dans le fichier : non rattaché) ; `staminaLossScalar`, `trainerLevelMin/Max` des attaques Max (pas de colonne) ; réglages de lobby et de particules (`BREAD_BATTLE_CLIENT_SETTINGS`, `MP_SHARED_SETTINGS`, `BREAD_SHARED_SETTINGS`).

## 50. Phase 5, lot 5f : saisons, coupes et calendrier de la Ligue de Combat GO, antres de distribution Épée/Bouclier (schéma 1.10.0, migration 0011, données 2026.12.10.3)

Accord du propriétaire pour de nouvelles tables. Fin de la phase 5 (partie 1) : les deux points laissés ouverts en §32 (« saisons et classements de la Ligue de Combat GO, coupes et formats spéciaux, règles de PC des Méga-Évolutions ») et §35 (« antres de distribution, `EncounterStatic8ND`, Dist_SW / Dist_SH »). Lecture retenue : « antres de distribution » = antres Dynamax d'événement d'Épée/Bouclier, pas les Combats Max de GO (lot 4f). Champions : lot suivant.

Migration additive `db/migrations/0011_go_seasons_cups.sql` (quatre tables, trois index, aucune table existante modifiée), mêmes définitions dans `db/schema.sql` ; `SCHEMA_VERSION` 1.10.0. Phase `scripts/phases/phase5f.py` (après `4f`). Sources : GAME_MASTER (miroir alexelgt, photo `a25e2d4f` du 2026-12-08, toujours le dernier commit) et dump PKHeX `nests_8.json`. Une vérification `game-data` et une citation par ligne ; lignes ouvertes à la date de la photo.

- **`battle_format` reste vide** et réservé aux formats de la série principale (Champions, séries classées) : les coupes GO, versionnées par date, ont leurs tables.
- **`go_season` (32).** Les périodes entre deux fins de saison consécutives de `COMBAT_COMPETITIVE_SEASON_SETTINGS` (la dernière valeur, en 2099, est une sentinelle ignorée). `ordinal` = rang de la fin ; `number` = numéro public. Le numéro vient du Pokémon GO Wiki et de Serebii, dont les dates de fin concordent avec le GAME_MASTER (à un jour près) : préparation (0), intervalle de 20 min (1, sans numéro), saisons 1 à 10 (2 à 11), intérim (12), saisons 11 à 29 (13 à 31). `gm_title` = `seasonTitle` du calendrier, tel quel.
- **`go_cup` (115).** Les gabarits `COMBAT_LEAGUE_*` : 4 ligues par défaut, 82 coupes du Chasseur de VS, 29 ligues Safari. Colonnes : PC max, niveau max, espèces uniques, types, fenêtre de capture, classes interdites, Méga-Évolutions (`allowTempEvos`, `removeTempEvoSelfCpBoostAdditionalLevels`, `allowTempEvoCpDownscaling`), condition de déblocage en JSON, ligue parente. **`go_cup_pokemon` (7 735)** : whitelist 4 553, banlist 738, `bannedPokemon` 2 444 ; `form_id` NULL = toutes les formes. **`go_cup_schedule` (33)** : 13 semaines de la saison titrée « 25 ».
- **Règles de rang (`go_setting`, 25 lignes).** `pvp.ranking.default` et 22 jeux `pvp.ranking.s<n>` (JSON du GAME_MASTER), `pvp.season.rating_adjustment` et `pvp.season.ranking_adjustment`. Les clés `pvp.*` sont exclues de `go/cpm.json`.
- **Antres de distribution (pas de nouvelle table).** 1 286 lignes `raid_boss` (jeu `sw`, palier `event`, `kind` `max-raid`, 68 événements `extra.event_index`) : 1 064 communes à Épée et Bouclier (`version_id` NULL), 222 propres à une version ; plus une ligne `raid_tier` `(sw, event, max-raid)`. Niveau, niveau Dynamax, IV garantis, talent, brillant, Gigamax et attaques viennent de PKHeX.
- **API.** `go/seasons.json`, `go/cups.json`, `go/cup-schedule.json`, `raid/distribution.json` ; `index.json` (endpoints, compteurs `go_seasons`, `go_cups`, `go_cup_list_entries`, `go_cup_schedule_weeks`), `go/index.json`, `raid/index.json` (`distribution_events`, `distribution_bosses`). `den_bosses` reste 4 926.
- **Écarts.** 16 nouveaux (total 7 519) : Serebii date la fin de la saison 1 au 1er mai 2020, le GAME_MASTER et le Pokémon GO Wiki au 11 mai ; le calendrier titre « 25 » la période que les wikis numérotent 29 (les deux gardés, ouvert) ; 14 entrées de listes de coupes (espèce sans gabarit ou forme absente de `go_pokemon` : Basculegion, Hoopa, Aegislash, Darmanitan, Enamorus, Entei, Flabébé, Floette, Florges, Mimikyu, Morpeko, Oricorio, Zacian, Zamazenta), les formes trouvées étant conservées.
- **Non modélisé.** Étoiles, dates et taux des antres de distribution (absents des données du jeu) ; sexe (toujours aléatoire) ; URL d'icônes des coupes ; noms des coupes (seule la clé de texte est dans le fichier) ; récompenses par rang (`VS_SEEKER_LOOT_*`) ; lien entre les jeux `Sn` de règles de rang et les numéros de saison ; début de la préparation (les deux wikis divergent, le fichier n'en a pas).

## 51. Phase 5, lot 5g : Pokémon Champions, règlements et liste du règlement M-D (données 2026.12.10.4, schéma inchangé)

Accord du propriétaire. Fin de la phase 5 (partie 2). Version couverte : **1.3.0** (2 décembre 2026), la dernière de l'historique des versions de Bulbapedia et de la liste des mises à jour de Serebii au 10/12/2026 (aucune mise à jour depuis les notes de collecte v1.3.0 du 02/12). Aucune extraction de jeu n'existe pour Champions : chaque fait demande Bulbapedia ET Serebii ; Poképédia n'a pas de liste structurée des règlements ni des Pokémon. Pages en cache : `scripts/fetch/fetch_champions.py` (`cache/champions/`). Phase `scripts/phases/phase5g.py` (après `5f`). Pas de nouvelle table : `battle_format` et `battle_format_form`, réservées depuis 1.4.0, sont remplies ; pas de migration 0012, schéma 1.10.0.

- **`battle_format` (4).** `champions-reg-m-a` à `champions-reg-m-d`, `game_id` `champions`, dates de début et de fin (jours calendaires ; Bulbapedia donne 02:00 / 01:59 UTC, Serebii les jours) identiques dans les deux sources ; `rules` = `{"regulation_set": "M-x"}`. Vérification `majority`.
- **`battle_format_form` (417, règlement M-D).** Formes de la liste « Pokémon disponibles » des deux sources, rattachées aux formes de la base par numéro et libellé de forme (régionales, Méga, Méga X/Y/Z, motifs, couleurs, tailles) : 350 dans les deux (`majority`), 64 chez Bulbapedia seule (formes cosmétiques ou alternatives que Serebii ne liste pas : Prismillon, Florges en couleurs, Morphéo, Motisma, Tauros de Paldea, Couafarel, Tapatoès, etc.), 3 chez Serebii seule (Méga-Tatsugiri Courbé, Affalé, Raide). Chaque ligne d'une seule source est marquée `single-source`, citée, et porte un écart `open`.
- **API.** `battle/formats.json` (règlements, formes avec leur statut de vérification, questions ouvertes) ; `battle/index.json` (`files.formats`, compteurs `formats`, `format_forms`) ; `index.json` (endpoint `battle_formats`, compteurs `battle_formats`, `battle_format_forms`).
- **Écarts.** 67 nouveaux, tous `open` (lignes d'une seule source) ; total 7 586.
- **Non modélisé.** Listes des règlements M-A à M-C (Bulbapedia donne la version d'ajout de chaque forme, mais la liste cumulée par règlement n'est confirmée par aucune autre source) ; libellés ambigus : Méga-Mistigrix (mâle ou femelle), « Méga-Tatsugiri » unique chez Bulbapedia, crèmes de Charmilly (8 libellés pour 63 formes), Tauros de Paldea chez Serebii (une seule entrée pour trois races) ; saisons classées M-1 à M-9 (Serebii seule) ; règles de combat (niveau, nombre de Pokémon, clauses) : aucune liste structurée dans deux sources ; capacités, talents et objets propres à Champions et changements de la 1.3.0 (précision de Grimace, Éboulement, etc.) : pas de socle Champions dans `move_game` ni `learnset`, pas de données de jeu, et une seule source structurée (Serebii) ; nouvelles Méga de la 1.3.0 : Méga-Latias, Méga-Latios, Méga-Heatran et Méga-Tatsugiri existent déjà comme formes et sont dans la liste M-D.

## 52. Phase 6, lot 6f : reprise des liens des lieux des générations 1 à 5 avec les règles des lots 6c à 6e (données 2026.12.10.5, schéma inchangé)

Accord du propriétaire. Portée : les lieux des jeux des lots 6a et 6b des générations 1 à 5 (rb, y, gs, c, rs, e, frlg, dp, pt, hgss, bw, b2w2 ; 372 lieux), sans migration, sans cartes 3D. Objectif : les règles des lots 6c, 6d et 6e (HTTP 200 sans redirection, `game_id` quand une source a une page propre à un jeu, un ensemble complet de kinds par source, traitement des sources uniques des lots ultérieurs).

- **Nouveau contrôle** (`scripts/fetch/recheck_location_links.py`, cache `cache/maps/links_recheck.json`) : un GET de chaque lien publié des lieux concernés et de chaque page candidate des caches des lots 6a et 6b **sans suivre les redirections** (un 3xx est noté avec son `Location`) ; les quatre index Pokéarth par génération de Kanto (`/kanto/1st/`, `2nd`, `3rd`, `4th`, liste déroulante) et le titre de chacune de leurs pages de lieu. Une requête par seconde et par site, User-Agent honnête. Résultat : 1 293 URL, toutes en HTTP 200 sans redirection.
- **Règles du 6c sur les lots 6a et 6b** (`scripts/phases/phase6f.py`, phase de surcouche en fin d'import) : page de la zone de regroupement (lien interlangue anglais de Poképédia égal à une catégorie Bulbapedia, nom français demandé redirigeant vers une autre page) et titre complet des noms contenant la région. Les caches des lots 6a et 6b n'avaient pas les catégories Bulbapedia : ajoutées avec `fetch_location_links.py 6a --categories` et `6b --categories` (API seulement, aucun GET de page). Résultat : **aucun changement** parmi les 1 085 liens `page` publiés des générations 1 à 5 (Bulbapedia 371, Poképédia 368, Serebii 346) : rien à ajouter, rien à corriger, rien à retirer. Les écarts `open` des lots 6a et 6b restent ouverts : ils ne correspondent à aucune règle nouvelle (sources divergentes, page d'homonymie, lieu absent de l'index Pokéarth de la région).
- **Pages propres à un jeu** : Serebii a des pages Pokéarth par génération pour **Kanto seulement**. Une ligne `page` avec `game_id` par jeu qui place le lieu, quand une page du même nom (liste de l'index de la génération) existe et répond 200 sans redirection : `/1st/` rb et y, `/2nd/` gs et c, `/3rd/` frlg, `/4th/` hgss. **279 lignes ajoutées** : rb 42, y 42, gs 39, c 39, frlg 73, hgss 44. Vérification `unanimous` (page de la génération, index de la génération, lien Serebii générique du lieu déjà confirmé par les wikis). rb et y (respectivement gs et c) partagent la même URL de génération, deux lignes distinctes par `game_id` (schéma 1.8.0). Les per-game-directories écrivent « Vermillion City » : un alias de comparaison (Vermillion = Vermilion) a été ajouté, sans changer le titre publié. Introuvables (pas de page de ce nom dans l'index de la génération, écart non créé) : `sevault-canyon` (frlg), `kanto-safari-zone` (hgss). Bulbapedia et Poképédia n'ont pas de pages propres à un jeu ; Johto, Hoenn, Sinnoh et Unova n'ont qu'un répertoire Pokéarth générique.
- **Liens interactive (kind `interactive`)** : contrôle des paires (lieu, jeu) ayant un lien Serebii générique publié. 15 paires sans ligne `interactive` ni écart : pt 6, e 5, frlg 2, c 1, gs 1 (par exemple `bell-tower` gs/c, `birth-island` et `navel-rock` e, `trophy-garden` pt). Un écart `open` est ajouté pour chacune (clé `["location", lieu, "serebii-interactive-<jeu>"]`), sans lien deviné.
- **Journal** (`update_log_item`, mise à jour 43) : 279 `insert` par ligne (lieu, URL) ; un `verify` global « 1 293 URL contrôlées le 10/12/2026 sans suivre les redirections (1 293 en HTTP 200) » ; le `verify` par table habituel. `scripts/import_data.py` accepte une liste `EXTRA_UPDATE_ITEMS` fournie par une phase.
- **Totaux** : `location_link` 3 219 → 3 498 ; écarts 7 586 → 7 601 (tous `open`). Ids des lignes existantes inchangés.
- **Tests** : assertions « aucun `page` avec `game_id` », « aucune URL `/1st/` », « une page par lieu et par source » et « trois sources de page pour mt-moon » limitées aux liens sans `game_id` ou limitées aux pages Pokéarth par génération de Kanto (rb, y, gs, c, frlg, hgss) ; compte des écarts interactive de pt 15 → 21 ; nouvelle classe `Phase6fLinks` (comptes par jeu, répertoires, cohérence avec `location_game`, provenance, écarts, journal, API). 119 tests.
- **Non fait** : cartes 3D ; reprise des générations 6 et suivantes et des jeux des lots 6c et 6d (hors portée) ; ajout de liens interactive manquants (il faudrait une zone Pokéarth ou une donnée du jeu).

## 54. Phase 7, lot 7a : cartes de Légendes Z-A, couches, altitude et positions dérivées (schéma 1.11.0, migration 0012, données 2026.12.11.1)

Accord du propriétaire sur l'option A du §53 (relevé des sources des cartes 3D). Portée : jeu de base de Légendes Z-A seulement (DLC hors portée), migration additive, aucune donnée brute publiée.

- **Schéma 1.11.0** (`db/migrations/0012_map_layers_altitude.sql`, sept `ALTER TABLE … ADD COLUMN`) : `map_position.z` (altitude, Y du jeu) ; sur `game_map`, `parent_map_id` (référence `game_map`), `layer_kind` (`region`, `interior`, `underground`, `floor`, `dlc`), `layer_order`, `origin_x`, `origin_z`, `units_per_px`. Repère `game-units` : x = X, y = Z, z = Y ; pixel = (x − origin_x) / `units_per_px`, une valeur négative inverse l'axe. Colonnes nulles pour toutes les cartes existantes ; champs existants de l'API inchangés.
- **Sources** : Shiny-Stash-Live-Map (Insektaure, GPL-2.0, d'après ShinyStashMap de santacrab2), commit épinglé `548896d0cc3b5fd531bd970f0708ecda13338492` (jeu 1.0.0 à 2.0.2) : `romfs/t1…t4_point_spawners.txt` et `MapTransform` de `source/main.cpp` ; page Serebii Pokéarth de Lumiose (marqueurs Leaflet `pmarkers`, couche `layPokeball`, 1 030 marqueurs, grille de 4 096 px). Nouvelle source `shinystash` de rang 2 : extraction tierce, pas une donnée de jeu (aucun statut `game-data`). Fichiers bruts dans `cache/maps/dis/` seulement (`scripts/fetch/fetch_za_positions.py`).
- **Ajustement affine** (ICP, départ de la transformation de l'outil) des 1 142 points de Lumiose vers les marqueurs Serebii : px = −3,93998·x + 76,381, pz = −3,93998·z + 76,375 (altitude −3,937·y + 76,369) ; résidus médian 0,0034 u, p90 0,0049, p99 0,92, max 4,5 ; 1 058 points à moins de 0,5 u. Réserve : les marqueurs de Serebii sont les mêmes points extraits, transformés ; les deux sources ne sont pas indépendantes. L'accord confirme la transcription (nom de zone, position), pas l'extraction elle-même.
- **Règle** (`scripts/phases/phase7a.py`) : zone appariée à un lieu `za` par nom anglais ou français normalisé ou par id, avec une seule zone de lieu ; centre = moyenne des points arrondie au dixième, `z` = altitude moyenne, `shape` = `{"derived":"convex-hull","ring":[…]}` (nul sous trois points distincts : 9 zones). `majority` si au moins 80 % des points ont un marqueur Serebii à moins de 0,5 u et si les centres diffèrent de moins de 5 u (environ 0,5 % de la largeur de Lumiose) ; sinon `single-source` et un écart `open`. Sensibilité à la tolérance du centre : 1 u → 53, 2 u → 66, 5 u → 78, 10 u → 80 `majority`.
- **Résultat** : 4 couches (`serebii-za-lumiose-city` région, `majority` ; `shinystash-za-lysandre-labs` intérieur, `shinystash-za-sewers` et `shinystash-za-sewers-b` souterrains, enfants de Lumiose, `single-source`, image de l'outil au commit épinglé, 2 160 px) ; 89 positions pour 88 lieux (The Sewers sur deux couches) ; 78 `majority`, 11 `single-source` (Jaune Sector 10 et 3, Rouge Sector 7, Wild Zone 1, 3, 6, 18 et 20, Labos Lysandre, Égouts, Égouts B) ; 0 zone sautée ; 3 lieux `za` sans point (`old-building`, `pokemon-research-lab`, `vert-plaza`). Détail dans `reports/phase7a-details.json`.
- **API** : `map/za.json` porte les champs de couche des cartes et `z` dans les positions ; `map/index.json` : za 4 cartes, 89 positions.
- **Corrections** : les tables d'ids de `location_link` des phases 6a à 6d ignorent les lignes par jeu du lot 6f (collision `UNIQUE` au rebuild) ; la phase 6f et la phase 7a n'ajoutent au journal que les éléments absents de `update_log_item` (un rebuild ne journalise plus deux fois). Deux rebuilds successifs donnent les mêmes CSV hors horodatages.
- **Tests** : classe `Phase7aZaMaps` (colonnes, couches et parents, 89 positions, statuts, écarts, rang de la source, API) ; totaux de `game_map` et `map_position` et exclusions du 6e-2 étendus à za ; versions de schéma à 1.11.0 ; références à la mise à jour 43 du lot 6f par `data_version`.
- **Non fait** : DLC de Z-A ; autres jeux 3D du §53 ; images de fond (non redistribuées : lien vers la page ou le fichier source).

## 55. Phase 7, lot 7b : cartes d'Écarlate / Violet, du Masque Turquoise et du Disque Indigo (données 2026.12.11.2, schéma 1.11.0 inchangé)

Accord du propriétaire (option A du §53). Portée : Paldea (`sv`), Septentria (`svmask`) et Terarium (`svdisk`) ; aucune migration (colonnes du schéma 1.11.0 : `z`, `layer_kind`, `layer_order`, `origin_x`, `origin_z`, `units_per_px`) ; aucune donnée brute publiée.

- **Sources** (`scripts/fetch/fetch_sv_positions.py`, cache `cache/maps/sv7b/` seulement) : RaidCrawler (LegoFigure11, GPL-3.0), commit épinglé `6beb6601e95fcd220807eb2bb9b0698dc20d2226` : `den_locations_base.json` (300 antres), `den_locations_kitakami.json` (401), `den_locations_blueberry.json` (240), clés « zone-groupe-antre » → [x, y = altitude, z], noms des zones de raid (`Structures/Areas.cs`, indice = zone − 1), décalages d'affichage (`MapMagic.cs`) ; sv-live-map (Lincoln-LM, GPL-3.0), commit épinglé `8f32fbe5f92a62a4b9a277cd9f48d0b2498ae045` (1er mars 2023) : 300 antres de Paldea « zone-antre » ; Serebii Pokéarth Paldea, Kitakami et Terarium : marqueurs `layRaid` (300, 401, 240), sans nom de zone. Deux nouvelles sources de rang 2, `raidcrawler` et `svlivemap` : extractions tierces, jamais `game-data`.
- **Indépendance** : les marqueurs d'antres de Serebii sont exactement ceux de RaidCrawler (Paldea : z + 5 500 ; Septentria : x + 0,1, z + 2 000,1 ; Terarium : z + 2 000 ; résidus ≤ 0,001 u) : une transcription des mêmes données, pas une source indépendante ; elle confirme les positions, pas les noms des zones. sv-live-map est une autre extraction (positions décalées d'environ 1,5 u par antre : médiane 1,485 u, p90 1,551 u ; 297 antres sur 300 à moins de 3 u, 296 avec le même numéro de zone) : seul contrôle à peu près indépendant, à Paldea seulement. Les noms des zones viennent de RaidCrawler seul (et du numéro de zone de sv-live-map à Paldea).
- **Règle** (`scripts/phases/phase7b.py`) : ajustement affine par axe Serebii = a · RaidCrawler + b ; un antre est confirmé par Serebii à moins de 0,5 u, par sv-live-map à moins de 3 u avec le même numéro de zone ; une zone est `majority` si au moins 80 % de ses antres sont confirmés (Serebii et, à Paldea, sv-live-map) et si les centres diffèrent de moins de 5 u ; sinon `single-source` et un écart `open`. Zone → lieu par nom normalisé (« South Province (Area 1) » → `paldea-south-province-area-one`) dans les lieux du jeu de la carte, une seule zone de lieu exigée. Les zones 1 à 4 et 5 à 8 de Myrtille portant le même nom de biome sont réunies (60 antres par biome). Centre = moyenne arrondie au dixième, `z` = altitude moyenne de RaidCrawler (Serebii n'a l'altitude qu'au Terarium, identique ; ailleurs une constante 127 non comparée), `shape` = `{"derived":"convex-hull","ring":[…]}`.
- **Cartes** : `serebii-sv-paldea` (`region`, ordre 0), `serebii-svmask-kitakami` (`dlc`, 1), `serebii-svdisk-terarium` (`dlc`, 2), sans parent (régions séparées) ; repère : grille de 4 096 px de Serebii, `units_per_px` 5 000 / 4 096 (Paldea) ou 2 000 / 4 096, `origin_z` −5 500 (Paldea) ou −2 000 ; `majority` (RaidCrawler et Serebii).
- **Résultat** : 35 positions pour 35 lieux, toutes `majority` (sv 20, svmask 11, svdisk 4) ; 0 zone sautée ; sensibilité à la tolérance du centre nulle (écarts ≤ 0,001 u). Trois écarts `majority` (lot 7b) pour quatre antres de Paldea sans équivalent sv-live-map : 15-1-2 (East Province Area 1), 22-1-6 (North Province Area 2), 9-1-1 (même endroit, autre zone dans sv-live-map) et 9-1-11 (West Province Area 1). Lieux sans antre, non placés : sv 16 (villes, académies, Zone Zéro, grottes, mers…), svmask 7, svdisk 26 (dont les lieux de Paldea repris par le DLC, placés seulement sur la carte de `sv`). Détail dans `reports/phase7b-details.json`.
- **API** : `map/sv.json`, `map/svmask.json`, `map/svdisk.json` portent la carte et `z` ; `map/index.json` : 1 carte et 20, 11, 4 positions.
- **Tests** : classe `Phase7bSvMaps` ; totaux `game_map` (+3) et `map_position` (+35) ; listes de jeux du 6e-2 et du 7a étendues à sv, svmask, svdisk.
- **Non fait** : lieux sans antre (il faudrait des points nommés : Serebii n'attribue ses marqueurs à aucun lieu) ; couches souterraines (Zone Zéro, Profondeurs) ; version du jeu non indiquée par les dépôts (sv-live-map date de mars 2023, avant les DLC ; RaidCrawler de juillet 2026).

## 56. Phase 7, lot 7c : règle d'indépendance des sources et cartes de Légendes Arceus (données 2026.12.11.3, schéma 1.11.0 inchangé)

Décisions du propriétaire : (1) reclasser `single-source` toute ligne `majority` qui ne repose que sur une extraction recopiée ; (2) lot 7c, Hisui, avec l'option A du §53 et la nouvelle règle dès le départ. Une seule publication pour les deux.

- **Règle d'indépendance** : deux sources ne font une `majority` que si ce sont deux extractions distinctes des données du jeu. Une source qui recopie une autre (mêmes valeurs à une transformation près) confirme la transcription, pas l'extraction : la ligne reste `single-source`, l'accord est cité (citation `agrees` = 1, observation `"independent": false`) et aucun écart n'est créé, puisque rien ne diverge ; un désaccord reste un écart `open`. La règle et sa raison figurent dans la note de chaque carte concernée et dans `reports/phase7{a,b,c}-details.json` (`independence_rule`).
- **Application** : Z-A (lot 7a) : les marqueurs de Serebii sont les points de Shiny-Stash transformés (résidu médian 0,0034 u) : carte de Lumiose et 78 positions `majority` → `single-source`. Septentria et Terarium (lot 7b) : les marqueurs d'antres de Serebii sont ceux de RaidCrawler décalés d'une constante : 2 cartes et 15 positions → `single-source`. Paldea reste `majority` (carte et 20 positions) : sv-live-map est une autre extraction (écarts d'environ 1,5 u par antre) ; la carte de Paldea cite désormais aussi sv-live-map. Les autres cartes (lots 6e) étaient déjà `single-source` ou `game-data`. Revue limitée aux tables `game_map` et `map_position` ; les votes entre wikis des autres tables ne reposent pas sur une extraction recopiée.
- **Comptes** (`game_map` / `map_position`, hors `game-data`) : avant `majority` 4 / 113, `single-source` 14 / 365 ; après reclassement `majority` 1 / 20, `single-source` 17 / 458 ; avec le lot 7c `single-source` 22 / 493. Écarts inchangés (7 615 ; cartes : 14 `open`, 3 `majority`).
- **Sources du lot 7c** (`scripts/fetch/fetch_la_positions.py`, cache `cache/maps/la7c/` seulement) : JS-Finder (Lincoln-LM, GPL-3.0), commit épinglé `cc805e43aad370fb15993ed4ec385db4d86f1d27` (31 mai 2025) : `Resources/pla_spawners/dumps/Spawner_ha_area01…05.txt`, 1 921 points de spawn avec V3f(x, y = altitude, z) et le commentaire « Containing Locations: in the <lieu> » ; Serebii Pokéarth Hisui, une page Leaflet par zone (couches layPokeball, layAlpha, laySwarm, layDist, layEvent). Nouvelle source `jsfinder`, rang 2. Les marqueurs de Serebii sont les mêmes points (1 921 sur 1 921 à moins de 0,5 u, résidu médian 0,015 u, arrondis de Serebii ; altitudes identiques à 0,1 u près) : même extraction, donc `single-source` partout. PLA-Live-Map (GPL-3.0) n'a pas de coordonnées de spawn (tables de rencontres et camps) : aucune seconde extraction trouvée.
- **Règle** (`scripts/phases/phase7c.py`) : ajustement affine par axe Serebii = a · JS-Finder + b ; lieu de zone (`obsidian-fieldlands`…) = tous les points de la zone ; sous-lieu = les points dont le commentaire le nomme (un point qui en nomme deux compte pour les deux) ; nom normalisé, préfixe `hisui-` admis (« Lake Verity » → `hisui-lake-verity`) ; une seule zone de lieu exigée. Serebii confirme un lieu si au moins 80 % de ses points ont un marqueur à moins de 0,5 u et si les centres diffèrent de moins de 5 u (35 sur 35 ; sensibilité nulle). Centre arrondi au dixième, `z` = altitude moyenne, `shape` = enveloppe convexe marquée `derived`.
- **Cartes** : `serebii-la-obsidian-fieldlands`, `-crimson-mirelands`, `-cobalt-coastlands`, `-coronet-highlands`, `-alabaster-icelands` (`region`, ordre 0 à 4, sans parent) ; grille de 2 048 px de Serebii, `units_per_px` 0,5, origine (0, 0).
- **Résultat** : 35 positions pour 35 lieux sur 49, toutes `single-source` et confirmées par Serebii ; aucun écart. 43 noms de sous-lieux sans lieu dans la base, ignorés et notés (Sandgem Flats, Heartwood, Holm of Trials, Tranquility Cove, Lake Acuity, Lake Valor…). 14 lieux sans point : acuity-cavern, diamond-settlement, grandtree-arena, hisui-snowpoint-temple, hisui-turnback-cave, hisui-wayward-cave, icepeak-arena, jubilife-village, lava-dome-sanctum, seaside-hollow, sludge-mound, temple-of-sinnoh, valor-cavern, verity-cavern (aucun point de spawn ne les nomme ; « Lake Acuity » n'est pas `acuity-cavern` : pas de supposition).
- **API** : `map/la.json` (5 cartes, `z`) ; `map/index.json` : la 5 cartes, 35 positions ; statuts de za, svmask et svdisk reclassés.
- **Tests** : classe `Phase7cLaMaps` ; `Phase7aZaMaps` et `Phase7bSvMaps` suivent la règle (za 89 `single-source` dont 78 confirmées ; sv 20 `majority`, svmask et svdisk `single-source`) ; totaux `game_map` (+5) et `map_position` (+35) ; listes de jeux étendues à la.
- **Non fait** : lieux sans point nommé ; couches intérieures (grottes, temples) ; version du jeu non indiquée par JS-Finder.

## 57. Phase 7, lot 7d : cartes d'Épée / Bouclier, Zone Sauvage, Île Solitaire de l'Armure et Couronneige (données 2026.12.11.4, schéma 1.11.0 inchangé)

Accord du propriétaire ; option A du §53 et règle d'indépendance du §56 ; aucune migration, aucune donnée brute publiée.

- **Recherche** : Serebii Pokéarth Galar (HTTP 200) n'a ni Leaflet ni coordonnées (0 marqueur) ; `/isleofarmor/` et `/crowntundra/` sont des 404. Dépôts publics avec coordonnées d'antres de raid Max : RaidFinder (Admiral-Fish, GPL-3.0, commit `355633f0…`, dernier envoi 2022) : table `denInfo[276][5]` (hash, hash, lieu, mapX, mapY) ; pkTeraRaid (Insektaure, GPL-2.0, commit `4a17a909…`, 2026-08-24, le README précise un usage personnel et éducatif) : `include/swsh/den_locations.h`, 276 antres, 44 noms de lieux, tailles des images (il cite le greffon PKHeX Raid et CaptureSight pour l'origine). CaptureSight et PKHeX n'ont pas de coordonnées. Licences de code GPL ; seules des valeurs dérivées (centres, enveloppes) sont publiées, jamais les fichiers.
- **Indépendance** : les 190 antres de la Zone Sauvage et de l'Île de l'Armure sont identiques dans RaidFinder et pkTeraRaid (190 sur 190) : copie. Les 86 antres de la Couronneige n'ont que pkTeraRaid (RaidFinder a des zéros). Aucune seconde extraction : tout est `single-source`, sans écart (rien ne diverge) ; les deux sources sont citées.
- **Repère** : pixels des images des outils (`pixel-top-left`) : Zone Sauvage 458 × 1064, Île de l'Armure 1 183 × 1 183, Couronneige 1 920 × 2 060 (tailles contrôlées sur les PNG du commit) ; pas d'unités du jeu, pas d'altitude (`z` nul), `origin_*` et `units_per_px` nuls. L'URL d'une carte est le fichier de pkTeraRaid au commit épinglé ; aucune image copiée. Valeurs : centre moyen arrondi au dixième, enveloppe convexe marquée `derived`.
- **Cartes** : `pkteraraid-sw-wild-area` (`region`, 0), `pkteraraid-swisle-isle-of-armor` (`dlc`, 1), `pkteraraid-swcrown-crown-tundra` (`dlc`, 2) ; sans parent.
- **Comptes** : `game_map` hors données du jeu : `majority` 1, `single-source` 25 (22 avant) ; `map_position` : `majority` 20, `single-source` 535 (493 avant) ; écarts inchangés (7 615).
- **Résultat** : 3 cartes, 42 positions pour 42 lieux (sw 17 pour 100 antres, swisle 15 pour 90, swcrown 10 pour 70 des 86 antres), toutes `single-source`, aucun écart. Défaut de la source : 16 antres de la Couronneige (14 de la Mer Glaciale, 2 du Col des Trois Pointes) ont un x jusqu'à 2 665 pour une image de 1 920 px : ces deux lieux ne sont pas placés (aucune supposition). Lieux sans antre : sw 27 (routes, villes, Stade), swisle 2 (Dojo, Tunnel de l'échauffement), swcrown 12 (dont Mer Glaciale et Col des Trois Pointes, Max Lair, ruines). Détail dans `reports/phase7d-details.json`.
- **Tests** : classe `Phase7dSwshMaps` ; totaux `game_map` (+3) et `map_position` (+42) ; listes de jeux étendues à sw, swisle, swcrown.
- **Non fait** : positions en unités du jeu (aucune source ouverte) ; antres hors de l'image ; lieux sans antre ; spawns de la Zone Sauvage (aucune source trouvée).

## 58. Phase 7, lot 7e : les 43 sous-lieux de Légendes Arceus écartés au lot 7c (données 2026.12.11.5, schéma 1.11.0 inchangé)

Accord du propriétaire ; aucune migration ; aucune donnée brute publiée.

- **Lieux** : les 43 noms écartés au lot 7c (« aucun lieu de la base à ce nom ») deviennent des lieux du jeu `la` (région `hisui`, une zone `[id, id]`, `location_game` (id, la)). Leur identifiant est celui de PokeAPI, qui les connaît tous comme lieux de Hisui sans rencontre (donc non créés par la phase 3) ; `pokeapi_id` est renseigné pour 42 d'entre eux. Trois portent le préfixe de PokeAPI (`hisui-lake-acuity`, `hisui-lake-valor`, `hisui-solaceon-ruins`) : les lacs et les ruines de Sinnoh (`lake-acuity`, `lake-valor`, `solaceon-ruins`) restent des lieux distincts. « The Heartwood » (nom du jeu) donne `the-heartwood`. Seul `crevasse-passage` n'est pas dans PokeAPI : créé selon la règle de la phase 3 (id sans préfixe, `pokeapi_id` nul). Vérification `game-data` (texte de jeu de PKHeX, rang 1), avec le nom PokeAPI en recoupement.
- **Zone mère** : le schéma n'a pas de colonne « zone mère » et aucune migration n'est strictement nécessaire. La zone mère (celle dont la carte JS-Finder nomme le lieu) est citée sur le lieu (document JS-Finder, nombre de points) et notée dans `reports/phase7e-details.json` ; la position (lot 7c) est sur la carte de cette zone, dans l'enveloppe de ses points. Obsidian Fieldlands 8, Crimson Mirelands 9, Cobalt Coastlands 11, Coronet Highlands 10, Alabaster Icelands 5.
- **Noms** : le texte du jeu couvre les 43 lieux dans les 9 langues de `game_language` pour `la` (ja, en, fr, de, it, es, ko, zh-Hans, zh-Hant), avec le jeu (`la`) et sans jeu : 774 traductions, toutes `game-data`, aucune langue manquante, aucun nom à source unique. es-419 existe dans le texte du jeu mais n'est pas une langue de `la` dans `game_language` (comme pour les autres lieux) : non publié. Wikis non nécessaires pour trancher (le rang 1 existe) ; un écart noté : PokeAPI donne pour `hisui-solaceon-ruins` le nom de Sinnoh en de (« Trostu-Ruinen ») et fr (« Ruines de Bonville »), le jeu écrit « Ruinen des Trostes » et « Ruines Bonvivre » : le jeu l'emporte (écart `game-data`).
- **Liens** (`fetch_la_subplaces.py`, GET sans suivre les redirections, une requête par seconde) : 88 liens, tous en HTTP 200. Bulbapedia (43, titre = nom du jeu, « The Heartwood » pour Heartwood) et Serebii Pokéarth Hisui (43) concordent sur le nom : 41 lieux `majority`. Lake Acuity et Lake Valor ont aussi une page propre sur Poképédia dont le lien interlangue anglais est le même nom : 2 lieux `unanimous` (+2 liens). Pour 40 autres lieux, la page de Poképédia est une redirection vers la page de la zone (Côte Lazuli, Marais Carmin…) : non retenue, écart `open` ; Icepeak Cavern : HTTP 404 sur Poképédia (écart `open`) : 41 écarts `open` de liens.
- **Positions** : la phase 7e s'exécute avant 7c, qui place tout lieu `la` portant le nom d'un point (centre moyen arrondi au dixième, altitude `z`, enveloppe convexe `derived`), tous `single-source` (§56 : Serebii recopie JS-Finder, accord cité avec `independent: false`). 43 positions, Serebii confirme les 43 ; 78 positions `la` en tout, aucun lieu ignoré. 7c reconnaît désormais « The X » = « X » (Heartwood).
- **Les 14 lieux non placés** (acuity-cavern, diamond-settlement, grandtree-arena, hisui-snowpoint-temple, hisui-turnback-cave, hisui-wayward-cave, icepeak-arena, jubilife-village, lava-dome-sanctum, seaside-hollow, sludge-mound, temple-of-sinnoh, valor-cavern, verity-cavern) : tous sont des lieux distincts du texte du jeu (leur propre identifiant de lieu) et de PokeAPI ; aucun n'a le nom d'un des 43 : aucun lien, aucune fusion. Doutes notés : `acuity-cavern`, `valor-cavern`, `verity-cavern` (ids de Sinnoh) et les lacs de Hisui sont des lieux voisins mais différents ; `hisui-wayward-cave` / Wayward Wood ; `icepeak-arena` / Icepeak Cavern ; `diamond-settlement` / Diamond Heath. Aucun point de spawn ne les nomme : ils restent sans position.
- **Comptes** : `location` 886, `map_position` 1 127 (+43, `single-source` 578), `location_link` page sans jeu +88, écarts 7 664 (+49). Détail dans `reports/phase7e-details.json`.
- **Tests** : classe `Phase7eLaSubPlaces` ; totaux `map_position` (+43), `location_link` (+88), `Phase7cLaMaps` (78).
- **Non fait** : liens Poképédia des 40 sous-lieux sans page propre (page de la zone non retenue) ; zone mère comme colonne ; positions des 14 lieux.

## 59. Phase 7, lot 7f : sorties GO des noyaux de Météno (données 2026.12.12.1, schéma 1.11.0 inchangé)

Demande du propriétaire (vérifier les nouvelles formes Noyau Rouge / Noyau Bleu de la Pluie de Météno : Géminides, 11 déc. 17 h au 16 déc. 23 h 59, heure locale). Aucune migration, aucune donnée brute publiée.

- **GAME_MASTER** (rang 1, alexelgt/game_masters, commit `b6074c5c…`, 11 déc. 2026 18 h 28 UTC ; le miroir PokeMiners date du 29 août) : les formes Noyau Rouge et Noyau Bleu **n'y sont pas nouvelles**. Les 44 gabarits de Minior (`V0774_POKEMON_MINIOR*`, `FORMS_V0774_POKEMON_MINIOR`, `SPAWN_*`, `EXTENDED_*`) sont identiques au cliché pinné du 8 décembre (aucun ajout, retrait ou changement) : 7 noyaux (atk 218, déf 131, pv 155) et 7 météores (116 / 194 / 155), Roche / Vol, attaques rapides Roulade et Charge, attaques chargées Rayon Gemme, Pouvoir Antique, Acrobatie. Le gabarit générique `V0774_POKEMON_MINIOR` porte le changement de forme en combat (`ibfc` : `defaultForms` = 7 noyaux, `alternateForm` = `MINIOR_METEOR`). Les 14 formes sont déjà dans `go_pokemon` (stats, types, `valid_from` 2026-11-30) et `go_learnset` : rien à corriger. Le GAME_MASTER n'a ni date de sortie, ni indicateur de chromatique, ni zone : la sortie vient des pages.
- **Ce qui manquait** : `go_release` n'avait que Météno (forme 774 normale, 2026-10-19) ; aucune ligne pour les noyaux déjà sortis.
- **Sorties** (trois extractions distinctes, 3 sur 3 d'accord, `unanimous` ; rang 2) : Bulbapedia « Minior (GO) » (révision 4686209), Pokémon GO Wiki « Minior » (révision 192821), Serebii (une page par Pluie de Météno : Orionides, Léonides, Géminides). Noyau Vert 2026-10-19 (Orionides), Jaune 2026-11-14 (Léonides), Rouge 2026-12-11 (Géminides, hémisphère nord uniquement), Bleu 2026-12-11 (Géminides, hémisphère sud uniquement). Lignes ajoutées : `774-green`, `774-yellow`, `774-red`, `774-blue`, variante `normal`, `is_regional` = 1 et `region_note` pour Rouge et Bleu. Orange, Indigo, Violet : non sortis (Pokémon GO Wiki : « Unreleased »), pas de ligne. Leek Duck et Pokémon GO Hub confirment les faits de l'événement (dates, Rouge nord / Bleu sud) ; ils ne sont pas des sources enregistrées et ne sont pas cités.
- **Écarts** : aucun (les trois sources concordent sur les dates et les hémisphères). Poképédia date Météno normal au 2026-11-14 et chromatique au 2026-12-05 : écarts déjà notés au lot 4b-2 (lignes 774), non modifiés.
- **Non fait** : chromatique des noyaux (aucune source ne le date ; l'image `Minior red core shiny.png` de Pokémon GO Wiki n'est pas une date) ; noms des formes en anglais, français, allemand, italien et espagnol (PokeAPI n'a que ja, ko, zh ; le texte de jeu de GO n'est pas dans le GAME_MASTER ; Poképédia donne « Noyau Rouge » mais c'est une source unique) ; la forme 774 (Météno) est liée à `MINIOR_METEOR_RED` alors que le jeu publie `MINIOR_METEOR` (mêmes stats : sans effet sur les valeurs) ; le suivi des trois noyaux à venir (Orange, Indigo, Violet : Eta Aquarides, Delta Aquarides du Sud, Perséides 2027).
- **Tests** : classe `Phase7fMinior`.
