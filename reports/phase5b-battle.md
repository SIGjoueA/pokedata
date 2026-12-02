# Phase 5, lot 5b : drapeaux de capacités, effets de stats, G-Max, liens Z/Max/G-Max (schéma 1.5.0)

Règle : données du jeu d'abord (PKHeX n'a ni drapeaux ni G-Max) ; sinon 2 des 3 encyclopédies (Bulbapedia, Serebii, Poképédia). PokeAPI et Showdown sont des points de départ sans voix. Un fait non confirmé par deux sources n'est pas publié : il devient un écart `open`.

## Volumes

| Table / champ | Lignes |
|---|---:|
| move | 953 |
| move_game | 7916 |
| move_effect_stat | 1018 |
| move_variant_link | 4683 |
| move (kind=gmax) | 33 |
| translation (noms G-Max) | 98 |
| move_variant_link z / max / gmax | 808 / 669 / 3206 |

Publié (lot) : move 33, move.kind_fix 18, move_effect_stat 1018, move_game.effect_chance 306, move_game.flags 6023, move_game.gmax 99, move_game.makes_contact 5931, move_game.target 6257, move_variant_link 4683.

## Identifiants G-Max (plage réservée)

PKHeX et les dumps de jeu n'attribuent pas de numéro officiel aux capacités G-Max (la liste Bulbapedia « List of G-Max Moves » recommence à 1). Les 33 capacités uniques portent les identifiants **20001–20033**, dans l'ordre de cette liste, hors des numéros officiels 1–920 et des Shadow 10001–10018. Ce n'est **pas une nouvelle table** : les lignes vont dans `move`, `move_game`, `translation` et `move_variant_link` (`form_id` obligatoire pour `kind=gmax`). Convention documentée en plan §29 et dans le README.

## G-Max : pokedata ↔ Pokédex (`gmax-moves.json`)

Pokédex : 34 formes, 33 capacités uniques. pokedata : 33 capacités, 33 liens de formes.

| Forme Pokédex | EN Pokédex | EN pokedata | FR Pokédex | FR pokedata | Type | Écart |
|---|---|---|---|---|---|---|
| 12-gmax | G-Max Befuddle | G-Max Befuddle | Illusion G-Max | Illusion G-Max | bug/bug | idem |
| 131-gmax | G-Max Resonance | G-Max Resonance | Résonance G-Max | Résonance G-Max | ice/ice | idem |
| 133-gmax | G-Max Cuddle | G-Max Cuddle | Câlin G-Max | Câlin G-Max | normal/normal | idem |
| 143-gmax | G-Max Replenish | G-Max Replenish | Récolte G-Max | Récolte G-Max | normal/normal | idem |
| 25-gmax | G-Max Volt Crash | G-Max Volt Crash | Foudre G-Max | Foudre G-Max | electric/electric | idem |
| 3-gmax | G-Max Vine Lash | G-Max Vine Lash | Fouet G-Max | Fouet G-Max | grass/grass | idem |
| 52-gmax | G-Max Gold Rush | G-Max Gold Rush | Pactole G-Max | Pactole G-Max | normal/normal | idem |
| 569-gmax | G-Max Malodor | G-Max Malodor | Pestilence G-Max | Pestilence G-Max | poison/poison | idem |
| 6-gmax | G-Max Wildfire | G-Max Wildfire | Fournaise G-Max | Fournaise G-Max | fire/fire | idem |
| 68-gmax | G-Max Chi Strike | G-Max Chi Strike | Frappe G-Max | Frappe G-Max | fighting/fighting | idem |
| 809-gmax | G-Max Meltdown | G-Max Meltdown | Fonte G-Max | Fonte G-Max | steel/steel | idem |
| 812-gmax | G-Max Drum Solo | G-Max Drum Solo | Percussion G-Max | Percussion G-Max | grass/grass | idem |
| 815-gmax | G-Max Fireball | G-Max Fireball | Pyroball G-Max | Pyroball G-Max | fire/fire | idem |
| 818-gmax | G-Max Hydrosnipe | G-Max Hydrosnipe | Gâchette G-Max | Gâchette G-Max | water/water | idem |
| 823-gmax | G-Max Wind Rage | G-Max Wind Rage | Rafale G-Max | Rafale G-Max | flying/flying | idem |
| 826-gmax | G-Max Gravitas | G-Max Gravitas | Ondes G-Max | Ondes G-Max | psychic/psychic | idem |
| 834-gmax | G-Max Stonesurge | G-Max Stonesurge | Récif G-Max | Récif G-Max | water/water | idem |
| 839-gmax | G-Max Volcalith | G-Max Volcalith | Téphra G-Max | Téphra G-Max | rock/rock | idem |
| 841-gmax | G-Max Tartness | G-Max Tartness | Corrosion G-Max | Corrosion G-Max | grass/grass | idem |
| 842-gmax | G-Max Sweetness | G-Max Sweetness | Nectar G-Max | Nectar G-Max | grass/grass | idem |
| 844-gmax | G-Max Sandblast | G-Max Sandblast | Enlisement G-Max | Enlisement G-Max | ground/ground | idem |
| 849-amped-gmax | G-Max Stun Shock | G-Max Stun Shock | Choc G-Max | Choc G-Max | electric/electric | idem |
| 849-low-key-gmax | G-Max Stun Shock | G-Max Stun Shock | Choc G-Max | Choc G-Max | electric/electric | idem |
| 851-gmax | G-Max Centiferno | G-Max Centiferno | Combustion G-Max | Combustion G-Max | fire/fire | idem |
| 858-gmax | G-Max Smite | G-Max Smite | Sentence G-Max | Sentence G-Max | fairy/fairy | idem |
| 861-gmax | G-Max Snooze | G-Max Snooze | Torpeur G-Max | Torpeur G-Max | dark/dark | idem |
| 869-gmax | G-Max Finale | G-Max Finale | Cure G-Max | Cure G-Max | fairy/fairy | idem |
| 879-gmax | G-Max Steelsurge | G-Max Steelsurge | Percée G-Max | Percée G-Max | steel/steel | idem |
| 884-gmax | G-Max Depletion | G-Max Depletion | Usure G-Max | Usure G-Max | dragon/dragon | idem |
| 892-rapid-strike-gmax | G-Max Rapid Flow | G-Max Rapid Flow | Multicoup G-Max | Multicoup G-Max | water/water | idem |
| 892-single-strike-gmax | G-Max One Blow | G-Max One Blow | Coup Final G-Max | Coup Final G-Max | dark/dark | idem |
| 9-gmax | G-Max Cannonade | G-Max Cannonade | Canonnade G-Max | Canonnade G-Max | water/water | idem |
| 94-gmax | G-Max Terror | G-Max Terror | Hantise G-Max | Hantise G-Max | ghost/ghost | idem |
| 99-gmax | G-Max Foam Burst | G-Max Foam Burst | Bulles G-Max | Bulles G-Max | water/water | idem |

