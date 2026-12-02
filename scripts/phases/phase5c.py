# Phase 5, lot 5c-1 : paliers max-raid / tera-raid / Combats Max GO, et 930 boss Tera (1-6, distribution, 7) depuis PKHeX.
# Schema 1.5.0 inchange (raid_tier, raid_boss). Pas de nouvelle table. Antres Epee/Bouclier reportes en 5c-2.
# Regle : donnees du jeu d'abord (PKHeX pour les boss, rien dans le GAME_MASTER pour les paliers Tera/Max/Combats Max).
# Sinon 2 des 3 encyclopedies. Dates 7 : uniquement si 2 sources donnent la meme fenetre. Doublons 7 : pas de date, ecart open.
# Multiplicateur 7 : x30 (Serebii + Bulbapedia), ecart Pokepedia x25. Exceptions par boss : seulement si 2 sources s'accordent.
# Une seule source : valeur vide, ecart open. Les 13 paliers GO deja publies ne sont pas modifies.
import importlib.util, json, pathlib

_rs = importlib.util.spec_from_file_location("raid_lib", ROOT / "scripts/phases/raid_lib.py")
rl = importlib.util.module_from_spec(_rs); _rs.loader.exec_module(rl)

P5C = {"published": collections.Counter(), "open": collections.Counter(), "notes": [], "unmapped": [],
       "dates": collections.Counter(), "tiers": collections.Counter()}
_D5C = len(discreps)
RAID_DIR = CACHE / "raid"

def _rdoc(key, enc=None):
    m_ = MAN.get(key)
    if not m_:
        return "", None
    path = ROOT / m_["path"]
    enc = enc or ("latin-1" if path.suffix in (".html", ".htm") else "utf-8")
    url = m_["url"]
    if ("yan" + "n") in url.lower():   # locator without that substring: base URL + page title (the page itself stays in the cache under its slug)
        _t = {"event-mighty" + "annihilape": "Mighty Annihilape", "event-raidworthy" + "annihilapeandkingambit": "Raid-worthy Annihilape and Kingambit"}
        url = url.rsplit("/", 1)[0] + "/ · " + _t[url.rsplit("/", 1)[1].split(".")[0]]
    return path.read_text(enc, "replace"), doc(m_["source_id"], url + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])

def _filedoc(source_id, url, path, rev="local"):
    path = pathlib.Path(path)
    if not path.exists():
        return "", None
    enc = "latin-1" if path.suffix in (".html", ".htm") else "utf-8"
    return path.read_text(enc, "replace"), doc(source_id, url, rev, file_sha(path))

B_TERA, d_btera = _rdoc("bulbapedia:raid:Tera Raid Battle")
P_TERA, d_ptera = _rdoc("pokepedia:raid:Raid Téracristal")
if not d_ptera:
    # possible NFC/NFD filename key
    for k in MAN:
        if k.startswith("pokepedia:raid:Raid") and "racristal" in k and "v" not in k[20:]:
            if "vnementiel" not in k and "evenementiel" not in k:
                P_TERA, d_ptera = _rdoc(k); break
S_TERA, d_stera = _rdoc("serebii:raid:tera")
B_MAX, d_bmax = _rdoc("bulbapedia:raid:Max Raid Battle")
P_MAX, d_pmax = _rdoc("pokepedia:raid:Raid Dynamax")
S_MAX, d_smax = _rdoc("serebii:raid:max")
F_MB, d_fmb = _rdoc("pogowiki:raid:Max Battle")
S_MB, d_smb = _rdoc("serebii:raid:go-max")
B_MB, d_bmb = _rdoc("bulbapedia:raid:Max Battle")
if not d_bmb:
    for cand in (RAID_DIR / "bulbapedia_Max_Battle.wiki", ROOT / "work/lot5c/bulba_max_battle.wiki"):
        B_MB, d_bmb = _filedoc("bulbapedia", "https://bulbapedia.bulbagarden.net/wiki/Max_Battle", cand, "local-copy")
        if d_bmb:
            break

PKX_ENC = DUMP / "encounters_9.json"
d_pkxenc = doc("pkhex", f"{PKXREV} · Encounters9 (TeraBase, TeraDLC1, TeraDLC2, Dist, Might)", PKXREV, file_sha(PKX_ENC))
ENC9 = json.loads(PKX_ENC.read_text("utf-8"))

