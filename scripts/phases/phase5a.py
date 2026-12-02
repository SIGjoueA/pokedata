# Phase 5, lot 5a (fondations du combat) : tables des types (gen1 / gen2-5 / gen6+), constantes de combat par jeu, météo, terrains et
# salles, natures, altérations d'état et leurs effets, constantes de combat GO. Schéma 1.5.0 (migration 0006) validé le 2026-12-02 (« A et C »).
# Règles : données du jeu d'abord (PKHeX, GAME_MASTER) ; sinon un fait n'est publié que si 2 des 3 encyclopédies (Bulbapedia, Serebii,
# Poképédia) le confirment ; PokeAPI et Showdown sont des points de départ et n'ont jamais de voix. Un fait non confirmé par deux sources
# n'est PAS publié : il devient un écart `open` (valeur revendiquée + sources qui l'énoncent). Aucune prose de wiki n'est stockée.
# Les valeurs propres à Champions (Poképédia) sont écartées. ability_effect, item_effect et move_variant_link restent vides (lot 5e / suite).
import importlib.util, fractions
_bl_spec = importlib.util.spec_from_file_location("battle_lib", ROOT / "scripts/phases/battle_lib.py")
bl = importlib.util.module_from_spec(_bl_spec); _bl_spec.loader.exec_module(bl)

P5 = {"published": collections.Counter(), "open": collections.Counter(), "open_items": [], "missing_pages": []}
_D5 = len(discreps)
SITES = ("bulbapedia", "serebii", "pokepedia")
GEN_OF = {"rb": 1, "y": 1, "gs": 2, "c": 2, "rs": 3, "e": 3, "frlg": 3, "frlgsw": 3, "dp": 4, "pt": 4, "hgss": 4, "bw": 5, "b2w2": 5, "xy": 6, "oras": 6,
          "sm": 7, "usum": 7, "lgpe": 7, "sw": 8, "swisle": 8, "swcrown": 8, "bdsp": 8, "sv": 9, "svmask": 9, "svdisk": 9}
GAME_IDS = {r[0] for r in out["game"][1]}
def GG(pred): return [g for g, n in GEN_OF.items() if g in GAME_IDS and pred(n)]
def fmt(v):
    if isinstance(v, float): return repr(int(v)) if v == int(v) else repr(round(v, 10))
    return v if isinstance(v, str) else json.dumps(v, separators=(",", ":"), sort_keys=True, ensure_ascii=False)

# ----------------------------------------------------------------------------- pages
_PG = {}
def page(site, title):
    k = (site, title)
    if k not in _PG:
        m_ = MAN.get(f"{site}:battle:{title}")
        if not m_:
            P5["missing_pages"].append(f"{site}:{title}"); _PG[k] = ("", "", None)
        else:
            raw = (ROOT / m_["path"]).read_bytes().decode("utf-8", "replace")
            d_ = doc(m_["source_id"], m_["url"] + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])
            _PG[k] = (raw, bl.clean_html(raw) if site == "serebii" else bl.clean_wiki(raw), d_)
    return _PG[k]
def E(site, titles, *pats, window=300, raw=False, fn=None):
    """(flag, doc id): True when the passage test succeeds on the concatenated pages, else None (the page does not state it)."""
    ps = [page(site, t) for t in (titles if isinstance(titles, (list, tuple)) else [titles])]
    txt = "\n".join(p[0 if raw else 1] for p in ps)
    d_ = next((p[2] for p in ps if p[2]), None)
    ok = bool(txt) and (fn(txt) if fn else bl.confirm(txt, *pats, window=window))
    return (True if ok else None), d_

def claim(table, rk, row, ev, extra=(), note=None, fact=None):
    """ev: {site: (flag, doc)}. >= 2 wikis (tier 2) confirm -> published (True); else an `open` discrepancy and no row (False)."""
    n = sum(1 for f, d_ in ev.values() if f)
    if n >= 2:
        obs = [(s_, d_, fact if fact is not None else row, True) for s_, (f, d_) in ev.items() if f] + list(extra)
        p4_record(table, rk, row, "unanimous" if n == len(ev) or all(f for f, d_ in ev.values()) else "majority", obs, note=note)
        P5["published"][table] += 1
        return True
    alts = [{"source": s_, "document_id": d_, "value": canon(fact if fact is not None else row)} for s_, (f, d_) in ev.items() if f and d_]
    alts += [{"source": s_, "document_id": d_, "value": canon(o_)} for s_, d_, o_, a_ in extra if d_]
    discreps.append((table, rk, "*", canon(row), "open", canon(alts), note or f"{n} source(s) sur 3 : non publié"))
    P5["open"][table] += 1; P5["open_items"].append({"table": table, "row": rk, "claimed": row, "sources": n, "note": note})
    return False
def open_only(table, rk, row, alts, note):
    discreps.append((table, rk, "*", canon(row), "open", canon(alts), note))
    P5["open"][table] += 1; P5["open_items"].append({"table": table, "row": rk, "claimed": row, "sources": len(alts), "note": note})
def gamedata(table, rk, row, source, d_, observed):
    p4_record(table, rk, row, "game-data", [(source, d_, observed, True)]); P5["published"][table] += 1

# ----------------------------------------------------------------------------- 1. type charts
TYPE_IDS = {r[0] for r in out["type"][1]}
_cb = page("bulbapedia", "Type/Type chart"); _cp = page("pokepedia", "Table des types"); _cs = page("serebii", "type")
CH_B = bl.parse_bulba_chart(_cb[0]); CH_P = bl.parse_pokepedia_chart(_cp[0]); CH_S = bl.parse_serebii_chart(_cs[0])
# non-voting starting points: PokeAPI (current chart) and Showdown (typechart.ts, current)
_pkt = {r["id"]: r["identifier"] for r in csv.DictReader(open(PK / "types.csv", encoding="utf-8"))}
PKAPI = {(_pkt[r["damage_type_id"]], _pkt[r["target_type_id"]]): int(r["damage_factor"]) / 100 for r in csv.DictReader(open(PK / "type_efficacy.csv", encoding="utf-8"))}
d_pkapi = doc("pokeapi", "type_efficacy.csv", MAN["pokeapi"]["revision"] if "pokeapi" in MAN else "main", file_sha(PK / "type_efficacy.csv"))
SD = {}
for m_ in re.finditer(r"^\t(\w+): \{\s*damageTaken: \{(.*?)\},", (CACHE / "showdown/data/typechart.ts").read_text("utf-8"), re.S | re.M):
    for t_, v_ in re.findall(r"(\w+): (\d)", m_.group(2)):
        if t_.lower() in TYPE_IDS and v_ in "0123": SD[(t_.lower(), m_.group(1))] = {"0": 1.0, "1": 2.0, "2": 0.5, "3": 0.0}[v_]
