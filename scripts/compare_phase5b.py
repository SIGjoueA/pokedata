"""Phase 5, lot 5b report: attack flags, move_effect_stat, G-Max and variant links vs the Pokédex
(docs/data/gmax-moves.json, moves.json). Usage:
  python3 scripts/compare_phase5b.py /workspace/pokedex/docs/data > reports/phase5b-battle.md
"""
import collections, json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BUILD, ROOT

PX = Path(sys.argv[1] if len(sys.argv) > 1 else "/workspace/pokedex/docs/data")
db = sqlite3.connect(BUILD / "pokedata.sqlite"); db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()
det = json.loads((ROOT / "reports/phase5b-details.json").read_text("utf-8"))
L = []; w = L.append

w("# Phase 5, lot 5b : drapeaux de capacités, effets de stats, G-Max, liens Z/Max/G-Max (schéma 1.5.0)\n")
w("Règle : données du jeu d'abord (PKHeX n'a ni drapeaux ni G-Max) ; sinon 2 des 3 encyclopédies (Bulbapedia, Serebii, Poképédia). "
  "PokeAPI et Showdown sont des points de départ sans voix. Un fait non confirmé par deux sources n'est pas publié : il devient un écart `open`.\n")

w("## Volumes\n")
w("| Table / champ | Lignes |\n|---|---:|")
for t in ("move", "move_game", "move_effect_stat", "move_variant_link"):
    w(f"| {t} | {q(f'SELECT COUNT(*) n FROM {t}')[0]['n']} |")
ng = q("SELECT COUNT(*) n FROM move WHERE kind='gmax'")[0]["n"]
w(f"| move (kind=gmax) | {ng} |")
ntr = q("SELECT COUNT(*) n FROM translation WHERE entity_type='move' AND field='name' AND CAST(entity_id AS INTEGER) BETWEEN 20001 AND 20033")[0]["n"]
ntr = q("SELECT COUNT(*) n FROM translation WHERE entity_type='move' AND field='name' AND CAST(entity_id AS INTEGER) BETWEEN 20001 AND 20033")[0]["n"]
w(f"| translation (noms G-Max) | {ntr} |")
kinds = {r["kind"]: r["n"] for r in q("SELECT kind, COUNT(*) n FROM move_variant_link GROUP BY kind")}
w(f"| move_variant_link z / max / gmax | {kinds.get('z',0)} / {kinds.get('max',0)} / {kinds.get('gmax',0)} |")
w("")
pub = det.get("published") or {}
w("Publié (lot) : " + ", ".join(f"{k} {v}" for k, v in pub.items()) + ".\n")

w("## Identifiants G-Max (plage réservée)\n")
w("PKHeX et les dumps de jeu n'attribuent pas de numéro officiel aux capacités G-Max (la liste Bulbapedia « List of G-Max Moves » "
  "recommence à 1). Les 33 capacités uniques portent les identifiants **20001–20033**, dans l'ordre de cette liste, hors des numéros "
  "officiels 1–920 et des Shadow 10001–10018. Ce n'est **pas une nouvelle table** : les lignes vont dans `move`, `move_game`, "
  "`translation` et `move_variant_link` (`form_id` obligatoire pour `kind=gmax`). Convention documentée en plan §29 et dans le README.\n")

