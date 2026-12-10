# Phase 5, lot 5g (end of phase 5, part 2): Pokemon Champions, version 1.3.0 (2026-12-02, the latest in Bulbapedia's version history and
# in Serebii's patch list on 2026-12-10). No game extraction exists for Champions: every fact needs Bulbapedia AND Serebii (Pokepedia has no
# structured regulation or roster list). No new table (schema unchanged): the reserved battle_format / battle_format_form are filled.
#   1. battle_format: the four regulation sets M-A to M-D, start and end dates (calendar days, both sources).
#   2. battle_format_form: the roster of the current set (Regular Roster M-D): forms listed by both sources (verification 'majority'),
#      forms listed by one source only (verification 'single-source', an open discrepancy each); labels that do not name one form are skipped.
P5G = collections.defaultdict(collections.Counter)
_D5G = len(discreps)
_MON = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}


def _cdoc(key):
    m_ = MAN[key]
    p_ = ROOT / m_["path"]
    return p_.read_text("latin-1" if p_.suffix == ".html" else "utf-8", "replace"), doc(m_["source_id"], m_["url"] + f" (oldid {m_['revision']})", m_["revision"], m_["sha256"])


B_VER, d_bver = _cdoc("bulbapedia:champions:Pokémon Champions")
B_REG, d_breg = _cdoc("bulbapedia:champions:Regulation Sets in Pokémon Champions")
B_LST, d_blst = _cdoc("bulbapedia:champions:List of Pokémon in Pokémon Champions")
S_PAT, d_spat = _cdoc("serebii:champions:patch")
S_RNK, d_srnk = _cdoc("serebii:champions:rankedbattle")
S_PKM, d_spkm = _cdoc("serebii:champions:pokemon")
_txt = lambda h: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))

# 0. version check (reported, not stored as a row)
_bv = re.findall(r'\| style="text-align:center" \| ([\d.]+)', B_VER[:B_VER.find("===iOS")])
_sv = re.findall(r"Version (\d+\.\d+\.\d+) Release Dates", _txt(S_PAT))
P5G["version"] = {"bulbapedia_latest": _bv[-1], "serebii_latest": _sv[0]}
assert _bv[-1] == _sv[0] == "1.3.0", P5G["version"]

# 1. regulation sets ------------------------------------------------------------------------------------------------------------------------
def _d(mon, day, year): return f"{int(year):04d}-{_MON[mon]:02d}-{int(day):02d}"
BREG = {}
for m in re.finditer(r"\[\[Regulation Set (M-[A-Z])\]\]'''.*?Run 1:'''<br>(\w+) (\d+), (\d{4})<br>.*?-----\s*(\w+) (\d+), (\d{4})<br>", B_REG, re.S):
    BREG[m.group(1)] = (_d(*m.group(2, 3, 4)), _d(*m.group(5, 6, 7)))
SREG = {}
_rt = _txt(S_RNK)
for m in re.finditer(r"Regulation (M-[A-Z]) (\w+) (\d+)(?:st|nd|rd|th) (\d{4}) - (\w+) (\d+)(?:st|nd|rd|th) (\d{4})", _rt[:_rt.find("List of Ranked Battle Seasons")]):
    SREG[m.group(1)] = (_d(*m.group(2, 3, 4)), _d(*m.group(5, 6, 7)))
P5G["regulations_seen"] = {"bulbapedia": sorted(BREG), "serebii": sorted(SREG)}
bf_rows = []
for reg in sorted(set(BREG) | set(SREG)):
    b, s = BREG.get(reg), SREG.get(reg)
    fid = "champions-reg-" + reg.lower()
    if b and s and b == s:
        row = [fid, "champions", b[0], b[1], canon({"regulation_set": reg})]
        bf_rows.append(row)
        p4_record("battle_format", row_key(fid), row, "majority", [("bulbapedia", d_breg, {"set": reg, "start": b[0], "end": b[1]}, True),
                                                                  ("serebii", d_srnk, {"set": reg, "start": s[0], "end": s[1]}, True)])
        P5G["battle_format"]["majority"] += 1
    else:
        discreps.append(("battle_format", row_key(fid), "*", canon(None), "open",
                         canon([{"source": "bulbapedia", "document_id": d_breg, "value": b}, {"source": "serebii", "document_id": d_srnk, "value": s}]),
                         f"regulation set {reg}: dates differ or missing in one source; not published"))
        P5G["battle_format"]["skipped"] += 1
out["battle_format"] = (["id", "game_id", "start_date", "end_date", "rules"], bf_rows)

# 2. roster of the current set (M-D) ---------------------------------------------------------------------------------------------------------
_FH = out["form"][0]
_BYSP = collections.defaultdict(list)
for r in out["form"][1]: _BYSP[int(r[_FH.index("species_id")])].append(dict(zip(_FH, r)))
_slug = lambda x: re.sub(r"[^a-z0-9]+", "-", x.lower().replace("é", "e")).strip("-")
_STRIP = re.compile(r"\b(form|forme|variety|mode|pattern|plumage|flower|cream)\b", re.I)
_ALIAS = {(711, "jumbo"): "711-super", (711, "medium-variety"): "711"}