d_sd = doc("showdown", "data/typechart.ts", MAN["showdown"]["revision"] if "showdown" in MAN else "main", file_sha(CACHE / "showdown/data/typechart.ts"))
CHARTS = {"gen1": "Générations I (Rouge, Bleu, Jaune)", "gen2-5": "Générations II à V", "gen6+": "Générations VI et suivantes"}
tc_rows, tg_rows, te_rows = [], [], []
for cid in CHARTS:
    note_ = {"gen1": "Gén. I : 15 types ; Spectre sans effet sur Psy ; Insecte et Poison super efficaces l'un sur l'autre ; Glace neutre contre Feu.",
             "gen2-5": "Gén. II à V : 17 types (Ténèbres, Acier) ; pas de Fée ; Acier résiste à Spectre et Ténèbres.",
             "gen6+": "Gén. VI et suivantes : 18 types (Fée) ; Acier ne résiste plus à Spectre ni à Ténèbres."}[cid]
    tc_rows.append([cid, note_]); p4_record("type_chart", row_key(cid), [cid, note_], "manual", []); P5["published"]["type_chart"] += 1
CHART_OF = {}
for g_, n_ in GEN_OF.items(): CHART_OF[g_] = "gen1" if n_ == 1 else "gen2-5" if n_ <= 5 else "gen6+"
for g_ in ("la", "za", "zadlc", "champions"):
    if g_ in GAME_IDS: CHART_OF[g_] = "gen6+"
for g_, c_ in sorted(CHART_OF.items()):
    if g_ not in GAME_IDS: continue
    tg_rows.append([g_, c_]); p4_record("type_chart_game", row_key(g_), [g_, c_], "manual", []); P5["published"]["type_chart_game"] += 1
P5["chart_cells"] = {}
for cid in CHARTS:
    keys = set(CH_B.get(cid, {})) | set(CH_P.get(cid, {})) | (set(CH_S) if cid == "gen2-5" else set())
    nrows = ndis = 0
    for (a_, d_) in sorted(keys):
        if a_ not in TYPE_IDS or d_ not in TYPE_IDS: continue
        vb, vp = CH_B.get(cid, {}).get((a_, d_)), CH_P.get(cid, {}).get((a_, d_))
        vs = CH_S.get((a_, d_)) if cid == "gen2-5" else None
        votes = {"bulbapedia": vb, "pokepedia": vp, "serebii": vs}
        cnt = collections.Counter(v for v in votes.values() if v is not None)
        best = cnt.most_common(1)[0] if cnt else (None, 0)
        if best[1] < 2:
            open_only("type_efficacy", row_key(cid, a_, d_), [cid, a_, d_, best[0]], [{"source": s_, "document_id": page(s_, {"bulbapedia": "Type/Type chart", "pokepedia": "Table des types", "serebii": "type"}[s_])[2], "value": canon(v)} for s_, v in votes.items() if v is not None], "moins de 2 sources")
            continue
        f_ = best[0]
        if len({v for v in votes.values() if v is not None}) > 1: ndis += 1
        if f_ == 1.0: continue
        row = [cid, a_, d_, f_]
        extra = []
        if cid == "gen6+":
            extra = [("pokeapi", d_pkapi, PKAPI.get((a_, d_), 1.0), PKAPI.get((a_, d_), 1.0) == f_), ("showdown", d_sd, SD.get((a_, d_), 1.0), SD.get((a_, d_), 1.0) == f_)]
        obs = [(s_, page(s_, {"bulbapedia": "Type/Type chart", "pokepedia": "Table des types", "serebii": "type"}[s_])[2], f_, True) for s_, v in votes.items() if v == f_] + extra
        p4_record("type_efficacy", row_key(cid, a_, d_), row, "unanimous" if len([v for v in votes.values() if v is not None]) == best[1] else "majority", obs)
        te_rows.append(row); nrows += 1
    P5["chart_cells"][cid] = {"non_neutral": nrows, "wiki_disagreements": ndis}
P5["published"]["type_efficacy"] = len(te_rows)
out["type_chart"][1].extend(tc_rows); out["type_chart_game"][1].extend(tg_rows); out["type_efficacy"][1].extend(te_rows)

# ----------------------------------------------------------------------------- 2. battle constants
bc_rows = []
def const(games, key, value, unit, note, ev, fact=None, extra=()):
    games = [g for g in games if g in GAME_IDS]
    if not games: return False
    ok = None
    for g_ in games:
        row = [g_, key, fmt(value), unit, note]
        ok = claim("battle_constant", row_key(g_, key), row, ev, extra=extra, note=None if ok in (None, True) else None, fact=fact if fact is not None else fmt(value))
        if ok: bc_rows.append(row)
    return ok
def fr(a, b=1): return a / b
def num(s):
    s = s.replace(",", ".").strip()
    if "/" in s: a_, b_ = s.split("/"); return int(a_) / int(b_)
    return float(s.rstrip("%")) / (100 if s.endswith("%") else 1)
def same(a, b): return len(a) == len(b) and all(abs(x - y) < 0.0035 for x, y in zip(a, b))

# 2a. critical hits -- multiplier
G25, G6P, G1 = GG(lambda n: 2 <= n <= 5), GG(lambda n: n >= 6), GG(lambda n: n == 1)
const(G25, "crit_multiplier", 2, "multiplier", "Gén. II à V", {
    "bulbapedia": E("bulbapedia", "Critical hit", r"From Generation II to V, a critical hit deals 2 times"),
    "pokepedia": E("pokepedia", "Coup critique", r"multipli\w+ par 2\. Depuis la sixième génération"),
    "serebii": E("serebii", "criticalhits", r"Prior to Pok\w+ X & Y.{0,120}200% of normal")})
const(G6P, "crit_multiplier", 1.5, "multiplier", "Depuis la gén. VI", {
    "bulbapedia": E("bulbapedia", "Critical hit", r"From Generation VI onward, a critical hit deals 1\.5 times"),
    "pokepedia": E("pokepedia", "Coup critique", r"Depuis la sixième génération, les dégâts infligés ne sont multipliés que par 1,5"),
    "serebii": E("serebii", "criticalhits", r"from Pok\w+ X & Y.{0,200}50% more damage")})
const(G1, "crit_multiplier", "(2*level+5)/(level+5)", "formula", "Gén. I : dépend du niveau de l'attaquant", {
    "bulbapedia": E("bulbapedia", "Critical hit", r"\\frac\{2L\+5\}\{L\+5\}"),
    "pokepedia": E("pokepedia", "Coup critique", r"2 \* Niveau du Pokémon attaquant \+ 5 \) / \( Niveau du Pokémon attaquant \+ 5")})

# 2b. critical hit rates per stage
def _bulba_crit():
    raw = page("bulbapedia", "Critical hit")[0]
    seg = raw[raw.find("Chance of critical hit"):]; seg = seg[:seg.find("|}")]
    cells = [ln.rsplit("|", 1)[1].strip() for ln in seg.split("\n") if ln.startswith("|") and not ln.startswith(("|-", "|}", "|+"))]
    rows, cur = [], None
    for c in cells:
        if c.startswith("+"): cur = []; rows.append(cur)
        elif cur is not None: cur.append(c)
    val = lambda c: 1.0 if c.startswith("Always") else num(c.split()[0])
    r = [[val(c) for c in row] for row in rows]
    return {"gen2": [r[0][0], r[1][0], r[2][0], r[3][0], r[4][0]], "gen3-5": [r[0][1], r[1][1], r[2][1], r[3][1], r[4][1]],
            "gen6": [r[0][2], r[1][2], r[2][2], 1.0, 1.0], "gen7+": [r[0][3], r[1][3], r[2][3], 1.0, 1.0]}