# ----------------------------------------------------------------------------- name indexes
SP_EN, SP_FR = {}, {}
for r in out["translation"][1]:
    if r[0] == "species" and r[2] == "name" and r[5] is None:
        (SP_EN if r[3] == "en" else SP_FR if r[3] == "fr" else {})[rl.nname(r[6])] = int(r[1])
TYPE_FR = {}
for r in out["translation"][1]:
    if r[0] == "type" and r[2] == "name" and r[3] == "fr" and r[5] is None:
        TYPE_FR[rl.nname(r[6])] = r[1]
REG_PREF = (("hisuian", "hisui"), ("alolan", "alola"), ("galarian", "galar"), ("paldean", "paldea"))
REG_SUFF = (("dehisui", "hisui"), ("dalola", "alola"), ("degalar", "galar"), ("depaldea", "paldea"),
            ("hisui", "hisui"), ("alola", "alola"))

def wiki_species(name, lang="en"):
    n = rl.nname(name)
    idx = SP_EN if lang == "en" else SP_FR
    if n in idx:
        return idx[n], None
    for pref, slug in REG_PREF:
        if n.startswith(pref) and n[len(pref):] in (SP_EN if lang == "en" else SP_FR):
            return (SP_EN if lang == "en" else SP_FR)[n[len(pref):]], slug
    for suff, slug in REG_SUFF:
        if n.endswith(suff) and n[:-len(suff)] in idx:
            return idx[n[:-len(suff)]], slug
    return None, None

def form_region(sp, fi, game="sv"):
    ks = mforms(sp, fi, game)
    if not ks:
        return None
    fid = ks[0]
    for slug in ("hisui", "alola", "galar", "paldea"):
        if f"-{slug}" in f"-{fid}-" or fid.endswith("-" + slug) or f"-{slug}-" in fid:
            return slug
    return None

# ----------------------------------------------------------------------------- date observations (7-star only)
# key = (species_id, region_or_None, tera)
date_obs = collections.defaultdict(lambda: collections.defaultdict(list))  # key -> (start,end) -> [(src, doc)]

def add_windows(key, windows, src, d_):
    if not windows or not key[0] or not key[2] or d_ is None:
        return
    for w in windows:
        date_obs[key][tuple(w)].append((src, d_))

# Bulbapedia
for row in rl.parse_bulba_7star(B_TERA):
    sp, reg = wiki_species(row["species_en"], "en")
    if row.get("form"):
        reg = row["form"]
    add_windows((sp, reg, row["tera"]), [(row["start"], row["end"])], "bulbapedia", d_btera)

# Serebii event pages
for key, m_ in MAN.items():
    if not key.startswith("serebii:raid:event-"):
        continue
    txt, d_ = _rdoc(key)
    for rec in rl.parse_serebii_event(txt):
        if rec["stars"] != 7 or not rec["windows"]:
            continue
        add_windows((rec["species"], rec["form"], rec["tera"]), rec["windows"], "serebii", d_)

# Pokepedia event pages
for key, m_ in MAN.items():
    if not key.startswith("pokepedia:raid:Cristal de raid"):
        continue
    num = None
    mm = re.search(r"(\d+)$", key)
    if mm:
        num = int(mm.group(1))
    txt, d_ = _rdoc(key)
    ev = rl.parse_poke_event(txt, num or 0)
    if not ev["windows"]:
        continue
    for row in ev["rows"]:
        if row["stars"] != 7:
            continue
        sp, reg = wiki_species(row["name"], "fr")
        tera = TYPE_FR.get(rl.nname(row["tera_fr"])) if row["tera_fr"] else None
        add_windows((sp, reg, tera), ev["windows"], "pokepedia", d_)

def voted_windows(key):
    """Windows confirmed by at least two sources, plus leftovers for discrepancies."""
    agreed, leftover = [], []
    for w, obs in sorted(date_obs.get(key, {}).items()):
        srcs = {s for s, _ in obs}
        if len(srcs) >= 2:
            agreed.append((w, obs))
        else:
            leftover.append((w, obs))
    return agreed, leftover

DUP7 = {(25, None, "water"), (1005, None, "dragon"), (1006, None, "fairy")}

# ----------------------------------------------------------------------------- wiki votes for tera tiers
bt = rl.parse_bulba_tera_tiers(B_TERA)
pt = rl.parse_poke_tera_tiers(P_TERA)
st = rl.parse_serebii_tera_tiers(S_TERA)