Écarts de contenu (nom ou type) : 0. Les 34 formes du Pokédex sont associées (Salarsen amped et low-key partagent l'id 20013). Exception : G-Max Gravitas (20016, forme 826-gmax) n'a aucun lien depuis une capacité de base, parce que `move_game` n'a aucune capacité Psy officielle pour sw (ni sm, usum, xy, oras) — trou antérieur au lot 5b, non comblé dans cette release.

## Capacités déjà publiées : pokedata ↔ Pokédex (`moves.json`) — contrôle de régression

Entrées Pokédex (hors métadonnées) : 819. Absentes de `move_game` : 8. Types différents (échantillon sv ou dernier jeu) : 0. Catégories différentes : 261.
Absentes (extrait) : 112, 189, 285, 296, 428, 588, 718, 750.

## Exemples publiés

- Lance-Flammes (53, sv) : flags `["protect"]`, contact `0`, cible `selected-pokemon`, effect_chance `10`.
- Effet Lance-Flammes (sv) : target burn None 10%
- Danse Lames (14, sv) : user atk 2 (chance 100)
- Fouet G-Max (20027) lié à la forme `3-gmax` (Florizarre Gigamax), bases herbivores au nombre de 33.
- Tonnerre (85) en SM/USUM : z→647, z→647 (Z typé 647 conservé ; 700 et 719 non publiés).
- Kind des Z typés spéciaux 623 / 657 : `z` / `z`.

## Faits non publiés (écarts `open`)

| Fait | Lignes (détail lot) |
|---|---:|
| exclusive_z | 1 |
| exclusive_z_conflict | 2 |
| flags | 186 |
| gmax_names | 1 |
| move_effect_stat | 282 |

- (282) les deux encyclopédies ne donnent pas le même effet chiffré : non publié
- (1) Z exclusif non confirmé sur Poképédia : non publié
- (1) plusieurs Z exclusifs sur la même base (700 Stoked Sparksurfer et 719 10,000,000 Volt Thunderbolt pour Tonnerre) : l'index unique et le CHECK (form_id interdit pour kind=z) interdisent de les stocker sans changer la structure ; non publiés ; le Z typé est conservé ; un form_id ou
- (1) noms G-Max divergents : non publié

Précisions :

- **Tonnerre (85)** : deux Z exclusifs, 700 Stoked Sparksurfer (Raichu d'Alola) et 719 10,000,000 Volt Thunderbolt (Pikachu casquette). L'index unique `(game_id, base_move_id, kind, IFNULL(form_id,''))` et le CHECK (`form_id` interdit pour `kind=z`) interdisent de les stocker sans changer la structure. Ils restent en écart `open` ; le Z typé (647 Gigavolt Havoc, spécial) est conservé. Un `form_id` (ou une autre clé) devra être validé plus tard.

- **Gardien d'Alola (698)** : Z exclusif de Force-Nature, non confirmé sur la page Poképédia « Capacité Z » au moment de l'import ; non publié.

- **Résonance G-Max (20007)** : nom japonais divergent entre les deux encyclopédies, donc non publié (EN et FR le sont).

- Drapeaux et noms qui n'ont qu'une source (listes mécaniques incomplètes, langues hors ja/en/fr souvent présentes sur une seule wiki) : non publiés.

- `swisle` / `swcrown` n'ont pas de lignes `move_game` pour les capacités de base (seulement les 33 G-Max ajoutées) : les liens Max/G-Max sont donc publiés sur `sw` uniquement, ce qui reflète les données déjà en base.

- `extra` des styles Légendes Arceus / Z-A : pas de dump au schéma clair, donc laissé vide.

## Hors lot

- Lot 5c (et suivants) non enchaîné.
- Talents et objets (`ability_effect`, `item_effect`) : lot 5e, après 5d.

