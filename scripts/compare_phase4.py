"""Phase 4 (lot 4a) report: Pokémon GO data in pokedata vs the Pokédex (docs/data/sp/*.json f.<form>.go, go.json,
pvp-moves.json). Usage: python3 scripts/compare_phase4.py /workspace/pokedex/docs/data > reports/phase4-go.md"""
import collections, json, math, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BUILD, ROOT

PX = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/pokedex/docs/data")
db = sqlite3.connect(BUILD / "pokedata.sqlite"); db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()
det = json.loads((ROOT / "reports/phase4-details.json").read_text("utf-8"))
cpm = {r["level"]: r["cpm"] for r in q("SELECT * FROM go_cp_multiplier")}
def cp(b, L): return max(10, int((b[0] + 15) * math.sqrt(b[1] + 15) * math.sqrt(b[2] + 15) * cpm[L] ** 2 / 10))

gp = {r["form_id"]: dict(r) for r in q("SELECT * FROM go_pokemon WHERE valid_to IS NULL")}
mv = {r["id"]: dict(r) for r in q("SELECT m.id, m.kind, m.move_id, s.* FROM go_move m JOIN go_move_stats s ON s.go_move_id=m.id AND s.valid_to IS NULL")}
ls = collections.defaultdict(dict)
for r in q("SELECT * FROM go_learnset WHERE valid_to IS NULL"): ls[r["form_id"]][r["go_move_id"]] = r["status"]
snap = json.loads(q("SELECT value FROM go_setting WHERE key='gm.snapshot_date'")[0]["value"])

px = {}
for f in sorted((PX / "sp").glob("*.json"), key=lambda p: int(p.stem)):
    for fid, fo in json.loads(f.read_text("utf-8")).get("f", {}).items():
        if fo.get("go"): px[fid] = fo["go"]
gj = json.loads((PX / "go.json").read_text("utf-8")); pxm = gj["moves"]
pvp = json.loads((PX / "pvp-moves.json").read_text("utf-8"))

L = []; w = L.append
w("# Phase 4, lot 4a : Pokémon GO face au Pokédex\n")
w(f"Photo du GAME_MASTER du **{snap}** (miroir alexelgt, relu sur le miroir PokeMiners du {det['gm']['crossread'][1]}). "
  f"Côté Pokédex, les données GO datent du **{gj.get('ts')}** et les valeurs PvP de PvPoke du **{pvp.get('date')}** : "
  "une partie des écarts ci-dessous vient simplement de ces dates (rééquilibrages d'attaques, nouveaux Pokémon), pas d'une erreur.\n")
c = det["counts"]
w("## Ce qui est chargé\n")
w("| table | lignes |\n|---|---|")
for t, n in c.items(): w(f"| {t} | {n} |")
w(f"| evolution_method (jeu go) | {det['evolutions'].get('methods')} (dont {det['evolutions'].get('new_pair', 0)} paires d'évolution nouvelles) |")
w("")
w(f"Movesets : {det['learnset'].get('normal')} normales, {det['learnset'].get('elite')} élite, {det['learnset'].get('legacy')} legacy. "
  f"Formes non reprises (costumes, motifs) : {sum(1 for x in det['skipped_templates'] if x.endswith('costume'))} gabarits ; elles relèvent du lot 4c.\n")

# --- coverage
ours_n = {f for f, r in gp.items() if not (r["extra"] and "temp_evolution" in r["extra"])}
ours_m = set(gp) - ours_n
only_px = sorted(set(px) - set(gp), key=lambda f: (int(f.split("-")[0]), f))
only_us = sorted(set(gp) - set(px), key=lambda f: (int(f.split("-")[0]), f))
w("## Couverture des formes\n")
w(f"- Formes avec données GO : pokedata {len(gp)} ({len(ours_n)} formes + {len(ours_m)} Méga/Primo), Pokédex {len(px)}.")
w(f"- Seulement dans le Pokédex ({len(only_px)}) : " + (", ".join(only_px[:80]) + (" …" if len(only_px) > 80 else "") if only_px else "aucune") + ".")
w(f"- Seulement dans pokedata ({len(only_us)}) : " + (", ".join(only_us[:80]) + (" …" if len(only_us) > 80 else "") if only_us else "aucune") + ".")
w("  Le Pokédex recopie les stats GO sur des formes qui n'ont pas de gabarit propre (Gigamax, formes cosmétiques) ; pokedata ne met une ligne que là où le GAME_MASTER a un gabarit.\n")