def _pk_crit():
    raw = page("pokepedia", "Coup critique")[0]
    rows = re.findall(r"^\|\s*([1-5])\s*\|\|(.*)$", raw, re.M)
    g = {"g25": [None] * 5, "g6": [None] * 5, "g7": [None] * 5}
    for lv, rest in rows:
        cs = [c.split("|")[-1].strip() for c in rest.split("||")]
        i = int(lv) - 1
        g["g25"][i] = num(cs[0]); 
        if lv != "5": g["g6"][i], g["g7"][i] = num(cs[2]), num(cs[4])
        else: g["g6"][i] = g["g7"][i] = 1.0
    return g
def _sb_crit():
    t = page("serebii", "criticalhits")[1]; t = t[t.find("Gen VII+ Percentage"):]
    rows = re.findall(r"\b([1-5])\s+([\d.]+)%\s+([\d.]+)%\s+([\d.]+)%", t[:500])
    g = {"g25": [None] * 5, "g6": [None] * 5, "g7": [None] * 5}
    for lv, a, b, c in rows: i = int(lv) - 1; g["g25"][i], g["g6"][i], g["g7"][i] = float(a) / 100, float(b) / 100, float(c) / 100
    return g
CB, CP, CS = _bulba_crit(), _pk_crit(), _sb_crit()
P5["crit_tables"] = {"bulbapedia": CB, "pokepedia": CP, "serebii": CS}
d_cb, d_cp, d_cs = page("bulbapedia", "Critical hit")[2], page("pokepedia", "Coup critique")[2], page("serebii", "criticalhits")[2]
def frs(l): return [str(fractions.Fraction(x).limit_denominator(300)) for x in l]
for games, key_b, key_p, tgt, note in [(GG(lambda n: 3 <= n <= 5), "gen3-5", "g25", CB["gen3-5"], "Gén. III à V"), (GG(lambda n: n == 6), "gen6", "g6", CB["gen6"], "Gén. VI"),
                                       (GG(lambda n: n >= 7), "gen7+", "g7", CB["gen7+"], "Depuis la gén. VII")]:
    ev = {"bulbapedia": (True if same(CB[key_b], tgt) else None, d_cb), "pokepedia": (True if same(CP[key_p], tgt) else None, d_cp),
          "serebii": (True if same(CS[key_p], tgt) else None, d_cs)}
    const(games, "crit_stage_rates", frs(tgt), "probability", note + " : paliers +0, +1, +2, +3, +4 et plus", ev)
# generation II: the wikis disagree (Bulbapedia 17/256, 1/8, 1/4, 85/256, 1/2 ; Poképédia and Serebii 1/16, 1/8, 1/4, 1/3, 1/2) -> open, no row
for g_ in GG(lambda n: n == 2):
    open_only("battle_constant", row_key(g_, "crit_stage_rates"), [g_, "crit_stage_rates", fmt(frs(CB["gen2"])), "probability", "Gén. II"],
              [{"source": "bulbapedia", "document_id": d_cb, "value": canon(frs(CB["gen2"]))}, {"source": "pokepedia", "document_id": d_cp, "value": canon(frs(CP["g25"]))},
               {"source": "serebii", "document_id": d_cs, "value": canon(frs(CS["g25"]))}], "Gén. II : Bulbapedia 17/256 et 85/256, Poképédia et Serebii 1/16 et 1/3 (palier +0 et +3) : non publié")

# 2c. STAB, Adaptability, Tera
ALLB = GG(lambda n: True)
const(ALLB, "stab", 1.5, "multiplier", "Même type que la capacité", {
    "bulbapedia": E("bulbapedia", "Same-type attack bonus", r"damage is increased by x1\.5"),
    "pokepedia": E("pokepedia", "STAB", r"bonus de 50 %"),
    "serebii": E("serebii", "damage", r"1\.5 damage bonus, commonly known as STAB")})
const(GG(lambda n: n >= 4), "stab_adaptability", 2, "multiplier", "Talent Adaptabilité (gén. IV et suivantes)", {
    "bulbapedia": E("bulbapedia", "Same-type attack bonus", r"Adaptability, the boost is x2 instead"),
    "pokepedia": E("pokepedia", "STAB", r"Adaptabilité, apparu dans la quatrième génération.{0,60}100\s?% de dégâts au lieu de 50\s?%")})
const(["sv", "svmask", "svdisk"], "stab_tera_same", 2, "multiplier", "Type Téracristal identique à un type d'origine", {
    "bulbapedia": E("bulbapedia", "Same-type attack bonus", r"original type\(s\), the STAB boost becomes x2"),
    "pokepedia": E("pokepedia", "Téracristal", r"STAB pour ce type passe de 1,5 à 2")})
const(["sv", "svmask", "svdisk"], "stab_tera_other", 1.5, "multiplier", "Type Téracristal différent : STAB en plus pour ce type, STAB d'origine conservé", {
    "bulbapedia": E("bulbapedia", "Same-type attack bonus", r"STAB for their Tera type and the type\(s\) they had immediately before"),
    "pokepedia": E("pokepedia", "Téracristal", r"reçoit seulement un STAB supplémentaire pour son type Téracristal")})
const(["sv", "svmask", "svdisk"], "stab_tera_adaptability", 2.25, "multiplier", "Adaptabilité + type Téracristal identique", {
    "bulbapedia": E("bulbapedia", "Terastal phenomenon", r"x2 becoming x2\.25"),
    "pokepedia": E("pokepedia", "Téracristal", r"2,25")})

# 2d. stat stages (stats Gen III+, accuracy/evasion Gen V+)
def _bulba_rows(title, label):
    raw = page("bulbapedia", title)[0]
    m_ = re.search(r"!\s*" + re.escape(label) + r"\s*\n(.*?)(?=\n\|-|\n\|\})", raw, re.S)
    return [int(a) / int(b) for a, b in re.findall(r"<sup>(\d+)</sup>/<sub>(\d+)</sub>", m_.group(1))] if m_ else []
def _pk_rows():
    raw = page("pokepedia", "Altération des statistiques")[0]
    rows = []
    for m_ in re.finditer(r"!\s*scope=\"row\"\s*\|\s*Fraction\s*\n\|(.*?)\n\|-", raw, re.S):
        vals = []
        for c in m_.group(1).split("||"):
            f_ = re.search(r"<sup>(\d+)</sup>/<sub>(\d+)</sub>", c)
            vals.append(int(f_.group(1)) / int(f_.group(2)) if f_ else float(re.sub(r"<[^>]+>", "", c).split("|")[-1].strip().replace(",", ".")) if re.search(r"\d", c) else None)
        rows.append([v for v in vals if v is not None])
    return rows
