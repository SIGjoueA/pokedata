"""Lot 5e / 5e2 report: coverage of ability_effect / item_effect, vocabulary use, open discrepancies."""
import collections, json, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
db = sqlite3.connect(ROOT / "build" / "pokedata.sqlite")
db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()
det = json.loads((ROOT / "reports/phase5e-details.json").read_text("utf-8"))

n_ab = q("SELECT COUNT(*) n FROM ability")[0]["n"]
n_ae, n_ie = q("SELECT COUNT(*) n FROM ability_effect")[0]["n"], q("SELECT COUNT(*) n FROM item_effect")[0]["n"]
w_ab, w_it = q("SELECT COUNT(DISTINCT ability_id) n FROM ability_effect")[0]["n"], q("SELECT COUNT(DISTINCT item_id) n FROM item_effect")[0]["n"]
L = ["# Lots 5e et 5e2 : effets des talents et des objets tenus, avec condition (données 2026.12.02.7, schéma 1.6.0)", "",
     "Règle : pas de niveau « données du jeu » (les dumps ne contiennent que noms et textes) ; un effet n'est publié que si deux encyclopédies sur trois (Bulbapedia, Poképédia, Serebii) le confirment. PokeAPI et Showdown ne votent pas. Jeu : `sv`. Aucun texte de wiki n'est stocké.", "",
     "## Lignes", "", f"- `ability_effect` : {n_ae} lignes, {w_ab} talents sur {n_ab} ({100 * w_ab // n_ab} %).",
     f"- `item_effect` : {n_ie} lignes, {w_it} objets tenus (sur {det['items_candidates']} proposés).",
     f"- `item` : +{det['items_added']} objets tenus (lignes seulement ; la table ne contenait que les 44 objets d'évolution), noms en 10 langues.",
     f"- Talents proposés : {det['abilities_candidates']} ; non écrits car portés par aucune forme de `sv` : {', '.join(det['skipped'].get('ability-not-in-sv', [])) or 'aucun'}.",
     f"- Confirmations par ligne proposée (nombre d'encyclopédies d'accord) : {', '.join(f'{k} → {v}' for k, v in sorted(det['sources'].items(), reverse=True))}.",
     f"- Effets `open` (moins de deux sources, non publiés) : {sum(det['open'].values())}.", "",
     "## Vocabulaire utilisé", "", "| table | effect | lignes |", "|---|---|---|"]
for t in ("ability_effect", "item_effect"):
    for r in q(f"SELECT effect, COUNT(*) n FROM {t} GROUP BY effect ORDER BY n DESC, effect"):
        L.append(f"| `{t}` | `{r['effect']}` | {r['n']} |")
L += ["", "## Conditions (schéma 1.6.0)", "", "| table | condition_kind | lignes |", "|---|---|---|"]
for t in ("ability_effect", "item_effect"):
    for r in q(f"SELECT COALESCE(condition_kind, '(aucune : toujours)') k, COUNT(*) n FROM {t} GROUP BY 1 ORDER BY n DESC, 1"):
        L.append(f"| `{t}` | {r['k']} | {r['n']} |")
c9, cw = det["control_generation_ix"], det["control_whole_section"]
L += ["", "## Test à vide (lignes fausses fabriquées : autre stat, autre type, signe ou valeur changés)", "",
      f"- Lecture de toute la section « Effet » : {cw['false_confirmed']} fausses lignes confirmées par deux sources sur {cw['mutants']}.",
      f"- Lecture restreinte à la génération IX : {c9['false_confirmed']} sur {c9['mutants']}."]
L += ["", "## Statuts de vérification", ""]
for r in q("SELECT table_name, status, COUNT(*) n FROM verification WHERE table_name IN ('ability_effect','item_effect') GROUP BY 1,2 ORDER BY 1,2"):
    L.append(f"- `{r['table_name']}` : {r['status']} {r['n']}")
L += ["", "## Effets non publiés (moins de deux sources, écart `open`)", ""]
for r in q("SELECT table_name, row_key, note, alternatives FROM discrepancy WHERE rule='open' AND table_name IN ('ability_effect','item_effect') ORDER BY id"):
    k = json.loads(r["row_key"])
    L.append(f"- `{r['table_name']}` {r['note']} : effet `{k[2]}` / `{k[3]}`" + (f" ({k[5]})" if k[5] else "") + (f" [condition {'/'.join(x for x in k[-4:] if x)}]" if any(k[-4:]) and k[-4] else "") + f" ; {len(json.loads(r['alternatives']))} source(s) l'énoncent")
print("\n".join(L))
