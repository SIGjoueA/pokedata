# Phase 5, lot 5c-2 : antres Dynamax d'Epee/Bouclier (Zone Sauvage, Ile Isolarmure, Couronneige) et Antres Dynamax de la Couronneige (Max Lair).
# Schema 1.6.0 inchange, aucune nouvelle table : raid_tier / raid_boss (lot 5c-1), kind 'max-raid'.
# Donnees du jeu (PKHeX, cache/pkhex-dump/nests_8.json) : espece, forme, rangs (etoiles min-max), version, Gigamax, capacites, IV parfaits, niveau Dynamax,
# numero de table d'antre (NestIndex). Les taux par etoile et les lieux ne sont PAS dans PKHeX : un taux n'est publie que si Serebii (page « Den N », N = NestIndex + 1)
# et Bulbapedia (« <Lieu>/Dens ») donnent la meme liste ; un lieu n'est publie que s'il figure chez les deux. Sinon valeur vide et ecart `open`.
import json, collections, pathlib, re
import importlib.util

_dl = importlib.util.spec_from_file_location("den_lib", ROOT / "scripts/phases/den_lib.py")
DL = importlib.util.module_from_spec(_dl); _dl.loader.exec_module(DL)

P5C2 = {"rows": collections.Counter(), "tables": collections.Counter(), "notes": [], "unmapped": [], "open": collections.Counter()}
_D5C2 = len(discreps)
NESTS = json.loads((DUMP / "nests_8.json").read_text("utf-8"))
d_nest = doc("pkhex", f"{PKXREV} · Encounters8Nest (Nest_SW, Nest_SH, DynAdv_SWSH, Crystal_SWSH)", PKXREV, file_sha(DUMP / "nests_8.json"))
LOC_IDS = {r[0] for r in out["location"][1]}
LOC_COMPACT = {re.sub(r"[^a-z0-9]", "", k): k for k in LOC_IDS}

def den_game(n): return "sw" if n <= 93 else "swisle" if n <= 157 else "swcrown"

def sp_dex(name):
    n = rl.nname(name)
    if n in SP_EN: return SP_EN[n]
    for pre in ("galarian", "alolan", "hisuian"):
        if n.startswith(pre) and n[len(pre):] in SP_EN: return SP_EN[n[len(pre):]]
    return None

# ----------------------------------------------------------------------------- Serebii and Bulbapedia pages
SER, DOC_S = {}, {}
for n in range(1, 198):
    t_, d_ = _rdoc(f"serebii:dens:{n}", "latin-1")
    if t_:
        SER[n] = DL.parse_serebii_den(t_); DOC_S[n] = d_
P5C2["serebii_pages"] = len(SER)
BLOCKS = []   # (area name, den letter, pool, {version: Counter((dex, star) -> pct)}, doc)
for k_ in sorted(MAN):
    if k_.startswith("bulbapedia:dens:") and k_.endswith("/Dens"):
        t_, d_ = _rdoc(k_)
        area = k_.split(":", 2)[2][:-5]
        for b in DL.parse_bulba_area(t_):
            sets = {}
            for ver, i in (("sword", 2), ("shield", 3)):
                c_ = collections.Counter()
                for r in b["rows"]:
                    if r[i]:
                        for st, pc in enumerate(r[4], 1):
                            if pc > 0: c_[(r[0], st)] += pc
                sets[ver] = c_
            BLOCKS.append((area, b["den"], b["pool"], sets, d_))
P5C2["bulbapedia_blocks"] = len(BLOCKS)

# Serebii lists a species once per entry (an entry per ability / IV variant) ; Bulbapedia merges them : both are compared as sums per (species, stars)
S_AGG, S_LIST = {}, collections.defaultdict(list)
for n in SER:
    for v in ("sword", "shield"):
        c_ = collections.Counter()
        for name, rates in SER[n][v]:
            dx = sp_dex(name)
            if dx is None: P5C2["unmapped"].append({"serebii_name": name, "den": n}); continue
            for st, pc in rates.items():
                if pc > 0: c_[(dx, st)] += pc; S_LIST[(n, v, dx, st)].append(pc)
        S_AGG[(n, v)] = c_
def _loc(name): return LOC_COMPACT.get(re.sub(r"[^a-z0-9]", "", name.lower().replace("\u2019", "").replace("'", "")))
LOCS_S = {n: {(_loc(slug), pool) for slug, nm, pool in SER[n]["locations"]} for n in SER}
def _score(n, sets):
    tot = eq = 0
    for v in ("sword", "shield"):
        ks = set(S_AGG[(n, v)]) | set(sets[v])
        tot += len(ks); eq += sum(1 for k in ks if S_AGG[(n, v)].get(k) == sets[v].get(k))
    return eq / tot if tot else 0.0