# --- stats
both = sorted(set(gp) & set(px), key=lambda f: (int(f.split("-")[0]), f))
sd, td, cd = [], [], []
for f in both:
    r, p = gp[f], px[f]
    a = (r["base_atk"], r["base_def"], r["base_sta"])
    if a != (p.get("a"), p.get("d"), p.get("s")): sd.append(f"{f} : {a[0]}/{a[1]}/{a[2]} (Pokédex {p.get('a')}/{p.get('d')}/{p.get('s')})")
    tt = [t for t in (r["type1_id"], r["type2_id"]) if t]
    if p.get("t") and tt != p["t"]: td.append(f"{f} : {'/'.join(tt)} (Pokédex {'/'.join(p['t'])})")
    if p.get("m50") and (cp(a, 50.0), cp(a, 51.0)) != (p.get("m50"), p.get("m51")):
        cd.append(f"{f} : {cp(a, 50.0)}/{cp(a, 51.0)} (Pokédex {p.get('m50')}/{p.get('m51')})")
w("## Stats, types et PC max\n")
w(f"Sur {len(both)} formes communes : {len(both) - len(sd)} stats identiques, {len(sd)} différentes ; {len(td)} écarts de type ; {len(cd)} écarts de PC max (niv. 50/51, 15/15/15).\n")
for title, lst in (("Stats différentes", sd), ("Types différents", td), ("PC max différents", cd)):
    if lst:
        w(f"**{title}** ({len(lst)}) :\n"); w("\n".join(f"- {x}" for x in lst[:60]) + ("\n- …" if len(lst) > 60 else "")); w("")
# buddy / third move
bd = [f"{f} : {gp[f]['buddy_km']} km (Pokédex {px[f].get('bd')})" for f in both if px[f].get("bd") is not None and gp[f]["buddy_km"] is not None and float(px[f]["bd"]) != gp[f]["buddy_km"]]
th = [f"{f} : {gp[f]['third_move_stardust']}/{gp[f]['third_move_candy']} (Pokédex {px[f]['th'][0]}/{px[f]['th'][1]})" for f in both
      if px[f].get("th") and gp[f]["third_move_stardust"] is not None and [gp[f]["third_move_stardust"], gp[f]["third_move_candy"]] != px[f]["th"]]
w(f"Distance de copain : {len(bd)} écarts. Coût de la 2e attaque chargée : {len(th)} écarts.\n")
for x in (bd + th)[:30]: w(f"- {x}")
w("")

# --- moves
w("## Attaques\n")
pve_d, pvp_d = [], []
for mid, m in sorted(mv.items()):
    p = pxm.get(mid)
    if p:
        ours = (m["pve_power"] or 0, abs(m["pve_energy"] or 0), m["pve_duration_ms"])
        theirs = (p[2] or 0, abs(p[3] or 0), p[4])
        if ours != theirs: pve_d.append(f"{mid} : {ours[0]}/{ours[1]}/{ours[2]} ms (Pokédex {theirs[0]}/{theirs[1]}/{theirs[2]} ms)")
    v = pvp.get("m", {}).get(mid)
    if v and m["pvp_power"] is not None:
        ours = (m["pvp_power"] or 0, abs(m["pvp_energy"] or 0), m["pvp_turns"] or 0)
        if ours != tuple(v): pvp_d.append(f"{mid} : {ours[0]}/{ours[1]}/{ours[2]} (PvPoke via Pokédex {v[0]}/{v[1]}/{v[2]})")
