# Phase 4, lot 4a: Pokémon GO from a snapshot of the GAME_MASTER (game data, tier 1).
#   go_pokemon (stats, types, costs, Mega stats), go_cp_multiplier, go_power_up_cost, go_setting, go_move / go_move_stats
#   (PvE + PvP), go_learnset (normal / elite from the GM; legacy when Bulbapedia AND the Pokémon GO Wiki both say the move
#   was removed from the regular pool), evolution / evolution_method (game 'go', trigger 'go-candy').
# Snapshot (option A, validated 01/12/2026): valid_from = date of the GAME_MASTER read (observation date, go_setting
# 'gm.snapshot_date'), valid_to NULL. Cross-checks: PokeMiners mirror (same file, older), Bulbapedia (stats list, move list,
# {{Spindata/GO}} movesets), Pokémon GO Wiki (movesets). A dissent never blocks a GM value: discrepancy rule 'game-data'.
# Not in 4a: releases / shiny / Shadow / Purified (Frustration, Return), trades, lucky, IV floors, raids (4b); costumes (4c).
import math

P4 = {}
_D0 = len(discreps)
_gmm = {k: MAN[f"go-gm:{k}"] for k in ("alexelgt", "pokeminers")}
def _gm_load(k):
    return {t["templateId"]: t["data"] for t in json.load(open(ROOT / _gmm[k]["path"], encoding="utf-8"))}
GMT, GMO = _gm_load("alexelgt"), _gm_load("pokeminers")
def _gm_doc(k):
    m_ = _gmm[k]
    return doc("go-gm", f"{m_['url']} (uploadTime {m_['timestamp_ms']})", m_["revision"], m_["sha256"])
