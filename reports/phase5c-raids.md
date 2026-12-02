# Lot 5c-1 : paliers et boss de raid (données 2026.12.02.4, schéma 1.5.0)

## Lignes publiées

- `raid_tier` : 43 lignes au total (13 paliers GO déjà publiés, inchangés + 30 nouveaux) :
  - Téra Paldea (`sv`) 1–7★, Septentria (`svmask`) 1–6★, Terra-Dôme (`svdisk`) 1–6★ ;
  - max-raid Épée/Bouclier (`sw`) 1–5★ (règles seulement : 10 tours, 4 K.O.) ;
  - Combats Max GO (`go-max-battle`) 1–6★ (coût en particules, et XP quand 2 sources s'accordent).
- `raid_boss` : 930 lignes (700 Téra fixes, 174 de distribution, 56 de 7★), toutes issues de PKHeX, aucune forme non rattachée.
- Dates 7★ : 50 des 56 boss ont au moins une fenêtre publiée (2 sources d'accord). Les 6 lignes restantes sont les trois doublons PKHeX (Pikachu Eau, Rugit-Lune Dragon, Garde-de-Fer Fée), deux lignes chacun, sans date, écart `open`.

## Exemples

- Paldea 6★ : niveau 90 en combat, 75 à la capture, multiplicateur de PV ×25, 1 800 Points de Ligue.
- Paldea 7★ : multiplicateur ×30 (Serebii + Bulbapedia) ; écart majority avec Poképédia (×25). Niveau 100. Exceptions par boss (×35, ×50, premier Dracaufeu ×25) : une seule source, non publiées.
- Paldea 5★ : bouclier ×0,2 / ×0,35 / ×0,75 (Bulbapedia + Serebii). 1 600 PL (Serebii + Poképédia) ; écart avec Bulbapedia (1 500).
- Boucliers des autres paliers (Paldea 6★, Septentria, Terra-Dôme) : Bulbapedia seule, non publiés, écart `open`.
- Florizarre Sol 7★ : fenêtres `2024-02-28`–`2024-03-05` et `2026-01-09`–`2026-01-15` ; jamais chromatique.
- Combat Max GO 1★ : 250 particules, 5 000 XP. PV, CPM et durée : Bulbapedia seule, non publiés. Palier 6 : pas d'XP unique (25 000 Gigamax / 50 000 Éthernatos).
- Les 13 paliers de raids GO déjà en base ne sont pas modifiés.

## Comparaison avec le Pokédex

## Boss 7★
- 53 clés (espèce, type Téra) communes, 0 seulement dans le Pokédex, 0 seulement ici, 4 avec des fenêtres différentes.
- Les écarts de dates sont attendus : le Pokédex retient parfois une fenêtre à une seule source, ou tranche par défaut Poképédia ; ici une fenêtre n'est publiée que si deux sources sont d'accord, et les trois doublons PKHeX n'ont pas de date.

### Exemples
- Rugit-Lune (1005-dragon) : pokedata [] ; Pokédex [('2025-10-03', '2025-10-12')] ; seulement Pokédex [('2025-10-03', '2025-10-12')]
- Garde-de-Fer (1006-fairy) : pokedata [] ; Pokédex [('2025-10-03', '2025-10-12')] ; seulement Pokédex [('2025-10-03', '2025-10-12')]
- Pikachu (25-water) : pokedata [] ; Pokédex [('2023-02-24', '2023-02-27'), ('2024-07-12', '2024-07-25')] ; seulement Pokédex [('2023-02-24', '2023-02-27'), ('2024-07-12', '2024-07-25')]
- Blindépique (652-rock) : pokedata [('2023-05-12', '2023-05-14'), ('2023-05-19', '2023-05-19'), ('2023-06-16', '2023-06-18'), ('2026-04-24', '2026-04-30')] ; Pokédex [('2023-05-12', '2023-05-14'), ('2023-06-16', '2023-06-18'), ('2026-04-24', '2026-04-30')] ; seulement pokedata [('2023-05-19', '2023-05-19')]

## Index des raids du Pokédex (`raids.json`)
- Le Pokédex indexe les antres et cristaux (Épée/Bouclier + Téra) ; les antres restent reportées (lot 5c-2). Les 930 boss Téra ici viennent de PKHeX, pas de cet index.