MATCH = collections.defaultdict(list)   # table -> [(area, den letter, pool, doc, sets)]
unmatched_b = []
for area, letter, pool, sets, d_ in BLOCKS:
    if not sets["sword"] and not sets["shield"]: continue
    cands = [n for n in SER if (_loc(area), pool) in LOCS_S[n]]
    sc = sorted(((_score(n, sets), n) for n in cands), reverse=True)
    pick = []
    if sc and sc[0][0] >= 0.5 and (len(sc) == 1 or sc[0][0] > sc[1][0]): pick = [sc[0][1]]
    elif sc and sc[0][0] >= 0.9: pick = [n for x, n in sc if x == sc[0][0]]       # identical tables in the same area
    if not pick:
        # area missing from Serebii's location list : content only, strict
        sc = sorted(((_score(n, sets), n) for n in SER), reverse=True)
        if sc[0][0] >= 0.8 and (sc[0][0] - sc[1][0] >= 0.3 or sc[0][0] == 1.0): pick = [n for x, n in sc if x == sc[0][0]][:3]
        if len(pick) > 1 and sc[0][0] < 1.0: pick = []
    for n in pick: MATCH[n].append((area, letter, pool, d_, sets))
    if not pick: unmatched_b.append((area, letter, pool, sc[:2]))
P5C2["bulbapedia_unmatched_blocks"] = len(unmatched_b)
P5C2["unmatched_examples"] = [(a, l, p, [(round(x, 2), n) for x, n in c]) for a, l, p, c in unmatched_b[:12]]
P5C2["tables_with_two_sources"] = len(MATCH)
P5C2["tables_total"] = len(SER)

# ----------------------------------------------------------------------------- locations and rates : only what both sources give
AGREED, R_OK, R_BAD = {}, {}, collections.defaultdict(list)
for n in SER:
    s_locs = {x for x in LOCS_S[n] if x[0]}
    ms = MATCH.get(n, [])
    b_locs = {(_loc(a), p) for a, l, p, d_, st in ms if _loc(a)}
    ag = b_locs & s_locs
    AGREED[n] = ag
    for v in ("sword", "shield"):
        if not ms: continue
        bs = ms[0][4][v]
        R_OK[(n, v)] = {k for k in set(S_AGG[(n, v)]) & set(bs) if S_AGG[(n, v)][k] == bs[k]}
        for k in (set(S_AGG[(n, v)]) | set(bs)) - R_OK[(n, v)]:
            R_BAD[n].append({"version": v, "species": k[0], "stars": k[1], "serebii": S_AGG[(n, v)].get(k), "bulbapedia": bs.get(k)})
    if ms and (s_locs ^ b_locs):
        alts = [{"source": "serebii", "document_id": DOC_S[n], "value": sorted(map(list, s_locs))},
                {"source": "bulbapedia", "document_id": ms[0][3], "value": sorted(map(list, b_locs))}]
        discreps.append(("raid_boss", row_key("den", str(n), "locations"), "location_id", canon(sorted(map(list, ag))), "majority", canon(alts),
                         "lieux d'une table (Serebii et Bulbapedia different) : seuls ceux retrouves dans les deux sources sont publies"))
        P5C2["open"]["locations-one-source"] += 1
    if not ms:
        discreps.append(("raid_boss", row_key("den", str(n), "locations"), "location_id", canon(None), "open",
                         canon([{"source": "serebii", "document_id": DOC_S[n], "value": sorted(map(list, s_locs))}]),
                         "table non retrouvee dans Bulbapedia : lieux et taux d'une seule source, non publies"))
        P5C2["open"]["table-one-source"] += 1
    elif R_BAD[n]:
        discreps.append(("raid_boss", row_key("den", str(n), "rates"), "rate_pct", canon(None), "open",
                         canon([{"source": "serebii+bulbapedia", "document_id": DOC_S[n], "value": R_BAD[n][:12]}]),
                         f"{len(R_BAD[n])} taux (espece, etoiles) differents entre Serebii et Bulbapedia : non publies"))
        P5C2["open"]["rates-differ"] += 1