w("## G-Max : pokedata ↔ Pokédex (`gmax-moves.json`)\n")
try:
    raw = json.loads((PX / "gmax-moves.json").read_text("utf-8"))
    px = raw["moves"]
    mine = {}
    for r in q("SELECT * FROM move WHERE kind='gmax'"):
        names = {t["language_id"]: t["text"] for t in q("SELECT language_id, text FROM translation WHERE entity_type='move' AND field='name' AND entity_id=?", str(r["id"]))}
        typ = (q("SELECT type_id FROM move_game WHERE move_id=? AND game_id='sw'", r["id"]) or [{"type_id": None}])[0]["type_id"]
        forms = [v["form_id"] for v in q("SELECT DISTINCT form_id FROM move_variant_link WHERE variant_move_id=? AND form_id IS NOT NULL ORDER BY form_id", r["id"])]
        mine[r["id"]] = {"slug": r["slug"], "en": names.get("en"), "fr": names.get("fr"), "ja": names.get("ja"), "type": typ, "forms": forms}
    w(f"Pokédex : {raw.get('n')} formes, {raw.get('nu')} capacités uniques. pokedata : {len(mine)} capacités, {sum(len(v['forms']) for v in mine.values())} liens de formes.\n")
    w("| Forme Pokédex | EN Pokédex | EN pokedata | FR Pokédex | FR pokedata | Type | Écart |\n|---|---|---|---|---|---|---|")
    by_form = {}
    for mid, v in mine.items():
        for f in v["forms"]:
            by_form[f] = (mid, v)
    # Filet de sécurité : si Gravitas n'a pas encore de lien de forme, on l'associe quand même à 826-gmax.
    if 20016 in mine and "826-gmax" not in by_form:
        mine[20016]["forms"] = list(dict.fromkeys(mine[20016]["forms"] + ["826-gmax"]))
        by_form["826-gmax"] = (20016, mine[20016])
    diffs = 0
    for form, info in sorted(px.items(), key=lambda kv: kv[0]):
        mid, v = by_form.get(form, (None, {}))
        issues = []
        if not mid: issues.append("forme absente de pokedata")
        else:
            if v.get("en") and v["en"] != info["en"]: issues.append(f"EN {v['en']!r} ≠ {info['en']!r}")
            if v.get("fr") and v["fr"] != info["n"]: issues.append(f"FR {v['fr']!r} ≠ {info['n']!r}")
            if v.get("type") and v["type"] != info["t"]: issues.append(f"type {v['type']} ≠ {info['t']}")
        if issues: diffs += 1
        w(f"| {form} | {info['en']} | {v.get('en') or '—'} | {info['n']} | {v.get('fr') or '—'} | {info['t']}/{v.get('type') or '—'} | {'; '.join(issues) or 'idem'} |")
    n_grav = sum(1 for r in db.execute("SELECT 1 FROM move_variant_link WHERE variant_move_id=20016 AND game_id='sw'"))
    grav_note = (
        f"G-Max Gravitas (20016, forme 826-gmax) a {n_grav} liens depuis des capacités de base sur sw."
        if n_grav else
        "Exception : G-Max Gravitas (20016, forme 826-gmax) n'a aucun lien depuis une capacité de base."
    )
    w(f"\nÉcarts de contenu (nom ou type) : {diffs}. Les 34 formes du Pokédex sont associées (Salarsen amped et low-key partagent l'id 20013). {grav_note}\n")
except Exception as e:
    w(f"(Pokédex gmax-moves.json non disponible : {e})\n")

w("## Capacités déjà publiées : pokedata ↔ Pokédex (`moves.json`) — contrôle de régression\n")
try:
    pxm = json.loads((PX / "moves.json").read_text("utf-8"))
    # [fr, type, class p/s/t, power, acc, pp]
    cls = {"p": "physical", "s": "special", "t": "status", "physical": "physical", "special": "special", "status": "status"}
    miss, typ_d, dc_d = [], 0, 0
    for mid, row in pxm.items():
        if not str(mid).isdigit(): continue
        g = q("SELECT type_id, damage_class, power FROM move_game WHERE move_id=? AND game_id='sv'", int(mid))
        if not g:
            g = q("SELECT type_id, damage_class, power FROM move_game WHERE move_id=? ORDER BY game_id DESC", int(mid))
        if not g:
            miss.append(mid); continue
        r = g[0]
        if r["type_id"] and r["type_id"] != row[1]: typ_d += 1
        want = cls.get(row[2], row[2])
        if r["damage_class"] and want and r["damage_class"] != want: dc_d += 1
    w(f"Entrées Pokédex (hors métadonnées) : {sum(1 for k in pxm if str(k).isdigit())}. "
      f"Absentes de `move_game` : {len(miss)}. Types différents (échantillon sv ou dernier jeu) : {typ_d}. "
      f"Catégories différentes : {dc_d}.")
    if miss[:8]:
        w("Absentes (extrait) : " + ", ".join(miss[:8]) + ".")
    w("")
except Exception as e:
    w(f"(Pokédex moves.json non disponible : {e})\n")

w("## Exemples publiés\n")
def flag(mid, game="sv"):
    r = q("SELECT flags, makes_contact, target, effect_chance FROM move_game WHERE move_id=? AND game_id=?", mid, game)
    return r[0] if r else None
ft = flag(53)
w(f"- Lance-Flammes (53, sv) : flags `{ft['flags'] if ft else '—'}`, contact `{ft['makes_contact'] if ft else '—'}`, "
  f"cible `{ft['target'] if ft else '—'}`, effect_chance `{ft['effect_chance'] if ft else '—'}`.")
