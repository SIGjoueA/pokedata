"""Lot 5d report: GO PvP leagues, shields, CMP, and the PvP move stats (go_move_stats) against the Pokedex pvp-moves.json."""
import collections, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
dex = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/pokedex/docs/data")
db = sqlite3.connect(ROOT / "build" / "pokedata.sqlite")
db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()

L = ["# Lot 5d : ligues PvP de GO", "",
     "Règle : plafonds et règles de ligue = GAME_MASTER (données du jeu) ; boucliers et priorité des attaques chargées = 2 sources sur 3 parmi Bulbapedia, Serebii et le Pokémon GO Wiki (Poképédia n'a aucune page sur les combats de GO).", "",
     "## Constantes `battle_constant` (game_id `go`, clés `pvp.*`)", "", "| clé | valeur | unité | statut |", "|---|---|---|---|"]
rows = q("""SELECT c.key, c.value, c.unit, v.status FROM battle_constant c
            LEFT JOIN verification v ON v.table_name='battle_constant' AND v.row_key=json_array(c.game_id, c.key)
            WHERE c.game_id='go' AND c.key LIKE 'pvp.%' ORDER BY c.key""")
for r in rows:
    L.append(f"| `{r['key']}` | `{r['value']}` | {r['unit'] or ''} | {r['status'] or ''} |")
L += ["", f"{len(rows)} constantes publiées.", "", "## Écarts consignés (`discrepancy`)", ""]
for r in q("""SELECT row_key, rule, note FROM discrepancy WHERE table_name='battle_constant' AND row_key LIKE '%"pvp.%' ORDER BY id"""):
    L.append(f"- `{json.loads(r['row_key'])[1]}` ({r['rule']}) : {r['note']}")
L += ["", "## Énergie et tours des capacités PvP (`go_move_stats`, exposés par `go/moves.json` et `go/move/{id}.json`)", ""]
ours = {r["go_move_id"]: r for r in q("SELECT * FROM go_move_stats WHERE valid_to IS NULL AND pvp_power IS NOT NULL")}
kinds = collections.Counter(r["kind"] for r in q("SELECT m.kind FROM go_move_stats s JOIN go_move m ON m.id=s.go_move_id WHERE s.valid_to IS NULL AND s.pvp_power IS NOT NULL"))
L.append(f"- Capacités avec stats PvP : {len(ours)} (rapides {kinds['fast']}, chargées {kinds['charged']}).")
px = json.loads((dex / "pvp-moves.json").read_text("utf-8"))["m"]
ok = bad = 0; ex = []
for k, (pw, en, tu) in px.items():
    r = ours.get(k)
    if not r: continue
    mine = (r["pvp_power"], abs(r["pvp_energy"]), r["pvp_turns"] or 0)
    if mine == (pw, abs(en), tu): ok += 1
    else:
        bad += 1
        if len(ex) < 10: ex.append(f"`{k}` : base {mine}, Pokédex {(pw, en, tu)}")
L.append(f"- Comparaison avec `pvp-moves.json` du Pokédex (puissance, énergie, tours) : {ok} identiques, {bad} différentes, {len(set(px) - set(ours))} absentes de la base, {len(set(ours) - set(px))} absentes du Pokédex.")
L += [f"  - {e}" for e in ex]
print("\n".join(L))
