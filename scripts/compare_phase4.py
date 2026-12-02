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
w("- **Attaques _PLUS** du Pokédex : voir le lot 4b ci-dessous (ce sont les attaques propres aux Méga-Évolutions, reprises sous leur identifiant du GAME_MASTER).")
w("")

# =============================================================================== lot 4b
B = det.get("lot4b")
if B:
    w("# Lot 4b : Obscur / Purifié, attaques de Méga, amitié, échanges, IV, chanceux, raids, table des types\n")
    w("Tout ce qui est dans le GAME_MASTER est pris tel quel (game-data). Le reste passe par la règle 2 sur 3 entre Bulbapedia, Serebii et le "
      "Pokémon GO Wiki (Poképédia n'a pas de page pour ces mécaniques) : une valeur n'est publiée que si deux sources au moins la donnent, "
      "et un wiki cité par deux de ses pages ne compte qu'une fois. Sinon : rien de publié, écart « open ».\n")
    n = lambda t: q(f"SELECT COUNT(*) c FROM {t}")[0]["c"]
    w("| table | lignes | détail |\n|---|---|---|")
    w(f"| go_learnset (Obscur / Purifié) | {B['shadow'].get('shadow-only', 0) + B['shadow'].get('purified-only', 0)} | {B['shadow'].get('shadow-only', 0)} Frustration (shadow-only), {B['shadow'].get('purified-only', 0)} Retour (purified-only) |")
    w(f"| go_move + go_move_stats (Méga) | {B['mega_moves'].get('added', 0)} | attaques chargées propres à une Méga, PvE seulement |")
    w(f"| go_friendship_level | {n('go_friendship_level')} | niveaux 0 à 5, GAME_MASTER |")
    for t, k in (("go_trade_cost", "trade_cost"), ("go_iv_floor", "iv_floor"), ("raid_tier", "raid_tier")):
        w(f"| {t} | {n(t)} | " + ", ".join(f"{v} {s_}" for s_, v in sorted(B.get(k, {}).items())) + " |")
    w(f"| go_setting (ajouts) | 3 | lucky.powerup_stardust_discount (GM), lucky.trade_chance_base (2 wikis), trade.remote (GM) |")
    GO_CHART_N = q("SELECT COUNT(*) FROM type_efficacy WHERE type_chart_id='go'")[0][0]
    w(f"| type_efficacy (table GO) | {GO_CHART_N} | couples ≠ 1 de la table « go », GAME_MASTER |")
    w("")
    w("## D'où viennent les attaques *_PLUS du Pokédex\n")
    w("Ce ne sont ni des variantes Obscures ni des attaques d'événement. Le GAME_MASTER a des gabarits `VM_MOVE_TEMP_EVOLUTION_MEGA[_X|_Y]_V<num>_POKEMON_<NOM>` : "
      "une attaque chargée réservée à la Méga-Évolution (verrouillée, énergie −100), dont le champ vfxName renvoie à l'attaque de base (liquidation, outrage…). "
      "Le Pokédex les a ajoutées à la main sous le nom `<BASE>_PLUS` (build/go-moves-patch.json, apply-v58.py, fix-v60-41.mjs). "
      "pokedata les reprend sous l'identifiant du GAME_MASTER (movementId), relie move_id à l'attaque de base par vfxName, et la forme Méga y renvoie par go_pokemon.extra.mega_move "
      "(aucune ligne de moveset pour les Méga, comme au lot 4a). Aucun gabarit COMBAT_ n'existe pour elles : pas de valeurs PvP.\n")
    pxp = {}
    for fid, g_ in px.items():
        for m_ in g_.get("cm", []) or []:
            if m_.endswith("_PLUS"): pxp[fid] = m_
    ours_p = {f: json.loads(r["extra"]).get("mega_move") for f, r in gp.items() if r["extra"] and "mega_move" in r["extra"]}
    w("| forme | GAME_MASTER (pokedata) | attaque de base (id) / puissance | Pokédex |\n|---|---|---|---|")
    for f in sorted(set(pxp) | set(ours_p), key=lambda f: (int(f.split("-")[0]), f)):
        m_ = ours_p.get(f); base = mv.get(m_, {}).get("move_id") if m_ else None
        pw = mv.get(m_, {}).get("pve_power") if m_ else None
        pxv = pxm.get(pxp.get(f), [None, None, None]) if f in pxp else None
        cmp_ = "" if not (pxv and m_) else (" (même puissance)" if pxv[2] == pw else f" (puissance Pokédex {pxv[2]}, GM {pw})")
        w(f"| {f} | {m_ or '—'} | {base or '—'}{f' / {pw}' if pw else ''} | {pxp.get(f, '—')}{cmp_} |")
    w(f"\nLe GAME_MASTER du {snap} en a {len(ours_p)}, le Pokédex {len(pxp)} : les quatre de plus (Dardargnan, Démolosse, Élecsprint, Étouraptor) sont arrivées après la photo du Pokédex.")
    gm_plus = ["AEROBLAST_PLUS", "AEROBLAST_PLUS_PLUS", "SACRED_FIRE_PLUS", "SACRED_FIRE_PLUS_PLUS"]
    w(f"Les seules attaques du GAME_MASTER nommées *_PLUS ({', '.join(gm_plus)}) sont autre chose : les shadowChargeMove / purifiedChargeMove de Lugia et Ho-Oh Obscurs Apex "
      f"(gabarits V0249_POKEMON_LUGIA_S, V0250_POKEMON_HO_OH_S). Ces formes « _S » ({len(B.get('apex', {}))} gabarits : {', '.join(sorted(B.get('apex', {})))}) n'ont pas de ligne dans `form` : "
      "elles relèvent des formes propres à GO (lot 4c), rien de publié.\n")
    # Frustration / Return vs Pokédex
    shm = {f: g_.get("shm") for f, g_ in px.items() if g_.get("shm")}
    ours_sh = {f for f, m in ls.items() if any(s_ == "shadow-only" for s_ in m.values())}
    only_px_sh = sorted(set(shm) - ours_sh, key=lambda f: (int(f.split("-")[0]), f))
    only_us_sh = sorted(ours_sh - set(shm), key=lambda f: (int(f.split("-")[0]), f))
    w("## Obscur et Purifié\n")
    w(f"Frustration / Retour : pokedata {len(ours_sh)} formes, Pokédex {len(shm)} formes (champs shm / pum). "
      f"Seulement dans le Pokédex : {len(only_px_sh)} — {', '.join(only_px_sh[:60])}{' …' if len(only_px_sh) > 60 else ''}. "
      f"Seulement dans pokedata : {len(only_us_sh)}{' — ' + ', '.join(only_us_sh[:40]) if only_us_sh else ''}.")
    w("Les formes du Pokédex en plus sont surtout des Méga (le Pokédex recopie le bloc de la forme de base) et des formes sans gabarit propre. "
      "La disponibilité Obscur / Purifié elle-même (go_release shadow / purified) vient au sous-lot 4b-2.\n")
    # type chart vs mainline Pokédex chart
    w("## Table des types GO\n")
    tc = {(r["attacking_type"], r["defending_type"]): r["factor"] for r in q("SELECT * FROM type_efficacy WHERE type_chart_id='go'")}
    try:
        core = json.loads((PX / "core.json").read_text("utf-8")).get("charts", {})
        ch6 = core.get("6", {})
        conv = {2: 1.6, 0.5: 0.625, 0: 0.390625}
        dif = [f"{a}→{d} : GO {f_}, jeux principaux {ch6.get(a, {}).get(d, 1)}" for (a, d), f_ in tc.items() if conv.get(ch6.get(a, {}).get(d, 1), 1) != f_]
        dif += [f"{a}→{d} : absent de GO, jeux principaux {v}" for a, dd in ch6.items() for d, v in dd.items() if (a, d) not in tc and v != 1]
        w(f"{len(tc)} couples ≠ 1. Le Pokédex n'a pas de table GO (core.json : tables 1, 2 et 6 des jeux principaux). En convertissant sa table 6 (×2 → 1,6 ; ×0,5 → 0,625 ; ×0 → 0,390625), "
          f"{len(dif) or 'aucun'} écart{'s' if len(dif) > 1 else ''}{' : ' + '; '.join(dif[:20]) if dif else ' : les deux concordent'}.")
    except Exception as e:
        w(f"{len(tc)} couples ≠ 1 (comparaison avec le Pokédex impossible : {e}).")
    w("Les tables des jeux principaux (type_chart 1/2/6) ne sont pas encore remplies : elles viendront avec un lot dédié.\n")
    w("## Échanges, IV, raids : ce qui est publié\n")
    w("- **Amitié** : seuils de 0 / 1 / 7 / 30 / 90 points (niveau 5 « Ami pour toujours » : 90 aussi dans le GAME_MASTER), bonus d'attaque 1 → 1,12, remise d'échange 0 / 0 / 20 % / 92 % / 96 % / 96 %, tout du GAME_MASTER.")
    w("- **Coûts d'échange** : niveaux 1 à 4, les trois wikis concordent (unanimous). Niveau 0 : les échanges spéciaux et les nouveaux Pokémon sont impossibles (GAME_MASTER, unlockedTrading) ; "
      "l'échange ordinaire à 100 Poussières vient de Bulbapedia + Pokémon GO Wiki. Niveau 5 : Bulbapedia, plus la remise du GAME_MASTER identique au niveau 4 (majority, avec une note).")
    w("- **IV minimum** : sauvage 0 (4 et niveau 6–35 par météo, GAME_MASTER), œuf / raid / études 10, raid Obscur et Giovanni 6, Rocket 0 (4 par météo, niveau 8 / 13), échanges 1 / 2 / 3 / 5 selon l'amitié, échange chanceux 12, purification +2 et niveau 25.")
    w("- **Raids** : PV du boss et durée pour 13 paliers (1, 3, 5, Méga, Méga légendaire, Primo, Ultra-Chimère, Élite, Super Méga ×2, Obscur 1 / 3 / 5). "
      "Le palier Jour de Communauté n'est que chez Bulbapedia : pas publié. Les anciens paliers 2 et 4 ne sont pas repris.\n")
    w("## Écarts du lot 4b\n")
    w("| table : règle | nombre |\n|---|---|")
    for k, v in sorted(B.get("discrepancies", {}).items()): w(f"| {k} | {v} |")
    w("")
    for d in det.get("lot4b_discrepancies", []):
        vals = "; ".join(f"{x['source']} {json.dumps(x['value'], ensure_ascii=False)}" for x in d["dissent"])
        if d["table"] == "raid_tier" and d["column"] == "boss_cpm": continue
        w(f"- **{d['table']}** {', '.join(str(x) for x in json.loads(d['row']))} ({d['rule']}{', ' + d['column'] if d['column'] != '*' else ''}) : {vals}" + (f" — {d['note']}" if d.get("note") else ""))
    ncpm = sum(1 for d in det.get("lot4b_discrepancies", []) if d["table"] == "raid_tier" and d["column"] == "boss_cpm")
    w(f"- **raid_tier, multiplicateur du boss** ({ncpm} paliers) : seul Bulbapedia donne ce multiplicateur (le Pokémon GO Wiki ne donne que les PV, Serebii rien). Colonne laissée vide, écart open.\n")
    w("## Points laissés de côté au lot 4b\n")
    w("- **IV minimum contestés** : combats Dynamax (Pokémon GO Wiki 10, Bulbapedia ne liste aucun plancher), Super Méga-Raids (11 contre aucun), récompenses de Ligue de combat (10 contre aucun), échange entre simples amis (Bulbapedia seul). Rien de publié ; un troisième avis réglerait la question.")
    w("- **Chance d'obtenir un chanceux selon l'âge du Pokémon** : Bulbapedia 5 / 10 / 25 / 75 %, Pokémon GO Wiki 5 / 10 / 15 / 20 %. Seuls les 5 % de la première année sont publiés.")
    w("- **Échange chanceux** : Serebii dit 10/10/10, Bulbapedia et le Pokémon GO Wiki 12/12/12 : 12 retenu (majority).")
    w("- **Échangeable / transférable et legacy** : déjà publiés au lot 4a (GAME_MASTER ; legacy confirmé par Bulbapedia ET le Pokémon GO Wiki).")
    w("")

