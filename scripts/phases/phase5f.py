# Phase 5, lot 5f (end of phase 5, part 1): GO Battle League seasons, cups and schedule, and the Sword/Shield distribution dens.
# Schema 1.10.0 (migration 0011). Rank 1 only for the facts; the two wikis (Pokemon GO Wiki, Serebii) vote on the season numbers and are
# compared with the GAME_MASTER boundaries. Game data only otherwise: one verification and one citation per row.
#   1. go_season: the 32 periods between consecutive COMBAT_COMPETITIVE_SEASON_SETTINGS end times (the 2099 sentinel is skipped).
#   2. go_cup (115 COMBAT_LEAGUE_* templates), go_cup_pokemon (whitelists, banlists, bannedPokemon), go_cup_schedule (VS_SEEKER_SCHEDULE_SETTINGS).
#   3. go_setting: COMBAT_RANKING_SETTINGS[_Sn] (pvp.ranking.*) and the season rating / ranking adjustment.
#   4. raid_boss / raid_tier: the Sword/Shield distribution dens (PKHeX EncounterStatic8ND, tables Dist_SW and Dist_SH), tier 'event'.
P5F = collections.defaultdict(collections.Counter)
_D5F = len(discreps)
_ISO = lambda ms: _dt.datetime.fromtimestamp(int(ms) / 1000, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
_MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}


def _rec5f(table, rk, row, obs_val, extra_obs=()):
    p4_record(table, rk, row, "game-data", [("go-gm", d_gmd, obs_val, True), *extra_obs])
    P5F[table]["rows"] += 1


def _open5f(table, rk, col, val, note, alts=()):
    discreps.append((table, rk, col, canon(val), "open", canon(list(alts)), note))
    P5F["open"][note.split(":")[0]] += 1


# 1. Seasons ----------------------------------------------------------------------------------------------------------------------------------
_ends = [int(x) for x in GMD["COMBAT_COMPETITIVE_SEASON_SETTINGS"]["combatCompetitiveSeasonSettings"]["seasonEndTimeTimestamp"]]
assert _ends == sorted(_ends) and _ends[-1] > 4e12, "the last end time is the far-future sentinel"
P5F["sentinel_skipped"] = {"ends_at": _ISO(_ends[-1])}
_ends = _ends[:-1]
_TITLES = {}
for _ss in GMD["VS_SEEKER_SCHEDULE_SETTINGS"]["vsSeekerScheduleSettings"]["seasonSchedules"]:
    _TITLES[min(int(w["startTimeMs"]) for w in _ss["vsSeekerSchedules"])] = _ss["seasonTitle"]


def _label(k):   # public label of period k = [ends[k-1], ends[k]] (Pokemon GO Wiki and Serebii): 0 preseason, 1 a 20-minute gap, 2..11 seasons 1..10, 12 interlude, 13.. seasons 11..
    if k == 0: return "preseason", None
    if k == 1: return "gap", None
    if k <= 11: return "season", k - 1
    if k == 12: return "interlude", None
    return "season", k - 2


def _wiki_ends():
    res = {"pogowiki": {}, "serebii": {}}
    for m in re.finditer(r"\*\[\[(Preseason|Interlude Season|Season (\d+))\]\]\s*&ndash;\s*(\w+)\s*\{\{Nth\|(\d+)\}\}(?:,\s*(\d{4}))?\s*to\s*(?:(\w+)\s*)?\{\{Nth\|(\d+)\}\}", F_BL):
        res["pogowiki"][m.group(1)] = (_MONTHS.get(m.group(6) or m.group(3)), int(m.group(7)))
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", S_BL))
    txt = txt[txt.find("List of GO Battle League Seasons"):]
    for m in re.finditer(r"(Preseason|Interlude Season|Season \d+) (\w+) (\d+)(?:st|nd|rd|th)(?: \d{4})?(?: \d\d:\d\d UTC)? - (\w+) (\d+)(?:st|nd|rd|th)", txt):
        res["serebii"].setdefault(m.group(1), (_MONTHS.get(m.group(4)), int(m.group(5))))
    return res
