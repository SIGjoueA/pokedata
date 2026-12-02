"""Compare lot 5c-1 (raid_tier / raid_boss / 7-star dates) with the Pokedex tera7.json and raids.json."""
import collections, json, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
dex = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/pokedex/docs/data")

db = sqlite3.connect(BUILD / "pokedata.sqlite")
db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()

lines = ["# Comparaison lot 5c-1 avec le Pokédex", ""]

# tiers
nt = q("SELECT COUNT(*) n FROM raid_tier")[0]["n"]
nb = q("SELECT COUNT(*) n FROM raid_boss")[0]["n"]
n7 = q("SELECT COUNT(*) n FROM raid_boss WHERE tier='7' AND kind='tera-raid'")[0]["n"]
dated = q("SELECT COUNT(*) n FROM raid_boss WHERE tier='7' AND start_at IS NOT NULL")[0]["n"]
lines += [f"- `raid_tier` : {nt} lignes.", f"- `raid_boss` : {nb} lignes, dont {n7} boss 7★ et {dated} avec au moins une date publiée.", ""]

# tera7 windows vs pokedex
px = json.loads((dex / "tera7.json").read_text("utf-8"))
ours = {}
for r in q("SELECT * FROM raid_boss WHERE tier='7' AND kind='tera-raid'"):
    extra = json.loads(r["extra"] or "{}")
    wins = extra.get("windows") or ([{"start": r["start_at"], "end": r["end_at"]}] if r["start_at"] else [])
    key = (r["form_id"], r["tera_type_id"] or "")
    ours.setdefault(key, []).append({"id": r["id"], "form_id": r["form_id"], "windows": wins, "start": r["start_at"], "end": r["end_at"]})

px_map = {}
for r in px.get("raids") or []:
    px_map[(str(r.get("k") or r.get("id","").split("-")[0]), r.get("tera") or "")] = r

both = sorted(set(ours) | set(px_map))
match = miss_us = miss_px = win_diff = 0
examples = []
for k in both:
    if k not in ours:
        miss_us += 1
        if len(examples) < 8:
            examples.append(f"- Pokédex seulement : {k} ({px_map[k].get('n')})")
        continue
    if k not in px_map:
        miss_px += 1
        if len(examples) < 8:
            examples.append(f"- pokedata seulement : {k} (id {ours[k][0]['id']})")
        continue
    match += 1
    ow = {(w["start"], w["end"]) for b in ours[k] for w in b["windows"]}
    pw = {(w["s"], w["e"]) for w in px_map[k].get("windows") or []}
    # pokedex may keep single-source windows; we only keep 2-of-3
    if ow != pw:
        win_diff += 1
        only_px = pw - ow
        only_us = ow - pw
        if len(examples) < 12:
            examples.append(f"- {px_map[k].get('n')} ({k[0]}-{k[1]}) : pokedata {sorted(ow)} ; Pokédex {sorted(pw)}"
                            + (f" ; seulement Pokédex {sorted(only_px)}" if only_px else "")
                            + (f" ; seulement pokedata {sorted(only_us)}" if only_us else ""))

lines += ["## Boss 7★",
          f"- {match} clés (espèce, type Téra) communes, {miss_us} seulement dans le Pokédex, {miss_px} seulement ici, {win_diff} avec des fenêtres différentes.",
          "- Les écarts de dates sont attendus : le Pokédex retient parfois une fenêtre à une seule source, ou tranche par défaut Poképédia ; ici une fenêtre n'est publiée que si deux sources sont d'accord, et les trois doublons PKHeX n'ont pas de date.",
          ""]
if examples:
    lines += ["### Exemples", *examples, ""]

# raids.json ( Paldea / Kitakami / Blueberry indexes ) — just counts
rj = json.loads((dex / "raids.json").read_text("utf-8"))
lines += ["## Index des raids du Pokédex (`raids.json`)",
          f"- Le Pokédex indexe les antres et cristaux (Épée/Bouclier + Téra) ; les antres restent reportées (lot 5c-2). Les {nb} boss Téra ici viennent de PKHeX, pas de cet index.",
          ""]

out = ROOT / "reports/phase5c-raids.md"
out.write_text("\n".join(lines) + "\n", "utf-8")
print("\n".join(lines))
print("wrote", out)
