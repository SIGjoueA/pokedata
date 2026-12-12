# Phase 7, lot 7f : sorties GO des formes Noyau de Météno (Minior) (schéma 1.11.0 inchangé ; plan §59).
# Le GAME_MASTER (rang 1) contient les 14 formes de Minior (7 noyaux + 7 météores), les mêmes gabarits que le cliché du 8 décembre : stats, types, attaques déjà
# dans go_pokemon / go_learnset. Il n'a ni date ni indicateur de sortie : la sortie d'une forme vient des trois pages qui la datent (Bulbapedia « Minior (GO) »,
# Pokémon GO Wiki « Minior », Serebii : une page par Pluie de Météno), trois extractions distinctes, comme pour les autres lignes go_release.
# Ajoutées : variante `normal` des noyaux Vert (Orionides, 2026-10-19), Jaune (Léonides, 2026-11-14), Rouge (Géminides, 2026-12-11, hémisphère nord) et Bleu (Géminides,
# 2026-12-11, hémisphère sud) : `is_regional` = 1 et `region_note` pour les deux derniers. Orange, Indigo et Violet : non sortis, pas de ligne (comme les autres formes
# non sorties). Chromatique des noyaux : aucune source ne le date : pas de ligne.
import json, re, collections

P7F = {"lot": "7f", "rows": [], "sources": {}, "counts": collections.Counter()}
_m7f = lambda k: _MAN[f"go7f:{k}"]
_rd7f = lambda k: (ROOT / _m7f(k)["path"]).read_text("utf-8", "replace")
_d7f = lambda k: doc(_m7f(k)["source_id"], _m7f(k)["url"], _m7f(k)["revision"], _m7f(k)["sha256"])
_MON = {m: i for i, m in enumerate("January February March April May June July August September October November December".split(), 1)}
_FORM7F = {"Red": "774-red", "Orange": "774-orange", "Yellow": "774-yellow", "Green": "774-green", "Blue": "774-blue", "Indigo": "774-indigo", "Violet": "774-violet"}
_iso = lambda mo, d, y=2026: f"{y}-{_MON[mo]:02d}-{int(d):02d}"
_HEMI = {"Northern": "Northern Hemisphere", "Southern": "Southern Hemisphere"}
EV7F = {}   # source -> colour -> (date, region)

# Bulbapedia : « * Orionids: October 19–24, 2026 » puis « ** Green Core Minior debuted … »
_b = _rd7f("bulbapedia"); _ev = None; EV7F["bulbapedia"] = {}
for ln in _b.split("\n"):
    m = re.match(r"\* \w+: (\w+) (\d+)[–-]", ln)
    if m and m.group(1) in _MON: _ev = _iso(m.group(1), m.group(2)); continue
    if _ev and ln.startswith("** "):
        cols = re.findall(r"(Red|Orange|Yellow|Green|Blue|Indigo|Violet) Core", ln.split("debuted")[0]) if "debuted" in ln else []
        for c in cols:
            hm = re.search(c + r" Core Minior being (?:\[\[[^\]]*\|exclusive\]\]|exclusive) to the (Northern|Southern) Hemisphere", ln) or re.search(c + r" Core Minior (?:being )?exclusive to the (Northern|Southern) Hemisphere", ln) \
                or re.search(r"and " + c + r" Core Minior being exclusive to the (Northern|Southern) Hemisphere", ln)
            EV7F["bulbapedia"][c] = (_ev, _HEMI[hm.group(1)] if hm else None)
# Pokémon GO Wiki : « ===Red Core Minior=== » puis {{Trivia/Release|December|11|2026|…}} et « available only in the Northern Hemisphere »
_p = _rd7f("pogowiki"); EV7F["pogowiki"] = {}
for c, sec in re.findall(r"===(\w+) Core Minior===\n(.*?)(?=\n===|\Z)", _p, re.S):
    m = re.search(r"\{\{Trivia/Release\|(\w+)\|(\d+)\|(\d{4})\|", sec)
    if m:
        hm = re.search(r"available only in the \[\[wikipedia:(Northern|Southern) Hemisphere", sec)
        EV7F["pogowiki"][c] = (_iso(m.group(1), m.group(2), int(m.group(3))), _HEMI[hm.group(1)] if hm else None)
# Serebii : « Release Dates : December 11th - … » et « Minior Catches as Red Core (Northern Hemisphere) »
EV7F["serebii"] = {}
for ev in ("orionids", "leonids", "geminids"):
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", _rd7f(f"serebii-{ev}"))))
    m = re.search(r"Release Dates : (\w+) (\d+)\w* - ", t)
    for c, hemi in re.findall(r"Minior Catches as (Red|Orange|Yellow|Green|Blue|Indigo|Violet) Core(?: \((Northern|Southern) Hemisphere\))?", t):
        EV7F["serebii"][c] = (_iso(m.group(1), m.group(2)), _HEMI[hemi] if hemi else None)
assert {c for s in EV7F.values() for c in s} == {"Red", "Yellow", "Green", "Blue"}, {s: sorted(v) for s, v in EV7F.items()}
P7F["sources"] = {s: {c: list(v) for c, v in d.items()} for s, d in EV7F.items()}

_forms7f = {r[0] for r in out["form"][1]}; _gp7f = {r[0] for r in out["go_pokemon"][1]}; _prior7f = {(r[0], r[1]) for r in out["go_release"][1]}
_pg7f = {r["form_id"]: r for r in read_csv("go_release")}
_docs7f = {"bulbapedia": _d7f("bulbapedia"), "pogowiki": _d7f("pogowiki")}
_serdoc = {"2026-10-19": _d7f("serebii-orionids"), "2026-11-14": _d7f("serebii-leonids"), "2026-12-11": _d7f("serebii-geminids")}
_csv7f = {(r["form_id"], r["variant"]) for r in read_csv("go_release")}
for c in ("Green", "Yellow", "Red", "Blue"):
    fid = _FORM7F[c]
    assert fid in _forms7f and fid in _gp7f and (fid, "normal") not in _prior7f, fid
    votes = {s: EV7F[s][c] for s in EV7F if c in EV7F[s]}
    cnt = collections.Counter(votes.values()); (best, n), = cnt.most_common(1)
    assert n >= 2, (c, votes)
    date, region = best
    row = [fid, "normal", date, None, 1 if region else 0, region, "released"]
    obs = []
    for s, (d_, r_) in votes.items():
        dd = _serdoc[d_] if s == "serebii" else _docs7f[s]
        obs.append((s, dd, {"release_status": "released", "released_on": d_, **({"region": r_} if r_ else {})}, (d_, r_) == best))
    p4_record("go_release", row_key(fid, "normal"), row, "unanimous" if n == len(votes) == 3 else "majority", obs)
    out["go_release"][1].append(row)
    P7F["rows"].append({"form_id": fid, "released_on": date, "region": region, "votes": {s: list(v) for s, v in votes.items()}})
    P7F["counts"]["rows"] += 1
    if (fid, "normal") not in _csv7f: EXTRA_UPDATE_ITEMS.append(["go_release", row_key(fid, "normal"), "*", "insert", None, canon([date, region]), None])
P7F["counts"] = dict(P7F["counts"])
json.dump(P7F, open(ROOT / "reports/phase7f-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True)
print("phase7f", json.dumps(P7F["counts"]), [(r["form_id"], r["released_on"], r["region"]) for r in P7F["rows"]])