_WIKI = _wiki_ends()
P5F["wiki_entries"] = {k: len(v) for k, v in _WIKI.items()}
_DOCW = {"pogowiki": d_fbl, "serebii": d_sbl}


def _close(ms, md):   # the wiki date is the local calendar date of the boundary: accept the UTC date and its neighbours
    d0 = _dt.datetime.fromtimestamp(ms / 1000, _dt.timezone.utc).date()
    return any((d0 + _dt.timedelta(days=x)).month == md[0] and (d0 + _dt.timedelta(days=x)).day == md[1] for x in (-1, 0, 1))


season_rows, SEASON_AT = [], []
for k, end in enumerate(_ends):
    kind, num = _label(k)
    start = _ends[k - 1] if k else None
    title = _TITLES.get(start) if start is not None else None
    row = [k, GMD_DATE, None, _ISO(start) if start is not None else None, _ISO(end), kind, num, title]
    season_rows.append(row); SEASON_AT.append((start, end, k))
    lab = {"preseason": "Preseason", "interlude": "Interlude Season", "season": f"Season {num}", "gap": None}[kind]
    obs = []
    if lab:
        for src in ("pogowiki", "serebii"):
            md = _WIKI[src].get(lab)
            if md is None:
                P5F["no_wiki_entry"][f"{src}:{lab}"] += 1; continue
            ok = _close(end, md)
            obs.append((src, _DOCW[src], {"period": lab, "ends": {"month": md[0], "day": md[1]}}, ok))
            P5F["wiki_end_" + ("agrees" if ok else "differs")][src] += 1
    _rec5f("go_season", row_key(k, GMD_DATE), row, {"template": "COMBAT_COMPETITIVE_SEASON_SETTINGS", "ordinal": k, "start_ms": start, "end_ms": end,
                                                    "seasonTitle": title}, obs)
    P5F["season_kinds"][kind] += 1
out["go_season"] = (["ordinal", "valid_from", "valid_to", "starts_at", "ends_at", "kind", "number", "gm_title"], season_rows)
for r_ in season_rows:
    if r_[7] is not None:
        _open5f("go_season", row_key(r_[0], GMD_DATE), "gm_title", r_[7],
                f"season label: the GAME_MASTER schedule titles the period {r_[3]} - {r_[4]} '{r_[7]}'; the wikis number it {r_[6]}; both kept (number from the wikis, gm_title as written)",
                [{"source": "go-gm", "document_id": d_gmd, "value": r_[7]}, {"source": "serebii", "document_id": d_sbl, "value": r_[6]}])

# 2. Cups ---------------------------------------------------------------------------------------------------------------------------------------
_CLASS = lambda c: c.replace("POKEMON_CLASS_", "").lower().replace("_", "-")
LEAGUES = {t: d["combatLeague"] for t, d in sorted(GMD.items()) if "combatLeague" in d}
_PARENTS = {c.get("battlePartyCombatLeagueTemplateId") for c in LEAGUES.values()} - {None}
assert _PARENTS <= set(LEAGUES), _PARENTS - set(LEAGUES)
_OPEN_FORMS = []


def _resolve(e):
    """-> (species_id | None, [form_id | None], [forms not found in go_pokemon]); an unknown species is skipped, a list with unknown forms keeps the others."""
    pid = e["id"]
    if pid not in _DEX: return None, [], []
    forms = list(e.get("forms") or ([e["form"]] if e.get("form") else []))
    if not forms: return _DEX[pid], [None], []
    fids, bad = [], []
    for f in forms:
        fid = _form_of(pid) if f == "FORM_UNSET" else _form_of(pid, f)
        if fid is None: bad.append(f)
        elif fid not in fids: fids.append(fid)
    return _DEX[pid], fids, bad