# =============================================================================== lot 4b-2
B2 = det.get("lot4b2")
if B2:
    w("# Lot 4b-2 : sorties GO, chromatiques, Obscur et Purifié\n")
    w("Le GAME_MASTER a des gabarits pour des espèces pas encore sorties (Phione, Arceus…) : il ne décide pas du `release_status`. "
      "Une forme n'est publiée que si deux sources au moins (Bulbapedia, Pokémon GO Wiki, Poképédia ; Serebii vote la présence) "
      "s'accordent sur « sorti » ou « pas sorti ». Une date n'est inscrite que si deux sources donnent le même jour ; sinon `released_on` reste vide et l'écart est ouvert.\n")
    n = lambda t: q(f"SELECT COUNT(*) c FROM {t}")[0]["c"]
    w(f"`go_release` : {n('go_release')} lignes.\n")
    w("| variante | lignes | dont datées | sorties sans date | pas encore sorties |\n|---|---|---|---|---|")
    vars_ = sorted(set(B2.get("rows", {})) | set(B2.get("dated", {})) | set(B2.get("not_released", {})))
    for v in vars_:
        w(f"| {v} | {B2.get('rows', {}).get(v, 0)} | {B2.get('dated', {}).get(v, 0)} | {B2.get('undated', {}).get(v, 0)} | {B2.get('not_released', {}).get(v, 0)} |")
    w("")
    # shiny vs Pokédex sh field (presence, not date — the Pokédex has methods, not dates)
    ours_sh = {r["form_id"] for r in q("SELECT form_id FROM go_release WHERE variant='shiny' AND release_status='released'")}
    px_sh = {f for f, g_ in px.items() if g_.get("sh")}
    only_px = sorted(px_sh - ours_sh, key=lambda f: (int(f.split("-")[0]), f))
    only_us = sorted(ours_sh - px_sh, key=lambda f: (int(f.split("-")[0]), f))
    w("## Chromatiques face au Pokédex\n")
    w(f"Formes chromatiques sorties : pokedata {len(ours_sh)}, Pokédex (champ `sh`, méthodes d'obtention) {len(px_sh)}. "
      f"Communes : {len(ours_sh & px_sh)}.")
    w(f"Seulement dans le Pokédex ({len(only_px)}) : " + (", ".join(only_px[:80]) + (" …" if len(only_px) > 80 else "") if only_px else "aucune") + ".")
    w(f"Seulement dans pokedata ({len(only_us)}) : " + (", ".join(only_us[:80]) + (" …" if len(only_us) > 80 else "") if only_us else "aucune") + ".")
    w("Le Pokédex recopie souvent le bloc chromatique sur des Méga, Gigamax ou formes de sexe sans gabarit propre. "
      "pokedata ne date un chromatique que si deux wikis donnent le même jour ("
      + str(B2.get("dated", {}).get("shiny", 0)) + " dates retenues, "
      + str(B2.get("undated", {}).get("shiny", 0)) + " sortis sans date).\n")
    # shadow vs shadow.json
    ours_sd = {r["form_id"]: r["released_on"] for r in q("SELECT form_id, released_on FROM go_release WHERE variant='shadow' AND release_status='released'")}
    try:
        shx = json.loads((PX / "shadow.json").read_text("utf-8")).get("s", {})
    except Exception:
        shx = {}
    both = sorted(set(ours_sd) & set(shx), key=lambda f: (int(str(f).split("-")[0]), str(f)))
    dd = [f"{f} : {ours_sd[f]} (Pokédex {shx[f].get('d') if isinstance(shx[f], dict) else shx[f]})"
          for f in both if isinstance(shx.get(f), dict) and ours_sd[f] and shx[f].get("d") and ours_sd[f] != shx[f]["d"]]
    w("## Obscur face au Pokédex\n")
    w(f"Formes Obscures sorties : pokedata {len(ours_sd)}, Pokédex (shadow.json, {len(shx)} formes, deux sources déjà exigées). "
      f"Communes : {len(both)}. Dates différentes sur les formes communes : {len(dd)}.")
    if dd:
        w("\n".join(f"- {x}" for x in dd[:30]) + ("\n- …" if len(dd) > 30 else ""))
    only_px_s = sorted(set(shx) - set(ours_sd), key=lambda f: (int(str(f).split("-")[0]), str(f)))
    only_us_s = sorted(set(ours_sd) - set(shx), key=lambda f: (int(str(f).split("-")[0]), str(f)))
    w(f"Seulement dans le Pokédex ({len(only_px_s)}) : " + (", ".join(map(str, only_px_s[:40])) + (" …" if len(only_px_s) > 40 else "") if only_px_s else "aucune") + ".")
    w(f"Seulement dans pokedata ({len(only_us_s)}) : " + (", ".join(only_us_s[:40]) + (" …" if len(only_us_s) > 40 else "") if only_us_s else "aucune") + ".\n")
    w("## Écarts du lot 4b-2\n")
    w("| table : règle | nombre |\n|---|---|")
    for k, v in sorted(B2.get("discrepancies", {}).items()): w(f"| {k} | {v} |")
    w("")
    w(f"- **Dates non retenues** ({B2.get('open', {}).get('released_on', 0)}) : deux sources ou plus disent que la forme est sortie, mais pas le même jour. "
      "`released_on` reste vide, `release_status` = released. Beaucoup d'écarts d'un jour (31 janvier / 1er février).")
    w("- **Dynamax / Gigamax** : pas dans ce sous-lot (les variantes existent dans le schéma, les pages sont identifiées).")
    w("- **Costumes et formes d'événements** : lot 4c, sauf les rares formes déjà dans `form` (ex. 25-rock-star) si deux sources les datent.")
    w("- **Phione, Manaphy, Arceus, formes Zen de Darumacho, Meloetta Danse**, encore listés « non sortis » par les wikis alors que le GAME_MASTER a un gabarit : `not-released` quand deux wikis le disent, rien de publié sinon.")
    w("")

