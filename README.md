# pokedata

> **Projet de fans non officiel.** Données © Nintendo / Creatures Inc. / GAME FREAK inc. / The Pokémon Company. Ni affilié, ni approuvé par eux. Voir [NOTICE.md](NOTICE.md).

Base de données Pokémon ouverte, vérifiée et multilingue (ja, en, fr, de, it, es, es-419, ko, zh-Hans, zh-Hant + romaji), publiée sous forme de :

- **API statique JSON** : <https://sigjouea.github.io/pokedata/api/v1/index.json>
- **base SQLite** téléchargeable à chaque version de données (Releases `data-AAAA.MM.JJ`)
- **CSV** triés dans [`db/data/`](db/data), qui sont la source de vérité (diffs lisibles d'une mise à jour à l'autre) ; la provenance est découpée par table décrite : `db/data/verification/{table}.csv`, `db/data/citation/{table}.csv`

## Contenu

Espèces (1025) et formes (1702) pour chaque jeu du périmètre (Rouge/Bleu → Légendes Z-A et leurs DLC), avec types, statistiques, talents, taille, poids, taux de capture, EV, groupes d'œufs, sexe, croissance, et les noms officiels dans chaque langue où le jeu est sorti (`game_language`). Évolutions, Pokédex régionaux, catégories ; capacités (valeurs par jeu, CT/CS/DT, noms et descriptions de jeu) ; movesets par jeu et par méthode ; lieux, rencontres, disponibilité par version et règles de chromatiques (phase 3, publiée par lots : générations 1 à 9). Combat (phase 5, lot 5a, schéma 1.5.0) : tables des types gén. I / II-V / VI+, constantes de combat par jeu (critiques, STAB, Téracristal, étages de stats), météo, terrains et salles, 25 natures, altérations d'état et leurs effets. Pokémon GO (phase 4, lots 4a à 4c, schéma 1.4.0) : stats, types, PC max, attaques PvE et PvP, movesets (normales, élite, legacy), évolutions, CPM et coûts de montée en niveau, sorties et chromatiques, mécaniques (échanges, amitié, planchers d'IV, raids, table des types GO), et 114 formes propres à GO (111 costumes, formes Obscures Apex de Lugia et Ho-Oh, Mewtwo armuré), d'après une photo datée du GAME_MASTER.

Prévu ensuite : objets, tables des types des jeux principaux, combats. Voir [`docs/plan.md`](docs/plan.md).

## Vérification

Chaque valeur a une provenance (`citation` → `source_document`, avec empreinte sha256 du fichier ou de la révision de page) et un statut (`verification`) :

| Statut | Règle |
|---|---|
| `game-data` | confirmé par extraction des données des jeux |
| `unanimous` | toutes les sources disponibles concordent |
| `majority` | au moins 2 sources concordantes, dont une de rang 1–2 |
| `single-source` | une seule source existe (signalé dans l'API) |
| `manual` | référentiel saisi à la main et sourcé |

Les movesets (`learnset`) sont vérifiés par ensemble forme × jeu × méthode (schéma 1.1.0) : une ligne de `verification` par ensemble, avec l'empreinte de la liste ; les capacités en plus ou en moins selon chaque source de contrôle sont dans `discrepancy`.

Les rencontres (`encounter`) suivent la même convention, par ensemble zone × version × méthode ; la disponibilité (`availability`) et les lieux sont vérifiés ligne par ligne. À partir de la génération 3, le lieu enregistré par le jeu fait foi ; la provenance du placement est citée. Schéma 1.2.0 (migration 0003) : statut de disponibilité `npc-trade` pour les échanges en jeu. Schéma 1.3.0 (migration 0004) : statut `form-change` pour les formes obtenues en changeant de forme (`detail` : `gender`, `mega`, `primal`, `gigantamax`, `battle`, `item-or-action`). Schéma 1.4.0 (migration 0005) : tables GO en plus (coûts de montée en niveau, constantes, amitié, échanges, planchers d'IV) ; les valeurs GO sont de la donnée de jeu (GAME_MASTER), relue sur un second miroir et sur Bulbapedia et le Pokémon GO Wiki. Schéma 1.5.0 (migration 0006) : altérations d'état et leurs effets, liens de capacités Z / Max / G-Max, effets de talents et d'objets (vocabulaire fermé par des CHECK ; tables vides jusqu'au lot 5e) ; les faits de combat ne sont publiés que si deux sources sur trois (Bulbapedia, Serebii, Poképédia) les confirment, sinon un écart `open` est consigné.

Les désaccords entre sources sont conservés dans `discrepancy` (et dans l'API, champ `discrepancies`). Une valeur déjà vérifiée n'est re-vérifiée que si son empreinte change. Aucun texte rédigé par un wiki n'est stocké : uniquement des faits et des textes officiels des jeux.

## API

Adresses = identifiants du Pokédex (numéro national, `{numéro}-{forme}` pour les formes) ; les slugs lisibles sont fournis en alias.

| Point d'accès | Contenu |
|---|---|
| `api/v1/index.json` | versions, compteurs, liste des points d'accès |
| `api/v1/pokemon/index.json` | toutes les espèces (noms, formes, types actuels) |
| `api/v1/pokemon/{id}.json` | une espèce, ses formes et leurs données par jeu (`games.{jeu}` : une entrée par jeu où la forme est **présente dans les données du jeu**, avec `obtainable`, voir ci-dessous) |
| `api/v1/form/{form_id}.json` | une forme (ex. `6-mega-x`, `37-alola`) ; `games.{jeu}.obtainable` (schéma 1.12.0) : `true` si la forme est obtenable dans au moins une version du jeu (statut de `availability` autre que `unobtainable`, DLC cumulés), `false` si elle est présente dans les données du jeu sans y être obtenable (ex. `801-original` en SM/USUM), absent quand la disponibilité ne couvre pas le jeu (`frlgsw`) |
| `api/v1/ability/{id}.json` | un talent, ses noms et ses porteurs par jeu |
| `api/v1/evolution/{chain_id}.json` | une famille d'évolution : paires de formes et méthodes par jeu (id de chaîne PokeAPI, donné par `pokemon/{id}.json`) |
| `api/v1/pokedex/index.json`, `pokedex/{pokedex_id}.json` | Pokédex régionaux par jeu (ex. `sv-paldea`, `xy-kalos-coastal`) et leurs numéros |
| `api/v1/item/{id}.json` | objets utilisés par les évolutions (noms en 10 langues) |
| `api/v1/move/index.json`, `move/{id}.json` | capacités : noms en 10 langues, valeurs par jeu (type, catégorie, puissance, précision, PP, priorité), CT/CS/DT, descriptions de jeu (anglais, français) |
| `api/v1/machine/{game_id}.json` | liste des CT/CS/DT d'un jeu `[libellé, id de capacité]` |
| `api/v1/learnset/{form_id}.json` | movesets d'une forme par jeu et par méthode (`level-up`, `egg`, `machine`, `tutor`, `reminder`, `mastery`, `plus`) : `[id de capacité, niveau]`, plus l'id de version si la capacité n'existe que dans une version ; écarts des sources de contrôle dans `discrepancies` |

> **Convention des capacités `egg` (lot 8h)** : dans les 17 jeux à reproduction (`gs` → `sv`), les capacités Œuf ne sont portées que par la forme qui éclot de l'Œuf (jamais recopiées sur les évolutions, hors parents de bébés à Encens en Gen 2–8 et Paragruel en `sv`), conformément aux données du jeu ; les capacités exclusives au Rappel en `sv` restent en `reminder`. Pour afficher les capacités Œuf d'une évolution, remonter à la forme de base de sa lignée via `evolution`.

| `api/v1/location/index.json`, `location/{game_id}.json` | lieux d'un jeu : identifiant stable (`kanto-route-3` ≠ `hoenn-route-3`), région, noms de jeu dans les langues du jeu, anciens noms du Pokédex (`aliases.pokedex-legacy`), rencontres par version (méthode, niveaux, conditions), écarts des sources de contrôle |
| `api/v1/pokemon/{id}/locations.json` | pour chaque forme et version : disponibilité (`wild`, `gift`, `npc-trade`, `evolve`, `breed`, `trade-version-exclusive`, `transfer`, `event`, `form-change`, `unobtainable`, avec `detail`), rencontres avec leur lieu (`placement` / `access` quand le lieu ne vient pas du jeu ou demande un objet distribué) et, pour une version DLC, `arrives_with` (jeu de base ou DLC qui apporte la forme) |
| `api/v1/go/index.json` | Pokémon GO : date de la photo du GAME_MASTER (empreinte dans `game_master`), compteurs, statuts des movesets |
| `api/v1/go/pokemon.json` | toutes les formes GO : stats, types, PC max (niv. 40, 50, 51 à 15/15/15), copain, bonbons, 2e attaque, purification, échangeable, Méga (énergie) |
| `api/v1/pokemon/{id}/go.json` | une espèce dans GO : formes, attaques (`normal`, `elite`, `legacy`), évolutions (bonbons, objet, km de copain, heure…) |
| `api/v1/pokemon/{id}/go-cp.json` | PC des 35 combinaisons d'IV à 91 % ou plus aux niveaux 15 à 51, et PC min–max par demi-niveau |
| `api/v1/go/moves.json`, `go/move/{id}.json` | attaques GO : valeurs PvE et PvP, capacité équivalente de la série principale, Pokémon qui l'apprennent |
| `api/v1/go/cpm.json` | CPM par demi-niveau (1 à 55), coûts de montée en niveau (poussière, bonbons, bonbons XL), constantes |
| `api/v1/go/trade.json` | Niveaux d'amitié, coûts d'échange, IV minimum par origine, chanceux |
| `api/v1/go/raids.json` | Paliers de raid GO et Combats Max : PV du boss, durée, coûts en particules |
| `api/v1/raid/index.json` | Index des paliers et boss de raid (Téra, max-raid, GO) |
| `api/v1/raid/tiers.json` | Paliers : Téra (Paldea, Septentria, Terra-Dôme), max-raid (Épée/Bouclier), raids et Combats Max GO |
| `api/v1/raid/bosses.json` | 930 boss Téra (1–6★, distribution, 7★) issus de PKHeX |
| `api/v1/raid/tera7.json` | Boss Téra 7★ ; dates uniquement si deux sources s'accordent |
| `api/v1/raid/dens.json` | Antres Dynamax d'Épée/Bouclier (Zone Sauvage, Île Isolarmure, Couronneige), Antres Dynamax (Max Lair) et cristaux ; taux et lieux seulement si Serebii et Bulbapedia s'accordent |
| `api/v1/raid/distribution.json` | Antres de distribution d'Épée/Bouclier (PKHeX, 68 événements, 1 286 boss) : espèce, forme, niveau, niveau Dynamax, IV garantis, talent, Gigamax, attaques ; ni dates, ni étoiles, ni taux (absents des données du jeu) |
| `api/v1/map/{game_id}.json` | Liens vérifiés vers la page de chaque lieu sur Bulbapedia, Serebii Pokéarth et Poképédia (HTTP 200, sans redirection, confirmés par deux sources sur trois ; schéma 1.7.0), jeux de Rouge/Bleu à Légendes Z-A, DLC compris (lots 6a à 6d) ; pages Serebii Pokéarth propres à chaque jeu de Kanto (`game_id` rb, y, gs, c, frlg, hgss ; lot 6f) ; cartes de Légendes Z-A (schéma 1.11.0, migration 0012 ; lot 7a) : quatre couches `game_map` (Illumis, Labos Lysandre, Égouts, Égouts B) avec `parent_map_id`, `layer_kind`, `layer_order`, `origin_x`, `origin_z`, `units_per_px` (pixel = (x − origin_x) / units_per_px ; négatif = axe inversé), et pour 88 lieux un centre (x, y = Z du jeu) arrondi au dixième, une altitude `z` et une enveloppe convexe marquée `derived`, calculés à partir des points de spawn de Shiny-Stash-Live-Map (commit épinglé) et confirmés par les marqueurs Serebii (`majority`) ; cartes de Paldea (`sv`), Septentria (`svmask`) et Terarium (`svdisk`) (lot 7b, schéma inchangé) : centre, altitude et enveloppe convexe `derived` des 35 lieux ayant des antres de raid Téra (RaidCrawler, commit épinglé), comparés aux marqueurs d'antres de Serebii et, à Paldea, à sv-live-map ; cartes des cinq zones de Hisui (`la`, lots 7c et 7e) : 78 lieux placés d'après les points de spawn de JS-Finder et les lieux qui les contiennent (35 au lot 7c, puis les 43 sous-lieux ajoutés au lot 7e comme lieux `la`, noms du texte du jeu, liens vérifiés) ; règle d'indépendance (§56) : `majority` seulement avec deux extractions distinctes (Serebii recopie Shiny-Stash, RaidCrawler et JS-Finder : Z-A, Septentria, Terarium et Hisui sont `single-source`, Paldea reste `majority`) ; cartes d'Épée / Bouclier (`sw`, `swisle`, `swcrown`, lot 7d) : 42 lieux placés d'après les antres de raid Max de pkTeraRaid et RaidFinder, en pixels de l'image de l'outil (`pixel-top-left`, sans altitude), tous `single-source` (pkTeraRaid reprend RaidFinder ; Serebii n'a pas de coordonnées pour Galar) ; liste dans `api/v1/map/index.json` |
| `api/v1/go/pvp.json` | Ligues PvP de GO (Super, Hyper, Master), boucliers, minuteurs ; la priorité de l'attaque chargée reste non publiée |
| `api/v1/battle/constants/go-pvp.json` | Vue des constantes `pvp.*` du jeu `go` |
| `api/v1/battle/abilities.json` | Effets de combat structurés des talents (jeu `sv`), avec une condition facultative (météo, terrain, catégorie, type, efficacité, PV, espèce, contact ; schéma 1.6.0) ; seuls les effets confirmés par deux sources sont publiés |
| `api/v1/battle/items.json` | Effets de combat structurés des objets tenus (jeu `sv`), avec la même condition facultative |
| `api/v1/go/releases.json` | Sorties GO : formes présentes, chromatiques, Obscur, Purifié |
| `api/v1/go/costumes.json` | Formes propres à GO : 111 costumes, Apex Lugia / Ho-Oh, Mewtwo armuré (noms, première sortie et chromatique seulement si deux sources s'accordent) |
| `api/v1/go/mega-levels.json` | Niveaux de Méga de GO (schéma 1.9.0) : gabarits génériques et propres à 34 espèces, points requis, délai et coût pour l'écourter, énergie, bonus d'attaque et de capture ; aussi dans `pokemon/{id}/go.json` (`mega_levels`, formes Méga) |
| `api/v1/go/max-moves.json`, `go/max-forms.json` | Combats Max de GO (schéma 1.9.0) : attaques Max (sans puissance, absente du GAME_MASTER), attaque Max de chaque type, attaques propres à une forme (G-Max…), coûts des niveaux par groupe, groupe et réglages d'affichage de chaque forme ; aussi dans `pokemon/{id}/go.json` (`max`) |
| `api/v1/go/seasons.json` | Saisons de la Ligue de Combat GO (schéma 1.10.0) : 32 périodes entre fins de saison du GAME_MASTER (numéro public des wikis, `gm_title`), règles de rang (`ranking_rules`) et ajustements de fin de saison |
| `api/v1/go/cups.json`, `go/cup-schedule.json` | Ligues et coupes GO (115 gabarits `COMBAT_LEAGUE_*` : PC max, niveau max, types, fenêtre de capture, Méga-Évolutions, listes d'espèces `[species_id, form_id \| null]`) et calendrier hebdomadaire du Chasseur de VS (13 semaines) |
| `api/v1/type/charts.json` | Tables des types : `gen1`, `gen2-5`, `gen6+` et celle de Pokémon GO |
| `api/v1/battle/index.json` | Index des données de combat (compteurs, questions ouvertes) |
| `api/v1/battle/constants.json`, `battle/constants/{game_id}.json` | Constantes de combat par jeu : critiques, STAB, Téracristal, étages, formules, durées, constantes GO |
| `api/v1/battle/field-effects.json` | Météo, terrains, salles, Gravité et météos GO : multiplicateurs par jeu |
| `api/v1/battle/status.json` | Altérations d'état et effets chiffrés par jeu |
| `api/v1/battle/natures.json` | 25 natures : stats modifiées, noms en 10 langues |
| `api/v1/battle/gmax.json` | 33 capacités G-Max (ids réservés 20001–20033, hors numéros officiels ; 34 formes Gigamax) |
| `api/v1/battle/variants.json` | Liens capacité de base → Z typé ou exclusif, Max, G-Max (`form_id` obligatoire pour un G-Max) |
| `api/v1/battle/formats.json` | Règlements de Pokémon Champions (version 1.3.0) : M-A à M-D avec dates (Bulbapedia et Serebii), liste des 417 formes du règlement M-D (`verification` `majority` ou `single-source`) |
| `api/v1/type/index.json`, `game/index.json`, `game/{id}.json` | référentiels (`game/{id}.json` : règles et verrous de chromatiques) |
| `api/v1/search/{lang}.json` | index de recherche `[nom normalisé, nom, id]` |
| `api/v1/meta/{sources,changelog,verification,languages}.json` | provenance, journal, statuts |
| `api/v1/download.json` | lien vers la base SQLite de la version courante |

Les capacités G-Max n'ont pas de numéro officiel dans PKHeX ni dans les dumps : elles utilisent la plage d'identifiants réservée **20001–20033** (ce n'est pas une nouvelle table ; voir le plan §29).

Les fichiers de données ne contiennent ni date ni numéro de version (seul `index.json` en a), pour que chaque mise à jour ne modifie que ce qui a réellement changé.

## Construire localement

```sh
python3 scripts/build_sqlite.py      # db/data/**/*.csv + db/schema.sql -> build/pokedata.sqlite
python3 scripts/export_api.py        # -> site/api/v1/**
python3 -m unittest discover tests
```

Réimporter depuis les sources (nécessite git, Node.js et .NET 10) :

```sh
python3 scripts/fetch/fetch_sources.py   # cache/ : PokeAPI, Showdown, extraction PKHeX, pages Bulbapedia/Poképédia
python3 scripts/fetch/fetch_more.py bulbapedia pokepedia serebii phase3   # pages des phases 1b, 2 et 3 (Pokédex régionaux, catégories, capacités)
python3 scripts/import_data.py         # -> db/data/*.csv + reports/
python3 scripts/changelog.py             # -> CHANGELOG.md
python3 scripts/compare_learnsets.py > reports/compare-learnsets.md   # comparaison avec le Pokédex (lecture seule)
python3 scripts/compare_phase3.py > reports/compare-locations.md     # lieux et rencontres ↔ Pokédex (lecture seule)
```

## Journal

Voir [CHANGELOG.md](CHANGELOG.md) (généré depuis la table `update_log`).

## Licence

Code et structure : [MIT](LICENSE). Les noms, textes et données Pokémon restent la propriété de leurs ayants droit ([NOTICE.md](NOTICE.md)).