# ----------------------------------------------------------------------------- PKHeX entries -> rows
rb_hdr, rb_rows = out["raid_boss"]
rt_hdr, rt_rows = out["raid_tier"]
next_id = max([r[0] for r in rb_rows] + [0]) + 1
VER = {"SW": "sword", "SH": "shield"}
DEN_TABLES = {"Nest_SW": "sword", "Nest_SH": "shield"}
pk_cmp = collections.Counter()
rows_by_key = {}
ENTRY_COUNT = collections.Counter()
R_SPLIT = collections.defaultdict(set)
for e in NESTS:
    if e["_table"] in DEN_TABLES:
        for st_ in range(int(e["MinRank"]) + 1, int(e["MaxRank"]) + 2): ENTRY_COUNT[(int(e["NestIndex"]) + 1, DEN_TABLES[e["_table"]], int(e["Species"]), st_)] += 1
for e in NESTS:
    if e["_table"] not in DEN_TABLES: continue
    ver, n = DEN_TABLES[e["_table"]], int(e["NestIndex"]) + 1
    if n not in SER:
        P5C2["unmapped"].append({"reason": "no Serebii page", "den": n}); continue
    game = den_game(n)
    sp, fi = int(e["Species"]), int(e.get("Form") or 0)
    fids = mforms(sp, fi, game) or mforms(sp, fi, "sw")
    if not fids:
        P5C2["unmapped"].append({"reason": "form", "species": sp, "form": fi, "den": n}); continue
    for star in range(int(e["MinRank"]) + 1, int(e["MaxRank"]) + 2):
        two = n in MATCH
        k_ = (sp, star)
        in_s, in_b = k_ in S_AGG[(n, ver)], two and k_ in MATCH[n][0][4][ver]
        if two and not in_s and not in_b:
            pk_cmp["star outside the rates (both sources): row dropped"] += 1; continue
        rate, conf = None, False
        if two and (n, ver) in R_OK and k_ in R_OK[(n, ver)]:
            lst = S_LIST[(n, ver, sp, star)]
            cnt = ENTRY_COUNT[(n, ver, sp, star)]
            if cnt == 1 or (len(lst) == cnt and len(set(lst)) == 1): rate, conf = float(lst[0] if cnt > 1 else S_AGG[(n, ver)][k_]), True
            else:
                pk_cmp["rate sum confirmed but split between entries unknown"] += 1
                R_SPLIT[n].add((ver, sp, star, S_AGG[(n, ver)][k_], tuple(S_LIST[(n, ver, sp, star)])))
        elif not in_s: pk_cmp["no rate for this star in Serebii"] += 1
        key = (n, sp, fi, star, rate, int(bool(e.get("CanGigantamax"))), e.get("Ability"), e.get("FlawlessIVCount"), e.get("DynamaxLevel"), e.get("Shiny"))
        rows_by_key.setdefault(key, {"vers": set(), "fid": fids[0], "game": game, "conf": conf, "table": set()})
        rows_by_key[key]["vers"].add(ver); rows_by_key[key]["table"].add(e["_table"])
for n in sorted(R_SPLIT):
    items = sorted(R_SPLIT[n])
    discreps.append(("raid_boss", row_key("den", str(n), "rate-split"), "rate_pct", canon(None), "open",
                     canon([{"source": "serebii+bulbapedia", "document_id": DOC_S[n],
                             "value": [{"version": v, "species": sp, "stars": st, "sum": sm, "parts": list(pt)} for v, sp, st, sm, pt in items[:12]]}]),
                     f"{len(items)} sommes de taux confirmees mais repartition entre entrees inconnue : rate_pct non publie"))
    P5C2["open"]["rate-split-unknown"] += 1
P5C2["pkhex_vs_sources"] = dict(pk_cmp)
P5C2["unmatched_blocks"] = unmatched_b
P5C2["notes"].append("Pokepedia n'a pas de pages d'antres Dynamax : seules Serebii et Bulbapedia votent pour les taux et les lieux.")
P5C2["notes"].append("Antres de distribution (EncounterStatic8ND / Dist_SW, Dist_SH) reportees.")

def _row(game, tier, fid, ver, loc, gmax, rate, shiny, moves, extra, obs):
    global next_id
    row = [next_id, game, tier, "max-raid", fid, ver, loc, None, gmax, rate, None, None, shiny, canon(moves) if moves else None, canon(extra)]
    next_id += 1
    rb_rows.append(row)
    p4_record("raid_boss", row_key(row[0]), row, "game-data", obs)
    P5C2["rows"][f"{game}/{tier}"] += 1