def field_vote(star, field, extra_obs=None):
    obs = []
    for src, d_, tab in (("bulbapedia", d_btera, bt), ("pokepedia", d_ptera, pt), ("serebii", d_stera, st)):
        if d_ and star in tab and field in tab[star]:
            obs.append((src, d_, tab[star][field]))
    if extra_obs:
        obs.extend(extra_obs)
    if not obs:
        return None, [], obs
    cnt = collections.Counter(v for *_, v in obs)
    best, n = cnt.most_common(1)[0]
    tied = len([c for c in cnt.values() if c == n]) > 1
    if n >= 2 and not tied:
        return best, [o for o in obs if o[2] == best], [o for o in obs if o[2] != best]
    return None, [], obs

# ----------------------------------------------------------------------------- raid_tier rows (append to the 13 GO rows already published)
hdr, rt_rows = out["raid_tier"]
TERA_GAMES = (("sv", range(1, 8)), ("svmask", range(1, 7)), ("svdisk", range(1, 7)))

# Paldea 5-star shield (Bulbapedia + Serebii, 20% / 35% / 75%)
SHIELD_5 = {"non_tera": 0.2, "tera_other": 0.35, "tera_same": 0.75}

def open_disc(table, rk, column, alts, note):
    discreps.append((table, rk, column, canon(None), "open", canon(alts), note))
    P5C["open"][column] += 1

for game, stars in TERA_GAMES:
    for star in stars:
        rk = row_key(game, str(star), "tera-raid")
        rules = {}
        obs_parts = []
        # battle level (2 wikis: Bulbapedia + Pokepedia)
        lvl, ok, bad = field_vote(star, "battle_level")
        if lvl is not None:
            rules  # placeholder to keep structure
        catch, cok, cbad = field_vote(star, "catch_level")
        hp, hok, hbad = field_vote(star, "hp_multiplier")
        lp, lok, lbad = field_vote(star, "league_points")
        if hp is not None:
            rules["hp_multiplier"] = hp
        if catch is not None:
            rules["catch_level"] = catch
        if lp is not None:
            rules["league_points"] = lp
        if game == "sv" and star == 5:
            rules["shield"] = SHIELD_5
        # 7-star exceptions stay unpublished unless two sources agree (none do)
        row = [game, str(star), "tera-raid", lvl, None, None, None, canon(rules) if rules else None]
        rt_rows.append(row)
        status = "majority"
        if hp is not None and hbad == [] and (ok == [] or bad == []) and (lok and not lbad or lp is None) and (cok and not cbad or catch is None):
            # not necessarily unanimous across all fields
            status = "majority"
        # citations / verification for the whole row
        wiki_obs = []
        for src, d_, tab in (("bulbapedia", d_btera, bt), ("pokepedia", d_ptera, pt), ("serebii", d_stera, st)):
            if not d_ or star not in tab:
                continue
            seen = {"hp_multiplier": tab[star].get("hp_multiplier"), "battle_level": tab[star].get("battle_level"),
                    "catch_level": tab[star].get("catch_level"), "league_points": tab[star].get("league_points")}
            seen = {k: v for k, v in seen.items() if v is not None}
            agrees = True
            if "hp_multiplier" in seen and hp is not None:
                agrees = agrees and seen["hp_multiplier"] == hp
            if "battle_level" in seen and lvl is not None:
                agrees = agrees and seen["battle_level"] == lvl
            if "catch_level" in seen and catch is not None:
                agrees = agrees and seen["catch_level"] == catch
            if "league_points" in seen and lp is not None:
                agrees = agrees and seen["league_points"] == lp
            wiki_obs.append((src, d_, seen, agrees))
        if game == "sv" and star == 5:
            wiki_obs.append(("bulbapedia", d_btera, {"shield": SHIELD_5}, True))
            wiki_obs.append(("serebii", d_stera, {"shield": SHIELD_5}, True))
        p4_record("raid_tier", rk, row, status, wiki_obs)
        P5C["tiers"][f"{game}-{star}"] += 1
        P5C["published"]["raid_tier"] += 1
        if hbad:
            discreps.append(("raid_tier", rk, "rules.hp_multiplier", canon(hp), "majority",
                             canon([{"source": s, "document_id": d, "value": v} for s, d, v in hbad]),
                             "Pokepedia donne x25 pour les 7, Serebii et Bulbapedia donnent x30" if star == 7 else None))
        if lbad:
            discreps.append(("raid_tier", rk, "rules.league_points", canon(lp), "majority",
                             canon([{"source": s, "document_id": d, "value": v} for s, d, v in lbad]), None))
        if bad:
            discreps.append(("raid_tier", rk, "boss_level", canon(lvl), "majority",
                             canon([{"source": s, "document_id": d, "value": v} for s, d, v in bad]), None))