only_px_m = sorted(set(pxm) - set(mv)); only_us_m = sorted(set(mv) - set(pxm))
w(f"- pokedata : {len(mv)} attaques ({sum(1 for m in mv.values() if m['kind']=='fast')} immédiates), dont {sum(1 for m in mv.values() if m['pvp_power'] is not None)} avec des valeurs PvP. Pokédex : {len(pxm)}.")
w(f"- Seulement dans le Pokédex : {', '.join(only_px_m) or 'aucune'}.")
w(f"- Seulement dans pokedata : {', '.join(only_us_m) or 'aucune'}.")
w(f"- PvE (puissance/énergie/durée) : {len(pve_d)} écarts. PvP (puissance/énergie/tours) : {len(pvp_d)} écarts.\n")
for title, lst in (("Écarts PvE", pve_d), ("Écarts PvP", pvp_d)):
    if lst: w(f"**{title}** :\n"); w("\n".join(f"- {x}" for x in lst[:80])); w("")

# --- movesets
w("## Movesets\n")
same = 0; dn, de, ex = 0, 0, []
for f in both:
    p = px[f]
    if f in ours_m: continue
    o = ls.get(f, {})
    our_n = {m for m, s in o.items() if s == "normal"}; our_e = {m for m, s in o.items() if s in ("elite", "legacy")}
    pn = set(p.get("fm", [])) | set(p.get("cm", [])); pe = set(p.get("fe", [])) | set(p.get("ce", []))
    pe -= {p.get("shm"), p.get("pum")} - {None}
    if our_n == pn and our_e == pe: same += 1; continue
    if our_n != pn: dn += 1
    if our_e != pe: de += 1
    if len(ex) < 40:
        bits = []
        if pn - our_n: bits.append("normales en plus côté Pokédex : " + ", ".join(sorted(pn - our_n)))
        if our_n - pn: bits.append("normales en plus côté pokedata : " + ", ".join(sorted(our_n - pn)))
        if pe - our_e: bits.append("élite/legacy en plus côté Pokédex : " + ", ".join(sorted(pe - our_e)))
        if our_e - pe: bits.append("élite/legacy en plus côté pokedata : " + ", ".join(sorted(our_e - pe)))
        ex.append(f"{f} — " + " ; ".join(bits))
w(f"Sur {len(both) - len(set(both) & ours_m)} formes communes (hors Méga) : {same} movesets identiques ; {dn} avec un pool normal différent, {de} avec une liste élite/legacy différente. "
  "Le Pokédex mélange élite et legacy dans fe/ce ; pokedata les sépare (legacy = retirée du pool, attesté par Bulbapedia et le Pokémon GO Wiki). "
  "Frustration et Retour (Obscur/Purifié) ne sont pas dans 4a.\n")
w("\n".join(f"- {x}" for x in ex)); w("")

# --- legacy and discrepancies
w("## Élite et legacy\n")
lg = [x for x in det.get("legacy", [])]
w(f"{len(lg)} attaques classées legacy (les deux wikis disent « retirée »), dont {sum(1 for x in lg if x.endswith('absent-from-gm'))} absentes du GAME_MASTER actuel. "
  f"Exemples : {', '.join(lg[:25])}.\n")
D = det.get("discrepancies", {})
w("## Écarts notés (table discrepancy)\n")
w("| table : règle | nombre |\n|---|---|")
for k, n in sorted(D.get("by_table_rule", {}).items()): w(f"| {k} | {n} |")
w("")
items = D.get("items", [])
w("**Stats contredites par Bulbapedia** (valeur du GAME_MASTER gardée) :\n")
for d in items:
    if d["table"] == "go_pokemon":
        ch = json.loads(d["chosen"])
        w(f"- {json.loads(d['row'])[0]} : GM {ch[4]}/{ch[5]}/{ch[6]}, " + "; ".join(f"{x['source']} {x['value']['atk']}/{x['value']['def']}/{x['value']['sta']}" for x in d["dissent"]))
