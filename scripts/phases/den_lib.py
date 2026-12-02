"""Lot 5c-2 : lecture des pages de dens (Serebii, Bulbapedia) pour CONFIRMER les taux et les lieux des tables de PKHeX ; aucun texte n'est conservé."""
import html as _html, re


def parse_serebii_den(raw):
    """-> {"sword": [(name, {star: pct})], "shield": [...], "locations": [(area slug, area name, pool 'common'|'rare')]}"""
    res = {"sword": [], "shield": [], "locations": []}
    body = raw
    cut = body.find("Location of Den")
    sect, loc = (body[:cut], body[cut:]) if cut > 0 else (body, "")
    parts = re.split(r'<td class="(sword|shield)"', sect)
    for i in range(1, len(parts), 2):
        ver, seg = parts[i], parts[i + 1]
        rows = re.findall(r"<tr>(.*?)</tr>", seg, re.S)
        names = None
        for r in rows:
            if '<td class="pkmn">' in r and "<img" not in r:
                names = [_html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r'<td class="pkmn">(.*?)</td>', r, re.S)]
            elif names and "<b>Rarity</b>" in r:
                cells = re.findall(r"<td >(.*?)</td>", r, re.S)
                for n, c in zip(names, cells):
                    d = {}
                    for st, pc in re.findall(r"((?:&star;)+):\s*(\d+)%", c):
                        d[st.count("&star;")] = int(pc)
                    res[ver].append((n, d))
                names = None
    for slug, nm, pool in re.findall(r'<td class="fooevo" width="200"><a href="/pokearth/galar/([a-z0-9]+)\.shtml">(.*?)<br\s*/><i>(Common|Rare)', loc, re.S):
        res["locations"].append((slug, _html.unescape(nm).strip(), pool.lower()))
    return res


_ENT = re.compile(r"\{\{[Cc]atch/entry8/raid\|(\d+)\|([^|]+)\|(yes|no)\|(yes|no)\|([^|]*(?:\{\{[^}]*\}\}[^|]*)*)\|(\d)\|(\d+)%\|(\d+)%\|(\d+)%\|(\d+)%\|(\d+)%")


def parse_bulba_area(wt):
    """-> [{"den": 'A', "pool": 'common'|'rare', "rows": [(dex, name, sw, sh, [r1..r5])]}]"""
    out, den, pool = [], None, None
    for ln in wt.split("\n"):
        m = re.match(r"^==\s*([^=]+?)\s*==\s*$", ln)
        if m: den, pool = m.group(1), None; continue
        m = re.match(r"^===\s*(Common|Rare) pool\s*===\s*$", ln, re.I)
        if m: pool = m.group(1).lower(); out.append({"den": den, "pool": pool, "rows": []}); continue
        m = _ENT.search(ln)
        if m and out and out[-1]["pool"] == pool:
            out[-1]["rows"].append((int(m.group(1)), m.group(2).strip(), m.group(3) == "yes", m.group(4) == "yes", [int(x) for x in m.groups()[6:11]]))
    return out