SB_ST = _bulba_rows("Stat modifier", "Gen III+"); SB_AC = _bulba_rows("Stat modifier", "Gen V+"); SP_ST = _pk_rows()
STAT_T = [2 / 8, 2 / 7, 2 / 6, 2 / 5, 2 / 4, 2 / 3, 1, 3 / 2, 2, 5 / 2, 3, 7 / 2, 4]
ACC_T = [3 / 9, 3 / 8, 3 / 7, 3 / 6, 3 / 5, 3 / 4, 1, 4 / 3, 5 / 3, 2, 7 / 3, 8 / 3, 3]
P5["stage_tables"] = {"bulba_stats": len(SB_ST), "bulba_acc": len(SB_AC), "pokepedia_rows": [len(r) for r in SP_ST]}
d_bs, d_ps = page("bulbapedia", "Stat modifier")[2], page("pokepedia", "Altération des statistiques")[2]
def stage_json(l): return {str(i - 6): str(fractions.Fraction(x).limit_denominator(20)) for i, x in enumerate(l)}
const(GG(lambda n: n >= 3), "stage_multipliers", stage_json(STAT_T), "multiplier", "Attaque, Défense, Att. Spé., Déf. Spé., Vitesse : niveaux -6 à +6", {
    "bulbapedia": (True if same(SB_ST, STAT_T) else None, d_bs), "pokepedia": (True if any(same(r, STAT_T) for r in SP_ST) else None, d_ps)})
const(GG(lambda n: n >= 5), "stage_multipliers_accuracy", stage_json(ACC_T), "multiplier", "Précision (l'esquive est l'inverse) : niveaux -6 à +6", {
    "bulbapedia": (True if same(SB_AC, ACC_T) else None, d_bs), "pokepedia": (True if any(same(r, ACC_T) for r in SP_ST) else None, d_ps)})
# generations I-II (percent table) and III-IV accuracy: Bulbapedia only -> open
_g12 = _bulba_rows("Stat modifier", "Gen I-II")
for g_ in GG(lambda n: n <= 2):
    open_only("battle_constant", row_key(g_, "stage_multipliers"), [g_, "stage_multipliers", fmt(stage_json(_g12)), "multiplier", "Gén. I-II"],
              [{"source": "bulbapedia", "document_id": d_bs, "value": canon(stage_json(_g12))}], "Gén. I-II : Bulbapedia seule (Serebii : table différente, 29 % au lieu de 28 %) : non publié")
for g_ in GG(lambda n: n in (3, 4)):
    open_only("battle_constant", row_key(g_, "stage_multipliers_accuracy"), [g_, "stage_multipliers_accuracy", "", "multiplier", "Gén. III-IV"],
              [{"source": "bulbapedia", "document_id": d_bs, "value": "Gen II-IV (table propre)"}], "Précision gén. III-IV : Bulbapedia seule : non publié")

# 2e. damage and stat formulas
const(GG(lambda n: n >= 3 and n != 7 or n == 7), "damage_base", "floor(floor(2*level/5+2)*power*attack/defense/50)", "formula",
      "Avant modificateurs ; le +2 et les modificateurs s'enchaînent selon la génération (voir plan §28)", {
    "bulbapedia": E("bulbapedia", "Damage", r"\\frac\{2\\timesLevel\}\{5\}\+2\)\\timesPower\\timesA/D\}\{50\}", raw=False),
    "pokepedia": E("pokepedia", "Calcul des dégâts", r"\\lfloorNiv\\times0\.4\+2\\rfloor\\timesAtt\\timesPui\}\{Def\}\\rfloor\}\{50\}"),
    "serebii": E("serebii", "damage", r"2 \* Level / 5 \+ 2\) \* AttackStat \* AttackPower / DefenseStat\) / 50\) \+ 2")})
const(GG(lambda n: n >= 3), "damage_random", {"min": 85, "max": 100, "divisor": 100}, "integer", "Entier uniforme entre 85 et 100, puis division entière par 100", {
    "bulbapedia": E("bulbapedia", "Damage", r"random is realized as a multiplication by a random uniformly distributed integer between 85 and 100"),
    "pokepedia": E("pokepedia", "Calcul des dégâts", r"nombre généré aléatoirement compris entre 0\.85 et 1")})
for g_ in GG(lambda n: n <= 2):
    open_only("battle_constant", row_key(g_, "damage_random"), [g_, "damage_random", "", "integer", "Gén. I-II"], [{"source": "bulbapedia", "document_id": page("bulbapedia", "Damage")[2], "value": "217-255 / 255"}], "Gén. I-II : Bulbapedia seule : non publié")
SF3 = {"hp": "floor((2*base+iv+floor(ev/4))*level/100)+level+10", "other": "floor((floor((2*base+iv+floor(ev/4))*level/100)+5)*nature)"}
const([g for g in GG(lambda n: n >= 3) if g != "lgpe"], "stat_formula", SF3, "formula", "Base, IV, EV, niveau, nature (1,1 / 1 / 0,9)", {
    "bulbapedia": E("bulbapedia", "Stat", r"2\\timesBase\+IV\+\\lfloor\\tfrac\{EV\}\{4\}\\rfloor", r"Level\+10", raw=False),
    "pokepedia": E("pokepedia", "Calcul des statistiques", r"2\\timesBase\+IV\+\\lfloor\\frac\{EV\}\{4\}\\rfloor", r"Niv\+10")})
SF1 = {"hp": "floor(((base+dv)*2+floor(ceil(sqrt(stat_exp))/4))*level/100)+level+10", "other": "floor(((base+dv)*2+floor(ceil(sqrt(stat_exp))/4))*level/100)+5"}
const(GG(lambda n: n <= 2), "stat_formula", SF1, "formula", "Gén. I-II : DV et points d'expérience de stat", {
    "bulbapedia": E("bulbapedia", "Stat", r"\(Base\+DV\)\\times2\+\\lfloor\\tfrac\{\\lceil\\sqrt\{STATEXP\}\\rceil\}\{4\}\\rfloor"),
    "pokepedia": E("pokepedia", "Calcul des statistiques", r"sqrt|racine", r"EV")})

# ----------------------------------------------------------------------------- 3. field effects (weather, terrains, rooms)
MV_GEN = {"sunny-day": 2, "rain-dance": 2, "sandstorm": 2, "hail": 3, "snowscape": 9, "electric-terrain": 6, "grassy-terrain": 6, "misty-terrain": 6,
          "psychic-terrain": 7, "gravity": 4, "trick-room": 4, "magic-room": 5, "wonder-room": 5}
def has(move, pred=lambda n: True):
    """Games where the move exists: generation of the move <= generation of the game; not LGPE (no field moves), BDSP only for moves up to gen IV, hail not in gen IX."""
    mg = MV_GEN[move]
    return [g for g, n in GEN_OF.items() if g in GAME_IDS and n >= mg and g != "lgpe" and not (g == "bdsp" and mg > 4) and not (move == "hail" and n >= 9) and pred(n)]
FE = {"sun": ("weather", "sunny-day"), "rain": ("weather", "rain-dance"), "sandstorm": ("weather", "sandstorm"), "hail": ("weather", "hail"),
      "snow": ("weather", "snowscape"), "electric-terrain": ("terrain", "electric-terrain"), "grassy-terrain": ("terrain", "grassy-terrain"),
      "misty-terrain": ("terrain", "misty-terrain"), "psychic-terrain": ("terrain", "psychic-terrain"), "gravity": ("other", "gravity"),
      "trick-room": ("room", "trick-room"), "magic-room": ("room", "magic-room"), "wonder-room": ("room", "wonder-room")}
fe_rows, fm_rows = [], []
for fid, (kind, mv) in FE.items():
    fe_rows.append([fid, kind])
    p4_record("field_effect", row_key(fid), [fid, kind], "manual", [], note=f"présent dans les jeux où la capacité {mv} existe (génération d'introduction ; LGPE exclu, BDSP seulement jusqu'à la gén. IV)")
    P5["published"]["field_effect"] += 1