w("\n**Attaques : valeurs différentes ailleurs**. Côté go-gm, c'est la copie PokeMiners d'août : la différence est un rééquilibrage entre août et novembre. "
  "Côté Bulbapedia, ce sont des fiches d'attaques pas encore sorties (valeurs 0 ou 9000) ou une variante (Pistolet à O de Blastoise) :\n")
GMS = ["go_move_id", "valid_from", "valid_to", "type_id", "pve_power", "pve_energy", "pve_duration_ms", "pve_damage_window_start_ms",
       "pve_damage_window_end_ms", "pvp_power", "pvp_energy", "pvp_turns", "pvp_buffs"]
for d in items:
    if d["table"] == "go_move_stats":
        ch = dict(zip(GMS, json.loads(d["chosen"])))
        parts = []
        for x in d["dissent"]:
            lab = "PokeMiners (août)" if x["source"] == "go-gm" else x["source"]
            diff = [f"{k} {x['value'][k]} → {ch.get(k)}" for k in x["value"] if k in ch and k not in ("type_id",)
                    and (x["value"][k] if not isinstance(x["value"][k], float) else int(x["value"][k])) != ch.get(k)]
            parts.append(f"{lab} : " + ", ".join(diff))
        w(f"- {ch['go_move_id']} — " + " ; ".join(parts))
w("\n**Legacy non confirmé** (un seul wiki sur deux dit « retirée » ; laissé en élite, règle open) :\n")
for d in items:
    if d["rule"] == "open": w(f"- {', '.join(json.loads(d['row'])[:2])}")
w("\n**Movesets : attaque du GAME_MASTER absente des wikis** : " + str(sum(1 for d in items if d['table'] == 'go_learnset' and d['rule'] == 'game-data')) +
  " lignes (attaques ajoutées récemment, ou attaques provisoires Trempette/Lutte des Pokémon pas encore sortis).\n")
w("## Correspondance gabarits ↔ formes\n")
w(f"{det['mapping']['mapped']} gabarits reliés à une forme, {det['mapping']['megas']} Méga/Primo tirées des tempEvoOverrides, {det['mapping']['duplicate']} doublons ignorés. "
  f"Différences avec la table du Pokédex (build/go-templates.json) : {len(det['pokedex_map_diff'])}, presque toutes parce que pokedata préfère le gabarit à forme explicite (…_ALTERED, …_PLANT) au gabarit nu :\n")
w("\n".join(f"- {x}" for x in det["pokedex_map_diff"])); w("")
w("## Points laissés de côté (à trancher, rien de publié)\n")
w("- **Queulorior (235)** : le GAME_MASTER ne lui donne aucune attaque dans son gabarit ; ses attaques viennent de SMEARGLE_MOVES_SETTINGS (Gribouille). Le Pokédex les met toutes en « normales ». Les classer ainsi dans go_learnset serait une convention nouvelle : pas de ligne pour l'instant.")
w("- **Attaques liées à un changement de forme** (Kyurem Noir / Blanc, Necrozma Crinière / Ailes, Zacian / Zamazenta Couronnés, Dialga / Palkia Originels) : le GAME_MASTER les donne dans formChanges.moveReassignment, pas dans le gabarit de la forme. Le Pokédex les compte en normales ou en élite. Même chose : convention à valider, pas de ligne.")
w("- **Mewtwo Armure (150-armored)** et les formes femelles / Gigamax que le Pokédex couvre : pas de forme correspondante dans pokedata (Mewtwo Armure) ou pas de gabarit propre dans le GAME_MASTER (stats identiques à la forme de base). Mewtwo Armure relève des formes propres à GO (lot 4c).")
w("- **Attaques _PLUS** du Pokédex (LIQUIDATION_PLUS…) : absentes du GAME_MASTER du 30/11 ; elles ne sont pas reprises.")
w("")
print("\n".join(L))