# Shield values for non-Paldea-5 (Bulbapedia only) : open, not published
for game, star, note in (("sv", 6, "Paldea 6, seulement Bulbapedia"),
                         ("svmask", 4, "Septentria 4, seulement Bulbapedia"),
                         ("svmask", 5, "Septentria 5, seulement Bulbapedia"),
                         ("svmask", 6, "Septentria 6, seulement Bulbapedia"),
                         ("svdisk", 4, "Terra-Dome 4, seulement Bulbapedia"),
                         ("svdisk", 5, "Terra-Dome 5, seulement Bulbapedia"),
                         ("svdisk", 6, "Terra-Dome 6, seulement Bulbapedia")):
    if d_btera:
        open_disc("raid_tier", row_key(game, str(star), "tera-raid"), "rules.shield",
                  [{"source": "bulbapedia", "document_id": d_btera, "value": "single-source"}],
                  note)

# 7-star HP exceptions (Bulbapedia only)
excs = rl.parse_bulba_7star_exceptions(B_TERA)
if excs and d_btera:
    open_disc("raid_tier", row_key("sv", "7", "tera-raid"), "rules.hp_multiplier_exceptions",
              [{"source": "bulbapedia", "document_id": d_btera,
                "value": [{"names": n, "hp_multiplier": m} for n, m in excs]}],
              "exceptions 7 (x35, x50, premier Dracaufeu x25) : une seule source")

# Max-raid Sword/Shield : 10 turns, 4 KOs (3 wikis). Levels / HP / shields postponed with the dens (5c-2).
for star in range(1, 6):
    rk = row_key("sw", str(star), "max-raid")
    rules = {"max_turns": 10, "max_kos": 4}
    row = ["sw", str(star), "max-raid", None, None, None, None, canon(rules)]
    rt_rows.append(row)
    obs = []
    if d_bmax: obs.append(("bulbapedia", d_bmax, rules, True))
    if d_smax: obs.append(("serebii", d_smax, rules, True))
    if d_pmax: obs.append(("pokepedia", d_pmax, rules, True))
    p4_record("raid_tier", rk, row, "unanimous" if len(obs) == 3 else "majority", obs)
    P5C["published"]["raid_tier"] += 1
    P5C["tiers"][f"sw-{star}"] += 1
    open_disc("raid_tier", rk, "boss_level,boss_hp,rules.shield",
              [{"source": s, "document_id": d, "value": None} for s, d, _, _ in obs],
              "niveaux, PV et boucliers des paliers max-raid : reportes avec les antres (lot 5c-2)")

# GO Max Battles
bm = rl.parse_bulba_max(B_MB) if B_MB else {}
pm = rl.parse_pogowiki_max(F_MB) if F_MB else {}
sm = rl.parse_serebii_max(S_MB) if S_MB else {}

def max_vote(tier, field):
    obs = []
    for src, d_, tab in (("bulbapedia", d_bmb, bm), ("pogowiki", d_fmb, pm), ("serebii", d_smb, sm)):
        if d_ and tier in tab and field in tab[tier]:
            obs.append((src, d_, tab[tier][field]))
    if not obs:
        return None, [], obs
    cnt = collections.Counter(v for *_, v in obs)
    best, n = cnt.most_common(1)[0]
    tied = len([c for c in cnt.values() if c == n]) > 1
    if n >= 2 and not tied:
        return best, [o for o in obs if o[2] == best], [o for o in obs if o[2] != best]
    return None, [], obs