P5["fe_games"] = {fid: has(mv) for fid, (k_, mv) in FE.items()}
def modifier(fid, games, target, mult, note, ev, fact=None):
    ok = None
    for g_ in games:
        row = [fid, g_, target, mult, note]
        ok = claim("field_effect_modifier", row_key(fid, g_, target), row, ev, fact=fact if fact is not None else f"{target} x{mult}")
        if ok: fm_rows.append(row)
wpg = lambda *t: list(t)
SUN, RAIN = has("sunny-day", lambda n: n >= 2), has("rain-dance", lambda n: n >= 2)
modifier("sun", SUN, "type:fire", 1.5, "Puissance des capacités", {
    "bulbapedia": E("bulbapedia", "Sunny Day (move)", r"base power of Fire moves will be increased by 50%"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"Feu voient leur puissance augmenter de 50 ?%"),
    "serebii": E("serebii", "weather", r"Fire-type move's Base Power is increased by 50%")})
modifier("sun", SUN, "type:water", 0.5, "Puissance des capacités", {
    "bulbapedia": E("bulbapedia", "Sunny Day (move)", r"base power of Water moves will be decreased by 50%"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"Eau, lui, perd 50 ?%"),
    "serebii": E("serebii", "weather", r"Water-type move's Base Power is decreased by 50%")})
modifier("rain", RAIN, "type:water", 1.5, "Puissance des capacités", {
    "bulbapedia": E("bulbapedia", "Rain Dance (move)", r"base damage of Water moves will be increased by 50%"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"Eau.{0,80}(?:augment|boost|accru).{0,30}50 ?%", r"Pluie"),
    "serebii": E("serebii", "weather", r"Water-type move's Base Power is increased by 50%")})
modifier("rain", RAIN, "type:fire", 0.5, "Puissance des capacités", {
    "bulbapedia": E("bulbapedia", "Rain Dance (move)", r"Fire moves will be decreased by 50%"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"Feu.{0,80}(?:diminu|baiss|réduit|perd).{0,30}50 ?%", r"Pluie"),
    "serebii": E("serebii", "weather", r"Fire-type move's Base Power is decreased by 50%")})
modifier("sandstorm", has("sandstorm", lambda n: n >= 4), "stat:spd:type:rock", 1.5, "Déf. Spé. des Pokémon Roche", {
    "bulbapedia": E("bulbapedia", "Sandstorm (move)", r"Rock Pokémon will now have their Special Defense raised by 50%"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"Roche.{0,120}Défense Spéciale.{0,40}50 ?%|Défense Spéciale.{0,120}Roche.{0,40}50 ?%"),
    "serebii": E("serebii", "weather", r"Rock.{0,60}Special Defense.{0,40}50%|Special Defense.{0,60}Rock.{0,40}50%")})
modifier("snow", has("snowscape"), "stat:def:type:ice", 1.5, "Défense des Pokémon Glace", {
    "bulbapedia": E("bulbapedia", "Snowscape (move)", r"All Ice Pokémon have their Defense raised by 50%"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"Glace.{0,120}Défense.{0,40}50 ?%|Défense.{0,120}Glace.{0,40}50 ?%"),
    "serebii": E("serebii", "weather", r"Ice.{0,60}Defense.{0,40}50%|Defense.{0,60}Ice.{0,40}50%")})
_tm = {"electric-terrain": ("type:electric", "Electric Terrain (move)", "Champ Électrifié", r"Électrik", r"Electric"),
       "grassy-terrain": ("type:grass", "Grassy Terrain (move)", "Champ Herbu", r"Plante", r"Grass"),
       "psychic-terrain": ("type:psychic", "Psychic Terrain (move)", "Champ Psychique", r"Psy", r"Psychic")}
for fid, (tgt, bt, pt_, pfr, sen) in _tm.items():
    for pred, mult, nb in ((lambda n: n <= 7, 1.5, "50%"), (lambda n: n >= 8, 1.3, "30%")):
        gs = has(fid, pred)
        ev = {"bulbapedia": E("bulbapedia", bt, rf"{sen}-type moves.{{0,120}}(?:by {nb}|{nb} instead|increased by {nb})") if nb == "50%" else
                            E("bulbapedia", bt, rf"{sen}-type moves.{{0,120}}by 30% instead of the previous 50%"),
              "pokepedia": E("pokepedia", ["Champ", pt_], rf"{pfr}.{{0,60}}30 ?% \(50 ?% avant EB\)"),
              "serebii": E("serebii", "terrain", rf"{sen}-type.{{0,80}}30%.{{0,60}}50% before|30%.{{0,60}}50% before")}
        modifier(fid, gs, tgt, mult, "Puissance des capacités de ce type, Pokémon au sol" + (" (50 % avant la gén. VIII)" if mult == 1.3 else ""), ev)
modifier("misty-terrain", has("misty-terrain"), "type:dragon", 0.5, "Puissance des capacités, Pokémon au sol", {
    "bulbapedia": E("bulbapedia", "Misty Terrain (move)", r"Dragon.{0,80}(?:halved|50%|half)"),
    "pokepedia": E("pokepedia", ["Champ", "Champ Brumeux"], r"Dragon voient leur puissance diminuer de 50 ?%"),
    "serebii": E("serebii", "terrain", r"Dragon.{0,100}(?:halved|50%|half)")})
# Gravity: accuracy x5/3 in gen IV (Bulbapedia, Poképédia) ; generation V onward is 6840/4096 on Bulbapedia only -> open
modifier("gravity", has("gravity", lambda n: n == 4), "accuracy:all", 5 / 3, "Précision de toutes les capacités (sauf K.O. en un coup)", {
    "bulbapedia": E("bulbapedia", "Gravity (move)", r"multiplied by 5/3 in Generation IV"),
    "pokepedia": E("pokepedia", "Gravité", r"précision de toutes les capacités est multipliée par 5/3"),
    "serebii": (None, None)}, fact="accuracy x5/3")
for g_ in has("gravity", lambda n: n >= 5):
    open_only("field_effect_modifier", row_key("gravity", g_, "accuracy:all"), ["gravity", g_, "accuracy:all", 6840 / 4096, "Précision de toutes les capacités"],
              [{"source": "bulbapedia", "document_id": page("bulbapedia", "Gravity (move)")[2], "value": "6840/4096"}, {"source": "pokepedia", "document_id": page("pokepedia", "Gravité")[2], "value": "5/3"}],
              "Gén. V et suivantes : Bulbapedia 6840/4096, Poképédia 5/3 : non publié")

# durations and residual damage (battle_constant, keys duration.* and residual.*)
const(has("sunny-day", lambda n: n >= 2), "duration.weather", 5, "turns", "Météo lancée par une capacité", {
    "bulbapedia": E("bulbapedia", ["Hail (move)", "Sandstorm (move)", "Sunny Day (move)", "Rain Dance (move)"], r"five turns"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"cinq tours|5 tours"),
    "serebii": E("serebii", "weather", r"lasts for 5 turns")})