# =============================================================================== lot 4c
C4 = det.get("lot4c")
if C4:
    w("# Lot 4c : costumes et formes d'événement GO\n")
    w("114 formes ajoutées dans `form` (`introduced_game_id='go'`, aucune ligne `form_game`) : "
      "111 costumes (`category='go-costume'`), plus `249-apex`, `250-apex` et `150-armored` (`category='event'`). "
      "Une date de sortie ou un chromatique n'est inscrit que si deux wikis donnent le même jour ; un nom, seulement si deux wikis donnent le même texte. "
      "Les costumes du Pokédex sans gabarit dans le GAME_MASTER actuel ne deviennent pas des lignes : ils vont en discrepancy.\n")
    w("## Ce qui est chargé\n")
    w("| table | lignes |\n|---|---|")
    w(f"| form (go-costume / event) | {C4.get('form',{}).get('go-costume',0)} / {C4.get('form',{}).get('event',0)} |")
    w(f"| go_pokemon (ces formes) | {sum(C4.get('go_pokemon',{}).values())} |")
    w(f"| go_costume | {C4.get('go_costume',{}).get('rows',0)} (first_seen {C4.get('go_costume',{}).get('first_seen',0)}, shiny=1 {C4.get('go_costume',{}).get('shiny_1',0)}) |")
    w(f"| go_learnset (ces formes) | {sum(v for k,v in C4.get('learnset',{}).items() if not str(k).startswith('shadow') and not str(k).startswith('purified'))} normales/élite + 4 attaques Apex « + » |")
    w("")
    w("| variante | lignes | dont datées | sorties sans date |\n|---|---|---|---|")
    for k in sorted(set(C4.get("rows",{})) | set(C4.get("dated",{})) | set(C4.get("undated",{}))):
        w(f"| {k} | {C4.get('rows',{}).get(k,0)} | {C4.get('dated',{}).get(k,0)} | {C4.get('undated',{}).get(k,0)} |")
    w("")
    lk = C4.get("links", {})
    w("## Identifiants et liaison aux wikis\n")
    w(f"Sur 111 gabarits costumes, {lk.get('linked',0)} sont rattachés à un code Bulbapedia "
      f"(exact {lk.get('rules',{}).get('exact',0)}, préfixe {lk.get('rules',{}).get('prefix',0)}, "
      f"année {lk.get('rules',{}).get('year',0)}, année+libellé {lk.get('rules',{}).get('year-label',0)}). "
      "Les autres prennent un id dérivé du suffixe GAME_MASTER. L'id du Pokédex est repris quand il correspond.")
    w(f"Noms anglais publiés (deux wikis d'accord) : {C4.get('names',{}).get('en:published',0)} ; "
      f"désaccord de libellé : {C4.get('names',{}).get('en:disagree',0)} ; "
      f"une seule source : {C4.get('names',{}).get('one-source',0)} ; "
      f"sans liaison wiki : {C4.get('names',{}).get('no-link',0)}. "
      "Le français de Poképédia n'a pas de second avis : non publié.\n")
    try:
        pxc = json.loads((PX / "costumes.json").read_text("utf-8"))
        px_ids = {c["id"] for lst in pxc.get("s", {}).values() for c in lst}
    except Exception:
        pxc, px_ids = {}, set()
    ours = {r["id"] for r in q("SELECT id FROM form WHERE category='go-costume'")}
    only_px = sorted(px_ids - ours, key=lambda f: (int(f.split("-")[0]), f))
    only_us = sorted(ours - px_ids, key=lambda f: (int(f.split("-")[0]), f))
    w("## Face au Pokédex (`costumes.json`)\n")
    w(f"Costumes : pokedata {len(ours)}, Pokédex {len(px_ids)} (v={pxc.get('v') if px_ids else '?'}). Communs : {len(ours & px_ids)}.")
    w(f"Seulement dans le Pokédex ({len(only_px)}) : ces entrées n'ont pas de gabarit dans le GAME_MASTER actuel et sont consignées en discrepancy "
      f"({C4.get('pokedex_without_template',{}).get('in_bulbapedia',0)} encore listées par Bulbapedia, "
      f"{C4.get('pokedex_without_template',{}).get('pokedex_only',0)} seulement dans le Pokédex). "
      + (", ".join(only_px[:40]) + (" …" if len(only_px) > 40 else "") if only_px else "aucune") + ".")
    w(f"Seulement dans pokedata ({len(only_us)}) : gabarits récents (surtout 2024–2026) encore absents de `costumes.json`. "
      + (", ".join(only_us[:40]) + (" …" if len(only_us) > 40 else "") if only_us else "aucune") + ".")
    w(f"Chromatiques du Pokédex (`sh=1`) non retenus faute de deux sources : {C4.get('pokedex_shiny',{}).get('unconfirmed',0)} "
      f"(consignés en discrepancy sur `go_costume.shiny`).\n")
    w("## Apex et Mewtwo armuré\n")
    w("- `249-apex` / `250-apex` : mêmes stats que la forme de base, purification 5 000 / 5, `AEROBLAST_PLUS` / `SACRED_FIRE_PLUS` (shadow-only) et versions `PLUS_PLUS` (purified-only). "
      "Sortie Obscure retenue au **2022-02-26** (Pokémon GO Wiki et Poképédia). Bulbapedia date Lugia Apex au 2022-03-26 (fin de quête) : écart consigné, date non suivie.")
    w("- `150-armored` : stats propres (Atk 182, Def 278, Sta 214), sortie normale le 2019-07-10.")
    w("- Pas d'attaques shadow-only / purified-only sur les costumes (seulement les deux Apex).\n")
    w("## Écarts du lot 4c\n")
    w("| table : règle | nombre |\n|---|---|")
    for k, v in sorted(C4.get("discrepancies", {}).items()): w(f"| {k} | {v} |")
    w("")
    w("- **Évolutions GO des costumes** : 17 gabarits ont une branche d'évolution dans le GAME_MASTER ; reportées (voir `docs/plan.md`).")
    w("- **Autres gabarits `_S`** (Raikou, Entei, Suicune, Latias, Latios), motifs Spinda, Minior météore générique et Gimmighoul pièce : hors de ce lot.")
    w("")
print("\n".join(L))