d_gm, d_gmo = _gm_doc("alexelgt"), _gm_doc("pokeminers")
GM_DATE = datetime.datetime.fromtimestamp(_gmm["alexelgt"]["timestamp_ms"] / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")
GMO_DATE = datetime.datetime.fromtimestamp(_gmm["pokeminers"]["timestamp_ms"] / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")

def _wdoc(key):
    m_ = MAN.get(key)
    if not m_: return None, None
    return (ROOT / m_["path"]).read_text("utf-8"), doc(m_["source_id"], m_["url"] + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])

def p4_record(table, rk, chosen, status, obs, note=None, rule=None):
    """obs: list of (source, doc, observed, agrees). One verification per row; dissents → discrepancy."""
    for s_, d_, o_, a_ in obs:
        citations.append((table, rk, "*", d_, canon(o_), 1 if a_ else 0))
    val = canon(chosen)
    verifs.append((table, rk, "*", status, sha256_text(val), sha256_text("|".join(sorted(f"{s_}:{sha256_text(canon(o_))}:{int(bool(a_))}" for s_, d_, o_, a_ in obs)))))
    dis = [{"source": s_, "document_id": d_, "value": o_} for s_, d_, o_, a_ in obs if not a_]
    if dis or rule:
        discreps.append((table, rk, "*", val, rule or "game-data", canon(dis), note))

# ----------------------------------------------------------------------------- GO type ids, species slugs, forms
GO_TYPE = {r[3]: r[0] for r in out["type"][1] if r[3]}
_fh = out["form"][0]
FORMS = {r[0]: dict(zip(_fh, r)) for r in out["form"][1]}
SP_SLUG = {int(r[0]): r[1] for r in out["species"][1]}
forms_of = collections.defaultdict(list)
for fid, f in FORMS.items(): forms_of[int(f["species_id"])].append(fid)

def _toks(s):
    T_ = {"GALARIAN": "galar", "HISUIAN": "hisui", "ALOLAN": "alola", "PALDEAN": "paldea"}
    return frozenset(T_.get(t.upper(), t.lower()) for t in re.split(r"[_\-\s]+", s or "") if t)

GM_ALIAS = {(718, "TEN_PERCENT"): "718-10", (718, "FIFTY_PERCENT"): "718", (718, "COMPLETE_FIFTY_PERCENT"): "718-complete",
            (718, "COMPLETE_TEN_PERCENT"): "718-complete", (800, "DUSK_MANE"): "800-dusk", (800, "DAWN_WINGS"): "800-dawn",
            (801, "ORIGINAL_COLOR"): "801-original", (888, "CROWNED_SWORD"): "888-crowned", (889, "CROWNED_SHIELD"): "889-crowned",
            (898, "ICE_RIDER"): "898-ice", (898, "SHADOW_RIDER"): "898-shadow", (982, "THREE"): "982-three-segment", (982, "TWO"): "982",
            (421, "SUNNY"): "421-sunshine", (421, "OVERCAST"): "421", (422, "EAST_SEA"): "422-east", (423, "EAST_SEA"): "423-east",
            (422, "WEST_SEA"): "422", (423, "WEST_SEA"): "423", (744, "DUSK"): "744-own-tempo",
            (201, "EXCLAMATION_POINT"): "201-exclamation", (201, "QUESTION_MARK"): "201-question", (931, "GREEN"): "931",
            (931, "WHITE"): "931-white-plumage", (931, "BLUE"): "931-blue-plumage", (931, "YELLOW"): "931-yellow-plumage",
            (555, "GALARIAN_STANDARD"): "555-galar-standard", (555, "GALARIAN_ZEN"): "555-galar-zen", (555, "STANDARD"): "555",
            (128, "PALDEA_COMBAT"): "128-paldea-combat-breed", (128, "PALDEA_BLAZE"): "128-paldea-blaze-breed",
            (128, "PALDEA_AQUA"): "128-paldea-aqua-breed", (720, "CONFINED"): "720", (888, "HERO"): "888", (889, "HERO"): "889",
            (999, ""): "999-roaming", (999, "COIN_A1"): None, (1007, "APEX"): "1007", (1008, "ULTIMATE"): "1008"}
COSTUME_RE = re.compile(r"(19|20)\d\d|COSTUME|COPY|FALL|WINTER|SUMMER|SPRING_20|GOFEST|GOTOUR|WCS|TSHIRT|FLYING|DOCTOR|KARIYUSHI|"
                        r"HORIZONS|JEJU|KURTA|VISOR|ANNIV|HALLOWEEN|WILDAREA|SWIM|BB_|PXP|FOSSIL|DIWALI|_A_0|^K_|^S$|^A$|^\d\d$|ADVENTURE|"
                        r"GLASS_HELMET|SINGAPORE|MALAYSIA|PHILIPPINE|TAIWAN|TRAIN_CONDUCTOR|SSCARF|MSCARF|STIARA|MTIARA|MONOCLE|GOGGLES|"
                        r"VS_2019|^P_|^A_|COIN_A2")
gm_tpl = {}        # templateId -> (dex, suffix, settings)
for tid, d_ in GMT.items():
    m_ = re.match(r"^V(\d{4})_POKEMON_(.+)$", tid)
    if not m_ or "pokemonSettings" not in d_: continue
    p_ = d_["pokemonSettings"]; name_, form_ = p_["pokemonId"], p_.get("form", "")
    suf = form_[len(name_) + 1:] if form_.startswith(name_ + "_") else ("" if (not form_ or form_.endswith("_NORMAL")) else form_)
    gm_tpl[tid] = (int(m_.group(1)), "" if suf == "NORMAL" else suf, p_)
FORM_TPL, TPL_FORM, map_log = {}, {}, collections.Counter()
P4["skipped_templates"] = []
for dex in sorted({v[0] for v in gm_tpl.values()}):
    ours = forms_of.get(dex, [])
    def joined(fid):
        s1 = fid.split("-", 1)[1] if "-" in fid else ""
        sl = FORMS[fid]["slug"]; sp_ = SP_SLUG.get(dex, "")
        s2 = sl[len(sp_) + 1:] if sl.startswith(sp_ + "-") else ""
        return {re.sub(r"[^a-z0-9]", "", x) for x in (s1, s2) if x}
    def keys(fid):
        s1 = fid.split("-", 1)[1] if "-" in fid else ""
        sl = FORMS[fid]["slug"]; sp_ = SP_SLUG.get(dex, "")
        s2 = sl[len(sp_) + 1:] if sl.startswith(sp_ + "-") else ""
        return {_toks(s1), _toks(s2)}
    # explicit suffixes first, then <NAME>_NORMAL, then the bare template
    tpls = sorted([t for t, v in gm_tpl.items() if v[0] == dex],
                  key=lambda t: (gm_tpl[t][1] == "", not gm_tpl[t][2].get("form", "").endswith("_NORMAL"), t))
    for t in tpls:
        suf = gm_tpl[t][1]
        fid = GM_ALIAS.get((dex, suf))
        if fid is None and suf:
            cand = [f for f in ours if _toks(suf) in keys(f) or re.sub(r"[^a-z0-9]", "", suf.lower()) in {"".join(sorted(k_)) if len(k_) == 1 else None for k_ in keys(f)}
                    or re.sub(r"[^a-z0-9]", "", suf.lower()) in joined(f)]
            if len(cand) == 1: fid = cand[0]
            elif not cand and not COSTUME_RE.search(suf) and len(ours) == 1 and ours[0] not in FORM_TPL and \
                    not any(gm_tpl[x][1] == "" for x in tpls):   # named default (ICY_SNOW…) of a single-form species
                fid = ours[0]
        if fid is None and suf == "":
            fid = next((f for f in ours if FORMS[f]["is_default"] in (1, "1")), None)
        if fid is None or fid not in FORMS:
            P4["skipped_templates"].append(f"{t}:{'costume' if COSTUME_RE.search(suf or '') else 'no-form'}"); continue
        if fid in FORM_TPL:   # duplicate template (bare + _NORMAL, Zygarde Complete from 10 % / 50 %): first one kept
            map_log["duplicate"] += 1; continue
        FORM_TPL[fid] = t; TPL_FORM[t] = fid; map_log["mapped"] += 1
# Mega / Primal forms from tempEvoOverrides (only those with their own stats)
MEGA_OF = {}
for fid, t in list(FORM_TPL.items()):
    for o_ in gm_tpl[t][2].get("tempEvoOverrides", []):
        if not o_.get("stats"): continue
        mf = f"{fid.split('-')[0]}-" + o_["tempEvoId"].replace("TEMP_EVOLUTION_", "").lower().replace("_", "-")
        if mf in FORMS and mf not in MEGA_OF and FORMS[fid]["is_default"] in (1, "1"):
            MEGA_OF[mf] = (fid, t, o_)
P4["mapping"] = dict(map_log, megas=len(MEGA_OF))
P4["pokedex_map_diff"] = []
try:   # the Pokédex keeps a hand-made entry → template map: compared, never used
    _pm = json.load(open("/workspace/pokedex/build/go-templates.json", encoding="utf-8"))["keys"]
    for k_, (t_, te_) in _pm.items():
        ours_ = (MEGA_OF.get(k_, (None, None))[1] if te_ else FORM_TPL.get(k_))
        if (t_ in GMT) and ours_ != t_ and not (te_ and k_ in MEGA_OF):
            P4["pokedex_map_diff"].append(f"{k_}: pokedex {t_} / pokedata {ours_}")
except FileNotFoundError:
    pass

# ----------------------------------------------------------------------------- Bulbapedia GO base stats list
_bst, d_bst = _wdoc("bulbapedia-go:List of Pokémon by base stats (GO)")
BST = collections.defaultdict(list)
for m_ in re.finditer(r"\{\{lop/base/GO\|(\d{3,4})([A-Z]*)\|([^|]+)\|(\d+)\|(\d+)\|(\d+)(?:\|([^}]*))?\}\}", _bst or ""):
    BST[int(m_.group(1))].append({"code": m_.group(2), "label": (m_.group(7) or "").strip(), "sta": int(m_.group(4)), "atk": int(m_.group(5)), "def": int(m_.group(6))})
def bst_for(fid, mega=None):
    dex = int(FORMS[fid]["species_id"]); rows = BST.get(dex, [])
    if mega:
        want = mega.replace("TEMP_EVOLUTION_", "")
        code = {"MEGA": "M", "MEGA_X": "MX", "MEGA_Y": "MY", "MEGA_Z": "MZ", "PRIMAL": "P"}.get(want)
        r_ = [r for r in rows if r["code"] == code and ("Mega" in r["label"] or "Primal" in r["label"])]
        return r_[0] if len(r_) == 1 else None
    if FORMS[fid]["is_default"] in (1, "1"):
        r_ = [r for r in rows if r["code"] == ""]
        return r_[0] if len(r_) == 1 else None
    suf = _toks(fid.split("-", 1)[1])
    lab = lambda r: _toks(re.sub(r"(?i)\b(form|forme|style|mode|pokémon)\b", "", r["label"]).replace("Alolan", "alola").replace("Galarian", "galar")
                          .replace("Hisuian", "hisui").replace("Paldean", "paldea"))
    r_ = [r for r in rows if r["code"] and lab(r) and lab(r) <= suf | {SP_SLUG.get(dex, "")} and suf <= lab(r) | {SP_SLUG.get(dex, "")}]
    if r_:
        mx = max(len(lab(r)) for r in r_); r_ = [r for r in r_ if len(lab(r)) == mx]   # most specific label wins
    return r_[0] if len(r_) == 1 else None

# ----------------------------------------------------------------------------- go_pokemon
gp_rows = []
def _types(a, b):
    return GO_TYPE.get(a), GO_TYPE.get(b) if b else None
for fid, t in sorted(FORM_TPL.items()):
    p_ = gm_tpl[t][2]; st_ = p_.get("stats", {})
    if not st_.get("baseAttack"): continue
    t1, t2 = _types(p_.get("type"), p_.get("type2"))
    third, sh_ = p_.get("thirdMove", {}), p_.get("shadow", {})
    enc = p_.get("encounter", {})
    row = {"form_id": fid, "valid_from": GM_DATE, "valid_to": None, "template_id": t, "base_atk": st_["baseAttack"], "base_def": st_["baseDefense"],
           "base_sta": st_["baseStamina"], "type1_id": t1, "type2_id": t2, "buddy_km": p_.get("kmBuddyDistance"), "candy_to_evolve": p_.get("candyToEvolve"),
           "third_move_stardust": third.get("stardustToUnlock"), "third_move_candy": third.get("candyToUnlock"),
           "purify_stardust": sh_.get("purificationStardustNeeded"), "purify_candy": sh_.get("purificationCandyNeeded"),
           "base_capture_rate": enc.get("baseCaptureRate"), "base_flee_rate": enc.get("baseFleeRate"), "extra": None,
           "is_tradable": 1 if p_.get("isTradable") else 0, "is_transferable": 1 if p_.get("isTransferable") else 0}
    gp_rows.append(row)
# Mega-exclusive charged moves (lot 4b): VM_MOVE_TEMP_EVOLUTION_<MEGA…>_V<dex>_POKEMON_<NAME> templates; the go_move rows are
# added by phase4b, the Mega form points to its move in go_pokemon.extra.mega_move
VM_MEGA = {}
for t_, d_ in GMT.items():
    m_ = re.match(r"VM_MOVE_(TEMP_EVOLUTION_(?:MEGA(?:_[XYZ])?|PRIMAL))_V(\d{4})_POKEMON_", t_)
    if m_ and "moveSettings" in d_:
        VM_MEGA[(int(m_.group(2)), m_.group(1))] = (t_, d_["moveSettings"]["movementId"])
for mf, (bf, t, o_) in sorted(MEGA_OF.items()):
    p_ = gm_tpl[t][2]; st_ = o_["stats"]
    br = next((b for b in p_.get("evolutionBranch", []) if b.get("temporaryEvolution") == o_["tempEvoId"]), {})
    t1, t2 = _types(o_.get("typeOverride1") or p_.get("type"), o_.get("typeOverride2") if "typeOverride1" in o_ else p_.get("type2"))
    ex = {k2: br[k1] for k1, k2 in (("temporaryEvolutionEnergyCost", "mega_energy_cost"), ("temporaryEvolutionEnergyCostSubsequent", "mega_energy_cost_subsequent")) if k1 in br}
    vm_ = VM_MEGA.get((int(FORMS[bf]["species_id"]), o_["tempEvoId"]))
    if vm_: ex["mega_move"] = vm_[1]
    gp_rows.append({"form_id": mf, "valid_from": GM_DATE, "valid_to": None, "template_id": t, "base_atk": st_["baseAttack"], "base_def": st_["baseDefense"],
                    "base_sta": st_["baseStamina"], "type1_id": t1, "type2_id": t2, "buddy_km": None, "candy_to_evolve": None, "third_move_stardust": None,
                    "third_move_candy": None, "purify_stardust": None, "purify_candy": None, "base_capture_rate": None, "base_flee_rate": None,
                    "extra": canon(dict(ex, temp_evolution=o_["tempEvoId"])), "is_tradable": None, "is_transferable": None})
GP_COLS = ["form_id", "valid_from", "valid_to", "template_id", "base_atk", "base_def", "base_sta", "type1_id", "type2_id", "buddy_km", "candy_to_evolve",
           "third_move_stardust", "third_move_candy", "purify_stardust", "purify_candy", "base_capture_rate", "base_flee_rate", "extra", "is_tradable", "is_transferable"]
P4["stats_check"] = collections.Counter()
for r in gp_rows:
    rk = row_key(r["form_id"], r["valid_from"])
    mega = json.loads(r["extra"]).get("temp_evolution") if r["extra"] and "temp_evolution" in r["extra"] else None
    stats = {"atk": r["base_atk"], "def": r["base_def"], "sta": r["base_sta"], "types": [r["type1_id"], r["type2_id"]]}
    obs = [("go-gm", d_gm, dict(stats, template=r["template_id"]), True)]
    po = GMO.get(r["template_id"], {}).get("pokemonSettings")
    if po:
        if mega:
            oo = next((o for o in po.get("tempEvoOverrides", []) if o.get("tempEvoId") == mega and o.get("stats")), None)
            pst = oo["stats"] if oo else None
        else:
            pst = po.get("stats")
        if pst:
            ov = {"atk": pst.get("baseAttack"), "def": pst.get("baseDefense"), "sta": pst.get("baseStamina")}
            obs.append(("go-gm", d_gmo, dict(ov, snapshot=GMO_DATE), ov == {k: stats[k] for k in ("atk", "def", "sta")}))
    b = bst_for(MEGA_OF[r["form_id"]][0] if mega else r["form_id"], mega)
    if b and d_bst:
        bv = {k: b[k] for k in ("atk", "def", "sta")}
        ok = bv == {k: stats[k] for k in ("atk", "def", "sta")}
        obs.append(("bulbapedia", d_bst, bv, ok)); P4["stats_check"]["bulbapedia:" + ("ok" if ok else "diff")] += 1
    else:
        P4["stats_check"]["bulbapedia:absent"] += 1
    p4_record("go_pokemon", rk, [r[c] for c in GP_COLS], "game-data", obs)
out["go_pokemon"] = (GP_COLS, [[r[c] for c in GP_COLS] for r in gp_rows])
GO_FORMS = {r["form_id"] for r in gp_rows}

# ----------------------------------------------------------------------------- CPM, power-up costs, settings
_pl = GMT["PLAYER_LEVEL_SETTINGS"]["playerLevel"]["cpMultiplier"]
cpm_rows = []
for i in range(1, 111):
    L = i / 2 + 0.5
    if L > 55: break
    if L == int(L):
        v = _pl[int(L) - 1]; derived = False
    else:
        a_, b_ = _pl[int(L) - 1], _pl[int(L)]
        v = round(math.sqrt((a_ * a_ + b_ * b_) / 2), 10); derived = True
    cpm_rows.append([L, v])
    p4_record("go_cp_multiplier", row_key(L), [L, v], "game-data",
              [("go-gm", d_gm, {"level": L, "cpm": v, "derived": "sqrt((cpm(L-0.5)^2+cpm(L+0.5)^2)/2)" if derived else None}, True)])
out["go_cp_multiplier"] = (["level", "cpm"], cpm_rows)
CPM = {L: v for L, v in cpm_rows}
_up = GMT["POKEMON_UPGRADE_SETTINGS"]["pokemonUpgrades"]
pu_rows = []
for i, sd_ in enumerate(_up["stardustCost"]):
    for h in (0, 0.5):
        L = float(i + 1 + h)
        cand = _up["candyCost"][i] if i < len(_up["candyCost"]) else 0
        xl = _up["xlCandyCost"][i - 39] if i >= 39 and i - 39 < len(_up["xlCandyCost"]) else 0
        pu_rows.append([L, GM_DATE, None, sd_, cand, xl])
        p4_record("go_power_up_cost", row_key(L, GM_DATE), pu_rows[-1], "game-data",
                  [("go-gm", d_gm, {"level": L, "stardust": sd_, "candy": cand, "xl_candy": xl}, True)])
out["go_power_up_cost"] = (["level", "valid_from", "valid_to", "stardust", "candy", "xl_candy"], pu_rows)
settings = {"gm.snapshot_date": (GM_DATE, None), "gm.snapshot_upload_ms": (_gmm["alexelgt"]["timestamp_ms"], "ms"),
            "pokemon.max_level": (_up["maxNormalUpgradeLevel"], "level"), "best_buddy.level_boost": (_up["defaultCpBoostAdditionalLevel"], "level"),
            "xl_candy.min_pokemon_level": (_up["xlCandyMinPokemonLevel"], "level"), "xl_candy.min_player_level": (_up["xlCandyMinPlayerLevel"], "level"),
            "power_up.per_level": (_up["upgradesPerLevel"], None),
            "shadow.powerup_stardust_multiplier": (_up["shadowStardustMultiplier"], None), "shadow.powerup_candy_multiplier": (_up["shadowCandyMultiplier"], None),
            "purified.powerup_stardust_multiplier": (_up["purifiedStardustMultiplier"], None), "purified.powerup_candy_multiplier": (_up["purifiedCandyMultiplier"], None),
            "cp.formula": ("max(10, floor((base_atk+iv_atk) * sqrt(base_def+iv_def) * sqrt(base_sta+iv_sta) * cpm^2 / 10))", None),
            "cpm.half_level_rule": ("cpm(L+0.5) = sqrt((cpm(L)^2 + cpm(L+1)^2) / 2)", None)}
set_rows = []
for k, (v, u) in sorted(settings.items()):
    set_rows.append([k, GM_DATE, None, canon(v), u])
    p4_record("go_setting", row_key(k, GM_DATE), set_rows[-1], "game-data", [("go-gm", d_gm, {"key": k, "value": v}, True)])
out["go_setting"] = (["key", "valid_from", "valid_to", "value", "unit"], set_rows)

# ----------------------------------------------------------------------------- moves (PvE + PvP)
MOVE_SLUG = {r[1]: int(r[0]) for r in out["move"][1]}
MOVE_ALIAS = {"pyroball": "pyro-ball", "aura-wheel-dark": "aura-wheel", "aura-wheel-electric": "aura-wheel", "super-power": "superpower", "futuresight": "future-sight", "faint-attack": "feint-attack",
              "hi-jump-kick": "high-jump-kick", "natures-madness": "natures-madness", "power-up-punch": "power-up-punch",
              "x-scissor": "x-scissor", "lock-on": "lock-on", "v-create": "v-create", "u-turn": "u-turn", "wild-charge": "wild-charge"}
def move_slug(mid):
    s = re.sub(r"(_PLUS)+$", "", mid.replace("_FAST", ""))
    s = re.sub(r"_(PLUS|BLASTOISE|NORMAL|FIRE|WATER|ICE|ROCK|BURN|CHILL|DOUSE|SHOCK|GREEN|PINK)$", "", s) if s.lower().replace("_", "-") not in MOVE_SLUG else s
    s = s.lower().replace("_", "-")
    s = MOVE_ALIAS.get(s, s)
    return MOVE_SLUG.get(s) or MOVE_SLUG.get(s.replace("-", ""))
pve = {}; num_of = {}
for tid, d_ in GMT.items():
    m_ = re.match(r"^V(\d{4})_MOVE_", tid)
    if m_ and "moveSettings" in d_:
        ms = d_["moveSettings"]; pve[ms["movementId"]] = ms; num_of[ms["movementId"]] = int(m_.group(1))
pvp = {d_["combatMove"]["uniqueId"]: d_["combatMove"] for tid, d_ in GMT.items() if re.match(r"^COMBAT_V\d{4}_MOVE_", tid) and "combatMove" in d_}
pveo = {d_["moveSettings"]["movementId"]: d_["moveSettings"] for tid, d_ in GMO.items() if re.match(r"^V\d{4}_MOVE_", tid) and "moveSettings" in d_}
pvpo = {d_["combatMove"]["uniqueId"]: d_["combatMove"] for tid, d_ in GMO.items() if re.match(r"^COMBAT_V\d{4}_MOVE_", tid) and "combatMove" in d_}
_bml, d_bml = _wdoc("bulbapedia-go:List of moves in Pokémon GO")
BML = {}
for m_ in re.finditer(r"\{\{movelist/GO(Fast|Charged)\|(\d+)\|([^|]+)\|([^|]+)\|([^}]*)\}\}", _bml or ""):
    f_ = m_.group(5).split("|")
    num_ = lambda x: float(x) if re.match(r"^-?\d+(\.\d+)?$", x.strip()) else None
    vals = [num_(x) for x in f_]
    BML[int(m_.group(2))] = {"kind": m_.group(1), "name": m_.group(3).strip(), "type": m_.group(4).strip().lower(), "vals": vals}
gm_rows, gms_rows = [], []
P4["move_check"] = collections.Counter(); P4["move_unmapped"] = []
def _mstats(ms, cm):
    fast = ms["movementId"].endswith("_FAST")
    return {"type_id": GO_TYPE.get(ms.get("pokemonType")), "pve_power": int(round(ms.get("power", 0))), "pve_energy": ms.get("energyDelta", 0),
            "pve_duration_ms": ms.get("durationMs"), "pve_damage_window_start_ms": ms.get("damageWindowStartMs"), "pve_damage_window_end_ms": ms.get("damageWindowEndMs"),
            "pvp_power": int(round(cm.get("power", 0))) if cm else None, "pvp_energy": cm.get("energyDelta", 0) if cm else None,
            "pvp_turns": (cm.get("durationTurns", 0) + 1) if (cm and fast) else None,
            "pvp_buffs": canon(cm["buffs"]) if cm and cm.get("buffs") else None}
GMS_COLS = ["go_move_id", "valid_from", "valid_to", "type_id", "pve_power", "pve_energy", "pve_duration_ms", "pve_damage_window_start_ms",
            "pve_damage_window_end_ms", "pvp_power", "pvp_energy", "pvp_turns", "pvp_buffs"]
for mid in sorted(pve):
    ms = pve[mid]; cm = pvp.get(mid)
    kind = "fast" if mid.endswith("_FAST") else "charged"
    mv = move_slug(mid)
    if mv is None: P4["move_unmapped"].append(mid)
    gm_rows.append([mid, mv, kind])
    p4_record("go_move", row_key(mid), [mid, mv, kind], "game-data", [("go-gm", d_gm, {"id": mid, "number": num_of[mid], "kind": kind}, True)])
    s_ = _mstats(ms, cm)
    row = dict(s_, go_move_id=mid, valid_from=GM_DATE, valid_to=None)
    obs = [("go-gm", d_gm, s_, True)]
    if mid in pveo:
        so = _mstats(pveo[mid], pvpo.get(mid)); ok = so == s_
        obs.append(("go-gm", d_gmo, dict(so, snapshot=GMO_DATE), ok)); P4["move_check"]["pokeminers:" + ("ok" if ok else "diff")] += 1
    b = BML.get(num_of[mid])
    if b and d_bml:
        v = b["vals"]
        if b["kind"] == "Fast" and len(v) >= 8:
            bo = {"pve_power": v[0], "pve_energy": v[1], "pve_duration_ms": v[2] * 1000 if v[2] is not None else None, "pvp_power": v[5], "pvp_energy": v[6], "pvp_turns": v[7]}
            mine = {"pve_power": s_["pve_power"], "pve_energy": abs(s_["pve_energy"]), "pve_duration_ms": s_["pve_duration_ms"], "pvp_power": s_["pvp_power"],
                    "pvp_energy": abs(s_["pvp_energy"]) if s_["pvp_energy"] is not None else None, "pvp_turns": s_["pvp_turns"]}
        elif b["kind"] == "Charged" and len(v) >= 7:
            bo = {"pve_power": v[0], "pve_energy": v[1], "pve_duration_ms": v[2] * 1000 if v[2] is not None else None, "pvp_power": v[5], "pvp_energy": v[6]}
            mine = {"pve_power": s_["pve_power"], "pve_energy": abs(s_["pve_energy"]), "pve_duration_ms": s_["pve_duration_ms"], "pvp_power": s_["pvp_power"],
                    "pvp_energy": abs(s_["pvp_energy"]) if s_["pvp_energy"] is not None else None}
        else:
            bo = None
        if bo:
            ok = all((bo[k] is None) or (mine[k] is not None and abs(float(mine[k]) - float(bo[k])) < 1e-6) for k in bo)
            obs.append(("bulbapedia", d_bml, bo, ok)); P4["move_check"]["bulbapedia:" + ("ok" if ok else "diff")] += 1
    else:
        P4["move_check"]["bulbapedia:absent"] += 1
    p4_record("go_move_stats", row_key(mid, GM_DATE), [row[c] for c in GMS_COLS], "game-data", obs)
    gms_rows.append([row[c] for c in GMS_COLS])
out["go_move"] = (["id", "move_id", "kind"], gm_rows)
out["go_move_stats"] = (GMS_COLS, gms_rows)
GO_MOVES = set(pve)
# wiki move name → GM move id (Bulbapedia list number = GM template number)
NAME2MID = {}
for mid, n_ in num_of.items():
    if n_ in BML: NAME2MID[(BML[n_]["name"].lower(), mid.endswith("_FAST"))] = mid
def wiki_mid(name, fast):
    k = (name.strip().lower(), fast)
    if k in NAME2MID: return NAME2MID[k]
    g = re.sub(r"[^A-Z0-9]+", "_", name.upper().replace("+", " PLUS").replace("'", "")).strip("_") + ("_FAST" if fast else "")
    return g if g in GO_MOVES else None

# ----------------------------------------------------------------------------- wiki movesets (Bulbapedia {{Spindata/GO}}, Pokémon GO Wiki)
def _spin_fields(block):
    f_ = {}
    for part in re.split(r"\n\|", block):
        k, _, v = part.partition("=")
        f_[k.strip().lstrip("{").replace("Spindata/GO|", "").split("|")[-1]] = v.strip()
    m_ = re.search(r"ndex\s*=\s*(\d+)([A-Z]*)", block); f_["_code"] = m_.group(2) if m_ else ""
    return f_
def _spin_moves(txt, fast):
    res = {}
    for m_ in re.finditer(r"\{\{m\|([^}|]+)\}\}((?:\{\{tt\|[^{}]*\}\}|\[\[File:[^\]]*\]\])*)", txt or ""):
        tt = m_.group(2); mid = wiki_mid(m_.group(1), fast)
        if not mid or "Shadow" in tt or "Purified" in tt: continue
        res[mid] = "removed" if re.search(r"Prior to|Before ", tt) else ("event" if "Event" in tt else ("elite" if "Elite" in tt else "regular"))
    return res
WIKI_B, WIKI_F = {}, {}     # form → {mid: flag}
P4["wiki_blocks"] = collections.Counter()
for dex in sorted({int(FORMS[f]["species_id"]) for f in GO_FORMS}):
    txt, d_b = _wdoc(f"bulbapedia-go:species:{dex}")
    if txt:
        for blk in [b for b in re.split(r"(?=\{\{Spindata/GO)", txt) if b.startswith("{{Spindata/GO")]:
            f_ = _spin_fields(blk); code = f_["_code"]
            if code.startswith("M") or code == "P" and dex in (382, 383): continue
            try: st_ = (int(f_.get("attack", 0)), int(f_.get("defense", 0)), int(f_.get("stamina", 0)))
            except ValueError: st_ = None
            cands = [f for f in forms_of[dex] if f in FORM_TPL]
            if code == "":
                fid = next((f for f in cands if FORMS[f]["is_default"] in (1, "1")), None)
            else:
                m_ = [f for f in cands if FORMS[f]["is_default"] not in (1, "1") and st_ and
                      (gm_tpl[FORM_TPL[f]][2]["stats"].get("baseAttack"), gm_tpl[FORM_TPL[f]][2]["stats"].get("baseDefense"), gm_tpl[FORM_TPL[f]][2]["stats"].get("baseStamina")) == st_]
                if len(m_) > 1: m_ = [f for f in m_ if f.split("-", 1)[1][:1].upper() == code[:1]]
                fid = m_[0] if len(m_) == 1 else None
            if not fid or fid in WIKI_B: P4["wiki_blocks"]["bulbapedia:unmatched"] += 1; continue
            WIKI_B[fid] = (d_b, {**_spin_moves(f_.get("fast"), True), **_spin_moves(f_.get("special"), False)})
            P4["wiki_blocks"]["bulbapedia:matched"] += 1
    txt, d_f = _wdoc(f"pogowiki:species:{dex}")
    if txt:
        parts = re.split(r"\n([^\n=|{}<>\[\]]{1,40})=\s*\n", "\n" + txt) if "<tabber>" in txt else ["", "", txt]
        tabs = [("", parts[0])] + [(parts[i], parts[i + 1]) for i in range(1, len(parts) - 1, 2)]
        for lab, body in tabs:
            if "===Fast attacks===" not in body: continue
            l_ = _toks(re.sub(r"(?i)\b(form|forme)\b", "", lab).replace("Alolan", "alola").replace("Galarian", "galar").replace("Hisuian", "hisui").replace("Paldean", "paldea"))
            cands = [f for f in forms_of[dex] if f in FORM_TPL]
            if not l_ or l_ <= {"normal", "regular", "ordinary", SP_SLUG.get(dex, "")}:
                fid = next((f for f in cands if FORMS[f]["is_default"] in (1, "1")), None)
            else:
                m_ = [f for f in cands if FORMS[f]["is_default"] not in (1, "1") and l_ <= _toks(f.split("-", 1)[1]) | _toks(FORMS[f]["slug"])]
                fid = m_[0] if len(m_) == 1 else None
            if not fid or fid in WIKI_F: P4["wiki_blocks"]["pogowiki:unmatched"] += 1; continue
            fa = body.split("===Charged attacks===")[0]; ch = body.split("===Charged attacks===")[1] if "===Charged attacks===" in body else ""
            removed = set()
            for bl in re.findall(r"^\*(.*removed.*)$", body, re.M):
                for nm_ in re.findall(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", bl.split(":")[0]):
                    removed.add(nm_.strip().lower())
            mv_ = {}
            for sec, fast in ((fa, True), (ch.split("===Attack availability===")[0], False)):
                for m_ in re.finditer(r"\{\{Attack\|([^}|]+)((?:\|[^}]*)?)\}\}", sec):
                    if "Mega" in m_.group(2): continue
                    mid = wiki_mid(m_.group(1), fast)
                    if mid: mv_[mid] = "removed" if m_.group(1).strip().lower() in removed else ("elite" if re.search(r"\|t\b", m_.group(2)) else "regular")
            WIKI_F[fid] = (d_f, mv_); P4["wiki_blocks"]["pogowiki:matched"] += 1

# ----------------------------------------------------------------------------- go_learnset
gl_rows = []; P4["learnset"] = collections.Counter(); P4["legacy"] = []; P4["wiki_only"] = collections.Counter()
for fid in sorted(FORM_TPL):
    if fid not in GO_FORMS: continue
    p_ = gm_tpl[FORM_TPL[fid]][2]
    gmset = {}
    for k, st_ in (("quickMoves", "normal"), ("cinematicMoves", "normal"), ("eliteQuickMove", "elite"), ("eliteCinematicMove", "elite")):
        for mid in p_.get(k, []) or []:
            if mid in GO_MOVES and mid not in gmset: gmset[mid] = st_
    wb, wf = WIKI_B.get(fid), WIKI_F.get(fid)
    allm = set(gmset) | {m for w in (wb, wf) if w for m, fl in w[1].items() if fl == "removed"}
    for mid in sorted(allm):
        gst = gmset.get(mid)
        bfl = wb[1].get(mid) if wb else None
        ffl = wf[1].get(mid) if wf else None
        legacy = bfl == "removed" and ffl == "removed" and gst != "normal"
        if gst is None and not legacy:
            continue
        status = "legacy" if legacy else gst
        rk = row_key(fid, mid, GM_DATE)
        obs = [("go-gm", d_gm, {"list": gst or "absent"}, gst is not None or legacy)]
        if wb: obs.append(("bulbapedia", wb[0], {"move": mid, "flag": bfl or "absent"}, (bfl is not None) if not legacy else True))
        if wf: obs.append(("pogowiki", wf[0], {"move": mid, "flag": ffl or "absent"}, (ffl is not None) if not legacy else True))
        one_says_removed = (bfl == "removed") != (ffl == "removed") and gst == "elite"
        vstat = "game-data" if not legacy else "majority"
        note = None
        if legacy: note = "legacy: removed from the regular pool (Bulbapedia + Pokémon GO Wiki)" + ("; still on the GM Elite TM list" if gst == "elite" else "; absent from the GM")
        if one_says_removed: note = "legacy not confirmed (1 wiki of 2)"
        p4_record("go_learnset", rk, [fid, mid, status, GM_DATE, None], vstat, obs, note=note, rule=("open" if one_says_removed else ("majority" if legacy and gst is None else None)))
        gl_rows.append([fid, mid, status, GM_DATE, None]); P4["learnset"][status] += 1
        if legacy: P4["legacy"].append(f"{fid}:{mid}" + ("" if gst else ":absent-from-gm"))
    for w_, nm_ in ((wb, "bulbapedia"), (wf, "pogowiki")):
        if w_:
            for mid, fl in w_[1].items():
                if mid not in gmset and fl != "removed": P4["wiki_only"][nm_] += 1
out["go_learnset"] = (["form_id", "go_move_id", "status", "valid_from", "valid_to"], gl_rows)

# ----------------------------------------------------------------------------- evolutions in GO
ITEM_SLUG = {r[1]: int(r[0]) for r in out["item"][1]}
def tpl_for_target(name, form):
    for t, (dex, suf, p_) in gm_tpl.items():
        if p_["pokemonId"] == name and (p_.get("form", "") == (form or "") or (not form and suf == "")):
            if t in TPL_FORM: return TPL_FORM[t]
    for t, (dex, suf, p_) in gm_tpl.items():
        if p_["pokemonId"] == name and suf == "" and t in TPL_FORM: return TPL_FORM[t]
    return None
prev_ev = {(r["from_form_id"], r["to_form_id"]): int(r["id"]) for r in read_csv("evolution")}
ev_rows = out["evolution"][1]
ev_id = {(r[1], r[2]): int(r[0]) for r in ev_rows}
next_ev = max([int(r[0]) for r in ev_rows] + list(prev_ev.values()) + [0]) + 1
em_new = []; P4["evolutions"] = collections.Counter(); P4["evo_unmapped"] = []
seen_br = collections.defaultdict(list)
for fid in sorted(FORM_TPL):
    p_ = gm_tpl[FORM_TPL[fid]][2]
    for b in p_.get("evolutionBranch", []):
        if "evolution" not in b: continue
        to = tpl_for_target(b["evolution"], b.get("form"))
        if not to: P4["evo_unmapped"].append(f"{fid}->{b['evolution']}:{b.get('form')}"); continue
        cond = {"candy": b.get("candyCost"), "candy_purified": b.get("candyCostPurified"), "go_item": b.get("evolutionItemRequirement"),
                "go_item_cost": b.get("evolutionItemRequirementCost"), "lure": b.get("lureItemRequirement"), "buddy_km": b.get("kmBuddyDistanceRequirement"),
                "must_be_buddy": b.get("mustBeBuddy"), "quest": [q["questRequirementTemplateId"] for q in b.get("questDisplay", [])] or None,
                "trade_free": b.get("noCandyCostViaTrade"), "full_moon": b.get("onlyFullMoon"), "upside_down": b.get("onlyUpsideDown"),
                "priority": b.get("priority"), "likelihood_weight": b.get("evolutionLikelihoodWeight")}
        cond = {k: v for k, v in cond.items() if v not in (None, False)}
        tod = "day" if b.get("onlyDaytime") else ("night" if b.get("onlyNighttime") else ("dusk" if b.get("onlyDuskPeriod") else None))
        gen = {"MALE": "male", "FEMALE": "female"}.get(str(b.get("genderRequirement", "")).replace("GENDER_", "")) if b.get("genderRequirement") else None
        it = b.get("evolutionItemRequirement")
        item_id = ITEM_SLUG.get(it[5:].lower().replace("_", "-")) if it else None
        key = (fid, to)
        if key not in ev_id:
            i_ = prev_ev.get(key) or next_ev
            if i_ == next_ev: next_ev += 1
            ev_id[key] = i_; ev_rows.append([i_, fid, to]); P4["evolutions"]["new_pair"] += 1
            p4_record("evolution", row_key(i_), [fid, to], "game-data", [("go-gm", d_gm, {"from": FORM_TPL[fid], "to": b["evolution"], "form": b.get("form")}, True)])
        rowv = (tod, gen, item_id, canon(cond))
        if rowv in seen_br[key]: continue
        seen_br[key].append(rowv); var = len(seen_br[key])
        em = [ev_id[key], "go", var, "go-candy", None, item_id, None, None, None, None, tod, gen, None, None, canon(cond)]
        em_new.append(em); P4["evolutions"]["methods"] += 1
        p4_record("evolution_method", row_key(ev_id[key], "go", var), em[1:], "game-data",
                  [("go-gm", d_gm, {"template": FORM_TPL[fid], "branch": b}, True)])
out["evolution"] = (out["evolution"][0], ev_rows)
out["evolution_method"] = (out["evolution_method"][0], out["evolution_method"][1] + em_new)

P4["counts"] = {t: len(out[t][1]) for t in ("go_pokemon", "go_move", "go_move_stats", "go_learnset", "go_cp_multiplier", "go_power_up_cost", "go_setting")}
P4["counts"]["evolution_method_go"] = len(em_new)
P4["gm"] = {"main": [_gmm["alexelgt"]["revision"], GM_DATE, _gmm["alexelgt"]["sha256"]], "crossread": [_gmm["pokeminers"]["revision"], GMO_DATE, _gmm["pokeminers"]["sha256"]]}
_dd = discreps[_D0:]
P4["discrepancies"] = {"by_table_rule": dict(collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in _dd)),
                       "items": [{"table": d_[0], "row": d_[1], "chosen": d_[3], "rule": d_[4], "dissent": json.loads(d_[5]), "note": d_[6]}
                                 for d_ in _dd]}
json.dump(P4, open(ROOT / "reports/phase4-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase4", json.dumps({k: P4[k] for k in ("counts", "mapping", "stats_check", "move_check", "learnset", "evolutions", "wiki_blocks")}, ensure_ascii=False, default=dict))
if os.environ.get("P4_DRY") and "4b" not in PHASES: sys.exit(0)