for fid in ("electric-terrain", "grassy-terrain", "misty-terrain", "psychic-terrain"):
    bt = {"electric-terrain": "Electric Terrain (move)", "grassy-terrain": "Grassy Terrain (move)", "misty-terrain": "Misty Terrain (move)", "psychic-terrain": "Psychic Terrain (move)"}[fid]
    const(has(fid), f"duration.{fid}", 5, "turns", "", {
        "bulbapedia": E("bulbapedia", bt, r"for five turns"), "pokepedia": E("pokepedia", "Champ", r"5 tours"), "serebii": E("serebii", "terrain", r"for 5 turns")})
const(has("gravity", lambda n: True), "duration.gravity", 5, "turns", "", {
    "bulbapedia": E("bulbapedia", "Gravity (move)", r"for five turns"), "pokepedia": E("pokepedia", "Gravité", r"durant 5 tours|cinq tours")})
const(has("trick-room"), "duration.trick-room", 5, "turns", "", {
    "bulbapedia": E("bulbapedia", "Trick Room (move)", r"for five turns"), "pokepedia": E("pokepedia", ["Distorsion", "Distorsion (capacité)"], r"cinq tours|5 tours")})
const(has("magic-room"), "duration.magic-room", 5, "turns", "", {
    "bulbapedia": E("bulbapedia", "Magic Room (move)", r"lasts for five turns"), "pokepedia": E("pokepedia", "Zone Magique", r"cinq tours|5 tours")})
const(has("wonder-room"), "duration.wonder-room", 5, "turns", "", {
    "bulbapedia": E("bulbapedia", "Wonder Room (move)", r"lasts for five turns"), "pokepedia": E("pokepedia", "Zone Étrange", r"cinq tours|5 tours")})
const(has("sandstorm", lambda n: n >= 3), "residual.sandstorm", 0.0625, "fraction_max_hp", "Par tour, Pokémon non Roche / Sol / Acier", {
    "bulbapedia": E("bulbapedia", "Sandstorm (move)", r"decreased to 1/16 of the Pokémon's maximum HP"),
    "pokepedia": E("pokepedia", "Météo (mécanisme)", r"passant de 1/8e des PV à 1/16e|1/8e des PV à 1/16e")})
const(has("hail", lambda n: True), "residual.hail", 0.0625, "fraction_max_hp", "Par tour, Pokémon non Glace", {
    "bulbapedia": E("bulbapedia", ["Hail (move)", "Weather"], r"1/16 of (?:its|their|the Pokémon's) (?:max|maximum)"),
    "pokepedia": E("pokepedia", ["Grêle", "Météo (mécanisme)"], r"1/16"),
    "serebii": E("serebii", "weather", r"Hail.{0,200}1/16|1/16.{0,200}Hail")})

# ----------------------------------------------------------------------------- 4. natures (PKHeX game text; effects confirmed by the wikis)
PKXREV = MAN["pkhex"]["revision"]
d_nat = doc("pkhex", f"{PKXREV} · GameInfo.Strings.natures (natures.json)", PKXREV, file_sha(DUMP / "natures.json"))
NAT = json.load(open(DUMP / "natures.json", encoding="utf-8"))
NSTAT = ["atk", "def", "spe", "spa", "spd"]
NAT_EN = [n.lower() for n in NAT["en"]]
STATLAB = {"attack": "atk", "defense": "def", "speed": "spe", "sp. attack": "spa", "special attack": "spa", "sp. defense": "spd", "special defense": "spd",
           "attaque": "atk", "défense": "def", "vitesse": "spe", "att. spé.": "spa", "déf. spé.": "spd", "none": None}
def _nat_bulba():
    raw = page("bulbapedia", "Nature")[0]; res = {}
    for m_ in re.finditer(r"\n!\s*(\w+)\s*\n\|[^\n]*\n\|[^\n|]*\|\s*([^\n]+)\n\|[^\n|]*\|\s*([^\n]+)\n", raw):
        n_ = m_.group(1).lower()
        a_, b_ = m_.group(2).strip().lower(), m_.group(3).strip().lower()
        if n_ in NAT_EN and n_ not in res and a_ in STATLAB and b_ in STATLAB:
            inc, dec = STATLAB[a_], STATLAB[b_]
            res[n_] = (None, None) if inc == dec else (inc, dec)
    return res
def _nat_serebii():
    t = page("serebii", "natures")[1]; res = {}
    for n_ in NAT_EN:
        m_ = re.search(rf"\b{n_.capitalize()}\b\s*\S*\s+(None|Attack|Defense|Speed|Special Attack|Special Defense)\s+(None|Attack|Defense|Speed|Special Attack|Special Defense)\s+", t)
        if m_:
            inc, dec = STATLAB[m_.group(1).lower()], STATLAB[m_.group(2).lower()]
            res[n_] = (None, None) if inc == dec else (inc, dec)
    return res
def _nat_pokepedia():
    raw = page("pokepedia", "Nature")[0]; res = {}
    for ln in raw.split("\n"):
        if "||" not in ln or "+10" not in ln and "—" not in ln: continue
        cs = [c.strip().lstrip("|").strip() for c in ln.split("||")]
        if len(cs) < 9 or cs[1].lower() not in NAT_EN: continue
        inc = dec = None
        for st, c in zip(["atk", "def", "spa", "spd", "spe"], cs[4:9]):
            if "+10" in c: inc = st
            elif "-10" in c or "−10" in c: dec = st
        res.setdefault(cs[1].lower(), (inc, dec))
    return res
