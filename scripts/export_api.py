"""Export the static API (site/api/v1/**) from build/pokedata.sqlite.

Only verified data is exported (status game-data, unanimous, majority, manual; single-source is exported
and flagged). Data files carry no version or timestamp: only api/v1/index.json does, so a weekly update
only changes the files whose data really changed.
"""
import collections, json, math, os, re, shutil, sqlite3, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, ROOT

SITE = ROOT / "site"
API = SITE / "api" / "v1"
REPO = os.environ.get("GITHUB_REPOSITORY", "SIGjoueA/pokedata")
PAGES = f"https://{REPO.split('/')[0].lower()}.github.io/{REPO.split('/')[1]}"
OK = {"game-data", "unanimous", "majority", "manual", "single-source"}
LANGS = ["ja", "en", "fr", "de", "it", "es", "es-419", "ko", "zh-Hans", "zh-Hant"]


def write(rel, obj):
    p = API / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")), "utf-8")


def fold(s):
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def main():
    db = sqlite3.connect(BUILD / "pokedata.sqlite")
    db.row_factory = sqlite3.Row
    q = lambda sql, *a: db.execute(sql, a).fetchall()
    if API.exists():
        shutil.rmtree(API)
    meta = {r["key"]: r["value"] for r in q("SELECT * FROM meta")}

    ver = collections.defaultdict(dict)
    for r in q("SELECT table_name, row_key, column_name, status FROM verification"):
        ver[(r["table_name"], r["row_key"])][r["column_name"]] = r["status"]
    def status(table, rk, col="*"):
        return ver.get((table, rk), {}).get(col)
    def okv(table, rk, col="*"):
        return status(table, rk, col) in OK
    rk = lambda *parts: json.dumps(list(parts), ensure_ascii=False, separators=(",", ":"))

    names = collections.defaultdict(dict)
    for r in q("SELECT entity_type, entity_id, language_id, text FROM translation WHERE field='name' AND game_id IS NULL AND version_id IS NULL"):
        if okv("translation", rk(r["entity_type"], r["entity_id"], "name", r["language_id"], None, None), "text"):
            names[(r["entity_type"], r["entity_id"])][r["language_id"]] = r["text"]
    texts = collections.defaultdict(lambda: collections.defaultdict(dict))   # (entity, id) -> field -> lang -> text
    for r in q("SELECT entity_type, entity_id, field, language_id, text FROM translation WHERE field<>'name' AND game_id IS NULL AND version_id IS NULL"):
        if okv("translation", rk(r["entity_type"], r["entity_id"], r["field"], r["language_id"], None, None), "text"):
            texts[(r["entity_type"], r["entity_id"])][r["field"]][r["language_id"]] = r["text"]
    aliases = collections.defaultdict(dict)
    for r in q("SELECT * FROM external_id"):
        aliases[(r["entity_type"], r["entity_id"])][r["system"]] = r["value"]
    games = [dict(r) for r in q("SELECT * FROM game ORDER BY sort_order")]
    game_order = [g["id"] for g in games]
    versions = collections.defaultdict(list)
    version_order = []
    for r in q("SELECT * FROM version ORDER BY sort_order"):
        versions[r["game_id"]].append({"id": r["id"], "pokeapi_id": r["pokeapi_id"]})
        version_order.append(r["id"])
    held_items = collections.defaultdict(lambda: collections.defaultdict(list))
    n_held = 0
    for r in q("SELECT form_id, version_id, item_id, rarity_pct FROM form_held_item ORDER BY form_id, version_id, item_id"):
        if okv("form_held_item", rk(r["form_id"], r["version_id"], r["item_id"]), "rarity_pct"):
            held_items[r["form_id"]][r["version_id"]].append({"item_id": r["item_id"], "rarity_pct": r["rarity_pct"]})
            n_held += 1
    glang = collections.defaultdict(list)
    for r in q("SELECT * FROM game_language"):
        glang[r["game_id"]].append({"language": r["language_id"], "since": r["since_date"], "since_version": r["since_game_version"]})

    abil = collections.defaultdict(dict)
    for r in q("SELECT * FROM form_ability"):
        if okv("form_ability", rk(r["form_id"], r["game_id"])):
            abil[(r["form_id"], r["game_id"])][r["slot"]] = r["ability_id"]
    # « obtainable » (schema 1.12.0, lot 8a): form_game = present in the game's data; obtaining is read in availability.
    # True when the form has a verified status other than 'unobtainable' in a version of the game, False otherwise; absent
    # when availability does not cover the game at all (frlgsw). Same rule as the SQLite view v_form_game_obtainable.
    _vgame = {r["id"]: r["game_id"] for r in q("SELECT id, game_id FROM version")}
    obt_cov, obt_yes = set(), set()
    for r in q("SELECT form_id, version_id, status FROM availability"):
        if okv("availability", rk(r["form_id"], r["version_id"], r["status"])):
            obt_cov.add(_vgame[r["version_id"]])
            if r["status"] != "unobtainable": obt_yes.add((r["form_id"], _vgame[r["version_id"]]))
    fgame = collections.defaultdict(dict)
    for r in q("SELECT * FROM form_game"):
        key = rk(r["form_id"], r["game_id"])
        if not (okv("form_game", key, "types") and okv("form_game", key, "stats")):
            continue
        e = {"types": [t for t in (r["type1_id"], r["type2_id"]) if t],
             "stats": {"hp": r["hp"], "atk": r["atk"], "def": r["def"], "spa": r["spa"], "spd": r["spd"], "spe": r["spe"]},
             "height_dm": r["height_dm"], "weight_hg": r["weight_hg"], "base_exp": r["base_exp"], "catch_rate": r["catch_rate"],
             "base_friendship": r["base_friendship"]}
        if r["ev_hp"] is not None:
            e["ev_yield"] = {"hp": r["ev_hp"], "atk": r["ev_atk"], "def": r["ev_def"], "spa": r["ev_spa"], "spd": r["ev_spd"], "spe": r["ev_spe"]}
        if (r["form_id"], r["game_id"]) in abil:
            e["abilities"] = abil[(r["form_id"], r["game_id"])]
        if r["extra"]:
            e["note"] = json.loads(r["extra"])
        if r["game_id"] in obt_cov:
            e["obtainable"] = (r["form_id"], r["game_id"]) in obt_yes
        fgame[r["form_id"]][r["game_id"]] = {k: v for k, v in e.items() if v is not None}

    disc = collections.defaultdict(list)
    enc_disc = {}
    ls_disc = collections.defaultdict(dict)   # movesets (verified per set): form -> game -> method -> sources that differ
    for r in q("SELECT * FROM discrepancy"):
        if r["table_name"] == "encounter":   # encounters (verified per set): (area, version, method) -> sources that differ
            enc_disc[r["row_key"]] = [{"source": a["source"], "missing": a["missing"], "extra": a["extra"]} for a in json.loads(r["alternatives"])]
            continue
        if r["table_name"] == "learnset":
            f_, g_, m_ = json.loads(r["row_key"])
            ls_disc[f_].setdefault(g_, {})[m_] = [{"source": a["source"], "missing": a["missing"], "extra": a["extra"]}
                                                  for a in json.loads(r["alternatives"])]
            continue
        def _jv(v):
            if not v: return None
            try: return json.loads(v)
            except (TypeError, ValueError): return v
        disc[r["row_key"]].append({"table": r["table_name"], "column": r["column_name"], "chosen": _jv(r["chosen_value"]),
                                   "rule": r["rule"], "others": [{"source": a["source"], "value": a.get("value")} for a in _jv(r["alternatives"]) or []]})

    forms_by_sp = collections.defaultdict(list)
    form_objs = {}
    for r in q("SELECT * FROM form ORDER BY species_id, sort_order, id"):
        if not okv("form", rk(r["id"])):
            continue
        gd = dict(sorted(fgame.get(r["id"], {}).items(), key=lambda kv: game_order.index(kv[0])))
        fdisc = [d for k, v in disc.items() if k.startswith(f'["{r["id"]}",') or k == rk(r["id"]) for d in v]
        o = {"id": r["id"], "species": r["species_id"], "slug": r["slug"], "category": r["category"], "is_default": bool(r["is_default"]),
             "is_battle_only": bool(r["is_battle_only"]), "base_form": r["base_form_id"], "introduced_in": r["introduced_game_id"],
             "aliases": {k: v for k, v in aliases[("form", r["id"])].items()}, "games": gd,
             "verification": status("form", rk(r["id"]))}
        fn = texts[("form", r["id"])].get("form_name")
        if fn:
            o["form_names"] = fn
        if held_items.get(r["id"]):
            o["held_items"] = dict(sorted(held_items[r["id"]].items(), key=lambda kv: version_order.index(kv[0])))
        if fdisc:
            o["discrepancies"] = fdisc
        form_objs[r["id"]] = o
        forms_by_sp[r["species_id"]].append(o)

    eggs = collections.defaultdict(list)
    for r in q("SELECT * FROM species_egg_group"):
        eggs[r["species_id"]].append(r["egg_group_id"])
    dexnum = collections.defaultdict(dict)
    for r in q("SELECT e.*, p.sort_order FROM pokedex_entry e JOIN pokedex p ON p.id=e.pokedex_id ORDER BY p.sort_order"):
        if okv("pokedex_entry", rk(r["pokedex_id"], r["species_id"]), "number"):
            dexnum[r["species_id"]][r["pokedex_id"]] = r["number"]
    index = []
    search = collections.defaultdict(list)
    flags = ["is_baby", "is_legendary", "is_mythical", "is_ultra_beast", "is_paradox", "has_gender_differences"]
    for s in q("SELECT * FROM species ORDER BY id"):
        sid = s["id"]
        key = rk(sid)
        nm = names[("species", str(sid))]
        fl = {f: (bool(s[f]) if okv("species", key, f) else None) for f in flags}
        forms = forms_by_sp[sid]
        default = next((f for f in forms if f["is_default"]), None)
        latest = None
        if default and default["games"]:
            lg = list(default["games"])[-1]
            latest = {"game": lg, "types": default["games"][lg]["types"]}
        obj = {"id": sid, "slug": s["slug"], "generation": s["generation_id"], "names": nm,
               "growth_rate": s["growth_rate_id"] if okv("species", key, "growth_rate_id") else None,
               "gender_rate": s["gender_rate"] if okv("species", key, "gender_rate") else None,
               "hatch_cycles": s["hatch_cycles"] if okv("species", key, "hatch_cycles") else None,
               "egg_groups": sorted(eggs[sid]), **fl, "forms": forms,
               "genus": texts[("species", str(sid))].get("genus", {}),
               "evolution_chain": s["evolution_chain_id"] if okv("species", key, "evolution_chain_id") else None,
               "pokedex_numbers": dexnum.get(sid, {}),
               "aliases": aliases[("species", str(sid))]}
        sdisc = disc.get(key)
        if sdisc:
            obj["discrepancies"] = sdisc
        write(f"pokemon/{sid}.json", obj)
        index.append({"id": sid, "slug": s["slug"], "generation": s["generation_id"], "names": nm,
                      "forms": [f["id"] for f in forms], "latest": latest})
        for l, n in nm.items():
            search[l].append([fold(n), n, sid])
    write("pokemon/index.json", index)
    for fid, o in form_objs.items():
        write(f"form/{fid}.json", o)
    for l, lst in search.items():
        write(f"search/{l}.json", sorted(lst))

    # abilities
    holders = collections.defaultdict(lambda: collections.defaultdict(list))
    for (fid, gid), slots in abil.items():
        for slot, a in slots.items():
            holders[a][gid].append([fid, slot])
    alist = []
    for a in q("SELECT * FROM ability ORDER BY id"):
        if not okv("ability", rk(a["id"])):
            continue
        nm = names[("ability", str(a["id"]))]
        h = {g: sorted(v) for g, v in sorted(holders[a["id"]].items(), key=lambda kv: game_order.index(kv[0]))}
        af = texts[("ability", str(a["id"]))].get("flavor", {})
        write(f"ability/{a['id']}.json", {"id": a["id"], "slug": a["slug"], "generation": a["generation_id"], "names": nm,
                                          **({"flavor": af} if af else {}),
                                          "aliases": aliases[("ability", str(a["id"]))], "holders": h})
        alist.append({"id": a["id"], "slug": a["slug"], "names": nm})
    write("ability/index.json", alist)

    # evolutions (one file per evolution chain) and the items they use
    item_names = {r["id"]: {"slug": r["slug"], "names": names[("item", str(r["id"]))]} for r in q("SELECT * FROM item")}
    methods = collections.defaultdict(lambda: collections.defaultdict(list))
    em_cols = ["variant", "trigger", "min_level", "item_id", "held_item_id", "known_move_id", "known_move_type_id", "location_id",
               "time_of_day", "gender", "min_friendship", "min_affection"]
    for r in q("SELECT * FROM evolution_method ORDER BY evolution_id, game_id, variant"):
        if not okv("evolution_method", rk(r["evolution_id"], r["game_id"], r["variant"])):
            continue
        m = {c: r[c] for c in em_cols if r[c] is not None}
        if r["conditions"]:
            m["conditions"] = json.loads(r["conditions"])
        methods[r["evolution_id"]][r["game_id"]].append(m)
    sp_chain = {r["id"]: r["evolution_chain_id"] for r in q("SELECT id, evolution_chain_id FROM species")}
    chains = collections.defaultdict(list)
    for r in q("SELECT * FROM evolution ORDER BY id"):
        if not okv("evolution", rk(r["id"])):
            continue
        cid = sp_chain.get(form_objs[r["from_form_id"]]["species"]) if r["from_form_id"] in form_objs else None
        chains[cid].append({"id": r["id"], "from": r["from_form_id"], "to": r["to_form_id"],
                            "methods": dict(sorted(methods[r["id"]].items(), key=lambda kv: game_order.index(kv[0])))})
    chain_species = collections.defaultdict(list)
    for sid_, cid in sp_chain.items():
        chain_species[cid].append(sid_)
    clist = []
    for c in q("SELECT * FROM evolution_chain ORDER BY id"):
        if not okv("evolution_chain", rk(c["id"])):
            continue
        used = sorted({m[k] for e in chains[c["id"]] for ms in e["methods"].values() for m in ms for k in ("item_id", "held_item_id") if k in m})
        write(f"evolution/{c['id']}.json", {"id": c["id"], "species": sorted(chain_species[c["id"]]), "evolutions": chains[c["id"]],
                                            "items": {str(i): item_names[i] for i in used if i in item_names}})
        clist.append({"id": c["id"], "species": sorted(chain_species[c["id"]])})
    write("evolution/index.json", clist)
    item_games = collections.defaultdict(dict)
    for r in q("SELECT * FROM item_game"):
        key = rk(r["item_id"], r["game_id"])
        if not okv("item_game", key):
            continue
        e = {"price": r["price"] if (r["price"] is not None and okv("item_game", key, "price")) else None}
        if r["game_index"] is not None:
            e["game_index"] = r["game_index"]
        if r["extra"]:
            try: e["extra"] = json.loads(r["extra"])
            except (TypeError, ValueError): e["extra"] = r["extra"]
        item_games[r["item_id"]][r["game_id"]] = e
    ilist = []
    for r in q("SELECT * FROM item ORDER BY id"):
        if okv("item", rk(r["id"])):
            o = {"id": r["id"], "slug": r["slug"], "category": r["category"], "names": names[("item", str(r["id"]))],
                 "aliases": aliases[("item", str(r["id"]))]}
            if item_games.get(r["id"]):
                o["games"] = dict(sorted(item_games[r["id"]].items(), key=lambda kv: game_order.index(kv[0])))
            write(f"item/{r['id']}.json", o)
            ilist.append({"id": r["id"], "slug": r["slug"], "names": o["names"]})
    write("item/index.json", ilist)

    # regional Pokédex
    dlist = []
    for d in q("SELECT * FROM pokedex ORDER BY sort_order"):
        if not okv("pokedex", rk(d["id"])):
            continue
        entries = sorted([[n, sid_] for sid_, dn in dexnum.items() for did, n in dn.items() if did == d["id"]])
        o = {"id": d["id"], "game": d["game_id"], "region": d["region_id"], "pokeapi_id": d["pokeapi_id"], "count": len(entries)}
        write(f"pokedex/{d['id']}.json", {**o, "entries": entries})
        dlist.append(o)
    write("pokedex/index.json", dlist)

    # moves: values per game, machines, in-game descriptions
    mlist = []
    if db.execute("SELECT COUNT(*) FROM move").fetchone()[0]:
        flav = collections.defaultdict(lambda: collections.defaultdict(dict))
        for r in q("SELECT entity_id, language_id, game_id, text FROM translation WHERE entity_type='move' AND field='flavor'"):
            if okv("translation", rk("move", r["entity_id"], "flavor", r["language_id"], r["game_id"], None), "text"):
                flav[int(r["entity_id"])][r["game_id"]][r["language_id"]] = r["text"]
        mach = collections.defaultdict(dict)
        mach_by_game = collections.defaultdict(list)
        for r in q("SELECT * FROM machine"):
            if okv("machine", rk(r["game_id"], r["label"])):
                mach[r["move_id"]][r["game_id"]] = r["label"]
                mach_by_game[r["game_id"]].append([r["label"], r["move_id"]])
        mgames = collections.defaultdict(dict)
        for r in q("SELECT * FROM move_game"):
            key = rk(r["move_id"], r["game_id"])
            if not okv("move_game", key, "power"):
                continue
            e = {"type": r["type_id"] if okv("move_game", key, "type_pp") else None, "pp": r["pp"] if okv("move_game", key, "type_pp") else None,
                 "damage_class": r["damage_class"], "power": r["power"], "accuracy": r["accuracy"],
                 "priority": r["priority"] if okv("move_game", key, "priority") else None, "usable": bool(r["is_usable"])}
            if okv("move_game", key, "flags") and r["flags"]:
                e["flags"] = json.loads(r["flags"])
            if okv("move_game", key, "target") and r["target"]:
                e["target"] = r["target"]
            if okv("move_game", key, "makes_contact") and r["makes_contact"] is not None:
                e["makes_contact"] = bool(r["makes_contact"])
            if okv("move_game", key, "effect_chance") and r["effect_chance"] is not None:
                e["effect_chance"] = r["effect_chance"]
            if r["extra"]:
                try: e["extra"] = json.loads(r["extra"])
                except (TypeError, ValueError): e["extra"] = r["extra"]
            mgames[r["move_id"]][r["game_id"]] = e
        for m in q("SELECT * FROM move ORDER BY id"):
            if not okv("move", rk(m["id"])):
                continue
            nm = names[("move", str(m["id"]))]
            o = {"id": m["id"], "slug": m["slug"], "generation": m["generation_id"], "kind": m["kind"], "names": nm,
                 "aliases": aliases[("move", str(m["id"]))],
                 "games": dict(sorted(mgames[m["id"]].items(), key=lambda kv: game_order.index(kv[0]))),
                 "machines": dict(sorted(mach[m["id"]].items(), key=lambda kv: game_order.index(kv[0]))),
                 "descriptions": dict(sorted(flav[m["id"]].items(), key=lambda kv: game_order.index(kv[0])))}
            effects, variants = [], []
            for r in q("SELECT * FROM move_effect_stat WHERE move_id=? ORDER BY game_id, target, effect", m["id"]):
                if okv("move_effect_stat", rk(r["move_id"], r["game_id"], r["target"], r["effect"])):
                    effects.append({"game_id": r["game_id"], "target": r["target"], "effect": r["effect"],
                                    "amount": r["amount"], "chance_pct": r["chance_pct"]})
            for r in q("SELECT * FROM move_variant_link WHERE base_move_id=? ORDER BY game_id, kind, IFNULL(form_id,'')", m["id"]):
                if okv("move_variant_link", rk(r["game_id"], r["base_move_id"], r["kind"], r["form_id"] or "")):
                    v = {"game_id": r["game_id"], "kind": r["kind"], "variant_move_id": r["variant_move_id"]}
                    if r["form_id"]:
                        v["form_id"] = r["form_id"]
                    variants.append(v)
            if effects:
                o["effects"] = effects
            if variants:
                o["variants"] = variants
            d_ = [d for k, v in disc.items() if k.startswith(f"[{m['id']},") for d in v if d["table"] in ("move_game", "move", "move_effect_stat", "move_variant_link")]
            if d_:
                o["discrepancies"] = d_
            write(f"move/{m['id']}.json", o)
            mlist.append({"id": m["id"], "slug": m["slug"], "kind": m["kind"], "names": nm})
        write("move/index.json", mlist)
        for g, lst in mach_by_game.items():
            write(f"machine/{g}.json", sorted(lst, key=lambda x: (x[0][:2], int(re.sub(r"\D", "", x[0]) or 0))))

    # movesets (schema 1.1.0): one file per form; entries [move_id, level] (+ version_id when the move is version-exclusive)
    nls = 0
    lsets = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    for r in q("SELECT * FROM learnset ORDER BY form_id, game_id, method_id, level, sort_order, move_id"):
        if not okv("learnset", rk(r["form_id"], r["game_id"], r["method_id"])):
            continue
        lsets[r["form_id"]][r["game_id"]][r["method_id"]].append([r["move_id"], r["level"]] + ([r["version_id"]] if r["version_id"] else []))
        nls += 1
    for fid, gm in lsets.items():
        o = {"form_id": fid, "games": {g: dict(sorted(gm[g].items())) for g in sorted(gm, key=game_order.index)}}
        if fid in ls_disc:
            o["discrepancies"] = ls_disc[fid]
        write(f"learnset/{fid}.json", o)

    # ---- phase 3: locations, encounters, availability, Shiny rules
    gnames = collections.defaultdict(dict)   # (entity, id, game) -> lang -> name (per-game names)
    for r in q("SELECT entity_type, entity_id, game_id, language_id, text FROM translation WHERE field='name' AND game_id IS NOT NULL AND version_id IS NULL"):
        if okv("translation", rk(r["entity_type"], r["entity_id"], "name", r["language_id"], r["game_id"], None), "text"):
            gnames[(r["entity_type"], r["entity_id"], r["game_id"])][r["language_id"]] = r["text"]
    version_game = {r["id"]: r["game_id"] for r in q("SELECT id, game_id FROM version")}
    locs = {r["id"]: dict(r) for r in q("SELECT * FROM location") if okv("location", rk(r["id"]))}
    conds = collections.defaultdict(list)
    for r in q("SELECT * FROM encounter_condition_link"):
        conds[r["encounter_id"]].append(r["condition_id"])
    loc_enc = collections.defaultdict(lambda: collections.defaultdict(list))   # (game, location) -> version -> rows
    loc_areas_used = collections.defaultdict(set)                            # (game, location) -> set of sub-area ids
    sp_enc = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))   # species -> form -> version -> rows
    form_sp = {r["id"]: r["species_id"] for r in q("SELECT id, species_id FROM form")}
    loc_of_area = {r["id"]: r["location_id"] for r in q("SELECT * FROM location_area")}
    nenc = 0
    for r in q("SELECT * FROM encounter ORDER BY version_id, area_id, method_id, form_id, id"):
        if not okv("encounter", rk(r["area_id"], r["version_id"], r["method_id"])):
            continue
        e = {"form_id": r["form_id"], "method": r["method_id"], "min_level": r["min_level"], "max_level": r["max_level"]}
        if r["rate_pct"] is not None: e["rate_pct"] = r["rate_pct"]
        if conds[r["id"]]: e["conditions"] = sorted(conds[r["id"]])
        if r["shiny_locked"]: e["shiny_locked"] = True
        if r["is_alpha"]: e["alpha"] = True
        if r["extra"]: e.update(json.loads(r["extra"]))
        loc = loc_of_area[r["area_id"]]
        if r["area_id"] != loc:
            e["area"] = r["area_id"]
            loc_areas_used[(version_game[r["version_id"]], loc)].add(r["area_id"])
        loc_enc[(version_game[r["version_id"]], loc)][r["version_id"]].append(e)
        e2 = {k: v for k, v in e.items() if k != "form_id"}
        e2["location"] = loc
        sp_enc[form_sp[r["form_id"]]][r["form_id"]][r["version_id"]].append(e2)
        nenc += 1
    avail = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    for r in q("SELECT * FROM availability ORDER BY form_id, version_id, status"):
        if okv("availability", rk(r["form_id"], r["version_id"], r["status"])):
            a_ = {"status": r["status"]}
            if r["detail"]: a_["detail"] = r["detail"].split(",")
            if r["in_regional_dex"] is not None: a_["in_regional_dex"] = bool(r["in_regional_dex"])
            avail[form_sp[r["form_id"]]][r["form_id"]][r["version_id"]].append(a_)
    loc_games = collections.defaultdict(list)
    for r in q("SELECT * FROM location_game ORDER BY game_id, location_id"):
        if okv("location_game", rk(r["location_id"], r["game_id"])) and r["location_id"] in locs:
            loc_games[r["game_id"]].append(r["location_id"])
    disc_lg = collections.defaultdict(dict)   # (location, game) -> {key: sources}
    for k, v in enc_disc.items():
        k_ = json.loads(k)
        if len(k_) == 3: disc_lg[(loc_of_area.get(k_[0], k_[0]), version_game.get(k_[1]))][k] = v
    nloc_files = 0
    for g, lids in loc_games.items():
        lst = []
        for lid in lids:
            o = {"id": lid, "region": locs[lid]["region_id"], "pokeapi_id": locs[lid]["pokeapi_id"],
                 "names": gnames.get(("location", lid, g)) or names.get(("location", lid), {}),
                 "aliases": dict(aliases.get(("location", lid), {})),
                 "encounters": {v: rows for v, rows in sorted(loc_enc[(g, lid)].items())}}
            ua = loc_areas_used.get((g, lid))
            if ua:
                o["areas"] = {aid: names.get(("location_area", aid), {}) for aid in sorted(ua)}
            dd = disc_lg.get((lid, g), {})
            if dd:
                o["discrepancies"] = [{"version": json.loads(k)[1], "method": json.loads(k)[2], "sources": v} for k, v in sorted(dd.items())]
            if "pokedex-legacy" in o["aliases"]:
                o["aliases"]["pokedex-legacy"] = json.loads(o["aliases"]["pokedex-legacy"])
            lst.append(o)
        write(f"location/{g}.json", {"game_id": g, "locations": lst})
        nloc_files += 1
    write("location/index.json", [{"id": lid, "region": l["region_id"], "names": names.get(("location", lid), {}),
                                    "games": sorted([g for g, ls in loc_games.items() if lid in ls], key=game_order.index)}
                                   for lid, l in sorted(locs.items())])
    # DLC: for a DLC version, the game (base game or DLC) from which the form can be obtained
    ginfo = {r["id"]: dict(r) for r in q("SELECT * FROM game")}
    vers_of = collections.defaultdict(list)
    for v_, g_ in version_game.items(): vers_of[g_].append(v_)
    def chain_of(v):
        g_ = version_game[v]; base = ginfo[g_]["base_game_id"]
        if ginfo[g_]["kind"] != "dlc" or not base: return None
        bv = [x for x in vers_of[base] if v.endswith(x)] or (vers_of[base] if len(vers_of[base]) == 1 else [])
        if len(bv) != 1: return None
        dlcs = sorted((x for x in ginfo if ginfo[x]["base_game_id"] == base and ginfo[x]["kind"] == "dlc"), key=lambda x: ginfo[x]["sort_order"])
        out_ = [(base, bv[0])]
        for d in dlcs:
            dv = [x for x in vers_of[d] if x.endswith(bv[0])] or (vers_of[d] if len(vers_of[d]) == 1 else [])
            if len(dv) == 1: out_.append((d, dv[0]))
            if d == g_: break
        return out_
    def arrives_with(sid, fid, v):
        ch = chain_of(v)
        if not ch: return None
        for g_, v_ in ch:
            if any(a_["status"] != "unobtainable" for a_ in avail[sid][fid].get(v_, [])): return g_
        return None
    for sid in sorted(set(avail) | set(sp_enc)):
        fo = {}
        for fid in sorted(set(avail[sid]) | set(sp_enc[sid]), key=lambda f: (len(f), f)):
            vv = {}
            for v in sorted(set(avail[sid][fid]) | set(sp_enc[sid][fid])):
                vv[v] = {"game": version_game[v], "availability": avail[sid][fid].get(v, []), "encounters": sp_enc[sid][fid].get(v, [])}
                aw = arrives_with(sid, fid, v)
                if aw: vv[v]["arrives_with"] = aw
            fo[fid] = vv
        write(f"pokemon/{sid}/locations.json", {"species_id": sid, "forms": fo})
    shiny = collections.defaultdict(lambda: {"rules": [], "locks": []})
    for r in q("SELECT * FROM shiny_rule ORDER BY game_id, method"):
        if okv("shiny_rule", rk(r["game_id"], r["method"])):
            shiny[r["game_id"]]["rules"].append({"method": r["method"], "odds": r["odds"], **({"conditions": json.loads(r["conditions"])} if r["conditions"] else {})})
    for r in q("SELECT * FROM shiny_lock ORDER BY game_id, form_id"):
        if okv("shiny_lock", rk(r["form_id"], r["game_id"])):
            shiny[r["game_id"]]["locks"].append({"form_id": r["form_id"], **({"note": r["note"]} if r["note"] else {})})

    # ------------------------------------------------------------------ Pokémon GO (schema 1.4.0, lot 4a)
    go_counts = {}
    go_set = {r["key"]: json.loads(r["value"]) for r in q("SELECT * FROM go_setting WHERE valid_to IS NULL ORDER BY key")
              if okv("go_setting", rk(r["key"], r["valid_from"])) and not r["key"].startswith("pvp.")}
    if go_set:
        snap = go_set.get("gm.snapshot_date")
        cpm = {r["level"]: r["cpm"] for r in q("SELECT * FROM go_cp_multiplier ORDER BY level") if okv("go_cp_multiplier", rk(r["level"]))}
        def lv(x): return str(int(x)) if x == int(x) else str(x)
        def cp_at(b, iv, L):
            return max(10, int((b[0] + iv[0]) * math.sqrt(b[1] + iv[1]) * math.sqrt(b[2] + iv[2]) * cpm[L] ** 2 / 10))
        gmoves = {}
        for r in q("SELECT m.id, m.move_id, m.kind, s.* FROM go_move m JOIN go_move_stats s ON s.go_move_id = m.id AND s.valid_to IS NULL WHERE m.kind != 'max' ORDER BY m.id"):
            if not (okv("go_move", rk(r["id"])) and okv("go_move_stats", rk(r["id"], r["valid_from"]))):
                continue
            pve = {k: r["pve_" + k] for k in ("power", "energy", "duration_ms", "damage_window_start_ms", "damage_window_end_ms") if r["pve_" + k] is not None}
            pvp = {k: r["pvp_" + k] for k in ("power", "energy", "turns") if r["pvp_" + k] is not None}
            if r["pvp_buffs"]: pvp["buffs"] = json.loads(r["pvp_buffs"])
            gmoves[r["id"]] = {"id": r["id"], "kind": r["kind"], "type": r["type_id"], "move_id": r["move_id"],
                               "names": names.get(("move", str(r["move_id"])), {}) if r["move_id"] else {},
                               "valid_from": r["valid_from"], "pve": pve, **({"pvp": pvp} if pvp else {})}
        ls_status = {}
        learn = collections.defaultdict(lambda: {"fast": [], "charged": []})
        learners = collections.defaultdict(list)
        for r in q("SELECT * FROM go_learnset WHERE valid_to IS NULL ORDER BY form_id, go_move_id"):
            k_ = rk(r["form_id"], r["go_move_id"], r["valid_from"])
            if not okv("go_learnset", k_) or r["go_move_id"] not in gmoves:
                continue
            st = status("go_learnset", k_)
            e = {"id": r["go_move_id"], "status": r["status"], **({"verification": st} if st != "game-data" else {})}
            learn[r["form_id"]]["fast" if gmoves[r["go_move_id"]]["kind"] == "fast" else "charged"].append(e)
            learners[r["go_move_id"]].append({"form_id": r["form_id"], "status": r["status"]})
        ls_disc = collections.defaultdict(list)
        for r in q("SELECT * FROM discrepancy WHERE table_name='go_learnset' AND rule='open'"):
            k_ = json.loads(r["row_key"]); ls_disc[k_[0]].append({"move": k_[1], "note": r["note"]})
        go_evo = collections.defaultdict(list)
        for r in q("SELECT e.from_form_id, e.to_form_id, m.* FROM evolution_method m JOIN evolution e ON e.id = m.evolution_id WHERE m.game_id='go' ORDER BY e.from_form_id, e.to_form_id, m.variant"):
            if not okv("evolution_method", rk(r["evolution_id"], "go", r["variant"])):
                continue
            o = {"to": r["to_form_id"], **{c: r[c] for c in ("item_id", "time_of_day", "gender") if r[c] is not None}}
            if r["conditions"]: o.update(json.loads(r["conditions"]))
            go_evo[r["from_form_id"]].append(o)
        form_sp = {r["id"]: r["species_id"] for r in q("SELECT id, species_id FROM form")}
        go_rel = collections.defaultdict(list)
        for r in q("SELECT * FROM go_release ORDER BY form_id, variant"):
            k_ = rk(r["form_id"], r["variant"])
            if okv("go_release", k_):
                o = {"variant": r["variant"], "release_status": r["release_status"],
                     **({"released_on": r["released_on"]} if r["released_on"] else {}),
                     **({"regional": True} if r["is_regional"] else {}),
                     **({"region": r["region_note"]} if r["region_note"] else {}),
                     **({"methods": json.loads(r["methods"])} if r["methods"] else {})}
                st = status("go_release", k_)
                if st and st != "game-data":
                    o["verification"] = st
                go_rel[r["form_id"]].append(o)
        gpk = {}
        gcos = {r["form_id"]: r for r in q("SELECT * FROM go_costume") if okv("go_costume", rk(r["form_id"]))}       # lot 4c
        fcat = {r["id"]: r["category"] for r in q("SELECT id, category FROM form")}
        for r in q("SELECT * FROM go_pokemon WHERE valid_to IS NULL ORDER BY form_id"):
            if not okv("go_pokemon", rk(r["form_id"], r["valid_from"])):
                continue
            b = (r["base_atk"], r["base_def"], r["base_sta"])
            ex = json.loads(r["extra"]) if r["extra"] else {}
            o = {"form_id": r["form_id"], "species_id": form_sp[r["form_id"]], "template_id": r["template_id"], "valid_from": r["valid_from"],
                 "stats": {"atk": b[0], "def": b[1], "sta": b[2]}, "types": [t for t in (r["type1_id"], r["type2_id"]) if t],
                 "max_cp": {lv(L): cp_at(b, (15, 15, 15), L) for L in (40.0, 50.0, 51.0) if L in cpm}}
            for c in ("buddy_km", "candy_to_evolve", "base_capture_rate", "base_flee_rate"):
                if r[c] is not None: o[c] = r[c]
            if r["third_move_stardust"] is not None or r["third_move_candy"] is not None:
                o["third_move"] = {"stardust": r["third_move_stardust"], "candy": r["third_move_candy"]}
            if r["purify_stardust"] is not None:
                o["purify"] = {"stardust": r["purify_stardust"], "candy": r["purify_candy"]}
            if r["is_tradable"] is not None: o["tradable"] = bool(r["is_tradable"])
            if r["is_transferable"] is not None: o["transferable"] = bool(r["is_transferable"])
            if ex.get("temp_evolution"):
                o["mega"] = ex
                if ex.get("mega_move") in gmoves:      # lot 4b: Mega-exclusive charged move (VM_MOVE_TEMP_EVOLUTION_*)
                    learners[ex["mega_move"]].append({"form_id": r["form_id"], "status": "mega-exclusive"})
                else:
                    o["mega"].pop("mega_move", None)
            elif ex: o["extra"] = ex
            if fcat.get(r["form_id"]) in ("go-costume", "event"):       # lot 4c: forms that exist only in Pokémon GO
                o["form_category"] = fcat[r["form_id"]]
            if r["form_id"] in gcos:
                c_ = gcos[r["form_id"]]
                o["costume"] = {k_: c_[k_] for k_ in ("event_key", "first_seen") if c_[k_] is not None}
                if c_["shiny"] is not None: o["costume"]["shiny"] = bool(c_["shiny"])
            gpk[r["form_id"]] = o
        by_sp = collections.defaultdict(dict)
        for fid, o in gpk.items():
            by_sp[o["species_id"]][fid] = o
        write("go/pokemon.json", sorted(gpk.values(), key=lambda o: (o["species_id"], o["form_id"])))
        # ---------------------------------------------------------------- lot 4f: Mega levels and Max battles (schema 1.9.0)
        ML_F = ("level", "points_required", "points_per_mega_evolution", "points_limit_per_period", "cooldown_ms", "cooldown_bypass_cost",
                "cooldown_bypass_rounding", "mega_energy_cost_per_point", "mega_energy_cost_to_unlock", "same_type_attack_boost",
                "different_type_attack_boost", "same_type_extra_catch_candy", "same_type_extra_catch_xp", "same_type_extra_catch_xl_chance",
                "self_cp_boost_additional_level")
        ml_gen, ml_sp = [], collections.defaultdict(list)
        for r in q("SELECT * FROM go_mega_level WHERE valid_to IS NULL ORDER BY species_id, level"):
            if not okv("go_mega_level", rk(r["template_id"], r["valid_from"])): continue
            o = {"template_id": r["template_id"], **{c: r[c] for c in ML_F if r[c] is not None}, **(json.loads(r["extra"]) if r["extra"] else {})}
            (ml_sp[r["species_id"]] if r["species_id"] is not None else ml_gen).append(o)
        mega_forms = collections.defaultdict(list)
        for fid, o in gpk.items():
            if "mega" in o: mega_forms[o["species_id"]].append(fid)
        mx_moves = {}
        for r in q("SELECT m.id, m.move_id, s.* FROM go_move m JOIN go_move_stats s ON s.go_move_id = m.id AND s.valid_to IS NULL WHERE m.kind = 'max' ORDER BY m.id"):
            if okv("go_move", rk(r["id"])) and okv("go_move_stats", rk(r["id"], r["valid_from"])):
                mx_moves[r["id"]] = {"id": r["id"], "type": r["type_id"], "move_id": r["move_id"],
                                     "names": names.get(("move", str(r["move_id"])), {}) if r["move_id"] else {}, "valid_from": r["valid_from"],
                                     "pve": {k: r["pve_" + k] for k in ("duration_ms", "damage_window_start_ms", "damage_window_end_ms") if r["pve_" + k] is not None},
                                     "types": [], "forms": []}
        mx_type = {}
        for r in q("SELECT * FROM go_max_type_move WHERE valid_to IS NULL ORDER BY type_id"):
            if okv("go_max_type_move", rk(r["type_id"], r["valid_from"])) and r["go_move_id"] in mx_moves:
                mx_type[r["type_id"]] = r["go_move_id"]; mx_moves[r["go_move_id"]]["types"].append(r["type_id"])
        maxf = collections.defaultdict(dict)
        for r in q("SELECT * FROM go_max_form WHERE valid_to IS NULL ORDER BY form_id"):
            if okv("go_max_form", rk(r["form_id"], r["valid_from"])) and r["form_id"] in gpk: maxf[r["form_id"]]["tier_group"] = r["tier_group"]
        for r in q("SELECT * FROM go_max_form_move WHERE valid_to IS NULL ORDER BY form_id, slot"):
            if okv("go_max_form_move", rk(r["form_id"], r["slot"], r["valid_from"])) and r["form_id"] in gpk and r["go_move_id"] in mx_moves:
                maxf[r["form_id"]].setdefault("moves", {})[r["slot"]] = r["go_move_id"]
                mx_moves[r["go_move_id"]]["forms"].append({"form_id": r["form_id"], "slot": r["slot"]})
        for r in q("SELECT * FROM go_max_visual WHERE valid_to IS NULL ORDER BY form_id, mode"):
            if okv("go_max_visual", rk(r["form_id"], r["mode"], r["valid_from"])) and r["form_id"] in gpk:
                maxf[r["form_id"]].setdefault("visual", {})[r["mode"]] = json.loads(r["visual"])
        mx_cost = collections.defaultdict(lambda: collections.defaultdict(list))
        for r in q("SELECT * FROM go_max_move_level WHERE valid_to IS NULL ORDER BY tier_group, slot, level"):
            if okv("go_max_move_level", rk(r["tier_group"], r["slot"], r["level"], r["valid_from"])):
                mx_cost[r["tier_group"]][r["slot"]].append({"level": r["level"], **{c: r[c] for c in ("max_particles", "candy", "xl_candy", "stardust", "xp_reward") if r[c] is not None}})
        mx_open = [{"row": json.loads(r["row_key"]), "column": r["column_name"], "note": r["note"]}
                   for r in q("SELECT * FROM discrepancy WHERE table_name='go_move' AND rule='open' AND row_key LIKE '[\"VN_BM_%' ORDER BY id")]
        MX_NOTE = ("combats Max de GO depuis le GAME_MASTER : attaques Max (gabarits VN_BM_###, sans puissance dans le fichier), attaque Max de chaque type "
                   "(BREAD_MOVE_MAPPING_SETTINGS), attaques propres à une forme (SOURDOUGH_MOVE_MAPPING_SETTINGS : emplacement a = attaque, b et c = "
                   "remplacements optionnels, dont les gabarits ont le vfx max_shield et max_heal), coûts par niveau des emplacements a, b, c "
                   "(BREAD_MOVE_LEVEL_SETTINGS_GROUP_* : aSettings, bSettings, cSettings ; max_particles = mpCost). Aucune capacité Dynamax ou Gigamax "
                   "n'est déclarée par le fichier : la présence d'une forme ici n'en est pas une.")
        CP_LEVELS = [15.0, 20.0, 25.0, 30.0, 35.0, 40.0, 41.0, 45.0, 50.0, 51.0]
        IV91 = [(a, d, s) for a in range(16) for d in range(16) for s in range(16) if a + d + s >= 41]
        half = sorted(L for L in cpm if L <= 51)
        for sid, fo in sorted(by_sp.items()):
            forms_go = {}
            for fid, o in sorted(fo.items(), key=lambda kv: (len(kv[0]), kv[0])):
                forms_go[fid] = {**o, "moves": learn.get(fid, {"fast": [], "charged": []}),
                                 **({"mega_levels": ml_sp[sid]} if "mega" in o and ml_sp.get(sid) else {}),
                                 **({"max": maxf[fid]} if fid in maxf else {}),
                                 **({"evolutions": go_evo[fid]} if fid in go_evo else {}),
                                 **({"releases": go_rel[fid]} if fid in go_rel else {}),
                                 **({"open_questions": ls_disc[fid]} if fid in ls_disc else {})}
            write(f"pokemon/{sid}/go.json", {"species_id": sid, "snapshot": snap, "forms": forms_go})
            cpf = {}
            for fid, o in fo.items():
                if "mega" in o:   # Mega / Primal: temporary, not powered up on its own
                    continue
                b = (o["stats"]["atk"], o["stats"]["def"], o["stats"]["sta"])
                cpf[fid] = {"stats": o["stats"],
                            "iv_91": [{"iv": list(iv), "pct": round(sum(iv) / 45 * 100, 1), "cp": [cp_at(b, iv, L) for L in CP_LEVELS]} for iv in IV91],
                            "range": {lv(L): [cp_at(b, (0, 0, 0), L), cp_at(b, (15, 15, 15), L)] for L in half}}
            if cpf:
                write(f"pokemon/{sid}/go-cp.json", {"species_id": sid, "snapshot": snap, "formula": go_set.get("cp.formula"),
                                                     "levels": [lv(L) for L in CP_LEVELS], "iv_min_pct": 91, "forms": cpf})
        for mid, m in gmoves.items():
            write(f"go/move/{mid}.json", {**m, "learners": learners.get(mid, [])})
        write("go/moves.json", [{**m, "learners": len(learners.get(mid, []))} for mid, m in gmoves.items()])
        pu = [{"level": lv(r["level"]), "stardust": r["stardust"], "candy": r["candy"], "xl_candy": r["xl_candy"]}
              for r in q("SELECT * FROM go_power_up_cost WHERE valid_to IS NULL ORDER BY level") if okv("go_power_up_cost", rk(r["level"], r["valid_from"]))]
        write("go/cpm.json", {"snapshot": snap, "cpm": {lv(L): v for L, v in cpm.items()}, "power_up_cost": pu,
                              "settings": go_set})
        gdoc = [dict(r) for r in q("SELECT d.* FROM source_document d WHERE d.source_id='go-gm' ORDER BY d.id")]
        go_counts = {"go_forms": len(gpk), "go_species": len(by_sp), "go_moves": len(gmoves),
                     "go_fast_moves": sum(1 for m in gmoves.values() if m["kind"] == "fast"),
                     "go_learnset_rows": sum(len(v["fast"]) + len(v["charged"]) for v in learn.values()),
                     "go_evolution_methods": sum(len(v) for v in go_evo.values())}
        go_index = {"snapshot": snap, "game_master": gdoc, "counts": go_counts,
                                "statuses": {"normal": "dans le pool actuel du GAME_MASTER", "elite": "liste élite du GAME_MASTER (CT élite, événements)",
                                             "legacy": "retirée du pool : liste élite ou absente du GAME_MASTER, retrait attesté par Bulbapedia ET le Pokémon GO Wiki",
                                             "shadow-only": "attaque imposée aux Pokémon Obscurs (shadowChargeMove du GAME_MASTER, Frustration)",
                                             "purified-only": "attaque donnée à la purification (purifiedChargeMove du GAME_MASTER, Retour)",
                                             "mega-exclusive": "attaque chargée propre à une Méga-Évolution (go_pokemon.mega.mega_move, modèles VM_MOVE_TEMP_EVOLUTION_*)"},
                                "files": {"pokemon": "go/pokemon.json", "pokemon_go": "pokemon/{id}/go.json", "pokemon_go_cp": "pokemon/{id}/go-cp.json",
                                          "moves": "go/moves.json", "move": "go/move/{id}.json", "cpm": "go/cpm.json",
                                          "trade": "go/trade.json", "raids": "go/raids.json", "type_charts": "type/charts.json"},
                                "species": sorted(by_sp)}
        if ml_gen or ml_sp:
            write("go/mega-levels.json", {"snapshot": snap, "note": "niveaux de Méga de GO (MEGA_EVOLUTION_LEVEL_*) : generic = gabarits sans pokemonId ; species = gabarits propres à une espèce, avec ses formes Méga / Primo",
                                          "generic": ml_gen, "species": {str(k_): {"forms": sorted(mega_forms.get(k_, [])), "levels": v_} for k_, v_ in sorted(ml_sp.items())}})
            go_index["files"]["mega_levels"] = "go/mega-levels.json"
            go_counts["go_mega_levels"] = len(ml_gen) + sum(len(v_) for v_ in ml_sp.values())
        if mx_moves:
            write("go/max-moves.json", {"snapshot": snap, "note": MX_NOTE, "moves": list(mx_moves.values()), "type_moves": mx_type,
                                        "level_costs": {g_: dict(v_) for g_, v_ in sorted(mx_cost.items())}, "open_questions": mx_open})
            write("go/max-forms.json", {"snapshot": snap, "note": MX_NOTE, "forms": [{"form_id": f_, "species_id": gpk[f_]["species_id"], **maxf[f_]} for f_ in sorted(maxf, key=lambda f_: (gpk[f_]["species_id"], f_))]})
            go_index["files"]["max_moves"] = "go/max-moves.json"; go_index["files"]["max_forms"] = "go/max-forms.json"
            go_counts["go_max_moves"] = len(mx_moves); go_counts["go_max_forms"] = len(maxf)
        # ---------------------------------------------------------------- lot 5f: Battle League seasons, cups, schedule (schema 1.10.0)
        def _vs(table, k_):
            st_ = status(table, k_)
            return {"verification": st_} if st_ and st_ != "game-data" else {}
        seasons = []
        for r in q("SELECT * FROM go_season WHERE valid_to IS NULL ORDER BY ordinal"):
            k_ = rk(r["ordinal"], r["valid_from"])
            if okv("go_season", k_):
                seasons.append({"ordinal": r["ordinal"], "kind": r["kind"], **{c: r[c] for c in ("number", "starts_at", "ends_at", "gm_title") if r[c] is not None}, **_vs("go_season", k_)})
        rank_rules = {r["key"][len("pvp.ranking."):]: json.loads(r["value"]) for r in q("SELECT * FROM go_setting WHERE valid_to IS NULL AND key LIKE 'pvp.ranking.%' ORDER BY key")
                      if okv("go_setting", rk(r["key"], r["valid_from"]))}
        season_adj = {r["key"][len("pvp.season."):]: json.loads(r["value"]) for r in q("SELECT * FROM go_setting WHERE valid_to IS NULL AND key LIKE 'pvp.season.%' ORDER BY key")
                      if okv("go_setting", rk(r["key"], r["valid_from"]))}
        pvp_open = [{"table": r["table_name"], "row": json.loads(r["row_key"]), "column": r["column_name"], "note": r["note"],
                     "values": [{"source": a.get("source"), "value": a.get("value")} for a in json.loads(r["alternatives"] or "[]")]}
                    for r in q("SELECT * FROM discrepancy WHERE table_name IN ('go_season','go_cup','go_cup_pokemon','go_cup_schedule') AND rule='open' ORDER BY id")]
        cups = {}
        for r in q("SELECT * FROM go_cup WHERE valid_to IS NULL ORDER BY id"):
            k_ = rk(r["id"], r["valid_from"])
            if not okv("go_cup", k_): continue
            cups[r["id"]] = {"id": r["id"], "kind": r["kind"], "title_key": r["title_key"], "league_type": r["league_type"], "badge": r["badge"],
                             **({"parent_id": r["parent_id"]} if r["parent_id"] else {}), "enabled": bool(r["enabled"]), "team_size": r["team_size"], "cp_max": r["cp_max"],
                             **({"level_max": r["level_max"]} if r["level_max"] is not None else {}), "unique_species": bool(r["unique_species"]),
                             **{c: json.loads(r[c]) for c in ("types", "banned_classes", "unlock") if r[c]},
                             **{c: r[c] for c in ("caught_after", "caught_before") if r[c]},
                             **{c: bool(r[c]) for c in ("allow_temp_evos", "remove_temp_evo_cp_boost", "temp_evo_cp_downscaling") if r[c] is not None},
                             "whitelist": [], "banlist": [], "banned": [], **_vs("go_cup", k_)}
        for r in q("SELECT * FROM go_cup_pokemon WHERE valid_to IS NULL ORDER BY cup_id, list, species_id, form_id"):
            if r["cup_id"] in cups and okv("go_cup_pokemon", rk(r["cup_id"], r["list"], r["species_id"], r["form_id"], r["valid_from"])):
                cups[r["cup_id"]][r["list"]].append([r["species_id"], r["form_id"]])
        for c_ in cups.values():
            for l_ in ("whitelist", "banlist", "banned"):
                if not c_[l_]: del c_[l_]
        sched = collections.defaultdict(list)
        for r in q("SELECT * FROM go_cup_schedule WHERE valid_to IS NULL ORDER BY starts_at, cup_id"):
            if okv("go_cup_schedule", rk(r["starts_at"], r["cup_id"], r["valid_from"])):
                sched[(r["season_ordinal"], r["week"], r["starts_at"], r["ends_at"])].append(r["cup_id"])
        SEASON_NOTE = ("saisons de la Ligue de Combat GO : périodes entre deux fins de saison consécutives du GAME_MASTER (COMBAT_COMPETITIVE_SEASON_SETTINGS) ; "
                       "number = numéro public (Pokémon GO Wiki et Serebii, dont les dates de fin concordent avec le GAME_MASTER) ; gm_title = seasonTitle du calendrier tel quel ; "
                       "ranking_rules = COMBAT_RANKING_SETTINGS (default, puis un jeu de règles par suffixe Sn du GAME_MASTER, non relié à un numéro de saison) ; "
                       "season_adjustment = ajustements de cote et de rang de fin de saison")
        if seasons:
            write("go/seasons.json", {"snapshot": snap, "note": SEASON_NOTE, "seasons": seasons, "ranking_rules": rank_rules, "season_adjustment": season_adj, "open_questions": pvp_open})
            go_index["files"]["seasons"] = "go/seasons.json"; go_counts["go_seasons"] = len(seasons)
        if cups:
            write("go/cups.json", {"snapshot": snap, "note": "ligues et coupes de la Ligue de Combat GO (COMBAT_LEAGUE_* du GAME_MASTER) : conditions de l'équipe, listes d'espèces [species_id, form_id | null] "
                                                            "(form_id null = toutes les formes ; whitelist = seules ces espèces, banlist / banned = interdites) ; les textes des titres ne sont pas dans le GAME_MASTER (title_key)",
                                   "cups": list(cups.values()), "open_questions": pvp_open})
            write("go/cup-schedule.json", {"snapshot": snap, "note": "calendrier hebdomadaire des coupes du Chasseur de VS (VS_SEEKER_SCHEDULE_SETTINGS), dates en UTC",
                                           "weeks": [{"season_ordinal": o_, "week": w_, "starts_at": a_, "ends_at": b_, "cups": v_} for (o_, w_, a_, b_), v_ in sorted(sched.items(), key=lambda kv: kv[0][2])]})
            go_index["files"]["cups"] = "go/cups.json"; go_index["files"]["cup_schedule"] = "go/cup-schedule.json"
            go_counts["go_cups"] = len(cups); go_counts["go_cup_list_entries"] = sum(len(c_.get(l_, [])) for c_ in cups.values() for l_ in ("whitelist", "banlist", "banned"))
            go_counts["go_cup_schedule_weeks"] = len(sched and {(k_[2], k_[3]) for k_ in sched})
        # ---------------------------------------------------------------- lot 4b: friendship, trades, IV floors, lucky, raids
        def vst(table, k_):
            st_ = status(table, k_)
            return {"verification": st_} if st_ and st_ != "game-data" else {}
        fr = [{"level": r["level"], "min_points": r["min_points"], "attack_bonus": r["attack_bonus"], "raid_ball_bonus": r["raid_ball_bonus"],
               "trading_discount": r["trading_discount"], "lucky_friend_applicator": bool(r["lucky_friend_applicator"]),
               "unlocked_trading": json.loads(r["unlocked_trading"]) if r["unlocked_trading"] else []}
              for r in q("SELECT * FROM go_friendship_level WHERE valid_to IS NULL ORDER BY level") if okv("go_friendship_level", rk(r["level"], r["valid_from"]))]
        tc = collections.defaultdict(dict)
        for r in q("SELECT * FROM go_trade_cost WHERE valid_to IS NULL ORDER BY category, friendship_level"):
            k_ = rk(r["category"], r["friendship_level"], r["valid_from"])
            if okv("go_trade_cost", k_):
                tc[r["category"]][str(r["friendship_level"])] = {"stardust": r["stardust"], **vst("go_trade_cost", k_)}
        ivf = []
        for r in q("SELECT * FROM go_iv_floor WHERE valid_to IS NULL ORDER BY source"):
            k_ = rk(r["source"], r["valid_from"])
            if okv("go_iv_floor", k_):
                ivf.append({"source": r["source"], **{c: r[c] for c in ("min_iv", "iv_bonus", "level_min", "level_max") if r[c] is not None}, **vst("go_iv_floor", k_)})
        lucky = {k[6:]: v for k, v in go_set.items() if k.startswith("lucky.")}
        opn = collections.defaultdict(list)
        for r in q("SELECT * FROM discrepancy WHERE table_name IN ('go_trade_cost','go_iv_floor','go_setting','raid_tier') AND rule='open'"):
            opn[r["table_name"]].append({"row": json.loads(r["row_key"]), "column": r["column_name"], "note": r["note"],
                                         "values": [{"source": a.get("source"), "value": a.get("value")} for a in json.loads(r["alternatives"] or "[]")]})
        if fr or tc:
            write("go/trade.json", {"snapshot": snap, "friendship_levels": fr,
                                    "trade_cost": {"categories": {"regular-in-dex": "Pokémon ordinaire déjà au Pokédex", "regular-new": "Pokémon ordinaire absent du Pokédex",
                                                                  "special-in-dex": "échange spécial (légendaire, chromatique, Gigamax…) déjà au Pokédex",
                                                                  "special-new": "échange spécial absent du Pokédex"},
                                                   "note": "stardust null = échange impossible à ce niveau d'amitié", "by_category": tc},
                                    "iv_floors": ivf, "lucky": lucky, "remote_trade": go_set.get("trade.remote"),
                                    "open_questions": [o for t_ in ("go_trade_cost", "go_iv_floor", "go_setting") for o in opn.get(t_, [])]})
        rt = []
        for r in q("SELECT * FROM raid_tier WHERE game_id='go' ORDER BY kind, tier"):
            k_ = rk(r["game_id"], r["tier"], r["kind"])
            if okv("raid_tier", k_):
                rt.append({"tier": r["tier"], "kind": r["kind"], **{c: r[c] for c in ("boss_level", "boss_hp", "boss_cpm", "time_limit_s") if r[c] is not None},
                           **({"rules": json.loads(r["rules"])} if r["rules"] else {}), **vst("raid_tier", k_)})
        if rt:
            write("go/raids.json", {"snapshot": snap, "tiers": rt, "open_questions": [o for o in opn.get("raid_tier", []) if (o.get("row") or [None])[0]=="go"]})
        go_counts.update({"go_trade_costs": sum(len(v) for v in tc.values()), "go_iv_floors": len(ivf), "go_raid_tiers": len(rt),
                          "go_releases": sum(len(v) for v in go_rel.values())})
        rel_out = [{"form_id": fid, "releases": v} for fid, v in sorted(go_rel.items(), key=lambda kv: (int(kv[0].split("-")[0]), kv[0]))]
        write("go/releases.json", {"snapshot": snap, "counts": {var: sum(1 for rs in go_rel.values() for r in rs if r["variant"]==var)
                                                                for var in sorted({r["variant"] for rs in go_rel.values() for r in rs})},
                                   "forms": rel_out})
        go_index["counts"] = go_counts
        go_index.setdefault("files", {})["releases"] = "go/releases.json"
        # lot 4c: event costumes (forms of category 'go-costume'), Apex Shadow and Armored Mewtwo (category 'event')
        cos_out = []
        for fid, o in sorted(gpk.items(), key=lambda kv: (kv[1]["species_id"], kv[0])):
            if "form_category" not in o: continue
            e_ = {"form_id": fid, "species_id": o["species_id"], "category": o["form_category"], "template_id": o["template_id"],
                  **({"form_names": texts[("form", fid)]["form_name"]} if texts[("form", fid)].get("form_name") else {}),
                  **o.get("costume", {}), **({"releases": go_rel[fid]} if fid in go_rel else {})}
            cos_out.append(e_)
        cos_open = [{"row": json.loads(r["row_key"]), "note": r["note"], "sources": [a_.get("value") for a_ in json.loads(r["alternatives"] or "[]")]}
                    for r in q("SELECT * FROM discrepancy WHERE table_name='go_costume' AND rule='open' AND closed_update_id IS NULL ORDER BY id")]
        if cos_out:
            write("go/costumes.json", {"snapshot": snap, "counts": {"forms": len(cos_out), "costumes": sum(1 for e_ in cos_out if e_["category"] == "go-costume"),
                                                                    "event_forms": sum(1 for e_ in cos_out if e_["category"] == "event")},
                                       "note": "formes propres à GO ; first_seen et shiny ne figurent que si deux sources s'accordent ; open_questions = costumes du Pokédex sans gabarit dans le GAME_MASTER",
                                       "forms": cos_out, "open_questions": cos_open})
            go_index["files"]["costumes"] = "go/costumes.json"
            go_counts["go_costume_forms"] = len(cos_out)
        # lot 5d: GO PvP leagues, shields and charged priority (battle_constant, game_id='go', keys 'pvp.*')
        def _jv5(v):
            try: return json.loads(v)
            except (TypeError, ValueError): return v
        pv = {}
        for r in q("SELECT * FROM battle_constant WHERE game_id='go' AND key LIKE 'pvp.%' ORDER BY key"):
            if okv("battle_constant", rk(r["game_id"], r["key"])):
                pv[r["key"]] = {"value": _jv5(r["value"]), **({"unit": r["unit"]} if r["unit"] else {}), **({"note": r["note"]} if r["note"] else {}),
                                "status": status("battle_constant", rk(r["game_id"], r["key"]))}
        if pv:
            lg5 = {}
            for k_, v_ in pv.items():
                if k_.startswith("pvp.league."):
                    _, _, lname, prop = k_.split(".", 3)
                    lg5.setdefault(lname, {})[prop] = v_["value"]
            pv_open = [{"row": json.loads(r["row_key"]), "claimed": _jv5(r["chosen_value"]), "sources": json.loads(r["alternatives"]), "note": r["note"]}
                       for r in q("SELECT * FROM discrepancy WHERE table_name='battle_constant' AND rule='open' AND row_key LIKE '%\"pvp.%' ORDER BY id")]
            pv_moves = {k_: n_ for k_, n_ in q("SELECT m.kind, COUNT(DISTINCT s.go_move_id) FROM go_move_stats s JOIN go_move m ON m.id=s.go_move_id WHERE s.valid_to IS NULL AND s.pvp_power IS NOT NULL GROUP BY m.kind")}
            write("go/pvp.json", {"snapshot": snap, "note": "ligues PvP de GO : plafonds, conditions et règles depuis le GAME_MASTER ; boucliers : 2 sources sur 3 ; la priorité de l'attaque chargée (CMP) n'est pas publiée (une seule source, voir open_questions) ; énergie, tours et puissance PvP de chaque capacité : go/moves.json et go/move/{id}.json (champ pvp)",
                                  "leagues": lg5,
                                  "shields_per_battle": pv.get("pvp.shields_per_battle", {}).get("value"),
                                  "timings": {k_[4:]: v_["value"] for k_, v_ in pv.items() if k_ in ("pvp.round_seconds", "pvp.quick_swap_cooldown_seconds", "pvp.faint_swap_seconds")},
                                  "stat_stages": {k_[len("pvp.stat_stage."):]: v_["value"] for k_, v_ in pv.items() if k_.startswith("pvp.stat_stage.")},
                                  "moves": {"with_pvp_stats": pv_moves, "endpoints": {"list": "go/moves.json", "one": "go/move/{id}.json"}},
                                  "constants": pv, "open_questions": pv_open})
            write("battle/constants/go-pvp.json", {"game_id": "go-pvp", "view_of": "go", "note": "vue des constantes pvp.* du jeu go (go-pvp n'est pas une ligne de la table game)", "constants": pv})
            go_index.setdefault("files", {})["pvp"] = "go/pvp.json"
            go_counts["go_pvp_constants"] = len(pv); go_counts["go_pvp_leagues"] = len(lg5)
        write("go/index.json", go_index)

    # type charts (lot 4b: only the GO chart so far; mainline charts come later)
    charts = {}
    for c in q("SELECT * FROM type_chart ORDER BY id"):
        if not okv("type_chart", rk(c["id"])):
            continue
        eff = collections.defaultdict(dict)
        for r in q("SELECT * FROM type_efficacy WHERE type_chart_id=? ORDER BY attacking_type, defending_type", c["id"]):
            if okv("type_efficacy", rk(c["id"], r["attacking_type"], r["defending_type"])):
                eff[r["attacking_type"]][r["defending_type"]] = r["factor"]
        charts[c["id"]] = {"id": c["id"], "note": c["note"], "games": [r["game_id"] for r in q("SELECT game_id FROM type_chart_game WHERE type_chart_id=? ORDER BY game_id", c["id"])],
                           "default_factor": 1, "efficacy": eff}
    write("type/charts.json", {"note": "facteurs ≠ 1 seulement (attaquant → défenseur) ; un couple absent vaut 1", "charts": charts})
    write("type/index.json", [{"id": t["id"], "generation": t["generation_id"], "names": names[("type", t["id"])]}
                              for t in q("SELECT * FROM type ORDER BY pokeapi_id")])
    glist = []
    present = collections.defaultdict(list)
    for fid, o in form_objs.items():
        for g in o["games"]:
            present[g].append(fid)
    for g in games:
        o = {**{k: g[k] for k in ("id", "kind", "generation_id", "base_game_id", "release_date", "platform", "pokeapi_version_group", "note")},
             "versions": versions[g["id"]], "languages": sorted(glang[g["id"]], key=lambda x: LANGS.index(x["language"]) if x["language"] in LANGS else 99),
             "forms_in_data": len(present[g["id"]])}
        glist.append(o)
        extra_g = {"shiny": shiny[g["id"]]} if g["id"] in shiny else {}
        if g["id"] in loc_games: extra_g["locations"] = len(loc_games[g["id"]])
        write(f"game/{g['id']}.json", {**o, **extra_g, "forms": sorted(present[g["id"]], key=lambda f: (int(f.split('-')[0]), f))})
    write("game/index.json", glist)

    write("meta/languages.json", [dict(r) for r in q("SELECT * FROM language ORDER BY sort_order")])
    srcs = [dict(r) for r in q("SELECT * FROM source ORDER BY tier, id")]
    docs = [dict(r) for r in q("SELECT * FROM source_document ORDER BY id")]
    write("meta/sources.json", {"sources": srcs, "documents": docs})
    log = [dict(r) for r in q("SELECT * FROM update_log ORDER BY id DESC")]
    for e in log:
        e["stats"] = json.loads(e["stats"]) if e["stats"] else None
    write("meta/changelog.json", log)
    summ = collections.defaultdict(dict)
    for r in q("SELECT table_name, status, n FROM v_verification_summary"):
        summ[r["table_name"]][r["status"]] = r["n"]
    write("meta/verification.json", {"by_table": summ, "discrepancies": db.execute("SELECT COUNT(*) FROM discrepancy").fetchone()[0],
                                     "statuses": {"game-data": "confirmé par extraction des jeux", "unanimous": "toutes les sources concordent",
                                                  "majority": "au moins 2 sources concordantes dont une de rang 1–2",
                                                  "single-source": "une seule source existe", "manual": "référentiel saisi et sourcé à la main"}})
    dv = meta["data_version"]
    asset = f"pokedata-{dv}.sqlite.gz"
    dl = {"data_version": dv, "url": f"https://github.com/{REPO}/releases/download/data-{dv}/{asset}",
          "release": f"https://github.com/{REPO}/releases/tag/data-{dv}"}
    write("download.json", dl)
    # ---------------------------------------------------------------- phase 5a: battle mechanics (constants, field effects, statuses, natures)
    def jv(v):
        try: return json.loads(v)
        except (TypeError, ValueError): return v
    def open_q(*tables):
        res = collections.defaultdict(list)
        for r in q("SELECT * FROM discrepancy WHERE rule='open' AND table_name IN (%s) ORDER BY id" % ",".join("?" * len(tables)), *tables):
            res[r["table_name"]].append({"row": json.loads(r["row_key"]), "claimed": jv(r["chosen_value"]), "sources": json.loads(r["alternatives"]), "note": r["note"]})
        return res
    bsnap = meta["data_version"]
    consts = collections.defaultdict(dict)
    for r in q("SELECT * FROM battle_constant ORDER BY game_id, key"):
        if okv("battle_constant", rk(r["game_id"], r["key"])):
            consts[r["game_id"]][r["key"]] = {"value": jv(r["value"]), **({"unit": r["unit"]} if r["unit"] else {}), **({"note": r["note"]} if r["note"] else {}),
                                              "status": status("battle_constant", rk(r["game_id"], r["key"]))}
    oq = open_q("battle_constant", "field_effect_modifier", "status_condition_effect", "type_efficacy", "nature")
    if consts:
        for g_, kv in consts.items():
            write(f"battle/constants/{g_}.json", {"game_id": g_, "constants": kv, "type_chart": next(iter(q("SELECT type_chart_id FROM type_chart_game WHERE game_id=?", g_)), [None])[0]})
        write("battle/constants.json", {"note": "constantes de combat par jeu ; valeur = nombre, texte de formule ou JSON ; les faits que moins de deux sources confirment ne sont pas publiés (voir open_questions)",
                                        "games": {g_: kv for g_, kv in sorted(consts.items())}, "open_questions": oq["battle_constant"]})
        fe = {}
        for r in q("SELECT * FROM field_effect ORDER BY kind, id"):
            if okv("field_effect", rk(r["id"])): fe[r["id"]] = {"id": r["id"], "kind": r["kind"], "modifiers": []}
        for r in q("SELECT * FROM field_effect_modifier ORDER BY field_effect_id, game_id, target"):
            if r["field_effect_id"] in fe and okv("field_effect_modifier", rk(r["field_effect_id"], r["game_id"], r["target"])):
                fe[r["field_effect_id"]]["modifiers"].append({"game_id": r["game_id"], "target": r["target"], "multiplier": r["multiplier"],
                                                              **({"note": r["note"]} if r["note"] else {})})
        for r in q("SELECT game_id, key, value FROM battle_constant WHERE key LIKE 'duration.%' OR key LIKE 'residual.%'"):
            fid = r["key"].split(".", 1)[1]
            fid = {"weather": None, "hail": "hail", "sandstorm": "sandstorm"}.get(fid, fid)
            if fid in fe and okv("battle_constant", rk(r["game_id"], r["key"])):
                fe[fid].setdefault("constants", {}).setdefault(r["game_id"], {})[r["key"]] = jv(r["value"])
        write("battle/field-effects.json", {"note": "multiplicateurs seulement dans modifiers ; durées et fractions de PV dans constants", "effects": list(fe.values()),
                                            "open_questions": oq["field_effect_modifier"]})
        st = {}
        for r in q("SELECT * FROM status_condition ORDER BY kind, id"):
            if okv("status_condition", rk(r["id"])): st[r["id"]] = {"id": r["id"], "kind": r["kind"], "names": names.get(("status_condition", r["id"]), {}), "effects": {}}
        for r in q("SELECT * FROM status_condition_effect ORDER BY status_id, game_id, key"):
            if r["status_id"] in st and okv("status_condition_effect", rk(r["status_id"], r["game_id"], r["key"])):
                st[r["status_id"]]["effects"].setdefault(r["game_id"], {})[r["key"]] = {"value": jv(r["value"]), **({"unit": r["unit"]} if r["unit"] else {})}
        write("battle/status.json", {"statuses": list(st.values()), "open_questions": oq["status_condition_effect"]})
        nat = []
        for r in q("SELECT * FROM nature ORDER BY id"):
            if okv("nature", rk(r["id"])): nat.append({"id": r["id"], "increased": r["increased"], "decreased": r["decreased"], "names": names.get(("nature", r["id"]), {})})
        write("battle/natures.json", {"note": "+10 % / -10 % sur la stat indiquée ; neutre = aucune", "natures": nat, "open_questions": oq["nature"]})
        # lot 5b: G-Max (ids réservés 20001–20033) et liens de variantes
        oq5b = open_q("move_variant_link", "move_effect_stat")
        oq.update(oq5b)
        gmax_rows = []
        for r in q("SELECT * FROM move WHERE kind='gmax' ORDER BY id"):
            if not okv("move", rk(r["id"])):
                continue
            forms = sorted({v["form_id"] for v in q("SELECT DISTINCT form_id FROM move_variant_link WHERE variant_move_id=? AND form_id IS NOT NULL", r["id"])})
            if r["id"] == 20016 and "826-gmax" not in forms:
                forms = sorted(set(forms) | {"826-gmax"})

            typ = next((mg["type_id"] for mg in q("SELECT type_id FROM move_game WHERE move_id=? ORDER BY game_id", r["id"])), None)
            power = next((mg["power"] for mg in q("SELECT power FROM move_game WHERE move_id=? AND game_id='sw'", r["id"])), None)
            gmax_rows.append({"id": r["id"], "slug": r["slug"], "type": typ, "power": power, "forms": forms,
                              "names": names[("move", str(r["id"]))]})
        write("battle/gmax.json", {"note": "33 capacités G-Max uniques (34 formes Gigamax : Salarsen amped et low-key partagent Choc G-Max). "
                                           "Identifiants 20001–20033 : plage réservée, hors numéros officiels 1–920 (PKHeX et les dumps n'en ont pas). "
                                           "Ce n'est pas une nouvelle table : les lignes sont dans move / move_game / move_variant_link (form_id obligatoire).",
                                   "id_range": {"from": 20001, "to": 20033}, "count": len(gmax_rows), "moves": gmax_rows,
                                   "open_questions": oq5b["move_variant_link"]})
        vlinks = []
        for r in q("SELECT * FROM move_variant_link ORDER BY kind, game_id, base_move_id, IFNULL(form_id,'')"):
            if okv("move_variant_link", rk(r["game_id"], r["base_move_id"], r["kind"], r["form_id"] or "")):
                e = {"game_id": r["game_id"], "base_move_id": r["base_move_id"], "variant_move_id": r["variant_move_id"], "kind": r["kind"]}
                if r["form_id"]:
                    e["form_id"] = r["form_id"]
                vlinks.append(e)
        from collections import Counter as _C
        write("battle/variants.json", {"note": "Liens base → Z typé ou exclusif (sm, usum), Max (sw), G-Max (sw, form_id obligatoire). "
                                               "Les deux Z exclusifs de Tonnerre (700 et 719) ne sont pas publiés : l'index unique et le CHECK (form_id interdit pour kind=z) interdisent de les stocker sans changer la structure.",
                                       "counts": dict(_C(v["kind"] for v in vlinks)), "links": vlinks,
                                       "open_questions": oq5b["move_variant_link"]})
        # lot 5e: structured effects of abilities and held items
        oq5e = open_q("ability_effect", "item_effect")
        def _eff(table, idcol):
            res = collections.defaultdict(list)
            for r in q(f"SELECT * FROM {table} ORDER BY {idcol}, id"):
                _cv = "" if r["condition_value"] is None else f"{r['condition_value']:g}"
                _cd = (r["condition_kind"] or "", r["condition_field_effect_id"] or "", r["condition_ref"] or "", _cv)
                key = (rk(r[idcol], r["game_id"], r["effect"], r["trigger"], r["target"], r["stat"] or "", r["type_id"] or "", r["status_id"] or "", r["field_effect_id"] or "", *_cd)
                       if table == "ability_effect" else
                       rk(r[idcol], r["game_id"], r["effect"], r["trigger"], r["target"], r["stat"] or "", r["type_id"] or "", r["status_id"] or "", *_cd))
                if not okv(table, key): continue
                e5 = {k: r[k] for k in ("game_id", "effect", "trigger", "target", "stat", "type_id", "status_id", "field_effect_id", "value", "unit") if k in r.keys() and r[k] is not None}
                if r["condition_kind"]:
                    e5["condition"] = {k2: r[c2] for k2, c2 in (("kind", "condition_kind"), ("field_effect_id", "condition_field_effect_id"), ("ref", "condition_ref"), ("value", "condition_value")) if r[c2] is not None}
                e5["status"] = status(table, key)
                res[r[idcol]].append(e5)
            return res
        ab_eff, it_eff = _eff("ability_effect", "ability_id"), _eff("item_effect", "item_id")
        if ab_eff or it_eff:
            ab_list = [{"id": r["id"], "slug": r["slug"], "names": names[("ability", str(r["id"]))], "effects": ab_eff[r["id"]]}
                       for r in q("SELECT * FROM ability ORDER BY id") if r["id"] in ab_eff]
            it_list = [{"id": r["id"], "slug": r["slug"], "category": r["category"], "names": names[("item", str(r["id"]))], "effects": it_eff[r["id"]]}
                       for r in q("SELECT * FROM item ORDER BY id") if r["id"] in it_eff]
            n_ab = db.execute("SELECT COUNT(*) FROM ability").fetchone()[0]
            vocab = "effets structurés (effect, trigger, target, stat, type_id, status_id, field_effect_id, value, unit) pour le jeu sv, avec une condition facultative (schéma 1.6.0) : condition = {kind, field_effect_id | ref | value} ; kind ∈ weather, terrain (field_effect_id), move_category (ref physical|special|status), effectiveness (ref super-effective|not-very-effective), move_type, holder_type (ref = type), species (ref = ids d'espèces séparés par des virgules), form, hp_at_most, hp_at_least (value = fraction des PV max), contact ; sans condition = toujours ; aucun texte de wiki ; seuls les effets confirmés par deux encyclopédies sur trois sont publiés ; ce qui ne tient pas dans ce vocabulaire n'a pas de ligne"
            write("battle/abilities.json", {"snapshot": bsnap, "game_id": "sv", "note": vocab,
                                            "counts": {"abilities_with_effects": len(ab_list), "abilities_total": n_ab, "effects": sum(len(a["effects"]) for a in ab_list),
                                                       "conditional_effects": sum(1 for a in ab_list for x in a["effects"] if "condition" in x)},
                                            "abilities": ab_list, "open_questions": oq5e["ability_effect"]})
            write("battle/items.json", {"snapshot": bsnap, "game_id": "sv", "note": vocab,
                                        "counts": {"items_with_effects": len(it_list), "effects": sum(len(a["effects"]) for a in it_list),
                                                   "conditional_effects": sum(1 for a in it_list for x in a["effects"] if "condition" in x)},
                                        "items": it_list, "open_questions": oq5e["item_effect"]})
            _b5e = {"abilities": "battle/abilities.json", "items": "battle/items.json"}
            _c5e = {"ability_effects": sum(len(a["effects"]) for a in ab_list), "abilities_with_effects": len(ab_list),
                    "item_effects": sum(len(a["effects"]) for a in it_list), "items_with_effects": len(it_list)}
        else:
            _b5e, _c5e = {}, {}
        # lot 5g : Pokemon Champions 1.3.0, regulation sets and the M-D roster (battle_format, battle_format_form)
        fmts = {}
        for r in q("SELECT * FROM battle_format ORDER BY game_id, start_date, id"):
            if okv("battle_format", rk(r["id"])):
                st_ = status("battle_format", rk(r["id"]))
                fmts[r["id"]] = {"id": r["id"], "game_id": r["game_id"], **{c: r[c] for c in ("start_date", "end_date") if r[c]},
                                 **(json.loads(r["rules"]) if r["rules"] else {}), **({"verification": st_} if st_ else {}), "forms": []}
        for r in q("SELECT f.*, s.species_id FROM battle_format_form f JOIN form s ON s.id = f.form_id ORDER BY f.format_id, s.species_id, f.form_id"):
            if r["format_id"] in fmts and okv("battle_format_form", rk(r["format_id"], r["form_id"])):
                fmts[r["format_id"]]["forms"].append({"form_id": r["form_id"], "species_id": r["species_id"], "allowed": bool(r["allowed"]),
                                                      "verification": status("battle_format_form", rk(r["format_id"], r["form_id"]))})
        if fmts:
            fq = [{"table": r["table_name"], "row": json.loads(r["row_key"]), "note": r["note"]}
                  for r in q("SELECT * FROM discrepancy WHERE table_name IN ('battle_format','battle_format_form') AND rule='open' ORDER BY id")]
            write("battle/formats.json", {"note": "règlements de Pokémon Champions (version 1.3.0) : dates confirmées par Bulbapedia et Serebii ; forms = liste du règlement M-D "
                                                  "(verification 'majority' = les deux sources, 'single-source' = une seule, avec un écart ouvert) ; aucune donnée de jeu extraite",
                                          "formats": list(fmts.values()), "open_questions": fq})
            _b5e = {**_b5e, "formats": "battle/formats.json"}
            _c5e = {**_c5e, "formats": len(fmts), "format_forms": sum(len(f_["forms"]) for f_ in fmts.values())}
        write("battle/index.json", {"files": {"constants": "battle/constants.json", "constants_game": "battle/constants/{game_id}.json", "field_effects": "battle/field-effects.json",
                                              "status": "battle/status.json", "natures": "battle/natures.json", "type_charts": "type/charts.json",
                                              "gmax": "battle/gmax.json", "variants": "battle/variants.json", **_b5e},
                                    "counts": {"constants": sum(len(v) for v in consts.values()), "games": len(consts), "field_effects": len(fe), "statuses": len(st), "natures": len(nat),
                                               "type_charts": len(charts), "gmax_moves": len(gmax_rows), "variant_links": len(vlinks), **_c5e},
                                    "open_questions": {k: len(v) for k, v in oq.items()}})
        go_counts.update({"battle_constants": sum(len(v) for v in consts.values()), "field_effects": len(fe), "status_conditions": len(st), "natures": len(nat)})

    # lot 5c-1: raid tiers and Tera bosses
    def _vst(table, k_):
        st_ = status(table, k_)
        return {"verification": st_} if st_ and st_ != "game-data" else {}
    rtiers, rboss, tera7, rden, rdist = [], [], [], [], []
    for r in q("SELECT * FROM raid_tier ORDER BY game_id, kind, tier"):
        k_ = rk(r["game_id"], r["tier"], r["kind"])
        if okv("raid_tier", k_):
            rtiers.append({"game_id": r["game_id"], "tier": r["tier"], "kind": r["kind"],
                           **{c: r[c] for c in ("boss_level", "boss_hp", "boss_cpm", "time_limit_s") if r[c] is not None},
                           **({"rules": json.loads(r["rules"])} if r["rules"] else {}), **_vst("raid_tier", k_)})
    for r in q("SELECT * FROM raid_boss ORDER BY id"):
        k_ = rk(r["id"])
        if not okv("raid_boss", k_):
            continue
        o = {"id": r["id"], "game_id": r["game_id"], "tier": r["tier"], "kind": r["kind"], "form_id": r["form_id"],
             "is_gigantamax": bool(r["is_gigantamax"]), "shiny_possible": r["shiny_possible"],
             **{c: r[c] for c in ("version_id", "location_id", "tera_type_id", "rate_pct", "start_at", "end_at") if r[c] is not None},
             **({"moves": json.loads(r["moves"])} if r["moves"] else {}),
             **({"extra": json.loads(r["extra"])} if r["extra"] else {}), **_vst("raid_boss", k_)}
        if r["kind"] == "max-raid" and r["tier"] == "event":
            rdist.append(o); continue
        if r["kind"] == "max-raid":
            rden.append(o); continue
        rboss.append(o)
        if r["tier"] == "7" and r["kind"] == "tera-raid":
            tera7.append(o)
    oq_raid = []
    for r in q("SELECT * FROM discrepancy WHERE table_name IN ('raid_tier','raid_boss') AND rule='open'"):
        oq_raid.append({"table": r["table_name"], "row": json.loads(r["row_key"]), "column": r["column_name"], "note": r["note"],
                        "values": [{"source": a.get("source"), "value": a.get("value")} for a in json.loads(r["alternatives"] or "[]")]})
    if rtiers:
        write("raid/tiers.json", {"note": "paliers max-raid, tera-raid, raids GO et Combats Max GO ; les faits d'une seule source ne sont pas publies",
                                  "tiers": rtiers, "open_questions": [o for o in oq_raid if o["table"] == "raid_tier"]})
    if rboss:
        write("raid/bosses.json", {"note": "boss Tera 1-6, distribution et 7 depuis PKHeX ; dates 7 uniquement si 2 sources s'accordent",
                                   "bosses": rboss, "open_questions": [o for o in oq_raid if o["table"] == "raid_boss"]})
        write("raid/tera7.json", {"note": "boss Tera 7 (Mightiest / redoutables) ; fenetres dans extra.windows quand plusieurs sont confirmees",
                                  "bosses": tera7})
    ndens = 0
    if rden:
        # lot 5c-2 : Sword/Shield dens, grouped by Serebii den number (den_table) ; Max Lair and crystals in their own lists
        grp, lair, crystal = {}, [], []
        for o in rden:
            ex = dict(o.get("extra") or {})
            slim = {c: o[c] for c in ("id", "form_id", "version_id", "rate_pct", "is_gigantamax", "shiny_possible", "moves", "verification") if c in o}
            if o["tier"] in ("lair", "crystal"):
                slim.update({k_: v_ for k_, v_ in ex.items() if k_ in ("level", "ability", "flawless_ivs", "dynamax_level", "gender", "shiny")})
                if "location_id" in o: slim["location_id"] = o["location_id"]
                (lair if o["tier"] == "lair" else crystal).append(slim)
                continue
            g_ = grp.setdefault(ex["den_table"], {"den": ex["den_table"], "game_id": o["game_id"], "pool": ex.get("pool"),
                                                  "location_ids": ex.get("locations") or ([o["location_id"]] if "location_id" in o else []), "bosses": []})
            slim["stars"] = int(o["tier"])
            slim.update({k_: v_ for k_, v_ in ex.items() if k_ in ("ability", "flawless_ivs", "dynamax_level")})
            g_["bosses"].append(slim)
        dens = [grp[k_] for k_ in sorted(grp)]
        ndens = len(dens)
        write("raid/dens.json", {"note": "antres Dynamax d'Epee/Bouclier (Zone Sauvage, Ile Isolarmure, Couronneige) ; especes, formes, etoiles et Gigamax depuis PKHeX ; "
                                         "taux et lieux publies seulement quand Serebii et Bulbapedia s'accordent ; Antres Dynamax (Max Lair) et cristaux depuis PKHeX",
                                 "dens": dens, "max_lair": lair, "crystals": crystal,
                                 "open_questions": [o for o in oq_raid if o["table"] == "raid_boss" and o["row"] and o["row"][0] == "den"]})
    ndist = 0
    if rdist:
        ev_ = collections.defaultdict(list)
        for o in rdist:
            ex = dict(o.get("extra") or {})
            slim = {c: o[c] for c in ("id", "form_id", "version_id", "is_gigantamax", "shiny_possible", "moves", "verification") if c in o}
            slim.update({k_: v_ for k_, v_ in ex.items() if k_ in ("level", "ability", "flawless_ivs", "dynamax_level", "shiny")})
            ev_[ex["event_index"]].append(slim)
        ndist = len(ev_)
        write("raid/distribution.json", {"note": "antres de distribution d'Epee/Bouclier (PKHeX EncounterStatic8ND, tables Dist_SW et Dist_SH) : un evenement = event_index ; version_id absent = Epee et Bouclier ; "
                                                 "ni dates, ni etoiles, ni taux (absents des donnees du jeu) ; moves = identifiants de capacites de la serie principale",
                                         "game_id": "sw", "tier": "event", "events": [{"event_index": k_, "bosses": ev_[k_]} for k_ in sorted(ev_)]})
    if rtiers or rboss:
        write("raid/index.json", {"files": {"tiers": "raid/tiers.json", "bosses": "raid/bosses.json", "tera7": "raid/tera7.json", "dens": "raid/dens.json", "go_raids": "go/raids.json",
                                            **({"distribution": "raid/distribution.json"} if rdist else {})},
                                  "counts": {"tiers": len(rtiers), "bosses": len(rboss), "tera7": len(tera7), "den_tables": ndens, "den_bosses": len(rden),
                                             **({"distribution_events": ndist, "distribution_bosses": len(rdist)} if rdist else {})}})
    # phase 6 (cartes, liens seulement) : map/{game_id}.json pour les jeux des lots déjà traités
    MAP_GAMES = ["rb", "y", "gs", "c", "rs", "e", "frlg", "dp", "pt", "hgss",   # lot 6a
                 "bw", "b2w2", "xy", "oras", "sm", "usum", "lgpe",   # lot 6b
                 "sw", "swisle", "swcrown", "bdsp", "la",   # lot 6c
                 "sv", "svmask", "svdisk", "za", "zadlc"]   # lot 6d
    links_by_loc = collections.defaultdict(list)
    nlinks = 0
    for r in q("SELECT * FROM location_link ORDER BY location_id, source_id, kind, language_id, url"):
        if not okv("location_link", rk(r["id"])):
            continue
        links_by_loc[r["location_id"]].append({"source_id": r["source_id"], "kind": r["kind"], "language_id": r["language_id"], "url": r["url"],
                                               **({"game_id": r["game_id"]} if r["game_id"] else {}), **({"title": r["title"]} if r["title"] else {}),
                                               "checked_at": r["checked_at"]})
        nlinks += 1
    map_open = collections.defaultdict(list)
    for r in q("SELECT row_key, note FROM discrepancy WHERE table_name='location_link' AND rule='open'"):
        k_ = json.loads(r["row_key"])
        if len(k_) == 3 and k_[0] == "location":
            map_open[k_[1]].append({"source_id": k_[2], "note": r["note"]})
    # lot 6e: reference maps (game_map) and positions (map_position) -> "maps" and per-location "positions"
    maps_by_game = collections.defaultdict(list)
    for r in q("SELECT * FROM game_map ORDER BY id"):
        if okv("game_map", rk(r["id"])):
            maps_by_game[r["game_id"]].append({k: r[k] for k in ("id", "source_id", "url", "width_px", "height_px", "coord_system", "retrieved_at", "note",
                                                                    "parent_map_id", "layer_kind", "layer_order", "origin_x", "origin_z", "units_per_px") if r[k] is not None})   # 1.11.0: layers and reference frame
    pos_by_loc = collections.defaultdict(list)
    for r in q("SELECT p.*, m.game_id FROM map_position p JOIN game_map m ON m.id = p.map_id ORDER BY p.map_id, p.location_id"):
        if okv("map_position", rk(r["map_id"], r["location_id"], r["area_id"])):
            pos_by_loc[(r["game_id"], r["location_id"])].append({"map_id": r["map_id"], **({"area_id": r["area_id"]} if r["area_id"] else {}),
                                                                  **({"x": r["x"], "y": r["y"]} if r["x"] is not None else {}), **({"z": r["z"]} if r["z"] is not None else {}),
                                                                  **({"shape": json.loads(r["shape"])} if r["shape"] else {})})
    map_index = []
    for g in MAP_GAMES:
        lids = [r["location_id"] for r in q("SELECT location_id FROM location_game WHERE game_id=? ORDER BY location_id", g)]
        if not lids:
            continue
        locs_ = [{"location_id": l, "links": [x for x in links_by_loc.get(l, []) if x.get("game_id") in (None, g)],
                  **({"positions": pos_by_loc[(g, l)]} if pos_by_loc.get((g, l)) else {}),
                  **({"unresolved": unr} if (unr := [u for u in map_open.get(l, []) if not u["source_id"].startswith("serebii-interactive-") or u["source_id"] == f"serebii-interactive-{g}"]) else {})} for l in lids]
        nl = sum(len(x["links"]) for x in locs_)
        npos = sum(len(x.get("positions", [])) for x in locs_)
        write(f"map/{g}.json", {"game_id": g, "note": "liens vérifiés vers les pages des lieux (Bulbapedia, Serebii Pokéarth, Poképédia) : HTTP 200 sans redirection, "
                                                     "correspondance confirmée par deux sources sur trois ; aucune image ni texte de wiki ; unresolved = source sans lien publié",
                                 **({"maps": maps_by_game[g], "maps_note": "carte de référence (lien seulement, aucune image) ; positions = coordonnées sur cette carte, dans son coord_system"} if maps_by_game.get(g) else {}),
                                 "locations": locs_})
        map_index.append({"game_id": g, "file": f"map/{g}.json", "locations": len(lids), "locations_with_link": sum(1 for x in locs_ if x["links"]), "links": nl,
                          **({"maps": len(maps_by_game[g]), "positions": npos} if maps_by_game.get(g) else {})})
    if map_index:
        write("map/index.json", {"note": "phase 6, liens seulement ; un fichier par jeu traité", "games": map_index})
    counts = {"species": len(index), "forms": len(form_objs), "abilities": len(alist), "games": len(glist),
              "translations": db.execute("SELECT COUNT(*) FROM translation").fetchone()[0],
              "evolution_chains": len(clist), "evolutions": sum(len(v) for v in chains.values()), "items": len(ilist), "item_game": db.execute("SELECT COUNT(*) FROM item_game").fetchone()[0], "form_held_items": n_held,
              "pokedexes": len(dlist), "pokedex_entries": sum(d["count"] for d in dlist),
              "moves": len(mlist), "move_game": db.execute("SELECT COUNT(*) FROM move_game").fetchone()[0],
              "machines": db.execute("SELECT COUNT(*) FROM machine").fetchone()[0],
              "learnset_forms": len(lsets), "learnset_rows": nls,
              "locations": len(locs), "location_games": len(loc_games), "encounters": nenc,
              "availability_rows": sum(len(x) for sp in avail.values() for f in sp.values() for x in f.values()), "raid_tiers": len(rtiers), "raid_bosses": len(rboss), "raid_tera7": len(tera7), "raid_dens": ndens, "raid_den_bosses": len(rden), "location_links": nlinks, "map_games": len(map_index), **go_counts, **({"battle_formats": _c5e["formats"], "battle_format_forms": _c5e["format_forms"]} if _c5e.get("formats") else {})}
    write("index.json", {"api_version": "v1", "schema_version": meta["schema_version"], "data_version": dv,
                         "generated_at": meta["generated_at"], "license": {"code": "MIT", "notice": meta["license_notice"]},
                         "counts": counts, "download": dl,
                         "endpoints": {k: f"{PAGES}/api/v1/{v}" for k, v in {
                             "pokemon_index": "pokemon/index.json", "pokemon": "pokemon/{id}.json", "form": "form/{form_id}.json",
                             "ability_index": "ability/index.json", "ability": "ability/{id}.json", "types": "type/index.json",
                             "game_index": "game/index.json", "game": "game/{game_id}.json", "search": "search/{lang}.json",
                             "evolution_index": "evolution/index.json", "evolution_chain": "evolution/{chain_id}.json",
                             "item_index": "item/index.json", "item": "item/{id}.json",
                             "pokedex_index": "pokedex/index.json", "pokedex": "pokedex/{pokedex_id}.json",
                             "move_index": "move/index.json", "move": "move/{id}.json", "machines": "machine/{game_id}.json",
                             "learnset": "learnset/{form_id}.json",
                             "location_index": "location/index.json", "locations": "location/{game_id}.json",
                             "pokemon_locations": "pokemon/{id}/locations.json",
                             "go_index": "go/index.json", "go_pokemon": "go/pokemon.json", "pokemon_go": "pokemon/{id}/go.json",
                             "pokemon_go_cp": "pokemon/{id}/go-cp.json", "go_moves": "go/moves.json", "go_move": "go/move/{id}.json",
                             "go_cpm": "go/cpm.json", "go_trade": "go/trade.json", "go_raids": "go/raids.json", "go_pvp": "go/pvp.json", "go_releases": "go/releases.json", "go_costumes": "go/costumes.json", "go_mega_levels": "go/mega-levels.json", "go_max_moves": "go/max-moves.json", "go_max_forms": "go/max-forms.json", "go_seasons": "go/seasons.json", "go_cups": "go/cups.json", "go_cup_schedule": "go/cup-schedule.json", "type_charts": "type/charts.json",
                             "battle_index": "battle/index.json", "battle_constants": "battle/constants.json", "battle_constants_game": "battle/constants/{game_id}.json", "battle_constants_go_pvp": "battle/constants/go-pvp.json",
                             "battle_field_effects": "battle/field-effects.json", "battle_status": "battle/status.json", "battle_natures": "battle/natures.json",
                             "battle_gmax": "battle/gmax.json", "battle_formats": "battle/formats.json", "battle_variants": "battle/variants.json", "battle_abilities": "battle/abilities.json", "battle_items": "battle/items.json",
                             "raid_index": "raid/index.json", "raid_tiers": "raid/tiers.json", "raid_bosses": "raid/bosses.json", "raid_tera7": "raid/tera7.json", "raid_dens": "raid/dens.json", "raid_distribution": "raid/distribution.json", "map_index": "map/index.json", "map": "map/{game_id}.json",
                             "sources": "meta/sources.json", "changelog": "meta/changelog.json", "verification": "meta/verification.json",
                             "languages": "meta/languages.json", "download": "download.json"}.items()}})
    if (ROOT / "docs").exists():
        for p in (ROOT / "docs").iterdir():
            if p.is_file():
                shutil.copy(p, SITE / p.name)
    n = sum(1 for _ in API.rglob("*.json"))
    print(f"{API}: {n} files, {sum(p.stat().st_size for p in API.rglob('*.json')) // 1024} KiB")


if __name__ == "__main__":
    main()
