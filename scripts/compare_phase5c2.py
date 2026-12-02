"""Lot 5c-2 report: Sword/Shield Dynamax dens, Max Lair and Crown Tundra crystals."""
import collections, json, sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
db = sqlite3.connect(ROOT / "build" / "pokedata.sqlite")
db.row_factory = sqlite3.Row
q = lambda s, *a: db.execute(s, a).fetchall()
det = json.loads((ROOT / "reports/phase5c2-details.json").read_text("utf-8"))

n_boss = q("SELECT COUNT(*) n FROM raid_boss")[0]["n"]
n_tera = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='tera-raid'")[0]["n"]
n_den = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid'")[0]["n"]
n_rate = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid' AND rate_pct IS NOT NULL")[0]["n"]
n_loc = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid' AND location_id IS NOT NULL")[0]["n"]
n_gmax = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid' AND is_gigantamax=1")[0]["n"]
n_lair = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid' AND tier='lair'")[0]["n"]
n_cry = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid' AND tier='crystal'")[0]["n"]
n_star = q("SELECT COUNT(*) n FROM raid_boss WHERE kind='max-raid' AND tier IN ('1','2','3','4','5')")[0]["n"]
n_tier = q("SELECT COUNT(*) n FROM raid_tier WHERE kind='max-raid'")[0]["n"]
n_tier_new = det["tables"].get("raid_tier", 0)

by_game = q("""SELECT game_id, tier, COUNT(*) n FROM raid_boss
               WHERE kind='max-raid' GROUP BY 1, 2 ORDER BY 1, 2""")
open_d = q("""SELECT row_key, column_name, note, rule FROM discrepancy
              WHERE table_name='raid_boss' AND row_key LIKE '["den"%' ORDER BY id""")
open_n = collections.Counter(json.loads((ROOT / "reports/phase5c2-details.json").read_text())["open"])

# examples: one agreed den with a published rate, one Max Lair, one crystal
ex_den = q("""SELECT id, game_id, tier, form_id, version_id, location_id, is_gigantamax, rate_pct, extra
              FROM raid_boss WHERE kind='max-raid' AND rate_pct IS NOT NULL AND location_id IS NOT NULL
              ORDER BY id LIMIT 3""")
ex_lair = q("""SELECT id, form_id, location_id, extra FROM raid_boss
               WHERE kind='max-raid' AND tier='lair' ORDER BY id LIMIT 1""")
ex_cry = q("""SELECT id, form_id, extra FROM raid_boss
              WHERE kind='max-raid' AND tier='crystal' ORDER BY id LIMIT 1""")

def fid_name(fid):
    r = q("SELECT species_id FROM form WHERE id=?", fid)
    if not r: return fid
    t = q("SELECT text FROM translation WHERE entity_type='species' AND entity_id=? AND field='name' AND language_id='fr' LIMIT 1", str(r[0]["species_id"]))
    return (t[0]["text"] if t else fid) + f" ({fid})"

L = [
    "# Lot 5c-2 : antres Dynamax d'Épée/Bouclier (données 2026.12.02.8, schéma 1.6.0)",
    "",
    "Pas de nouvelle table : les boss vont dans `raid_boss` (kind `max-raid`), les paliers manquants dans `raid_tier`. "
    "Espèce, forme, étoiles, version, Gigamax : données du jeu (PKHeX, `Encounters8Nest`). "
    "Taux et lieux : publiés seulement si Serebii et Bulbapedia s'accordent. Poképédia n'a pas de pages d'antres, donc elle ne vote pas. Aucun texte de wiki n'est stocké.",
    "",
    "## Lignes",
    "",
    f"- `raid_boss` : {n_boss} au total, dont {n_tera} Téra (inchangés) et {n_den} max-raid.",
    f"- Antres 1–5★ (tables 1–197) : {n_star} lignes.",
    f"- Antres Dynamax de la Couronneige (Max Lair, tier `lair`, lieu `max-lair`) : {n_lair} lignes, données du jeu, sans taux.",
    f"- Cristaux de la Couronneige (tier `crystal`) : {n_cry} lignes, données du jeu, sans taux.",
    f"- Taux publié (`rate_pct`) : {n_rate} lignes. Les autres restent vides (somme confirmée mais répartition inconnue, ou les deux sources divergent, ou une seule source).",
    f"- Lieu publié (`location_id`) : {n_loc} lignes (un seul lieu d'accord). Plusieurs lieux d'accord vont dans `extra.locations`.",
    f"- Gigamax : {n_gmax} lignes.",
    f"- `raid_tier` : {n_tier_new} paliers ajoutés (jeux `swisle` et `swcrown`, et tiers `lair` / `crystal` ; les 1–5★ de `sw` existaient déjà). Règles vides : niveaux, PV et boucliers restent reportés.",
    "",
    "## Couverture des sources",
    "",
    f"- Pages Serebii (Den 1 à 197) : {det['serebii_pages']} / {det['tables_total']}.",
    f"- Blocs Bulbapedia (`<Lieu>/Dens`) : {det['bulbapedia_blocks']}.",
    f"- Tables rapprochées des deux sources : {det['tables_with_two_sources']} / {det['tables_total']}.",
    f"- Blocs Bulbapedia sans table correspondante : {det['bulbapedia_unmatched_blocks']}.",
    f"- Lignes dont le taux (par entrée) est confirmé : {det['rate_confirmed_rows']}.",
    "",
    "## Répartition par jeu et palier",
    "",
    "| game_id | palier | lignes |",
    "|---|---|---|",
]
for r in by_game:
    L.append(f"| `{r['game_id']}` | `{r['tier']}` | {r['n']} |")