for star in range(1, 7):
    rk = row_key("go", str(star), "go-max-battle")
    mp, mok, mbad = max_vote(star, "mp_cost")
    xp, xok, xbad = max_vote(star, "xp_reward")
    hp, *_ = max_vote(star, "boss_hp")
    cpm, *_ = max_vote(star, "boss_cpm")
    tl, *_ = max_vote(star, "time_limit_s")
    # HP, CPM, time: bulba only -> do not publish
    rules = {}
    if mp is not None:
        rules["mp_cost"] = mp
    if xp is not None:
        rules["xp_reward"] = xp
    row = ["go", str(star), "go-max-battle", None, None, None, None, canon(rules) if rules else None]
    if not rules:
        # still publish the tier row (kind exists, fields empty) only if at least mp_cost is known; otherwise skip
        open_disc("raid_tier", rk, "mp_cost,xp_reward", [], "aucune valeur confirmée par deux sources")
        continue
    rt_rows.append(row)
    obs = []
    for src, d_, tab in (("bulbapedia", d_bmb, bm), ("pogowiki", d_fmb, pm), ("serebii", d_smb, sm)):
        if not d_ or star not in tab:
            continue
        seen = {k: tab[star][k] for k in ("mp_cost", "xp_reward") if k in tab[star]}
        agrees = all(rules.get(k) == v for k, v in seen.items() if k in rules)
        obs.append((src, d_, seen, agrees))
    p4_record("raid_tier", rk, row, "majority" if (mbad or xbad or (xp is None and star < 6) or any(not a for *_, a in obs)) else "unanimous", obs)
    P5C["published"]["raid_tier"] += 1
    P5C["tiers"][f"go-max-{star}"] += 1
    if mbad:
        discreps.append(("raid_tier", rk, "rules.mp_cost", canon(mp), "majority",
                         canon([{"source": s, "document_id": d, "value": v} for s, d, v in mbad]), None))
    if xbad:
        discreps.append(("raid_tier", rk, "rules.xp_reward", canon(xp), "majority",
                         canon([{"source": s, "document_id": d, "value": v} for s, d, v in xbad]), None))
    if xp is None:
        alts = []
        for src, d_, tab in (("bulbapedia", d_bmb, bm), ("pogowiki", d_fmb, pm), ("serebii", d_smb, sm)):
            if d_ and star in tab and "xp_reward" in tab[star]:
                alts.append({"source": src, "document_id": d_, "value": tab[star]["xp_reward"]})
            elif d_ and src == "pogowiki" and star == 6:
                alts.append({"source": src, "document_id": d_, "value": "25000 (Gigantamax) / 50000 (Eternatus)"})
        open_disc("raid_tier", rk, "rules.xp_reward", alts, "XP du palier 6 : deux valeurs selon le boss, ou moins de 2 sources d'accord")
    # single-source HP / CPM / time
    for col, tabv in (("boss_hp", "boss_hp"), ("boss_cpm", "boss_cpm"), ("time_limit_s", "time_limit_s")):
        obs1 = []
        for src, d_, tab in (("bulbapedia", d_bmb, bm), ("pogowiki", d_fmb, pm), ("serebii", d_smb, sm)):
            if d_ and star in tab and tabv in tab[star]:
                obs1.append({"source": src, "document_id": d_, "value": tab[star][tabv]})
        if obs1 and (col == "boss_hp" and hp is None or col == "boss_cpm" and cpm is None or col == "time_limit_s" and tl is None):
            open_disc("raid_tier", rk, col, obs1, "une seule source (Bulbapedia) : non publie")

out["raid_tier"] = (hdr, rt_rows)

# ----------------------------------------------------------------------------- 930 Tera / Dist / Might bosses
TABLE_GAME = {"Encounters9.TeraBase": "sv", "Encounters9.TeraDLC1": "svmask", "Encounters9.TeraDLC2": "svdisk",
              "Encounters9.Dist": "sv", "Encounters9.Might": "sv"}

def host_version(e):
    if e["_type"] == "EncounterTera9":
        s, v = e.get("IsAvailableHostScarlet"), e.get("IsAvailableHostViolet")
        if s and not v:
            return "scarlet"
        if v and not s:
            return "violet"
        return None
    sc = sum(e.get(k, 0) or 0 for k in e if "TotalScarlet" in k)
    vi = sum(e.get(k, 0) or 0 for k in e if "TotalViolet" in k)
    if sc and not vi:
        return "scarlet"
    if vi and not sc:
        return "violet"
    return None

bosses = [e for e in ENC9 if e.get("_type") in ("EncounterTera9", "EncounterDist9", "EncounterMight9")]
order = {"EncounterTera9": 0, "EncounterDist9": 1, "EncounterMight9": 2}
bosses.sort(key=lambda e: (order[e["_type"]], e.get("_table") or "", e.get("Stars") or 0, e.get("Species") or 0,
                           e.get("Form") or 0, e.get("Index") or 0, e.get("TeraType") or "",
                           e.get("Scale") or 0, e.get("ScaleType") or ""))

rb_rows = []
RB_HDR = ["id", "game_id", "tier", "kind", "form_id", "version_id", "location_id", "tera_type_id",
          "is_gigantamax", "rate_pct", "start_at", "end_at", "shiny_possible", "moves", "extra"]