cup_rows, cp_rows, cp_seen = [], [], set()
for tid, c in LEAGUES.items():
    cond = {}
    for p in c["pokemonCondition"]: cond.setdefault(p["type"], []).append(p)
    lim = cond["WITH_POKEMON_CP_LIMIT"][0]["withPokemonCpLimit"]; assert set(lim) == {"maxCp"}, tid
    caught = cond.get("POKEMON_CAUGHT_TIMESTAMP", [{}])[0].get("pokemonCaughtTimestamp", {})
    classes = sorted({_CLASS(x) for p in cond.get("POKEMON_BANLIST", []) for x in (p["pokemonBanList"].get("groupCondition") or {}).get("pokemonClass", [])})
    types = sorted({GO_TYPE[t] for p in cond.get("WITH_POKEMON_TYPE", []) for t in p["withPokemonType"]["pokemonType"]})
    unlock = [{k_: v_ for k_, v_ in {"type": {"WITH_UNIQUE_POKEMON": "unique-pokemon", "WITH_POKEMON_CP_LIMIT": "cp-limit"}[u["type"]], "min_pokemon": u.get("minPokemonCount"),
                                     "min_cp": (u.get("withPokemonCpLimit") or {}).get("minCp"), "max_cp": (u.get("withPokemonCpLimit") or {}).get("maxCp")}.items() if v_ is not None}
              for u in c.get("unlockCondition", [])]
    kind = "default" if tid.startswith("COMBAT_LEAGUE_DEFAULT_") else "vs-seeker" if tid.startswith("COMBAT_LEAGUE_VS_SEEKER_") else "safari"
    assert tid.startswith(f"COMBAT_LEAGUE_{ {'default': 'DEFAULT', 'vs-seeker': 'VS_SEEKER', 'safari': 'SAFARI'}[kind] }_"), tid
    flag = lambda k_: None if k_ not in c else int(bool(c[k_]))
    row = [tid, GMD_DATE, None, kind, c["title"], c["leagueType"].lower(), c["badgeType"].split("_")[1].lower(), c.get("battlePartyCombatLeagueTemplateId"), int(c["enabled"]),
           c["pokemonCount"], lim["maxCp"], (cond.get("POKEMON_LEVEL_RANGE") or [{}])[0].get("pokemonLevelRange", {}).get("maxLevel"), int("WITH_UNIQUE_POKEMON" in cond),
           canon(types) if types else None, _ISO(caught["afterTimestamp"]) if caught.get("afterTimestamp") else None,
           _ISO(caught["beforeTimestamp"]) if caught.get("beforeTimestamp") else None, canon(classes) if classes else None,
           flag("allowTempEvos"), flag("removeTempEvoSelfCpBoostAdditionalLevels"), flag("allowTempEvoCpDownscaling"), canon(unlock) if unlock else None]
    cup_rows.append(row)
    _rec5f("go_cup", row_key(tid, GMD_DATE), row, {"template": tid, "title": c["title"], "leagueType": c["leagueType"], "pokemonCount": c["pokemonCount"], "maxCp": lim["maxCp"]})
    P5F["cup_kinds"][kind] += 1
    # lists
    lists = [("whitelist", e) for p in cond.get("POKEMON_WHITELIST", []) for e in p["pokemonWhiteList"]["pokemon"]]
    lists += [("banlist", e) for p in cond.get("POKEMON_BANLIST", []) for e in p["pokemonBanList"]["pokemon"]]
    lists += [("banned", {"id": b}) for b in c.get("bannedPokemon", [])]
    for lst, e in lists:
        sp, fids, bad = _resolve(e)
        if sp is None or bad:
            _OPEN_FORMS.append([tid, lst, e, bad]); P5F["unresolved_entries"][lst + (" (species)" if sp is None else " (forms)")] += 1
        for fid in fids:
            k_ = (tid, lst, sp, fid)
            if k_ in cp_seen: P5F["duplicate_entries_merged"][lst] += 1; continue
            cp_seen.add(k_)
            r_ = [tid, GMD_DATE, None, lst, sp, fid]; cp_rows.append(r_)
            _rec5f("go_cup_pokemon", row_key(tid, lst, sp, fid, GMD_DATE), r_, {"template": tid, "list": lst, "pokemonId": e["id"], **({"forms": e["forms"]} if "forms" in e else {}),
                                                                            **({"form": e["form"]} if "form" in e else {})})
            P5F["cup_pokemon_" + lst]["rows"] += 1