NB, NS, NP = _nat_bulba(), _nat_serebii(), _nat_pokepedia()
P5["natures_parsed"] = {"bulbapedia": len(NB), "serebii": len(NS), "pokepedia": len(NP)}
_pkn = {r["id"]: r for r in csv.DictReader(open(PK / "natures.csv", encoding="utf-8"))}
_pks = {r["id"]: r["identifier"] for r in csv.DictReader(open(PK / "stats.csv", encoding="utf-8"))}
_pkmap = {"attack": "atk", "defense": "def", "speed": "spe", "special-attack": "spa", "special-defense": "spd"}
PKN = {r["identifier"]: (None, None) if r["decreased_stat_id"] == r["increased_stat_id"] else (_pkmap.get(_pks[r["increased_stat_id"]]), _pkmap.get(_pks[r["decreased_stat_id"]])) for r in _pkn.values()}
d_pkn = doc("pokeapi", "natures.csv", "main", file_sha(PK / "natures.csv"))
nat_rows = []
for i, n_ in enumerate(NAT_EN):
    inc, dec = NSTAT[i // 5], NSTAT[i % 5]
    claimed = (None, None) if inc == dec else (inc, dec)
    row = [n_, claimed[0], claimed[1]]
    ev = {"bulbapedia": (True if NB.get(n_) == claimed else None, page("bulbapedia", "Nature")[2]), "serebii": (True if NS.get(n_) == claimed else None, page("serebii", "natures")[2]),
          "pokepedia": (True if NP.get(n_) == claimed else None, page("pokepedia", "Nature")[2])}
    if claim("nature", row_key(n_), row, ev, extra=[("pokeapi", d_pkn, PKN.get(n_), PKN.get(n_) == claimed)], fact=list(claimed)): nat_rows.append(row)
    for lang in NAT:
        if len(NAT[lang]) == 25 and NAT[lang][i]:
            add_tr("nature", n_, "name", lang, [("pkhex", d_nat, NAT[lang][i])])
out["nature"] = (["id", "increased", "decreased"], nat_rows)
P5["published"]["nature"] = len(nat_rows)

# ----------------------------------------------------------------------------- 5. status conditions and their numeric effects
STATUS = [("burn", "nonvolatile"), ("paralysis", "nonvolatile"), ("poison", "nonvolatile"), ("toxic", "nonvolatile"), ("freeze", "nonvolatile"),
          ("sleep", "nonvolatile"), ("confusion", "volatile"), ("infatuation", "volatile"), ("flinch", "volatile")]
sc_rows = [[i_, k_] for i_, k_ in STATUS]
for r in sc_rows: p4_record("status_condition", row_key(r[0]), r, "manual", [], note="liste de référence ; noms localisés non publiés (pas de texte de jeu extrait)"); P5["published"]["status_condition"] += 1
se_rows = []
def seffect(sid, games, key, value, unit, note, ev, fact=None):
    for g_ in games:
        row = [sid, g_, key, fmt(value), unit, note]
        if claim("status_condition_effect", row_key(sid, g_, key), row, ev, fact=fact if fact is not None else fmt(value)): se_rows.append(row)
def open_effect(sid, games, key, value, unit, alts, note):
    for g_ in games: open_only("status_condition_effect", row_key(sid, g_, key), [sid, g_, key, fmt(value), unit, ""], alts, note)
ST_PG = {"bulbapedia": {"burn": "Burn (status condition)", "paralysis": "Paralysis (status condition)", "poison": "Poison (status condition)",
                         "toxic": "Poison (status condition)", "freeze": "Freeze (status condition)", "sleep": "Sleep (status condition)", "confusion": "Confusion (status condition)"},
         "pokepedia": "Sommeil"}
PPS = "Sommeil"      # Poképédia: Brûlure, Gel, Paralysie, Confusion, Sommeil… redirect to one page
bst = lambda sid: page("bulbapedia", ST_PG["bulbapedia"][sid])
P_ALT = lambda sid, v: {"source": "pokepedia", "document_id": page("pokepedia", PPS)[2], "value": v}
ALLG = GG(lambda n: True); G3P = GG(lambda n: n >= 3)
seffect("burn", G3P, "physical_damage_multiplier", 0.5, "multiplier", "Dégâts des capacités physiques", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["burn"], r"damage dealt by its physical moves (?:is|to be) halved"),
    "pokepedia": E("pokepedia", PPS, r"brûlure réduit les dégâts physiques infligés par le Pokémon de moitié")})
seffect("burn", GG(lambda n: 2 <= n <= 6), "hp_fraction", 0.125, "fraction_max_hp", "Par tour", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["burn"], r"1/8 of (?:its|the Pokémon's) max(?:imum)? HP"),
    "pokepedia": E("pokepedia", PPS, r"1/8 avant la septième génération")})
seffect("burn", GG(lambda n: n >= 7), "hp_fraction", 0.0625, "fraction_max_hp", "Par tour", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["burn"], r"Generation VII onward.{0,200}1/16 of its maximum HP"),
    "pokepedia": E("pokepedia", PPS, r"1/16 de ses PV maximums \(1/8 avant la septième génération\)")})
open_effect("burn", GG(lambda n: n == 1), "hp_fraction", 0.0625, "fraction_max_hp",
            [{"source": "bulbapedia", "document_id": bst("burn")[2], "value": "1/16"}, P_ALT("burn", "1/8 avant la 7e génération")], "Gén. I : Bulbapedia 1/16, Poképédia (1/8 avant la gén. VII) : non publié")
seffect("paralysis", GG(lambda n: n <= 6), "speed_multiplier", 0.25, "multiplier", "Vitesse du Pokémon paralysé", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["paralysis"], r"Speed.{0,60}(?:decreased by 75%|reduced to 25%)"),
    "pokepedia": E("pokepedia", PPS, r"divisée par quatre avant la septième génération")})
seffect("paralysis", GG(lambda n: n >= 7), "speed_multiplier", 0.5, "multiplier", "Vitesse du Pokémon paralysé", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["paralysis"], r"Speed is reduced to 50% of its previous value"),
    "pokepedia": E("pokepedia", PPS, r"vitesse est réduite de moitié \(divisée par quatre avant la septième génération\)")})
seffect("paralysis", GG(lambda n: n >= 2), "full_para_chance_pct", 25, "percent", "Chance de ne pas pouvoir attaquer", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["paralysis"], r"25% risk of being unable to attack"),
    "pokepedia": E("pokepedia", PPS, r"25% avant Champions")})
seffect("poison", GG(lambda n: n == 1), "hp_fraction", 0.0625, "fraction_max_hp", "Par tour", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["poison"], r"poisoned Pokémon will take damage equal to 1/16 of its maximum HP every turn"),
    "pokepedia": E("pokepedia", ["Empoisonnement grave", PPS], r"1/16 en première génération")})
seffect("poison", GG(lambda n: n >= 2), "hp_fraction", 0.125, "fraction_max_hp", "Par tour", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["poison"], r"damage equal to 1/8 of its max(?:imum)? HP"),
    "pokepedia": E("pokepedia", ["Empoisonnement grave", PPS], r"perd 1/8 de ses PV chaque tour")})
seffect("toxic", ALLG, "hp_fraction_start", 0.0625, "fraction_max_hp", "Premier tour ; +1/16 par tour ensuite", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["toxic"], r"starting at 1/16 of the Pokémon's max HP, then 2/16, then 3/16"),
    "pokepedia": E("pokepedia", "Empoisonnement grave", r"perdra 1/16 de ses PV au premier tour, puis 2/16, puis 3/16")})
seffect("confusion", GG(lambda n: n <= 6), "self_hit_pct", 50, "percent", "Chance de se blesser", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["confusion"], r"50% chance to damage themselves"),
    "pokepedia": E("pokepedia", "Confusion", r"Jusqu'à la sixième génération, un Pokémon confus se blesse 50\s?%")})
seffect("confusion", GG(lambda n: n >= 7), "self_hit_pct", 33, "percent", "Chance de se blesser", {
    "bulbapedia": E("bulbapedia", ST_PG["bulbapedia"]["confusion"], r"Generation VII onward.{0,100}33% chance to damage themselves"),
    "pokepedia": E("pokepedia", "Confusion", r"réduit à 33\s?% à partir de la septième génération")})
def _b_no_change(sec_pat):
    return lambda t: not re.search(r"now lasts|lasts \d", (re.search(sec_pat + r".*?(?=\n====|\Z)", t, re.S) or [""])[0] if re.search(sec_pat, t) else "")
SL = ST_PG["bulbapedia"]["sleep"]
seffect("sleep", GG(lambda n: n <= 2), "unable_to_act_turns", {"min": 1, "max": 7}, "turns", "Tours sans pouvoir agir", {
    "bulbapedia": E("bulbapedia", SL, r"Sleep lasts 1-7 turns", r"same amount of turns as in Generation I", window=1500),
    "pokepedia": E("pokepedia", PPS, r"1 à 7 tours dans la première et la deuxième génération")})
seffect("sleep", GG(lambda n: n == 3), "unable_to_act_turns", {"min": 1, "max": 4}, "turns", "Tours sans pouvoir agir", {
    "bulbapedia": E("bulbapedia", SL, r"prevents movement for 1-4 turns"),
    "pokepedia": E("pokepedia", PPS, r"de 1 à 4 tours dans la troisième et quatrième génération")})
