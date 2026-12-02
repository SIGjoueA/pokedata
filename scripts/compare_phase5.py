"""Phase 5 (lot 5a) report: type charts of pokedata vs the Pokédex (docs/data/core.json charts 1 / 2 / 6), GO combat constants vs sim.js,
volumes per table and the list of facts left open. Usage: python3 scripts/compare_phase5.py /workspace/pokedex/docs/data > reports/phase5-battle.md"""
import collections, json, re, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BUILD, ROOT

PX = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/pokedex/docs/data")
db = sqlite3.connect(BUILD / "pokedata.sqlite"); db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()
det = json.loads((ROOT / "reports/phase5-details.json").read_text("utf-8"))
L = []; w = L.append
w("# Phase 5, lot 5a : fondations du combat (schéma 1.5.0)\n")
w("Règle : données du jeu d'abord (PKHeX, GAME_MASTER) ; sinon 2 des 3 encyclopédies (Bulbapedia, Serebii, Poképédia). PokeAPI et Showdown sont des "
  "points de départ sans voix. Un fait non confirmé par deux sources n'est pas publié : il devient un écart `open`.\n")
w("## Volumes\n")
w("| Table | Lignes |\n|---|---:|")
for t in ("type_chart", "type_chart_game", "type_efficacy", "battle_constant", "field_effect", "field_effect_modifier", "nature", "status_condition",
          "status_condition_effect", "move_variant_link", "ability_effect", "item_effect"):
    w(f"| {t} | {q(f'SELECT COUNT(*) n FROM {t}')[0]['n']} |")
w(f"| translation (natures, 10 langues) | {q(chr(83)+'ELECT COUNT(*) n FROM translation WHERE entity_type=?', 'nature')[0]['n']} |")
w("\n`move_variant_link`, `ability_effect` et `item_effect` sont créées et vides (talents et objets : lot 5e).\n")

w("## Tables des types : pokedata ↔ Pokédex\n")
try:
    ch = json.loads((PX / "core.json").read_text("utf-8"))["charts"]
    w("| Table | Cases ≠ 1 pokedata | Cases ≠ 1 Pokédex | Différences |\n|---|---:|---:|---:|")
    for cid, key in (("gen1", "1"), ("gen2-5", "2"), ("gen6+", "6")):
        mine = {(r["attacking_type"], r["defending_type"]): r["factor"] for r in q("SELECT * FROM type_efficacy WHERE type_chart_id=?", cid)}
        px = {(a, d): f for a, row in ch[key].items() for d, f in row.items()}
        diff = sorted(set(mine) ^ set(px) | {k for k in mine if k in px and mine[k] != px[k]})
        w(f"| {cid} | {len(mine)} | {len(px)} | {len(diff)} |")
        for k in diff[:10]: w(f"|  ↳ {k[0]} → {k[1]} | {mine.get(k)} | {px.get(k)} | |")
except Exception as e:
    w(f"(Pokédex non disponible : {e})")
w("")
cc = det["chart_cells"]
w("Lecture des tableaux : " + " ; ".join(f"{k} = {v['non_neutral']} cases ≠ 1, {v['wiki_disagreements']} désaccord entre wikis" for k, v in cc.items()) +
  ". Bulbapedia et Poképédia concordent sur les trois tableaux, Serebii sur gen2-5 (Gén. V).\n")

w("## Constantes GO : pokedata ↔ Pokédex (sim.js)\n")
try:
    sim = (PX.parent / "sim.js").read_text("utf-8")
    m = re.search(r"STAB = ([\d.]+), SE = ([\d.]+), NVE = ([\d.]+), IMM = ([\d.]+)", sim)
    px = dict(zip(("stab", "SE", "NVE", "IMM"), map(float, m.groups())))
    mine = {"stab": float(q("SELECT value FROM battle_constant WHERE game_id='go' AND key='stab'")[0]["value"])}
    ef = {r["k"]: r["factor"] for r in q("""SELECT CASE WHEN factor>1 THEN 'SE' WHEN factor>0.5 THEN 'NVE' ELSE 'IMM' END k, factor FROM type_efficacy WHERE type_chart_id='go' GROUP BY factor""")}
    mine.update(ef)
    w("| Constante | pokedata | Pokédex |\n|---|---:|---:|")
    for k in ("stab", "SE", "NVE", "IMM"): w(f"| {k} | {mine.get(k)} | {px[k]} |")
except Exception as e:
    w(f"(sim.js non disponible : {e})")
w("")

w("## Exemples publiés\n")
ex = [("sv", "crit_multiplier"), ("bw", "crit_multiplier"), ("xy", "crit_stage_rates"), ("sv", "stab_tera_same"), ("sv", "stage_multipliers"), ("go", "stab"), ("go", "pvp.max_energy")]
for g, k in ex:
    r = q("SELECT value, unit FROM battle_constant WHERE game_id=? AND key=?", g, k)
    w(f"- `{g}` / `{k}` = `{r[0]['value'] if r else '—'}`")
w("")
w("## Faits non publiés (écarts `open`)\n")
by = collections.defaultdict(list)
for it in det["items"]:
    if it["rule"] == "open" and it["table"] != "type_efficacy": by[it["note"] or it["table"]].append(it)
w("| Fait | Lignes | Sources qui l'énoncent |\n|---|---:|---|")
for note, its in sorted(by.items(), key=lambda kv: -len(kv[1])):
    w(f"| {(note or '')[:140]} | {len(its)} | {', '.join(sorted({a['source'] for i in its for a in i['alternatives']}))} |")
w(f"\nPages absentes : {', '.join(det['missing_pages']) or 'aucune'}. Bulbapedia n'a pas de page propre pour le givre (Frostbite redirige vers « Status condition ») ; "
  "Poképédia nomme « Zone Magique » ce que nous cherchions sous « Salle Magique » (page récupérée) ; « Distorsion » est une page d'homonymie.\n")
w("## Hors lot\n")
w("- Noms localisés des altérations d'état : aucun texte de jeu extrait, donc non publiés.\n- Valeurs propres à Champions (Poképédia) : écartées. Légendes Arceus / Z-A : pas de constantes (mécaniques différentes).\n"
  "- LGPE : formule de stats propre (AV) non publiée ; pas d'effets de terrain.")
print("\n".join(L))