used_tiers = collections.Counter()
for key in sorted(rows_by_key, key=lambda k: (k[0], k[3], k[1], k[2], str(k[4]), str(k[9]))):
    n, sp, fi, star, rate, gmax, abil, flaw, dyn, shiny = key
    info = rows_by_key[key]
    vers = info["vers"]
    ver_id = None if vers == {"sword", "shield"} else next(iter(vers))
    ag = sorted(AGREED.get(n, set()))
    locs = sorted({a for a, p in ag})
    pool = sorted({p for a, p in ag})
    extra = {"den_table": n, "pkhex_table": sorted(info["table"]), "pool": pool[0] if len(pool) == 1 else None, "locations": locs or None,
             "ability": abil, "flawless_ivs": flaw, "dynamax_level": dyn, "stars": star}
    extra = {k_: v_ for k_, v_ in extra.items() if v_ is not None}
    obs = [("pkhex", d_nest, {"species": sp, "form": fi, "stars": star, "den_table": n, "versions": sorted(vers), "gigantamax": bool(gmax)}, True)]
    if info["conf"]:
        obs.append(("serebii", DOC_S[n], {"den": n, "stars": star, "species": sp, "rate_pct": rate}, True))
        obs.append(("bulbapedia", MATCH[n][0][3], {"area": MATCH[n][0][0], "stars": star, "species": sp, "rate_pct": rate}, True))
    _row(info["game"], str(star), info["fid"], ver_id, locs[0] if len(locs) == 1 else None, gmax, rate, 0 if shiny == "Never" else 1, None, extra, obs)
    used_tiers[(info["game"], str(star))] += 1

# Dynamax Adventures (Max Lair) and Crown Tundra crystals : game data only (no rate, no per-den location in PKHeX)
for tbl, tier, loc in (("DynAdv_SWSH", "lair", "max-lair"), ("Crystal_SWSH", "crystal", None)):
    for e in [x for x in NESTS if x["_table"] == tbl]:
        sp, fi = int(e["Species"]), int(e.get("Form") or 0)
        fids = mforms(sp, fi, "swcrown") or mforms(sp, fi, "sw")
        if not fids:
            P5C2["unmapped"].append({"reason": "form", "species": sp, "form": fi, "table": tbl}); continue
        moves = [m for m in (e.get("Moves") or []) if m]
        extra = {"pkhex_table": tbl, "index": e["_index"], "level": e.get("Level"), "ability": e.get("Ability"), "flawless_ivs": e.get("FlawlessIVCount"),
                 "dynamax_level": e.get("DynamaxLevel"), "gender": e.get("Gender"), "shiny": e.get("Shiny")}
        extra = {k_: v_ for k_, v_ in extra.items() if v_ is not None}
        _row("swcrown", tier, fids[0], None, loc if loc in LOC_IDS else None, int(bool(e.get("CanGigantamax"))), None, 0 if e.get("Shiny") == "Never" else 1, moves, extra,
             [("pkhex", d_nest, {"species": sp, "form": fi, "table": tbl, "index": e["_index"], "level": e.get("Level")}, True)])
        used_tiers[("swcrown", tier)] += 1

# raid_tier rows needed by the new bosses (rules unknown for these games: left empty, no claim)
have = {(r[0], r[1], r[2]) for r in rt_rows}
for (game, tier), cnt in sorted(used_tiers.items()):
    if (game, tier, "max-raid") in have: continue
    row = [game, tier, "max-raid", None, None, None, None, None]
    rt_rows.append(row)
    p4_record("raid_tier", row_key(game, tier, "max-raid"), row, "game-data", [("pkhex", d_nest, {"game": game, "tier": tier, "bosses": cnt}, True)])
    P5C2["tables"]["raid_tier"] += 1
out["raid_boss"] = (rb_hdr, rb_rows); out["raid_tier"] = (rt_hdr, rt_rows)
P5C2["raid_boss_total"] = len(rb_rows)
P5C2["rows"] = dict(P5C2["rows"]); P5C2["open"] = dict(P5C2["open"]); P5C2["tables"] = dict(P5C2["tables"])
P5C2["discrepancies_added"] = len(discreps) - _D5C2
P5C2["rate_confirmed_rows"] = sum(1 for r in rb_rows[930:] if r[9] is not None)
P5C2["unmapped"] = P5C2["unmapped"][:50]
json.dump(P5C2, open(ROOT / "reports/phase5c2-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5c2", json.dumps({k: v for k, v in P5C2.items() if k not in ("notes", "unmapped")}, ensure_ascii=False, default=list), len(P5C2["unmapped"]), len(P5C2["notes"]))