out["go_cup"] = (["id", "valid_from", "valid_to", "kind", "title_key", "league_type", "badge", "parent_id", "enabled", "team_size", "cp_max", "level_max", "unique_species", "types",
                  "caught_after", "caught_before", "banned_classes", "allow_temp_evos", "remove_temp_evo_cp_boost", "temp_evo_cp_downscaling", "unlock"], cup_rows)
out["go_cup_pokemon"] = (["cup_id", "valid_from", "valid_to", "list", "species_id", "form_id"], cp_rows)
for tid, lst, e, bad in _OPEN_FORMS:
    _open5f("go_cup_pokemon", row_key(tid, lst, e["id"], GMD_DATE), "form_id", None,
            ("cup list entry skipped: species without a GAME_MASTER template" if e["id"] not in _DEX else
             f"cup list entry partly skipped: form(s) {bad} not found in go_pokemon, the other listed forms are kept"),
            [{"source": "go-gm", "document_id": d_gmd, "value": {"cup": tid, "list": lst, **e}}])
P5F["unresolved_entries_total"] = len(_OPEN_FORMS)

# 2c. Schedule ----------------------------------------------------------------------------------------------------------------------------------
sched_rows = []
for ss in GMD["VS_SEEKER_SCHEDULE_SETTINGS"]["vsSeekerScheduleSettings"]["seasonSchedules"]:
    for wk, w in enumerate(sorted(ss["vsSeekerSchedules"], key=lambda w: int(w["startTimeMs"])), 1):
        st, en = int(w["startTimeMs"]), int(w["endTimeMs"])
        ordn = next((k for a, b, k in SEASON_AT if a is not None and a <= st < b), None)
        for tid in w["vsSeekerLeagueTempalteId"]:
            assert tid in LEAGUES, tid
            r_ = [_ISO(st), _ISO(en), tid, GMD_DATE, None, ordn, wk]; sched_rows.append(r_)
            _rec5f("go_cup_schedule", row_key(_ISO(st), tid, GMD_DATE), r_, {"template": "VS_SEEKER_SCHEDULE_SETTINGS", "seasonTitle": ss["seasonTitle"], "week": wk, "league": tid})
out["go_cup_schedule"] = (["starts_at", "ends_at", "cup_id", "valid_from", "valid_to", "season_ordinal", "week"], sched_rows)
P5F["schedule_weeks"] = len({(r[0], r[1]) for r in sched_rows})

# 3. Rank rules and season adjustments (go_setting) --------------------------------------------------------------------------------------------
gs_hdr, gs_rows = out["go_setting"]
def _setting(k, v, tpl):
    r_ = [k, GMD_DATE, None, canon(v), None]; gs_rows.append(r_)
    _rec5f("go_setting", row_key(k, GMD_DATE), r_, {"template": tpl, "key": k, "value": v})
for t in sorted(GMD):
    if t == "COMBAT_RANKING_SETTINGS" or t.startswith("COMBAT_RANKING_SETTINGS_S"):
        _setting("pvp.ranking." + ("default" if t == "COMBAT_RANKING_SETTINGS" else t.rsplit("_", 1)[1].lower()), GMD[t]["combatRankingProtoSettings"], t)
        P5F["go_setting"]["ranking_rulesets"] += 1
_cs = GMD["COMBAT_COMPETITIVE_SEASON_SETTINGS"]["combatCompetitiveSeasonSettings"]
_setting("pvp.season.rating_adjustment", _cs["ratingAdjustmentPercentage"], "COMBAT_COMPETITIVE_SEASON_SETTINGS")
_setting("pvp.season.ranking_adjustment", _cs["rankingAdjustmentPercentage"], "COMBAT_COMPETITIVE_SEASON_SETTINGS")
out["go_setting"] = (gs_hdr, gs_rows)