seffect("sleep", GG(lambda n: n == 4), "unable_to_act_turns", {"min": 1, "max": 4}, "turns", "Tours sans pouvoir agir (inchangé depuis la gén. III)", {
    "bulbapedia": E("bulbapedia", SL, r"prevents movement for 1-4 turns", fn=lambda t: bool(re.search(r"prevents movement for 1-4 turns", t)) and not re.search(r"====Generation IV====\s*\n[^\n]*(?:now lasts|lasts \d)", t)),
    "pokepedia": E("pokepedia", PPS, r"de 1 à 4 tours dans la troisième et quatrième génération")})
seffect("sleep", GG(lambda n: n >= 5), "unable_to_act_turns", {"min": 1, "max": 3}, "turns", "Tours sans pouvoir agir", {
    "bulbapedia": E("bulbapedia", SL, r"prevents movement for 1-3 turns"),
    "pokepedia": E("pokepedia", PPS, r"de 1 à 3 tours de la cinquième génération à EV")})
for g_ in GG(lambda n: n >= 3):
    open_only("status_condition_effect", row_key("freeze", g_, "thaw_chance_pct"), ["freeze", g_, "thaw_chance_pct", "20", "percent", ""],
              [{"source": "bulbapedia", "document_id": bst("freeze")[2], "value": "20 (10 en gén. II)"}, P_ALT("freeze", "25 (valeur de Champions, écartée)")],
              "Dégel : Bulbapedia seule pour les gén. III à IX (Poképédia ne donne que la valeur de Champions) : non publié")

# ----------------------------------------------------------------------------- 6. Pokémon GO combat constants (GAME_MASTER) and weather
BS, CS = GMT["BATTLE_SETTINGS"]["battleSettings"], GMT["COMBAT_SETTINGS"]["combatSettings"]; WB = GMT["WEATHER_BONUS_SETTINGS"]["weatherBonusSettings"]
goc = [("stab", CS["sameTypeAttackBonusMultiplier"], "multiplier", "COMBAT_SETTINGS (combats) ; identique dans BATTLE_SETTINGS (raids)"),
       ("pvp.fast_attack_bonus", CS["fastAttackBonusMultiplier"], "multiplier", "COMBAT_SETTINGS"), ("pvp.charge_attack_bonus", CS["chargeAttackBonusMultiplier"], "multiplier", "COMBAT_SETTINGS"),
       ("pvp.max_energy", CS["maxEnergy"], "energy", "COMBAT_SETTINGS"), ("pvp.turn_seconds", CS["turnDurationSeconds"], "seconds", "COMBAT_SETTINGS"),
       ("raid.max_energy", BS["maximumEnergy"], "energy", "BATTLE_SETTINGS"), ("raid.dodge_damage_reduction", BS["dodgeDamageReductionPercent"], "fraction", "BATTLE_SETTINGS"),
       ("raid.energy_per_health_lost", BS["energyDeltaPerHealthLost"], "energy", "BATTLE_SETTINGS"), ("raid.boss_energy_per_health_lost", BS["bossEnergyRegenerationPerHealthLost"], "energy", "BATTLE_SETTINGS"),
       ("raid.max_attackers", BS["maximumAttackersPerBattle"], "players", "BATTLE_SETTINGS"),
       ("shadow.attack_multiplier", BS["shadowPokemonAttackBonusMultiplier"], "multiplier", "BATTLE_SETTINGS et COMBAT_SETTINGS"),
       ("shadow.defense_multiplier", BS["shadowPokemonDefenseBonusMultiplier"], "multiplier", "BATTLE_SETTINGS et COMBAT_SETTINGS"),
       ("weather.attack_bonus", WB["attackBonusMultiplier"], "multiplier", "WEATHER_BONUS_SETTINGS : capacités d'un type favorisé par la météo")]
assert CS["sameTypeAttackBonusMultiplier"] == BS["sameTypeAttackBonusMultiplier"] and CS["shadowPokemonAttackBonusMultiplier"] == BS["shadowPokemonAttackBonusMultiplier"]
for k_, v_, u_, n_ in goc:
    row = ["go", k_, fmt(v_), u_, f"{n_} ({GM_DATE})"]; bc_rows.append(row)
    gamedata("battle_constant", row_key("go", k_), row, "go-gm", d_gm, {"key": k_, "value": v_})
GO_WEATHER = {"CLEAR": "clear", "FOG": "fog", "OVERCAST": "overcast", "PARTLY_CLOUDY": "partly-cloudy", "RAINY": "rainy", "SNOW": "snow", "WINDY": "windy"}
for tid, d_ in sorted(GMT.items()):
    if not tid.startswith("WEATHER_AFFINITY_"): continue
    wa = d_["weatherAffinities"]; fid = "go-weather-" + GO_WEATHER[wa["weatherCondition"]]
    fe_rows.append([fid, "go-weather"]); gamedata("field_effect", row_key(fid), [fid, "go-weather"], "go-gm", d_gm, {"template": tid}); 
    for t_ in sorted(wa["pokemonType"]):
        row = [fid, "go", "type:" + GO_TYPE[t_], WB["attackBonusMultiplier"], "Capacités de ce type"]; fm_rows.append(row)
        gamedata("field_effect_modifier", row_key(fid, "go", row[2]), row, "go-gm", d_gm, {"template": tid, "type": t_})
assert not any(r[0] == "go" and r[2] == "" for r in bc_rows)

# ----------------------------------------------------------------------------- outputs
out["battle_constant"] = (["game_id", "key", "value", "unit", "note"], bc_rows)
out["field_effect"] = (["id", "kind"], fe_rows)
out["field_effect_modifier"] = (["field_effect_id", "game_id", "target", "multiplier", "note"], fm_rows)
out["status_condition"] = (["id", "kind"], sc_rows)
out["status_condition_effect"] = (["status_id", "game_id", "key", "value", "unit", "note"], se_rows)
out["move_variant_link"] = (["game_id", "base_move_id", "variant_move_id", "kind", "form_id"], [])
out["ability_effect"] = (["id", "ability_id", "game_id", "effect", "trigger", "target", "stat", "type_id", "status_id", "field_effect_id", "value", "unit"], [])
out["item_effect"] = (["id", "item_id", "game_id", "effect", "trigger", "target", "stat", "type_id", "status_id", "value", "unit"], [])
P5["counts"] = {t: len(out[t][1]) for t in ("type_chart", "type_chart_game", "type_efficacy", "battle_constant", "field_effect", "field_effect_modifier", "nature",
                                            "status_condition", "status_condition_effect", "move_variant_link", "ability_effect", "item_effect")}
_dd5 = discreps[_D5:]
P5["discrepancies"] = collections.Counter(f"{d_[0]}:{d_[4]}" for d_ in _dd5)
P5["items"] = [{"table": d_[0], "row": d_[1], "claimed": d_[3], "rule": d_[4], "alternatives": json.loads(d_[5]), "note": d_[6]} for d_ in _dd5]
json.dump(P5, open(ROOT / "reports/phase5-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5a", json.dumps({"counts": P5["counts"], "published": dict(P5["published"]), "open": dict(P5["open"]), "missing_pages": P5["missing_pages"]}, ensure_ascii=False))