L += ["", "## Écarts", "",
      f"- Tables dont les taux (espèce, étoiles) divergent : {open_n.get('rates-differ', 0)} (`open`, taux non publiés).",
      f"- Tables à une seule source (absentes de Bulbapedia) : {open_n.get('table-one-source', 0)} (`open`, lieux et taux non publiés).",
      f"- Tables dont les lieux diffèrent : {open_n.get('locations-one-source', 0)} (intersection publiée, écart consigné).",
      f"- Tables dont la somme des taux est d'accord mais pas la répartition entre entrées : {open_n.get('rate-split-unknown', 0)} (`open`, `rate_pct` vide).",
      f"- PKHeX contre les sources : {json.dumps(det.get('pkhex_vs_sources') or {}, ensure_ascii=False)}.",
      f"- Écarts ajoutés : {det['discrepancies_added']}.",
      ""]

unm = det.get("unmatched_blocks") or det.get("unmatched_examples") or []
if unm:
    L += ["### Blocs Bulbapedia non rapprochés", ""]
    for item in unm:
        area, letter, pool, cands = item[0], item[1], item[2], item[3] if len(item) > 3 else []
        cand_s = ", ".join(f"den {n} ({x})" for x, n in (cands or [])) or "aucun candidat"
        L.append(f"- {area} {letter} ({pool}) : {cand_s}")
    L.append("")

L += ["### Notes", ""]
for n in det.get("notes") or []:
    L.append(f"- {n}")
L += [
    "- Pages Bulbapedia `/Dens` absentes du cache : Watchtower Lair, Master Dojo, Tower Summit, Lakeside Cave, Roaring-Sea Caves, Freezington.",
    "- Serebii n'associe pas toujours le lieu d'une page d'encyclopédie (par ex. Axew's Eye, Brawlers' Cave, Giant's Bed) : le lieu n'est publié que s'il figure chez les deux.",
    "",
    "## Exemples",
    "",
]
for r in ex_den:
    extra = json.loads(r["extra"] or "{}")
    L.append(f"- Antre {extra.get('den_table')} : {fid_name(r['form_id'])}, {r['tier']}★, jeu `{r['game_id']}`, "
             f"lieu `{r['location_id']}`, taux {r['rate_pct']} %, Gigamax {bool(r['is_gigantamax'])}"
             + (f", version `{r['version_id']}`" if r["version_id"] else ", les deux versions") + ".")
for r in ex_lair:
    L.append(f"- Max Lair : {fid_name(r['form_id'])}, lieu `{r['location_id']}`.")
for r in ex_cry:
    extra = json.loads(r["extra"] or "{}")
    L.append(f"- Cristal : {fid_name(r['form_id'])}, index PKHeX {extra.get('index')}.")

L += ["", "## Reporté", "",
      "- Antres de distribution (`EncounterStatic8ND`, Dist_SW / Dist_SH).",
      "- Niveaux, PV et boucliers des paliers max-raid (déjà reportés au lot 5c-1).",
      ""]

out = ROOT / "reports/phase5c2-dens.md"
out.write_text("\n".join(L) + "\n", "utf-8")
print("\n".join(L))
print("wrote", out)