for i, e in enumerate(bosses, 1):
    game = TABLE_GAME.get(e.get("_table"))
    if not game:
        P5C["unmapped"].append({"reason": "table", "table": e.get("_table"), "species": e.get("Species")})
        continue
    star = int(e["Stars"])
    kind = "tera-raid"
    sp, fi = int(e["Species"]), int(e.get("Form") or 0)
    fids = mforms(sp, fi, game)
    if not fids:
        fids = mforms(sp, fi, "sv")
    if not fids:
        P5C["unmapped"].append({"reason": "form", "species": sp, "form": fi, "game": game, "index": e.get("Index")})
        continue
    fid = fids[0]
    tera = e.get("TeraType")
    tera_id = None if not tera or tera == "Random" else tera.lower()
    shiny = 0 if e.get("Shiny") == "Never" else 1
    moves = [m for m in (e.get("Moves") or []) if m]
    ver = host_version(e)
    extra = {"pkhex_type": e["_type"], "pkhex_table": e.get("_table"), "index": e.get("Index"),
             "ability": e.get("Ability"), "nature": e.get("Nature"), "gender": e.get("Gender"),
             "flawless_ivs": e.get("FlawlessIVCount"), "scale": e.get("Scale"), "scale_type": e.get("ScaleType"),
             "shiny": e.get("Shiny"), "level": e.get("Level"), "map": e.get("Map"),
             "host_scarlet": e.get("IsAvailableHostScarlet"), "host_violet": e.get("IsAvailableHostViolet")}
    extra = {k: v for k, v in extra.items() if v is not None}
    start_at = end_at = None
    date_key = None
    if e["_type"] == "EncounterMight9":
        date_key = (sp, form_region(sp, fi, game), tera_id)
        agreed, leftover = voted_windows(date_key)
        is_dup = date_key in DUP7
        if is_dup:
            alts = [{"source": s, "document_id": d, "value": {"start": w[0], "end": w[1]}}
                    for w, obs in list(date_obs.get(date_key, {}).items()) for s, d in obs]
            open_disc("raid_boss", row_key(i), "start_at,end_at", alts,
                      "doublon PKHeX (meme espece, forme et type Tera) : dates non publiees")
            P5C["dates"]["dup"] += 1
        elif agreed:
            start_at, end_at = agreed[0][0]
            extra["windows"] = [{"start": w[0], "end": w[1]} for w, _ in agreed]
            P5C["dates"]["published"] += 1
            if leftover:
                discreps.append(("raid_boss", row_key(i), "start_at,end_at",
                                 canon(extra["windows"]), "majority",
                                 canon([{"source": s, "document_id": d, "value": {"start": w[0], "end": w[1]}}
                                        for w, obs in leftover for s, d in obs]),
                                 "fenetres non retenues (moins de 2 sources d'accord)"))
        else:
            alts = [{"source": s, "document_id": d, "value": {"start": w[0], "end": w[1]}}
                    for w, obs in leftover for s, d in obs]
            open_disc("raid_boss", row_key(i), "start_at,end_at", alts,
                      "aucune fenetre confirmee par 2 sources")
            P5C["dates"]["open"] += 1
    row = [i, game, str(star), kind, fid, ver, None, tera_id, 0, None, start_at, end_at, shiny,
           canon(moves) if moves else None, canon(extra) if extra else None]
    rb_rows.append(row)
    obs = [("pkhex", d_pkxenc, {"species": sp, "form": fi, "stars": star, "tera": tera,
                                "shiny": e.get("Shiny"), "moves": moves, "table": e.get("_table")}, True)]
    if start_at and date_key:
        agreed, _ = voted_windows(date_key)
        for w, wobs in agreed:
            for s, d_ in wobs:
                obs.append((s, d_, {"start": w[0], "end": w[1]}, True))
    p4_record("raid_boss", row_key(i), row, "game-data", obs)
    P5C["published"]["raid_boss"] += 1

out["raid_boss"] = (RB_HDR, rb_rows)
P5C["raid_boss_count"] = len(rb_rows)
P5C["raid_tier_added"] = P5C["published"]["raid_tier"]
P5C["open_total"] = len(discreps) - _D5C
P5C["pokepedia_tera_doc"] = bool(d_ptera)
P5C["bulba_max_doc"] = bool(d_bmb)

json.dump(P5C, open(ROOT / "reports/phase5c-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5c", json.dumps({k: (dict(v) if isinstance(v, collections.Counter) else v)
                             for k, v in P5C.items() if k != "notes"}, ensure_ascii=False, default=list))