def _form(sp, label):
    """Bulbapedia / Serebii form label -> one db form id, or None when absent or ambiguous."""
    fs = _BYSP.get(sp, [])
    dflt = next((f for f in fs if str(f["is_default"]) == "1"), None)
    if not label: return dflt["id"] if dflt else None
    s = _slug(label)
    if (sp, s) in _ALIAS: return _ALIAS[(sp, s)]
    base = dflt["slug"].split("-")[0] if dflt else ""
    for cand in (s, _slug(_STRIP.sub(" ", label))):
        if not cand: continue
        hit = [f for f in fs if f["slug"] == f"{base}-{cand}" or f["slug"].endswith("-" + cand)]
        if len(hit) == 1: return hit[0]["id"]
        if dflt and (dflt["slug"].endswith("-" + cand) or ("-" + cand + "-") in dflt["slug"] + "-"): return dflt["id"]
        hit = [f for f in fs if ("-" + cand + "-") in f["slug"] + "-"]
        if len(hit) == 1: return hit[0]["id"]
    return None


BL, B_BAD = {}, []
for row in re.findall(r"\{\{gdex/Champs\|([^}]*)\}\}", B_LST):
    p = row.split("|"); sp = int(p[0])
    ig, fm = re.search(r"ig=-([^|]*)", row), re.search(r"form=([^|]*)", row)
    lab = ig.group(1) if ig else ""
    if not ig and fm and fm.group(1) not in (p[1], "Normal"): lab = fm.group(1)
    if (sp, lab) in ((678, "Mega"), (978, "Mega")) or sp == 869 and lab not in ("", "Vanilla Cream"):   # one label for several db forms
        B_BAD.append({"species": sp, "label": lab, "reason": "label covers several forms"}); continue
    f_ = _form(sp, lab)
    if f_ is None: B_BAD.append({"species": sp, "label": lab, "reason": "no matching form"}); continue
    BL.setdefault(f_, {"species": sp, "label": lab or None, "since": p[-1] if re.fullmatch(r"\d+\.\d+\.\d+", p[-1]) else None})
SUF = {"": "", "-m": "Mega", "-mx": "Mega X", "-my": "Mega Y", "-mz": "Mega Z", "-a": "Alola", "-g": "Galar", "-h": "Hisui", "-e": "Eternal"}
SPEC = {(978, "-m"): "978-curly-mega", (978, "-md"): "978-droopy-mega", (978, "-ms"): "978-stretchy-mega"}
SL, S_BAD = {}, []
for d_, suf, name in re.findall(r'#(\d{4})\s*</td>.*?small/\d+(-[a-z0-9]+)?\.png".*?<a href="/pokedex-champions/[^"]*">([^<]*)<br', S_PKM, re.S):
    sp = int(d_)
    if (sp, suf) in SPEC: f_ = SPEC[(sp, suf)]
    elif suf in SUF and not (sp == 678 and suf == "-m"): f_ = _form(sp, SUF[suf])
    else: f_ = None
    if f_ is None: S_BAD.append({"species": sp, "suffix": suf, "name": name, "reason": "label covers several forms" if (sp, suf) in ((128, "-p"), (678, "-m")) else "no matching form"}); continue
    SL.setdefault(f_, {"species": sp, "name": name})
bff = []
fmt = "champions-reg-m-d"
if any(r[0] == fmt for r in bf_rows):
    for f_ in sorted(set(BL) | set(SL), key=lambda x: (int(re.match(r"\d+", x).group()), x)):
        row = [fmt, f_, 1]; bff.append(row)
        ob = [("bulbapedia", d_blst, {"form": f_, **BL[f_]}, True)] if f_ in BL else []
        ob += [("serebii", d_spkm, {"form": f_, **SL[f_]}, True)] if f_ in SL else []
        if len(ob) == 2:
            p4_record("battle_format_form", row_key(fmt, f_), row, "majority", ob); P5G["battle_format_form"]["majority"] += 1
        else:
            p4_record("battle_format_form", row_key(fmt, f_), row, "single-source", ob)
            other = "serebii" if f_ in BL else "bulbapedia"
            discreps.append(("battle_format_form", row_key(fmt, f_), "*", canon(row), "open",
                             canon([{"source": other, "document_id": d_spkm if other == "serebii" else d_blst, "value": "not listed"}]),
                             f"roster M-D: form listed by {ob[0][0]} only (single-source row)"))
            P5G["battle_format_form"]["single-source:" + ob[0][0]] += 1
out["battle_format_form"] = (["format_id", "form_id", "allowed"], bff)
P5G["skipped_labels"] = {"bulbapedia": B_BAD, "serebii": S_BAD}
P5G["since_version"] = collections.Counter(v["since"] or "unknown" for v in BL.values())
P5G["discrepancies_added"] = len(discreps) - _D5G
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P5G.items()}, open(ROOT / "reports/phase5g-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5g", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P5G.items() if k != "skipped_labels"}, ensure_ascii=False, default=list), len(B_BAD), len(S_BAD))