# 4. Distribution dens (PKHeX EncounterStatic8ND) ----------------------------------------------------------------------------------------------
d_dist = doc("pkhex", f"{PKXREV} · Encounters8Nest (Dist_SW, Dist_SH)", PKXREV, file_sha(DUMP / "nests_8.json"))
rb_hdr, rb_rows = out["raid_boss"]; rt_hdr, rt_rows = out["raid_tier"]
next_id = max([r[0] for r in rb_rows] + [0]) + 1
DIST = {}
for e in NESTS:
    if e["_table"] not in ("Dist_SW", "Dist_SH"): continue
    mv = tuple(m for m in e["Moves"] if m)
    k = (e["Index"], e["Species"], e["Form"], e["Level"], e["DynamaxLevel"], e["FlawlessIVCount"], int(bool(e["CanGigantamax"])), e["Ability"], e["Shiny"], mv)
    d = DIST.setdefault(k, {"ver": set(), "idx": {}})
    d["ver"].add("sword" if e["Version"] == "SW" else "shield"); d["idx"][e["_table"]] = e["_index"]
    P5F["pkhex_entries"][e["_table"]] += 1
for k in sorted(DIST, key=lambda k: (k[0], k[1], k[2], k[3], k[4], k[5], k[7], k[8], k[9], sorted(DIST[k]["ver"]))):
    ev, sp, fi, lvl, dyn, flaw, gmax, abil, shiny, mv = k
    fids = mforms(sp, fi, "sw")
    if not fids:
        P5F["unmapped"]["form"] += 1; P5F.setdefault("unmapped_list", []).append({"event_index": ev, "species": sp, "form": fi}); continue
    vers = DIST[k]["ver"]
    extra = {"event_index": ev, "level": lvl, "dynamax_level": dyn, "flawless_ivs": flaw, "ability": abil, "shiny": shiny, "pkhex_table": sorted(DIST[k]["idx"])}
    row = [next_id, "sw", "event", "max-raid", fids[0], None if len(vers) == 2 else next(iter(vers)), None, None, gmax, None, None, None,
           0 if shiny == "Never" else 1, canon(list(mv)) if mv else None, canon(extra)]
    next_id += 1; rb_rows.append(row)
    p4_record("raid_boss", row_key(row[0]), row, "game-data", [("pkhex", d_dist, {"species": sp, "form": fi, "event_index": ev, "level": lvl, "versions": sorted(vers),
                                                                                    "tables": sorted(DIST[k]["idx"]), "gigantamax": bool(gmax)}, True)])
    P5F["raid_boss"]["rows"] += 1; P5F["raid_boss_shared_sword_shield" if len(vers) == 2 else "raid_boss_single_version"]["rows"] += 1
if ("sw", "event", "max-raid") not in {(r[0], r[1], r[2]) for r in rt_rows}:
    r_ = ["sw", "event", "max-raid", None, None, None, None, None]; rt_rows.append(r_)
    p4_record("raid_tier", row_key("sw", "event", "max-raid"), r_, "game-data", [("pkhex", d_dist, {"game": "sw", "tier": "event", "bosses": P5F["raid_boss"]["rows"]}, True)])
    P5F["raid_tier"]["rows"] += 1
out["raid_boss"] = (rb_hdr, rb_rows); out["raid_tier"] = (rt_hdr, rt_rows)
P5F["distribution_events"] = len({k[0] for k in DIST})
P5F["discrepancies_added"] = len(discreps) - _D5F
P5F["unmapped_list"] = P5F.get("unmapped_list", [])[:50]
json.dump({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P5F.items()}, open(ROOT / "reports/phase5f-details.json", "w"), ensure_ascii=False, indent=1, sort_keys=True, default=list)
print("phase5f", json.dumps({k: dict(v) if isinstance(v, collections.Counter) else v for k, v in P5F.items() if k != "unmapped_list"}, ensure_ascii=False, default=list))