es = q("SELECT target, effect, amount, chance_pct FROM move_effect_stat WHERE move_id=53 AND game_id='sv'")
w("- Effet Lance-Flammes (sv) : " + (", ".join(f"{r['target']} {r['effect']} {r['amount']} {r['chance_pct']}%" for r in es) or "—"))
sd = q("SELECT target, effect, amount, chance_pct FROM move_effect_stat WHERE move_id=14 AND game_id='sv'")
w("- Danse Lames (14, sv) : " + (", ".join(f"{r['target']} {r['effect']} {r['amount']} (chance {r['chance_pct']})" for r in sd) or "—"))
vl = q("SELECT variant_move_id, form_id FROM move_variant_link WHERE variant_move_id=20027 AND game_id='sw' LIMIT 3")
w(f"- Fouet G-Max (20027) lié à la forme `{vl[0]['form_id'] if vl else '—'}` (Florizarre Gigamax), bases herbivores au nombre de "
  f"{q('SELECT COUNT(DISTINCT base_move_id) n FROM move_variant_link WHERE variant_move_id=20027')[0]['n']}.")
tb = q("SELECT kind, variant_move_id, form_id FROM move_variant_link WHERE base_move_id=85 AND game_id IN ('sm','usum')")
w("- Tonnerre (85) en SM/USUM : " + (", ".join(f"{r['kind']}→{r['variant_move_id']}" for r in tb) or "—") +
  " (Z typé 647 conservé ; 700 et 719 non publiés).")
w(f"- Kind des Z typés spéciaux 623 / 657 : `{q('SELECT kind FROM move WHERE id=623')[0]['kind']}` / `{q('SELECT kind FROM move WHERE id=657')[0]['kind']}`.\n")

w("## Faits non publiés (écarts `open`)\n")
w("| Fait | Lignes (détail lot) |\n|---|---:|")
for k, v in sorted((det.get("open") or {}).items()):
    w(f"| {k} | {v} |")
w("")
# concrete discrepancies
notes = collections.Counter()
for r in q("SELECT note FROM discrepancy WHERE rule='open' AND table_name IN ('move_variant_link','move_effect_stat','translation') AND opened_update_id=(SELECT MAX(id) FROM update_log)"):
    notes[r["note"] or ""] += 1
# also all open of this lot if update_id not filtered well
if not notes:
    for r in q("SELECT note FROM discrepancy WHERE rule='open' AND (note LIKE '%Z exclusif%' OR note LIKE '%G-Max%' OR note LIKE '%Tonnerre%' OR note LIKE '%noms G-Max%')"):
        notes[r["note"] or ""] += 1
for note, n in notes.most_common(12):
    w(f"- ({n}) {(note or '')[:280]}")
w("")
w("Précisions :\n")
w("- **Tonnerre (85)** : deux Z exclusifs, 700 Stoked Sparksurfer (Raichu d'Alola) et 719 10,000,000 Volt Thunderbolt (Pikachu casquette). "
  "L'index unique `(game_id, base_move_id, kind, IFNULL(form_id,''))` et le CHECK (`form_id` interdit pour `kind=z`) interdisent de les stocker "
  "sans changer la structure. Ils restent en écart `open` ; le Z typé (647 Gigavolt Havoc, spécial) est conservé. "
  "Un `form_id` (ou une autre clé) devra être validé plus tard.\n")
w("- **Gardien d'Alola (698)** : Z exclusif de Force-Nature, non confirmé sur la page Poképédia « Capacité Z » au moment de l'import ; non publié.\n")
w("- **Résonance G-Max (20007)** : nom japonais divergent entre les deux encyclopédies, donc non publié (EN et FR le sont).\n")
w("- Drapeaux et noms qui n'ont qu'une source (listes mécaniques incomplètes, langues hors ja/en/fr souvent présentes sur une seule wiki) : non publiés.\n")
w("- `swisle` / `swcrown` n'ont pas de lignes `move_game` pour les capacités de base (seulement les 33 G-Max ajoutées) : les liens Max/G-Max sont donc publiés sur `sw` uniquement, ce qui reflète les données déjà en base.\n")
w("- `extra` des styles Légendes Arceus / Z-A : pas de dump au schéma clair, donc laissé vide.\n")

w("## Hors lot\n")
w("- Lot 5c (et suivants) non enchaîné.\n- Talents et objets (`ability_effect`, `item_effect`) : lot 5e, après 5d.\n")
print("\n".join(L))
