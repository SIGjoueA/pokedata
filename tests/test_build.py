"""Sanity tests on the built database and the exported API (stdlib unittest)."""
import collections, json, os, re, sqlite3, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from common import BUILD, LANGS, ROOT

API = ROOT / "site" / "api" / "v1"


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")

    def one(self, sql, *a):
        return self.db.execute(sql, a).fetchone()[0]

    def test_integrity(self):
        self.assertEqual(self.one("PRAGMA integrity_check"), "ok")
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])

    def test_species(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM species"), 1025)
        self.assertEqual(self.one("SELECT MIN(id) || '-' || MAX(id) FROM species"), "1-1025")

    def test_each_species_has_one_default_form(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT species_id FROM form WHERE is_default=1 GROUP BY species_id HAVING COUNT(*)=1)"), 1025)

    def test_names_follow_game_language(self):
        # every species has a name in every language of every game it appears in
        missing = self.db.execute("""
            SELECT DISTINCT f.species_id, gl.language_id FROM form_game fg JOIN form f ON f.id=fg.form_id
            JOIN game_language gl ON gl.game_id=fg.game_id
            WHERE gl.language_id IN (%s) AND NOT EXISTS (SELECT 1 FROM translation t WHERE t.entity_type='species'
              AND t.entity_id=CAST(f.species_id AS TEXT) AND t.field='name' AND t.language_id=gl.language_id)""" % ",".join("?" * len(LANGS)), LANGS).fetchall()
        self.assertEqual(missing, [])

    def test_known_values(self):
        r = self.db.execute("SELECT type1_id, type2_id, hp, atk, def, spa, spd, spe FROM form_game WHERE form_id='6' AND game_id='sv'").fetchone()
        self.assertEqual(r, ("fire", "flying", 78, 84, 78, 109, 85, 100))
        r = self.db.execute("SELECT type1_id, type2_id FROM form_game WHERE form_id='35' AND game_id='rb'").fetchone()
        self.assertEqual(r, ("normal", None))  # Clefairy is Normal before gen 6
        fr = self.one("SELECT text FROM translation WHERE entity_type='species' AND entity_id='25' AND field='name' AND language_id='fr'")
        self.assertEqual(fr, "Pikachu")

    def test_every_value_is_verified(self):
        for t, col in (("form_game", "stats"), ("form_game", "types")):
            n = self.one("SELECT COUNT(*) FROM form_game")
            v = self.one("SELECT COUNT(*) FROM verification WHERE table_name=? AND column_name=?", t, col)
            self.assertEqual(n, v)
        # disputed / seeded values stay in the provenance tables but never reach the data tables
        self.assertEqual(self.one("""SELECT COUNT(*) FROM translation t JOIN verification v ON v.table_name='translation'
            AND v.row_key=json_array(t.entity_type, t.entity_id, t.field, t.language_id, t.game_id, t.version_id)
            AND v.status IN ('disputed','seeded')"""), 0)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM verification v WHERE v.status IN ('disputed','seeded')
            AND v.table_name NOT IN ('translation','pokedex_entry','move_game','machine')"""), 0)

    def test_no_wiki_prose(self):
        # only in-game strings: names, categories (genus), form names, in-game descriptions
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE field NOT IN ('name','genus','form_name','flavor')"), 0)
        # categories are stored as the game-text string (PokeAPI), the wiki word list is only a cross-check
        self.assertEqual(self.one("""SELECT COUNT(*) FROM translation t WHERE t.field='genus' AND NOT EXISTS (
            SELECT 1 FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='translation'
            AND c.row_key=json_array(t.entity_type, t.entity_id, t.field, t.language_id, t.game_id, t.version_id)
            AND d.source_id='pokeapi' AND c.agrees=1)"""), 0)

    def test_evolutions(self):
        # Pikachu → Raichu with a Thunder Stone in Scarlet/Violet; Eevee → Sylveon needs a Fairy move + affection
        r = self.db.execute("""SELECT m.trigger, i.slug FROM evolution e JOIN evolution_method m ON m.evolution_id=e.id
            LEFT JOIN item i ON i.id=m.item_id WHERE e.from_form_id='25' AND e.to_form_id='26' AND m.game_id='sv'""").fetchall()
        self.assertIn(("use-item", "thunder-stone"), r)
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution e JOIN evolution_method m ON m.evolution_id=e.id WHERE e.to_form_id='700' AND m.known_move_type_id='fairy'") > 0, True)
        self.assertEqual(self.one("SELECT COUNT(*) FROM species WHERE evolution_chain_id IS NULL"), 0)

    def test_regional_dex(self):
        self.assertEqual(self.one("SELECT number FROM pokedex_entry WHERE pokedex_id='sv-paldea' AND species_id=906"), 1)
        self.assertEqual(self.one("SELECT number FROM pokedex_entry WHERE pokedex_id='b2w2-unova' AND species_id=494"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM pokedex_entry WHERE pokedex_id='rb-kanto'"), 151)

    def test_learnsets(self):
        # schema 1.1.0: one verification per set (form × game × method), every published set is verified
        self.assertEqual(self.one("""SELECT COUNT(*) FROM (SELECT DISTINCT form_id, game_id, method_id FROM learnset) s
            WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='learnset'
            AND v.row_key=json_array(s.form_id, s.game_id, s.method_id) AND v.column_name='*'
            AND v.status IN ('game-data','unanimous','majority','manual','single-source'))"""), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name='learnset' AND json_array_length(row_key)<>3"), 0)
        has = lambda f, g, m, mv: self.one("SELECT COUNT(*) FROM learnset WHERE form_id=? AND game_id=? AND method_id=? AND move_id=?", f, g, m, mv) > 0
        self.assertTrue(has("6", "sw", "machine", 53))       # Charizard: Flamethrower is TR02 in Sword/Shield
        self.assertTrue(has("25", "e", "tutor", 9))          # Pikachu: Thunder Punch from an Emerald tutor
        self.assertTrue(has("25", "frlg", "tutor", 34))      # Body Slam from a FireRed/LeafGreen tutor
        self.assertFalse(has("25", "frlg", "tutor", 9))      # …but no Thunder Punch tutor in FR/LG
        self.assertTrue(has("25", "pt", "tutor", 9))         # Platinum tutors
        self.assertTrue(has("1", "dp", "machine", 15))       # HM01 Cut
        self.assertTrue(has("3", "xy", "tutor", 338))        # Frenzy Plant (X/Y tutor)
        self.assertEqual(self.one("SELECT level FROM learnset WHERE form_id='1' AND game_id='rb' AND method_id='level-up' AND move_id=33"), 1)
        self.assertGreater(self.one("SELECT COUNT(*) FROM learnset WHERE form_id='25' AND game_id='la' AND method_id='mastery'"), 0)

    def test_migrations(self):
        # 0001 + later migrations give the same tables, columns and indexes as schema.sql (0002 changes conventions only)
        def struct(scripts):
            d = sqlite3.connect(":memory:")
            for sc in scripts:
                d.executescript(sc)
            return sorted(d.execute("SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall())
        mig = sorted((ROOT / "db" / "migrations").glob("*.sql"))
        self.assertEqual([p.name[:4] for p in mig], [f"{i:04d}" for i in range(1, len(mig) + 1)])
        strip = lambda rows: [(t, n, " ".join(l.split("--")[0] for l in (q or "").splitlines()).replace(f'"{n}"', n).split()) for t, n, q in rows]
        self.assertEqual(strip(struct([mig[0].read_text("utf-8")] + [p.read_text("utf-8") for p in mig[1:]])),
                         strip(struct([(ROOT / "db" / "schema.sql").read_text("utf-8")])))
        self.assertEqual(self.one("SELECT value FROM meta WHERE key='schema_version'"), "1.12.0")   # 1.12.0: migration 0013 (lot 8a)
        d = sqlite3.connect(":memory:")   # 0004 only widens the CHECK: a form-change row is accepted after the migrations
        for p in mig: d.executescript(p.read_text("utf-8"))
        d.execute("PRAGMA foreign_keys = OFF")
        d.execute("INSERT INTO availability (form_id, version_id, status) VALUES ('x', 'y', 'form-change')")


class Api(unittest.TestCase):
    def test_index(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["api_version"], "v1")
        self.assertEqual(idx["counts"]["species"], 1025)

    def test_pokemon(self):
        p = json.loads((API / "pokemon" / "25.json").read_text("utf-8"))
        self.assertEqual(p["names"]["ja"], "ピカチュウ")
        self.assertTrue(any(f["id"] == "25" and f["is_default"] for f in p["forms"]))
        self.assertTrue((API / "form" / "25-alola-cap.json").exists() or (API / "form" / "26-alola.json").exists())

    def test_phase1b(self):
        p = json.loads((API / "pokemon" / "25.json").read_text("utf-8"))
        self.assertEqual(p["genus"]["en"], "Mouse Pokémon")
        self.assertEqual(p["pokedex_numbers"]["rb-kanto"], 25)
        c = json.loads((API / "evolution" / f"{p['evolution_chain']}.json").read_text("utf-8"))
        self.assertTrue(any(e["from"] == "25" and e["to"] == "26" for e in c["evolutions"]))
        d = json.loads((API / "pokedex" / "sv-paldea.json").read_text("utf-8"))
        self.assertEqual(d["entries"][0], [1, 906])

    def test_phase2(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        if not idx["counts"].get("moves"):
            self.skipTest("phase 2 not built")
        m = json.loads((API / "move" / "85.json").read_text("utf-8"))   # Thunderbolt
        self.assertEqual(m["names"]["fr"], "Tonnerre")
        self.assertEqual(m["games"]["sv"]["power"], 90)
        self.assertEqual(m["games"]["rb"]["power"], 95)                 # 95 before Generation VI
        self.assertEqual(m["games"]["sv"]["damage_class"], "special")
        self.assertEqual(m["machines"]["rb"], "TM24")
        self.assertEqual(m["machines"]["sv"], "TM126")
        self.assertEqual(json.loads((API / "move" / "33.json").read_text("utf-8"))["games"]["rb"]["accuracy"], 95)
        db = sqlite3.connect(BUILD / "pokedata.sqlite")   # Yanma → Yanmega knowing Ancient Power: the condition now points to the move table
        self.assertIn((246,), db.execute("SELECT m.known_move_id FROM evolution e JOIN evolution_method m ON m.evolution_id=e.id WHERE e.to_form_id='469'").fetchall())

    def test_learnset_api(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertIn("learnset", idx["endpoints"])
        ls = json.loads((API / "learnset" / "25.json").read_text("utf-8"))
        self.assertIn([85, 0], ls["games"]["sv"]["machine"])   # Pikachu: Thunderbolt by TM in Scarlet/Violet
        self.assertTrue(all(len(e) in (2, 3) for g in ls["games"].values() for m in g.values() for e in m))

    def test_phase3(self):
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        q = lambda sql, *a: db.execute(sql, a).fetchall()
        if not q("SELECT 1 FROM encounter LIMIT 1"):
            self.skipTest("phase 3 not built")
        # every (area, version, method) set of encounters is verified as a whole (convention A)
        self.assertEqual(q("""SELECT COUNT(*) FROM (SELECT DISTINCT area_id, version_id, method_id FROM encounter) e
            WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='encounter'
              AND v.row_key=json_array(e.area_id, e.version_id, e.method_id))"""), [(0,)])
        self.assertEqual(q("SELECT COUNT(*) FROM availability a WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='availability' AND v.row_key=json_array(a.form_id, a.version_id, a.status))"), [(0,)])
        # Kanto Route 3 and Hoenn Route 3 are distinct places
        self.assertTrue(q("SELECT 1 FROM location WHERE id='kanto-route-3'"))
        self.assertFalse(q("SELECT 1 FROM location WHERE id='route-3'"))
        # Pikachu in Viridian Forest (Red), levels 3–5
        self.assertIn((3, 5), q("SELECT min_level, max_level FROM encounter WHERE form_id='25' AND version_id='red' AND area_id='viridian-forest' AND method_id='walk'"))
        # Lickitung traded for Slowbro on Route 18 (Red)
        self.assertEqual(q("SELECT json_extract(extra,'$.gives_species_id') FROM encounter WHERE form_id='108' AND version_id='red' AND method_id='npc-trade'"), [(80,)])
        self.assertIn(("event",), q("SELECT status FROM availability WHERE form_id='151' AND version_id='red'"))
        self.assertIn(("trade-version-exclusive",), q("SELECT status FROM availability WHERE form_id='123' AND version_id='blue'"))   # Scyther: Red only
        self.assertIn(("transfer", "time-capsule:rb,y"), q("SELECT status, detail FROM availability WHERE form_id='1' AND version_id='gold'"))
        self.assertEqual(q("SELECT COUNT(*) FROM availability WHERE form_id LIKE '201-%' AND version_id='gold' AND status='wild'"), [(25,)])   # every Unown letter
        self.assertEqual(q("SELECT DISTINCT json_extract(extra,'$.shiny') FROM encounter WHERE form_id='130' AND area_id='lake-of-rage' AND method_id='static'"), [("always",)])
        # schema 1.2.0: in-game trades have their own status; Raichu in Yellow needs a trade (the starter Pikachu cannot evolve)
        self.assertIn(("npc-trade",), q("SELECT status FROM availability WHERE form_id='108' AND version_id='red'"))
        self.assertFalse(q("SELECT 1 FROM availability WHERE status='gift' AND ',' || detail || ',' LIKE '%,npc-trade,%'"))
        self.assertEqual(q("SELECT status, detail FROM availability WHERE form_id='26' AND version_id='yellow' ORDER BY status"),
                         [("trade-version-exclusive", "from:rb"), ("transfer", "time-capsule:c,gs")])
        games = {r[0] for r in q("SELECT DISTINCT v.game_id FROM encounter e JOIN version v ON v.id=e.version_id")}
        if "rs" in games:   # lot 2: generation 3 (the met location stored by the game)
            self.assertEqual(q("SELECT min_level, max_level FROM encounter WHERE form_id='261' AND version_id='ruby' AND area_id='hoenn-route-101' AND method_id='walk'"), [(2, 3)])
            self.assertEqual(q("SELECT area_id FROM encounter WHERE form_id='349' AND version_id='ruby' AND method_id='feebas-tile-fishing'"), [("hoenn-route-119",)])
            self.assertEqual(q("SELECT area_id FROM encounter WHERE form_id='101' AND version_id='ruby' AND method_id='static'"), [("team-magma-hideout",)])
            self.assertIn(("event",), q("SELECT status FROM availability WHERE form_id='386-attack' AND version_id='firered'"))   # Aurora Ticket
            self.assertEqual(q("SELECT json_extract(extra,'$.access') FROM encounter WHERE form_id='386-attack' AND version_id='firered'"), [("event-item",)])
            self.assertEqual(q("SELECT detail FROM availability WHERE form_id='252' AND version_id='firered' AND status='trade-version-exclusive'"), [("from:e,rs",)])
            self.assertEqual(q("SELECT odds FROM shiny_rule WHERE game_id='rs' AND method='base'"), [("1/8192",)])
            self.assertTrue(q("SELECT 1 FROM location WHERE id='underwater-route-124' AND pokeapi_id IS NULL"))   # created from the game's list
        if "dp" in games:   # lot 3: generation 4
            self.assertEqual(q("SELECT min_level, max_level FROM encounter WHERE form_id='396' AND version_id='diamond' AND area_id='sinnoh-route-201' AND method_id='walk'"), [(2, 3)])
            self.assertEqual(q("SELECT area_id, min_level FROM encounter WHERE form_id='483' AND version_id='diamond' AND method_id='static'"), [("spear-pillar", 47)])
            self.assertIn(("transfer", "pal-park:rs,e,frlg"), q("SELECT status, detail FROM availability WHERE form_id='252' AND version_id='diamond'"))
            self.assertTrue(q("SELECT 1 FROM availability a JOIN version v ON v.id=a.version_id WHERE v.game_id='hgss' AND status='gift' AND detail='pokewalker'"))
            self.assertIn(("event",), q("SELECT status FROM availability WHERE form_id='493' AND version_id='diamond'"))   # Mystery Gift (PKHeX MGDB)
            self.assertEqual(q("SELECT odds FROM shiny_rule WHERE game_id='hgss' AND method='base'"), [("1/8192",)])
        if "bw" in games:   # lot 4: generation 5
            self.assertIn(("transfer", "poke-transfer:dp,pt,hgss"), q("SELECT status, detail FROM availability WHERE form_id='387' AND version_id='black'"))
            self.assertEqual(q("SELECT odds FROM shiny_rule WHERE game_id='b2w2' AND method='shiny-charm'"), [("3/8192",)])
            self.assertEqual(q("SELECT area_id, json_extract(extra,'$.shiny') FROM encounter WHERE form_id='612' AND version_id='black-2' AND method_id='static'"), [("nature-preserve", "always")])
            self.assertEqual(q("SELECT json_extract(extra,'$.access') FROM encounter WHERE form_id='494' AND version_id='black'"), [("event-item",)])   # Liberty Pass
            self.assertTrue(q("SELECT 1 FROM encounter_condition_link WHERE condition_id='swarm-yes'"))
        if "xy" in games:   # lot 5: generation 6
            self.assertTrue(q("SELECT 1 FROM encounter WHERE form_id='557' AND version_id='x' AND area_id='ambrette-town' AND method_id='rock-smash'"))
            self.assertTrue(q("SELECT 1 FROM encounter WHERE version_id='omega-ruby' AND method_id='dexnav'"))
            self.assertTrue([d for (d,) in q("SELECT detail FROM availability WHERE form_id='252' AND version_id='x' AND status='transfer'") if d.startswith("poke-bank:")])
            self.assertEqual(q("SELECT odds FROM shiny_rule WHERE game_id='xy' AND method='base'"), [("1/4096",)])
        if "sm" in games:   # lot 6: generation 7 + Let's Go
            self.assertTrue(q("SELECT 1 FROM encounter WHERE version_id='sun' AND method_id='sos'"))
            self.assertTrue(q("SELECT 1 FROM shiny_lock WHERE form_id='789' AND game_id='sm'"))   # Cosmog
            self.assertTrue(q("SELECT 1 FROM shiny_lock WHERE form_id='25-starter' AND game_id='lgpe'"))
            self.assertFalse(q("SELECT 1 FROM availability a JOIN version v ON v.id=a.version_id WHERE v.game_id='lgpe' AND status='breed'"))
            self.assertTrue(q("SELECT 1 FROM location WHERE id='ultra-desert'"))
        if "sw" in games:   # lot 7: generation 8, Isle of Armor / Crown Tundra, BDSP, Legends: Arceus
            self.assertTrue(q("SELECT 1 FROM encounter WHERE version_id='the-isle-of-armor-sword'"))
            self.assertFalse(q("SELECT 1 FROM encounter WHERE version_id='sword' AND form_id='145-galar'"))   # Crown Tundra quest
            self.assertTrue(q("SELECT 1 FROM shiny_lock WHERE form_id='888' AND game_id='sw'"))
            self.assertFalse(q("SELECT 1 FROM availability a JOIN version v ON v.id=a.version_id WHERE v.game_id='la' AND status='breed'"))
            self.assertTrue(q("SELECT 1 FROM encounter e JOIN version v ON v.id=e.version_id JOIN location_area la ON la.id=e.area_id WHERE v.game_id='bdsp' AND la.location_id='mt-coronet'"))
        # schema 1.3.0: forms reached by a change of form
        fc = dict(q("SELECT detail, COUNT(*) FROM availability WHERE status='form-change' GROUP BY detail"))
        for k in ("gender", "mega", "battle", "item-or-action"): self.assertTrue(fc.get(k), k)
        self.assertIn(("form-change", "mega"), q("SELECT status, detail FROM availability WHERE form_id='6-mega-x' AND version_id='x'"))
        self.assertIn(("form-change", "item-or-action"), q("SELECT status, detail FROM availability WHERE form_id='479-wash' AND version_id='platinum'"))
        self.assertFalse(q("SELECT 1 FROM availability WHERE status='form-change' AND form_id LIKE '%-totem%'"))
        self.assertFalse(q("SELECT 1 FROM availability WHERE status='form-change' AND form_id='6-mega-x' AND version_id='scarlet'"))
        # 2026.11.26.10: Mega Latias / Latios in X/Y kept (stone only from ORAS, plus Japanese 2015 Latios events for the
        # Latiosite), checked by hand against Showdown's gen6xy « Unobtainable »; no 'breed' for forms an Egg never hatches as
        for f_ in ("380-mega", "381-mega"):
            self.assertEqual(q(f"SELECT status, detail FROM availability WHERE form_id='{f_}' AND version_id='x'"), [("form-change", "mega")])
            self.assertEqual(q("SELECT status FROM verification WHERE table_name='availability' AND row_key=?", json.dumps([f_, "x", "form-change"], separators=(",", ":"))), [("manual",)])
            self.assertTrue(q("SELECT 1 FROM discrepancy WHERE table_name='availability' AND rule='manual' AND row_key=?", json.dumps([f_, "y", "form-change"], separators=(",", ":"))))
        self.assertFalse(q("SELECT 1 FROM availability WHERE status='breed' AND form_id IN ('479-wash','479-heat','479-frost','479-fan','479-mow')"))
        self.assertFalse(q("SELECT 1 FROM availability WHERE status='breed' AND form_id IN ('25-cosplay','25-rock-star','25-belle','25-pop-star','25-phd','25-libre')"))
        self.assertTrue(q("SELECT 1 FROM discrepancy WHERE table_name='availability' AND rule='manual' AND chosen_value IS NULL AND row_key=?", json.dumps(["25-cosplay", "omega-ruby", "breed"], separators=(",", ":"))))
        if "sv" in games:   # lot 8: generation 9 + DLC, Legends: Z-A + Mega Dimension
            self.assertTrue(q("SELECT 1 FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='svmask'"))
            self.assertFalse(q("SELECT 1 FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='sv' AND e.form_id='144'"))   # Snacksworth (The Indigo Disk)
            self.assertTrue(q("SELECT 1 FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='svdisk' AND e.form_id='144'"))
            self.assertTrue(q("SELECT 1 FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='zadlc'"))
            self.assertFalse(q("SELECT 1 FROM availability a JOIN version v ON v.id=a.version_id WHERE v.game_id='za' AND status='breed'"))
        self.assertEqual(q("SELECT odds FROM shiny_rule WHERE game_id='gs' AND method='base'"), [("1/8192",)])
        # place names follow game_language for the games covered
        self.assertEqual(q("""SELECT COUNT(*) FROM location_game lg JOIN game_language gl ON gl.game_id=lg.game_id
            WHERE lg.game_id IN ('gs','c') AND NOT EXISTS (SELECT 1 FROM translation t WHERE t.entity_type='location'
              AND t.entity_id=lg.location_id AND t.field='name' AND t.language_id=gl.language_id
              AND (t.game_id=lg.game_id OR t.game_id IS NULL))"""), [(0,)])
        g = json.loads((API / "location" / "gs.json").read_text("utf-8"))
        self.assertTrue(any(l["id"] == "johto-route-32" for l in g["locations"]))
        p = json.loads((API / "pokemon" / "25" / "locations.json").read_text("utf-8"))
        self.assertEqual(p["forms"]["25"]["red"]["game"], "rb")

    def test_phase4_go(self):
        import math
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        q = lambda s_, *a: db.execute(s_, a).fetchall()
        cpm = dict(q("SELECT level, cpm FROM go_cp_multiplier"))
        self.assertAlmostEqual(cpm[40.0], 0.7903, places=4)
        self.assertAlmostEqual(cpm[50.0], 0.8403, places=4)
        def cp(fid, L):
            a, d, s_ = q("SELECT base_atk, base_def, base_sta FROM go_pokemon WHERE form_id=? AND valid_to IS NULL", fid)[0]
            return max(10, int((a + 15) * math.sqrt(d + 15) * math.sqrt(s_ + 15) * cpm[L] ** 2 / 10))
        self.assertEqual((cp("6", 50.0), cp("6", 51.0)), (3266, 3305))
        self.assertEqual(cp("150", 50.0), 4724)
        # Eevee → Espeon: 25 candies, 10 km as buddy, by day
        r = q("""SELECT m.time_of_day, m.conditions FROM evolution_method m JOIN evolution e ON e.id=m.evolution_id
                 WHERE e.from_form_id='133' AND e.to_form_id='196' AND m.game_id='go' AND m.trigger='go-candy'""")
        self.assertTrue(any(t_ == "day" and json.loads(c_).get("candy") == 25 and json.loads(c_).get("buddy_km") == 10 for t_, c_ in r))
        self.assertEqual(q("SELECT is_tradable FROM go_pokemon WHERE form_id='151' AND valid_to IS NULL"), [(0,)])
        el = {m for (m,) in q("SELECT go_move_id FROM go_learnset WHERE form_id='6' AND status IN ('elite','legacy')")}
        self.assertTrue({"BLAST_BURN", "DRAGON_BREATH_FAST"} <= el)
        self.assertIn(("FIRE_SPIN_FAST", "normal"), q("SELECT go_move_id, status FROM go_learnset WHERE form_id='6'"))
        self.assertEqual(q("SELECT pvp_turns FROM go_move_stats WHERE go_move_id='FIRE_SPIN_FAST' AND valid_to IS NULL"), [(3,)])
        for t_ in ("go_pokemon", "go_move", "go_move_stats", "go_learnset", "go_cp_multiplier", "go_power_up_cost", "go_setting"):
            n = q(f"SELECT COUNT(*) FROM {t_}")[0][0]
            v = q("SELECT COUNT(*) FROM verification WHERE table_name=? AND status IN ('game-data','majority','unanimous','manual')", t_)[0][0]
            self.assertTrue(n > 0 and n == v, t_)
        g = json.loads((API / "pokemon" / "6" / "go-cp.json").read_text("utf-8"))
        self.assertEqual(len(g["forms"]["6"]["iv_91"]), 35)
        self.assertEqual(g["forms"]["6"]["iv_91"][-1]["cp"][g["levels"].index("50")], 3266)
        p = json.loads((API / "pokemon" / "6" / "go.json").read_text("utf-8"))
        self.assertEqual(p["forms"]["6"]["max_cp"]["50"], 3266)
        self.assertIn("6-mega-x", p["forms"])
        m = json.loads((API / "go" / "move" / "FIRE_SPIN_FAST.json").read_text("utf-8"))
        self.assertTrue(any(l["form_id"] == "6" for l in m["learners"]))
        self.assertIn("go_cpm", json.loads((API / "index.json").read_text("utf-8"))["endpoints"])

    def test_phase4b_go(self):
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        q = lambda s_, *a: db.execute(s_, a).fetchall()
        ls = dict(q("SELECT go_move_id, status FROM go_learnset WHERE form_id='6' AND valid_to IS NULL"))
        self.assertEqual((ls.get("FRUSTRATION"), ls.get("RETURN")), ("shadow-only", "purified-only"))
        ex = json.loads(q("SELECT extra FROM go_pokemon WHERE form_id='121-mega' AND valid_to IS NULL")[0][0])
        self.assertEqual(ex.get("mega_move"), "TEMP_EVOLUTION_MEGA_V0121_POKEMON_STARMIE")
        self.assertEqual(q("SELECT kind, move_id IS NOT NULL FROM go_move WHERE id=?", ex["mega_move"]), [("charged", 1)])
        self.assertEqual(q("SELECT stardust FROM go_trade_cost WHERE category='special-new' AND friendship_level=4"), [(40000,)])
        self.assertEqual(q("SELECT stardust FROM go_trade_cost WHERE category='special-new' AND friendship_level=0"), [(None,)])
        iv = dict(q("SELECT source, min_iv FROM go_iv_floor WHERE valid_to IS NULL"))
        self.assertEqual((iv.get("raid"), iv.get("trade-lucky"), iv.get("egg")), (10, 12, 10))
        self.assertEqual(q("SELECT boss_hp, time_limit_s FROM raid_tier WHERE game_id='go' AND tier='5' AND kind='go-raid'"), [(15000, 300)])
        f = dict(((a, d), x) for a, d, x in q("SELECT attacking_type, defending_type, factor FROM type_efficacy WHERE type_chart_id='go'"))
        self.assertAlmostEqual(f[("fire", "grass")], 1.6)
        self.assertAlmostEqual(f[("normal", "ghost")], 0.390625)
        self.assertNotIn(("fire", "normal"), f)
        for t_ in ("go_friendship_level", "go_trade_cost", "go_iv_floor", "raid_tier", "type_efficacy", "type_chart", "type_chart_game"):
            n = q(f"SELECT COUNT(*) FROM {t_}")[0][0]
            v = q("SELECT COUNT(*) FROM verification WHERE table_name=? AND status IN ('game-data','majority','unanimous','manual')", t_)[0][0]
            self.assertTrue(n > 0 and n == v, t_)
        tr = json.loads((API / "go" / "trade.json").read_text("utf-8"))
        self.assertEqual(tr["trade_cost"]["by_category"]["special-new"]["4"]["stardust"], 40000)
        self.assertEqual(len(tr["friendship_levels"]), 6)
        rd = json.loads((API / "go" / "raids.json").read_text("utf-8"))
        self.assertTrue(any(t["tier"] == "mega" and t["boss_hp"] == 9000 for t in rd["tiers"]))
        ch = json.loads((API / "type" / "charts.json").read_text("utf-8"))
        self.assertEqual(ch["charts"]["go"]["efficacy"]["fire"]["grass"], 1.6)
        self.assertEqual(ch["charts"]["go"]["games"], ["go"])
        m = json.loads((API / "go" / "move" / "TEMP_EVOLUTION_MEGA_V0121_POKEMON_STARMIE.json").read_text("utf-8"))
        self.assertEqual(m["learners"], [{"form_id": "121-mega", "status": "mega-exclusive"}])
        ep = json.loads((API / "index.json").read_text("utf-8"))["endpoints"]
        self.assertTrue({"go_trade", "go_raids", "type_charts"} <= set(ep))

    def test_phase4b2_go_release(self):
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        q = lambda s_, *a: db.execute(s_, a).fetchall()
        self.assertEqual(q("SELECT released_on, release_status FROM go_release WHERE form_id='1' AND variant='normal'"),
                         [("2016-07-06", "released")])
        self.assertEqual(q("SELECT released_on, release_status FROM go_release WHERE form_id='129' AND variant='shiny'"),
                         [("2017-03-22", "released")])
        self.assertEqual(q("SELECT released_on, release_status FROM go_release WHERE form_id='1' AND variant='shadow'"),
                         [("2019-07-22", "released")])
        self.assertEqual(q("SELECT release_status FROM go_release WHERE form_id='1' AND variant='purified'"), [("released",)])
        n, v = q("SELECT COUNT(*) FROM go_release")[0][0], q("SELECT COUNT(*) FROM verification WHERE table_name='go_release' AND status IN ('game-data','majority','unanimous','manual')")[0][0]
        self.assertTrue(n > 1000 and n == v, (n, v))
        rel = json.loads((API / "go" / "releases.json").read_text("utf-8"))
        self.assertTrue(rel["counts"]["normal"] > 1000 and rel["counts"]["shiny"] > 1000 and rel["counts"]["shadow"] > 400)
        p = json.loads((API / "pokemon" / "1" / "go.json").read_text("utf-8"))
        vars_ = {r["variant"]: r for r in p["forms"]["1"]["releases"]}
        self.assertEqual(vars_["normal"]["released_on"], "2016-07-06")
        self.assertIn("go_releases", json.loads((API / "index.json").read_text("utf-8"))["endpoints"])

    def test_phase4c_go_forms(self):
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        q = lambda s_, *a: db.execute(s_, a).fetchall()
        n = q("SELECT category, COUNT(*) FROM form WHERE introduced_game_id='go' GROUP BY 1")
        self.assertEqual(dict(n), {"go-costume": 115, "event": 3})   # 111 in lot 4c + 4 Winter 2026 costumes (lot 4d)
        self.assertEqual(q("SELECT COUNT(*) FROM form_game WHERE form_id IN (SELECT id FROM form WHERE introduced_game_id='go')")[0][0], 0)
        self.assertEqual(q("SELECT COUNT(*) FROM go_costume")[0][0], 115)
        self.assertEqual(q("SELECT COUNT(*) FROM go_pokemon WHERE form_id IN (SELECT id FROM form WHERE introduced_game_id='go')")[0][0], 118)
        self.assertEqual(q("SELECT base_atk, base_def, base_sta FROM go_pokemon WHERE form_id='150-armored' AND valid_to IS NULL")[0],
                         (182, 278, 214))
        self.assertEqual(q("SELECT purify_stardust, purify_candy FROM go_pokemon WHERE form_id='249-apex' AND valid_to IS NULL")[0],
                         (5000, 5))
        self.assertEqual(q("SELECT go_move_id, status FROM go_learnset WHERE form_id='249-apex' AND go_move_id LIKE '%PLUS%' ORDER BY 1"),
                         [("AEROBLAST_PLUS", "shadow-only"), ("AEROBLAST_PLUS_PLUS", "purified-only")])
        self.assertEqual(q("SELECT go_move_id, status FROM go_learnset WHERE form_id='250-apex' AND go_move_id LIKE '%PLUS%' ORDER BY 1"),
                         [("SACRED_FIRE_PLUS", "shadow-only"), ("SACRED_FIRE_PLUS_PLUS", "purified-only")])
        self.assertFalse(q("SELECT 1 FROM go_learnset WHERE form_id IN (SELECT form_id FROM go_costume) AND status IN ('shadow-only','purified-only')"))
        self.assertEqual(q("SELECT released_on, release_status FROM go_release WHERE form_id='249-apex' AND variant='shadow'"),
                         [("2022-02-26", "released")])
        alt = q("SELECT alternatives FROM discrepancy WHERE table_name='go_release' AND row_key=?",
                '["249-apex","shadow"]')[0][0]
        self.assertIn("2022-03-26", alt)
        self.assertTrue(q("SELECT 1 FROM form WHERE id='25-anniversary2026' AND category='go-costume'"))
        self.assertFalse(q("SELECT 1 FROM go_pokemon WHERE form_id='25-anniversary' AND template_id='V0025_POKEMON_PIKACHU_ANNIVERSARY_2026'"))
        v = q("SELECT COUNT(*) FROM verification WHERE table_name='form' AND row_key LIKE '%-apex%' AND status IN ('game-data','majority','unanimous','manual')")[0][0]
        self.assertTrue(v >= 2, v)
        cos = json.loads((API / "go" / "costumes.json").read_text("utf-8"))
        self.assertEqual(cos["counts"]["forms"], 118)
        self.assertEqual(cos["counts"]["costumes"], 115)
        self.assertIn("249-apex", {f["form_id"] for f in cos["forms"]})
        pkm = json.loads((API / "go" / "pokemon.json").read_text("utf-8"))
        ids = {o["form_id"] for o in pkm}
        self.assertTrue({"1-fall2019", "150-armored", "249-apex", "250-apex"} <= ids)
        go = json.loads((API / "pokemon" / "249" / "go.json").read_text("utf-8"))
        self.assertIn("249-apex", go["forms"])
        self.assertIn("AEROBLAST_PLUS", [m["id"] for m in go["forms"]["249-apex"]["moves"]["charged"]])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertIn("go_costumes", idx["endpoints"])

    def test_search(self):
        s = json.loads((API / "search" / "fr.json").read_text("utf-8"))
        self.assertIn(["pikachu", "Pikachu", 25], s)


class Battle(unittest.TestCase):
    """Phase 5, lot 5a: type charts, combat constants, field effects, natures, statuses (schema 1.5.0)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")

    def q(self, sql, *a):
        return self.db.execute(sql, a).fetchall()

    def one(self, sql, *a):
        return self.db.execute(sql, a).fetchone()[0]

    def eff(self, chart, a, d):
        r = self.q("SELECT factor FROM type_efficacy WHERE type_chart_id=? AND attacking_type=? AND defending_type=?", chart, a, d)
        return r[0][0] if r else 1.0

    def const(self, game, key):
        r = self.q("SELECT value FROM battle_constant WHERE game_id=? AND key=?", game, key)
        return json.loads(r[0][0]) if r else None

    def test_schema_1_5_tables(self):
        self.assertEqual(self.one("SELECT value FROM meta WHERE key='schema_version'"), "1.12.0")   # 1.12.0: migration 0013 (lot 8a)
        for t in ("status_condition", "status_condition_effect", "move_variant_link", "ability_effect", "item_effect"):
            self.assertTrue(self.q("SELECT 1 FROM sqlite_master WHERE name=?", t), t)
        # abilities and items are filled by lot 5e (see Phase5eEffects)
        self.assertGreater(self.one("SELECT COUNT(*) FROM move_variant_link"), 0)
        d = self.db
        d.execute("PRAGMA foreign_keys = OFF")
        with self.assertRaises(sqlite3.IntegrityError):    # the vocabulary is closed (CHECK), no free text
            d.execute("INSERT INTO ability_effect (ability_id, game_id, effect, trigger, target) VALUES (1, 'sv', 'a wiki sentence', 'passive', 'self')")
        with self.assertRaises(sqlite3.IntegrityError):
            d.execute("INSERT INTO item_effect (item_id, game_id, effect, trigger, target) VALUES (1, 'sv', 'stat_mult', 'whenever', 'holder')")
        with self.assertRaises(sqlite3.IntegrityError):    # a G-Max link needs a form
            d.execute("INSERT INTO move_variant_link (game_id, base_move_id, variant_move_id, kind) VALUES ('sw', 1, 2, 'gmax')")
        d.rollback()

    def test_type_charts(self):
        self.assertEqual({r[0] for r in self.q("SELECT id FROM type_chart")}, {"gen1", "gen2-5", "gen6+", "go"})
        self.assertEqual(self.q("SELECT type_chart_id FROM type_chart_game WHERE game_id IN ('rb','gs','sv','go') ORDER BY game_id"),
                         [("go",), ("gen2-5",), ("gen1",), ("gen6+",)])
        self.assertEqual(self.eff("gen1", "ghost", "psychic"), 0.0)           # famous gen I bug
        self.assertEqual((self.eff("gen1", "bug", "poison"), self.eff("gen1", "poison", "bug")), (2.0, 2.0))
        self.assertEqual((self.eff("gen1", "ice", "fire"), self.eff("gen2-5", "ice", "fire")), (1.0, 0.5))
        self.assertEqual((self.eff("gen2-5", "ghost", "steel"), self.eff("gen2-5", "dark", "steel"), self.eff("gen6+", "ghost", "steel")), (0.5, 0.5, 1.0))
        self.assertEqual((self.eff("gen6+", "fairy", "dragon"), self.eff("gen6+", "dragon", "fairy")), (2.0, 0.0))
        self.assertEqual(self.one("SELECT COUNT(*) FROM type_efficacy WHERE type_chart_id IN ('gen1','gen2-5') AND 'fairy' IN (attacking_type, defending_type)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM type_efficacy WHERE type_chart_id='gen1' AND (attacking_type IN ('dark','steel') OR defending_type IN ('dark','steel'))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM type_efficacy WHERE type_chart_id='go' AND attacking_type='fire' AND defending_type='grass'"), 1)

    def test_constants(self):
        self.assertEqual((self.const("bw", "crit_multiplier"), self.const("sv", "crit_multiplier")), (2, 1.5))
        self.assertEqual(self.const("sv", "crit_stage_rates"), ["1/24", "1/8", "1/2", "1", "1"])
        self.assertEqual(self.const("xy", "crit_stage_rates"), ["1/16", "1/8", "1/2", "1", "1"])
        self.assertEqual(self.const("dp", "crit_stage_rates"), ["1/16", "1/8", "1/4", "1/3", "1/2"])
        self.assertEqual((self.const("sv", "stab"), self.const("sv", "stab_tera_same"), self.const("sv", "stab_adaptability")), (1.5, 2, 2))
        st = self.const("sv", "stage_multipliers")
        self.assertEqual((st["-6"], st["0"], st["6"]), ("1/4", "1", "4"))
        self.assertEqual(self.const("sv", "damage_random"), {"divisor": 100, "max": 100, "min": 85})
        self.assertEqual((self.const("go", "stab"), self.const("go", "pvp.max_energy"), self.const("go", "weather.attack_bonus")), (1.2, 100, 1.2))

    def test_unconfirmed_facts_are_open_not_published(self):
        # generation II critical rates: Bulbapedia 17/256 against Poképédia and Serebii 1/16 -> open discrepancy, no row
        self.assertIsNone(self.const("gs", "crit_stage_rates"))
        alt = self.q("SELECT alternatives FROM discrepancy WHERE table_name='battle_constant' AND row_key=? AND rule='open'", '["gs","crit_stage_rates"]')
        self.assertEqual(len(alt), 1)
        self.assertIn("17/256", alt[0][0]); self.assertIn("1/16", alt[0][0])
        # every open discrepancy of the lot corresponds to no published row
        for t, cols in (("battle_constant", "game_id, key"), ("status_condition_effect", "status_id, game_id, key"), ("field_effect_modifier", "field_effect_id, game_id, target")):
            n = self.one(f"""SELECT COUNT(*) FROM discrepancy d JOIN {t} x ON d.row_key = json_array({cols.replace(", ", ", ")}) WHERE d.table_name=? AND d.rule='open'""", t)
            self.assertEqual(n, 0, t)

    def test_field_effects(self):
        m = lambda f, g, t: self.q("SELECT multiplier FROM field_effect_modifier WHERE field_effect_id=? AND game_id=? AND target=?", f, g, t)
        self.assertEqual((m("sun", "sv", "type:fire"), m("sun", "sv", "type:water")), ([(1.5,)], [(0.5,)]))
        self.assertEqual((m("electric-terrain", "xy", "type:electric"), m("electric-terrain", "sv", "type:electric")), ([(1.5,)], [(1.3,)]))
        self.assertEqual(m("misty-terrain", "sv", "type:dragon"), [(0.5,)])
        self.assertEqual(m("sandstorm", "dp", "stat:spd:type:rock"), [(1.5,)])
        self.assertEqual(m("sandstorm", "e", "stat:spd:type:rock"), [])
        self.assertEqual(self.q("SELECT target FROM field_effect_modifier WHERE field_effect_id='go-weather-windy' AND game_id='go' ORDER BY target"),
                         [("type:dragon",), ("type:flying",), ("type:psychic",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM field_effect WHERE kind='go-weather'"), 7)
        self.assertEqual((self.const("sv", "duration.psychic-terrain"), self.const("sv", "residual.sandstorm")), (5, 0.0625))
        self.assertIsNone(self.const("sv", "residual.hail"))                       # no hail in gen IX
        self.assertEqual(self.one("SELECT COUNT(*) FROM field_effect_modifier WHERE multiplier IS NULL"), 0)

    def test_natures(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM nature"), 25)
        self.assertEqual(self.one("SELECT COUNT(*) FROM nature WHERE increased IS NULL AND decreased IS NULL"), 5)
        self.assertEqual(self.q("SELECT increased, decreased FROM nature WHERE id='adamant'"), [("atk", "spa")])
        self.assertEqual(self.q("SELECT increased, decreased FROM nature WHERE id='timid'"), [("spe", "atk")])
        nm = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='nature' AND entity_id='adamant' AND field='name'"))
        self.assertEqual((nm["ja"], nm["en"], nm["fr"]), ("いじっぱり", "Adamant", "Rigide"))
        self.assertEqual(len(nm), 10)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='nature'"), 250)

    def test_status_effects(self):
        e = lambda s, g, k: json.loads(self.q("SELECT value FROM status_condition_effect WHERE status_id=? AND game_id=? AND key=?", s, g, k)[0][0])
        self.assertEqual((e("burn", "xy", "hp_fraction"), e("burn", "sm", "hp_fraction")), (0.125, 0.0625))
        self.assertEqual((e("paralysis", "rb", "speed_multiplier"), e("paralysis", "sv", "speed_multiplier")), (0.25, 0.5))
        self.assertEqual((e("confusion", "xy", "self_hit_pct"), e("confusion", "sv", "self_hit_pct")), (50, 33))
        self.assertEqual((e("sleep", "rb", "unable_to_act_turns"), e("sleep", "sv", "unable_to_act_turns")), ({"min": 1, "max": 7}, {"min": 1, "max": 3}))
        self.assertEqual(e("poison", "rb", "hp_fraction"), 0.0625)
        self.assertEqual(self.one("SELECT COUNT(*) FROM status_condition_effect WHERE status_id='freeze'"), 0)   # thaw chance: one source only
        # Champions values from Poképédia are not used
        self.assertEqual(self.one("SELECT COUNT(*) FROM battle_constant WHERE game_id IN ('champions','za','la')"), 0)

    def test_provenance_and_no_prose(self):
        ok = "('game-data','unanimous','majority','manual','single-source')"
        for t, key in (("battle_constant", "json_array(game_id, key)"), ("status_condition_effect", "json_array(status_id, game_id, key)"),
                       ("field_effect_modifier", "json_array(field_effect_id, game_id, target)"), ("nature", "json_array(id)")):
            self.assertEqual(self.one(f"SELECT COUNT(*) FROM {t} x WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='{t}' AND v.row_key = {key} AND v.status IN {ok})"), 0, t)
        for t in ("battle_constant", "status_condition_effect", "field_effect_modifier"):
            self.assertEqual(self.one(f"SELECT COUNT(*) FROM {t} WHERE LENGTH(COALESCE(note,'')) > 120"), 0, t)
        self.assertEqual(self.one("SELECT COUNT(*) FROM battle_constant WHERE LENGTH(value) > 400"), 0)

    def test_api(self):
        idx = json.loads((API / "battle" / "index.json").read_text("utf-8"))
        self.assertEqual(idx["counts"]["natures"], 25)
        self.assertGreater(idx["counts"]["constants"], 300)
        nat = json.loads((API / "battle" / "natures.json").read_text("utf-8"))
        self.assertEqual(len(nat["natures"]), 25)
        sv = json.loads((API / "battle" / "constants" / "sv.json").read_text("utf-8"))
        self.assertEqual(sv["constants"]["crit_multiplier"]["value"], 1.5)
        self.assertEqual(sv["type_chart"], "gen6+")
        ch = json.loads((API / "type" / "charts.json").read_text("utf-8"))["charts"]
        self.assertEqual(ch["gen1"]["efficacy"]["ghost"]["psychic"], 0.0)
        self.assertEqual(set(ch), {"gen1", "gen2-5", "gen6+", "go"})
        fe = {e["id"] for e in json.loads((API / "battle" / "field-effects.json").read_text("utf-8"))["effects"]}
        self.assertTrue({"sun", "electric-terrain", "trick-room", "go-weather-clear"} <= fe)
        self.assertEqual(len(json.loads((API / "battle" / "status.json").read_text("utf-8"))["statuses"]), 9)
        eps = json.loads((API / "index.json").read_text("utf-8"))["endpoints"]
        for k in ("battle_index", "battle_constants", "battle_constants_game", "battle_field_effects", "battle_status", "battle_natures"):
            self.assertIn(k, eps)



class Phase5bBattleMoves(unittest.TestCase):
    """Phase 5, lot 5b: flags, move_effect_stat, G-Max 20001-20033, variant links (schema 1.5.0)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_gmax_reserved_ids(self):
        rows = self.q("SELECT id, slug, kind, generation_id FROM move WHERE kind='gmax' ORDER BY id")
        self.assertEqual(len(rows), 33)
        self.assertEqual(rows[0]["id"], 20001)
        self.assertEqual(rows[-1]["id"], 20033)
        self.assertEqual([r["id"] for r in rows], list(range(20001, 20034)))
        self.assertTrue(all(r["generation_id"] == 8 for r in rows))
        vine = next(r for r in rows if r["slug"] == "g-max-vine-lash")
        self.assertEqual(vine["id"], 20027)

    def test_gmax_form_id_required(self):
        d = self.q("SELECT COUNT(*) n FROM move_variant_link WHERE kind='gmax' AND (form_id IS NULL OR form_id='')")[0]["n"]
        self.assertEqual(d, 0)
        zf = self.q("SELECT COUNT(*) n FROM move_variant_link WHERE kind IN ('z','max') AND form_id IS NOT NULL AND form_id!=''")[0]["n"]
        self.assertEqual(zf, 0)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO move_variant_link (game_id, base_move_id, variant_move_id, kind) VALUES ('sw', 1, 20001, 'gmax')")
        self.db.rollback()

    def test_unique_z_slot_and_thunderbolt(self):
        dups = self.q("""SELECT game_id, base_move_id, COUNT(*) n FROM move_variant_link
                         WHERE kind='z' GROUP BY game_id, base_move_id HAVING n>1""")
        self.assertEqual(dups, [])
        # typé Z kept for Thunderbolt (special → 647); exclusives 700 and 719 not published
        typ = self.q("SELECT variant_move_id FROM move_variant_link WHERE base_move_id=85 AND kind='z' AND game_id='sm'")
        self.assertEqual([r["variant_move_id"] for r in typ], [647])
        excl = self.q("SELECT COUNT(*) n FROM move_variant_link WHERE variant_move_id IN (700, 719)")[0]["n"]
        self.assertEqual(excl, 0)

    def test_flamethrower_and_swords_dance(self):
        ft = self.q("SELECT flags, makes_contact, target, effect_chance FROM move_game WHERE move_id=53 AND game_id='sv'")[0]
        self.assertEqual(json.loads(ft["flags"]), ["protect"])
        self.assertEqual(ft["makes_contact"], 0)
        self.assertEqual(ft["target"], "selected-pokemon")
        self.assertEqual(ft["effect_chance"], 10)
        # gen 1: contact mechanic not yet introduced, no flags
        rb = self.q("SELECT flags, makes_contact FROM move_game WHERE move_id=53 AND game_id='rb'")[0]
        self.assertFalse(rb["flags"])
        es = self.q("SELECT target, effect, amount, chance_pct FROM move_effect_stat WHERE move_id=53 AND game_id='sv'")
        self.assertEqual([(r["target"], r["effect"], r["chance_pct"]) for r in es], [("target", "burn", 10)])
        sd = self.q("SELECT target, effect, amount, chance_pct FROM move_effect_stat WHERE move_id=14 AND game_id='sv'")
        self.assertEqual([(r["target"], r["effect"], r["amount"], r["chance_pct"]) for r in sd], [("user", "atk", 2, 100)])

    def test_typed_z_kind_and_vine_lash_link(self):
        self.assertEqual(self.q("SELECT kind FROM move WHERE id=623")[0]["kind"], "z")
        self.assertEqual(self.q("SELECT kind FROM move WHERE id=657")[0]["kind"], "z")
        links = self.q("SELECT form_id FROM move_variant_link WHERE variant_move_id=20027 AND game_id='sw'")
        self.assertTrue(links)
        self.assertEqual({r["form_id"] for r in links}, {"3-gmax"})


    def test_psychic_move_game_gen3_to_8(self):
        """Serebii type list psychict.shtml was missed; official Psychic moves must exist from Gen III to VIII."""
        for g in ("rs", "frlg", "e", "dp", "pt", "hgss", "bw", "b2w2", "xy", "oras", "sm", "usum", "sw"):
            n = self.q("SELECT COUNT(*) n FROM move_game WHERE game_id=? AND type_id='psychic' AND move_id<10000", g)[0]["n"]
            self.assertGreater(n, 0, g)
        psy = self.q("SELECT type_id, damage_class, power FROM move_game WHERE move_id=94 AND game_id='sw'")
        self.assertTrue(psy)
        self.assertEqual(psy[0]["type_id"], "psychic")
        self.assertEqual(psy[0]["damage_class"], "special")
        # typé Z special 649, Max Mindstorm 769, G-Max Gravitas 20016 → 826-gmax
        # Psychic itself takes Mew's exclusive Z (Genesis Supernova 703); typé special 649 covers the other special Psy moves
        z = self.q("SELECT variant_move_id FROM move_variant_link WHERE base_move_id=94 AND kind='z' AND game_id='sm'")
        self.assertEqual([r["variant_move_id"] for r in z], [703])
        self.assertGreater(self.q("SELECT COUNT(*) n FROM move_variant_link WHERE variant_move_id=649 AND game_id='sm'")[0]["n"], 0)
        self.assertGreater(self.q("SELECT COUNT(*) n FROM move_variant_link WHERE variant_move_id=648 AND game_id='sm'")[0]["n"], 0)
        mx = self.q("SELECT variant_move_id FROM move_variant_link WHERE base_move_id=94 AND kind='max' AND game_id='sw'")
        self.assertEqual([r["variant_move_id"] for r in mx], [769])
        gm = self.q("SELECT form_id FROM move_variant_link WHERE variant_move_id=20016 AND game_id='sw' AND base_move_id=94")
        self.assertEqual({r["form_id"] for r in gm}, {"826-gmax"})

    def test_api_5b(self):
        gmax = json.loads((API / "battle" / "gmax.json").read_text("utf-8"))
        self.assertEqual(gmax["count"], 33)
        self.assertEqual(gmax["id_range"], {"from": 20001, "to": 20033})
        vine = next(m for m in gmax["moves"] if m["id"] == 20027)
        self.assertEqual(vine["slug"], "g-max-vine-lash")
        self.assertIn("3-gmax", vine["forms"])
        self.assertEqual(vine["names"].get("fr"), "Fouet G-Max")
        var = json.loads((API / "battle" / "variants.json").read_text("utf-8"))
        self.assertGreaterEqual(var["counts"]["gmax"], 1)
        self.assertTrue(all("form_id" in x for x in var["links"] if x["kind"]=="gmax"))
        fl = json.loads((API / "move" / "53.json").read_text("utf-8"))
        self.assertIn("protect", fl["games"]["sv"].get("flags") or [])
        self.assertEqual(fl["games"]["sv"].get("makes_contact"), False)
        self.assertTrue(any(e["effect"]=="burn" and e["chance_pct"]==10 for e in fl.get("effects") or [] if e["game_id"]=="sv"))
        thunder = json.loads((API / "move" / "85.json").read_text("utf-8"))
        zsm = [v for v in thunder.get("variants") or [] if v["kind"]=="z" and v["game_id"]=="sm"]
        self.assertEqual([v["variant_move_id"] for v in zsm], [647])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertIn("battle_gmax", idx["endpoints"])
        self.assertIn("battle_variants", idx["endpoints"])
        bidx = json.loads((API / "battle" / "index.json").read_text("utf-8"))
        self.assertEqual(bidx["counts"]["gmax_moves"], 33)


class Phase5dPvp(unittest.TestCase):
    """Phase 5, lot 5d: GO PvP leagues, shields and charged priority (schema 1.5.0, no new table)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]
        self.api = API

    def tearDown(self):
        self.db.close()

    def const(self, key):
        return self.one("SELECT value FROM battle_constant WHERE game_id='go' AND key=?", key)

    def test_no_new_table(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE '%pvp%' AND name NOT LIKE 'go_%'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM game WHERE id='go-pvp'"), 0)

    def test_league_caps(self):
        self.assertEqual(self.const("pvp.league.great.max_cp"), "1500")
        self.assertEqual(self.const("pvp.league.ultra.max_cp"), "2500")
        self.assertEqual(self.const("pvp.league.master.max_cp"), "10000")
        self.assertEqual(self.const("pvp.league.ultra.unlock_min_cp"), "1500")
        self.assertEqual(self.const("pvp.league.master.unlock_min_cp"), "2500")
        for lg in ("great", "ultra", "master"):
            self.assertEqual(self.const(f"pvp.league.{lg}.team_size"), "3")

    def test_banned_species_exist(self):
        for lg in ("great", "ultra", "master"):
            ids = json.loads(self.const(f"pvp.league.{lg}.banned_species"))
            self.assertIn(132, ids); self.assertIn(292, ids)
            for i in ids:
                self.assertEqual(self.one("SELECT COUNT(*) FROM species WHERE id=?", i), 1)
        self.assertEqual(len(json.loads(self.const("pvp.league.great.banned_species"))), 16)

    def test_shields_majority_and_cmp_open(self):
        self.assertEqual(self.const("pvp.shields_per_battle"), "2")
        v = self.one("SELECT status FROM verification WHERE table_name='battle_constant' AND row_key=json_array('go','pvp.shields_per_battle')")
        self.assertEqual(v, "majority")
        self.assertEqual(self.q("SELECT 1 FROM battle_constant WHERE key LIKE 'pvp.charged_priority%'"), [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='battle_constant' AND rule='open' AND row_key=json_array('go','pvp.charged_priority')"), 1)

    def test_every_pvp_constant_is_verified(self):
        self.assertEqual(self.one("""SELECT COUNT(*) FROM battle_constant c LEFT JOIN verification v
            ON v.table_name='battle_constant' AND v.row_key=json_array(c.game_id, c.key)
            WHERE c.game_id='go' AND c.key LIKE 'pvp.%' AND v.row_key IS NULL"""), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM battle_constant WHERE game_id='go' AND key LIKE 'pvp.%'"), 26)

    def test_endpoints(self):
        p = json.loads((self.api / "go" / "pvp.json").read_text("utf-8"))
        self.assertEqual(p["leagues"]["great"]["max_cp"], 1500)
        self.assertEqual(p["leagues"]["ultra"]["max_cp"], 2500)
        self.assertEqual(p["leagues"]["master"]["max_cp"], 10000)
        self.assertEqual(p["shields_per_battle"], 2)
        self.assertEqual([o["row"][1] for o in p["open_questions"]], ["pvp.charged_priority"])
        v = json.loads((self.api / "battle" / "constants" / "go-pvp.json").read_text("utf-8"))
        self.assertEqual(v["game_id"], "go-pvp")
        self.assertTrue(all(k.startswith("pvp.") for k in v["constants"]))
        self.assertEqual(len(v["constants"]), 26)
        idx = json.loads((self.api / "index.json").read_text("utf-8"))
        self.assertIn("go_pvp", idx["endpoints"])

    def test_pvp_move_stats_exposed(self):
        mv = {m["id"]: m for m in json.loads((self.api / "go" / "moves.json").read_text("utf-8"))}
        self.assertEqual(mv["FIRE_SPIN_FAST"]["pvp"], {"energy": 10, "power": 11, "turns": 3})
        self.assertEqual(sum(1 for m in mv.values() if m["kind"] == "fast" and "pvp" in m), 81)
        one = json.loads((self.api / "go" / "move" / "FIRE_SPIN_FAST.json").read_text("utf-8"))
        self.assertEqual(one["pvp"]["turns"], 3)


class Phase5eEffects(unittest.TestCase):
    """Phase 5, lots 5e and 5e2: structured effects of abilities and held items, with a structured condition (schema 1.6.0)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def ab(self, slug):
        return [(r["effect"], r["trigger"], r["target"], r["stat"], r["type_id"], r["status_id"], r["field_effect_id"], r["value"], r["unit"]) for r in
                self.q("SELECT e.* FROM ability_effect e JOIN ability a ON a.id=e.ability_id WHERE a.slug=? ORDER BY e.id", slug)]

    def it(self, slug):
        return [(r["effect"], r["trigger"], r["target"], r["stat"], r["type_id"], r["status_id"], r["value"], r["unit"]) for r in
                self.q("SELECT e.* FROM item_effect e JOIN item a ON a.id=e.item_id WHERE a.slug=? ORDER BY e.id", slug)]

    def test_counts_and_foreign_keys(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability_effect"), 144)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT ability_id) FROM ability_effect"), 115)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_effect"), 151)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT item_id) FROM item_effect"), 138)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability_effect e LEFT JOIN ability a ON a.id=e.ability_id WHERE a.id IS NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_effect e LEFT JOIN item a ON a.id=e.item_id WHERE a.id IS NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability_effect WHERE game_id<>'sv'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability_effect WHERE effect IN ('weather_set','terrain_set') AND field_effect_id IS NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability_effect WHERE effect NOT IN ('weather_set','terrain_set') AND field_effect_id IS NOT NULL"), 0)

    def test_key_abilities(self):
        self.assertEqual(self.ab("intimidate"), [("stat_stage", "on_switch_in", "all_opponents", "atk", None, None, None, -1.0, "stages")])
        self.assertEqual(self.ab("huge-power"), [("stat_mult", "passive", "self", "atk", None, None, None, 2.0, "multiplier")])
        self.assertEqual(self.ab("drizzle"), [("weather_set", "on_switch_in", "field", None, None, None, "rain", None, None)])
        self.assertEqual(self.ab("static"), [("status_inflict", "on_contact", "opponent", None, None, "paralysis", None, 30.0, "percent")])
        self.assertIn(("type_immunity", "passive", "self", None, "ground", None, None, None, None), self.ab("levitate"))

    def test_key_items(self):
        self.assertEqual(self.it("choice-band"), [("stat_mult", "passive", "self", "atk", None, None, 1.5, "multiplier")])
        self.assertEqual(self.it("leftovers"), [("hp_fraction_heal", "on_turn_end", "self", None, None, None, 0.0625, "fraction")])
        self.assertEqual(self.it("charcoal"), [("power_mult", "on_attack", "self", None, "fire", None, 1.2, "multiplier")])
        self.assertEqual(self.it("life-orb")[0][:2], ("damage_mult", "on_attack"))

    def test_no_single_source_row_and_open_questions(self):
        self.assertEqual(self.one("""SELECT COUNT(*) FROM verification WHERE table_name IN ('ability_effect','item_effect')
                                      AND status NOT IN ('unanimous','majority')"""), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name IN ('ability_effect','item_effect')"), 295)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open' AND table_name IN ('ability_effect','item_effect')"), 19)
        # an effect that fewer than two sources confirm has no row
        self.assertEqual(self.ab("as-one-glastrier"), [])
        self.assertEqual(self.it("figy-berry"), [])

    def cond(self, table, col, slug):
        owner = "ability" if table == "ability_effect" else "item"
        return [(r["effect"], r["stat"], r["type_id"], r["value"], r["condition_kind"], r["condition_field_effect_id"], r["condition_ref"], r["condition_value"]) for r in
                self.q(f"SELECT e.* FROM {table} e JOIN {owner} a ON a.id=e.{col} WHERE a.slug=? ORDER BY e.id", slug)]

    def test_conditions(self):
        c = lambda t, s_: self.cond(t, "ability_id" if t == "ability_effect" else "item_id", s_)
        self.assertEqual(c("ability_effect", "chlorophyll"), [("stat_mult", "spe", None, 2.0, "weather", "sun", None, None)])
        self.assertEqual(c("ability_effect", "surge-surfer"), [("stat_mult", "spe", None, 2.0, "terrain", "electric-terrain", None, None)])
        self.assertEqual(c("ability_effect", "multiscale"), [("damage_mult", None, None, 0.5, "hp_at_least", None, None, 1.0)])
        self.assertEqual(c("ability_effect", "tinted-lens"), [("damage_mult", None, None, 2.0, "effectiveness", None, "not-very-effective", None)])
        self.assertEqual(c("ability_effect", "flare-boost"), [("power_mult", None, None, 1.5, "move_category", None, "special", None)])
        self.assertEqual(c("ability_effect", "blaze")[0][4:], ("hp_at_most", None, None, 1 / 3))
        self.assertEqual(c("item_effect", "damp-rock"), [("weather_extend", None, None, 3.0, "weather", "rain", None, None)])
        self.assertEqual(c("item_effect", "expert-belt"), [("damage_mult", None, None, 1.2, "effectiveness", None, "super-effective", None)])
        self.assertEqual(c("item_effect", "light-ball")[0][4:], ("species", None, "25", None))
        self.assertEqual(c("item_effect", "thick-club"), [("stat_mult", "atk", None, 2.0, "species", None, "104,105", None)])
        self.assertEqual(c("item_effect", "black-sludge"), [("hp_fraction_heal", None, None, 0.0625, "holder_type", None, "poison", None)])
        self.assertEqual(c("item_effect", "fire-gem"), [("power_mult", None, "fire", 1.3, None, None, None, None)])
        # unconditional rows keep a NULL condition (the 4 columns all NULL)
        self.assertEqual(c("ability_effect", "intimidate")[0][4:], (None, None, None, None))
        self.assertEqual(c("item_effect", "choice-band")[0][4:], (None, None, None, None))
        for t in ("ability_effect", "item_effect"):
            self.assertEqual(self.one(f"SELECT COUNT(*) FROM {t} WHERE condition_kind IS NULL AND (condition_field_effect_id IS NOT NULL OR condition_ref IS NOT NULL OR condition_value IS NOT NULL)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability_effect WHERE condition_kind IS NOT NULL"), 42)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_effect WHERE condition_kind IS NOT NULL"), 27)

    def test_condition_references(self):
        for t in ("ability_effect", "item_effect"):
            self.assertEqual(self.one(f"SELECT COUNT(*) FROM {t} WHERE condition_kind IN ('move_type','holder_type') AND condition_ref NOT IN (SELECT id FROM type)"), 0)
            for r in self.q(f"SELECT condition_ref FROM {t} WHERE condition_kind='species'"):
                for sid in r[0].split(","):
                    self.assertEqual(self.one("SELECT COUNT(*) FROM species WHERE id=?", int(sid)), 1)
        # the CHECKs close the vocabulary
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE ability_effect SET condition_kind='moon' WHERE id=1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE item_effect SET condition_kind='move_category', condition_ref='fire' WHERE id=1")
        self.db.rollback()

    def test_held_items_added(self):
        self.assertGreaterEqual(self.one("SELECT COUNT(*) FROM item"), 176)  # 176 at lot 5e, 222 since lot 8k
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i LEFT JOIN translation t ON t.entity_type='item' AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name' AND t.language_id='en' WHERE t.text IS NULL"), 0)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND field='name' AND language_id='en' AND entity_id=(SELECT CAST(id AS TEXT) FROM item WHERE slug='choice-band')"), "Choice Band")

    def test_endpoints(self):
        ab = json.loads((API / "battle" / "abilities.json").read_text("utf-8"))
        it = json.loads((API / "battle" / "items.json").read_text("utf-8"))
        self.assertEqual(ab["counts"], {"abilities_total": 314, "abilities_with_effects": 115, "effects": 144, "conditional_effects": 42})
        self.assertEqual(it["counts"], {"items_with_effects": 138, "effects": 151, "conditional_effects": 27})
        self.assertEqual(len(ab["open_questions"]), 7)
        self.assertEqual(len(it["open_questions"]), 12)
        intim = next(a for a in ab["abilities"] if a["slug"] == "intimidate")
        self.assertEqual(intim["effects"][0]["value"], -1.0)
        self.assertEqual(intim["names"]["fr"], "Intimidation")
        idx = json.loads((API / "battle" / "index.json").read_text("utf-8"))
        self.assertEqual(idx["files"]["abilities"], "battle/abilities.json")
        ep = json.loads((API / "index.json").read_text("utf-8"))["endpoints"]
        self.assertIn("battle_abilities", ep); self.assertIn("battle_items", ep)


class Phase9iItemsSwordShield(unittest.TestCase):
    """Lot 9i (Objets Lot #3) : tous les objets du sac de Pokémon Épée / Bouclier (sw, DLC inclus non séparés).
    ItemStorage8SWSH.cs (964 index, 9 poches) → 956 objets uniques (8 doublons d'état fusionnés : Pointeau ADN (2), Necrosol (2),
    Necroluna (2), Rênes de l'Unité (1)/(2)/(3), Moticyclette (2)/(3)/(4)) ;
    item 1 313 → 1 804 (+491 item PokeAPI, aucun id ≥ 10000) ; item_game 1 800 → 2 756 (+956 sw, dont 12 prix PokeAPI SWSH
    et 306 unreleased : 18 Unreleased + 288 Cristaux Dynamax 1291–1578 non obtenables) ;
    translation 79 922 → 84 832 (+4 910) ; external_id 12 731 → 13 713 (+982) ; +22 écarts de noms clos (game-data).
    Données 2026.12.30.1, update_log 86."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_sw(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE category='dynamax-crystals'"), 300)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        # choix : Boîte Pokémon (2) et Canne à Pêche (SW/SH) gardent leurs ids PokeAPI propres à SWSH
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=1139"), [("pokemon-box-link", "gameplay")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=1142"), [("fishing-rod--galar", "gameplay")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=1143"), [("rotom-bike", "gameplay")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=1320"), [("instant-noodles", "curry-ingredients")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=1321"), [("precooked-burger", "curry-ingredients")])
        # 10 langues par objet ; marqueurs internes PKHeX retirés, « (?) » de Note Légende (?) conservé
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name' AND NOT (language_id='fr' AND CAST(entity_id AS INTEGER) BETWEEN 11787 AND 11807) AND (text LIKE '%(1)' "
                                  "OR text LIKE '%(2)' OR text LIKE '%(3)' OR text LIKE '%(4)' OR text LIKE '%(SW/SH)' OR text LIKE '%(G8)')"), 0)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1139' AND field='name' AND language_id='fr'"), "Boîte Pokémon")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1142' AND field='name' AND language_id='fr'"), "Canne à Pêche")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1143' AND field='name' AND language_id='fr'"), "Moticyclette")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1320' AND field='name' AND language_id='fr'"), "Nouilles")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1321' AND field='name' AND language_id='fr'"), "Steak Haché")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1647' AND field='name' AND language_id='fr'"), "Note Légende (?)")
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"), [("*", "game-data", 2436)])
        self.assertEqual(self.q("SELECT system, COUNT(*) FROM external_id WHERE entity_type='item' GROUP BY 1 ORDER BY 1"),
                         [("game-index", 2436), ("slug", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_sw(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw'"), 956)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='sw'"), 956)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw' AND price IS NOT NULL"), 12)
        self.assertEqual(self.q("SELECT price FROM item_game WHERE item_id=2 AND game_id='sw'"), [(800,)])
        self.assertEqual(self.q("SELECT price FROM item_game WHERE item_id=305 AND game_id='sw'"), [(40000,)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='sw' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 546, "machinerecord": 200, "berry": 53, "key": 39, "medicine": 36, "balls": 27,
                                   "ingredients": 25, "treasure": 20, "battle": 10})
        # non obtenables : 18 index Unreleased (16, 298–313, 500) + 288 Cristaux Dynamax 1291–1578 ; 1279–1290 restent normaux
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw' AND json_extract(extra, '$.unreleased') = 1"), 306)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw' AND json_extract(extra, '$.unreleased') = 1 "
                                  "AND game_index BETWEEN 1291 AND 1578"), 288)
        self.assertEqual(self.q("SELECT game_index FROM item_game WHERE game_id='sw' AND json_extract(extra, '$.unreleased') = 1 "
                                "AND game_index NOT BETWEEN 1291 AND 1578 ORDER BY game_index"),
                         [(16,), *[(i,) for i in range(298, 314)], (500,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw' AND game_index BETWEEN 1279 AND 1290 "
                                  "AND json_extract(extra, '$.unreleased') IS NULL"), 12)
        # 8 doublons d'état fusionnés sur 5 objets
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='sw' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        self.assertEqual([(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt],
                         [(671, 628, [629]), (989, 943, [945]), (990, 944, [946]), (1143, 1081, [1266, 1585, 1586]), (1658, 1590, [1591, 1607])])
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='sw' AND item_id IN (1139, 1142) ORDER BY item_id"),
                         [(1139, 1075), (1142, 1080)])
        # Baie Selro : ligne sw ajoutée, lignes précédentes inchangées
        self.assertEqual(self.q("SELECT game_id, game_index, price, extra FROM item_game WHERE item_id=2279 ORDER BY game_id"),
                         [("bdsp", 686, None, '{"pocket":"berry"}'), ("champions", None, 400, '{"currency":"VP"}'), ("oras", 686, None, '{"pocket":"berry"}'), ("sm", 686, None, '{"pocket":"berry"}'),
                          ("sv", 686, None, '{"pocket":"berry"}'),
                          ("sw", 686, None, '{"pocket":"berry"}'), ("usum", 686, None, '{"pocket":"berry"}'), ("xy", 686, None, '{"pocket":"berry"}'), ("za", 686, None, '{"pocket":"berry"}')])
        # non-régression champions + sv + za
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions'"), 173)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv'"), 1103)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za'"), 524)
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item_game' AND status='game-data' GROUP BY 1, 2"),
                         [("*", "game-data", 9850), ("extra", "game-data", 8)])

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=86"), 22)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=86 AND table_name='translation' AND rule='game-data' AND closed_update_id=86"), 22)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"), [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=86").startswith("Lot 9i"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        bike = json.loads((API / "item" / "1143.json").read_text("utf-8"))
        self.assertEqual((bike["slug"], bike["names"]["fr"], bike["games"]["sw"]["game_index"], bike["games"]["sw"]["extra"]["alt_game_indices"]),
                         ("rotom-bike", "Moticyclette", 1081, [1266, 1585, 1586]))
        box = json.loads((API / "item" / "1139.json").read_text("utf-8"))
        self.assertEqual((box["slug"], box["names"]["fr"], box["games"]["sw"]["game_index"]), ("pokemon-box-link", "Boîte Pokémon", 1075))


class Phase9kItemsSunMoon(unittest.TestCase):
    """Lot 9k (Objets Lot #4) : tous les objets du sac de Pokémon Soleil / Lune (sm) ; USUM est un lot à part.
    ItemStorage7SM.cs (636 index, 7 poches dont ZCrystalKey 807–835 et ZCrystalHeld 776–794, 798–806, 836) → 606 objets uniques
    (30 doublons fusionnés : Pointeau ADN (2) 629 → 671, et les 29 Cristaux Z « clé » du sac → Cristaux Z « tenus », plan-objets.md) ;
    item 1 804 → 1 894 (+90 item PokeAPI, aucun id ≥ 10000) ; item_game 2 756 → 3 362 (+606 sm, dont 11 prix PokeAPI SM et 56 unreleased) ;
    translation 84 832 → 85 732 (+900) ; external_id 13 713 → 13 893 (+180) ; +42 écarts de noms PKHeX/PokeAPI clos (game-data).
    Données 2027.01.01.8, update_log 99."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_sm(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        # Cristaux Z : ids PokeAPI « tenus » ; aucun id « sac » (--bag) créé
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE category='z-crystals'"), 29)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE slug LIKE '%--bag'"), 0)
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=817"), [("normalium-z--held", "z-crystals")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=877"), [("pikashunium-z--held", "z-crystals")])
        # choix : Canne à Pêche (SM) garde l'id PokeAPI 879 (fishing-rod)
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=879"), [("fishing-rod", "gameplay")])
        self.assertEqual(self.q("SELECT slug FROM item WHERE id=838"), [("z-ring",)])
        # 10 langues par objet ; marqueurs internes PKHeX « (2) », « (SM) », « (G6-8) », « [Z] » retirés
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name' AND NOT (language_id='fr' AND CAST(entity_id AS INTEGER) BETWEEN 11787 AND 11807) AND (text LIKE '%(2)' "
                                  "OR text LIKE '%(SM)' OR text LIKE '%(G6-8)' OR text LIKE '%[Z]')"), 0)
        self.assertEqual(self.q("SELECT entity_id, text FROM translation WHERE entity_type='item' AND field='name' AND language_id='fr' "
                                "AND entity_id IN ('671', '749', '817', '877', '879') ORDER BY CAST(entity_id AS INTEGER)"),
                         [("671", "Pointeau ADN"), ("749", "CT100"), ("817", "Normazélite"), ("877", "Pikachazélite"), ("879", "Canne à Pêche")])
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"), [("*", "game-data", 2436)])
        self.assertEqual(self.q("SELECT system, COUNT(*) FROM external_id WHERE entity_type='item' GROUP BY 1 ORDER BY 1"),
                         [("game-index", 2436), ("slug", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_sm(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sm'"), 606)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='usum'"), 638)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sm' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='sm'"), 606)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='sm' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 800), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000), (13, 1000), (14, 300), (15, 1000)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='sm' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 335, "machine": 100, "berry": 67, "medicine": 54, "zcrystalheld": 28, "key": 21, "zcrystalkey": 1})
        # 56 index de la liste Unreleased de PKHeX
        self.assertEqual(self.q("SELECT game_index FROM item_game WHERE game_id='sm' AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index"),
                         [(i,) for i in (5, 16, *range(64, 72), 103, 111, 164, 166, 167, *range(175, 184), 215, *range(260, 265),
                                         499, *range(548, 564), 576, 584, 585, *range(587, 591), 699, 715)])
        # 30 doublons fusionnés : Pointeau ADN (2) + 29 Cristaux Z « clé » (807–835) rangés dans alt_game_indices
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='sm' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        alt = [(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt]
        self.assertEqual(len(alt), 30)
        self.assertEqual(alt[0], (671, 628, [629]))
        zc = [a for a in alt if a[0] != 671]
        self.assertEqual(len(zc), 29)
        self.assertEqual(sorted(a[1] for a in zc), [*range(776, 795), *range(798, 807), 835])
        self.assertEqual(sorted(a[2][0] for a in zc), [*range(807, 835), 836])
        self.assertTrue(all(len(a[2]) == 1 for a in zc))
        self.assertIn((817, 776, [807]), zc)
        # Pikachazélite : l'index « clé » 835 est plus petit que l'index « tenu » 836
        self.assertIn((877, 835, [836]), zc)
        self.assertEqual(self.q("SELECT game_index, extra FROM item_game WHERE game_id='sm' AND item_id=879"), [(842, '{"pocket":"key"}')])
        # objets propres à USUM (Cristaux Z de Solgaleo, Lunala, Necrozma, Mimiqui, Lougaroc, Tokopiyon, Super Bracelet Z) :
        # absents de sm ; ajoutés par le lot 9m (usum), sans ligne sm
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE slug IN ('solganium-z--held', 'lunalium-z--held', 'ultranecrozium-z--held', "
                                  "'mimikium-z--held', 'lycanium-z--held', 'kommonium-z--held', 'z-power-ring')"), 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game g JOIN item i ON i.id=g.item_id WHERE g.game_id='sm' AND i.slug IN "
                                  "('solganium-z--held', 'lunalium-z--held', 'ultranecrozium-z--held', 'mimikium-z--held', 'lycanium-z--held', 'kommonium-z--held', 'z-power-ring')"), 0)
        # Baie Selro : ligne sm ajoutée, lignes précédentes inchangées
        self.assertEqual(self.q("SELECT game_id, game_index, price, extra FROM item_game WHERE item_id=2279 ORDER BY game_id"),
                         [("bdsp", 686, None, '{"pocket":"berry"}'), ("champions", None, 400, '{"currency":"VP"}'), ("oras", 686, None, '{"pocket":"berry"}'), ("sm", 686, None, '{"pocket":"berry"}'),
                          ("sv", 686, None, '{"pocket":"berry"}'), ("sw", 686, None, '{"pocket":"berry"}'), ("usum", 686, None, '{"pocket":"berry"}'), ("xy", 686, None, '{"pocket":"berry"}'), ("za", 686, None, '{"pocket":"berry"}')])
        # non-régression champions + sv + za + sw
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions'"), 173)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv'"), 1103)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za'"), 524)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw'"), 956)
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item_game' AND status='game-data' GROUP BY 1, 2"),
                         [("*", "game-data", 9850), ("extra", "game-data", 8)])

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=88"), 42)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=88 AND table_name='translation' AND rule='game-data' AND closed_update_id=88"), 42)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"), [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=88").startswith("Lot 9k"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        pik = json.loads((API / "item" / "877.json").read_text("utf-8"))
        self.assertEqual((pik["slug"], pik["names"]["fr"], pik["games"]["sm"]["game_index"], pik["games"]["sm"]["extra"]["alt_game_indices"]),
                         ("pikashunium-z--held", "Pikachazélite", 835, [836]))
        rod = json.loads((API / "item" / "879.json").read_text("utf-8"))
        self.assertEqual((rod["slug"], rod["names"]["fr"], rod["games"]["sm"]["game_index"]), ("fishing-rod", "Canne à Pêche", 842))

class Phase9lMegaDlcAvailability(unittest.TestCase):
    """Lot 9l (31/12/2026) : Méga et cadeaux propres à Méga-Dimension.
    Données 2027.01.01.8, update_log 99."""

    ZA_REMOVED = (
        "254-mega", "257-mega", "260-mega", "358-mega", "380-mega", "381-mega", "384-mega",
        "398-mega", "485-mega", "491-mega", "623-mega", "740-mega", "768-mega",
        "801-mega", "801-original-mega", "807-mega", "952-mega", "970-mega",
        "978-curly-mega", "978-droopy-mega", "978-stretchy-mega", "998-mega",
        "382-primal", "383-primal", "678-female-mega",
    )

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def _statuses(self, fid, ver):
        return {r[0] for r in self.q("SELECT status FROM availability WHERE form_id=? AND version_id=?", fid, ver)}

    def test_za_megas_and_primals_only_in_mega_dimension(self):
        self.assertEqual(len(self.ZA_REMOVED), 25)
        for fid in self.ZA_REMOVED:
            self.assertNotIn("form-change", self._statuses(fid, "legends-za"), fid)
            self.assertIn("form-change", self._statuses(fid, "mega-dimension"), fid)
        self.assertEqual(self._statuses("998", "legends-za"), {"transfer"})

    def test_camerupt_and_diancie_mega_not_in_alola(self):
        for fid in ("323-mega", "719-mega"):
            for ver in ("sun", "moon", "ultra-sun", "ultra-moon"):
                self.assertNotIn("form-change", self._statuses(fid, ver), (fid, ver))

    def test_no_mega_from_transfer_only_base(self):
        rows = self.q("""
            SELECT a.form_id, a.version_id, f.base_form_id
            FROM availability a JOIN form f ON f.id = a.form_id
            WHERE f.category IN ('mega', 'primal') AND a.status = 'form-change'
              AND NOT EXISTS (
                  SELECT 1 FROM availability b
                  WHERE b.form_id = f.base_form_id AND b.version_id = a.version_id
                    AND b.status NOT IN ('transfer', 'unobtainable', 'storable-only'))
        """)
        self.assertEqual(rows, [])

    def test_zygarde_mega_preserved(self):
        for ver in ("legends-za", "mega-dimension"):
            self.assertIn("form-change", self._statuses("718-mega", ver), ver)

    def test_dlc_gifts(self):
        for fid in ("720", "801", "809", "999"):
            self.assertEqual(self._statuses(fid, "legends-za"), {"transfer"}, fid)
            self.assertIn("gift", self._statuses(fid, "mega-dimension"), fid)
        self.assertEqual(self._statuses("1000", "legends-za"), {"transfer"})
        self.assertIn("evolve", self._statuses("1000", "mega-dimension"))
        # Base-game gifts remain.
        for fid in ("152", "1", "618-galar", "665-marine", "670-eternal"):
            self.assertIn("gift", self._statuses(fid, "legends-za"), fid)

    def test_incarnate_forces_b2w2_unchanged(self):
        # lot 9n, exception (5c) : form-change avec le Miroir Sacré ; l'échange inter-version est conservé
        for fid in ("641", "642", "645"):
            for ver in ("black-2", "white-2"):
                self.assertEqual(self._statuses(fid, ver), {"trade-version-exclusive", "form-change"}, (fid, ver))

    def test_counts_version(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")


if __name__ == "__main__":
    unittest.main()


class Phase5cRaids(unittest.TestCase):
    """Phase 5, lot 5c-1: raid tiers and 930 Tera bosses (schema 1.5.0)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def test_boss_count_and_fk(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='tera-raid'"), 930)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss"), 7142)   # 5856 + 1286 distribution dens (lot 5f)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM raid_boss b
            LEFT JOIN raid_tier t ON t.game_id=b.game_id AND t.tier=b.tier AND t.kind=b.kind
            WHERE t.game_id IS NULL"""), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE form_id IS NULL OR form_id=''"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss b LEFT JOIN form f ON f.id=b.form_id WHERE f.id IS NULL"), 0)

    def test_tiers(self):
        # Paldea 1-7, Kitakami and Blueberry 1-6, Sword/Shield max-raid 1-5, GO max-battle 1-6, plus the 13 existing GO rows
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='sv' AND kind='tera-raid'"), 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='svmask' AND kind='tera-raid'"), 6)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='svdisk' AND kind='tera-raid'"), 6)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='sw' AND kind='max-raid' AND tier <> 'event'"), 5)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='go' AND kind='go-max-battle'"), 6)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='go' AND kind IN ('go-raid','go-shadow-raid')"), 13)
        r = self.q("SELECT boss_level, rules FROM raid_tier WHERE game_id='sv' AND tier='6' AND kind='tera-raid'")[0]
        self.assertEqual(r["boss_level"], 90)
        rules = json.loads(r["rules"])
        self.assertEqual(rules["hp_multiplier"], 25)
        self.assertEqual(rules["catch_level"], 75)
        self.assertEqual(rules["league_points"], 1800)
        r7 = json.loads(self.q("SELECT rules FROM raid_tier WHERE game_id='sv' AND tier='7' AND kind='tera-raid'")[0]["rules"])
        self.assertEqual(r7["hp_multiplier"], 30)
        r5 = json.loads(self.q("SELECT rules FROM raid_tier WHERE game_id='sv' AND tier='5' AND kind='tera-raid'")[0]["rules"])
        self.assertEqual(r5["shield"], {"non_tera": 0.2, "tera_other": 0.35, "tera_same": 0.75})
        self.assertEqual(r5["league_points"], 1600)
        # Kitakami 5-star: no published shield (Bulbapedia only)
        rkm = json.loads(self.q("SELECT rules FROM raid_tier WHERE game_id='svmask' AND tier='5' AND kind='tera-raid'")[0]["rules"])
        self.assertNotIn("shield", rkm)
        sw = json.loads(self.q("SELECT rules FROM raid_tier WHERE game_id='sw' AND tier='1' AND kind='max-raid'")[0]["rules"])
        self.assertEqual((sw["max_turns"], sw["max_kos"]), (10, 4))
        go = json.loads(self.q("SELECT rules FROM raid_tier WHERE game_id='go' AND tier='1' AND kind='go-max-battle'")[0]["rules"])
        self.assertEqual(go["mp_cost"], 250)
        self.assertEqual(go["xp_reward"], 5000)
        # HP / time of Max Battles are single-source: not published
        row = self.q("SELECT boss_hp, boss_cpm, time_limit_s FROM raid_tier WHERE game_id='go' AND tier='1' AND kind='go-max-battle'")[0]
        self.assertTrue(row["boss_hp"] is None and row["boss_cpm"] is None and row["time_limit_s"] is None)

    def test_venusaur_and_duplicate_dates(self):
        v = self.q("SELECT form_id, tera_type_id, start_at, end_at, shiny_possible, extra FROM raid_boss WHERE form_id='3' AND tera_type_id='ground' AND tier='7'")
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["shiny_possible"], 0)
        self.assertTrue(v[0]["start_at"])
        extra = json.loads(v[0]["extra"] or "{}")
        self.assertTrue(extra.get("windows"))
        # Pikachu Water, Roaring Moon Dragon, Iron Valiant Fairy: PKHeX duplicates, no dates
        for fid, tera in (("25", "water"), ("1005", "dragon"), ("1006", "fairy")):
            rows = self.q("SELECT id, start_at, end_at FROM raid_boss WHERE form_id=? AND tera_type_id=? AND tier='7'", fid, tera)
            self.assertGreaterEqual(len(rows), 2, (fid, tera))
            self.assertTrue(all(r["start_at"] is None and r["end_at"] is None for r in rows), (fid, tera))
        self.assertGreater(self.one("""SELECT COUNT(*) FROM discrepancy WHERE table_name='raid_boss' AND rule='open'
                                       AND column_name LIKE '%start_at%'"""), 0)
        # 7-star x30 vs Pokepedia x25 is recorded
        self.assertGreater(self.one("""SELECT COUNT(*) FROM discrepancy WHERE table_name='raid_tier'
                                       AND row_key=json_array('sv','7','tera-raid') AND column_name LIKE '%hp_multiplier%'"""), 0)

    def test_verification_and_api(self):
        n = self.one("SELECT COUNT(*) FROM raid_tier")
        v = self.one("SELECT COUNT(*) FROM verification WHERE table_name='raid_tier' AND status IN ('game-data','majority','unanimous','manual')")
        self.assertEqual(n, v)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss b WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='raid_boss' AND v.row_key=json_array(b.id) AND v.status IN ('game-data','majority','unanimous','manual'))"), 0)
        idx = json.loads((API / "raid" / "index.json").read_text("utf-8"))
        self.assertEqual(idx["counts"]["bosses"], 930)
        self.assertEqual(idx["counts"]["tera7"], 56)
        tiers = json.loads((API / "raid" / "tiers.json").read_text("utf-8"))
        self.assertTrue(any(t["game_id"]=="sv" and t["tier"]=="7" and t["rules"]["hp_multiplier"]==30 for t in tiers["tiers"]))
        t7 = json.loads((API / "raid" / "tera7.json").read_text("utf-8"))
        self.assertEqual(len(t7["bosses"]), 56)
        go = json.loads((API / "go" / "raids.json").read_text("utf-8"))
        self.assertTrue(any(t["kind"]=="go-max-battle" and t["tier"]=="1" and t["rules"]["mp_cost"]==250 for t in go["tiers"]))
        ep = json.loads((API / "index.json").read_text("utf-8"))["endpoints"]
        for k in ("raid_index", "raid_tiers", "raid_bosses", "raid_tera7", "raid_dens"):
            self.assertIn(k, ep)
        self.assertEqual(json.loads((API / "index.json").read_text("utf-8"))["schema_version"], "1.12.0")   # 1.12.0: migration 0013 (lot 8a)

class Phase5c2Dens(unittest.TestCase):
    """Phase 5, lot 5c-2: Sword/Shield Dynamax dens, Max Lair and crystals (schema 1.6.0)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def test_counts_and_fk(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND tier <> 'event'"), 4926)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND tier='lair'"), 273)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND tier='crystal'"), 13)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND tier IN ('1','2','3','4','5')"), 4640)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND game_id='sw' AND tier <> 'event'"), 2313)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND game_id='swisle'"), 1274)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND game_id='swcrown'"), 1339)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE kind='max-raid' AND tier <> 'event'"), 17)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='swisle' AND kind='max-raid'"), 5)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='swcrown' AND kind='max-raid'"), 7)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM raid_boss b
            LEFT JOIN raid_tier t ON t.game_id=b.game_id AND t.tier=b.tier AND t.kind=b.kind
            WHERE b.kind='max-raid' AND t.game_id IS NULL"""), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND (form_id IS NULL OR form_id='')"), 0)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM raid_boss b LEFT JOIN form f ON f.id=b.form_id
            WHERE b.kind='max-raid' AND f.id IS NULL"""), 0)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM raid_boss b LEFT JOIN location l ON l.id=b.location_id
            WHERE b.kind='max-raid' AND b.location_id IS NOT NULL AND l.id IS NULL"""), 0)

    def test_rates_locations_and_discrepancies(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND rate_pct IS NOT NULL"), 3959)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND location_id IS NOT NULL"), 1693)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND tier <> 'event' AND is_gigantamax=1"), 76)
        # Max Lair and crystals are game data only: no published rate
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE kind='max-raid' AND tier IN ('lair','crystal') AND rate_pct IS NOT NULL"), 0)
        self.assertEqual(self.one("SELECT location_id FROM raid_boss WHERE kind='max-raid' AND tier='lair' LIMIT 1"), "max-lair")
        # den 11, Dusty Bowl, 1-star Bronzor: agreed rate and location
        row = self.q("SELECT rate_pct, location_id, game_id, tier FROM raid_boss WHERE id=1184")[0]
        self.assertEqual((row["game_id"], row["tier"], row["location_id"], row["rate_pct"]), ("sw", "1", "dusty-bowl", 20.0))
        self.assertGreater(self.one("""SELECT COUNT(*) FROM discrepancy WHERE table_name='raid_boss'
            AND row_key LIKE '["den"%' AND rule='open'"""), 0)

    def test_api_dens(self):
        idx = json.loads((API / "raid" / "index.json").read_text("utf-8"))
        self.assertEqual(idx["counts"]["bosses"], 930)
        self.assertEqual(idx["counts"]["den_tables"], 192)
        self.assertEqual(idx["counts"]["den_bosses"], 4926)
        self.assertEqual(idx["files"]["dens"], "raid/dens.json")
        dens = json.loads((API / "raid" / "dens.json").read_text("utf-8"))
        self.assertEqual(len(dens["dens"]), 192)
        self.assertEqual(len(dens["max_lair"]), 273)
        self.assertEqual(len(dens["crystals"]), 13)
        self.assertTrue(any(d["den"] == 11 and d["game_id"] == "sw" and "dusty-bowl" in (d.get("location_ids") or []) for d in dens["dens"]))
        bosses = json.loads((API / "raid" / "bosses.json").read_text("utf-8"))
        self.assertEqual(len(bosses["bosses"]), 930)
        self.assertTrue(all(b["kind"] == "tera-raid" for b in bosses["bosses"]))
        ep = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(ep["schema_version"], "1.12.0")   # 1.12.0: migration 0013 (lot 8a)
        self.assertGreaterEqual(ep["data_version"], "2026.12.02.8")
        self.assertTrue(ep["endpoints"]["raid_dens"].endswith("raid/dens.json"))


class Phase6aLinks(unittest.TestCase):
    """Phase 6, lot 6a: checked links to the location pages of Red/Blue to HGSS (schema 1.7.0, table location_link)."""
    GAMES = ["rb", "y", "gs", "c", "rs", "e", "frlg", "dp", "pt", "hgss"]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def test_table_and_fk(self):
        self.assertGreater(self.one("SELECT COUNT(*) FROM location_link"), 800)
        self.assertEqual(self.q("PRAGMA foreign_key_check(location_link)"), [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE kind NOT IN ('page','interactive') OR url NOT LIKE 'https://%'"), 0)   # interactive: lot 6e
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE source_id NOT IN ('bulbapedia','serebii','pokepedia')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE (source_id='pokepedia') <> (language_id='fr')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE kind='page' AND game_id IS NULL AND url LIKE '%/pokearth/%/1st/%'"), 0)   # lot 6f: the per-game rows (game_id) point there
        # every location of the lot has a link, except the open cases recorded in discrepancy
        lot = ",".join("?" * len(self.GAMES))
        self.assertGreaterEqual(self.one(f"SELECT COUNT(DISTINCT lg.location_id) FROM location_game lg JOIN location_link ll ON ll.location_id=lg.location_id "
                                         f"WHERE lg.game_id IN ({lot})", *self.GAMES), 290)
        self.assertEqual(self.one("SELECT url FROM location_link WHERE location_id='mt-moon' AND source_id='bulbapedia'"),
                         "https://bulbapedia.bulbagarden.net/wiki/Mt._Moon")
        self.assertEqual(self.one("SELECT url FROM location_link WHERE location_id='mt-moon' AND source_id='serebii' AND kind='page' AND game_id IS NULL"),
                         "https://www.serebii.net/pokearth/kanto/mt.moon.shtml")

    def test_two_sources_and_verification(self):
        # each link has a verification (unanimous or majority) and at least two citations (its own page and a confirming source)
        rows = self.q("SELECT id FROM location_link")
        ver = {r["row_key"]: r["status"] for r in self.q("SELECT row_key, status FROM verification WHERE table_name='location_link'")}
        cit = collections.Counter(r["row_key"] for r in self.q("SELECT row_key FROM citation WHERE table_name='location_link'"))
        fb = {r["id"] for r in self.q("SELECT id FROM location_link WHERE kind='interactive' AND game_id IN ('dp','hgss','bw','b2w2','xy','oras')")}   # lot 6e-4: Serebii-only fallback games
        for r in rows:
            k = json.dumps([r["id"]], separators=(",", ":"))
            self.assertIn(ver.get(k), ("single-source",) if r["id"] in fb else ("unanimous", "majority"), k)
            self.assertGreaterEqual(cit[k], 1 if r["id"] in fb else 2, k)
        self.assertGreater(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy d JOIN location_link ll ON d.row_key = json_array('location', ll.location_id, ll.source_id) "
                                  "WHERE d.table_name='location_link'"), 0)

    def test_api(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")   # 1.12.0: migration 0013 (lot 8a)
        self.assertGreaterEqual(idx["data_version"], "2026.12.03.1")
        self.assertTrue(idx["endpoints"]["map_index"].endswith("map/index.json"))
        self.assertTrue(idx["endpoints"]["map"].endswith("map/{game_id}.json"))
        self.assertEqual(idx["counts"]["location_links"], self.one("SELECT COUNT(*) FROM location_link"))
        mi = json.loads((API / "map" / "index.json").read_text("utf-8"))
        self.assertEqual([g["game_id"] for g in mi["games"]], self.GAMES + Phase6bLinks.GAMES + Phase6cLinks.GAMES + Phase6dLinks.GAMES)
        for g in self.GAMES:
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(m["game_id"], g)
            self.assertEqual(len(m["locations"]), self.one("SELECT COUNT(*) FROM location_game WHERE game_id=?", g))
        rb = json.loads((API / "map" / "rb.json").read_text("utf-8"))
        moon = next(x for x in rb["locations"] if x["location_id"] == "mt-moon")
        self.assertEqual(sorted({l["source_id"] for l in moon["links"] if l["kind"] == "page"}), ["bulbapedia", "pokepedia", "serebii"])   # lot 6f: Serebii also has the per-game page
        self.assertFalse((API / "map" / "champions.json").exists())
        self.assertFalse((API / "map" / "go.json").exists())


class Phase6bLinks(unittest.TestCase):
    """Phase 6, lot 6b: checked links to the location pages of Black/White to Let's Go (no schema change)."""
    GAMES = ["bw", "b2w2", "xy", "oras", "sm", "usum", "lgpe"]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def test_links(self):
        lot = ",".join("?" * len(self.GAMES))
        self.assertGreater(self.one("SELECT COUNT(*) FROM location_link"), 1500)   # 6b: 1526 ; 6c adds more
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE (kind='page' AND game_id IS NOT NULL AND NOT (source_id='serebii' AND game_id IN ('rb','y','gs','c','frlg','hgss') AND url LIKE 'https://www.serebii.net/pokearth/kanto/%/%.shtml')) OR kind NOT IN ('page','interactive')"), 0)
        missing = self.one(f"SELECT COUNT(DISTINCT lg.location_id) FROM location_game lg WHERE lg.game_id IN ({lot}) AND NOT EXISTS "
                           f"(SELECT 1 FROM location_link ll WHERE ll.location_id=lg.location_id)", *self.GAMES)
        # lot 9b : +5 lieux sans lien (vaniville-town, santalune-city, snowbelle-city, kalos-hotels, poke-pelago), 5 -> 10
        self.assertLessEqual(missing, 10)   # the rest are open cases in discrepancy
        self.assertEqual(sorted(r[0] for r in self.db.execute(
            f"SELECT DISTINCT lg.location_id FROM location_game lg WHERE lg.game_id IN ({lot}) AND NOT EXISTS "
            f"(SELECT 1 FROM location_link ll WHERE ll.location_id=lg.location_id)", self.GAMES)),
            ["indigo-plateau", "kalos-hotels", "lavender-town", "nimbasa-city", "poke-pelago",
             "roaming-unova", "santalune-city", "snowbelle-city", "thrifty-megamart--abandoned-site", "vaniville-town"])
        # Lumiose City: Serebii's Kalos page now redirects to the Z-A hub, so only the two wikis are published (open case recorded)
        self.assertEqual(self.one("SELECT group_concat(source_id) FROM (SELECT source_id FROM location_link WHERE location_id='lumiose-city' ORDER BY 1)"), "bulbapedia,pokepedia")
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND row_key='[\"location\",\"lumiose-city\",\"serebii\"]' AND rule='open'"), 1)
        self.assertEqual(self.one("SELECT url FROM location_link WHERE location_id='accumula-town' AND source_id='serebii' AND kind='page'"), "https://www.serebii.net/pokearth/unova/accumulatown.shtml")
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='location_link' AND v.row_key='['||ll.id||']' AND v.status IN ('unanimous','majority')) AND NOT (ll.kind='interactive' AND ll.game_id IN ('dp','hgss','bw','b2w2','xy','oras'))"), 0)

    def test_api(self):
        for g in self.GAMES:
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(m["game_id"], g)
            self.assertEqual(len(m["locations"]), self.one("SELECT COUNT(*) FROM location_game WHERE game_id=?", g))
        mi = json.loads((API / "map" / "index.json").read_text("utf-8"))
        self.assertEqual(len(mi["games"]), 27)


class Phase6cLinks(unittest.TestCase):
    """Phase 6, lot 6c: checked links to the location pages of Sword/Shield (and DLC), BDSP and Legends Arceus (no schema change)."""
    GAMES = ["sw", "swisle", "swcrown", "bdsp", "la"]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def test_links(self):
        lot = ",".join("?" * len(self.GAMES))
        self.assertGreater(self.one("SELECT COUNT(*) FROM location_link"), 1900)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE (kind='page' AND game_id IS NOT NULL AND NOT (source_id='serebii' AND game_id IN ('rb','y','gs','c','frlg','hgss') AND url LIKE 'https://www.serebii.net/pokearth/kanto/%/%.shtml')) OR kind NOT IN ('page','interactive')"), 0)
        missing = self.one(f"SELECT COUNT(DISTINCT lg.location_id) FROM location_game lg WHERE lg.game_id IN ({lot}) AND NOT EXISTS "
                           f"(SELECT 1 FROM location_link ll WHERE ll.location_id=lg.location_id)", *self.GAMES)
        self.assertLessEqual(missing, 12)   # the rest are open cases in discrepancy
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='location_link' AND v.row_key='['||ll.id||']' AND v.status IN ('unanimous','majority')) AND NOT (ll.kind='interactive' AND ll.game_id IN ('dp','hgss','bw','b2w2','xy','oras'))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT location_id, source_id FROM location_link WHERE kind='page' AND game_id IS NULL GROUP BY 1, 2 HAVING COUNT(*) > 1)"), 0)

    def test_api(self):
        for g in self.GAMES:
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(m["game_id"], g)
            self.assertEqual(len(m["locations"]), self.one("SELECT COUNT(*) FROM location_game WHERE game_id=?", g))
        mi = json.loads((API / "map" / "index.json").read_text("utf-8"))
        self.assertEqual(len(mi["games"]), 27)


class Phase6dLinks(unittest.TestCase):
    """Phase 6, lot 6d: checked links to the location pages of Scarlet/Violet (and DLC) and Legends Z-A (no schema change)."""
    GAMES = ["sv", "svmask", "svdisk", "za", "zadlc"]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.db.row_factory = sqlite3.Row
        self.one = lambda s, *a: self.db.execute(s, a).fetchone()[0]

    def tearDown(self):
        self.db.close()

    def test_links(self):
        lot = ",".join("?" * len(self.GAMES))
        self.assertGreater(self.one("SELECT COUNT(*) FROM location_link"), 2300)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE (kind='page' AND game_id IS NOT NULL AND NOT (source_id='serebii' AND game_id IN ('rb','y','gs','c','frlg','hgss') AND url LIKE 'https://www.serebii.net/pokearth/kanto/%/%.shtml')) OR kind NOT IN ('page','interactive')"), 0)
        missing = self.one(f"SELECT COUNT(DISTINCT lg.location_id) FROM location_game lg WHERE lg.game_id IN ({lot}) AND NOT EXISTS "
                           f"(SELECT 1 FROM location_link ll WHERE ll.location_id=lg.location_id)", *self.GAMES)
        self.assertLessEqual(missing, 20)   # the rest are open cases in discrepancy
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='location_link' AND v.row_key='['||ll.id||']' AND v.status IN ('unanimous','majority')) AND NOT (ll.kind='interactive' AND ll.game_id IN ('dp','hgss','bw','b2w2','xy','oras'))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT location_id, source_id FROM location_link WHERE kind='page' AND game_id IS NULL GROUP BY 1, 2 HAVING COUNT(*) > 1)"), 0)
        # Pokéarth pages of Legends Z-A are under /pokearth/lumiosecity/; the Kalos (X/Y) Lumiose page is not reused for them
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE source_id='serebii' AND url LIKE '%/pokearth/lumiosecity/%' AND location_id IN (SELECT location_id FROM location_game WHERE game_id IN ('xy','oras'))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE url LIKE '%/pokearth/lumiosecity/' OR url LIKE '%/pokearth/lumiosecity/index.shtml'"), 0)

    def test_api(self):
        for g in self.GAMES:
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(m["game_id"], g)
            self.assertEqual(len(m["locations"]), self.one("SELECT COUNT(*) FROM location_game WHERE game_id=?", g))
        mi = json.loads((API / "map" / "index.json").read_text("utf-8"))
        self.assertEqual(len(mi["games"]), 27)
        self.assertEqual([g["game_id"] for g in mi["games"]][-5:], self.GAMES)


class Phase4dGoDelta(unittest.TestCase):
    """Phase 4, lot 4d: GO delta from the 2026-12-08 GAME_MASTER photo (schema 1.7.0 unchanged)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_rows(self):
        # Pyukumuku: Soak (power 6 / energy 18 PvE, power 6 / energy +8 PvP, from lot 4a) and its new place in the quick moves
        self.assertEqual(self.q("SELECT pve_power, pve_energy, pvp_power, pvp_energy FROM go_move_stats WHERE go_move_id='SOAK_FAST' AND valid_to IS NULL"), [(6, 18, 6, 8)])
        self.assertEqual(self.q("SELECT status, valid_from FROM go_learnset WHERE form_id='771' AND go_move_id='SOAK_FAST'"), [("normal", "2026-12-08")])
        # Mega Slowbro: exclusive move, Mega row re-dated, the old one closed
        self.assertEqual(self.q("SELECT type_id, pve_power, pve_energy, pvp_power FROM go_move_stats WHERE go_move_id='TEMP_EVOLUTION_MEGA_V0080_POKEMON_SLOWBRO'"), [("water", 160, -100, None)])
        self.assertEqual(self.q("SELECT valid_from, valid_to, json_extract(extra,'$.mega_move') FROM go_pokemon WHERE form_id='80-mega' ORDER BY valid_from"),
                         [("2026-11-30", "2026-12-07", None), ("2026-12-08", None, "TEMP_EVOLUTION_MEGA_V0080_POKEMON_SLOWBRO")])
        # Mega Clefable: 160 -> 192 (lot 4d) -> 160 (lot 8e), full history kept
        self.assertEqual(self.q("SELECT valid_from, valid_to, pve_power FROM go_move_stats WHERE go_move_id='TEMP_EVOLUTION_MEGA_V0036_POKEMON_CLEFABLE' ORDER BY valid_from"),
                         [("2026-11-30", "2026-12-07", 160), ("2026-12-08", "2026-12-18", 192), ("2026-12-19", None, 160)])
        # Winter 2026 costumes: date and shiny flag completed in lot 9g, discrepancies closed
        fids = ["114-winter202601", "194-paldeawinter202601", "465-winter202601", "980-winter202601"]
        for f in fids:
            self.assertEqual(self.q("SELECT category FROM form WHERE id=?", f), [("go-costume",)])
            self.assertEqual(self.q("SELECT first_seen, shiny FROM go_costume WHERE form_id=?", f), [("2026-12-22", 1)])
            self.assertEqual(self.q("SELECT COUNT(*) FROM go_release WHERE form_id=?", f), [(2,)])
            self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_costume' AND rule='open' AND row_key=json_array(?)", f), [(0,)])
        self.assertEqual(self.q("SELECT base_atk, base_def, base_sta FROM go_pokemon WHERE form_id='980-winter202601'"), [(127, 151, 277)])
        # every closed row still has its verification, and nothing Alola Circuit leaked in (the Multi-Attack moves came with lot 4e, see Phase4eGoCatchup)
        self.assertEqual(self.q("SELECT COUNT(*) FROM form WHERE slug LIKE '%gotour-2027%' OR id LIKE '%gotour2027%'"), [(0,)])
        self.assertEqual(self.q("SELECT value FROM go_setting WHERE key='gm.delta_date' AND valid_from='2026-12-08'"), [('"2026-12-08"',)])

    def test_api(self):
        p = json.loads((API / "pokemon" / "771" / "go.json").read_text("utf-8"))["forms"]["771"]
        self.assertIn("SOAK_FAST", [m["id"] for m in p["moves"]["fast"]])
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.08.1")


class Phase4eGoCatchup(unittest.TestCase):
    """Phase 4, lot 4e: GO catch-up against the 2026-12-08 GAME_MASTER photo (schema 1.8.0 unchanged): 18 Multi-Attack moves, 13 PvP rebalancings, 41 movepool additions."""

    REBAL = {  # move: (old PvP power, old energy, new power, new energy)
        "BLEAKWIND_STORM": (60, -45, 70, -45), "BRUTAL_SWING": (55, -35, 60, -35), "CROSS_CHOP": (55, -35, 60, -35), "DIG": (70, -50, 70, -45),
        "HEAT_WAVE": (75, -45, 85, -45), "MUD_BOMB": (65, -45, 75, -50), "PSYSTRIKE": (90, -45, 90, -50), "ROCK_SLIDE": (75, -45, 70, -40),
        "ROCK_THROW_FAST": (8, 5, 8, 4), "SANDSEAR_STORM": (60, -45, 70, -45), "SYNCHRONOISE": (80, -50, 65, -35), "TRIPLE_AXEL": (60, -45, 60, -40),
        "WILDBOLT_STORM": (60, -45, 70, -45)}

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_multi_attack(self):
        self.assertEqual(self.q("SELECT COUNT(*), COUNT(DISTINCT move_id), MIN(move_id), MIN(kind), MAX(kind) FROM go_move WHERE id LIKE 'MULTI_ATTACK_%'"), [(18, 1, 718, "charged", "charged")])
        self.assertEqual(self.q("SELECT COUNT(*), COUNT(DISTINCT type_id), MIN(valid_from), MAX(valid_to), MIN(pve_power), MAX(pve_power), MIN(pve_energy), MAX(pve_energy), MIN(pve_duration_ms), "
                                "MIN(pve_damage_window_start_ms), MIN(pve_damage_window_end_ms), MIN(pvp_power), MAX(pvp_power), MIN(pvp_energy), MAX(pvp_energy) "
                                "FROM go_move_stats WHERE go_move_id LIKE 'MULTI_ATTACK_%'"), [(18, 18, "2026-12-08", None, 125, 125, -33, -33, 3000, 1600, 2000, 75, 75, -40, -40)])
        self.assertEqual(self.q("SELECT type_id FROM go_move_stats WHERE go_move_id='MULTI_ATTACK_FAIRY'"), [("fairy",)])
        # ten language names come from the main-series move (718), none are duplicated for GO
        self.assertEqual(self.q("SELECT COUNT(DISTINCT language_id) FROM translation WHERE entity_type='move' AND entity_id='718' AND field='name'"), [(10,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_learnset WHERE go_move_id LIKE 'MULTI_ATTACK_%'"), [(18,)])     # 18 Silvally forms linked in lot 8i from the 2026-12-22 GAME_MASTER
        self.assertEqual(self.q("SELECT COUNT(*) FROM verification WHERE table_name IN ('go_move','go_move_stats') AND status='game-data' AND row_key LIKE '%MULTI_ATTACK_%'"), [(36,)])

    def test_rebalancings(self):
        for m, (op, oe, np_, ne) in self.REBAL.items():
            self.assertEqual(self.q("SELECT valid_from, valid_to, pvp_power, pvp_energy FROM go_move_stats WHERE go_move_id=? ORDER BY valid_from", m),
                             [("2026-11-30", "2026-12-07", op, oe), ("2026-12-08", None, np_, ne)], m)
            # the PvE side is untouched by the rebalancing
            a, b = self.q("SELECT pve_power, pve_energy, pve_duration_ms, type_id FROM go_move_stats WHERE go_move_id=? ORDER BY valid_from", m)
            self.assertEqual(a, b, m)
            self.assertEqual(self.q("SELECT COUNT(*) FROM verification WHERE table_name='go_move_stats' AND status='game-data' AND row_key=json_array(?, '2026-12-08')", m), [(1,)], m)
            self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_move_stats' AND rule='game-data' AND row_key=json_array(?, '2026-12-08')", m), [(1,)], m)
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_move_stats WHERE valid_from='2026-12-08' AND go_move_id NOT LIKE 'MULTI_ATTACK_%' AND go_move_id NOT LIKE 'VN_BM_%'"), [(13 + 2,)])  # + the Mega Slowbro and Clefable rows of lot 4d (Clefable closed in lot 8e; Max moves: lot 4f)
        # one open row per move, and a bump never leaves a hole in the history
        self.assertEqual(self.q("SELECT COUNT(*) FROM (SELECT go_move_id FROM go_move_stats WHERE valid_to IS NULL GROUP BY go_move_id HAVING COUNT(*)<>1)"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_move_stats WHERE valid_to IS NULL"), [(self.q("SELECT COUNT(*) FROM go_move")[0][0],)])
        # nothing else moved: the new pair is the only change of the Mega move of lot 4d
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_move_stats WHERE valid_to='2026-12-07'"), [(13 + 1,)])

    def test_learnset(self):
        self.assertEqual(self.q("SELECT status, COUNT(*) FROM go_learnset WHERE valid_from='2026-12-08' AND form_id NOT IN ('771','114-winter202601','194-paldeawinter202601','465-winter202601','980-winter202601') GROUP BY status"),
                         [("normal", 41)])
        self.assertEqual(self.q("SELECT go_move_id FROM go_learnset WHERE form_id='125' AND valid_from='2026-12-08' ORDER BY 1"), [("CROSS_CHOP",), ("KARATE_CHOP_FAST",), ("WILD_CHARGE",)])
        self.assertEqual(self.q("SELECT go_move_id FROM go_learnset WHERE form_id='836' AND valid_from='2026-12-08' ORDER BY 1"), [("DIG",), ("PSYCHIC_FANGS",), ("VOLT_SWITCH_FAST",)])
        self.assertEqual(self.q("SELECT form_id, go_move_id FROM go_learnset WHERE form_id IN ('75-alola','76-alola') AND valid_from='2026-12-08' ORDER BY 1, 2"),
                         [("75-alola", "EARTH_POWER"), ("75-alola", "ROCK_SLIDE"), ("76-alola", "BRICK_BREAK"), ("76-alola", "ROCK_SLIDE")])
        # no duplicate (form, move), no closed learnset row created, Megas still have no movepool of their own
        self.assertEqual(self.q("SELECT COUNT(*) FROM (SELECT form_id, go_move_id, status FROM go_learnset WHERE valid_to IS NULL GROUP BY 1,2,3 HAVING COUNT(*)>1)"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_learnset WHERE form_id LIKE '%-mega'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_learnset l WHERE valid_from='2026-12-08' AND NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='go_learnset' AND v.status='game-data' AND v.row_key=json_array(l.form_id, l.go_move_id, '2026-12-08'))"), [(0,)])

    def test_api(self):
        a = json.loads((API / "go" / "move" / "MULTI_ATTACK_FIRE.json").read_text("utf-8"))
        self.assertEqual((a["move_id"], a["kind"], a["type"], a["pvp"], a["pve"]["power"]), (718, "charged", "fire", {"energy": -40, "power": 75}, 125))
        self.assertEqual(a["names"]["fr"], "Coup Varia-Type"); self.assertEqual(len(a["names"]), 10)
        r = json.loads((API / "go" / "move" / "ROCK_SLIDE.json").read_text("utf-8"))
        self.assertEqual((r["pvp"]["power"], r["pvp"]["energy"], r["valid_from"]), (70, -40, "2026-12-08"))
        self.assertIn("MULTI_ATTACK_WATER", [m["id"] for m in json.loads((API / "go" / "moves.json").read_text("utf-8"))])
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.10.1")


class Phase4fGoMegaMax(unittest.TestCase):
    """Phase 4, lot 4f: GO Mega levels and Max battles from the 2026-12-08 GAME_MASTER photo (schema 1.9.0, migration 0010)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_counts_and_provenance(self):
        # go_mega_level: 159 rows from lot 4f (1 closed at 2026-12-18 in lot 8e) + 6 rows opened at 2026-12-19 in lot 8e -> 165 total, 164 open
        self.assertEqual(self.q("SELECT COUNT(*), MIN(valid_from), MAX(valid_from), COUNT(valid_to) FROM go_mega_level WHERE valid_from='2026-12-08'"), [(159, "2026-12-08", "2026-12-08", 1)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_mega_level WHERE valid_to IS NULL"), [(165,)])  # + Mega Glalie level 4 (lot 8f)
        self.assertEqual(self.q("SELECT COUNT(*) FROM verification WHERE table_name='go_mega_level' AND status='game-data'"), [(166,)])
        self.assertEqual(self.q("SELECT COUNT(DISTINCT row_key) FROM citation WHERE table_name='go_mega_level' AND agrees=1"), [(166,)])
        n = {"go_max_type_move": 18, "go_max_form_move": 46, "go_max_move_level": 63, "go_max_form": 1434, "go_max_visual": 73}
        for t, c in n.items():
            self.assertEqual(self.q(f"SELECT COUNT(*), MIN(valid_from), MAX(valid_from), COUNT(valid_to) FROM {t}"), [(c, "2026-12-08", "2026-12-08", 0)], t)
            self.assertEqual(self.q("SELECT COUNT(*) FROM verification WHERE table_name=? AND status='game-data'", t), [(c,)], t)
            self.assertEqual(self.q("SELECT COUNT(DISTINCT row_key) FROM citation WHERE table_name=? AND agrees=1", t), [(c,)], t)
        self.assertEqual(self.q("SELECT COUNT(*), COUNT(move_id) FROM go_move WHERE kind='max'"), [(62, 54)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_move_stats s JOIN go_move m ON m.id=s.go_move_id WHERE m.kind='max' AND s.pve_power IS NULL AND s.pvp_power IS NULL AND s.pve_duration_ms=2500"), [(62,)])

    def test_mega_levels(self):
        self.assertEqual(self.q("SELECT level, points_required, cooldown_ms, cooldown_bypass_cost, mega_energy_cost_per_point, same_type_extra_catch_candy, same_type_extra_catch_xp, same_type_extra_catch_xl_chance "
                                "FROM go_mega_level WHERE species_id IS NULL ORDER BY level"),
                         [(0, None, 1209600000, 200, None, 1, None, None), (1, 1, 604800000, 40, None, 1, None, None), (2, 7, 432000000, 20, 80, 1, 50, 0.1), (3, 30, 259200000, 10, 40, 2, 100, 0.25)])
        self.assertEqual(self.q("SELECT level, cooldown_ms, cooldown_bypass_cost, mega_energy_cost_to_unlock, self_cp_boost_additional_level, same_type_extra_catch_candy, json_extract(extra,'$.ftue_expiration_ms') "
                                "FROM go_mega_level WHERE species_id=36 AND level=4 AND valid_from='2026-12-08'"), [(4, 86400000, 5, 5000, 10, 3, 1775001600000)])
        self.assertEqual(self.q("SELECT COUNT(DISTINCT species_id), SUM(level=4) FROM go_mega_level WHERE species_id IS NOT NULL AND valid_to IS NULL"), [(36, 21)])
        self.assertEqual(self.q("SELECT MIN(same_type_attack_boost), MAX(same_type_attack_boost), MIN(different_type_attack_boost), MAX(different_type_attack_boost) FROM go_mega_level"), [(1.3, 1.3, 1.1, 1.1)])
        # every species row belongs to a species with a Mega / Primal form in GO (Kyogre and Groudon: Primal)
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_mega_level l WHERE species_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM go_pokemon p JOIN form f ON f.id=p.form_id "
                                "WHERE f.species_id=l.species_id AND json_extract(p.extra,'$.temp_evolution') IS NOT NULL)"), [(0,)])

    def test_max(self):
        self.assertEqual(self.q("SELECT go_move_id FROM go_max_type_move WHERE type_id='fire'"), [("VN_BM_001",)])
        self.assertEqual(self.q("SELECT move_id, type_id FROM go_move m JOIN go_move_stats s ON s.go_move_id=m.id WHERE m.id IN ('VN_BM_001','VN_BM_019','VN_BM_060','VN_BM_062') ORDER BY m.id"),
                         [(757, "fire"), (20001, "fire"), (781, "steel"), (744, "dragon")])
        self.assertEqual(self.q("SELECT slot, go_move_id FROM go_max_form_move WHERE form_id='888-crowned' ORDER BY slot"), [("a", "VN_BM_060"), ("b", "VN_BM_054"), ("c", "VN_BM_055")])
        self.assertEqual(self.q("SELECT go_move_id FROM go_max_form_move WHERE form_id='6'"), [("VN_BM_019",)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_max_form_move m JOIN go_pokemon p ON p.form_id=m.form_id AND json_extract(p.extra,'$.temp_evolution') IS NOT NULL"), [(0,)])
        self.assertEqual(self.q("SELECT level, max_particles, candy, xl_candy, stardust, xp_reward FROM go_max_move_level WHERE tier_group='1' AND slot='b' ORDER BY level"),
                         [(1, 400, 50, None, None, 4000), (2, 600, 100, None, None, 6000), (3, 800, None, 40, None, 8000)])
        self.assertEqual(self.q("SELECT level, max_particles, candy, xl_candy, stardust FROM go_max_move_level WHERE tier_group='Z' AND slot='a' ORDER BY level"),
                         [(1, None, 1, None, 1), (2, None, 130, None, 50000), (3, None, None, 55, 100000)])
        self.assertEqual(self.q("SELECT tier_group FROM go_max_form WHERE form_id IN ('6','888-crowned','890') ORDER BY form_id"), [("1",), ("Z",), ("8",)])
        self.assertEqual(self.q("SELECT mode FROM go_max_visual WHERE form_id='6' ORDER BY mode"), [("BREAD_DOUGH_MODE",), ("BREAD_MODE",)])
        self.assertEqual(self.q("SELECT json_extract(visual,'$.breadEncounterVisualData.scale') FROM go_max_visual WHERE form_id='6' AND mode='BREAD_MODE'"), [(11.14,)])

    def test_discrepancies(self):
        self.assertEqual(self.q("SELECT column_name, COUNT(*) FROM discrepancy WHERE table_name='go_move' AND rule='open' AND row_key LIKE '[\"VN_BM_%' GROUP BY 1 ORDER BY 1"),
                         [("move_id", 8), ("names", 33)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM translation WHERE entity_type='move' AND entity_id IN (SELECT CAST(move_id AS TEXT) FROM go_move WHERE kind='max' AND move_id < 20000) AND field='name'"),
                         [(10 * 21,)])   # 18 type Max moves, Behemoth Blade, Behemoth Bash, Dynamax Cannon: ten languages each
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_move WHERE kind='max' AND move_id IS NULL AND id BETWEEN 'VN_BM_052' AND 'VN_BM_059'"), [(8,)])

    def test_api(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual((idx["counts"]["go_mega_levels"], idx["counts"]["go_max_moves"], idx["counts"]["go_max_forms"], idx["counts"]["go_moves"]), (165, 62, 1434, 373))
        for k in ("go_mega_levels", "go_max_moves", "go_max_forms"): self.assertIn(k, idx["endpoints"])
        ml = json.loads((API / "go" / "mega-levels.json").read_text("utf-8"))
        self.assertEqual((len(ml["generic"]), len(ml["species"]), ml["species"]["150"]["forms"]), (4, 36, ["150-mega-x", "150-mega-y"]))
        mx = json.loads((API / "go" / "max-moves.json").read_text("utf-8"))
        m1 = next(m for m in mx["moves"] if m["id"] == "VN_BM_001")
        self.assertEqual((m1["names"]["fr"], len(m1["names"]), m1["types"], "power" in m1["pve"]), ("Pyromax", 10, ["fire"], False))
        self.assertEqual(len(mx["open_questions"]), 41)
        self.assertNotIn("VN_BM_001", [m["id"] for m in json.loads((API / "go" / "moves.json").read_text("utf-8"))])
        f = json.loads((API / "pokemon" / "6" / "go.json").read_text("utf-8"))["forms"]
        self.assertEqual((f["6"]["max"]["tier_group"], f["6"]["max"]["moves"]), ("1", {"a": "VN_BM_019"}))
        self.assertNotIn("max", f["6-mega-x"])
        c = json.loads((API / "pokemon" / "36" / "go.json").read_text("utf-8"))["forms"]["36-mega"]
        self.assertEqual([l["level"] for l in c["mega_levels"]], [0, 1, 2, 3, 4])
        self.assertIn("mega", c)      # existing fields unchanged


class Phase6ePilotRb(unittest.TestCase):
    """Phase 6, lot 6e (pilot): Red/Blue town map (pret/pokered) in game_map, positions of the rb locations, Serebii interactive links."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_rows(self):
        self.assertEqual(self.q("SELECT id, game_id, source_id, width_px, height_px, coord_system FROM game_map WHERE game_id='rb'"),
                         [("pokered-rb-kanto-town-map", "rb", "pokered", 160, 144, "game-units")])
        self.assertTrue(self.q("SELECT url FROM game_map WHERE game_id='rb'")[0][0].startswith("https://github.com/pret/pokered/blob/"))
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position WHERE map_id='pokered-rb-kanto-town-map'"), [(42,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM location_game g LEFT JOIN map_position p ON p.location_id=g.location_id WHERE g.game_id='rb' AND p.x IS NULL"), [(0,)])
        P = {r[0]: (r[1], r[2]) for r in self.q("SELECT location_id, x, y FROM map_position WHERE map_id='pokered-rb-kanto-town-map'")}
        self.assertEqual(P["pallet-town"], (2.0, 11.0))       # ExternalMapEntries
        self.assertEqual(P["cerulean-cave"], (9.0, 1.0))      # InternalMapEntries
        self.assertEqual(P["kanto-sea-route-20"], (4.0, 15.0))
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position WHERE map_id='pokered-rb-kanto-town-map' AND (x NOT BETWEEN 0 AND 15 OR y NOT BETWEEN 0 AND 15)"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='map_position' AND rule='game-data' AND row_key LIKE '[\"pokered-rb-%'"), [(7,)])
        self.assertEqual(self.q("SELECT COUNT(*), MIN(game_id), MAX(game_id), MIN(url) FROM location_link WHERE kind='interactive' AND game_id='rb'"),
                         [(38, "rb", "rb", "https://www.serebii.net/pokearth/kanto/1st/")])
        self.assertEqual(self.q("SELECT name FROM source WHERE id='pokered'")[0][0][:12], "pret/pokered")

    def test_api(self):
        m = json.loads((API / "map" / "rb.json").read_text("utf-8"))
        self.assertEqual([x["id"] for x in m["maps"]], ["pokered-rb-kanto-town-map"])
        pal = next(x for x in m["locations"] if x["location_id"] == "pallet-town")
        self.assertEqual(pal["positions"], [{"map_id": "pokered-rb-kanto-town-map", "area_id": "pallet-town", "x": 2.0, "y": 11.0}])
        self.assertIn("interactive", [l["kind"] for l in pal["links"]])
        y = json.loads((API / "map" / "y.json").read_text("utf-8"))   # lot 6e-3: Yellow has its own interactive links (game_id 'y'); rb's stay out
        self.assertEqual([x["id"] for x in y["maps"]], ["pokeyellow-y-kanto-town-map"])
        yl = [l for x in y["locations"] for l in x["links"] if l["kind"] != "page"]
        self.assertEqual(len(yl), 38)
        self.assertEqual({l["game_id"] for l in yl}, {"y"})
        self.assertEqual({u["source_id"] for x in y["locations"] for u in x.get("unresolved", []) if u["source_id"].startswith("serebii-interactive")}, {"serebii-interactive-y"})
        mi = {g["game_id"]: g for g in json.loads((API / "map" / "index.json").read_text("utf-8"))["games"]}
        self.assertEqual((mi["rb"]["maps"], mi["rb"]["positions"]), (1, 42))
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.08.2")


class Phase6e2RegionMaps(unittest.TestCase):
    """Phase 6, lot 6e-2: Yellow, Gold/Silver, Crystal, Ruby/Sapphire, Emerald, FireRed/LeafGreen (pret disassemblies, schema 1.7.0)."""
    EXPECT = {"y": (1, 42, 38), "gs": (2, 82, 75), "c": (2, 82, 76), "rs": (1, 67, 46), "e": (1, 73, 47), "frlg": (4, 72, 65)}   # maps, positions, interactive links

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_counts(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id=?", g), [(nm,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=?", g), [(npos,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive' AND game_id=?", g), [(nl,)], g)
            # every position is on a location of the game, with the sole area of that location, verified as game data
            self.assertEqual(self.q("""SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id
                LEFT JOIN location_game lg ON lg.location_id=p.location_id AND lg.game_id=m.game_id WHERE m.game_id=? AND lg.location_id IS NULL""", g), [(0,)], g)
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE url NOT LIKE 'https://github.com/pret/%/blob/%' AND id NOT LIKE 'pokered-%' AND game_id NOT IN ('dp','hgss','bw','b2w2','xy','oras','sm','za','sv','svmask','svdisk','la','sw','swisle','swcrown')"), [(0,)])   # za: lot 7a ; sv, svmask, svdisk: lot 7b ; la: lot 7c
        self.assertEqual(self.q("SELECT COUNT(*) FROM verification v WHERE v.table_name='game_map' AND v.status<>'game-data' AND v.row_key NOT LIKE '%serebii-%' AND v.row_key NOT LIKE '%projectpokemon-%' AND v.row_key NOT LIKE '%shinystash-%' AND v.row_key NOT LIKE '%pkteraraid-%'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM verification v WHERE v.table_name='map_position' AND v.status<>'game-data' AND v.row_key NOT LIKE '%serebii-%' AND v.row_key NOT LIKE '%projectpokemon-%' AND v.row_key NOT LIKE '%shinystash-%' AND v.row_key NOT LIKE '%pkteraraid-%'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map"), [(24 + 4 + 3 + 5 + 3,)])   # 12 + lot 6e-4 (pt 1, dp 1, hgss 2) + lot 6e-5 (bw 1, b2w2 1) + lot 6e-6 (xy 1, oras 1) + lot 6e-7 (sm 4) + lot 7a (za 4) + lot 7b (sv, svmask, svdisk 1 each) + lot 7c (la 5) + lot 7d (sw, swisle, swcrown 1 each)
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position"), [(460 + 69 + 53 + 82 + 51 + 63 + 39 + 47 + 19 + 89 + 35 + 35 + 42 + 43,)])   # + lot 7a (za 89) + lot 7b (sv 20, svmask 11, svdisk 4) + lot 7c (la 35) + lot 7e (la 43 sub-places) + lot 7d (sw 27+, swisle, swcrown: 44)
        self.assertEqual(self.q("SELECT COUNT(*) FROM source WHERE id IN ('pokeyellow','pokegold','pokecrystal','pokeruby','pokeemerald','pokefirered')"), [(6,)])

    def test_values(self):
        pos = lambda g, l: self.q("SELECT p.x, p.y, p.shape FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=? AND p.location_id=?", g, l)
        self.assertEqual(pos("y", "pallet-town"), [(2.0, 11.0, None)])
        self.assertEqual(pos("gs", "new-bark-town"), [(140.0, 100.0, None)])      # landmark macro arguments (screen pixels)
        self.assertEqual(pos("rs", "petalburg-city"), [(1.0, 9.0, None)])
        self.assertEqual(pos("e", "hoenn-route-106"), [(0.0, 13.0, "[[0,13],[2,13],[2,14],[0,14]]")])
        self.assertEqual(pos("frlg", "kanto-route-1"), [(4.0, 9.0, "[[4,9],[5,9],[5,11],[4,11]]")])
        self.assertEqual(pos("frlg", "mt-moon"), [(9.0, 3.0, None)])           # dungeon layer, JSON has the placeholder (0, 0)
        self.assertEqual(pos("frlg", "one-island"), [(1.0, 8.0, None)])
        self.assertEqual(self.q("SELECT m.id FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id='frlg' AND p.location_id='five-island'"), [("pokefirered-frlg-sevii-45-region-map",)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position WHERE shape IS NOT NULL AND NOT json_valid(shape)"), [(0,)])
        # Serebii disagreements are discrepancies (game data wins)
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='map_position' AND rule='game-data'"), [(7 + 5 + 8 + 7 + 4 + 4 + 5 + 1,)])   # + 1: Platinum / Serebii (lot 6e-4)
        # unrelated games are untouched
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id NOT IN ('rb','y','gs','c','rs','e','frlg','dp','pt','hgss','bw','b2w2','xy','oras','sm','za','sv','svmask','svdisk','la','sw','swisle','swcrown')"), [(0,)])   # za: lot 7a ; sv, svmask, svdisk: lot 7b ; la: lot 7c

    def test_api(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(len(m["maps"]), nm, g)
            self.assertEqual(sum(len(x.get("positions", [])) for x in m["locations"]), npos, g)
            self.assertEqual(sum(1 for x in m["locations"] for l in x["links"] if l["kind"] == "interactive"), nl, g)
            self.assertIn("maps_note", m)
        mi = {x["game_id"]: x for x in json.loads((API / "map" / "index.json").read_text("utf-8"))["games"]}
        self.assertEqual({g: (mi[g]["maps"], mi[g]["positions"]) for g in self.EXPECT}, {g: (v[0], v[1]) for g, v in self.EXPECT.items()})
        self.assertNotIn("maps", json.loads((API / "map" / "usum.json").read_text("utf-8")))
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.08.3")


class Phase6e4Gen4Maps(unittest.TestCase):
    """Phase 6, lot 6e-4: Platinum (game data, pret/pokeplatinum) and Diamond/Pearl, HeartGold/SoulSilver (Serebii-only fallback, single-source)."""
    EXPECT = {"pt": (1, 69, 54), "dp": (1, 53, 53), "hgss": (2, 82, 82)}   # maps, positions, interactive links

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_counts(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id=?", g), [(nm,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=?", g), [(npos,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive' AND game_id=?", g), [(nl,)], g)
            self.assertEqual(self.q("""SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id
                LEFT JOIN location_game lg ON lg.location_id=p.location_id AND lg.game_id=m.game_id WHERE m.game_id=? AND lg.location_id IS NULL""", g), [(0,)], g)
        self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive'"), [(54 + 53 + 82 + 51 + 63 + 39 + 47 + 38 + 38 + 75 + 76 + 46 + 47 + 65,)])

    def test_provenance(self):
        st = lambda g, t: dict(self.q(f"""SELECT v.status, COUNT(*) FROM {t} x JOIN game_map m ON m.id={'x.map_id' if t == 'map_position' else 'x.id'}
            JOIN verification v ON v.table_name='{t}' AND v.row_key={'json_array(x.map_id, x.location_id, x.area_id)' if t == 'map_position' else 'json_array(x.id)'} WHERE m.game_id=? GROUP BY 1""", g))
        self.assertEqual(st("pt", "map_position"), {"game-data": 69})
        self.assertEqual(st("dp", "map_position"), {"single-source": 53})
        self.assertEqual(st("hgss", "map_position"), {"single-source": 82})
        self.assertEqual(st("pt", "game_map"), {"game-data": 1})
        self.assertEqual(st("dp", "game_map"), {"single-source": 1})
        self.assertEqual(st("hgss", "game_map"), {"single-source": 2})
        # game data from the pinned pret commit; fallback maps cite Serebii only and say so
        self.assertEqual(self.q("SELECT source_id, url FROM game_map WHERE game_id='pt'"),
                         [("pokeplatinum", "https://github.com/pret/pokeplatinum/blob/79f40c44924565dc1e88a498db9728f633dabe01/res/town_map/town_map_data.json")])
        self.assertEqual(self.q("SELECT DISTINCT source_id FROM game_map WHERE game_id IN ('dp','hgss')"), [("serebii",)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id IN ('dp','hgss') AND note NOT LIKE 'Repli%single-source%'"), [(0,)])
        self.assertEqual(self.q("SELECT tier FROM source WHERE id='pokeplatinum'"), [(1,)])

    def test_values(self):
        pos = lambda g, l: self.q("SELECT p.x, p.y, p.shape FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=? AND p.location_id=?", g, l)
        self.assertEqual(pos("pt", "twinleaf-town"), [(3.0, 27.0, None)])
        self.assertEqual(pos("pt", "sinnoh-route-201"), [(3.0, 26.0, "[[3,26],[5,26],[5,27],[3,27]]")])
        self.assertEqual(pos("pt", "mt-coronet"), [(12.0, 12.0, None)])        # non contiguous cells: first cell
        self.assertEqual(pos("dp", "twinleaf-town"), [(22.0, 150.0, "[[22,150],[30,150],[30,158],[22,158]]")])
        self.assertEqual(pos("hgss", "azalea-town"), [(71.0, 129.0, "[[71,129],[79,129],[79,137],[71,137]]")])
        self.assertEqual(pos("hgss", "pallet-town"), [(47.0, 103.0, "[[47,103],[56,103],[56,112],[47,112]]")])
        self.assertEqual(pos("dp", "resort-area"), [])                           # Serebii rectangle = Twinleaf Town's, contradicted by Platinum
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position WHERE shape IS NOT NULL AND NOT json_valid(shape)"), [(0,)])

    def test_discrepancies(self):
        self.assertEqual(self.q("SELECT row_key FROM discrepancy WHERE table_name='map_position' AND rule='game-data' AND row_key LIKE '%pokeplatinum%'"),
                         [('["pokeplatinum-pt-sinnoh-town-map","resort-area","resort-area"]',)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-dp\"]'"), [(18,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-pt\"]'"), [(21,)])   # 15 (lot 6e-4) + 6 locations without interactive link nor discrepancy found by the lot 6f audit
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-hgss\"]'"), [(15,)])

    def test_api(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(len(m["maps"]), nm, g)
            self.assertEqual(sum(len(x.get("positions", [])) for x in m["locations"]), npos, g)
            self.assertEqual(sum(1 for x in m["locations"] for l in x["links"] if l["kind"] == "interactive"), nl, g)
            self.assertTrue(all(l.get("game_id", g) == g for x in m["locations"] for l in x["links"]), g)
        mi = {x["game_id"]: x for x in json.loads((API / "map" / "index.json").read_text("utf-8"))["games"]}
        self.assertEqual({g: (mi[g]["maps"], mi[g]["positions"]) for g in self.EXPECT}, {g: (v[0], v[1]) for g, v in self.EXPECT.items()})
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.09.1")


class Phase6e5Gen5Maps(unittest.TestCase):
    """Phase 6, lot 6e-5: Black/White and Black 2/White 2 (Serebii-only fallback, single-source; no readable game data, no second map with coordinates)."""
    EXPECT = {"bw": (1, 51, 51), "b2w2": (1, 63, 63)}   # maps, positions, interactive links

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_counts(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id=?", g), [(nm,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=?", g), [(npos,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive' AND game_id=?", g), [(nl,)], g)
            self.assertEqual(self.q("""SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id
                LEFT JOIN location_game lg ON lg.location_id=p.location_id AND lg.game_id=m.game_id WHERE m.game_id=? AND lg.location_id IS NULL""", g), [(0,)], g)
        self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive'"), [(774,)])

    def test_provenance(self):
        self.assertEqual(self.q("""SELECT m.game_id, v.status, COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id
            JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) WHERE m.game_id IN ('bw','b2w2') GROUP BY 1,2 ORDER BY 1"""),
                         [("b2w2", "single-source", 63), ("bw", "single-source", 51)])
        self.assertEqual(self.q("SELECT DISTINCT source_id, url FROM game_map WHERE game_id IN ('bw','b2w2')"), [("serebii", "https://www.serebii.net/pokearth/unova/")])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id IN ('bw','b2w2') AND note LIKE 'Repli%single-source%'"), [(2,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id='b2w2' AND note LIKE '%diffère de celle de Noir/Blanc%'"), [(1,)])
        self.assertEqual(self.q("""SELECT COUNT(*) FROM location_link ll JOIN verification v ON v.table_name='location_link' AND v.row_key='['||ll.id||']'
            WHERE ll.kind='interactive' AND ll.game_id IN ('bw','b2w2') AND v.status<>'single-source'"""), [(0,)])

    def test_values(self):
        pos = lambda g, l: self.q("SELECT p.x, p.y, p.shape FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=? AND p.location_id=?", g, l)
        self.assertEqual(pos("bw", "accumula-town"), [])    # b2w2-only location in the db
        self.assertEqual(pos("b2w2", "accumula-town"), [(226.0, 132.0, "[[226,132],[238,132],[238,144],[226,144]]")])
        self.assertEqual(pos("bw", "nuvema-town"), [(226.0, 152.0, "[[226,152],[238,152],[238,164],[226,164]]")])
        self.assertEqual(pos("bw", "unova-route-6"), [(44.0, 68.0, "[[44,68],[44,73],[68,89],[69,84]]")])     # diagonal route: polygon
        self.assertEqual(pos("bw", "cold-storage"), [])
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position WHERE shape IS NOT NULL AND NOT json_valid(shape)"), [(0,)])

    def test_discrepancies(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-bw\"]'"), [(2,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-b2w2\"]'"), [(6,)])

    def test_api(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(len(m["maps"]), nm, g)
            self.assertEqual(sum(len(x.get("positions", [])) for x in m["locations"]), npos, g)
            self.assertEqual(sum(1 for x in m["locations"] for l in x["links"] if l["kind"] == "interactive"), nl, g)
        mi = {x["game_id"]: x for x in json.loads((API / "map" / "index.json").read_text("utf-8"))["games"]}
        self.assertEqual({g: (mi[g]["maps"], mi[g]["positions"]) for g in self.EXPECT}, {g: (v[0], v[1]) for g, v in self.EXPECT.items()})
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.09.2")


class Phase6e6Gen6Maps(unittest.TestCase):
    """Phase 6, lot 6e-6: X/Y (Kalos) and Omega Ruby/Alpha Sapphire (Hoenn), Serebii-only fallback, single-source."""
    EXPECT = {"xy": (1, 39, 39), "oras": (1, 47, 47)}   # maps, positions, interactive links

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_counts(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id=?", g), [(nm,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=?", g), [(npos,)], g)
            self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive' AND game_id=?", g), [(nl,)], g)
            self.assertEqual(self.q("""SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id
                LEFT JOIN location_game lg ON lg.location_id=p.location_id AND lg.game_id=m.game_id WHERE m.game_id=? AND lg.location_id IS NULL""", g), [(0,)], g)

    def test_provenance_and_urls(self):
        self.assertEqual(self.q("""SELECT m.game_id, v.status, COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id
            JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) WHERE m.game_id IN ('xy','oras') GROUP BY 1,2 ORDER BY 1"""),
                         [("oras", "single-source", 47), ("xy", "single-source", 39)])
        self.assertEqual(self.q("SELECT game_id, url FROM game_map WHERE game_id IN ('xy','oras') ORDER BY 1"),
                         [("oras", "https://www.serebii.net/pokearth/hoenn/"), ("xy", "https://www.serebii.net/pokearth/kalos/")])
        self.assertEqual(self.q("SELECT DISTINCT game_id, url FROM location_link WHERE kind='interactive' AND game_id IN ('xy','oras') ORDER BY 1"),
                         [("oras", "https://www.serebii.net/pokearth/hoenn/"), ("xy", "https://www.serebii.net/pokearth/kalos/")])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id='oras' AND note LIKE '%pas de carte propre à ORAS%' AND note LIKE '%génération 3%' AND note LIKE '%ne sont pas reprises%'"), [(1,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id IN ('xy','oras') AND note LIKE 'Repli%single-source%'"), [(2,)])

    def test_values(self):
        pos = lambda g, l: self.q("SELECT p.x, p.y, p.shape FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id=? AND p.location_id=?", g, l)
        self.assertEqual(pos("xy", "ambrette-town"), [(65.0, 152.0, "[[65,152],[79,152],[79,166],[65,166]]")])
        self.assertEqual(pos("xy", "azure-bay"), [(84.0, 41.0, "[[88,41],[84,45],[102,58],[105,54]]")])      # diagonal: polygon
        self.assertEqual(pos("xy", "lumiose-city"), [])       # its Serebii page redirects (301): no published page, no link, no position
        self.assertEqual(pos("oras", "dewford-town"), [(38.0, 185.0, "[[38,185],[46,185],[46,193],[38,193]]")])
        self.assertEqual(pos("oras", "mirage-spot-island"), [])   # ORAS-only place, no Serebii area
        # the Emerald game data is a control only, never the source of an ORAS position
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position WHERE map_id='serebii-oras-hoenn-pokearth' AND (x,y) IN (SELECT x,y FROM map_position WHERE map_id='pokeemerald-e-hoenn-region-map')"), [(0,)])

    def test_discrepancies(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key='[\"location\",\"lumiose-city\",\"serebii-interactive-xy\"]'"), [(1,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-xy\"]'"), [(5,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-oras\"]'"), [(33,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='map_position' AND rule='open' AND row_key LIKE '%serebii-oras-hoenn-pokearth%'"), [(3,)])

    def test_api(self):
        for g, (nm, npos, nl) in self.EXPECT.items():
            m = json.loads((API / "map" / f"{g}.json").read_text("utf-8"))
            self.assertEqual(len(m["maps"]), nm, g)
            self.assertEqual(sum(len(x.get("positions", [])) for x in m["locations"]), npos, g)
            self.assertEqual(sum(1 for x in m["locations"] for l in x["links"] if l["kind"] == "interactive"), nl, g)
        mi = {x["game_id"]: x for x in json.loads((API / "map" / "index.json").read_text("utf-8"))["games"]}
        self.assertEqual({g: (mi[g]["maps"], mi[g]["positions"]) for g in self.EXPECT}, {g: (v[0], v[1]) for g, v in self.EXPECT.items()})
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.09.3")


class Phase6e7Gen7Maps(unittest.TestCase):
    """Phase 6, lot 6e-7: Sun/Moon fly-to points (Project Pokémon, single-source, one map per island); no Serebii map (no <area>), nothing for Ultra Sun/Ultra Moon."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_counts_and_provenance(self):
        self.assertEqual(self.q("SELECT id FROM game_map WHERE game_id='sm' ORDER BY 1"),
                         [("projectpokemon-sm-akala-fly",), ("projectpokemon-sm-melemele-fly",), ("projectpokemon-sm-poni-fly",), ("projectpokemon-sm-ulaula-fly",)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id='sm'"), [(19,)])
        self.assertEqual(self.q("SELECT m.id, COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id='sm' GROUP BY 1 ORDER BY 1"),
                         [("projectpokemon-sm-akala-fly", 6), ("projectpokemon-sm-melemele-fly", 6), ("projectpokemon-sm-poni-fly", 3), ("projectpokemon-sm-ulaula-fly", 4)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id='usum'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM location_link WHERE kind='interactive' AND game_id IN ('sm','usum')"), [(0,)])   # Serebii /alola/ has no <area>
        self.assertEqual(self.q("""SELECT DISTINCT v.status FROM map_position p JOIN game_map m ON m.id=p.map_id
            JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) WHERE m.game_id='sm'"""), [("single-source",)])
        self.assertEqual(self.q("SELECT DISTINCT source_id, coord_system, width_px FROM game_map WHERE game_id='sm'"), [("projectpokemon", "game-units", None)])
        self.assertEqual(self.q("SELECT tier FROM source WHERE id='projectpokemon'"), [(3,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM game_map WHERE game_id='sm' AND note LIKE '%single-source%' AND note LIKE '%Serebii%'"), [(4,)])

    def test_values(self):
        pos = lambda l: self.q("SELECT p.x, p.y, p.shape FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id='sm' AND p.location_id=?", l)
        self.assertEqual(pos("konikoni-city"), [(9274.0, 36830.0, None)])
        self.assertEqual(pos("hauoli-city--shopping-district"), [(8531.505, 18201.19, None)])
        self.assertEqual(pos("vast-poni-canyon"), [(24716.6, 14276.3, None)])
        self.assertEqual(pos("alola-route-1"), [])        # three fly-to points: ambiguous, not published
        self.assertEqual(pos("mount-lanakila"), [])       # fly-to point on its own map (119), not on an island map

    def test_discrepancies(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-sm\"]'"), [(72,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%serebii-interactive-usum\"]'"), [(86,)])

    def test_api(self):
        m = json.loads((API / "map" / "sm.json").read_text("utf-8"))
        self.assertEqual(len(m["maps"]), 4)
        self.assertEqual(sum(len(x.get("positions", [])) for x in m["locations"]), 19)
        self.assertEqual(sum(1 for x in m["locations"] for l in x["links"] if l["kind"] == "interactive"), 0)
        u = json.loads((API / "map" / "usum.json").read_text("utf-8"))
        self.assertNotIn("maps", u)
        self.assertEqual(sum(len(x.get("positions", [])) for x in u["locations"]), 0)
        self.assertGreaterEqual(json.loads((API / "index.json").read_text("utf-8"))["data_version"], "2026.12.09.4")


class LocationLinkUnique180(unittest.TestCase):
    """Schema 1.8.0 (migration 0009): game_id in the uniqueness of location_link; NULL and '' are the same « no game »."""

    def _db(self):
        d = sqlite3.connect(":memory:")
        for p in sorted((ROOT / "db" / "migrations").glob("*.sql")):
            d.executescript(p.read_text("utf-8"))
        d.execute("PRAGMA foreign_keys = OFF")
        return d

    def test_unique_index(self):
        d = self._db()
        ins = "INSERT INTO location_link (location_id, source_id, kind, language_id, url, game_id, checked_at) VALUES ('a','serebii','interactive','en','https://x',?, '2026-12-08T00:00:00Z')"
        d.execute(ins, (None,))
        for g in ("y", "rb"):
            d.execute(ins, (g,))          # same link, other games: allowed
        for g in (None, "", "y"):
            with self.assertRaises(sqlite3.IntegrityError):
                d.execute(ins, (g,))      # duplicate of NULL / '' / 'y'
        d.close()

    def test_rows_preserved(self):
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.assertEqual(db.execute("SELECT COUNT(*) FROM location_link WHERE kind='page' AND game_id IS NULL").fetchone()[0], 2445 + 88)   # + lot 7e: 43 Hisui sub-places (41 on two sources, 2 on three)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM (SELECT 1 FROM location_link GROUP BY location_id, source_id, kind, language_id, url, ifnull(game_id,'') HAVING COUNT(*) > 1)").fetchone()[0], 0)
        db.close()


class DiscrepancyStableIds(unittest.TestCase):
    """Lot 6e-3: discrepancy ids stay stable across imports (chosen_value NULL in memory = '' in the CSV)."""

    def test_ids(self):
        db = sqlite3.connect(BUILD / "pokedata.sqlite")
        rows = db.execute("SELECT id, opened_update_id, closed_update_id FROM discrepancy WHERE table_name='availability' AND note LIKE 'breed row%' AND opened_update_id=33").fetchall()
        self.assertEqual(len(rows), 42)
        self.assertEqual({(o, c) for _, o, c in rows}, {(33, 33)})
        db.close()


class Phase5fSeasonsCupsDist(unittest.TestCase):
    """Phase 5, lot 5f: GO Battle League seasons, cups, schedule, rank rules and the Sword/Shield distribution dens (schema 1.10.0, migration 0011)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite"); cls.db.row_factory = None
        cls.db.execute("PRAGMA foreign_keys = ON")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_seasons(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_season"), 32)
        self.assertEqual(self.q("SELECT kind, COUNT(*) FROM go_season GROUP BY kind ORDER BY kind"), [("gap", 1), ("interlude", 1), ("preseason", 1), ("season", 29)])
        self.assertEqual(self.q("SELECT starts_at, ends_at, gm_title FROM go_season WHERE number = 29"), [("2026-12-01T21:00:00Z", "2027-03-02T21:00:00Z", "25")])
        self.assertEqual(self.q("SELECT number FROM go_season WHERE ordinal = 13"), [(11,)])   # Season 11 follows the interlude (ordinal 12)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_season WHERE ends_at >= '2099'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_season s JOIN go_season p ON p.ordinal = s.ordinal - 1 WHERE s.starts_at <> p.ends_at"), 0)

    def test_cups(self):
        self.assertEqual(self.q("SELECT kind, COUNT(*) FROM go_cup GROUP BY kind ORDER BY kind"), [("default", 4), ("safari", 29), ("vs-seeker", 82)])
        self.assertEqual(self.q("SELECT cp_max, team_size, league_type, badge, allow_temp_evos FROM go_cup WHERE id='COMBAT_LEAGUE_DEFAULT_GREAT'"), [(1500, 3, "standard", "great", 1)])
        self.assertEqual(self.one("SELECT cp_max FROM go_cup WHERE id='COMBAT_LEAGUE_VS_SEEKER_GREAT_LITTLE'"), 500)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_cup WHERE parent_id IS NOT NULL AND parent_id NOT IN (SELECT id FROM go_cup)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_cup WHERE types IS NOT NULL"), 30)
        self.assertEqual(self.q("SELECT list, COUNT(*) FROM go_cup_pokemon GROUP BY list ORDER BY list"), [("banlist", 738), ("banned", 2444), ("whitelist", 4553)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_cup_pokemon WHERE cup_id NOT IN (SELECT id FROM go_cup)"), 0)
        self.assertEqual(self.one("PRAGMA foreign_key_check(go_cup_pokemon)") if self.q("PRAGMA foreign_key_check(go_cup_pokemon)") else None, None)

    def test_schedule_and_ranking(self):
        self.assertEqual(self.one("SELECT COUNT(DISTINCT starts_at) FROM go_cup_schedule"), 13)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_cup_schedule"), 33)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_cup_schedule WHERE season_ordinal <> 31 OR season_ordinal IS NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_cup_schedule WHERE cup_id NOT IN (SELECT id FROM go_cup)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_setting WHERE key LIKE 'pvp.ranking.%'"), 23)
        self.assertEqual(json.loads(self.one("SELECT value FROM go_setting WHERE key='pvp.season.rating_adjustment'")), 0.9)

    def test_distribution_dens(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE game_id='sw' AND tier='event' AND kind='max-raid'"), 1286)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_boss WHERE tier='event' AND version_id IS NULL"), 1064)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT json_extract(extra, '$.event_index')) FROM raid_boss WHERE tier='event'"), 68)
        self.assertEqual(self.one("SELECT COUNT(*) FROM raid_tier WHERE game_id='sw' AND tier='event'"), 1)

    def test_provenance_and_api(self):
        for t, n in (("go_season", 32), ("go_cup", 115), ("go_cup_pokemon", 7735), ("go_cup_schedule", 33)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name=?", t), n)
            self.assertEqual(self.one("SELECT COUNT(DISTINCT row_key) FROM citation WHERE table_name=?", t), n)
        s = json.loads((API / "go" / "seasons.json").read_text("utf-8"))
        self.assertEqual(len(s["seasons"]), 32); self.assertEqual(len(s["ranking_rules"]), 23)
        c = json.loads((API / "go" / "cups.json").read_text("utf-8"))
        self.assertEqual(len(c["cups"]), 115)
        self.assertEqual(len(json.loads((API / "go" / "cup-schedule.json").read_text("utf-8"))["weeks"]), 13)
        d = json.loads((API / "raid" / "distribution.json").read_text("utf-8"))
        self.assertEqual(len(d["events"]), 68); self.assertEqual(sum(len(e["bosses"]) for e in d["events"]), 1286)
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["endpoints"]["go_seasons"], idx["endpoints"]["go_index"].replace("index", "seasons"))
        self.assertEqual(json.loads((API / "raid" / "index.json").read_text("utf-8"))["counts"]["den_bosses"], 4926)


class Phase5gChampions(unittest.TestCase):
    """Phase 5, lot 5g: Pokemon Champions 1.3.0, regulation sets M-A to M-D and the M-D roster (battle_format, battle_format_form; no new table)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_formats(self):
        self.assertEqual(self.q("SELECT id, start_date, end_date FROM battle_format WHERE game_id='champions' ORDER BY start_date"),
                         [("champions-reg-m-a", "2026-04-08", "2026-06-17"), ("champions-reg-m-b", "2026-06-17", "2026-09-09"),
                          ("champions-reg-m-c", "2026-09-09", "2026-12-02"), ("champions-reg-m-d", "2026-12-02", "2027-03-03")])
        self.assertEqual(json.loads(self.one("SELECT rules FROM battle_format WHERE id='champions-reg-m-d'")), {"regulation_set": "M-D"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name='battle_format' AND status='majority'"), 4)

    def test_roster(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM battle_format_form WHERE format_id='champions-reg-m-d' AND allowed=1"), 417)
        self.assertEqual(self.q("SELECT status, COUNT(*) FROM verification WHERE table_name='battle_format_form' GROUP BY status ORDER BY status"),
                         [("majority", 350), ("single-source", 67)])
        for f in ("6-mega-x", "26-alola", "380-mega", "485-mega", "978-stretchy-mega", "670-eternal", "711-super"):
            self.assertEqual(self.one("SELECT COUNT(*) FROM battle_format_form WHERE form_id=?", f), 1, f)
        self.assertEqual(self.one("SELECT COUNT(*) FROM battle_format_form WHERE form_id LIKE '869-%'"), 0)   # Alcremie creams: ambiguous labels, skipped
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='battle_format_form' AND rule='open'"), 67)
        self.assertEqual(self.one("PRAGMA foreign_key_check(battle_format_form)") if self.q("PRAGMA foreign_key_check(battle_format_form)") else None, None)

    def test_api(self):
        d = json.loads((API / "battle" / "formats.json").read_text("utf-8"))
        self.assertEqual([f["id"] for f in d["formats"]], ["champions-reg-m-a", "champions-reg-m-b", "champions-reg-m-c", "champions-reg-m-d"])
        self.assertEqual(len(d["formats"][3]["forms"]), 417)
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertTrue(idx["endpoints"]["battle_formats"].endswith("/api/v1/battle/formats.json"))
        self.assertEqual(idx["counts"]["battle_formats"], 4)
        self.assertEqual(json.loads((API / "battle" / "index.json").read_text("utf-8"))["files"]["formats"], "battle/formats.json")


class Phase6fLinks(unittest.TestCase):
    """Lot 6f: links of generations 1 to 5 re-checked with the rules of lots 6c to 6e; Serebii per-game pages of Kanto."""
    GEN = {"rb": "1st", "y": "1st", "gs": "2nd", "c": "2nd", "frlg": "3rd", "hgss": "4th"}
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_pergame_pages(self):
        self.assertEqual(self.q("SELECT game_id, COUNT(*) FROM location_link WHERE kind='page' AND game_id IS NOT NULL GROUP BY 1 ORDER BY 1"),
                         [("c", 39), ("frlg", 73), ("gs", 39), ("hgss", 44), ("rb", 42), ("y", 42)])
        for g, gen in self.GEN.items():
            self.assertEqual(self.one("SELECT COUNT(*) FROM location_link WHERE kind='page' AND game_id=? AND (source_id<>'serebii' OR url NOT LIKE ?)",
                                      g, f"https://www.serebii.net/pokearth/kanto/{gen}/%.shtml"), 0, g)
        # the game places the location, and the generic Serebii page of the location is published too
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE ll.kind='page' AND ll.game_id IS NOT NULL AND NOT EXISTS "
                                  "(SELECT 1 FROM location_game lg WHERE lg.location_id=ll.location_id AND lg.game_id=ll.game_id)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE ll.kind='page' AND ll.game_id IS NOT NULL AND NOT EXISTS "
                                  "(SELECT 1 FROM location_link b WHERE b.location_id=ll.location_id AND b.source_id='serebii' AND b.kind='page' AND b.game_id IS NULL)"), 0)
        self.assertEqual(self.one("PRAGMA foreign_key_check(location_link)") if self.q("PRAGMA foreign_key_check(location_link)") else None, None)
        self.assertEqual(self.one("SELECT url FROM location_link WHERE location_id='mt-moon' AND kind='page' AND game_id='frlg'"),
                         "https://www.serebii.net/pokearth/kanto/3rd/mt.moon.shtml")

    def test_provenance(self):
        # every per-game page has a verification (two sources at least) and citations
        rows = self.q("SELECT v.status, COUNT(*) FROM location_link ll JOIN verification v ON v.table_name='location_link' AND v.row_key='['||ll.id||']' "
                      "WHERE ll.kind='page' AND ll.game_id IS NOT NULL GROUP BY 1")
        self.assertEqual(rows, [("unanimous", 279)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE ll.kind='page' AND ll.game_id IS NOT NULL AND (SELECT COUNT(*) FROM citation c "
                                  "WHERE c.table_name='location_link' AND c.row_key='['||ll.id||']') < 3"), 0)
        # no link without a verification, none left in single-source outside the games already admitted
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll WHERE NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='location_link' AND v.row_key='['||ll.id||']')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_link ll JOIN verification v ON v.table_name='location_link' AND v.row_key='['||ll.id||']' "
                                  "WHERE v.status='single-source' AND (ll.kind<>'interactive' OR ll.game_id NOT IN ('dp','hgss','bw','b2w2','xy','oras','sm','usum','lgpe'))"), 0)

    def test_discrepancies_and_log(self):
        # 15 interactive pairs without link nor discrepancy before the lot: one open discrepancy each (no link guessed)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND note LIKE '%contr_le du lot 6f%'"), 15)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND opened_update_id=(SELECT id FROM update_log WHERE data_version='2026.12.10.5')"), 15)
        # no open discrepancy for a (location, source) pair that has a page link
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy d JOIN location_link ll ON d.table_name='location_link' AND d.rule='open' AND d.row_key = "
                                  "'[\"location\",\"'||ll.location_id||'\",\"'||ll.source_id||'\"]' WHERE ll.kind='page'"), 0)
        n = self.one("SELECT COUNT(*) FROM update_log_item WHERE table_name='location_link' AND action='insert' AND update_id=(SELECT id FROM update_log WHERE data_version='2026.12.10.5')")
        self.assertEqual(n, 279)
        self.assertEqual(self.one("SELECT COUNT(*) FROM update_log_item WHERE table_name='location_link' AND column_name='http' AND action='verify' AND update_id=(SELECT id FROM update_log WHERE data_version='2026.12.10.5')"), 1)

    def test_api(self):
        rb = json.loads((API / "map" / "rb.json").read_text("utf-8"))
        moon = next(x for x in rb["locations"] if x["location_id"] == "mt-moon")
        self.assertIn("https://www.serebii.net/pokearth/kanto/1st/mt.moon.shtml", [l["url"] for l in moon["links"]])


class Phase7aZaMaps(unittest.TestCase):
    """Lot 7a: schema 1.11.0 (migration 0012) and Legends Z-A positions derived from Shiny-Stash-Live-Map, confirmed by Serebii (third-party extractions)."""
    MAPS = ["serebii-za-lumiose-city", "shinystash-za-lysandre-labs", "shinystash-za-sewers", "shinystash-za-sewers-b"]
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_schema(self):
        self.assertIn("z", [r[1] for r in self.q("PRAGMA table_info(map_position)")])
        self.assertTrue({"parent_map_id", "layer_kind", "layer_order", "origin_x", "origin_z", "units_per_px"} <= {r[1] for r in self.q("PRAGMA table_info(game_map)")})
        # older maps keep NULL in the new columns
        self.assertEqual(self.one("SELECT COUNT(*) FROM game_map WHERE game_id NOT IN ('za','sv','svmask','svdisk','la','sw','swisle','swcrown') AND (layer_kind IS NOT NULL OR units_per_px IS NOT NULL OR parent_map_id IS NOT NULL)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id NOT IN ('za','sv','svmask','svdisk','la','sw','swisle','swcrown') AND p.z IS NOT NULL"), 0)

    def test_maps(self):
        rows = self.q("SELECT id, source_id, coord_system, parent_map_id, layer_kind, layer_order FROM game_map WHERE game_id='za' ORDER BY layer_order")
        self.assertEqual([r[0] for r in rows], self.MAPS)
        self.assertEqual([r[4] for r in rows], ["region", "interior", "underground", "underground"])
        self.assertEqual({r[2] for r in rows}, {"game-units"})
        self.assertEqual([r[3] for r in rows], [None] + ["serebii-za-lumiose-city"] * 3)
        self.assertEqual(self.q("SELECT status FROM verification WHERE table_name='game_map' AND row_key=?", '["serebii-za-lumiose-city"]'), [("single-source",)])   # lot 7c: Serebii copies Shiny-Stash
        upp = self.one("SELECT units_per_px FROM game_map WHERE id='serebii-za-lumiose-city'")
        self.assertAlmostEqual(upp, -1 / 3.94, places=3)
        self.assertEqual(self.one("PRAGMA foreign_key_check(game_map)") if self.q("PRAGMA foreign_key_check(game_map)") else None, None)

    def test_positions(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id='za'"), 89)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT location_id) FROM map_position WHERE map_id LIKE '%-za-%'"), 88)
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM map_position p JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) "
                                "WHERE p.map_id LIKE '%-za-%' GROUP BY 1 ORDER BY 1"), [("single-source", 89)])   # lot 7c independence rule: 78 confirmed by Serebii, 11 not
        # every Z-A position is a base-game location, with an altitude; shapes are marked as derived convex hulls
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p WHERE p.map_id LIKE '%-za-%' AND NOT EXISTS (SELECT 1 FROM location_game g WHERE g.location_id=p.location_id AND g.game_id='za')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE '%-za-%' AND (z IS NULL OR x IS NULL OR y IS NULL)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE '%-za-%' AND shape IS NOT NULL AND json_extract(shape, '$.derived')<>'convex-hull'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE '%-za-%' AND json_array_length(shape, '$.ring')>=3"), 80)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE '%-za-%' AND shape IS NULL"), 9)   # zones with too few distinct points for a hull
        # values are rounded to 0.1
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE '%-za-%' AND (abs(x*10-round(x*10))>1e-6 OR abs(z*10-round(z*10))>1e-6)"), 0)
        self.assertEqual(self.q("SELECT map_id FROM map_position WHERE location_id='the-sewers' ORDER BY map_id"), [("shinystash-za-sewers",), ("shinystash-za-sewers-b",)])

    def test_provenance(self):
        self.assertEqual(self.q("SELECT tier FROM source WHERE id='shinystash'"), [(2,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name IN ('game_map','map_position') AND status='game-data' AND row_key LIKE '%-za-%'"), 0)
        # lot 7c independence rule: 78 positions confirmed by Serebii (citation agrees, no discrepancy), 11 not (open discrepancy)
        self.assertEqual(self.one("SELECT COUNT(*) FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='map_position' AND c.row_key LIKE '%serebii-za-%' AND d.source_id='serebii' AND c.agrees=1"), 78)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='map_position' AND rule='open' AND row_key LIKE '%-za-%'"), 11)
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification v WHERE v.table_name='map_position' AND v.row_key LIKE '%-za-%' AND v.status='majority' AND NOT EXISTS "
                                  "(SELECT 1 FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='map_position' AND c.row_key=v.row_key AND d.source_id='serebii' AND c.agrees=1)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM source_document WHERE source_id='shinystash' AND revision='548896d0cc3b5fd531bd970f0708ecda13338492'"), 5)

    def test_api(self):
        m = json.loads((API / "map" / "za.json").read_text("utf-8"))
        self.assertEqual([x["id"] for x in m["maps"]], ["serebii-za-lumiose-city", "shinystash-za-lysandre-labs", "shinystash-za-sewers", "shinystash-za-sewers-b"])
        self.assertEqual(m["maps"][1]["parent_map_id"], "serebii-za-lumiose-city")
        self.assertIn("units_per_px", m["maps"][0])
        ae = next(x for x in m["locations"] if x["location_id"] == "academie-etoile")
        self.assertIn("z", ae["positions"][0])
        idx = json.loads((API / "map" / "index.json").read_text("utf-8"))
        za = next(g for g in idx["games"] if g["game_id"] == "za")
        self.assertEqual((za["maps"], za["positions"]), (4, 89))
        self.assertEqual(json.loads((API / "index.json").read_text("utf-8"))["schema_version"], "1.12.0")
        rb = json.loads((API / "map" / "rb.json").read_text("utf-8"))   # existing fields unchanged
        self.assertNotIn("layer_kind", rb["maps"][0])


class Phase7bSvMaps(unittest.TestCase):
    """Lot 7b: Scarlet/Violet, The Teal Mask and The Indigo Disk positions derived from the Tera raid dens of RaidCrawler, confirmed by Serebii and (Paldea) sv-live-map."""
    MAPS = [("serebii-sv-paldea", "sv", "region", 0), ("serebii-svmask-kitakami", "svmask", "dlc", 1), ("serebii-svdisk-terarium", "svdisk", "dlc", 2)]
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_maps(self):
        self.assertEqual(self.q("SELECT id, game_id, layer_kind, layer_order FROM game_map WHERE game_id IN ('sv','svmask','svdisk') ORDER BY layer_order"), [tuple(m) for m in self.MAPS])
        self.assertEqual(self.one("SELECT COUNT(*) FROM game_map WHERE game_id IN ('sv','svmask','svdisk') AND (parent_map_id IS NOT NULL OR coord_system<>'game-units' OR source_id<>'serebii')"), 0)
        self.assertEqual(self.q("SELECT DISTINCT v.status FROM game_map m JOIN verification v ON v.table_name='game_map' AND v.row_key=json_array(m.id) WHERE m.game_id IN ('sv','svmask','svdisk') ORDER BY m.layer_order"), [("majority",), ("single-source",)])
        self.assertEqual(self.q("SELECT m.id FROM game_map m JOIN verification v ON v.table_name='game_map' AND v.row_key=json_array(m.id) WHERE m.game_id IN ('sv','svmask','svdisk') AND v.status='majority'"), [("serebii-sv-paldea",)])
        self.assertAlmostEqual(self.one("SELECT units_per_px FROM game_map WHERE id='serebii-sv-paldea'"), 5000 / 4096, places=3)
        self.assertAlmostEqual(self.one("SELECT origin_z FROM game_map WHERE id='serebii-sv-paldea'"), -5500, places=0)

    def test_positions(self):
        self.assertEqual(self.q("SELECT m.game_id, COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id IN ('sv','svmask','svdisk') GROUP BY 1 ORDER BY 1"),
                         [("sv", 20), ("svdisk", 4), ("svmask", 11)])
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM map_position p JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) "
                                "WHERE p.map_id IN ('serebii-sv-paldea','serebii-svmask-kitakami','serebii-svdisk-terarium') GROUP BY 1 ORDER BY 1"), [("majority", 20), ("single-source", 15)])   # lot 7c: only Paldea has two extractions
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) "
                                  "WHERE p.map_id IN ('serebii-svmask-kitakami','serebii-svdisk-terarium') AND v.status<>'single-source'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id IN ('sv','svmask','svdisk') AND (p.z IS NULL OR json_extract(p.shape, '$.derived')<>'convex-hull')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id IN ('sv','svmask','svdisk') AND NOT EXISTS "
                                  "(SELECT 1 FROM location_game g WHERE g.location_id=p.location_id AND g.game_id=m.game_id)"), 0)
        self.assertEqual(self.q("SELECT location_id FROM map_position WHERE map_id='serebii-svdisk-terarium' ORDER BY 1"), [("canyon-biome",), ("coastal-biome",), ("polar-biome",), ("savanna-biome",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id='serebii-sv-paldea' AND location_id IN ('mesagoza','area-zero','cabo-poco')"), 0)   # no den, no guess

    def test_provenance(self):
        self.assertEqual(self.q("SELECT id, tier FROM source WHERE id IN ('raidcrawler','svlivemap') ORDER BY 1"), [("raidcrawler", 2), ("svlivemap", 2)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name IN ('game_map','map_position') AND status='game-data' AND row_key LIKE '%serebii-sv%'"), 0)
        self.assertEqual(self.q("SELECT d.source_id, COUNT(*) FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='map_position' AND c.row_key LIKE '%serebii-sv-paldea%' GROUP BY 1 ORDER BY 1"),
                         [("raidcrawler", 40), ("serebii", 20), ("svlivemap", 20)])
        self.assertEqual(self.q("SELECT rule, COUNT(*) FROM discrepancy WHERE table_name='map_position' AND row_key LIKE '%serebii-sv%' GROUP BY 1"), [("majority", 3)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM source_document WHERE source_id='raidcrawler' AND revision='6beb6601e95fcd220807eb2bb9b0698dc20d2226'"), 4)   # three den files and Areas.cs

    def test_api(self):
        m = json.loads((API / "map" / "sv.json").read_text("utf-8"))
        self.assertEqual([x["id"] for x in m["maps"]], ["serebii-sv-paldea"])
        self.assertEqual(m["maps"][0]["layer_kind"], "region")
        loc = next(x for x in m["locations"] if x["location_id"] == "asado-desert")
        self.assertIn("z", loc["positions"][0])
        idx = json.loads((API / "map" / "index.json").read_text("utf-8"))
        got = {g["game_id"]: (g["maps"], g["positions"]) for g in idx["games"] if g["game_id"] in ("sv", "svmask", "svdisk")}
        self.assertEqual(got, {"sv": (1, 20), "svmask": (1, 11), "svdisk": (1, 4)})


class Phase7cLaMaps(unittest.TestCase):
    """Lot 7c (35 positions) + lot 7e (43 sub-places, 78 in all): Legends: Arceus positions derived from JS-Finder spawners and the places that contain them; Serebii copies the same extraction (single-source)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_maps(self):
        self.assertEqual([r[0] for r in self.q("SELECT id FROM game_map WHERE game_id='la' ORDER BY layer_order")],
                         ["serebii-la-obsidian-fieldlands", "serebii-la-crimson-mirelands", "serebii-la-cobalt-coastlands", "serebii-la-coronet-highlands", "serebii-la-alabaster-icelands"])
        self.assertEqual(self.one("SELECT COUNT(*) FROM game_map WHERE game_id='la' AND (layer_kind<>'region' OR parent_map_id IS NOT NULL OR abs(units_per_px-0.5)>0.001 OR abs(origin_x)>0.1 OR abs(origin_z)>0.1)"), 0)
        self.assertEqual(self.q("SELECT DISTINCT v.status FROM game_map m JOIN verification v ON v.table_name='game_map' AND v.row_key=json_array(m.id) WHERE m.game_id='la'"), [("single-source",)])

    def test_positions(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE 'serebii-la-%'"), 78)
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM map_position p JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) "
                                "WHERE p.map_id LIKE 'serebii-la-%' GROUP BY 1"), [("single-source", 78)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE 'serebii-la-%' AND (z IS NULL OR (shape IS NOT NULL AND json_extract(shape, '$.derived')<>'convex-hull'))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p WHERE p.map_id LIKE 'serebii-la-%' AND NOT EXISTS (SELECT 1 FROM location_game g WHERE g.location_id=p.location_id AND g.game_id='la')"), 0)
        self.assertEqual(self.q("SELECT map_id FROM map_position WHERE location_id IN ('horseshoe-plains','obsidian-fieldlands','hisui-lake-verity') ORDER BY location_id"),
                         [("serebii-la-obsidian-fieldlands",)] * 3)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE 'serebii-la-%' AND location_id IN ('jubilife-village','acuity-cavern','valor-cavern','verity-cavern')"), 0)   # no spawner names them: no guess

    def test_provenance(self):
        self.assertEqual(self.q("SELECT tier FROM source WHERE id='jsfinder'"), [(2,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name IN ('game_map','map_position') AND status IN ('game-data','majority') AND row_key LIKE '%serebii-la-%'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='map_position' AND c.row_key LIKE '%serebii-la-%' AND d.source_id='serebii' AND c.agrees=1"), 78)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name IN ('game_map','map_position') AND row_key LIKE '%serebii-la-%'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM source_document WHERE source_id='jsfinder' AND revision='cc805e43aad370fb15993ed4ec385db4d86f1d27'"), 5)

    def test_api(self):
        m = json.loads((API / "map" / "la.json").read_text("utf-8"))
        self.assertEqual(len(m["maps"]), 5)
        loc = next(x for x in m["locations"] if x["location_id"] == "horseshoe-plains")
        self.assertIn("z", loc["positions"][0])
        idx = json.loads((API / "map" / "index.json").read_text("utf-8"))
        la = next(g for g in idx["games"] if g["game_id"] == "la")
        self.assertEqual((la["maps"], la["positions"]), (5, 78))


class Phase7dSwshMaps(unittest.TestCase):
    """Lot 7d: Sword/Shield Max Raid den positions (pixels of the tools' images) from RaidFinder and pkTeraRaid, which hold the same values: single-source."""
    MAPS = ["pkteraraid-sw-wild-area", "pkteraraid-swisle-isle-of-armor", "pkteraraid-swcrown-crown-tundra"]
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_maps(self):
        self.assertEqual(self.q("SELECT id, game_id, coord_system, width_px, height_px, layer_kind, origin_x, units_per_px FROM game_map WHERE id LIKE 'pkteraraid-%' ORDER BY layer_order"),
                         [(self.MAPS[0], "sw", "pixel-top-left", 458, 1064, "region", None, None), (self.MAPS[1], "swisle", "pixel-top-left", 1183, 1183, "dlc", None, None),
                          (self.MAPS[2], "swcrown", "pixel-top-left", 1920, 2060, "dlc", None, None)])
        self.assertEqual(self.q("SELECT DISTINCT v.status FROM game_map m JOIN verification v ON v.table_name='game_map' AND v.row_key=json_array(m.id) WHERE m.id LIKE 'pkteraraid-%'"), [("single-source",)])

    def test_positions(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE 'pkteraraid-%'"), 42)   # frigid-sea and three-point-pass skipped: dens outside the image
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM map_position p JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id, p.location_id, p.area_id) WHERE p.map_id LIKE 'pkteraraid-%' GROUP BY 1"), [("single-source", 42)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id LIKE 'pkteraraid-%' AND (z IS NOT NULL OR (shape IS NOT NULL AND json_extract(shape, '$.derived')<>'convex-hull'))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.id LIKE 'pkteraraid-%' AND (p.x<0 OR p.y<0 OR p.x>m.width_px OR p.y>m.height_px)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.id LIKE 'pkteraraid-%' AND NOT EXISTS (SELECT 1 FROM location_game g WHERE g.location_id=p.location_id AND g.game_id=m.game_id)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position WHERE map_id=? AND location_id IN ('rolling-fields','stony-wilderness','dappled-grove')", self.MAPS[0]), 3)

    def test_provenance(self):
        self.assertEqual(self.q("SELECT id, tier FROM source WHERE id IN ('raidfinder','pkteraraid') ORDER BY 1"), [("pkteraraid", 2), ("raidfinder", 2)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name IN ('game_map','map_position') AND status IN ('game-data','majority') AND row_key LIKE '%pkteraraid-%'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name IN ('game_map','map_position') AND row_key LIKE '%pkteraraid-%'"), 0)
        # the Crown Tundra has one source, the other two maps cite both (same values)
        self.assertEqual(self.q("SELECT d.source_id, COUNT(*) FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='game_map' AND c.row_key LIKE '%pkteraraid-%' GROUP BY 1 ORDER BY 1"), [("pkteraraid", 3), ("raidfinder", 2)])

    def test_api(self):
        m = json.loads((API / "map" / "swcrown.json").read_text("utf-8"))
        self.assertEqual([x["id"] for x in m["maps"]], [self.MAPS[2]])
        self.assertEqual(m["maps"][0]["coord_system"], "pixel-top-left")
        idx = json.loads((API / "map" / "index.json").read_text("utf-8"))
        got = {g["game_id"]: g["maps"] for g in idx["games"] if g["game_id"] in ("sw", "swisle", "swcrown")}
        self.assertEqual(got, {"sw": 1, "swisle": 1, "swcrown": 1})


class Phase7eLaSubPlaces(unittest.TestCase):
    """Lot 7e: the 43 Legends: Arceus sub-places skipped in lot 7c: game-text names, links, positions from the places JS-Finder names."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        cls.rep = json.loads((ROOT / "reports" / "phase7e-details.json").read_text("utf-8"))
        cls.ids = [a["id"] for a in cls.rep["added"]]
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def inl(self): return ",".join("?" * len(self.ids))

    def test_locations(self):
        self.assertEqual(len(self.ids), 43)
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM location WHERE id IN ({self.inl()}) AND region_id='hisui'", *self.ids), 43)
        self.assertEqual(self.q("SELECT id FROM location WHERE region_id='hisui' AND pokeapi_id IS NULL AND id IN (%s)" % self.inl(), *self.ids), [("crevasse-passage",)])   # the only one PokeAPI does not have
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM location_game WHERE game_id='la' AND location_id IN ({self.inl()})", *self.ids), 43)
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM location_area WHERE location_id IN ({self.inl()}) AND id=location_id", *self.ids), 43)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_game WHERE game_id='la'"), 92)
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM location_game WHERE game_id<>'la' AND location_id IN ({self.inl()})", *self.ids), 0)
        # ids: PokeAPI's identifiers (all 43 places exist there as Hisui locations without encounters)
        self.assertEqual(sorted(i for i in self.ids if i.startswith("hisui-")), ["hisui-lake-acuity", "hisui-lake-valor", "hisui-solaceon-ruins"])   # PokeAPI identifiers
        self.assertIn("the-heartwood", self.ids); self.assertIn("sandgem-flats", self.ids)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location WHERE id IN ('lake-valor','lake-acuity','solaceon-ruins')"), 3)   # the Sinnoh places stay

    def test_names(self):
        self.assertEqual(self.q(f"SELECT game_id IS NULL, COUNT(*) FROM translation WHERE entity_type='location' AND field='name' AND entity_id IN ({self.inl()}) GROUP BY 1 ORDER BY 1", *self.ids),
                         [(0, 387), (1, 387)])   # 43 places x 9 languages of `la`
        self.assertEqual(self.q(f"SELECT v.status, COUNT(*) FROM translation t JOIN verification v ON v.table_name='translation' AND v.row_key=json_array(t.entity_type,t.entity_id,t.field,t.language_id,t.game_id,t.version_id) "
                                f"WHERE t.entity_id IN ({self.inl()}) GROUP BY 1", *self.ids), [("game-data", 774)])
        self.assertEqual(self.q("SELECT language_id, text FROM translation WHERE entity_id='hisui-lake-valor' AND game_id='la' AND language_id IN ('en','fr') ORDER BY 1"), [("en", "Lake Valor"), ("fr", "Lac Courage")])
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_id='the-heartwood' AND game_id='la' AND language_id='en'"), "The Heartwood")
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM verification WHERE table_name IN ('location','location_area','location_game') AND status<>'game-data' AND row_key IN (SELECT json_array(id) FROM location WHERE id IN ({self.inl()}))", *self.ids), 0)

    def test_links(self):
        self.assertEqual(self.q(f"SELECT source_id, COUNT(*) FROM location_link WHERE location_id IN ({self.inl()}) GROUP BY 1 ORDER BY 1", *self.ids), [("bulbapedia", 43), ("pokepedia", 2), ("serebii", 43)])
        self.assertEqual(self.q(f"SELECT v.status, COUNT(DISTINCT l.location_id) FROM location_link l JOIN verification v ON v.table_name='location_link' AND v.row_key=json_array(l.id) WHERE l.location_id IN ({self.inl()}) GROUP BY 1 ORDER BY 1", *self.ids),
                         [("majority", 41), ("unanimous", 2)])
        self.assertEqual(self.one("SELECT url FROM location_link WHERE location_id='hisui-lake-acuity' AND source_id='pokepedia'"), "https://www.pokepedia.fr/Lac_Savoir")
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM location_link WHERE location_id IN ({self.inl()}) AND (kind<>'page' OR game_id IS NOT NULL)", *self.ids), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='location_link' AND rule='open' AND row_key LIKE '%\"pokepedia\"%' AND note LIKE '%page de la zone%'"), 40)

    def test_positions(self):
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM map_position WHERE map_id LIKE 'serebii-la-%' AND location_id IN ({self.inl()})", *self.ids), 43)
        self.assertEqual(self.q(f"SELECT v.status, COUNT(*) FROM map_position p JOIN verification v ON v.table_name='map_position' AND v.row_key=json_array(p.map_id,p.location_id,p.area_id) WHERE p.location_id IN ({self.inl()}) GROUP BY 1", *self.ids),
                         [("single-source", 43)])
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM map_position WHERE location_id IN ({self.inl()}) AND (z IS NULL OR shape IS NULL)", *self.ids) <= 43, True)
        # parent area: the sub-place's centre is on the same Hisui map as its area
        for a in self.rep["added"]:
            self.assertEqual(self.q("SELECT map_id FROM map_position WHERE location_id=?", a["id"]), [("serebii-la-" + a["parent_area"],)], a["id"])
        self.assertEqual(self.one("SELECT COUNT(*) FROM map_position p JOIN game_map m ON m.id=p.map_id WHERE m.game_id='la'"), 78)
        self.assertEqual(self.rep["counts"]["locations_added"], 43)
        self.assertEqual(sorted(self.rep["unplaced_check"]), sorted(["acuity-cavern", "diamond-settlement", "grandtree-arena", "hisui-snowpoint-temple", "hisui-turnback-cave", "hisui-wayward-cave", "icepeak-arena",
                                                                     "jubilife-village", "lava-dome-sanctum", "seaside-hollow", "sludge-mound", "temple-of-sinnoh", "valor-cavern", "verity-cavern"]))


class Phase7fMinior(unittest.TestCase):
    """Lot 7f: GO release of the Minior core forms (Green, Yellow, Red, Blue); the GAME_MASTER forms were already published."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_rows(self):
        self.assertEqual(self.q("SELECT form_id, variant, released_on, is_regional, region_note, release_status FROM go_release WHERE form_id LIKE '774-%' ORDER BY form_id"),
                         [("774-blue", "normal", "2026-12-11", 1, "Southern Hemisphere", "released"), ("774-green", "normal", "2026-10-19", 0, None, "released"),
                          ("774-red", "normal", "2026-12-11", 1, "Northern Hemisphere", "released"), ("774-yellow", "normal", "2026-11-14", 0, None, "released")])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_release WHERE form_id IN ('774-orange','774-indigo','774-violet') OR form_id LIKE '774-%-meteor'"), [(0,)])   # not released: no row

    def test_provenance(self):
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM go_release r JOIN verification v ON v.table_name='go_release' AND v.row_key=json_array(r.form_id, r.variant) WHERE r.form_id LIKE '774-%' GROUP BY 1"), [("unanimous", 4)])
        self.assertEqual(self.q("SELECT d.source_id, COUNT(*) FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='go_release' AND c.row_key IN ('[\"774-red\",\"normal\"]','[\"774-blue\",\"normal\"]','[\"774-green\",\"normal\"]','[\"774-yellow\",\"normal\"]') AND c.agrees=1 GROUP BY 1 ORDER BY 1"),
                         [("bulbapedia", 4), ("pogowiki", 4), ("serebii", 4)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_release' AND row_key LIKE '[\"774-%' AND row_key NOT LIKE '[\"774\",%'"), [(0,)])

    def test_game_master_forms_unchanged(self):
        # the 14 forms of lot 4 carry the same stats and types: cores 218/131/155, meteors 116/194/155, Rock/Flying
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_pokemon WHERE form_id LIKE '774%' AND type1_id='rock' AND type2_id='flying' AND base_sta=155 AND ((base_atk=218 AND base_def=131) OR (base_atk=116 AND base_def=194))"), [(14,)])



class Phase8aObtainable(unittest.TestCase):
    """Lot 8a: an event Pokémon passes 'evolve' on to its evolution (Dusk Form Lycanroc, Ultra Sun / Ultra Moon) and the API says, per game,
    whether a form can be obtained (schema 1.12.0, migration 0013, view v_form_game_obtainable)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def form(self, fid): return json.loads((API / "form" / f"{fid}.json").read_text("utf-8"))

    def test_rule_rows(self):
        self.assertEqual(self.q("SELECT version_id, status, detail, in_regional_dex FROM availability WHERE form_id='745-dusk' AND version_id LIKE 'ultra-%' ORDER BY 1"),
                         [("ultra-moon", "evolve", None, 1), ("ultra-sun", "evolve", None, 1)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability"), [(55304,)])        # 54519 + 2 (lot 8a) + 788 - 1 (lot 8b) - 1 (lot 8d: Remoraid, Crystal) ; lot 8o: -142
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE form_id='745-dusk' AND version_id IN ('sun', 'moon')"), [(0,)])   # not obtainable in Sun / Moon
        # the Own Tempo Rockruff of the event: event-only after lot 8a; lot 8b adds 'breed' (breeding from the event parent)
        self.assertEqual(self.q("SELECT DISTINCT status FROM availability WHERE form_id='744-own-tempo' AND version_id LIKE 'ultra-%' ORDER BY 1"), [("breed",), ("event",)])
        # breeding rule unchanged by lot 8a; lot 8b adds 788 'breed' rows (8064 -> 8852)
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed'"), [(8733,)])   # lot 8m: -4 (666-fancy / 666-poke-ball in X / Y) ; lot 8o: -114
        # forms already obtainable keep their rows: Ivysaur has no 'evolve' in Black from the Bulbasaur event (transfer rows stay)
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE form_id='2' AND version_id='black' AND status='transfer'"), [(1,)])
        # HOME: Dusk Form Lycanroc can now also come from Ultra Sun / Ultra Moon
        self.assertEqual(self.q("SELECT detail FROM availability WHERE form_id='745-dusk' AND version_id='sword' AND status='transfer'"),
                         [("home:usum,swisle,swcrown,sv,svmask,svdisk",)])

    def test_provenance(self):
        rk = '["745-dusk","ultra-sun","evolve"]'
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM verification v WHERE v.table_name='availability' AND v.row_key IN (?, ?) GROUP BY 1", rk, rk.replace("sun", "moon")),
                         [("manual", 2)])
        self.assertEqual(self.q("SELECT d.source_id, c.agrees FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='availability' AND c.row_key=? ORDER BY 1", rk),
                         [("bulbapedia", 1), ("pkhex", 1), ("pkhex", 1), ("pokepedia", 1), ("serebii", 1)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='availability' AND row_key LIKE '[\"745-dusk\",\"ultra-%'"), [(0,)])

    def test_view(self):
        v = lambda f, g: self.q("SELECT obtainable FROM v_form_game_obtainable WHERE form_id=? AND game_id=?", f, g)
        self.assertEqual(v("745-dusk", "usum"), [(1,)])
        self.assertEqual(v("745-dusk", "sm"), [])                  # no form_game row for Dusk Form in Sun / Moon
        self.assertEqual([v("801-original", "sm"), v("801-original", "usum")], [[(0,)], [(0,)]])
        self.assertEqual([v("670-eternal", g) for g in ("xy", "oras", "sm", "usum")], [[(0,)]] * 4)
        self.assertEqual(v("1", "frlgsw"), [(None,)])               # availability does not cover Fire Red / Leaf Green + Sword/Shield
        self.assertEqual(v("1", "rb"), [(1,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM v_form_game_obtainable"), self.q("SELECT COUNT(*) FROM form_game"))
        self.assertEqual(self.q("SELECT obtainable, COUNT(*) FROM v_form_game_obtainable GROUP BY 1 ORDER BY 1"), [(None, 414), (0, 119), (1, 16964)])   # lot 8o: 664-poke-ball / 665-poke-ball unobtainable in sv, svmask, svdisk, za, zadlc
        # the 92 present-but-not-obtainable lines include no form of a game without availability
        self.assertEqual(self.q("SELECT COUNT(*) FROM v_form_game_obtainable WHERE obtainable IS NULL AND game_id<>'frlgsw'"), [(0,)])

    def test_api(self):
        f = self.form("745-dusk")
        self.assertIs(f["games"]["usum"]["obtainable"], True)
        self.assertNotIn("sm", f["games"])
        for g in ("sm", "usum"): self.assertIs(self.form("801-original")["games"][g]["obtainable"], False)
        e = self.form("670-eternal")["games"]
        self.assertEqual([e[g]["obtainable"] for g in ("xy", "oras", "sm", "usum")], [False] * 4)
        self.assertNotIn("obtainable", self.form("1")["games"]["frlgsw"])
        self.assertTrue(self.form("1")["games"]["rb"]["obtainable"])
        # existing fields unchanged
        for k in ("types", "stats", "height_dm", "weight_hg", "catch_rate"): self.assertIn(k, f["games"]["usum"])
        sp = json.loads((API / "pokemon" / "745.json").read_text("utf-8"))
        self.assertEqual(next(x for x in sp["forms"] if x["id"] == "745-dusk")["games"]["usum"]["obtainable"], True)

    def test_api_matches_view(self):
        view = {(f, g): o for f, g, o in self.q("SELECT form_id, game_id, obtainable FROM v_form_game_obtainable")}
        seen = 0
        for p in (API / "form").glob("*.json"):
            o = json.loads(p.read_text("utf-8"))
            for g, e in o["games"].items():
                exp = view[(o["id"], g)]
                self.assertEqual(e.get("obtainable"), None if exp is None else bool(exp), (o["id"], g))
                seen += 1
        self.assertEqual(seen, 17497)


class Phase8bBreedEvent(unittest.TestCase):
    """Lot 8b: breeding from an event parent (option A, without cascade). An event member of a family gives 'breed' to the first
    stage of the family in the same version; +788 'breed' rows (8064 -> 8852)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def st(self, f, v): return [r[0] for r in self.q("SELECT status FROM availability WHERE form_id=? AND version_id=? ORDER BY 1", f, v)]

    def test_key_cases(self):
        for v in ("ultra-sun", "ultra-moon"):
            self.assertEqual(self.st("744-own-tempo", v), ["breed", "event"])
        self.assertEqual(self.st("489", "diamond"), ["breed", "event"])
        self.assertEqual(self.st("489", "pearl"), ["breed"])          # was 'unobtainable' (accepted: option A)
        for v in ("omega-ruby", "alpha-sapphire"): self.assertIn("breed", self.st("710-super", v))
        for v in ("black", "white"): self.assertIn("breed", self.st("422-east", v))
        for v in ("scarlet", "violet"): self.assertIn("breed", self.st("570-hisui", v))
        self.assertIn("breed", self.st("172", "black"))              # babies keep the convention

    def test_exclusions(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed' AND form_id LIKE '25-%cap%'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed' AND form_id IN ('658-battle-bond', '658-ash')"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed' AND form_id='490'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed' AND form_id IN ('157-hisui', '503-hisui', '724-hisui')"), [(0,)])
        self.assertEqual(self.q("SELECT form_id, version_id FROM availability WHERE status='breed' AND form_id IN ('666-fancy', '666-poke-ball') ORDER BY 1, 2"),
                         [])   # existing rows kept by lot 8b; removed by lot 8m (event-only patterns in X / Y)
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='availability' AND rule='open' AND row_key LIKE '[\"666-%' AND row_key LIKE '%\"breed\"]'"), [(0,)])   # 8561-8564 closed by lot 8m
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability a JOIN version v ON v.id=a.version_id WHERE a.status='breed' AND v.game_id IN ('rb', 'y', 'lgpe', 'la', 'za', 'zadlc')"), [(0,)])

    def test_totals_and_provenance(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed'"), [(8733,)])   # lot 8m: -4 (666-fancy / 666-poke-ball in X / Y) ; lot 8o: -114
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability"), [(55304,)])   # lot 8o: -142
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM verification v WHERE v.table_name='availability' AND v.row_key LIKE '[\"744-own-tempo\",\"ultra-%\",\"breed\"]' GROUP BY 1"),
                         [("single-source", 2)])
        self.assertEqual(self.q("SELECT d.source_id, d.revision FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='availability' AND c.row_key=? AND d.source_id='bulbapedia'", '["744-own-tempo","ultra-sun","breed"]'),
                         [("bulbapedia", "4672556")])
        self.assertEqual(self.q("SELECT v.status, COUNT(*) FROM verification v WHERE v.table_name='availability' AND v.update_id=(SELECT id FROM update_log WHERE data_version='2026.12.16.1') GROUP BY 1 ORDER BY 1"),
                         [("manual", 786), ("single-source", 2)])
        # the GO document of Rockruff (same revision, other content) is unchanged
        self.assertEqual(self.q("SELECT content_sha256 FROM source_document WHERE id=2554"), [("d6c460365476bc69866c8bc54b014e0f963e8ce63ecba8a14e24b030182d32cc",)])

    def test_obtainable_unchanged(self):
        self.assertEqual(self.q("SELECT obtainable, COUNT(*) FROM v_form_game_obtainable GROUP BY 1 ORDER BY 1"), [(None, 414), (0, 119), (1, 16964)])   # lot 8o: 664-poke-ball / 665-poke-ball unobtainable in sv, svmask, svdisk, za, zadlc
        self.assertEqual(self.q("SELECT version_id, status FROM availability WHERE form_id='745-dusk' AND version_id LIKE 'ultra-%' ORDER BY 1"),
                         [("ultra-moon", "evolve"), ("ultra-sun", "evolve")])


class Phase8cGen2Evolutions(unittest.TestCase):
    """Lot 8c: Gen 2 (gs, c) evolution conditions simplified by PKHeX evos_g2 are restored from pret/pokecrystal and
    pret/pokegold evos_attacks.asm: 34 rows changed (17 evolutions x 2 games), none added or removed."""
    IDS = [18, 21, 25, 34, 35, 39, 59, 60, 61, 62, 102, 103, 104, 216, 329, 478, 572]
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def m(self, eid, g):
        return self.q("SELECT trigger, min_level, held_item_id, time_of_day, conditions FROM evolution_method WHERE evolution_id=? AND game_id=? AND variant=1", eid, g)

    def test_friendship(self):
        for eid in (59, 60, 61, 62, 216, 18):
            for g in ("gs", "c"):
                self.assertEqual(self.m(eid, g), [("level-up", None, None, None, '{"high_friendship":true}')], (eid, g))

    def test_friendship_time_of_day(self):
        for g in ("gs", "c"):
            self.assertEqual(self.m(34, g), [("level-up", None, None, "day", '{"high_friendship":true}')], g)
            self.assertEqual(self.m(35, g), [("level-up", None, None, "night", '{"high_friendship":true}')], g)

    def test_trade_held_item(self):
        for eid, item in ((329, 198), (478, 198), (572, 210), (25, 210), (21, 212), (39, 229)):
            for g in ("gs", "c"):
                self.assertEqual(self.m(eid, g), [("trade", None, item, None, None)], (eid, g))
        # plain trades (no held item) are unchanged
        for eid in (r[0] for r in self.q("SELECT id FROM evolution WHERE from_form_id IN ('64','67','75','93') AND to_form_id IN ('65','68','76','94')")):
            for g in ("gs", "c"):
                self.assertEqual(self.m(eid, g), [("trade", None, None, None, None)], (eid, g))

    def test_tyrogue_stats(self):
        for g in ("gs", "c"):
            self.assertEqual(self.m(102, g), [("level-up", 20, None, None, '{"relative_stats":"atk>def"}')], g)
            self.assertEqual(self.m(103, g), [("level-up", 20, None, None, '{"relative_stats":"atk<def"}')], g)
            self.assertEqual(self.m(104, g), [("level-up", 20, None, None, '{"relative_stats":"atk=def"}')], g)

    def test_same_as_later_games_and_totals(self):
        cols = "trigger, min_level, item_id, held_item_id, known_move_id, known_move_type_id, location_id, time_of_day, gender, min_friendship, min_affection, conditions"
        for eid in self.IDS:
            ref = self.q(f"SELECT {cols} FROM evolution_method WHERE evolution_id=? AND game_id='hgss'", eid)
            for g in ("gs", "c"):
                self.assertEqual(self.q(f"SELECT {cols} FROM evolution_method WHERE evolution_id=? AND game_id=?", eid, g), ref, (eid, g))
        self.assertEqual(self.q("SELECT COUNT(*) FROM evolution_method"), [(8432,)])   # 8108 avant le lot 8r, 8432 depuis (+324)
        self.assertEqual(self.q("SELECT COUNT(*) FROM evolution"), [(651,)])   # 597 avant le lot 8r, 651 depuis (+54)

    def test_provenance(self):
        keys = [f'[{e},"{g}",1]' for e in self.IDS for g in ("gs", "c")]
        ph = ",".join("?" * len(keys))
        self.assertEqual(self.q(f"SELECT d.source_id, c.agrees, COUNT(*) FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='evolution_method' AND c.row_key IN ({ph}) GROUP BY 1, 2 ORDER BY 1, 2", *keys),
                         [("pkhex", 0, 34), ("pokecrystal", 1, 34), ("pokegold", 1, 34)])
        self.assertEqual(self.q(f"SELECT status, COUNT(*) FROM verification WHERE table_name='evolution_method' AND row_key IN ({ph}) GROUP BY 1", *keys), [("game-data", 34)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='evolution_method' AND rule='game-data' AND closed_update_id IS NOT NULL AND note LIKE 'lot 8c:%'"), [(34,)])
        self.assertEqual(self.q("SELECT source_id, revision FROM source_document WHERE id IN (8030, 8031) ORDER BY id"),
                         [("pokecrystal", "96e5274b540c3b7f82be6622c18b6c419ea81f72"), ("pokegold", "5141f8d2348550609e7a9d181fb4c82007254805")])

    def test_api(self):
        chain = json.loads((API / "pokemon" / "172.json").read_text("utf-8"))["evolution_chain"]
        c = json.loads((API / "evolution" / f"{chain}.json").read_text("utf-8"))
        e = next(x for x in c["evolutions"] if x["id"] == 59)
        for g in ("gs", "c"):
            self.assertEqual(e["methods"][g][0].get("conditions"), {"high_friendship": True}, g)
        chain = json.loads((API / "pokemon" / "133.json").read_text("utf-8"))["evolution_chain"]
        c = json.loads((API / "evolution" / f"{chain}.json").read_text("utf-8"))
        for eid, tod in ((34, "day"), (35, "night")):
            e = next(x for x in c["evolutions"] if x["id"] == eid)
            for g in ("gs", "c"):
                m = e["methods"][g][0]
                self.assertEqual((m.get("time_of_day"), m.get("conditions")), (tod, {"high_friendship": True}), (eid, g))


class Phase8dEncountersFix(unittest.TestCase):
    """Lot 8d: Remoraid is not wild in Crystal (pret/pokecrystal: Route 44 is FISHGROUP_POND), fixed encounters of generations 1-2
    left unplaced are placed (PokeAPI place), Tentacool and Surskit surf in the Johto Safari Zone of HGSS (pret/pokeheartgold)."""
    G1 = ("red", "blue", "green-japan", "red-japan", "yellow")
    G2 = ("gold", "silver", "crystal")

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def enc(self, f, v):
        return self.q("SELECT area_id, method_id, min_level, max_level FROM encounter WHERE form_id=? AND version_id=? ORDER BY 1, 2", f, v)
    def st(self, f, v):
        return self.q("SELECT status, detail FROM availability WHERE form_id=? AND version_id=? ORDER BY 1", f, v)

    def test_remoraid_crystal(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE form_id='223' AND version_id='crystal'"), [(0,)])
        self.assertEqual(self.st("223", "crystal"), [("trade-version-exclusive", "from:gs")])
        self.assertEqual(self.st("224", "crystal"), [("trade-version-exclusive", "from:gs")])
        for v in ("gold", "silver"):   # Gold / Silver unchanged
            self.assertEqual(sorted(self.enc("223", v)), [("johto-route-44", "good-rod", 20, 20), ("johto-route-44", "old-rod", 10, 10), ("johto-route-44", "super-rod", 40, 40)])
            self.assertIn(("wild", None), self.st("223", v))
        # Route 44 in Crystal keeps Magikarp and Poliwag
        self.assertEqual(self.q("SELECT DISTINCT form_id FROM encounter WHERE area_id='johto-route-44' AND version_id='crystal' AND method_id LIKE '%rod' ORDER BY 1"), [("129",), ("60",)])
        for m in ("old-rod", "good-rod", "super-rod"):
            self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='encounter' AND row_key=? AND note LIKE 'lot 8d:%'", f'["johto-route-44","crystal","{m}"]'), [(1,)])
        self.assertEqual(self.q("SELECT d.source_id FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='encounter' AND c.row_key='[\"johto-route-44\",\"crystal\",\"old-rod\"]' ORDER BY 1"),
                         [("pkhex",), ("pokeapi",), ("pokecrystal",), ("pokecrystal",)])
        loc = json.loads((API / "pokemon" / "223" / "locations.json").read_text("utf-8"))["forms"]["223"]["crystal"]
        self.assertEqual(loc["encounters"], [])
        self.assertEqual([a["status"] for a in loc["availability"]], ["trade-version-exclusive"])

    def test_gen1_fixed(self):
        want = {"143": [("kanto-route-12", "static", 30, 30), ("kanto-route-16", "static", 30, 30)], "144": [("seafoam-islands", "static", 50, 50)],
                "145": [("kanto-power-plant", "static", 50, 50)], "146": [("kanto-victory-road-2", "static", 50, 50)], "150": [("cerulean-cave", "static", 70, 70)]}
        for f, rows in want.items():
            for v in self.G1:
                self.assertEqual(sorted(self.enc(f, v)), rows, (f, v))
                self.assertIn(("wild", None), self.st(f, v))
        for v in self.G1:
            self.assertEqual(sorted(r for r in self.enc("101", v) if r[1] == "static"), [("kanto-power-plant", "static", 43, 43)] if v == "yellow" else [], v)
            # Voltorb disguised as an item in the Power Plant is not added (it has wild rows)
            self.assertEqual([r for r in self.enc("100", v) if r[1] == "static"], [], v)
        locs = {l["id"]: l for l in json.loads((API / "location" / "rb.json").read_text("utf-8"))["locations"]}
        self.assertIn("143", [e["form_id"] for e in locs["kanto-route-12"]["encounters"]["red"] if e["method"] == "static"])

    def test_gen2_rocket_hq(self):
        for f, lvl in (("100", 23), ("101", 23), ("109", 21), ("74", 21)):
            for v in self.G2:
                self.assertIn(("team-rocket-hq", "static", lvl, lvl), self.enc(f, v), (f, v))
                self.assertNotIn("mahogany-town", [r[0] for r in self.enc(f, v)])
        self.assertEqual(self.q("SELECT game_id FROM location_game WHERE location_id='team-rocket-hq' ORDER BY 1"), [("c",), ("gs",), ("hgss",)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE area_id='team-rocket-hq' AND version_id IN ('gold','silver','crystal')"), [(12,)])

    def test_hgss_safari_surf(self):
        for v in ("heartgold", "soulsilver"):
            rows = self.q("SELECT form_id, min_level, max_level FROM encounter WHERE area_id='johto-safari-zone' AND version_id=? AND method_id='surf' AND form_id IN ('72','283') ORDER BY 1", v)
            self.assertEqual(rows, [("283", 25, 25), ("72", 23, 25)], v)
            self.assertEqual(self.q("SELECT d.source_id, c.agrees FROM citation c JOIN source_document d ON d.id=c.document_id WHERE c.table_name='encounter' AND c.row_key=? AND d.source_id='pokeheartgold'", f'["johto-safari-zone","{v}","surf"]'),
                             [("pokeheartgold", 1)])
            self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='encounter' AND row_key=? AND note LIKE 'lot 8d:%'", f'["johto-safari-zone","{v}","surf"]'), [(1,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM source WHERE id='pokeheartgold'"), [(1,)])

    def test_totals_and_untouched(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter"), [(73415,)])          # 68105 - 3 + 31 + 12 + 4 ; lot 8m: -4 ; lot 8o: -64
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability"), [(55304,)])   # lot 8o: -142
        self.assertEqual(self.q("SELECT obtainable, COUNT(*) FROM v_form_game_obtainable GROUP BY 1 ORDER BY 1"), [(None, 414), (0, 119), (1, 16964)])   # lot 8o: 664-poke-ball / 665-poke-ball unobtainable in sv, svmask, svdisk, za, zadlc
        # documented choice untouched: in Gold / Silver / Crystal the encounters of Unown stay on form 201
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE form_id LIKE '201-%' AND version_id IN ('gold','silver','crystal')"), [(0,)])
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.17.3'"), [("2026.12.17.3", "1.12.0")])

class Phase8eGoDelta(unittest.TestCase):
    """Phase 8, lot 8e: GO delta from the 2026-12-19 GAME_MASTER photo (commit 2e812455a415, uploadTime 1797673003063), schema 1.12.0 unchanged."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_mega_froslass(self):
        self.assertEqual(self.q("SELECT valid_from, valid_to, template_id, base_atk, base_def, base_sta, type1_id, type2_id, "
                                "json_extract(extra,'$.mega_energy_cost'), json_extract(extra,'$.mega_energy_cost_subsequent'), "
                                "json_extract(extra,'$.mega_move'), json_extract(extra,'$.temp_evolution') "
                                "FROM go_pokemon WHERE form_id='478-mega'"),
                         [("2026-12-19", None, "V0478_POKEMON_FROSLASS_NORMAL", 289, 194, 172, "ice", "ghost",
                           300, 60, "TEMP_EVOLUTION_MEGA_V0478_POKEMON_FROSLASS", "TEMP_EVOLUTION_MEGA")])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_learnset WHERE form_id='478-mega'"), [(0,)])
        self.assertEqual(self.q("SELECT move_id, kind FROM go_move WHERE id='TEMP_EVOLUTION_MEGA_V0478_POKEMON_FROSLASS'"), [(311, "charged")])
        self.assertEqual(self.q("SELECT valid_from, valid_to, type_id, pve_power, pve_energy, pve_duration_ms, pve_damage_window_start_ms, pve_damage_window_end_ms, pvp_power, pvp_energy "
                                "FROM go_move_stats WHERE go_move_id='TEMP_EVOLUTION_MEGA_V0478_POKEMON_FROSLASS'"),
                         [("2026-12-19", None, "ice", 125, -100, 1500, 1250, 1500, None, None)])
        self.assertEqual(self.q("SELECT level, cooldown_bypass_cost, mega_energy_cost_per_point, mega_energy_cost_to_unlock, self_cp_boost_additional_level "
                                "FROM go_mega_level WHERE species_id=478 ORDER BY level"),
                         [(0, 300, None, None, None), (1, 60, None, None, None), (2, 30, 160, None, None), (3, 15, 80, None, None), (4, 5, None, 5000, 2)])

    def test_charcadet_cd_moves(self):
        self.assertEqual(self.q("SELECT id, move_id, kind FROM go_move WHERE id IN ('ARMOR_CANNON', 'BITTER_BLADE') ORDER BY id"),
                         [("ARMOR_CANNON", 890, "charged"), ("BITTER_BLADE", 891, "charged")])
        self.assertEqual(self.q("SELECT go_move_id, valid_from, type_id, pve_power, pve_energy, pve_duration_ms, pve_damage_window_start_ms, pve_damage_window_end_ms, pvp_power, pvp_energy, pvp_buffs "
                                "FROM go_move_stats WHERE go_move_id IN ('ARMOR_CANNON', 'BITTER_BLADE') ORDER BY go_move_id"),
                         [("ARMOR_CANNON", "2026-12-19", "fire", 160, -100, 1500, 1500, 1500, 90, -40, '{"attackerDefenseStatStageChange":-2,"buffActivationChance":1.0}'),
                          ("BITTER_BLADE", "2026-12-19", "fire", 75, -33, 2000, 1800, 2400, 60, -40, '{"attackerDefenseStatStageChange":1,"buffActivationChance":1.0}')])
        # Armarouge / Ceruledge learnsets not yet in the GM
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_learnset WHERE go_move_id IN ('ARMOR_CANNON', 'BITTER_BLADE')"), [(0,)])

    def test_mega_clefable_fixes(self):
        self.assertEqual(self.q("SELECT valid_from, valid_to, pve_power FROM go_move_stats WHERE go_move_id='TEMP_EVOLUTION_MEGA_V0036_POKEMON_CLEFABLE' ORDER BY valid_from"),
                         [("2026-11-30", "2026-12-07", 160), ("2026-12-08", "2026-12-18", 192), ("2026-12-19", None, 160)])
        self.assertEqual(self.q("SELECT valid_from, valid_to, self_cp_boost_additional_level FROM go_mega_level WHERE template_id='MEGA_EVOLUTION_LEVEL_4_V0036_POKEMON_CLEFABLE' ORDER BY valid_from"),
                         [("2026-12-08", "2026-12-18", 10), ("2026-12-19", None, 2)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_move_stats' AND rule='game-data' AND row_key=?", '["TEMP_EVOLUTION_MEGA_V0036_POKEMON_CLEFABLE","2026-12-19"]'), [(1,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_mega_level' AND rule='game-data' AND row_key=?", '["MEGA_EVOLUTION_LEVEL_4_V0036_POKEMON_CLEFABLE","2026-12-19"]'), [(1,)])

    def test_exclusions_and_settings(self):
        # Nothing from Alola Circuit added at 2026-12-19
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_pokemon WHERE valid_from='2026-12-19' AND template_id LIKE '%SILVALLY%'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_move_stats WHERE valid_from='2026-12-19' AND go_move_id LIKE 'MULTI_ATTACK_%'"), [(0,)])
        self.assertEqual(self.q("SELECT value FROM go_setting WHERE key='gm.delta_date' AND valid_from='2026-12-19'"), [('"2026-12-19"',)])
        self.assertEqual(self.q("SELECT value FROM go_setting WHERE key='gm.delta_upload_ms' AND valid_from='2026-12-19'"), [('1797673003063',)])
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE id=54"), [("2026.12.21.1", "1.12.0")])

    def test_api(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        self.assertEqual((idx["counts"]["go_mega_levels"], idx["counts"]["go_moves"]), (165, 373))  # 164 / 372 after lot 8e, + Mega Glalie (lot 8f)
        f = json.loads((API / "pokemon" / "478" / "go.json").read_text("utf-8"))["forms"]["478-mega"]
        self.assertEqual((f["stats"]["atk"], f["stats"]["def"], f["stats"]["sta"]), (289, 194, 172))
        self.assertEqual(f["mega"]["mega_move"], "TEMP_EVOLUTION_MEGA_V0478_POKEMON_FROSLASS")
        self.assertEqual([l["level"] for l in f["mega_levels"]], [0, 1, 2, 3, 4])
        ac = json.loads((API / "go" / "move" / "ARMOR_CANNON.json").read_text("utf-8"))
        bb = json.loads((API / "go" / "move" / "BITTER_BLADE.json").read_text("utf-8"))
        self.assertEqual((ac["names"]["fr"], ac["pve"]["power"], ac["pvp"]["power"], ac["pvp"]["energy"]), ("Canon Blindé", 160, 90, -40))
        self.assertEqual((bb["names"]["fr"], bb["pve"]["power"], bb["pvp"]["power"], bb["pvp"]["energy"]), ("Lame en Peine", 75, 60, -40))
        ml = json.loads((API / "go" / "mega-levels.json").read_text("utf-8"))
        self.assertIn("478", ml["species"])
        self.assertEqual(ml["species"]["478"]["forms"], ["478-mega"])
        c4 = next(l for l in ml["species"]["36"]["levels"] if l["level"] == 4)
        self.assertEqual(c4["self_cp_boost_additional_level"], 2)


class Phase8fGoDelta(unittest.TestCase):
    """Phase 8, lot 8f: GO delta from the 2026-12-22 GAME_MASTER photo (commit dee4cb6c27fe, uploadTime 1797938546673), schema 1.12.0 unchanged."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_mega_glalie(self):
        mid = "TEMP_EVOLUTION_MEGA_V0362_POKEMON_GLALIE"
        self.assertEqual(self.q("SELECT valid_from, valid_to, base_atk, base_def, base_sta, json_extract(extra,'$.mega_move'), json_extract(extra,'$.mega_energy_cost') "
                                "FROM go_pokemon WHERE form_id='362-mega' ORDER BY valid_from"),
                         [("2026-11-30", "2026-12-21", 252, 168, 190, None, 200), ("2026-12-22", None, 252, 168, 190, mid, 200)])
        self.assertEqual(self.q("SELECT move_id, kind FROM go_move WHERE id=?", mid), [(58, "charged")])
        self.assertEqual(self.q("SELECT valid_from, valid_to, type_id, pve_power, pve_energy, pve_duration_ms, pve_damage_window_start_ms, pve_damage_window_end_ms, pvp_power, pvp_energy "
                                "FROM go_move_stats WHERE go_move_id=?", mid),
                         [("2026-12-22", None, "ice", 170, -100, 3500, 1500, 3000, None, None)])
        self.assertEqual(self.q("SELECT template_id, valid_from, level, points_required, cooldown_ms, cooldown_bypass_cost, mega_energy_cost_to_unlock, self_cp_boost_additional_level "
                                "FROM go_mega_level WHERE species_id=362"),
                         [("MEGA_EVOLUTION_LEVEL_4_V0362_POKEMON_GLALIE", "2026-12-22", 4, 30, 86400000, 10, 5000, 4)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM verification WHERE status='game-data' AND row_key IN (?, ?)", json.dumps([mid, "2026-12-22"], separators=(",", ":")), '["362-mega","2026-12-22"]'), [(2,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_pokemon' AND rule='game-data' AND row_key='[\"362-mega\",\"2026-12-22\"]'"), [(1,)])

    def test_exclusions_and_settings(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_learnset WHERE valid_from='2026-12-22' AND form_id NOT LIKE '773%'"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_pokemon WHERE valid_from='2026-12-22' AND form_id<>'362-mega'"), [(0,)])
        self.assertEqual(self.q("SELECT value FROM go_setting WHERE key='gm.delta_date' AND valid_to IS NULL"), [('"2026-12-22"',)])
        self.assertEqual(self.q("SELECT value FROM go_setting WHERE key='gm.delta_upload_ms' AND valid_to IS NULL"), [('1797938546673',)])
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.22.1'"), [("2026.12.22.1", "1.12.0")])

    def test_api(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        f = json.loads((API / "pokemon" / "362" / "go.json").read_text("utf-8"))["forms"]["362-mega"]
        self.assertEqual(f["mega"]["mega_move"], "TEMP_EVOLUTION_MEGA_V0362_POKEMON_GLALIE")
        self.assertEqual([l["level"] for l in f["mega_levels"]], [4])
        mv = json.loads((API / "go" / "move" / "TEMP_EVOLUTION_MEGA_V0362_POKEMON_GLALIE.json").read_text("utf-8"))
        self.assertEqual((mv["pve"]["power"], mv["pve"]["energy"]), (170, -100))


class Phase8gGoFixes(unittest.TestCase):
    """Phase 8, lot 8g: GO shiny parser fixes (35 false shinies removed incl. Hoopa 720), Gimmighoul 999->999-roaming, 10 signature moves in go_learnset (elite); schema 1.12.0 unchanged."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()

    def tearDown(self):
        self.db.close()

    def test_shiny_parsers_fixed(self):
        removed = [
            "718", "720", "721", "764", "774", "778", "789", "790", "802", "803", "807",
            "824", "829", "835", "837", "843", "845", "846", "852", "874", "885", "890",
            "891", "893", "905", "917", "931", "932", "940", "942", "946", "950", "969",
            "978", "1012",
        ]
        # Lot 9g : Charbi chromatique effectivement sorti le 2026-12-22
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='837' AND variant='shiny'"), [("2026-12-22", "released")])
        removed.remove("837")
        ph = ",".join("?" * len(removed))
        self.assertEqual(self.q(f"SELECT form_id FROM go_release WHERE variant='shiny' AND form_id IN ({ph})", *removed), [])
        # Hoopa normal release untouched, shiny absent
        self.assertEqual(self.q("SELECT variant, release_status FROM go_release WHERE form_id='720' ORDER BY variant"), [("normal", "released")])
        # Galarian birds (uses {{#if:Data/Shiny}} on Fandom) still shiny via yearly pages + other wikis
        self.assertEqual(self.q("SELECT release_status FROM go_release WHERE form_id='144-galar' AND variant='shiny'"), [("released",)])
        # Exclusions untouched: Mimikyu Busted; shadow-shiny expanded to 356 in lot 8s
        self.assertEqual(self.q("SELECT release_status FROM go_release WHERE form_id='778-busted' AND variant='normal'"), [("released",)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_release WHERE variant='shadow-shiny'"), [(356,)])

    def test_gimmighoul_roaming(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_release WHERE form_id='999'"), [(0,)])
        self.assertEqual(self.q("SELECT variant, released_on, release_status FROM go_release WHERE form_id='999-roaming' ORDER BY variant"),
                         [("normal", "2023-02-27", "released"), ("shiny", "2025-07-01", "released")])

    def test_signature_moves_elite(self):
        gm_pairs = [
            ("384", "DRAGON_ASCENT"),
            ("646-black", "FREEZE_SHOCK"),
            ("646-white", "ICE_BURN"),
            ("647-resolute", "SECRET_SWORD"),
            ("800-dusk", "SUNSTEEL_STRIKE"),
            ("800-dawn", "MOONGEIST_BEAM"),
            ("888-crowned", "BEHEMOTH_BLADE"),
            ("889-crowned", "BEHEMOTH_BASH"),
        ]
        wiki_pairs = [
            ("483-origin", "ROAR_OF_TIME"),
            ("484-origin", "SPACIAL_REND"),
        ]
        for fid, mid in gm_pairs:
            self.assertEqual(self.q("SELECT status, valid_to FROM go_learnset WHERE form_id=? AND go_move_id=?", fid, mid), [("elite", None)])
            rk = json.dumps([fid, mid, "2026-11-30"], separators=(",", ":"))
            self.assertEqual(self.q("SELECT status FROM verification WHERE table_name='go_learnset' AND row_key=?", rk), [("game-data",)])
        for fid, mid in wiki_pairs:
            self.assertEqual(self.q("SELECT status, valid_to FROM go_learnset WHERE form_id=? AND go_move_id=?", fid, mid), [("elite", None)])
            rk = json.dumps([fid, mid, "2026-11-30"], separators=(",", ":"))
            self.assertEqual(self.q("SELECT status FROM verification WHERE table_name='go_learnset' AND row_key=?", rk), [("majority",)])
            self.assertEqual(self.q("SELECT COUNT(*) FROM citation WHERE table_name='go_learnset' AND row_key=? AND agrees=1", rk), [(2,)])

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.23.1'"), [("2026.12.23.1", "1.12.0")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        h = json.loads((API / "pokemon" / "720" / "go.json").read_text("utf-8"))["forms"]["720"]
        self.assertEqual([r["variant"] for r in h["releases"]], ["normal"])
        g = json.loads((API / "pokemon" / "999" / "go.json").read_text("utf-8"))["forms"]
        self.assertNotIn("999", g)
        self.assertEqual([(r["variant"], r["released_on"]) for r in g["999-roaming"]["releases"]],
                         [("normal", "2023-02-27"), ("shiny", "2025-07-01")])
        r384 = json.loads((API / "pokemon" / "384" / "go.json").read_text("utf-8"))["forms"]["384"]
        self.assertIn({"id": "DRAGON_ASCENT", "status": "elite"}, r384["moves"]["charged"])
        d483 = json.loads((API / "pokemon" / "483" / "go.json").read_text("utf-8"))["forms"]["483-origin"]
        self.assertIn({"id": "ROAR_OF_TIME", "status": "elite", "verification": "majority"}, d483["moves"]["charged"])


class Phase8hOrasTutors(unittest.TestCase):
    """Phase 8, lot 8h: removal of 3 ghost ORAS tutor moves (214, 355, 399) confirmed 3/3 by wikis + PokeAPI."""

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        cls.q = lambda self, s, *a: cls.db.execute(s, a).fetchall()
        cls.one = lambda self, s, *a: cls.db.execute(s, a).fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_ghost_tutors_removed_and_machines_preserved(self):
        # None of the 3 ghost tutor moves remain as ORAS tutor
        self.assertEqual(self.one("SELECT COUNT(*) FROM learnset WHERE game_id='oras' AND method_id='tutor' AND move_id IN (214, 355, 399)"), 0)
        # Their TM (machine) rows in ORAS remain intact
        self.assertEqual(self.q("SELECT move_id, COUNT(*) FROM learnset WHERE game_id='oras' AND method_id='machine' AND move_id IN (214, 355, 399) GROUP BY move_id ORDER BY move_id"),
                         [(214, 844), (355, 124), (399, 174)])
        # Snore (173) remains a real ORAS tutor on 843 forms
        self.assertEqual(self.one("SELECT COUNT(*) FROM learnset WHERE game_id='oras' AND method_id='tutor' AND move_id=173"), 843)
        # Total learnset count: 645 613 - 1 108 = 644 505, puis +38 au lot 8u (tuteurs PNJ dédiés) = 644 543
        self.assertEqual(self.one("SELECT COUNT(*) FROM learnset"), 644543)

    def test_provenance_and_discrepancies(self):
        # All 843 affected ORAS tutor sets are verified by majority with PKHeX dissenting and PokeAPI + 3 wikis agreeing
        self.assertEqual(self.one("""SELECT COUNT(*) FROM verification WHERE table_name='learnset' AND status='majority' AND row_key LIKE '%,"oras","tutor"]'"""), 843)
        self.assertEqual(self.one("""SELECT COUNT(*) FROM discrepancy WHERE table_name='learnset' AND rule='majority' AND row_key LIKE '%,"oras","tutor"]'"""), 843)
        # No PokeAPI dissent left on ORAS tutor for the 3 ghost moves
        pk_diffs = self.q("""SELECT alternatives FROM discrepancy WHERE table_name='learnset' AND row_key LIKE '%,"oras","tutor"]' AND alternatives LIKE '%"pokeapi"%'""")
        # lot 8u : les 4 écarts PokeAPI « extra » (548 sur Keldeo, 547 sur Meloetta en ORAS) sont résolus, PokeAPI concorde désormais
        self.assertEqual(len(pk_diffs), 0)
        for (alt,) in pk_diffs:
            for item in json.loads(alt):
                if item.get("source") == "pokeapi":
                    for mv in (214, 355, 399):
                        self.assertNotIn([mv, 0], item.get("missing", []))
                        self.assertNotIn([mv, 0], item.get("extra", []))
        # Witness set 149 (Dragonite): PKHeX agrees=0, PokeAPI + Bulbapedia + Poképédia + Serebii agrees=1
        rk = '["149","oras","tutor"]'
        cits = self.q("""SELECT sd.source_id, c.agrees FROM citation c JOIN source_document sd ON sd.id=c.document_id
                         WHERE c.table_name='learnset' AND c.row_key=? ORDER BY sd.source_id""", rk)
        self.assertEqual(cits, [("bulbapedia", 1), ("pkhex", 0), ("pokeapi", 1), ("pokepedia", 1), ("serebii", 1)])

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.23.2'"), [("2026.12.23.2", "1.12.0")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        for fid, expected_tm in (("149", [214, 355]), ("197", [214, 399])):
            ls = json.loads((API / "learnset" / f"{fid}.json").read_text("utf-8"))
            oras = ls["games"]["oras"]
            for m in (214, 355, 399):
                self.assertNotIn([m, 0], oras.get("tutor", []))
            self.assertIn([173, 0], oras["tutor"])
            for m in expected_tm:
                self.assertIn([m, 0], oras["machine"])

class Phase8iSilvallyAndJohtoSafari(unittest.TestCase):
    """Phase 8, lot 8i: Silvally (773*) GO movepools from 2026-12-22 GAME_MASTER + Johto Safari Zone split from Kanto Safari Zone (HGSS)."""

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        cls.q = lambda self, s, *a: cls.db.execute(s, a).fetchall()
        cls.one = lambda self, s, *a: cls.db.execute(s, a).fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_silvally_go_learnset_and_api(self):
        # All 18 Silvally forms: 18 TACKLE_FAST closed at 2026-12-21, 324 normal moves added at 2026-12-22 (24 open moves per form)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_learnset"), 10112)
        self.assertEqual(self.q("SELECT COUNT(*), MIN(go_move_id), MAX(go_move_id), MIN(valid_to), MAX(valid_to) FROM go_learnset WHERE form_id LIKE '773%' AND valid_to IS NOT NULL"),
                         [(18, "TACKLE_FAST", "TACKLE_FAST", "2026-12-21", "2026-12-21")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_learnset WHERE form_id LIKE '773%' AND valid_from='2026-12-22' AND status='normal' AND valid_to IS NULL"), 324)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_learnset WHERE form_id LIKE '773%' AND valid_to IS NULL"), 432)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_learnset WHERE go_move_id LIKE 'MULTI_ATTACK_%' AND valid_to IS NULL"), 18)
        self.assertEqual(self.q("SELECT form_id, go_move_id FROM go_learnset WHERE form_id IN ('773', '773-fairy', '773-fire') AND go_move_id LIKE 'MULTI_ATTACK_%' ORDER BY 1"),
                         [("773", "MULTI_ATTACK_NORMAL"), ("773-fairy", "MULTI_ATTACK_FAIRY"), ("773-fire", "MULTI_ATTACK_FIRE")])
        # Provenance: all 324 added rows verified game-data
        self.assertEqual(self.one("""SELECT COUNT(*) FROM go_learnset l WHERE l.form_id LIKE '773%' AND l.valid_from='2026-12-22'
                                     AND NOT EXISTS (SELECT 1 FROM verification v WHERE v.table_name='go_learnset' AND v.status='game-data' AND v.row_key=json_array(l.form_id, l.go_move_id, '2026-12-22'))"""), 0)
        # API pokemon/773/go.json
        g773 = json.loads((API / "pokemon" / "773" / "go.json").read_text("utf-8"))["forms"]
        self.assertEqual(len(g773), 18)
        for fid, expected_ma in (("773", "MULTI_ATTACK_NORMAL"), ("773-fairy", "MULTI_ATTACK_FAIRY"), ("773-dragon", "MULTI_ATTACK_DRAGON")):
            fast = [m["id"] for m in g773[fid]["moves"]["fast"]]
            charged = [m["id"] for m in g773[fid]["moves"]["charged"]]
            self.assertEqual((len(fast), len(charged)), (9, 15), fid)
            self.assertNotIn("TACKLE_FAST", fast)
            self.assertIn("SHADOW_CLAW_FAST", fast)
            self.assertIn(expected_ma, charged)

    def test_johto_safari_zone_split(self):
        # johto-safari-zone present in location (johto, pokeapi_id 814), location_area, location_game (hgss)
        self.assertEqual(self.q("SELECT id, region_id, pokeapi_id FROM location WHERE id='johto-safari-zone'"), [("johto-safari-zone", "johto", 814)])
        self.assertEqual(self.q("SELECT id, location_id FROM location_area WHERE id='johto-safari-zone'"), [("johto-safari-zone", "johto-safari-zone")])
        self.assertEqual(self.q("SELECT game_id FROM location_game WHERE location_id='johto-safari-zone' ORDER BY 1"), [("hgss",)])
        # Official HGSS translations (all 7 HGSS languages: de, en, es, fr, it, ja, ko; both game-specific and generic)
        langs = [r[0] for r in self.q("SELECT language_id FROM translation WHERE entity_type='location' AND entity_id='johto-safari-zone' AND field='name' AND game_id IS NULL ORDER BY 1")]
        self.assertEqual(langs, ["de", "en", "es", "fr", "it", "ja", "ko"])
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id='johto-safari-zone' AND field='name' AND language_id='fr' AND game_id='hgss'"), "Parc Safari")
        # Encounters: 374 HGSS rows (187 HeartGold + 187 SoulSilver), including lot 8d Surf Tentacool & Surskit
        self.assertEqual(self.q("SELECT version_id, COUNT(*) FROM encounter WHERE area_id='johto-safari-zone' GROUP BY 1 ORDER BY 1"),
                         [("heartgold", 187), ("soulsilver", 187)])
        for v in ("heartgold", "soulsilver"):
            self.assertEqual(self.q("SELECT form_id, min_level, max_level FROM encounter WHERE area_id='johto-safari-zone' AND version_id=? AND method_id='surf' AND form_id IN ('72','283') ORDER BY 1", v),
                             [("283", 25, 25), ("72", 23, 25)], v)
        # 12 Johto biome aliases on johto-safari-zone
        j_ext = json.loads(self.one("SELECT value FROM external_id WHERE entity_type='location' AND entity_id='johto-safari-zone' AND system='pokedex-legacy'"))
        for biome in ("Parc Safari - Bois", "Parc Safari - Bois et lacs", "Parc Safari - Champ de fleurs", "Parc Safari - Désert",
                      "Parc Safari - Marais", "Parc Safari - Montagne", "Parc Safari - Prairie", "Parc Safari - Rochers",
                      "Parc Safari - Rocs et lacs", "Parc Safari - Savane", "Parc Safari - Terre aride", "Parc Safari - Terre humide"):
            self.assertIn(biome, j_ext)
        # kanto-safari-zone: absent from hgss, intact on rb, y, frlg
        self.assertEqual(self.q("SELECT game_id FROM location_game WHERE location_id='kanto-safari-zone' ORDER BY 1"), [("frlg",), ("rb",), ("y",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='kanto-safari-zone' AND version_id IN ('heartgold','soulsilver')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='kanto-safari-zone'"), 160)
        k_ext = json.loads(self.one("SELECT value FROM external_id WHERE entity_type='location' AND entity_id='kanto-safari-zone' AND system='pokedex-legacy'"))
        self.assertEqual(k_ext, ["Parc Safari (Zone 1, est)", "Parc Safari (Zone 2, nord)", "Parc Safari (Zone 3, ouest)", "Parc Safari (centre)"])
        # Total encounters & availability unchanged
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)   # lot 8m: -4 ; lot 8o: -64
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)   # lot 8o: -142

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.23.3'"), [("2026.12.23.3", "1.12.0")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        hgss_locs = {l["id"]: l for l in json.loads((API / "location" / "hgss.json").read_text("utf-8"))["locations"]}
        self.assertIn("johto-safari-zone", hgss_locs)
        self.assertNotIn("kanto-safari-zone", hgss_locs)
        self.assertEqual(hgss_locs["johto-safari-zone"]["region"], "johto")
        self.assertEqual(hgss_locs["johto-safari-zone"]["names"]["fr"], "Parc Safari")
        frlg_locs = {l["id"]: l for l in json.loads((API / "location" / "frlg.json").read_text("utf-8"))["locations"]}
        self.assertIn("kanto-safari-zone", frlg_locs)

class Phase8jEvoAndMoveGame(unittest.TestCase):
    """Phase 8, lot 8j: evolution_method fixes (use_move, tower in LA, min_level in LA/ZA/ZADLC) + move_game (Serebii regex & Poképédia apostrophes)."""

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        cls.q = lambda self, s, *a: cls.db.execute(s, a).fetchall()
        cls.one = lambda self, s, *a: cls.db.execute(s, a).fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_evolution_use_move(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution_method WHERE conditions LIKE '%use_move%'"), 0)
        rows = self.q("""
            SELECT e.from_form_id, e.to_form_id, em.game_id, em.trigger, em.known_move_id, em.conditions
            FROM evolution_method em JOIN evolution e ON e.id = em.evolution_id
            WHERE (e.from_form_id='234' AND e.to_form_id='899' AND em.game_id='la')
               OR (e.from_form_id='211-hisui' AND e.to_form_id='904' AND em.game_id IN ('la','za','zadlc'))
               OR (e.from_form_id='57' AND e.to_form_id='979' AND em.game_id IN ('sv','svmask','svdisk','za','zadlc'))
            ORDER BY e.from_form_id, em.game_id
        """)
        self.assertEqual(len(rows), 9)
        expected = [
            ("211-hisui", "904", "la", "strong-style", 839, '{"times":20}'),
            ("211-hisui", "904", "za", "strong-style", 839, '{"times":20}'),
            ("211-hisui", "904", "zadlc", "strong-style", 839, '{"times":20}'),
            ("234", "899", "la", "agile-style", 828, '{"times":20}'),
            ("57", "979", "sv", "other", 889, '{"times":20}'),
            ("57", "979", "svdisk", "other", 889, '{"times":20}'),
            ("57", "979", "svmask", "other", 889, '{"times":20}'),
            ("57", "979", "za", "other", 889, '{"times":20}'),
            ("57", "979", "zadlc", "other", 889, '{"times":20}'),
        ]
        self.assertEqual(rows, expected)

    def test_evolution_tower_in_la(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution_method WHERE trigger='tower' AND game_id='la'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution_method WHERE trigger='tower'"), 12)
        rows = self.q("""
            SELECT e.from_form_id, e.to_form_id, em.trigger, em.item_id, em.time_of_day, em.min_level, em.conditions
            FROM evolution_method em JOIN evolution e ON e.id = em.evolution_id
            WHERE em.game_id='la' AND e.from_form_id IN ('207','215','215-hisui','440')
            ORDER BY e.from_form_id
        """)
        self.assertEqual(rows, [
            ("207", "472", "use-item", 304, "night", None, None),
            ("215", "461", "use-item", 303, "night", None, None),
            ("215-hisui", "903", "use-item", 303, "day", None, None),
            ("440", "113", "use-item", 110, "day", None, None),
        ])

    def test_evolution_min_level_la_za(self):
        for g, exp_lvl, exp_null in (("la", 75, 25), ("za", 171, 18), ("zadlc", 171, 18)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM evolution_method WHERE game_id=? AND trigger='level-up' AND min_level IS NOT NULL", g), exp_lvl, g)
            self.assertEqual(self.one("SELECT COUNT(*) FROM evolution_method WHERE game_id=? AND trigger='level-up' AND min_level IS NULL", g), exp_null, g)
        samples = [
            ("155", "156", "la", 17),
            ("412", "413", "la", 20),
            ("677", "678", "za", 25),
            ("674", "675", "za", 32),
            ("686", "687", "za", 30),
            ("677", "678", "zadlc", 25),
        ]
        for frm, to, g, lvl in samples:
            self.assertEqual(self.one("""
                SELECT em.min_level FROM evolution_method em JOIN evolution e ON e.id = em.evolution_id
                WHERE e.from_form_id=? AND e.to_form_id=? AND em.game_id=?
            """, frm, to, g), lvl, (frm, to, g))

    def test_move_game_serebii_and_pokepedia(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game"), 10521)  # 8743 at lot 8j, 9260 since lot 8n, 9999 since lot 8p, 10521 since lot 8q (+522 champions)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT move_id) FROM move_game"), 917)  # 916 at lot 8j, 917 since lot 8n (+920)
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE move_id=189"), 19)  # 17 since lot 8n, 18 since lot 8p, 19 since lot 8q (+champions)
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE move_id=588"), 8)  # 7 before lot 8q, 8 since lot 8q (+champions)
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE move_id=718"), 4)
        self.assertEqual(self.one("SELECT pp FROM move_game WHERE move_id=135 AND game_id='sv'"), 5)
        self.assertEqual(self.one("SELECT pp FROM move_game WHERE move_id=135 AND game_id='sw'"), 10)
        self.assertEqual(self.q("SELECT m.id FROM move m WHERE m.kind='normal' AND NOT EXISTS (SELECT 1 FROM move_game mg WHERE mg.move_id=m.id)"), [])  # 920 filled by lot 8n

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.23.4'"), [("2026.12.23.4", "1.12.0")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        # API evolution checks
        e57 = next(e for e in json.loads((API / "evolution" / "24.json").read_text("utf-8"))["evolutions"] if e["from"] == "57" and e["to"] == "979")
        self.assertEqual(e57["methods"]["sv"][0]["known_move_id"], 889)
        self.assertEqual(e57["methods"]["sv"][0]["conditions"], {"times": 20})
        e207 = next(e for e in json.loads((API / "evolution" / "104.json").read_text("utf-8"))["evolutions"] if e["from"] == "207" and e["to"] == "472")
        self.assertEqual(e207["methods"]["la"][0], {"item_id": 304, "time_of_day": "night", "trigger": "use-item", "variant": 1})
        e155 = next(e for e in json.loads((API / "evolution" / "80.json").read_text("utf-8"))["evolutions"] if e["from"] == "155" and e["to"] == "156")
        self.assertEqual(e155["methods"]["la"][0]["min_level"], 17)
        # API move checks
        m189 = json.loads((API / "move" / "189.json").read_text("utf-8"))
        self.assertEqual(len(m189["games"]), 19)  # +la in lot 8n, +bdsp in lot 8p, +champions in lot 8q
        self.assertIn("sv", m189["games"])
        m135 = json.loads((API / "move" / "135.json").read_text("utf-8"))
        self.assertEqual(m135["games"]["sv"]["pp"], 5)



class Phase8kAbilityDescAndHeldItems(unittest.TestCase):
    """Phase 8, lot 8k: official ability descriptions (10 langs, excl. Champions) + 46 missing wild held items + form_held_item."""

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        cls.q = lambda self, s, *a: cls.db.execute(s, a).fetchall()
        cls.one = lambda self, s, *a: cls.db.execute(s, a).fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_ability_flavor_translations(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability"), 314)  # 307 at lot 8k, 314 since lot 8l (Champions 308-314)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability WHERE id > 314"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='flavor' AND CAST(entity_id AS INTEGER) <= 307"), 3070)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT entity_id) FROM translation WHERE entity_type='ability' AND field='flavor' AND CAST(entity_id AS INTEGER) <= 307"), 307)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT language_id) FROM translation WHERE entity_type='ability' AND field='flavor'"), 10)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='flavor' AND (game_id IS NOT NULL OR version_id IS NOT NULL)"), 0)
        # No raw control characters or literal backslash-n escapes
        self.assertEqual(self.one(r"SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='flavor' AND (text LIKE '%\n%' OR text LIKE '%\f%' OR text LIKE '%\r%' OR instr(text, char(10))>0 OR instr(text, char(12))>0 OR instr(text, char(13))>0)"), 0)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='ability' AND entity_id='1' AND field='flavor' AND language_id='fr'"),
                         "Le Pokémon émet une odeur si nauséabonde qu’il peut effrayer sa cible en l’attaquant.")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='ability' AND entity_id='307' AND field='flavor' AND language_id='fr'"),
                         "Lorsque Pêchaminus empoisonne un Pokémon grâce à l’une de ses capacités, ce dernier devient également confus.")
        self.assertEqual(self.one('''SELECT COUNT(*) FROM verification WHERE table_name='translation' AND row_key LIKE '["ability",%,"flavor",%' AND status='single-source' AND CAST(json_extract(row_key, '$[1]') AS INTEGER) <= 307 '''), 3070)

    def test_items_and_form_held_item(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)  # 222 at lot 8k, 311 since lot 8q (+89 Champions), 318 since lot 8r (+7 sweets), 1226 since lot 8v (+908 SV)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)  # 2220 at lot 8k, 3110 since lot 8q, 3180 since lot 8r, 12260 since lot 8v (+9080)
        for iid, slug, fr in ((17, "potion", "Potion"), (208, "lucky-egg", "Œuf Chance"), (901, "grassy-seed", "Graine Herbe")):
            self.assertEqual(self.q("SELECT slug FROM item WHERE id=?", iid), [(slug,)])
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id=? AND field='name' AND language_id='fr'", str(iid)), fr)
            self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='item' AND row_key=?", json.dumps([iid])), "game-data")
        self.assertEqual(self.one("SELECT COUNT(*) FROM form_held_item"), 5413)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT item_id) FROM form_held_item"), 119)
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name='form_held_item' AND column_name='rarity_pct' AND status='single-source'"), 5413)
        self.assertEqual(self.one("SELECT rarity_pct FROM form_held_item WHERE form_id='25' AND version_id='black' AND item_id=132"), 50)
        self.assertEqual(self.one("SELECT rarity_pct FROM form_held_item WHERE form_id='25' AND version_id='black' AND item_id=213"), 1)

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE data_version='2026.12.23.5'"), [("2026.12.23.5", "1.12.0")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        self.assertGreaterEqual(idx["counts"]["abilities"], 307)  # 307 at lot 8k, 314 since lot 8l
        self.assertEqual(idx["counts"]["items"], 2436)  # 318 until lot 8v
        self.assertEqual(idx["counts"]["form_held_items"], 5413)
        ab1 = json.loads((API / "ability" / "1.json").read_text("utf-8"))
        self.assertEqual(len(ab1["flavor"]), 10)
        self.assertIn("odeur si nauséabonde", ab1["flavor"]["fr"])
        it208 = json.loads((API / "item" / "208.json").read_text("utf-8"))
        self.assertEqual(it208["slug"], "lucky-egg")
        self.assertEqual(it208["names"]["fr"], "Œuf Chance")
        f25 = json.loads((API / "form" / "25.json").read_text("utf-8"))
        self.assertIn("black", f25["held_items"])
        self.assertEqual(f25["held_items"]["black"], [{"item_id": 132, "rarity_pct": 50}, {"item_id": 213, "rarity_pct": 1}])


class Phase8lChampionsAbilities(unittest.TestCase):
    """Phase 8, lot 8l: Pokemon Champions abilities 308-314 (names in 10 langs, official Champions flavor en/ja/fr, form_ability in champions only)."""

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        cls.q = lambda self, s, *a: cls.db.execute(s, a).fetchall()
        cls.one = lambda self, s, *a: cls.db.execute(s, a).fetchone()[0]

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    EXPECTED = {
        308: ("piercing-drill", "Transperceuse", "530-mega"),
        309: ("dragonize", "Peau Draconique", "160-mega"),
        310: ("mega-sol", "Méga-Soleil", "154-mega"),
        311: ("spicy-spray", "Habanéruption", "952-mega"),
        312: ("eelevate", "Lévitaboost", "604-mega"),
        313: ("fire-mane", "Crinière de Feu", "668-mega"),
        314: ("aura-guard", "Aura Protectrice", "448-mega-z"),
    }

    def test_abilities_and_names(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability"), 314)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability WHERE id BETWEEN 308 AND 314"), 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM ability WHERE id > 314"), 0)
        for aid, (slug, fr, _) in self.EXPECTED.items():
            self.assertEqual(self.q("SELECT slug, generation_id FROM ability WHERE id=?", aid), [(slug, 9)])
            self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='ability' AND row_key=?", json.dumps([aid])), "unanimous")
            self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND entity_id=? AND field='name'", str(aid)), 10)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='ability' AND entity_id=? AND field='name' AND language_id='fr'", str(aid)), fr)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='name' AND CAST(entity_id AS INTEGER) BETWEEN 308 AND 314"), 70)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='ability' AND entity_id='313' AND field='name' AND language_id='ko'"), "불꽃의갈기")

    def test_flavor(self):
        rows = self.q("SELECT CAST(entity_id AS INTEGER), language_id FROM translation WHERE entity_type='ability' AND field='flavor' AND CAST(entity_id AS INTEGER) >= 308")
        by_lang = collections.Counter(l for _, l in rows)
        self.assertEqual(dict(by_lang), {"en": 7, "fr": 7, "ja": 4})
        self.assertEqual(sorted(a for a, l in rows if l == "ja"), [308, 309, 310, 311])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='flavor'"), 3088)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='flavor' AND CAST(entity_id AS INTEGER) >= 308 AND is_official<>1"), 0)
        self.assertEqual(self.one(r"SELECT COUNT(*) FROM translation WHERE entity_type='ability' AND field='flavor' AND CAST(entity_id AS INTEGER) >= 308 AND (instr(text, char(10))>0 OR instr(text, char(12))>0)"), 0)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='ability' AND entity_id='314' AND field='flavor' AND language_id='fr'"),
                         "Les dégâts des capacités à contact subis par le Pokémon sont réduits de moitié.")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='ability' AND entity_id='309' AND field='flavor' AND language_id='fr'"),
                         "Les capacités de type Normal du Pokémon prennent le type Dragon et leur puissance est multipliée par 1,2.")
        # French flavor: single source (Pokepedia, rubric Descriptions / Champions), cited
        for aid in self.EXPECTED:
            key = json.dumps(["ability", str(aid), "flavor", "fr", None, None], separators=(",", ":"))
            self.assertEqual(self.q("SELECT status FROM verification WHERE table_name='translation' AND row_key=?", key), [("single-source",)], aid)
            srcs = self.q("SELECT DISTINCT s.source_id FROM citation c JOIN source_document s ON s.id=c.document_id WHERE c.table_name='translation' AND c.row_key=?", key)
            self.assertEqual(srcs, [("pokepedia",)], aid)

    def test_form_ability_champions_only(self):
        got = self.q("SELECT ability_id, form_id, game_id, slot FROM form_ability WHERE ability_id >= 308 ORDER BY ability_id")
        self.assertEqual(got, [(aid, v[2], "champions", "1") for aid, v in sorted(self.EXPECTED.items())])
        self.assertEqual(self.one("SELECT COUNT(*) FROM form_ability"), 31019)
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name='form_ability' AND status='unanimous' AND update_id=(SELECT id FROM update_log WHERE data_version='2026.12.24.1')"), 7)

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE data_version='2026.12.24.1'"), [("2026.12.24.1", "1.12.0", 61)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE data_version='2026.12.24.1'").startswith("Lot 8l"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["schema_version"], "1.12.0")
        self.assertGreaterEqual(idx["data_version"], "2026.12.24.1")
        self.assertEqual(idx["counts"]["abilities"], 314)
        for aid, (slug, fr, fid) in self.EXPECTED.items():
            ab = json.loads((API / "ability" / f"{aid}.json").read_text("utf-8"))
            self.assertEqual((ab["id"], ab["slug"], ab["names"]["fr"]), (aid, slug, fr))
            self.assertEqual(len(ab["names"]), 10)
            self.assertIn("en", ab["flavor"]); self.assertIn("fr", ab["flavor"])
            self.assertEqual(ab["holders"], {"champions": [[fid, "1"]]})
        ab314 = json.loads((API / "ability" / "314.json").read_text("utf-8"))
        self.assertEqual(sorted(ab314["flavor"]), ["en", "fr"])


class Phase8mVivillonXY(unittest.TestCase):
    """Lot 8m: the Fancy / Poke Ball patterns of Vivillon are event-only in X / Y: no 'breed', no 'wild', no Friend Safari encounter.
    The derived 'trade-version-exclusive' (from:oras) and 'transfer' (poke-bank:oras) rows are kept (decision: option A)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_removed_rows(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE form_id IN ('666-fancy','666-poke-ball') AND version_id IN ('x','y') AND status IN ('breed','wild')"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE form_id IN ('666-fancy','666-poke-ball') AND version_id IN ('x','y')"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE id IN (21065, 21066, 21083, 21084)"), [(0,)])

    def test_kept_rows(self):
        self.assertEqual(self.q("SELECT form_id, version_id, status, detail FROM availability WHERE form_id IN ('666-fancy','666-poke-ball') AND version_id IN ('x','y') ORDER BY 1, 2, 3"),
                         [(f, v, s, d) for f in ("666-fancy", "666-poke-ball") for v in ("x", "y")
                          for s, d in (("event", None), ("trade-version-exclusive", "from:oras"), ("transfer", "poke-bank:oras"))])
        # the 18 regional patterns keep 'wild' and their Friend Safari encounter in X and Y
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE (form_id='666' OR form_id LIKE '666-%') AND form_id NOT IN ('666-fancy','666-poke-ball') AND version_id IN ('x','y') AND status='wild'"), [(36,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE (form_id='666' OR form_id LIKE '666-%') AND version_id IN ('x','y') AND method_id='friend-safari'"), [(36,)])
                # Scarlet / Violet left untouched (out of scope): 'breed' still on Scatterbug Fancy / Poke Ball there
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed' AND form_id IN ('664-fancy','664-poke-ball') AND version_id IN ('scarlet','violet')"), [(2,)])   # lot 8o: 664-poke-ball breed removed

    def test_discrepancies_closed(self):
        self.assertEqual(self.q("SELECT id, rule, opened_update_id, closed_update_id FROM discrepancy WHERE id BETWEEN 8561 AND 8564 ORDER BY id"),
                         [(8561, "manual", 51, 62), (8562, "manual", 51, 62), (8563, "manual", 51, 62), (8564, "manual", 51, 62)])

    def test_totals_obtainable_version(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability"), [(55304,)])   # -8 removed + 8 derived kept ; lot 8o: -142
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed'"), [(8733,)])   # lot 8o: -114
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter"), [(73415,)])   # lot 8o: -64
        self.assertEqual(self.q("SELECT obtainable, COUNT(*) FROM v_form_game_obtainable GROUP BY 1 ORDER BY 1"), [(None, 414), (0, 119), (1, 16964)])   # lot 8o: 664-poke-ball / 665-poke-ball unobtainable in sv, svmask, svdisk, za, zadlc
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE data_version='2026.12.24.2'"), [("2026.12.24.2", "1.12.0", 62)])

    def test_api_locations(self):
        loc = json.loads((API / "pokemon" / "666" / "locations.json").read_text("utf-8"))["forms"]
        for f in ("666-fancy", "666-poke-ball"):
            for v in ("x", "y"):
                self.assertEqual(sorted(a["status"] for a in loc[f][v]["availability"]), ["event", "trade-version-exclusive", "transfer"])
                self.assertEqual(loc[f][v]["encounters"], [])
        self.assertEqual(len(loc["666-garden"]["x"]["encounters"]), 1)


class Phase8nMoveGameLegends(unittest.TestCase):
    """Lot 8n: move_game for Pokemon Legends: Arceus (la, 177 rows) and Pokemon Legends: Z-A (za, 340 rows incl. 920 Nihil Light; zadlc under za)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]

    def test_counts_and_scope(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game"), 10521)  # 9999 at lot 8p, 10521 since lot 8q  # 9260 at lot 8n, 9999 since lot 8p (+227 lgpe, +512 bdsp)
        self.assertEqual(self.q("SELECT game_id, COUNT(*) FROM move_game WHERE game_id IN ('la','za','zadlc','lgpe','bdsp') GROUP BY game_id ORDER BY game_id"),
                         [("bdsp", 512), ("la", 177), ("lgpe", 227), ("za", 340)])
        self.assertEqual(self.one("SELECT COUNT(DISTINCT move_id) FROM move_game"), 917)
        self.assertEqual(self.q("SELECT m.id FROM move m WHERE m.kind='normal' AND NOT EXISTS (SELECT 1 FROM move_game mg WHERE mg.move_id=m.id)"), [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='za' AND pp IS NOT NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='za' AND accuracy IS NOT NULL"), 0)

    def test_decisions_and_samples(self):
        # 307 Blast Burn za: Special, power 150
        self.assertEqual(self.q("SELECT type_id, damage_class, power, pp, priority FROM move_game WHERE move_id=307 AND game_id='za'"),
                         [("fire", "special", 150, None, 0)])
        # 459 Roar of Time la: accuracy 90 (Pokepedia 95 discrepancy recorded)
        r459 = self.q("SELECT type_id, damage_class, power, accuracy, pp, priority, extra FROM move_game WHERE move_id=459 AND game_id='la'")[0]
        self.assertEqual(r459[:6], ("dragon", "special", 120, 90, 5, 0))
        self.assertEqual(json.loads(r459[6]), {"agile_power": 100, "strong_accuracy": 100, "strong_power": 150})
        # 263 Facade za: power 70
        self.assertEqual(self.one("SELECT power FROM move_game WHERE move_id=263 AND game_id='za'"), 70)
        # 858 Spicy Extract za: cooldown 12
        self.assertEqual(json.loads(self.one("SELECT extra FROM move_game WHERE move_id=858 AND game_id='za'"))["cooldown"], 12)
        # 162, 484, 535 variable power -> NULL in za
        self.assertEqual(self.q("SELECT move_id, power FROM move_game WHERE game_id='za' AND move_id IN (162,484,535) ORDER BY move_id"),
                         [(162, None), (484, None), (535, None)])
        # 464 Dark Void za: Special, power 60, cooldown 12
        r464 = self.q("SELECT type_id, damage_class, power, pp, extra FROM move_game WHERE move_id=464 AND game_id='za'")[0]
        self.assertEqual(r464[:4], ("dark", "special", 60, None))
        self.assertEqual(json.loads(r464[4])["cooldown"], 12)
        # 920 Nihil Light za: Dragon, Special, power 200, cooldown 15, priority 0
        r920 = self.q("SELECT type_id, damage_class, power, accuracy, pp, priority, extra FROM move_game WHERE move_id=920 AND game_id='za'")[0]
        self.assertEqual(r920[:6], ("dragon", "special", 200, None, None, 0))
        self.assertEqual(json.loads(r920[6])["cooldown"], 15)
        # Priority inherited from main series (e.g. 98 Quick Attack -> +1, 245 Extreme Speed -> +2)
        self.assertEqual(self.one("SELECT priority FROM move_game WHERE move_id=98 AND game_id='la'"), 1)
        self.assertEqual(self.one("SELECT priority FROM move_game WHERE move_id=245 AND game_id='za'"), 2)

    def test_verifications_and_discrepancies(self):
        self.assertEqual(self.one('''SELECT COUNT(*) FROM verification WHERE table_name='move_game' AND column_name='power' AND status='single-source' AND row_key LIKE '%"za"]' '''), 30)
        self.assertEqual(self.one('''SELECT COUNT(*) FROM verification WHERE table_name='move_game' AND column_name='type_pp' AND status='game-data' AND (row_key LIKE '%"la"]' OR row_key LIKE '%"za"]')'''), 517)
        self.assertEqual(self.one('''SELECT COUNT(*) FROM discrepancy WHERE table_name='move_game' AND (row_key LIKE '%"la"]' OR row_key LIKE '%"za"]')'''), 7)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE data_version='2026.12.24.3'"), [("2026.12.24.3", "1.12.0", 63)])

    def test_api_moves(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertIn("2026.12.24.3", [u["data_version"] for u in json.loads((API / "meta" / "changelog.json").read_text("utf-8"))])
        self.assertEqual(idx["counts"]["move_game"], 10521)
        m920 = json.loads((API / "move" / "920.json").read_text("utf-8"))["games"]["za"]
        self.assertEqual((m920["type"], m920["damage_class"], m920["power"], m920["pp"], m920["priority"], m920["extra"]["cooldown"]),
                         ("dragon", "special", 200, None, 0, 15))
        m459 = json.loads((API / "move" / "459.json").read_text("utf-8"))["games"]["la"]
        self.assertEqual((m459["power"], m459["accuracy"], m459["pp"], m459["extra"]["agile_power"], m459["extra"]["strong_power"]),
                         (120, 90, 5, 100, 150))
        m130 = json.loads((API / "move" / "130.json").read_text("utf-8"))["games"]["za"]
        self.assertEqual((m130["damage_class"], m130["power"], m130["pp"]), ("physical", 150, None))



class Phase8oVivillonSV(unittest.TestCase):
    """Lot 8o: Scatterbug / Spewpa / Vivillon in Scarlet / Violet (and DLC). An Egg always hatches as a Fancy Pattern Scatterbug:
    only 664-fancy keeps 'breed'. The Poke Ball pattern is never found there (HOME transfer only): no 'wild', no 'evolve', no encounter."""
    SV = "('scarlet','violet','the-teal-mask-scarlet','the-teal-mask-violet','the-indigo-disk-scarlet','the-indigo-disk-violet')"
    SVV = ("scarlet", "violet", "the-teal-mask-scarlet", "the-teal-mask-violet", "the-indigo-disk-scarlet", "the-indigo-disk-violet")
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()

    def test_breed_only_fancy(self):
        self.assertEqual(self.q(f"SELECT form_id, COUNT(*) FROM availability WHERE status='breed' AND (form_id='664' OR form_id LIKE '664-%') AND version_id IN {self.SV} GROUP BY 1"),
                         [("664-fancy", 6)])

    def test_poke_ball_pattern(self):
        self.assertEqual(self.q(f"SELECT COUNT(*) FROM availability WHERE form_id IN ('664-poke-ball','665-poke-ball','666-poke-ball') AND version_id IN {self.SV} AND status IN ('breed','wild','evolve')"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter WHERE form_id IN ('664-poke-ball','665-poke-ball','666-poke-ball')"), [(0,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE form_id IN ('664-poke-ball','665-poke-ball') AND version_id IN ('legends-za','mega-dimension')"), [(0,)])
        rows = self.q(f"SELECT version_id, status, detail FROM availability WHERE form_id='666-poke-ball' AND version_id IN {self.SV} ORDER BY 1")
        self.assertEqual(rows, [("scarlet", "transfer", "home:sm,usum"), ("the-indigo-disk-scarlet", "transfer", "home:sm,usum,sv,svmask"),
                                ("the-indigo-disk-violet", "transfer", "home:sm,usum,sv,svmask"), ("the-teal-mask-scarlet", "transfer", "home:sm,usum,sv"),
                                ("the-teal-mask-violet", "transfer", "home:sm,usum,sv"), ("violet", "transfer", "home:sm,usum")])

    def test_kept_rows(self):
        self.assertEqual(self.q(f"SELECT COUNT(*) FROM availability WHERE form_id='664-fancy' AND version_id IN {self.SV} AND status IN ('breed','wild')"), [(12,)])
        # the 18 regional patterns (plus Fancy) keep 'wild' in the 6 versions, for the three stages
        self.assertEqual(self.q(f"SELECT substr(form_id,1,3), COUNT(*), COUNT(DISTINCT form_id) FROM availability WHERE status='wild' AND (form_id='664' OR form_id LIKE '664-%' OR form_id='665' OR form_id LIKE '665-%' OR form_id='666' OR form_id LIKE '666-%') AND version_id IN {self.SV} GROUP BY 1"),
                         [("664", 114, 19), ("665", 114, 19), ("666", 114, 19)])
        self.assertEqual(self.q("SELECT COUNT(DISTINCT form_id) FROM encounter WHERE form_id='664' OR form_id LIKE '664-%' OR form_id='665' OR form_id LIKE '665-%' OR form_id='666' OR form_id LIKE '666-%'"), [(57,)])

    def test_discrepancies_totals_version(self):
        self.assertEqual(self.q("SELECT COUNT(*), COUNT(DISTINCT rule), MIN(opened_update_id), MAX(closed_update_id) FROM discrepancy WHERE note LIKE '%removed (lot 8o)%'"), [(144, 1, 64, 64)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), [(1907,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability"), [(55304,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM availability WHERE status='breed'"), [(8733,)])
        self.assertEqual(self.q("SELECT COUNT(*) FROM encounter"), [(73415,)])
        self.assertEqual(self.q("SELECT obtainable, COUNT(*) FROM v_form_game_obtainable GROUP BY 1 ORDER BY 1"), [(None, 414), (0, 119), (1, 16964)])
        self.assertEqual(self.q("SELECT form_id, game_id, obtainable FROM v_form_game_obtainable WHERE form_id IN ('664-poke-ball','665-poke-ball') AND game_id IN ('sv','svmask','svdisk','za','zadlc') ORDER BY 1, 2"),
                         [(f, g, 0) for f in ("664-poke-ball", "665-poke-ball") for g in ("sv", "svdisk", "svmask", "za", "zadlc")])
        self.assertEqual(self.q("SELECT game_id, obtainable FROM v_form_game_obtainable WHERE form_id='666-poke-ball' AND game_id IN ('sv','svmask','svdisk') ORDER BY 1"),
                         [("sv", 1), ("svdisk", 1), ("svmask", 1)])
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE data_version='2026.12.24.5'"), [("2026.12.24.5", "1.12.0", 65)])

    def test_api_locations(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertIn("2026.12.24.5", [u["data_version"] for u in json.loads((API / "meta" / "changelog.json").read_text("utf-8"))])
        loc = {sp: json.loads((API / "pokemon" / sp / "locations.json").read_text("utf-8"))["forms"] for sp in ("664", "665", "666")}
        for sp in ("664", "665", "666"):
            # 664-poke-ball / 665-poke-ball have no availability row left: absent from locations.json
            pb = loc[sp].get(f"{sp}-poke-ball", {})
            if sp != "666": self.assertEqual(pb, {})
            for v in self.SVV:
                self.assertEqual(pb.get(v, {}).get("encounters", []), [])
                self.assertFalse({a["status"] for a in pb.get(v, {}).get("availability", [])} & {"breed", "wild", "evolve"})
        for v in ("scarlet", "violet"):
            self.assertEqual([a["status"] for a in loc["666"]["666-poke-ball"][v]["availability"]], ["transfer"])
            self.assertIn("breed", [a["status"] for a in loc["664"]["664-fancy"][v]["availability"]])
            self.assertGreater(len(loc["666"]["666-garden"][v]["encounters"]), 0)


class Phase8pMoveGameLgpeBdsp(unittest.TestCase):
    """Lot 8p: move_game for Pokemon Let's Go Pikachu/Eevee (lgpe, 227 rows) and Brilliant Diamond/Shining Pearl (bdsp, 512 rows)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]

    def test_counts_and_scope(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game"), 10521)  # 9999 at lot 8p, 10521 since lot 8q
        self.assertEqual(self.q("SELECT game_id, COUNT(*) FROM move_game WHERE game_id IN ('lgpe','bdsp') GROUP BY game_id ORDER BY game_id"),
                         [("bdsp", 512), ("lgpe", 227)])
        self.assertEqual(self.one("SELECT COUNT(DISTINCT move_id) FROM move_game"), 917)
        # lot 8o preserved
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        # every lgpe move usable
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='lgpe' AND is_usable<>1"), 0)
        # no extra JSON for lgpe / bdsp
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id IN ('lgpe','bdsp') AND extra IS NOT NULL"), 0)

    def test_lgpe_modified_moves(self):
        # 71 Absorb, 72 Mega Drain, 76 Solar Beam, 143 Sky Attack: Let's Go values differ from Ultra Sun/Ultra Moon
        self.assertEqual(self.q("SELECT move_id, type_id, damage_class, power, accuracy, pp, priority FROM move_game WHERE game_id='lgpe' AND move_id IN (71,72,76,143) ORDER BY move_id"),
                         [(71, "grass", "special", 40, 100, 15, 0),
                          (72, "grass", "special", 75, 100, 10, 0),
                          (76, "grass", "special", 200, 100, 10, 0),
                          (143, "flying", "physical", 200, 90, 5, 0)])
        self.assertEqual(self.q("SELECT move_id, power, pp FROM move_game WHERE game_id='usum' AND move_id IN (71,72,76,143) ORDER BY move_id"),
                         [(71, 20, 25), (72, 40, 15), (76, 120, 10), (143, 140, 5)])
        # Let's Go priority -6 for 18, 46, 100, 525 (Bulbapedia Priority table says -1: discrepancy recorded)
        self.assertEqual(self.q("SELECT move_id, priority FROM move_game WHERE game_id='lgpe' AND move_id IN (18,46,100,525) ORDER BY move_id"),
                         [(18, -6), (46, -6), (100, -6), (525, -6)])
        self.assertEqual(self.one("SELECT priority FROM move_game WHERE game_id='usum' AND move_id=100"), 0)
        # partner moves 729-742; 729 Zippy Zap priority +2
        self.assertEqual(self.q("SELECT move_id, type_id, damage_class, power, accuracy, pp, priority FROM move_game WHERE game_id='lgpe' AND move_id IN (729,732,741,742) ORDER BY move_id"),
                         [(729, "electric", "physical", 50, 100, 15, 2),
                          (732, "electric", "special", None, None, 20, 0),
                          (741, "normal", "physical", None, None, 20, 0),
                          (742, "steel", "physical", 60, 100, 5, 0)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='lgpe' AND move_id BETWEEN 729 AND 742"), 14)
        # otherwise lgpe matches usum
        self.assertEqual(self.q("""SELECT a.move_id FROM move_game a JOIN move_game b ON b.move_id=a.move_id AND b.game_id='usum'
            WHERE a.game_id='lgpe' AND (a.type_id IS NOT b.type_id OR a.damage_class IS NOT b.damage_class OR a.power IS NOT b.power
              OR a.accuracy IS NOT b.accuracy OR a.pp IS NOT b.pp OR a.priority IS NOT b.priority) ORDER BY a.move_id"""),
                         [(71,), (72,), (76,), (100,), (143,)])

    def test_bdsp_usability(self):
        # bdsp copies sw, except 12 moves unusable in sw that are usable in bdsp
        self.assertEqual(self.q("""SELECT a.move_id FROM move_game a JOIN move_game b ON b.move_id=a.move_id AND b.game_id='sw'
            WHERE a.game_id='bdsp' AND b.is_usable=0 ORDER BY a.move_id"""),
                         [(148,), (166,), (237,), (294,), (354,), (391,), (431,), (448,), (449,), (464,), (465,), (672,)])
        self.assertEqual(self.one("""SELECT COUNT(*) FROM move_game a JOIN move_game b ON b.move_id=a.move_id AND b.game_id='sw'
            WHERE a.game_id='bdsp' AND a.is_usable IS NOT b.is_usable"""), 12)
        self.assertEqual(self.q("""SELECT a.move_id FROM move_game a JOIN move_game b ON b.move_id=a.move_id AND b.game_id='sw'
            WHERE a.game_id='bdsp' AND (a.type_id IS NOT b.type_id OR a.damage_class IS NOT b.damage_class OR a.power IS NOT b.power
              OR a.accuracy IS NOT b.accuracy OR a.pp IS NOT b.pp OR a.priority IS NOT b.priority)"""), [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='bdsp' AND is_usable<>1"), 0)

    def test_verifications_and_discrepancies(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='move_game' AND opened_update_id=65 AND (row_key LIKE '%\"lgpe\"]' OR row_key LIKE '%\"bdsp\"]')"), 38)
        self.assertEqual(self.q("SELECT column_name, COUNT(*) FROM discrepancy WHERE table_name='move_game' AND opened_update_id=65 GROUP BY column_name ORDER BY column_name"),
                         [("power", 24), ("priority", 4), ("type_pp", 10)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)  # 7849 until lot 8v (+74 noms d'objets PKHeX/PokeAPI)  # 7941 at lot 8p, 7944 since lot 8q, 7951 since lot 8r (+7 es-419), 7798 since lot 8s, 7829 since lot 8t (+31), 7849 since lot 8u (+20)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification WHERE table_name='move_game' AND update_id=65 AND (row_key LIKE '%\"lgpe\"]' OR row_key LIKE '%\"bdsp\"]')"), 2956)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE data_version='2026.12.24.5'"), [("2026.12.24.5", "1.12.0", 65)])

    def test_api_moves(self):
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertIn("2026.12.24.5", [u["data_version"] for u in json.loads((API / "meta" / "changelog.json").read_text("utf-8"))])
        self.assertEqual(idx["counts"]["move_game"], 10521)
        m71 = json.loads((API / "move" / "71.json").read_text("utf-8"))["games"]
        self.assertEqual((m71["lgpe"]["power"], m71["lgpe"]["pp"], m71["usum"]["power"]), (40, 15, 20))
        m100 = json.loads((API / "move" / "100.json").read_text("utf-8"))["games"]["lgpe"]
        self.assertEqual(m100["priority"], -6)
        m148 = json.loads((API / "move" / "148.json").read_text("utf-8"))["games"]
        self.assertEqual((m148["bdsp"]["usable"], m148["sw"]["usable"]), (True, False))


class Phase8qChampionsMovesAndItems(unittest.TestCase):
    """Lot 8q: Pokémon Champions move_game (522 moves) and combat items (173 in item_game + 89 new items in item/translation, excluding tickets)."""
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")
    def q(self, sql, *a): return self.db.execute(sql, a).fetchall()
    def one(self, sql, *a): return self.db.execute(sql, a).fetchone()[0]

    def test_move_game_champions(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game"), 10521)
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='champions'"), 522)
        self.assertEqual(self.one("SELECT COUNT(*) FROM move_game WHERE game_id='champions' AND is_usable<>1"), 0)
        # Modified types: 74 Growth -> grass, 779 Snap Trap -> steel
        self.assertEqual(self.q("SELECT move_id, type_id, damage_class, power, accuracy, pp FROM move_game WHERE game_id='champions' AND move_id IN (74,779) ORDER BY move_id"),
                         [(74, "grass", "status", None, None, 20),
                          (779, "steel", "physical", 35, 100, 16)])
        # Modified power / accuracy / PP / effect_chance (incl. v1.3.0)
        self.assertEqual(self.q("SELECT move_id, power, accuracy, pp, effect_chance FROM move_game WHERE game_id='champions' AND move_id IN (103,157,182,211,319,400,442,524,585,690,787,794,827) ORDER BY move_id"),
                         [(103, None, 100, 20, None),   # Screech 100%
                          (157, 75, 95, 12, 20),        # Rock Slide 95%, flinch 20%
                          (182, None, None, 8, None),   # Protect 8 PP
                          (211, 70, 100, 20, None),     # Steel Wing 100%
                          (319, None, 100, 20, None),   # Metal Sound 100%
                          (400, 70, 100, 20, None),     # Night Slash 20 PP
                          (442, 80, 100, 16, 20),       # Iron Head flinch 20%
                          (524, 60, 100, 12, None),     # Frost Breath 100%
                          (585, 95, 100, 16, 10),       # Moonblast SpA drop 10%
                          (690, 120, 100, 8, None),     # Beak Blast 120 pow, 8 PP
                          (787, 90, 100, 12, None),     # Apple Acid 90 pow
                          (794, 170, 100, 8, None),     # Meteor Assault 170 pow
                          (827, 80, 100, 16, 30)])      # Dire Claw 30%
        # Variable power moves (462 Crush Grip, 912 Hard Press): NULL + 2 discrepancies logged
        self.assertEqual(self.q("SELECT move_id, power, accuracy, pp FROM move_game WHERE game_id='champions' AND move_id IN (462,912) ORDER BY move_id"),
                         [(462, None, 100, 8), (912, None, 100, 12)])
        # Clangorous Soul (775): accuracy NULL
        self.assertEqual(self.q("SELECT accuracy, pp FROM move_game WHERE game_id='champions' AND move_id=775"), [(None, 8)])

    def test_items_and_item_game_champions(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)  # 318 until lot 8v (+908 SV)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE category='mega-stones'"), 92)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)  # 3180 until lot 8v (+9080)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)  # 173 until lot 8v (+1103 sv)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions'"), 173)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions' AND price IS NOT NULL"), 154)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions' AND price IS NULL"), 19)
        # Sample items: Abomasite (713, Beginning -> NULL price), Mirror Herb (1699, 700 VP)
        self.assertEqual(self.q("SELECT price, extra FROM item_game WHERE item_id=713 AND game_id='champions'"), [(None, None)])
        self.assertEqual(self.q("SELECT price, extra FROM item_game WHERE item_id=1699 AND game_id='champions'"), [(700, '{"currency":"VP"}')])

    def test_verifications_discrepancies_and_api(self):
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item_game' GROUP BY 1,2 ORDER BY 1,2"),
                         [("*", "game-data", 9850), ("*", "single-source", 19), ("*", "unanimous", 154), ("extra", "game-data", 8), ("price", "single-source", 193), ("price", "unanimous", 145)])  # +1103 "*" game-data and +11 price single-source (sv) since lot 8v
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=66 AND table_name='move_game'"), 2)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE data_version='2026.12.24.6'"), [("2026.12.24.6", "1.12.0", 66)])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertGreaterEqual(idx["data_version"], "2026.12.24.6")
        self.assertEqual(idx["counts"]["move_game"], 10521)
        self.assertEqual(idx["counts"]["items"], 2436)  # 318 until lot 8v
        self.assertEqual(idx["counts"]["item_game"], 10023)  # 173 until lot 8v
        m74 = json.loads((API / "move" / "74.json").read_text("utf-8"))["games"]["champions"]
        self.assertEqual((m74["type"], m74["pp"]), ("grass", 20))
        m157 = json.loads((API / "move" / "157.json").read_text("utf-8"))["games"]["champions"]
        self.assertEqual((m157["accuracy"], m157["pp"], m157["effect_chance"]), (95, 12, 20))
        i713 = json.loads((API / "item" / "713.json").read_text("utf-8"))
        self.assertEqual((i713["slug"], i713["category"], i713["names"]["fr"], i713["games"]["champions"]["price"]),
                         ("abomasite", "mega-stones", "Blizzarite", None))
        i1699 = json.loads((API / "item" / "1699.json").read_text("utf-8"))
        self.assertEqual((i1699["slug"], i1699["names"]["fr"], i1699["games"]["champions"]["price"], i1699["games"]["champions"]["extra"]["currency"]),
                         ("mirror-herb", "Feuille Copieuse", 700, "VP"))


class Phase8rAlcremieSweets(unittest.TestCase):
    """Lot 8r: the 7 Alcremie sweets (item 1167-1173) and the 63 Milcery -> Alcremie evolutions."""
    SWEETS = {
        1167: ("strawberry-sweet", "1109", "Fraise en Sucre", "Dulce de Fresa", "Confite Fresa"),
        1168: ("love-sweet", "1110", "Cœur en Sucre", "Dulce de Corazón", "Confite Corazón"),
        1169: ("berry-sweet", "1111", "Baie en Sucre", "Dulce de Fruto", "Confite Fruto"),
        1170: ("clover-sweet", "1112", "Trèfle en Sucre", "Dulce de Trébol", "Confite Trébol"),
        1171: ("flower-sweet", "1113", "Fleur en Sucre", "Dulce de Flor", "Confite Flor"),
        1172: ("star-sweet", "1114", "Étoile en Sucre", "Dulce de Estrella", "Confite Estrella"),
        1173: ("ribbon-sweet", "1115", "Ruban en Sucre", "Dulce de Cinta", "Confite Lazo"),
    }
    GAMES = ("sw", "swisle", "swcrown", "sv", "svmask", "svdisk")
    SWSH = ("sword", "shield", "the-isle-of-armor-sword", "the-isle-of-armor-shield",
            "the-crown-tundra-sword", "the-crown-tundra-shield")
    SV = ("scarlet", "violet", "the-teal-mask-scarlet", "the-teal-mask-violet")
    SVDISK = ("the-indigo-disk-scarlet", "the-indigo-disk-violet")

    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(BUILD / "pokedata.sqlite")

    def q(self, sql, *a):
        return self.db.execute(sql, a).fetchall()

    def one(self, sql, *a):
        return self.db.execute(sql, a).fetchone()[0]

    def sweet_of(self, form_id):
        if form_id == "869" or form_id.endswith("-strawberry-sweet"):
            return 1167
        for iid, (slug, *_rest) in self.SWEETS.items():
            if form_id.endswith("-" + slug):
                return iid
        raise AssertionError(form_id)

    def test_sweets_items_translations_and_discrepancies(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)  # 318 until lot 8v
        self.assertEqual(self.q("SELECT id, slug, category FROM item WHERE id BETWEEN 1167 AND 1173 ORDER BY id"),
                         [(i, s[0], "evolution") for i, s in self.SWEETS.items()])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)  # 3180 until lot 8v
        for iid, (slug, gidx, fr, es419, _pk) in self.SWEETS.items():
            names = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND entity_id=? AND field='name'", str(iid)))
            self.assertEqual(sorted(names), sorted(LANGS), iid)
            self.assertEqual((names["fr"], names["es-419"]), (fr, es419), iid)
            self.assertEqual(self.q("SELECT system, value FROM external_id WHERE entity_type='item' AND entity_id=? ORDER BY system", str(iid)),
                             [("game-index", gidx), ("slug", slug)], iid)
        rows = self.q("SELECT row_key, chosen_value, rule, alternatives FROM discrepancy WHERE table_name='translation' "
                      "AND row_key LIKE ? AND opened_update_id=67 ORDER BY row_key", '["item","11%')
        self.assertEqual(len(rows), 7)
        for (rk, chosen, rule, alt), (iid, (_slug, _g, _fr, es419, poke)) in zip(rows, self.SWEETS.items()):
            self.assertEqual(json.loads(rk)[:4], ["item", str(iid), "name", "es-419"])
            self.assertEqual((json.loads(chosen), rule), (es419, "game-data"))
            self.assertEqual([(a["source"], a["value"]) for a in json.loads(alt)], [("pokeapi", poke)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)  # 7849 until lot 8v (+74 noms d'objets PKHeX/PokeAPI)

    def test_alcremie_evolutions(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution"), 651)
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution_method"), 8432)
        evos = self.q("SELECT id, to_form_id FROM evolution WHERE from_form_id='868' ORDER BY id")
        self.assertEqual(len(evos), 63)
        forms = {f for (f,) in self.q("SELECT id FROM form WHERE species_id=869 AND id<>'869-gmax'")}
        self.assertEqual({t for _i, t in evos}, forms)
        existing = [(i, t) for i, t in evos if i < 598]
        added = [(i, t) for i, t in evos if i >= 598]
        self.assertEqual([i for i, _t in existing], list(range(524, 533)))
        self.assertTrue(all(t == "869" or t.endswith("-strawberry-sweet") for _i, t in existing))
        self.assertEqual([i for i, _t in added], list(range(598, 652)))
        self.assertTrue(all(self.sweet_of(t) != 1167 for _i, t in added))
        self.assertEqual(self.one("SELECT COUNT(*) FROM evolution WHERE to_form_id='869-gmax'"), 0)
        for eid, to in evos:
            methods = self.q("SELECT game_id, trigger, held_item_id, conditions FROM evolution_method WHERE evolution_id=? ORDER BY game_id", eid)
            spin = [m for m in methods if m[1] == "spin"]
            self.assertEqual([m[0] for m in spin], sorted(self.GAMES), to)
            self.assertTrue(all(m[2] == self.sweet_of(to) and m[3] == '{"spin":0}' for m in spin), (to, spin))
            go = [m for m in methods if m[0] == "go"]
            if eid == 524:
                self.assertEqual(go, [("go", "go-candy", None, '{"candy":50}')])
            else:
                self.assertEqual(go, [], to)
            self.assertEqual(len(methods), len(spin) + len(go), to)
        self.assertEqual(self.q("SELECT status, COUNT(*) FROM verification WHERE table_name='evolution' AND row_key IN ("
                                "SELECT json_array(id) FROM evolution WHERE id BETWEEN 598 AND 651) GROUP BY 1"), [("unanimous", 54)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM verification v WHERE v.table_name='evolution_method' AND v.status='unanimous' "
                                  "AND EXISTS (SELECT 1 FROM evolution e WHERE e.id BETWEEN 598 AND 651 AND v.row_key LIKE '[' || e.id || ',%')"), 324)

    def test_availability_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)
        new_forms = [t for (t,) in self.q("SELECT to_form_id FROM evolution WHERE from_form_id='868' AND id BETWEEN 598 AND 651")]
        self.assertEqual(len(new_forms), 54)
        ph = ",".join("?" * len(new_forms))
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM availability WHERE form_id IN ({ph}) AND status='form-change'", *new_forms), 0)
        sw = ",".join("?" * (len(self.SWSH) + len(self.SVDISK)))
        sv = ",".join("?" * len(self.SV))
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM availability WHERE form_id IN ({ph}) AND status='evolve' AND version_id IN ({sw})", *new_forms, *self.SWSH, *self.SVDISK), 432)
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM availability WHERE form_id IN ({ph}) AND status='transfer' AND detail LIKE 'home:%' AND version_id IN ({sv})", *new_forms, *self.SV), 216)
        self.assertEqual(self.q("SELECT status, COUNT(*) FROM availability WHERE form_id='869-gmax' GROUP BY 1"), [("form-change", 6)])
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=67"), [("2026.12.25.1", "1.12.0", 67)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=67").startswith("Lot 8r"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual((idx["counts"]["items"], idx["counts"]["evolutions"], idx["counts"]["availability_rows"]), (2436, 651, 55304))  # items 318 until lot 8v
        item = json.loads((API / "item" / "1167.json").read_text("utf-8"))
        self.assertEqual((item["slug"], item["category"], item["names"]["fr"], item["names"]["es-419"]),
                         ("strawberry-sweet", "evolution", "Fraise en Sucre", "Dulce de Fresa"))
        chain = json.loads((API / "evolution" / "452.json").read_text("utf-8"))
        al = [e for e in chain["evolutions"] if e["from"] == "868"]
        self.assertEqual(len(al), 63)
        berry = next(e for e in al if e["id"] == 598)
        self.assertEqual(berry["to"], "869-caramel-swirl-berry-sweet")
        self.assertEqual(berry["methods"]["sw"][0]["held_item_id"], 1169)
        base = next(e for e in al if e["id"] == 524)
        self.assertEqual(base["methods"]["go"][0]["trigger"], "go-candy")
        self.assertEqual(base["methods"]["sv"][0]["held_item_id"], 1167)
        self.assertEqual(sorted(chain["items"]), [str(i) for i in range(1167, 1174)])


class Phase8sGoReleaseFixes(unittest.TestCase):
    """Lot 8s : correctifs go_release Pokémon GO (11 formes, 174 shadow-shiny, dates 37/38-alola)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_normal_and_shiny_missing_forms(self):
        # Point 1 : les 8 formes qui avaient shiny sans normal ont désormais normal
        expected_normal = {
            "201-f": "2017-02-16",
            "201-m": "2017-02-16",
            "666-archipelago": "2022-12-15",
            "678-female": None,
            "800-dusk": "2024-05-30",
            "800-dawn": "2024-05-30",
            "876-female": "2025-09-16",
            "916-female": "2023-09-05",
            # Point 2 : les 3 formes absentes de go_release
            "668-female": "2020-12-02",
            "982-three-segment": "2025-09-23",
            "1013-masterpiece": "2025-10-21",
            # Bonus corrigé par le même parseur Poképédia (1er mars + Femelle)
            "592-female": "2021-03-01",
            "593-female": "2021-03-01",
        }
        for fid, dt in expected_normal.items():
            self.assertEqual(
                self.q("SELECT released_on, release_status FROM go_release WHERE form_id=? AND variant='normal'", fid),
                [(dt, "released")],
                fid,
            )
        # Plus aucune forme non-Méga/Primo n'a shiny sans normal
        bad = self.q(
            "SELECT form_id FROM go_release WHERE variant='shiny' "
            "AND form_id NOT IN (SELECT form_id FROM go_release WHERE variant='normal') "
            "AND form_id NOT LIKE '%-mega%' AND form_id NOT LIKE '%-primal'"
        )
        self.assertEqual(bad, [])
        # Point 2 côté shiny : 668-female et 982-three-segment confirmés, 1013-masterpiece non sorti
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='668-female' AND variant='shiny'"), [(None, "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='982-three-segment' AND variant='shiny'"), [("2025-09-23", "released")])
        self.assertEqual(self.q("SELECT COUNT(*) FROM go_release WHERE form_id='1013-masterpiece' AND variant='shiny'"), [(0,)])

    def test_shadow_shiny_and_propagation(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE variant='shadow-shiny'"), 356)
        # Les 15 formes manquantes (487, 862 et 13 formes d'Alola/Galar)
        fifteen = [
            "487", "862", "19-alola", "20-alola", "27-alola", "28-alola",
            "37-alola", "38-alola", "74-alola", "75-alola", "76-alola",
            "88-alola", "89-alola", "263-galar", "264-galar",
        ]
        ph = ",".join("?" * len(fifteen))
        self.assertEqual(self.one(f"SELECT COUNT(*) FROM go_release WHERE variant='shadow-shiny' AND form_id IN ({ph})", *fifteen), 15)
        # Évolutions régionales incluses ; formes non-Obscures et 659 exclus
        for fid in ("103-alola", "105-alola", "110-galar"):
            self.assertEqual(self.q("SELECT release_status FROM go_release WHERE form_id=? AND variant='shadow-shiny'", fid), [("released",)])
        for fid in ("157-hisui", "899", "900", "659"):
            self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE form_id=? AND variant='shadow-shiny'", fid), 0)
        # Écart Bulbapedia consigné pour 659 shadow-shiny
        self.assertEqual(
            self.q("SELECT column_name, chosen_value, rule FROM discrepancy WHERE table_name='go_release' AND row_key=?", '["659","shadow-shiny"]'),
            [("release_status", '"not-released"', "majority")],
        )

    def test_alola_vulpix_ninetales_shadow_dates(self):
        for fid in ("37-alola", "38-alola"):
            for var in ("shadow", "purified"):
                self.assertEqual(
                    self.q("SELECT released_on, release_status FROM go_release WHERE form_id=? AND variant=?", fid, var),
                    [("2023-02-01", "released")],
                    (fid, var),
                )
                self.assertEqual(
                    self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='go_release' AND row_key=? AND rule='majority'",
                             json.dumps([fid, var], separators=(",", ":"))),
                    1,
                )

    def test_counts_version_and_api(self):
        self.assertGreaterEqual(self.one("SELECT COUNT(*) FROM go_release"), 3795)
        self.assertGreaterEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 7798)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.q("SELECT data_version, schema_version FROM update_log WHERE id=68"), [("2026.12.25.2", "1.12.0")])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=68").startswith("Lot 8s"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertGreaterEqual(idx["counts"]["go_releases"], 3795)


class Phase8tGoMaxReleases(unittest.TestCase):
    """Lot 8t : sorties Dynamax et Gigamax Pokémon GO dans go_release (données 2026.12.25.4)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_max_variant_counts_and_integrity(self):
        counts = dict(self.q("SELECT variant, COUNT(*) FROM go_release WHERE variant IN ('dynamax','dynamax-shiny','gigantamax','gigantamax-shiny') GROUP BY variant"))
        self.assertEqual(counts, {"dynamax": 166, "dynamax-shiny": 162, "gigantamax": 18, "gigantamax-shiny": 18})
        # Toutes les lignes Max ont une date vérifiée à >= 2 sources
        self.assertEqual(
            self.one("SELECT COUNT(*) FROM go_release WHERE variant IN ('dynamax','dynamax-shiny','gigantamax','gigantamax-shiny') AND released_on IS NULL"),
            0,
        )
        # Répartition released / not-released (annonces 2027)
        by_st = {(v, st): n for v, st, n in self.q(
            "SELECT variant, release_status, COUNT(*) FROM go_release WHERE variant IN ('dynamax','dynamax-shiny','gigantamax','gigantamax-shiny') GROUP BY 1, 2"
        )}
        self.assertEqual(by_st[("dynamax", "released")], 160)
        self.assertEqual(by_st[("dynamax", "not-released")], 6)
        self.assertEqual(by_st[("dynamax-shiny", "released")], 157)
        self.assertEqual(by_st[("dynamax-shiny", "not-released")], 5)
        self.assertEqual(by_st[("gigantamax", "released")], 18)
        self.assertEqual(by_st[("gigantamax-shiny", "released")], 18)
        # Aucun form_id hors go_pokemon (base form_id, jamais *-gmax)
        self.assertEqual(
            self.one("SELECT COUNT(*) FROM go_release WHERE form_id NOT IN (SELECT form_id FROM go_pokemon)"),
            0,
        )
        # Toute ligne go_release a sa vérification
        self.assertEqual(
            self.one("SELECT COUNT(*) FROM go_release"),
            self.one("SELECT COUNT(*) FROM verification WHERE table_name='go_release' AND status IN ('game-data','majority','unanimous','manual')"),
        )

    def test_max_samples_and_exclusions(self):
        # Dynamax & Gigamax sortis
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='1' AND variant='dynamax'"), [("2024-09-10", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='1' AND variant='dynamax-shiny'"), [("2024-09-10", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='6' AND variant='gigantamax'"), [("2024-10-26", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='6' AND variant='gigantamax-shiny'"), [("2024-10-26", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='818' AND variant='gigantamax'"), [("2025-06-12", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='818' AND variant='gigantamax-shiny'"), [("2026-12-05", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='27-alola' AND variant='dynamax'"), [("2026-12-21", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='678-female' AND variant='dynamax-shiny'"), [("2026-11-23", "released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='849-low-key' AND variant='dynamax'"), [("2024-11-16", "released")])
        # Shiny-locked en Dynamax : Wushours / Shifours
        for fid in ("891", "892", "892-rapid-strike"):
            self.assertEqual(self.q("SELECT release_status FROM go_release WHERE form_id=? AND variant='dynamax'", fid), [("released",)])
            self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE form_id=? AND variant='dynamax-shiny'", fid), 0)
        # Annonces futures 2027 (> 2026-12-25) -> not-released
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='79' AND variant='dynamax'"), [("2027-01-11", "not-released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='79' AND variant='dynamax-shiny'"), [("2027-01-11", "not-released")])
        self.assertEqual(self.q("SELECT released_on, release_status FROM go_release WHERE form_id='26-alola' AND variant='dynamax'"), [("2027-02-27", "not-released")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE form_id='26-alola' AND variant='dynamax-shiny'"), 0)
        # Exclusions 1 source / TBA : 303 (Mysdibule, Serebii seul) et 341 (Écrapince, TBA Bulbapedia)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE form_id IN ('303','341') AND variant IN ('dynamax','dynamax-shiny')"), 0)

    def test_no_regression_version_and_api(self):
        # Aucune régression sur les 6 variantes antérieures
        prev = dict(self.q("SELECT variant, COUNT(*) FROM go_release WHERE variant NOT IN ('dynamax','dynamax-shiny','gigantamax','gigantamax-shiny') GROUP BY variant"))
        self.assertEqual(prev, {"mega": 64, "normal": 1220, "purified": 486, "shadow": 486, "shadow-shiny": 356, "shiny": 1198})  # lot 9g : +4 normal, +7 shiny
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release"), 4174)  # lot 9g : +11
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)  # 7849 until lot 8v (+74 noms d'objets PKHeX/PokeAPI)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=69"), [("2026.12.25.4", "1.12.0", 69)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=69").startswith("Lot 8t"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertGreaterEqual(idx["data_version"], "2026.12.25.4")
        self.assertEqual(idx["counts"]["go_releases"], 4174)  # lot 9g : +11
        rel = json.loads((API / "go" / "releases.json").read_text("utf-8"))
        self.assertEqual(rel["counts"]["dynamax"], 166)
        self.assertEqual(rel["counts"]["dynamax-shiny"], 162)
        self.assertEqual(rel["counts"]["gigantamax"], 18)
        self.assertEqual(rel["counts"]["gigantamax-shiny"], 18)
        p6 = json.loads((API / "pokemon" / "6" / "go.json").read_text("utf-8"))
        v6 = {r["variant"]: r for r in p6["forms"]["6"]["releases"]}
        self.assertEqual(v6["dynamax"]["released_on"], "2024-09-10")
        self.assertEqual(v6["gigantamax"]["released_on"], "2024-10-26")
        self.assertEqual(v6["gigantamax-shiny"]["released_on"], "2024-10-26")


class Phase8uNpcTutors(unittest.TestCase):
    """Lot 8u : tuteurs PNJ dédiés dans learnset (Lame Ointe 548, Chant Antique 547, Électacle 344) ; Raichu exclu (données 2026.12.25.5)."""

    G6 = ["bw", "b2w2", "xy", "oras", "sm", "usum"]
    CAPS_SM = ["25", "25-original-cap", "25-hoenn-cap", "25-sinnoh-cap", "25-unova-cap", "25-kalos-cap", "25-alola-cap"]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def expected(self):
        rows = []
        for g in self.G6:
            rows.append(("647", g, 548))
            if g != "bw":
                rows.append(("647-resolute", g, 548))
            for f in ("648", "648-pirouette"):
                rows.append((f, g, 547))
        for f in self.CAPS_SM:
            rows.append((f, "sm", 344))
        for f in self.CAPS_SM + ["25-partner-cap"]:
            rows.append((f, "usum", 344))
        return rows

    def test_38_tutor_rows(self):
        exp = self.expected()
        self.assertEqual(len(exp), 38)
        for f, g, mv in exp:
            self.assertEqual(self.q("SELECT level, version_id FROM learnset WHERE form_id=? AND game_id=? AND move_id=? AND method_id='tutor'", f, g, mv),
                             [(0, None)], (f, g, mv))
        got = self.q("""SELECT form_id, game_id, move_id FROM learnset WHERE method_id='tutor' AND move_id IN (344, 547, 548)
                        AND game_id IN ('bw','b2w2','xy','oras','sm','usum') AND (form_id IN ('647','647-resolute','648','648-pirouette') OR form_id='25' OR form_id LIKE '25-%')""")
        self.assertEqual(sorted(got), sorted(exp))
        self.assertEqual(self.q("SELECT move_id, COUNT(*) FROM learnset WHERE method_id='tutor' AND ((move_id=548 AND form_id IN ('647','647-resolute')) OR (move_id=547 AND form_id IN ('648','648-pirouette')) OR (move_id=344 AND (form_id='25' OR form_id LIKE '25-%') AND game_id IN ('sm','usum'))) GROUP BY move_id ORDER BY move_id"),
                         [(344, 15), (547, 12), (548, 11)])
        # 647-resolute n'existe pas en bw ; pas de casquette Partenaire en sm
        self.assertEqual(self.one("SELECT COUNT(*) FROM form_game WHERE form_id='647-resolute' AND game_id='bw'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM learnset WHERE form_id='25-partner-cap' AND game_id='sm' AND move_id=344"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM learnset"), 644543)

    def test_raichu_excluded_and_discrepancy(self):
        for f in ("26", "26-alola"):
            for g in ("sm", "usum"):
                self.assertEqual(self.one("SELECT COUNT(*) FROM learnset WHERE form_id=? AND game_id=? AND move_id=344", f, g), 0, (f, g))
            rk = json.dumps([f, "usum", "tutor"], separators=(",", ":"))
            d = self.q("SELECT rule, alternatives, note FROM discrepancy WHERE table_name='learnset' AND row_key=?", rk)
            self.assertEqual(len(d), 1, rk)
            rule, alt, note = d[0]
            self.assertEqual(rule, "majority")
            self.assertEqual([(a["source"], a["extra"]) for a in json.loads(alt)], [("pkhex", [[344, 0]])])
            self.assertIn("Raichu", note)
            self.assertIn("lot 8u", note)
            cits = self.q("""SELECT sd.source_id FROM citation c JOIN source_document sd ON sd.id=c.document_id
                             WHERE c.table_name='learnset' AND c.row_key=? AND c.observed_value='{"tutor_move_excluded":344}' AND c.agrees=1 ORDER BY 1""", rk)
            self.assertEqual(cits, [("bulbapedia",), ("pokepedia",), ("serebii",)])

    def test_provenance_discrepancies_and_no_regression(self):
        exp = self.expected()
        for f, g, mv in exp:
            rk = json.dumps([f, g, "tutor"], separators=(",", ":"))
            self.assertEqual(self.q("SELECT status, update_id FROM verification WHERE table_name='learnset' AND row_key=?", rk), [("majority", 70)], rk)
            d = self.q("SELECT rule, alternatives FROM discrepancy WHERE table_name='learnset' AND row_key=?", rk)
            self.assertEqual(len(d), 1, rk)
            self.assertEqual(d[0][0], "majority")
            alts = json.loads(d[0][1])
            self.assertIn(("pkhex", [[mv, 0]]), [(a["source"], a["missing"]) for a in alts], rk)
            self.assertNotIn("pokeapi", [a["source"] for a in alts], rk)
            srcs = dict(self.q("""SELECT sd.source_id, MAX(c.agrees) FROM citation c JOIN source_document sd ON sd.id=c.document_id
                                  WHERE c.table_name='learnset' AND c.row_key=? GROUP BY 1""", rk))
            for s_ in ("pokeapi", "bulbapedia", "serebii", "pokepedia"):
                self.assertEqual(srcs.get(s_), 1, (rk, s_))
        # écarts : 7 829 → 7 849 (+20 nouveaux ensembles), 20 écarts PokeAPI « extra » réécrits en écart PKHeX, ouverts inchangés
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)  # 7849 until lot 8v (+74 noms d'objets PKHeX/PokeAPI)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE note LIKE 'lot 8u : PKHeX (EnhancedTutor) autorise%'"), 2)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE table_name='learnset' AND alternatives LIKE '%\"pokeapi\"%' AND alternatives LIKE '%[[344,0]%'"), 0)
        # aucune régression sur les lots précédents
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release"), 4174)  # lot 9g : +11
        self.assertEqual(self.one("SELECT COUNT(*) FROM learnset WHERE game_id='oras' AND method_id='tutor' AND move_id IN (214, 355, 399)"), 0)

    def test_version_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=70"), [("2026.12.25.5", "1.12.0", 70)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=70").startswith("Lot 8u"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertGreaterEqual(idx["data_version"], "2026.12.25.5")
        for fid, g, mv in (("647", "bw", 548), ("647-resolute", "usum", 548), ("648", "xy", 547), ("648-pirouette", "oras", 547), ("25", "sm", 344), ("25-partner-cap", "usum", 344)):
            ls = json.loads((API / "learnset" / f"{fid}.json").read_text("utf-8"))
            self.assertIn([mv, 0], ls["games"][g]["tutor"], (fid, g, mv))
        for fid in ("26", "26-alola"):
            ls = json.loads((API / "learnset" / f"{fid}.json").read_text("utf-8"))
            for g in ("sm", "usum"):
                self.assertNotIn([344, 0], ls["games"].get(g, {}).get("tutor", []), (fid, g))


class Phase8vSvItems(unittest.TestCase):
    """Lot 8v : chantier objets jeu par jeu, lot #1 : tous les objets du sac d'Écarlate / Violet (sv, DLC inclus).
    Sac PKHeX SV = 1 113 index → 1 103 objets (10 doublons d'état fusionnés) ; item 318 → 1 226 (+908 : 815 ids PokeAPI + 93 hors PokeAPI,
    ids 10000 + index PKHeX) ; item_game 173 → 1 276 (+1 103 sv) ; 74 écarts de noms PKHeX / PokeAPI consignés (règle game-data, clos).
    Données 2026.12.25.6."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id > 2279 AND id < 10000"), 0)
        self.assertEqual(self.one("SELECT MIN(id) FROM item WHERE id >= 10000"), 10007)  # 11808 jusqu’au lot 9x ; 10152 depuis le lot 9y ; 10115 depuis le lot 9z
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)  # 318 existants + 815 ids PokeAPI
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12417"), [("simple-chairs", "picnic")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12549"), [("stellar-tera-shard", "tera-shard")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=2279"), [("roseli-berry", "type-protection")])
        # noms en 10 langues pour chaque objet, sans suffixe d'état « (1) » / « (2) »
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name' AND NOT (language_id='fr' AND CAST(entity_id AS INTEGER) BETWEEN 11787 AND 11807) AND (text LIKE '%(1)' OR text LIKE '%(2)')"), 0)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='1658' AND field='name' AND language_id='fr'"), "Rênes de l’Unité")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='12417' AND field='name' AND language_id='fr'"), "Sièges Simples")
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"), [("*", "game-data", 2436)])
        # external_id : game-index + slug pour chaque objet
        self.assertEqual(self.q("SELECT system, COUNT(*) FROM external_id WHERE entity_type='item' GROUP BY 1 ORDER BY 1"),
                         [("game-index", 2436), ("slug", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)  # 10 741 + 2 × 908

    def test_item_game_sv(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv'"), 1103)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv' AND item_id >= 10000"), 93)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='sv'"), 1103)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv' AND price IS NOT NULL"), 11)
        self.assertEqual(self.q("SELECT price FROM item_game WHERE item_id=17 AND game_id='sv'"), [(None,)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='sv' GROUP BY 1"))
        self.assertEqual(pockets, {"material": 260, "other": 257, "machine": 230, "picnic": 162, "event": 61, "berry": 53,
                                   "balls": 28, "medicine": 27, "treasure": 16, "battle": 9})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv' AND json_extract(extra, '$.unreleased') = 1"), 19)
        # doublons d'état fusionnés : 10 index alternatifs sur 10 objets
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='sv' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        self.assertEqual(len(alt), 10)
        self.assertEqual(sum(len(json.loads(e)["alt_game_indices"]) for _, _, e in alt), 10)
        self.assertEqual([(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt if i in (671, 1658)],
                         [(671, 628, [629]), (1658, 1590, [1591])])
        # Baie Selro : index PKHeX 686 → 2279 (déjà en base, ligne champions inchangée)
        self.assertEqual(self.q("SELECT game_id, game_index, price, extra FROM item_game WHERE item_id=2279 ORDER BY game_id"),
                         [("bdsp", 686, None, '{"pocket":"berry"}'), ("champions", None, 400, '{"currency":"VP"}'), ("oras", 686, None, '{"pocket":"berry"}'), ("sm", 686, None, '{"pocket":"berry"}'), ("sv", 686, None, '{"pocket":"berry"}'), ("sw", 686, None, '{"pocket":"berry"}'), ("usum", 686, None, '{"pocket":"berry"}'), ("xy", 686, None, '{"pocket":"berry"}'), ("za", 686, None, '{"pocket":"berry"}')])
        # aucune régression sur les 173 lignes champions
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions'"), 173)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions' AND price IS NOT NULL"), 154)
        self.assertEqual(self.q("SELECT price, extra FROM item_game WHERE item_id=1699 AND game_id='champions'"), [(700, '{"currency":"VP"}')])
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item_game' AND status='game-data' GROUP BY 1, 2"),
                         [("*", "game-data", 9850), ("extra", "game-data", 8)])

    def test_discrepancies_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=71"), 74)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=71 AND table_name='translation' AND rule='game-data'"), 74)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)  # 78 043 + 141 (lot 8w)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=71"), [("2026.12.25.6", "1.12.0", 71)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=71").startswith("Lot 8v"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        self.assertEqual(sum(1 for e in ilist if e["id"] >= 10000), 340)
        potion = json.loads((API / "item" / "17.json").read_text("utf-8"))
        self.assertEqual((potion["slug"], potion["games"]["sv"]["game_index"], potion["games"]["sv"]["extra"]["pocket"]), ("potion", 17, "medicine"))
        self.assertEqual(len(potion["names"]), 10)
        chairs = json.loads((API / "item" / "12417.json").read_text("utf-8"))
        self.assertEqual((chairs["slug"], chairs["names"]["fr"], chairs["games"]["sv"]["game_index"], chairs["games"]["sv"]["extra"]["pocket"]),
                         ("simple-chairs", "Sièges Simples", 2417, "picnic"))
        self.assertEqual(chairs["aliases"]["game-index"], "2417")
        roseli = json.loads((API / "item" / "2279.json").read_text("utf-8"))
        self.assertEqual((roseli["games"]["sv"]["game_index"], roseli["games"]["champions"]["price"]), (686, 400))
        reins = json.loads((API / "item" / "1658.json").read_text("utf-8"))
        self.assertEqual(reins["games"]["sv"]["extra"]["alt_game_indices"], [1591])


class Phase8wLocationsAndGifts(unittest.TestCase):
    """Lot 8w (Lot A lieux/rencontres) :
    - 6 lieux sans FR complétés depuis PKHeX locations.json (+101 traductions ; 0 lieu sans FR ni EN) ;
    - cadeaux / starters / Casino rb (+56) et y (+10) dans encounter (method_id='gift'), niveaux Casino exacts par version
      (PokeAPI encounters.csv) et 5 écarts PKHeX consignés (règle game-data) ;
    - cadeaux / missions spéciales Légendes Z-A (+19 za, +4 zadlc), +2 lieux (lumiose-museum 30029, quasartico-inc 30035,
      10 langues chacun depuis text_za_30000_*.txt) et +8 couples location_game.
    Données 2026.12.25.7."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_six_locations_and_invariant(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM location"), 904)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_area"), 1127)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_game"), 1658)
        # Invariant : 0 lieu sans fr ni en (générique game_id IS NULL)
        for lang in ("fr", "en"):
            missing = self.q("""SELECT l.id FROM location l WHERE NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location' AND t.entity_id=l.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        expected_fr = {
            "alola-route-1": "Route 1",
            "accumula-town": "Arabelle",
            "malie-city": "Malié",
            "royal-avenue": "Rue du Dôme Royal",
            "birth-island": "Île Aurore",
            "navel-rock": "Roc Nombri",
        }
        for lid, fr in expected_fr.items():
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='fr' AND game_id IS NULL", lid), fr)
        # Aucun tag de version ni suffixe parenthésé résiduel sur ces 6 lieux
        self.assertEqual(self.one("""SELECT COUNT(*) FROM translation WHERE entity_type='location' AND field='name'
            AND entity_id IN ('alola-route-1','birth-island','navel-rock')
            AND (text LIKE '%(%' OR text LIKE '%)%')"""), 0)
        # birth-island et navel-rock conservent en/ja et gagnent de/es/fr/it (6 langues × 3 portées = 18 lignes chacun)
        for lid in ("birth-island", "navel-rock"):
            self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id=? AND field='name'", lid), 18)

    def test_rby_gifts(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        # rb : 12 fossiles existants + 56 nouveaux = 68 ; y : 6 existants + 10 nouveaux = 16
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='rb' AND e.method_id='gift'"), 68)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='y' AND e.method_id='gift'"), 18)  # lot 9b : +2 Casino Jaune (Abra, Porygon)
        # Porygon 137 : absent des cadeaux Jaune au lot 8w, ajouté au Casino par le lot 9b (niv. 26)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='yellow' AND method_id='gift' AND form_id='137'"), 1)
        # Niveaux Casino exacts par version
        red_cas = dict(self.q("SELECT form_id, min_level FROM encounter WHERE version_id='red' AND area_id='celadon-city' AND method_id='gift'"))
        blue_cas = dict(self.q("SELECT form_id, min_level FROM encounter WHERE version_id='blue' AND area_id='celadon-city' AND method_id='gift'"))
        yel_cas = dict(self.q("SELECT form_id, min_level FROM encounter WHERE version_id='yellow' AND area_id='celadon-city' AND method_id='gift'"))
        self.assertEqual(red_cas, {"30": 17, "35": 8, "63": 9, "123": 25, "133": 25, "137": 26, "147": 18})
        self.assertEqual(blue_cas, {"33": 17, "35": 12, "63": 6, "127": 20, "133": 25, "137": 18, "147": 24})
        self.assertEqual(yel_cas, {"37": 18, "40": 22, "63": 15, "123": 30, "127": 30, "133": 25, "137": 26})  # lot 9b : +Abra, +Porygon
        # 5 écarts Casino clos en game-data
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=72 AND table_name='encounter' AND rule='game-data'"), 4)  # lot 9b : écart celadon-city/yellow/gift réécrit (id 9986, ouvert en 77)

    def test_za_locations_and_gifts(self):
        # 2 nouveaux lieux en 10 langues
        for lid, fr, en, g in (("lumiose-museum", "Musée d’Illumis", "Lumiose Museum", "za"),
                               ("quasartico-inc", "Société Quazar", "Quasartico Inc.", "zadlc")):
            self.assertEqual(self.q("SELECT region_id, pokeapi_id FROM location WHERE id=?", lid), [("kalos", None)])
            self.assertEqual(self.one("SELECT COUNT(*) FROM location_game WHERE location_id=? AND game_id=?", lid, g), 1)
            self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND game_id IS NULL", lid), 10)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='fr' AND game_id IS NULL", lid), fr)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='en' AND game_id IS NULL", lid), en)
        # Couples location_game ajoutés
        for lid, g in (("lumiose-city", "za"), ("rouge-sector-1", "zadlc"), ("saffron-city", "rb"), ("kanto-route-4", "y")):
            self.assertEqual(self.one("SELECT COUNT(*) FROM location_game WHERE location_id=? AND game_id=?", lid, g), 1)
        # za : 1 existant (656) + 19 nouveaux = 20 ; zadlc : 4 nouveaux
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='legends-za' AND method_id='gift'"), 20)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='mega-dimension' AND method_id='gift'"), 4)
        # Fossiles ZA : 1 ligne niv.20 non shiny-locked + 1 ligne niv.35 alpha pour 142, 696, 698
        for fid in ("142", "696", "698"):
            self.assertEqual(
                self.q("SELECT min_level, is_alpha, shiny_locked FROM encounter WHERE version_id='legends-za' AND area_id='pokemon-research-lab' AND method_id='gift' AND form_id=? ORDER BY min_level", fid),
                [(20, 0, 0), (35, 1, 0)], fid
            )
        # Spot-checks ZA / ZADLC
        self.assertEqual(self.q("SELECT area_id, min_level, shiny_locked FROM encounter WHERE version_id='legends-za' AND method_id='gift' AND form_id='670-eternal'"), [("lumiose-city", 72, 1)])
        self.assertEqual(self.q("SELECT area_id, min_level, shiny_locked FROM encounter WHERE version_id='legends-za' AND method_id='gift' AND form_id='665-marine'"), [("lumiose-museum", 9, 1)])
        self.assertEqual(self.q("SELECT area_id, min_level, shiny_locked FROM encounter WHERE version_id='mega-dimension' AND method_id='gift' AND form_id='801'"), [("quasartico-inc", 80, 1)])

    def test_version_discrepancies_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=72"), [("2026.12.25.7", "1.12.0", 72)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=72").startswith("Lot 8w"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["locations"], idx["counts"]["encounters"], idx["counts"]["translations"]), (904, 73415, 91108))
        eevee = json.loads((API / "pokemon" / "133" / "locations.json").read_text("utf-8"))
        self.assertTrue(any(e["location"] == "celadon-city" and e["method"] == "gift" and e["min_level"] == 25 for e in eevee["forms"]["133"]["red"]["encounters"]))
        magearna = json.loads((API / "pokemon" / "801" / "locations.json").read_text("utf-8"))
        self.assertTrue(any(e["location"] == "quasartico-inc" and e["method"] == "gift" and e["min_level"] == 80 for e in magearna["forms"]["801"]["mega-dimension"]["encounters"]))


class Phase8xNpcTrades(unittest.TestCase):
    """Lot 8x (Lot B lieux/rencontres) :
    Échanges PNJ (method_id='npc-trade') dans encounter pour :
    - lgpe (+16 : 10 formes d'Alola, dont 6 communes + 2 exclusives par version) ;
    - sm (+2 : 75-alola à tapu-village, niv. 32 ; écart PokeAPI consigné) ;
    - b2w2 (+34 : 17 formes Yancy / Curtis à nimbasa-city, niv. 50) ;
    - za (+4 : 214, 447, 79-galar, 26-alola) et zadlc (+1 : 233 à bleu-sector-6) ;
    - svdisk (+60 : 30 échanges Club de la Ligue à blueberry-academy, dont 522 chromatique garanti).
    +5 nouveaux lieux en langues officielles PKHeX (+88 traductions, +9 location_game, 0 lieu sans FR/EN).
    Données 2026.12.25.8."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_locations_and_invariants(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM location"), 904)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_area"), 1127)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_game"), 1658)
        for lang in ("fr", "en"):
            missing = self.q("""SELECT l.id FROM location l WHERE NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location' AND t.entity_id=l.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        expected = [
            ("lavender-town",     "kanto",     "lgpe",   "Lavanville",       "Lavender Town",     9),
            ("indigo-plateau",    "kanto",     "lgpe",   "Plateau Indigo",   "Indigo Plateau",    9),
            ("nimbasa-city",      "unova",     "b2w2",   "Méanville",        "Nimbasa City",      7),
            ("passage-du-palais", "kalos",     "za",     "Passage du Palais","Passage du Palais", 10),
            ("blueberry-academy", "blueberry", "svdisk", "Institut Myrtille","Blueberry Academy", 9),
        ]
        for lid, reg, g, fr, en, nlang in expected:
            self.assertEqual(self.q("SELECT region_id FROM location WHERE id=?", lid), [(reg,)])
            self.assertEqual(self.one("SELECT COUNT(*) FROM location_game WHERE location_id=? AND game_id=?", lid, g), 1)
            self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND game_id IS NULL", lid), nlang)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='fr' AND game_id IS NULL", lid), fr)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='en' AND game_id IS NULL", lid), en)
        for lid, g in (("celadon-city", "lgpe"), ("fuchsia-city", "lgpe"), ("quasartico-inc", "za"), ("bleu-sector-6", "zadlc")):
            self.assertEqual(self.one("SELECT COUNT(*) FROM location_game WHERE location_id=? AND game_id=?", lid, g), 1)

    def test_npc_trades_by_game(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        counts = {
            "lgpe": 16,
            "sm": 14,      # 12 existants + 2 (75-alola)
            "b2w2": 46,    # 12 existants + 34 (Yancy/Curtis)
            "za": 4,
            "zadlc": 1,
            "svdisk": 60,
        }
        for g, expected_n in counts.items():
            got = self.one("SELECT COUNT(*) FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id=? AND e.method_id='npc-trade'", g)
            self.assertEqual(got, expected_n, g)
        # LGPE exclusives
        self.assertEqual(self.q("SELECT form_id, area_id, min_level, shiny_locked FROM encounter WHERE version_id='lets-go-pikachu' AND method_id='npc-trade' AND form_id IN ('27-alola','88-alola','37-alola','52-alola') ORDER BY form_id"),
                         [("27-alola", "celadon-city", 27, 0), ("88-alola", "cinnabar-island", 44, 0)])
        self.assertEqual(self.q("SELECT form_id, area_id, min_level, shiny_locked FROM encounter WHERE version_id='lets-go-eevee' AND method_id='npc-trade' AND form_id IN ('27-alola','88-alola','37-alola','52-alola') ORDER BY form_id"),
                         [("37-alola", "celadon-city", 27, 0), ("52-alola", "cinnabar-island", 44, 0)])
        # SM 75-alola
        self.assertEqual(self.q("SELECT version_id, area_id, min_level, shiny_locked FROM encounter WHERE form_id='75-alola' AND method_id='npc-trade' ORDER BY version_id"),
                         [("moon", "tapu-village", 32, 1), ("sun", "tapu-village", 32, 1)])
        # B2W2 Yancy / Curtis (17 formes par version à nimbasa-city niv. 50)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='black-2' AND area_id='nimbasa-city' AND method_id='npc-trade' AND min_level=50"), 17)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='white-2' AND area_id='nimbasa-city' AND method_id='npc-trade' AND min_level=50"), 17)
        # ZA / ZADLC spot-checks
        self.assertEqual(self.q("SELECT form_id, version_id, area_id, min_level, shiny_locked FROM encounter WHERE version_id IN ('legends-za','mega-dimension') AND method_id='npc-trade' ORDER BY form_id"),
                         [("214", "legends-za", "passage-du-palais", 12, 1),
                          ("233", "mega-dimension", "bleu-sector-6", 50, 1),
                          ("26-alola", "legends-za", "quasartico-inc", 64, 1),
                          ("447", "legends-za", "academie-etoile", 25, 1),
                          ("79-galar", "legends-za", "south-boulevard", 30, 1)])
        # SVDISK : 30 par version à blueberry-academy, dont 522 shiny always (shiny_locked=0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='the-indigo-disk-scarlet' AND area_id='blueberry-academy' AND method_id='npc-trade'"), 30)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='the-indigo-disk-violet' AND area_id='blueberry-academy' AND method_id='npc-trade'"), 30)
        self.assertEqual(self.q("SELECT version_id, min_level, shiny_locked, extra FROM encounter WHERE form_id='522' AND area_id='blueberry-academy' AND method_id='npc-trade' ORDER BY version_id"),
                         [("the-indigo-disk-scarlet", 20, 0, '{"placement":"pkhex+wikis","shiny":"always","sub_location":"league-club-room"}'),
                          ("the-indigo-disk-violet", 20, 0, '{"placement":"pkhex+wikis","shiny":"always","sub_location":"league-club-room"}')])

    def test_version_discrepancies_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=73"), 4)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=73"), [("2026.12.25.8", "1.12.0", 73)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=73").startswith("Lot 8x"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["locations"], idx["counts"]["encounters"], idx["counts"]["translations"]), (904, 73415, 91108))
        raichu = json.loads((API / "pokemon" / "26" / "locations.json").read_text("utf-8"))
        self.assertTrue(any(e["location"] == "quasartico-inc" and e["method"] == "npc-trade" and e["min_level"] == 64 for e in raichu["forms"]["26-alola"]["legends-za"]["encounters"]))
        self.assertTrue(any(e["location"] == "saffron-city" and e["method"] == "npc-trade" and e["min_level"] == 30 for e in raichu["forms"]["26-alola"]["lets-go-pikachu"]["encounters"]))
        blitzle = json.loads((API / "pokemon" / "522" / "locations.json").read_text("utf-8"))
        self.assertTrue(any(e["location"] == "blueberry-academy" and e["method"] == "npc-trade" and e["min_level"] == 20 for e in blitzle["forms"]["522"]["the-indigo-disk-scarlet"]["encounters"]))


class Phase8yRoamersAndGiftEggs(unittest.TestCase):
    """Lot 8y (Lot C lieux/rencontres, 100 % cache) :
    - Méthode 'roaming' ajoutée dans encounter_method (30 -> 31, sans migration de schéma) ;
    - 5 lieux régionaux fuyards (roaming-kanto, roaming-johto, roaming-hoenn, roaming-sinnoh, roaming-unova)
      avec 36 traductions couvrant game_language (+13 couples location_game, 0 lieu sans FR/EN) ;
    - +39 rencontres roaming couvrant les 23 gabarits IsRoaming PKHeX (gs, c, frlg, rs, e, dp, pt, hgss, bw, bdsp)
      avec 2 écarts clos game-data sur hgss Latias/Latios (Kanto PKHeX vs Johto PokeAPI) ;
    - +41 rencontres gift-egg manquantes (rs, e, frlg, dp, pt, hgss, bw, b2w2, oras, sm, usum, bdsp, svmask ;
      total gift-egg = 51 avec les 10 existantes de gs/c).
    Données 2026.12.25.9."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, a)[0][0] if False else self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_method_locations_and_translations(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter_method"), 31)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter_method WHERE id='roaming'"), 1)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location"), 904)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_area"), 1127)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_game"), 1658)
        for lang in ("fr", "en"):
            missing = self.q("""SELECT l.id FROM location l WHERE NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location' AND t.entity_id=l.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        expected = [
            ("roaming-kanto",  "kanto",  "Sillonnant Kanto",  "Roaming Kanto",   7),
            ("roaming-johto",  "johto",  "Sillonnant Johto",  "Roaming Johto",   7),
            ("roaming-hoenn",  "hoenn",  "Sillonnant Hoenn",  "Roaming Hoenn",   6),
            ("roaming-sinnoh", "sinnoh", "Sillonnant Sinnoh", "Roaming Sinnoh",  9),
            ("roaming-unova",  "unova",  "Unys (Sillonnant)", "Unova (Roaming)", 7),
        ]
        for lid, reg, fr, en, nlang in expected:
            self.assertEqual(self.q("SELECT region_id FROM location WHERE id=?", lid), [(reg,)])
            self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND game_id IS NULL", lid), nlang)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='fr' AND game_id IS NULL", lid), fr)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='en' AND game_id IS NULL", lid), en)
        for lid, g in (("lavaridge-town", "rs"), ("lavaridge-town", "e"), ("roaming-kanto", "hgss"), ("roaming-unova", "bw"), ("roaming-sinnoh", "bdsp")):
            self.assertEqual(self.one("SELECT COUNT(*) FROM location_game WHERE location_id=? AND game_id=?", lid, g), 1)

    def test_roaming_encounters(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE method_id='roaming'"), 39)
        by_game = dict(self.q("SELECT v.game_id, COUNT(*) FROM encounter e JOIN version v ON v.id=e.version_id WHERE e.method_id='roaming' GROUP BY v.game_id"))
        self.assertEqual(by_game, {"bdsp": 4, "bw": 2, "c": 2, "dp": 4, "e": 2, "frlg": 6, "gs": 6, "hgss": 6, "pt": 5, "rs": 2})
        # HGSS Latias / Latios sillonnent Kanto (PKHeX Location=149)
        self.assertEqual(self.q("SELECT form_id, version_id, area_id, min_level, shiny_locked FROM encounter WHERE method_id='roaming' AND form_id IN ('380','381') AND version_id IN ('heartgold','soulsilver') ORDER BY form_id"),
                         [("380", "heartgold", "roaming-kanto", 35, 0), ("381", "soulsilver", "roaming-kanto", 35, 0)])
        # Platinum Articuno / Zapdos / Moltres niv. 60 + Mesprit / Cresselia niv. 50
        self.assertEqual(self.q("SELECT form_id, area_id, min_level FROM encounter WHERE method_id='roaming' AND version_id='platinum' ORDER BY form_id"),
                         [("144", "roaming-sinnoh", 60), ("145", "roaming-sinnoh", 60), ("146", "roaming-sinnoh", 60),
                          ("481", "roaming-sinnoh", 50), ("488", "roaming-sinnoh", 50)])
        # BW Tornadus / Thundurus
        self.assertEqual(self.q("SELECT form_id, version_id, area_id, min_level FROM encounter WHERE method_id='roaming' AND version_id IN ('black','white') ORDER BY form_id"),
                         [("641", "black", "roaming-unova", 40), ("642", "white", "roaming-unova", 40)])

    def test_gift_egg_encounters(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE method_id='gift-egg'"), 51)
        by_game = dict(self.q("SELECT v.game_id, COUNT(*) FROM encounter e JOIN version v ON v.id=e.version_id WHERE e.method_id='gift-egg' GROUP BY v.game_id"))
        self.assertEqual(by_game, {
            "b2w2": 2, "bdsp": 4, "bw": 2, "c": 8, "dp": 4, "e": 1, "frlg": 2,
            "gs": 2, "hgss": 8, "oras": 4, "pt": 2, "rs": 2, "sm": 2, "svmask": 6, "usum": 2,
        })
        # Spot-checks clés : Togepi (frlg/pt/hgss/oras), Wynaut (rs/e/oras), Riolu (dp/pt/bdsp), Happiny (dp/b2w2/bdsp), Larvesta (bw), Eevee (sm/usum), Jacq (svmask shiny_locked=1)
        self.assertEqual(self.q("SELECT version_id, area_id, min_level FROM encounter WHERE method_id='gift-egg' AND form_id='175' AND version_id IN ('firered','platinum','heartgold','omega-ruby') ORDER BY version_id"),
                         [("firered", "water-labyrinth", 5), ("heartgold", "violet-city", 1), ("omega-ruby", "lavaridge-town", 1), ("platinum", "eterna-city", 1)])
        self.assertEqual(self.q("SELECT version_id, area_id, min_level FROM encounter WHERE method_id='gift-egg' AND form_id='440' ORDER BY version_id"),
                         [("black-2", "nacrene-city", 1), ("brilliant-diamond", "hearthome-city", 1), ("diamond", "hearthome-city", 1),
                          ("pearl", "hearthome-city", 1), ("shining-pearl", "hearthome-city", 1), ("white-2", "nacrene-city", 1)])
        self.assertEqual(self.q("SELECT form_id, area_id, min_level, shiny_locked FROM encounter WHERE method_id='gift-egg' AND version_id='the-teal-mask-scarlet' ORDER BY form_id"),
                         [("387", "revelers-road", 1, 1), ("390", "revelers-road", 1, 1), ("393", "revelers-road", 1, 1)])

    def test_version_discrepancies_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=74"), 2)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=74"), [("2026.12.25.9", "1.12.0", 74)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=74").startswith("Lot 8y"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["locations"], idx["counts"]["encounters"], idx["counts"]["translations"]), (904, 73415, 91108))
        raikou = json.loads((API / "pokemon" / "243" / "locations.json").read_text("utf-8"))
        self.assertTrue(any(e["location"] == "roaming-johto" and e["method"] == "roaming" and e["min_level"] == 40 for e in raikou["forms"]["243"]["gold"]["encounters"]))
        self.assertTrue(any(e["location"] == "roaming-kanto" and e["method"] == "roaming" and e["min_level"] == 50 for e in raikou["forms"]["243"]["firered"]["encounters"]))
        riolu = json.loads((API / "pokemon" / "447" / "locations.json").read_text("utf-8"))
        self.assertTrue(any(e["location"] == "iron-island" and e["method"] == "gift-egg" and e["min_level"] == 1 for e in riolu["forms"]["447"]["diamond"]["encounters"]))
        self.assertTrue(any(e["location"] == "iron-island" and e["method"] == "gift-egg" and e["min_level"] == 1 for e in riolu["forms"]["447"]["brilliant-diamond"]["encounters"]))


class Phase8zGen12Floors(unittest.TestCase):
    """Lot 8z (Option A Lot 1 — lieux multi-étages Gen 1 et Gen 2 : rb, y, gs, c, 100 % cache) :
    - +58 sous-zones location_area (899 -> 957, schéma 1.12.0 inchangé) sur 16 vrais donjons multi-étages ;
    - +174 traductions location_area (FR / EN / DE, 0 sous-zone sans FR ni EN) ;
    - Découpage étage par étage des rencontres sauvages dans rb, y, gs, c (-770 / +1799, net +1029 -> 69 396)
      depuis pret (pokered, pokegold, pokecrystal) recoupés avec PokeAPI (rate_pct 100 % NULL) ;
    - Export API rétrocompatible : champ optionnel 'area' sur les rencontres et 'areas' sur location/{g}.json.
    Données 2026.12.26.1."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / 'pokedata.sqlite')
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_areas_and_translations(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM location'), 904)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area'), 1127)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area WHERE id<>location_id'), 223)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location_area'"), 669)
        for lang in ('fr', 'en', 'de'):
            missing = self.q("""SELECT la.id FROM location_area la WHERE la.id<>la.location_id AND NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location_area' AND t.entity_id=la.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='mt-moon-1f' AND language_id='fr'"), 'Mont Sélénite (RdC)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='mt-moon-b2f' AND language_id='fr'"), 'Mont Sélénite (2e s-sol)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='bell-tower-9f' AND language_id='fr'"), 'Tour Carillon (8e ét.)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='mt-silver-cave-top' AND language_id='fr'"), 'Mont Argenté (sommet)')

    def test_encounters_and_invariants(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter'), 73415)
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter WHERE rate_pct IS NOT NULL'), 0)
        other_games = self.q("""SELECT DISTINCT v.game_id FROM encounter e
            JOIN location_area la ON la.id=e.area_id JOIN version v ON v.id=e.version_id
            WHERE la.id<>la.location_id AND v.game_id NOT IN ('rb','y','gs','c','rs','e','frlg','dp','pt','hgss','bw','b2w2','xy','oras','sm','usum','lgpe','bdsp')""")
        self.assertEqual(other_games, [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='cerulean-cave' AND version_id='red' AND method_id='static' AND form_id='150'"), 1)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='union-cave' AND version_id='crystal' AND method_id='static' AND form_id='131'"), 1)
        self.assertEqual(self.q("SELECT area_id, min_level, max_level FROM encounter WHERE version_id='red' AND form_id='35' AND method_id='walk' ORDER BY area_id"),
                         [('mt-moon-1f', 8, 8), ('mt-moon-b1f', 9, 9), ('mt-moon-b2f', 10, 12)])
        self.assertEqual(self.q("SELECT area_id FROM encounter WHERE version_id='yellow' AND form_id='113' AND method_id='walk' AND area_id LIKE 'cerulean-cave%'"),
                         [('cerulean-cave-b1f',)])
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='crystal' AND form_id='222' AND method_id='good-rod' AND area_id LIKE 'union-cave%'"),
                         [('union-cave-b2f',)])
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='crystal' AND method_id='rock-smash' AND area_id LIKE 'slowpoke-well%'"),
                         [('slowpoke-well-1f',)])
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='gold' AND method_id='headbutt' AND area_id LIKE 'mt-silver-cave%'"),
                         [('mt-silver-cave-outside',)])

    def test_version_and_api_backcompat(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM translation'), 91108)
        self.assertEqual(self.q('SELECT data_version, schema_version, id FROM update_log WHERE id=75'), [('2026.12.26.1', '1.12.0', 75)])
        self.assertTrue(self.one('SELECT trigger FROM update_log WHERE id=75').startswith('Lot 8z'))
        idx = json.loads((API / 'index.json').read_text('utf-8'))
        self.assertEqual(idx['data_version'], '2027.01.01.13')
        self.assertEqual((idx['counts']['locations'], idx['counts']['encounters'], idx['counts']['translations']), (904, 73415, 91108))
        rb = json.loads((API / 'location' / 'rb.json').read_text('utf-8'))
        mm = next(x for x in rb['locations'] if x['id'] == 'mt-moon')
        self.assertEqual(sorted(mm['areas'].keys()), ['mt-moon-1f', 'mt-moon-b1f', 'mt-moon-b2f'])
        self.assertEqual(mm['areas']['mt-moon-1f']['fr'], 'Mont Sélénite (RdC)')
        self.assertTrue(all(e.get('area') in mm['areas'] for e in mm['encounters']['red']))
        p35 = json.loads((API / 'pokemon' / '35' / 'locations.json').read_text('utf-8'))
        red_enc = p35['forms']['35']['red']['encounters']
        self.assertTrue(any(e['location'] == 'mt-moon' and e.get('area') == 'mt-moon-b2f' and e['max_level'] == 12 for e in red_enc))
        self.assertTrue(any(e['location'] == 'celadon-city' and 'area' not in e for e in red_enc))
        sw = json.loads((API / 'location' / 'sw.json').read_text('utf-8'))
        self.assertEqual([x['id'] for x in sw['locations'] if 'areas' in x], [])

class Phase9aGen34Floors(unittest.TestCase):
    """Lot 9a (Option A Lot 2 — lieux multi-étages Gen 3 et Gen 4 : rs, e, frlg, dp, pt, hgss, 100 % cache) :
    - +116 sous-zones location_area (957 -> 1 073, schéma 1.12.0 inchangé) sur 34 vrais donjons multi-étages
      (réutilisation des sous-zones Kanto/Johto du lot 8z) ;
    - +348 traductions location_area (174 -> 522, FR / EN / DE, 0 sous-zone sans FR ni EN) ;
    - Découpage étage par étage des rencontres sauvages dans rs, e, frlg, dp, pt, hgss (-1 182 / +3 267,
      net +2 085 -> 71 481) : pret/pokeheartgold (rang 1 game-data) pour HGSS + PokeAPI (single-source)
      recoupé PKHeX pour rs/e/frlg/dp/pt (Barpau/Feebas sur mt-coronet-b1f, rate_pct 100 % NULL) ;
    - Export API rétrocompatible ('area' et 'areas' sur Gen 3–4, autres jeux inchangés).
    Données 2026.12.26.2."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / 'pokedata.sqlite')
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_areas_and_translations(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM location'), 904)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area'), 1127)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area WHERE id<>location_id'), 223)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location_area'"), 669)
        for lang in ('fr', 'en', 'de'):
            missing = self.q("""SELECT la.id FROM location_area la WHERE la.id<>la.location_id AND NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location_area' AND t.entity_id=la.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        # Vérification des traductions FR clés (dont Grotte Tréfonds et Mont Couronné)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='mt-coronet-b1f' AND language_id='fr'"), 'Mont Couronné (sous-sol)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='shoal-cave-b3f' AND language_id='fr'"), 'Grotte Tréfonds (3e s-sol)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='shoal-cave-low-tide' AND language_id='fr'"), 'Grotte Tréfonds (marée basse)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='bell-tower-10f' AND language_id='fr'"), 'Tour Carillon (9e ét.)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='kanto-victory-road-1-1f' AND language_id='fr'"), 'Route Victoire 1 (RdC)')

    def test_encounters_and_invariants(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter'), 73415)
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter WHERE rate_pct IS NOT NULL'), 0)
        # Aucun jeu hors Gen 1–4 ne pointe vers une sous-zone découpée
        other_games = self.q("""SELECT DISTINCT v.game_id FROM encounter e
            JOIN location_area la ON la.id=e.area_id JOIN version v ON v.id=e.version_id
            WHERE la.id<>la.location_id AND v.game_id NOT IN ('rb','y','gs','c','rs','e','frlg','dp','pt','hgss','bw','b2w2','xy','oras','sm','usum','lgpe','bdsp')""")
        self.assertEqual(other_games, [])
        # Rencontres non sauvages préservées sur la zone de base
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='mt-silver-cave' AND version_id='heartgold' AND method_id='static' AND form_id='146'"), 1)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='iron-island' AND version_id='diamond' AND method_id='gift-egg' AND form_id='447'"), 1)
        # Cas emblématiques : Barpau/Feebas uniquement au sous-sol du Mont Couronné, Stalgamin uniquement au 3e s-sol de la Grotte Tréfonds
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='platinum' AND form_id='349' AND area_id LIKE 'mt-coronet%'"),
                         [('mt-coronet-b1f',)])
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='emerald' AND form_id='361' AND area_id LIKE 'shoal-cave%'"),
                         [('shoal-cave-b3f',)])
        # HGSS : Mt. Silver Cave headbutt sur mountainside (pret/pokeheartgold headbutt.json, game-data)
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='heartgold' AND method_id='headbutt' AND area_id LIKE 'mt-silver-cave%'"),
                         [('mt-silver-cave-mountainside',)])
        # Statuts de vérification honnêtes : game-data pour HGSS, single-source pour Gen 3 & Sinnoh
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('bell-tower-10f','heartgold','walk')"), 'game-data')
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('mt-coronet-b1f','platinum','old-rod')"), 'single-source')

    def test_version_and_api_gen34(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM translation'), 91108)
        self.assertEqual(self.q('SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1'), [('2027.01.01.13', '1.12.0', 108)])
        self.assertTrue(self.one('SELECT trigger FROM update_log WHERE id=76').startswith('Lot 9a'))
        idx = json.loads((API / 'index.json').read_text('utf-8'))
        self.assertEqual(idx['data_version'], '2027.01.01.13')
        self.assertEqual((idx['counts']['locations'], idx['counts']['encounters'], idx['counts']['translations']), (904, 73415, 91108))
        # Exemple API Gen 3 (e.json -> shoal-cave)
        em = json.loads((API / 'location' / 'e.json').read_text('utf-8'))
        sc = next(x for x in em['locations'] if x['id'] == 'shoal-cave')
        self.assertIn('shoal-cave-b3f', sc['areas'])
        self.assertEqual(sc['areas']['shoal-cave-b3f']['fr'], 'Grotte Tréfonds (3e s-sol)')
        self.assertTrue(any(e['form_id'] == '361' and e.get('area') == 'shoal-cave-b3f' for e in sc['encounters']['emerald']))
        # Exemple API Gen 4 (pt.json -> mt-coronet + hgss.json -> bell-tower)
        pt = json.loads((API / 'location' / 'pt.json').read_text('utf-8'))
        mc = next(x for x in pt['locations'] if x['id'] == 'mt-coronet')
        self.assertIn('mt-coronet-b1f', mc['areas'])
        self.assertTrue(any(e['form_id'] == '349' and e.get('area') == 'mt-coronet-b1f' for e in mc['encounters']['platinum']))
        hg = json.loads((API / 'location' / 'hgss.json').read_text('utf-8'))
        bt = next(x for x in hg['locations'] if x['id'] == 'bell-tower')
        self.assertIn('bell-tower-10f', bt['areas'])
        self.assertTrue(all(e.get('area') in bt['areas'] for e in bt['encounters']['heartgold'] if e['method'] == 'walk'))
        # Autres jeux non découpés (ex. oras) : pas de clé 'areas'
        sw = json.loads((API / 'location' / 'sw.json').read_text('utf-8'))
        self.assertEqual([x['id'] for x in sw['locations'] if 'areas' in x], [])


class Phase9bEncountersFixes(unittest.TestCase):
    """Lot 9b (4 correctifs encounters remontés par P-Bec, 100 % cache, schéma 1.12.0 inchangé) :
    - y : Casino de Céladopole, +2 gift (Abra 63 niv. 15, Porygon 137 niv. 26) -> 7 prix ; availability yellow :
      63 +gift, 137 : trade-version-exclusive/transfer remplacés par gift ; écart du groupe réécrit (id 9986) ;
    - xy : 9 échanges PNJ (+18 npc-trade sur x et y), 3 lieux officiels (vaniville-town, santalune-city,
      snowbelle-city) + lieu synthétique kalos-hotels ;
    - sm / usum : Magearna 801 +4 gift niv. 50 shiny_locked sur hauoli-city--shopping-district ;
      Poké Loisir (poke-pelago) +100 gift (25 espèces × 4 versions) ;
    - zadlc : Prismillon, rien à modifier (666-garden en mega-dimension, 666 en legends-za) : non-régression.
    Données 2026.12.26.3."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_yellow_casino_prizes_and_availability(self):
        rows = self.q("SELECT form_id, min_level, max_level, rate_pct FROM encounter WHERE area_id='celadon-city' AND version_id='yellow' AND method_id='gift'")
        self.assertEqual({f: (lo, hi) for f, lo, hi, _ in rows},
                         {"37": (18, 18), "40": (22, 22), "63": (15, 15), "123": (30, 30), "127": (30, 30), "133": (25, 25), "137": (26, 26)})
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(r[3] is None for r in rows))
        # availability yellow : Abra +gift (wild conservé) ; Porygon : gift seul
        self.assertEqual(self.q("SELECT status, detail FROM availability WHERE form_id='63' AND version_id='yellow' ORDER BY status"),
                         [("gift", None), ("wild", None)])
        self.assertEqual(self.q("SELECT status, detail FROM availability WHERE form_id='137' AND version_id='yellow' ORDER BY status"),
                         [("gift", None)])
        # écart du groupe réécrit avec le nouvel id 9986 (ancien 9979 retiré), clos game-data au lot 9b
        self.assertEqual(self.q("SELECT id FROM discrepancy WHERE id=9979"), [])
        d = self.q("SELECT id, rule, opened_update_id, closed_update_id, alternatives FROM discrepancy WHERE table_name='encounter' AND row_key=json_array('celadon-city','yellow','gift')")
        self.assertEqual(len(d), 1)
        self.assertEqual(d[0][:4], (9986, "game-data", 77, 77))
        self.assertIn('["63",15,15,null]', d[0][4].replace(" ", ""))
        self.assertIn('["137",26,26,null]', d[0][4].replace(" ", ""))
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('celadon-city','yellow','gift')"), "game-data")
        # API pokemon/137 et pokemon/63
        pory = json.loads((API / "pokemon" / "137" / "locations.json").read_text("utf-8"))["forms"]["137"]["yellow"]
        self.assertEqual([a["status"] for a in pory["availability"]], ["gift"])
        self.assertTrue(any(e["location"] == "celadon-city" and e["method"] == "gift" and e["min_level"] == 26 for e in pory["encounters"]))
        abra = json.loads((API / "pokemon" / "63" / "locations.json").read_text("utf-8"))["forms"]["63"]["yellow"]
        self.assertIn("gift", [a["status"] for a in abra["availability"]])
        self.assertTrue(any(e["location"] == "celadon-city" and e["method"] == "gift" and e["min_level"] == 15 for e in abra["encounters"]))

    def test_xy_npc_trades_and_kalos_locations(self):
        expected = sorted([
            ("83", 10, "santalune-city"), ("208", 20, "cyllage-city"), ("625", 50, "snowbelle-city"),
            ("650", 5, "vaniville-town"), ("653", 5, "vaniville-town"), ("656", 5, "vaniville-town"),
            ("280", 5, "lumiose-city"), ("129", 5, "kalos-hotels"), ("133", 5, "kalos-hotels"),
        ])
        for v in ("x", "y"):
            got = self.q("SELECT form_id, min_level, area_id, max_level, shiny_locked, rate_pct FROM encounter WHERE version_id=? AND method_id='npc-trade'", v)
            self.assertEqual(sorted((f, lo, a) for f, lo, a, _, _, _ in got), expected, v)
            self.assertTrue(all(lo == hi and sl == 1 and rp is None for _, lo, _, hi, sl, rp in got), v)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter e JOIN version v ON v.id=e.version_id WHERE v.game_id='xy' AND e.method_id='npc-trade'"), 18)
        # 4 nouveaux lieux Kalos
        for lid, pid, fr, en, ntr in (("vaniville-town", 587, "Bourg Croquis", "Vaniville Town", 14),
                                     ("santalune-city", 596, "Neuvartault", "Santalune City", 14),
                                     ("snowbelle-city", 649, "Auffrac-les-Congères", "Snowbelle City", 14),
                                     ("kalos-hotels", None, "Hôtels de Kalos", "Kalos Hotels", 6)):
            self.assertEqual(self.q("SELECT region_id, pokeapi_id FROM location WHERE id=?", lid), [("kalos", pid)], lid)
            self.assertEqual(self.q("SELECT location_id FROM location_area WHERE id=?", lid), [(lid,)], lid)
            self.assertEqual(self.q("SELECT game_id FROM location_game WHERE location_id=?", lid), [("xy",)], lid)
            self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id=? AND field='name'", lid), ntr, lid)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='fr' AND game_id IS NULL", lid), fr)
            self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location' AND entity_id=? AND field='name' AND language_id='en' AND game_id IS NULL", lid), en)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id='kalos-hotels' AND is_official<>0"), 0)
        steelix = json.loads((API / "pokemon" / "208" / "locations.json").read_text("utf-8"))["forms"]["208"]
        for v in ("x", "y"):
            self.assertTrue(any(e["location"] == "cyllage-city" and e["method"] == "npc-trade" and e["min_level"] == 20 for e in steelix[v]["encounters"]), v)
        xy = {l["id"]: l for l in json.loads((API / "location" / "xy.json").read_text("utf-8"))["locations"]}
        self.assertEqual(xy["kalos-hotels"]["names"]["fr"], "Hôtels de Kalos")
        self.assertEqual(sorted(e["form_id"] for e in xy["vaniville-town"]["encounters"]["x"] if e["method"] == "npc-trade"), ["650", "653", "656"])

    def test_magearna_sm_usum(self):
        self.assertEqual(self.q("SELECT version_id, area_id, min_level, max_level, shiny_locked, rate_pct FROM encounter WHERE form_id='801' AND version_id IN ('sun','moon','ultra-sun','ultra-moon') ORDER BY version_id"),
                         [(v, "hauoli-city--shopping-district", 50, 50, 1, None) for v in ("moon", "sun", "ultra-moon", "ultra-sun")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE form_id='801' AND area_id='hauoli-city--shopping-district' AND method_id='gift'"), 4)
        mag = json.loads((API / "pokemon" / "801" / "locations.json").read_text("utf-8"))["forms"]["801"]
        for v in ("sun", "moon", "ultra-sun", "ultra-moon"):
            self.assertEqual([e for e in mag[v]["encounters"] if e["method"] == "gift"],
                             [{"location": "hauoli-city--shopping-district", "max_level": 50, "method": "gift", "min_level": 50, "shiny_locked": True}], v)

    def test_poke_pelago(self):
        self.assertEqual(self.q("SELECT region_id, pokeapi_id FROM location WHERE id='poke-pelago'"), [("alola", 1052)])
        self.assertEqual(self.q("SELECT game_id FROM location_game WHERE location_id='poke-pelago' ORDER BY game_id"), [("sm",), ("usum",)])
        self.assertEqual(self.q("SELECT version_id, COUNT(*) FROM encounter WHERE area_id='poke-pelago' AND method_id='gift' GROUP BY version_id ORDER BY version_id"),
                         [("moon", 25), ("sun", 25), ("ultra-moon", 25), ("ultra-sun", 25)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='poke-pelago'"), 100)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='poke-pelago' AND rate_pct IS NOT NULL"), 0)
        # exclusivités de version
        sp = lambda v: {r[0] for r in self.q("SELECT form_id FROM encounter WHERE area_id='poke-pelago' AND version_id=?", v)}
        self.assertIn("627", sp("sun")); self.assertNotIn("627", sp("moon"))
        self.assertIn("629", sp("moon")); self.assertNotIn("629", sp("sun"))
        self.assertIn("228", sp("ultra-sun")); self.assertNotIn("228", sp("ultra-moon"))
        self.assertIn("309", sp("ultra-moon")); self.assertNotIn("309", sp("ultra-sun"))
        # traductions : 9 langues × (générique + sm + usum) = 27
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location' AND entity_id='poke-pelago' AND field='name'"), 27)
        for g in (None, "sm", "usum"):
            for lang, txt in (("fr", "Poké Loisir"), ("en", "Poké Pelago"), ("de", "Pokémon-Resort")):
                self.assertEqual(self.q("SELECT text FROM translation WHERE entity_type='location' AND entity_id='poke-pelago' AND field='name' AND language_id=? AND game_id IS ?", lang, g), [(txt,)], (g, lang))
        for g, vers in (("sm", ("sun", "moon")), ("usum", ("ultra-sun", "ultra-moon"))):
            loc = {l["id"]: l for l in json.loads((API / "location" / f"{g}.json").read_text("utf-8"))["locations"]}
            self.assertEqual(loc["poke-pelago"]["names"]["fr"], "Poké Loisir")
            for v in vers:
                self.assertEqual(len(loc["poke-pelago"]["encounters"][v]), 25, v)
        ruff = json.loads((API / "pokemon" / "627" / "locations.json").read_text("utf-8"))["forms"]["627"]
        self.assertTrue(any(e["location"] == "poke-pelago" and e["method"] == "gift" for e in ruff["sun"]["encounters"]))
        self.assertFalse(any(e["location"] == "poke-pelago" for e in ruff["moon"]["encounters"]))

    def test_vivillon_zadlc_no_regression(self):
        self.assertEqual(self.q("SELECT version_id, area_id, method_id, min_level, max_level FROM encounter WHERE form_id='666-garden' AND version_id='mega-dimension' ORDER BY min_level"),
                         [("mega-dimension", "hyperspace-lumiose", "wild", 15, 17), ("mega-dimension", "hyperspace-lumiose", "wild", 24, 26)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE form_id='666' AND version_id='legends-za'"), 10)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE form_id='666' AND version_id='mega-dimension'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE form_id='666-garden' AND version_id='legends-za'"), 0)
        loc = json.loads((API / "pokemon" / "666" / "locations.json").read_text("utf-8"))["forms"]
        self.assertEqual(len(loc["666"]["legends-za"]["encounters"]), 10)
        self.assertEqual(sorted((e["location"], e["min_level"]) for e in loc["666-garden"]["mega-dimension"]["encounters"]),
                         [("hyperspace-lumiose", 15), ("hyperspace-lumiose", 24)])

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("PRAGMA integrity_check"), "ok")
        self.assertEqual(self.q("PRAGMA foreign_key_check"), [])
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE rate_pct IS NOT NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location"), 904)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_area"), 1127)
        self.assertEqual(self.one("SELECT COUNT(*) FROM location_game"), 1658)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id WHERE system='pokedex-legacy'"), 546)
        for lang in ("fr", "en"):
            missing = self.q("""SELECT l.id FROM location l WHERE NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location' AND t.entity_id=l.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"), [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=77").startswith("Lot 9b"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["locations"], idx["counts"]["encounters"], idx["counts"]["translations"]), (904, 73415, 91108))
        dl = json.loads((API / "download.json").read_text("utf-8"))
        self.assertEqual(dl["data_version"], "2027.01.01.13")
        self.assertTrue(dl["url"].endswith("/data-2027.01.01.13/pokedata-2027.01.01.13.sqlite.gz"))


class Phase9cFloorsGen56(unittest.TestCase):
    """Lot 9c (Option A Lot 3 — lieux multi-étages Gen 5 et Gen 6 : bw, b2w2, xy, oras, 100 % cache) :
    - +37 sous-zones location_area (1 078 -> 1 115, 30 réutilisées dont 28 Hoenn du lot 9a, schéma 1.12.0 inchangé)
      sur 19 donjons distincts (7 bw, 9 b2w2, 1 xy, 8 oras horde) ;
    - +111 traductions location_area (522 -> 633, 100 % FR / EN / DE, correction FR Grotte Coda / Chemin Enfoui
      et DE Tour Dragospire) ;
    - Découpage étage par étage des rencontres sauvages (-496 / +990, net +494 -> 72 099, fallback 2 essaims
      Hypnomade sur dreamyard b2w2, rate_pct 100 % NULL, hidden-grotto / non-sauvages / non-horde ORAS préservés) ;
    - Export API rétrocompatible ('area' et 'areas' sur bw, b2w2, xy, oras ; jeux Gen 7+ inchangés).
    Données 2026.12.26.5."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / 'pokedata.sqlite')
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_areas_and_translations(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM location'), 904)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area'), 1127)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area WHERE id<>location_id'), 223)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location_area'"), 669)
        for lang in ('fr', 'en', 'de'):
            missing = self.q("""SELECT la.id FROM location_area la WHERE la.id<>la.location_id AND NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location_area' AND t.entity_id=la.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='celestial-tower-5f' AND language_id='fr'"), 'Tour des Cieux (4e ét.)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='chargestone-cave-b2f' AND language_id='fr'"), 'Grotte Électrolithe (2e s-sol)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='relic-passage-castelia-sewers-entrance' AND language_id='fr'"), 'Chemin Enfoui (entrée des égouts de Volucité)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='dragonspiral-tower-outside' AND language_id='de'"), 'Drachenstiege (außen)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='terminus-cave-1f' AND language_id='fr'"), 'Grotte Coda (RdC)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='terminus-cave-zygardes-chamber' AND language_id='fr'"), 'Grotte Coda (chambre de Zygarde)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='scorched-slab-b3f' AND language_id='fr'"), 'Grotte Zénith (-3)')

    def test_encounters_and_invariants(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter'), 73415)
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter WHERE rate_pct IS NOT NULL'), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id WHERE system='pokedex-legacy'"), 546)
        other_games = self.q("""SELECT DISTINCT v.game_id FROM encounter e
            JOIN location_area la ON la.id=e.area_id JOIN version v ON v.id=e.version_id
            WHERE la.id<>la.location_id AND v.game_id NOT IN ('rb','y','gs','c','rs','e','frlg','dp','pt','hgss','bw','b2w2','xy','oras','sm','usum','lgpe','bdsp')""")
        self.assertEqual(other_games, [])
        # BW / B2W2 : Tour des Cieux (Funécire 607 sur les 4 étages) & Bargantua forme bleue (550-blue-striped) découpée
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='black' AND form_id='607' AND area_id LIKE 'celestial-tower%' ORDER BY area_id")],
            ['celestial-tower-2f', 'celestial-tower-3f', 'celestial-tower-4f', 'celestial-tower-5f']
        )
        self.assertGreaterEqual(
            self.one("SELECT COUNT(*) FROM encounter WHERE version_id='black-2' AND form_id='550-blue-striped' AND area_id LIKE 'relic-passage-%'"),
            2
        )
        # B2W2 : hidden-grotto et essaim Hypnomade (97) conservés sur la zone de base
        self.assertGreater(self.one("SELECT COUNT(*) FROM encounter WHERE method_id='hidden-grotto' AND version_id='black-2'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='giant-chasm' AND version_id='black' AND method_id='static' AND form_id='646'"), 1)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='dreamyard' AND version_id='black-2' AND method_id='walk' AND form_id='97'"), 1)
        # XY : Grotte Coda (Sonistrelle 714 en ambush sur les étages, 5 sous-zones actives)
        self.assertEqual(
            self.one("SELECT COUNT(DISTINCT area_id) FROM encounter WHERE version_id='x' AND area_id LIKE 'terminus-cave-%'"),
            5
        )
        self.assertGreater(self.one("SELECT COUNT(*) FROM encounter WHERE version_id='x' AND form_id='714' AND method_id='ambush' AND area_id LIKE 'terminus-cave-%'"), 0)
        # ORAS : horde découpée (Draby 371 sur meteor-falls-backsmall-room, Stalgamin 361 sur shoal-cave-b3f, Grotte Zénith b1f..b3f) ; autres méthodes intactes sur la base
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='omega-ruby' AND method_id='horde' AND form_id='371' AND area_id LIKE 'meteor-falls%'"),
                         [('meteor-falls-backsmall-room',)])
        self.assertEqual(self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='alpha-sapphire' AND method_id='horde' AND form_id='361' AND area_id LIKE 'shoal-cave%'"),
                         [('shoal-cave-b3f',)])
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='omega-ruby' AND method_id='horde' AND area_id LIKE 'scorched-slab-%' ORDER BY area_id")],
            ['scorched-slab-b1f', 'scorched-slab-b2f', 'scorched-slab-b3f']
        )
        self.assertGreater(self.one("SELECT COUNT(*) FROM encounter WHERE area_id='granite-cave' AND version_id='omega-ruby' AND method_id='walk'"), 0)
        # Statut de vérification honnête
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('terminus-cave-1f','x','walk')"), 'single-source')
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('scorched-slab-b3f','omega-ruby','horde')"), 'single-source')

    def test_version_and_api_gen56(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM translation'), 91108)
        self.assertEqual(self.q('SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1'), [('2027.01.01.13', '1.12.0', 108)])
        self.assertTrue(self.one('SELECT trigger FROM update_log WHERE id=79').startswith('Lot 9c'))
        idx = json.loads((API / 'index.json').read_text('utf-8'))
        self.assertEqual(idx['data_version'], '2027.01.01.13')
        self.assertEqual((idx['counts']['locations'], idx['counts']['encounters'], idx['counts']['translations']), (904, 73415, 91108))
        dl = json.loads((API / 'download.json').read_text('utf-8'))
        self.assertEqual(dl['data_version'], '2027.01.01.13')
        self.assertTrue(dl['url'].endswith('/data-2027.01.01.13/pokedata-2027.01.01.13.sqlite.gz'))
        # API location/{bw,b2w2,xy,oras}.json
        bw = json.loads((API / 'location' / 'bw.json').read_text('utf-8'))
        ct = next(x for x in bw['locations'] if x['id'] == 'celestial-tower')
        self.assertEqual(sorted(ct['areas'].keys()), ['celestial-tower-2f', 'celestial-tower-3f', 'celestial-tower-4f', 'celestial-tower-5f'])
        b2 = json.loads((API / 'location' / 'b2w2.json').read_text('utf-8'))
        sc = next(x for x in b2['locations'] if x['id'] == 'seaside-cave')
        self.assertEqual(sorted(sc['areas'].keys()), ['seaside-cave-1f', 'seaside-cave-b1f'])
        xy = json.loads((API / 'location' / 'xy.json').read_text('utf-8'))
        tc = next(x for x in xy['locations'] if x['id'] == 'terminus-cave')
        self.assertEqual(tc['areas']['terminus-cave-zygardes-chamber']['fr'], 'Grotte Coda (chambre de Zygarde)')
        oras = json.loads((API / 'location' / 'oras.json').read_text('utf-8'))
        sl = next(x for x in oras['locations'] if x['id'] == 'scorched-slab')
        self.assertEqual(sorted(sl['areas'].keys()), ['scorched-slab-b1f', 'scorched-slab-b2f', 'scorched-slab-b3f'])
        # API pokemon/{id}/locations.json
        p607 = json.loads((API / 'pokemon' / '607' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'celestial-tower' and e.get('area') == 'celestial-tower-5f' for e in p607['forms']['607']['black']['encounters']))
        p714 = json.loads((API / 'pokemon' / '714' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'terminus-cave' and e.get('area') == 'terminus-cave-b2f' for e in p714['forms']['714']['x']['encounters']))
        p371 = json.loads((API / 'pokemon' / '371' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'meteor-falls' and e.get('area') == 'meteor-falls-backsmall-room' for e in p371['forms']['371']['omega-ruby']['encounters']))


class Phase9dFloorsGen78(unittest.TestCase):
    """Lot 9d (Option A Lot 4 — lieux multi-étages Gen 7 et Gen 8 : sm, usum, lgpe, bdsp, 100 % cache) :
    - +12 sous-zones location_area (1 115 -> 1 127, 94 réutilisées dont 24 Kanto du lot 8z pour LGPE
      et 70 Sinnoh du lot 9a pour BDSP, schéma 1.12.0 inchangé) sur 20 donjons distincts
      (3 sm/usum, 7 lgpe, 10 bdsp) ;
    - +36 traductions location_area (633 -> 669, 100 % FR / EN / DE) ;
    - Découpage étage par étage des rencontres sauvages (net +1 316 -> 73 415, fallback 0,
      rate_pct 100 % NULL, non-sauvages préservés) : SM/USUM & LGPE via PokeAPI + PKHeX,
      BDSP via PKHeX Encounters8b.SlotsBD_OW / SlotsSP_OW (rang 1 game-data) ;
    - Export API rétrocompatible ('area' et 'areas' sur sm, usum, lgpe, bdsp ; autres jeux inchangés).
    Données 2026.12.26.6."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / 'pokedata.sqlite')
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_areas_and_translations(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM location'), 904)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area'), 1127)
        self.assertEqual(self.one('SELECT COUNT(*) FROM location_area WHERE id<>location_id'), 223)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='location_area'"), 669)
        for lang in ('fr', 'en', 'de'):
            missing = self.q("""SELECT la.id FROM location_area la WHERE la.id<>la.location_id AND NOT EXISTS (
                SELECT 1 FROM translation t WHERE t.entity_type='location_area' AND t.entity_id=la.id
                  AND t.field='name' AND t.language_id=? AND t.game_id IS NULL)""", lang)
            self.assertEqual(missing, [], lang)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='mount-lanakila-cave' AND language_id='fr'"), 'Mont Lanakila (grotte)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='mount-lanakila-base' AND language_id='de'"), 'Mount Lanakila (Fuß)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='vast-poni-canyon-inside' AND language_id='fr'"), 'Grand Canyon de Poni (intérieur)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='lush-jungle-east-cave' AND language_id='fr'"), 'Jungle Sombrefeuille (grotte est)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='stark-mountain-entrance' AND language_id='fr'"), 'Mont Abrupt (entrée)')
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='location_area' AND entity_id='stark-mountain-inside' AND language_id='en'"), 'Stark Mountain main cavern')

    def test_encounters_and_invariants(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter'), 73415)
        self.assertEqual(self.one('SELECT COUNT(*) FROM encounter WHERE rate_pct IS NOT NULL'), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id WHERE system='pokedex-legacy'"), 546)
        other_games = self.q("""SELECT DISTINCT v.game_id FROM encounter e
            JOIN location_area la ON la.id=e.area_id JOIN version v ON v.id=e.version_id
            WHERE la.id<>la.location_id AND v.game_id NOT IN ('rb','y','gs','c','rs','e','frlg','dp','pt','hgss','bw','b2w2','xy','oras','sm','usum','lgpe','bdsp')""")
        self.assertEqual(other_games, [])
        # SM / USUM : Mont Lanakila (2 sous-zones SM, 3 USUM), Grand Canyon de Poni (3), Jungle Sombrefeuille (4)
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='sun' AND area_id LIKE 'mount-lanakila-%' ORDER BY area_id")],
            ['mount-lanakila-cave', 'mount-lanakila-outside']
        )
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='ultra-sun' AND area_id LIKE 'mount-lanakila-%' ORDER BY area_id")],
            ['mount-lanakila-base', 'mount-lanakila-cave', 'mount-lanakila-outside']
        )
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='moon' AND area_id LIKE 'vast-poni-canyon-%' ORDER BY area_id")],
            ['vast-poni-canyon-inside', 'vast-poni-canyon-northwest', 'vast-poni-canyon-outside']
        )
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='ultra-moon' AND area_id LIKE 'lush-jungle-%' ORDER BY area_id")],
            ['lush-jungle-east-cave', 'lush-jungle-north', 'lush-jungle-south', 'lush-jungle-west']
        )
        # LGPE : 7 donjons Kanto découpés (24 sous-zones réutilisées du lot 8z) ; statiques préservés sur la base
        self.assertEqual(
            self.one("SELECT COUNT(DISTINCT area_id) FROM encounter WHERE version_id='lets-go-pikachu' AND area_id LIKE 'seafoam-islands-%'"),
            5
        )
        self.assertEqual(
            self.one("SELECT COUNT(*) FROM encounter WHERE version_id='lets-go-pikachu' AND area_id='cerulean-cave' AND method_id='static' AND form_id='150'"),
            1
        )
        # BDSP : 10 donjons Sinnoh découpés en rang 1 game-data (PKHeX Encounters8b)
        self.assertEqual(
            self.one("SELECT COUNT(DISTINCT area_id) FROM encounter WHERE version_id='brilliant-diamond' AND area_id LIKE 'mt-coronet-%'"),
            13
        )
        self.assertEqual(
            self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='brilliant-diamond' AND form_id='443' AND area_id LIKE 'wayward-cave%'"),
            [('wayward-cave-b1f',)]
        )
        # BDSP Ruines de Bonville : formes Zarbi exactes par salle (F=1f, D=b5f, !/?=2f)
        self.assertEqual(
            self.q("SELECT DISTINCT form_id FROM encounter WHERE version_id='brilliant-diamond' AND area_id='solaceon-ruins-1f'"),
            [('201-f',)]
        )
        self.assertEqual(
            self.q("SELECT DISTINCT form_id FROM encounter WHERE version_id='shining-pearl' AND area_id='solaceon-ruins-b5f'"),
            [('201-d',)]
        )
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT form_id FROM encounter WHERE version_id='brilliant-diamond' AND area_id='solaceon-ruins-2f' ORDER BY form_id")],
            ['201-exclamation', '201-question']
        )
        # BDSP Mont Abrupt : base + entrance + inside
        self.assertEqual(
            [r[0] for r in self.q("SELECT DISTINCT area_id FROM encounter WHERE version_id='brilliant-diamond' AND area_id LIKE 'stark-mountain%' AND method_id='walk' ORDER BY area_id")],
            ['stark-mountain', 'stark-mountain-entrance', 'stark-mountain-inside']
        )
        # Statuts de vérification honnêtes
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('mount-lanakila-cave','sun','wild')"), 'single-source')
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('cerulean-cave-b1f','lets-go-pikachu','wild')"), 'single-source')
        self.assertEqual(self.one("SELECT status FROM verification WHERE table_name='encounter' AND row_key=json_array('wayward-cave-b1f','brilliant-diamond','walk')"), 'game-data')

    def test_version_and_api_gen78(self):
        self.assertEqual(self.one('SELECT COUNT(*) FROM translation'), 91108)
        self.assertEqual(self.q('SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1'), [('2027.01.01.13', '1.12.0', 108)])
        self.assertTrue(self.one('SELECT trigger FROM update_log WHERE id=80').startswith('Lot 9d'))
        idx = json.loads((API / 'index.json').read_text('utf-8'))
        self.assertEqual(idx['data_version'], '2027.01.01.13')
        self.assertEqual((idx['counts']['locations'], idx['counts']['encounters'], idx['counts']['translations']), (904, 73415, 91108))
        dl = json.loads((API / 'download.json').read_text('utf-8'))
        self.assertEqual(dl['data_version'], '2027.01.01.13')
        self.assertTrue(dl['url'].endswith('/data-2027.01.01.13/pokedata-2027.01.01.13.sqlite.gz'))
        # API location/{sm,usum,lgpe,bdsp}.json
        sm = json.loads((API / 'location' / 'sm.json').read_text('utf-8'))
        ml_sm = next(x for x in sm['locations'] if x['id'] == 'mount-lanakila')
        self.assertEqual(sorted(ml_sm['areas'].keys()), ['mount-lanakila-cave', 'mount-lanakila-outside'])
        usum = json.loads((API / 'location' / 'usum.json').read_text('utf-8'))
        ml_us = next(x for x in usum['locations'] if x['id'] == 'mount-lanakila')
        self.assertEqual(sorted(ml_us['areas'].keys()), ['mount-lanakila-base', 'mount-lanakila-cave', 'mount-lanakila-outside'])
        lgpe = json.loads((API / 'location' / 'lgpe.json').read_text('utf-8'))
        cc = next(x for x in lgpe['locations'] if x['id'] == 'cerulean-cave')
        self.assertEqual(sorted(cc['areas'].keys()), ['cerulean-cave-1f', 'cerulean-cave-2f', 'cerulean-cave-b1f'])
        bdsp = json.loads((API / 'location' / 'bdsp.json').read_text('utf-8'))
        wc = next(x for x in bdsp['locations'] if x['id'] == 'wayward-cave')
        self.assertEqual(sorted(wc['areas'].keys()), ['wayward-cave-1f', 'wayward-cave-b1f'])
        stm = next(x for x in bdsp['locations'] if x['id'] == 'stark-mountain')
        self.assertEqual(sorted(stm['areas'].keys()), ['stark-mountain-entrance', 'stark-mountain-inside'])
        # API pokemon/{id}/locations.json
        p37 = json.loads((API / 'pokemon' / '37' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'mount-lanakila' and e.get('area') == 'mount-lanakila-outside' for e in p37['forms']['37-alola']['sun']['encounters']))
        p443 = json.loads((API / 'pokemon' / '443' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'wayward-cave' and e.get('area') == 'wayward-cave-b1f' for e in p443['forms']['443']['brilliant-diamond']['encounters']))
        p131 = json.loads((API / 'pokemon' / '131' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'sinnoh-victory-road' and e.get('area') == 'sinnoh-victory-road-inside-b1f' for e in p131['forms']['131']['brilliant-diamond']['encounters']))
        p113 = json.loads((API / 'pokemon' / '113' / 'locations.json').read_text('utf-8'))
        self.assertTrue(any(e['location'] == 'cerulean-cave' and e.get('area') == 'cerulean-cave-2f' for e in p113['forms']['113']['lets-go-pikachu']['encounters']))


class Phase9eItemsLegendsZA(unittest.TestCase):
    """Lot 9e (Objets Lot #2) : tous les objets du sac de Légendes Pokémon : Z-A (za, DLC Méga-Dimension inclus).
    ItemStorage9ZA.cs (535 index, 8 poches) → 524 objets uniques (11 doublons d'état fusionnés : Cherished Ring + 5 Canari Plush) ;
    item 1 226 → 1 313 (+22 PokeAPI dont 11 Méga-Gemmes, +65 hors PokeAPI ids 10000 + index PKHeX) ;
    item_game 1 276 → 1 800 (+524 za, dont 12 prix PokeAPI legends-za et 1 unreleased) ;
    translation 79 052 → 79 922 (+870) ; +3 écarts de noms clos (game-data)."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_za(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE category='mega-stones'"), 92)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE category='hyper-berries'"), 33)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        # nouveaux objets clés / baies / médecine / divers hors PokeAPI
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12651"), [("hyper-cheri-berry", "hyper-berries")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12683"), [("hyper-roseli-berry", "hyper-berries")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12684"), [("canari-bread", "medicine")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12558"), [("seed-of-mastery", "other")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12618"), [("mega-shard", "other")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12619"), [("colorful-screw", "other")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12596"), [("cherished-ring", "event-items")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=12620"), [("red-canari-plush", "event-items")])
        # nouvelles Méga-Gemmes PokeAPI ajoutées
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=2241"), [("heatranite", "mega-stones")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=2258"), [("zygardite", "mega-stones")])
        self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=2276"), [("tatsugirinite", "mega-stones")])
        # 10 langues par objet et aucun marqueur interne PKHeX restant
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name' AND NOT (language_id='fr' AND CAST(entity_id AS INTEGER) BETWEEN 11787 AND 11807) "
                                  "AND (text LIKE '%(1)' OR text LIKE '%(2)' OR text LIKE '%(3)' OR text LIKE '%(-)' OR text LIKE '%(ZA)')"), 0)
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='12651' AND field='name' AND language_id='fr'"), "Extra Baie Ceriz")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='12684' AND field='name' AND language_id='fr'"), "Pain Narica")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='12620' AND field='name' AND language_id='fr'"), "Naricâline Rouge")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='12613' AND field='name' AND language_id='fr'"), "Mouchoir Sale")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='12558' AND field='name' AND language_id='fr'"), "Graine Maîtrise")
        self.assertEqual(self.one("SELECT text FROM translation WHERE entity_type='item' AND entity_id='2276' AND field='name' AND language_id='fr'"), "Nigirigonite")

    def test_item_game_za(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za'"), 524)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za' AND item_id >= 10000"), 65)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za' AND item_id < 10000"), 459)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='za'"), 524)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za' AND price IS NOT NULL"), 12)
        self.assertEqual(self.q("SELECT price FROM item_game WHERE item_id=2 AND game_id='za'"), [(600,)])
        self.assertEqual(self.q("SELECT price FROM item_game WHERE item_id=11 AND game_id='za'"), [(3000,)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='za' GROUP BY 1"))
        self.assertEqual(pockets, {"tm": 160, "other": 121, "megastones": 92, "berry": 66, "key": 33, "balls": 26, "medicine": 19, "treasure": 7})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za' AND json_extract(extra, '$.unreleased') = 1"), 1)
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='za' AND json_extract(extra, '$.unreleased') = 1"), [(16, 16)])
        # 11 doublons d'état fusionnés sur 6 objets
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='za' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        self.assertEqual(len(alt), 6)
        self.assertEqual(sum(len(json.loads(e)["alt_game_indices"]) for _, _, e in alt), 11)
        self.assertEqual([(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt if i in (12596, 12620)],
                         [(12596, 2596, [2612]), (12620, 2620, [2621, 2622])])
        # non-régression champions + sv
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions'"), 173)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv'"), 1103)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=82"), 3)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id WHERE system='pokedex-legacy'"), 546)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log WHERE id=82"), [("2026.12.27.1", "1.12.0", 82)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=82").startswith("Lot 9e"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        self.assertEqual(sum(1 for e in ilist if e["id"] >= 10000), 340)
        potion = json.loads((API / "item" / "17.json").read_text("utf-8"))
        self.assertEqual((potion["games"]["za"]["game_index"], potion["games"]["za"]["extra"]["pocket"]), (17, "medicine"))
        hyper = json.loads((API / "item" / "12651.json").read_text("utf-8"))
        self.assertEqual((hyper["slug"], hyper["category"], hyper["names"]["fr"], hyper["games"]["za"]["game_index"]),
                         ("hyper-cheri-berry", "hyper-berries", "Extra Baie Ceriz", 2651))
        heatranite = json.loads((API / "item" / "2241.json").read_text("utf-8"))
        self.assertEqual((heatranite["slug"], heatranite["category"], heatranite["games"]["za"]["extra"]["pocket"]),
                         ("heatranite", "mega-stones", "megastones"))
        plush = json.loads((API / "item" / "12620.json").read_text("utf-8"))
        self.assertEqual((plush["names"]["fr"], plush["games"]["za"]["extra"]["alt_game_indices"]),
                         ("Naricâline Rouge", [2621, 2622]))


class Phase9fAlolaCircuitReleases(unittest.TestCase):
    """Lot 9f : Circuit Pokémon GO : Alola — sorties annoncées de Type:0 (772) et Silvallié (773, type Normal)
    dans go_release : +4 lignes not-released au 2027-02-19 (normal + shiny), 4 sources concordantes (unanimous).
    Les 17 formes typées 773-<type> restent en attente. Données 2026.12.28.1, update_log 83."""

    LABEL = ("Lot 9f : Circuit Pokémon GO : Alola — sorties annoncées de Type:0 (772) et Silvallié (773, type Normal) dans go_release "
             "(+4 lignes not-released au 2027-02-19) ; vérif hebdo 2026-12-28 : GAME_MASTER du 26/12 (b418c1824164) comparé à celui du 22/12, "
             "aucun changement publiable ; seconde vérification des Fêtes d'hiver GO du 22/12 : 11 lignes go_release manquantes, laissées en attente")

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_announced_releases_772_773(self):
        for fid in ("772", "773"):
            for var in ("normal", "shiny"):
                self.assertEqual(self.q("SELECT released_on, release_status, methods, is_regional FROM go_release WHERE form_id=? AND variant=?", fid, var),
                                 [("2027-02-19", "not-released", None, 0)], (fid, var))
                rk = json.dumps([fid, var], separators=(",", ":"))
                self.assertEqual(self.q("SELECT status, update_id FROM verification WHERE table_name='go_release' AND row_key=?", rk), [("unanimous", 83)], rk)
                self.assertEqual(self.one("SELECT COUNT(*) FROM citation WHERE table_name='go_release' AND row_key=? AND agrees=1", rk), 4, rk)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE form_id IN ('772','773')"), 4)
        # 17 formes typées de Silvallié en attente : aucune ligne
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_pokemon WHERE form_id LIKE '773-%'"), 17)
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release WHERE form_id LIKE '773-%'"), 0)
        # sources ajoutées
        self.assertEqual(sorted(self.q("SELECT id, source_id FROM source_document WHERE id IN (8723, 8724, 8725)")),
                         [(8723, "official"), (8724, "bulbapedia"), (8725, "pogowiki")])

    def test_counts_no_regression(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release"), 4174)
        self.assertEqual(dict(self.q("SELECT variant, COUNT(*) FROM go_release GROUP BY variant")),
                         {"dynamax": 166, "dynamax-shiny": 162, "gigantamax": 18, "gigantamax-shiny": 18, "mega": 64,
                          "normal": 1220, "purified": 486, "shadow": 486, "shadow-shiny": 356, "shiny": 1198})
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release"),
                         self.one("SELECT COUNT(*) FROM verification WHERE table_name='go_release' AND status IN ('game-data','majority','unanimous','manual')"))
        # rencontres non touchées par le lot
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter_condition_link"), 24778)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)

    def test_update_log_and_api(self):
        self.assertEqual(self.q("SELECT data_version, schema_version, id, kind, trigger FROM update_log WHERE id=83"),
                         [("2026.12.28.1", "1.12.0", 83, "release", self.LABEL)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM update_log_item WHERE update_id=83 AND table_name='go_release' AND action='insert'"), 4)
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["go_releases"], idx["counts"]["encounters"]), (4174, 73415))
        rel = json.loads((API / "go" / "releases.json").read_text("utf-8"))
        self.assertEqual((rel["counts"]["normal"], rel["counts"]["shiny"]), (1220, 1198))
        forms = {f["form_id"]: {r["variant"]: r for r in f["releases"]} for f in rel["forms"] if f["form_id"] in ("772", "773")}
        for fid in ("772", "773"):
            for var in ("normal", "shiny"):
                self.assertEqual((forms[fid][var]["released_on"], forms[fid][var]["release_status"], forms[fid][var]["verification"]),
                                 ("2027-02-19", "not-released", "unanimous"), (fid, var))
        for fid in ("772", "773"):
            p = json.loads((API / "pokemon" / fid / "go.json").read_text("utf-8"))
            v = {r["variant"]: r for r in p["forms"][fid].get("releases", [])}
            self.assertEqual((v["normal"]["released_on"], v["normal"]["release_status"]), ("2027-02-19", "not-released"), fid)
            self.assertEqual((v["shiny"]["released_on"], v["shiny"]["release_status"]), ("2027-02-19", "not-released"), fid)
        p773 = json.loads((API / "pokemon" / "773" / "go.json").read_text("utf-8"))
        self.assertFalse(any(f.startswith("773-") and p773["forms"][f].get("releases") for f in p773["forms"]))


class Phase9gWinterHolidayReleases(unittest.TestCase):
    """Lot 9g : Fêtes d'hiver Pokémon GO — 11 sorties du 2026-12-22 dans go_release ;
    quatre écarts go_costume clos. Données 2026.12.29.1, update_log 84."""

    LABEL = "Lot 9g : Fêtes d'hiver Pokémon GO — 11 sorties du 2026-12-22 dans go_release (+3 chromatiques de la lignée de Charbi, +8 variantes de quatre costumes) ; 4 écarts go_costume clos"
    COSTUMES = ("114-winter202601", "194-paldeawinter202601", "465-winter202601", "980-winter202601")
    EXPECTED = (("837", "shiny"), ("838", "shiny"), ("839", "shiny")) + tuple(
        (f, v) for f in COSTUMES for v in ("normal", "shiny"))

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_winter_releases(self):
        self.assertEqual(len(self.EXPECTED), 11)
        for fid, var in self.EXPECTED:
            self.assertEqual(self.q("SELECT released_on, release_status, methods, is_regional FROM go_release WHERE form_id=? AND variant=?", fid, var),
                             [("2026-12-22", "released", None, 0)], (fid, var))
            rk = json.dumps([fid, var], separators=(",", ":"))
            self.assertEqual(self.q("SELECT status, update_id FROM verification WHERE table_name='go_release' AND row_key=?", rk), [("unanimous", 84)], rk)
            sources = {r[0] for r in self.q("SELECT s.source_id FROM citation ci JOIN source_document s ON s.id=ci.document_id WHERE ci.table_name='go_release' AND ci.row_key=? AND ci.agrees=1", rk)}
            expected = {"bulbapedia", "pokepedia", "serebii"}
            if fid not in ("838", "839"):
                expected.add("official")
            self.assertEqual(sources, expected, rk)
        self.assertEqual(self.one("SELECT COUNT(*) FROM update_log_item WHERE update_id=84 AND table_name='go_release' AND action='insert'"), 11)

    def test_costumes_and_closed_discrepancies(self):
        for did, fid in zip(range(7873, 7877), self.COSTUMES):
            self.assertEqual(self.q("SELECT first_seen, shiny FROM go_costume WHERE form_id=?", fid), [("2026-12-22", 1)], fid)
            rk = json.dumps([fid], separators=(",", ":"))
            self.assertEqual(self.q("SELECT table_name, row_key, rule, closed_update_id FROM discrepancy WHERE id=?", did),
                             [("go_costume", rk, "majority", 84)], did)
            self.assertEqual(self.q("SELECT status, update_id FROM verification WHERE table_name='go_costume' AND row_key=?", rk), [("majority", 84)], fid)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release"), 4174)
        self.assertEqual(dict(self.q("SELECT variant, COUNT(*) FROM go_release GROUP BY variant")),
                         {"dynamax": 166, "dynamax-shiny": 162, "gigantamax": 18, "gigantamax-shiny": 18, "mega": 64,
                          "normal": 1220, "purified": 486, "shadow": 486, "shadow-shiny": 356, "shiny": 1198})
        self.assertEqual(self.one("SELECT COUNT(*) FROM go_release"),
                         self.one("SELECT COUNT(*) FROM verification WHERE table_name='go_release' AND status IN ('game-data','majority','unanimous','manual')"))
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter_condition_link"), 24778)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.q("SELECT data_version, schema_version, id, kind, trigger FROM update_log WHERE id=84"),
                         [("2026.12.29.1", "1.12.0", 84, "release", self.LABEL)])
        self.assertEqual(self.q("SELECT data_version, schema_version, id, kind FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108, "release")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["go_releases"], idx["counts"]["encounters"]), (4174, 73415))
        rel = json.loads((API / "go" / "releases.json").read_text("utf-8"))
        self.assertEqual((rel["counts"]["normal"], rel["counts"]["shiny"]), (1220, 1198))
        forms = {f["form_id"]: {r["variant"]: r for r in f["releases"]} for f in rel["forms"]}
        for fid, var in self.EXPECTED:
            r = forms[fid][var]
            self.assertEqual((r["released_on"], r["release_status"], r["verification"]), ("2026-12-22", "released", "unanimous"), (fid, var))
            species = fid.split("-")[0]
            poke = json.loads((API / "pokemon" / species / "go.json").read_text("utf-8"))
            v = {r["variant"]: r for r in poke["forms"][fid].get("releases", [])}
            self.assertEqual((v[var]["released_on"], v[var]["release_status"]), ("2026-12-22", "released"), (fid, var))


class Phase9jFormAvailabilityFixes(unittest.TestCase):
    """Lot 9j (30/12/2026) : corrections de disponibilité des formes (availability).
    Données 2027.01.01.8, update_log 99."""

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def _statuses(self, fid, ver):
        return {r[0] for r in self.q("SELECT status FROM availability WHERE form_id=? AND version_id=?", fid, ver)}

    def test_unown_gen4_wild(self):
        for fid in ("201-b", "201-z", "201-exclamation", "201-question"):
            for ver in ("diamond", "pearl", "platinum", "heartgold", "soulsilver"):
                self.assertEqual(self._statuses(fid, ver), {"wild"}, (fid, ver))

    def test_deoxys_oras_and_transfer_only_excluded(self):
        for fid in ("386-attack", "386-defense", "386-speed"):
            for ver in ("omega-ruby", "alpha-sapphire", "black", "white", "black-2", "white-2",
                        "scarlet", "violet", "the-teal-mask-scarlet", "the-indigo-disk-violet"):
                self.assertIn("form-change", self._statuses(fid, ver), (fid, ver))
            for ver in ("x", "y", "sun", "moon", "ultra-sun", "ultra-moon", "brilliant-diamond", "shining-pearl"):
                self.assertNotIn("form-change", self._statuses(fid, ver), (fid, ver))

    def test_burmy_bdsp_wormadam_evolve_and_mothim_excluded(self):
        for fid in ("412-sandy", "412-trash"):
            for ver in ("brilliant-diamond", "shining-pearl"):
                self.assertIn("form-change", self._statuses(fid, ver), (fid, ver))
        wormadam_vers = (
            "diamond", "pearl", "platinum", "heartgold", "soulsilver",
            "black", "white", "black-2", "white-2", "x", "y",
            "omega-ruby", "alpha-sapphire", "sun", "moon", "ultra-sun", "ultra-moon",
            "brilliant-diamond", "shining-pearl",
        )
        for fid in ("413-sandy", "413-trash"):
            for ver in wormadam_vers:
                self.assertIn("evolve", self._statuses(fid, ver), (fid, ver))
        for fid in ("414-sandy", "414-trash"):
            for ver in ("brilliant-diamond", "shining-pearl", "ultra-sun", "ultra-moon"):
                self.assertNotIn("evolve", self._statuses(fid, ver), (fid, ver))

    def test_rotom_giratina_forces_keldeo_zygarde_oricorio(self):
        for fid in ("479-heat", "479-wash", "479-frost", "479-fan", "479-mow"):
            for ver in ("legends-arceus", "brilliant-diamond", "shining-pearl", "scarlet", "violet",
                        "the-teal-mask-scarlet", "the-indigo-disk-violet"):
                self.assertIn("form-change", self._statuses(fid, ver), (fid, ver))
            self.assertNotIn("form-change", self._statuses(fid, "legends-za"), fid)
        self.assertIn("form-change", self._statuses("487", "legends-arceus"))
        for ver in ("brilliant-diamond", "shining-pearl", "the-crown-tundra-sword", "ultra-sun", "black"):
            self.assertIn("form-change", self._statuses("487-origin", ver), ver)
        for ver in ("scarlet", "sword", "sun"):
            self.assertNotIn("form-change", self._statuses("487-origin", ver), ver)
        for fid in ("641-therian", "642-therian", "645-therian"):
            self.assertIn("form-change", self._statuses(fid, "legends-arceus"), fid)
            self.assertIn("form-change", self._statuses(fid, "the-crown-tundra-sword"), fid)
            for ver in ("x", "sword", "scarlet"):
                self.assertNotIn("form-change", self._statuses(fid, ver), (fid, ver))
        self.assertIn("form-change", self._statuses("647-resolute", "mega-dimension"))
        self.assertNotIn("form-change", self._statuses("647-resolute", "legends-za"))
        self.assertNotIn("form-change", self._statuses("647-resolute", "shield"))
        for ver in ("legends-za", "mega-dimension"):
            self.assertIn("form-change", self._statuses("718", ver), ver)
        self.assertIn("form-change", self._statuses("741-pau", "scarlet"))
        self.assertIn("form-change", self._statuses("741-sensu", "scarlet"))
        # Excluded transfer-only non-default forms
        self.assertNotIn("form-change", self._statuses("869-vanilla-cream-berry-sweet", "scarlet"))
        self.assertNotIn("form-change", self._statuses("678-female", "omega-ruby"))
        self.assertNotIn("form-change", self._statuses("876-female", "legends-za"))
        self.assertNotIn("form-change", self._statuses("902-female", "scarlet"))

    def test_za_dlc_only_megas_removed(self):
        dlc_only = ("26-mega-x", "26-mega-y", "359-mega-z", "445-mega-z", "448-mega-z", "678-male-mega")
        for fid in dlc_only:
            self.assertNotIn("form-change", self._statuses(fid, "legends-za"), fid)
            self.assertIn("form-change", self._statuses(fid, "mega-dimension"), fid)
        # Lot 9l: Baxcalibrite exists in the base game, but Baxcalibur itself is transfer-only there.
        self.assertNotIn("form-change", self._statuses("998-mega", "legends-za"))
        self.assertIn("form-change", self._statuses("998-mega", "mega-dimension"))

    def test_kept_conventions(self):
        self.assertEqual(self._statuses("716-active", "x"), set())
        self.assertEqual(self._statuses("773-fire", "sun"), set())
        self.assertEqual(self._statuses("351-sunny", "emerald"), set())
        self.assertEqual(self._statuses("890-eternamax", "sword"), set())

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE rule='open'"), 1907)
        self.assertEqual(self.q("SELECT data_version, schema_version, id, kind FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108, "release")])
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual(idx["counts"]["availability_rows"], 55304)
        p413 = json.loads((API / "pokemon" / "413.json").read_text("utf-8"))
        sandy = next(fm for fm in p413["forms"] if fm["id"] == "413-sandy")
        self.assertTrue(sandy["games"]["dp"]["obtainable"])


class Phase9mItemsUltraSunMoon(unittest.TestCase):
    """Lot 9m (Objets Lot #5) : tous les objets du sac de Pokémon Ultra-Soleil / Ultra-Lune (usum).
    ItemStorage7USUM.cs (+ poches General, Machine, Medicine, Berry et liste Unreleased de ItemStorage7SM.cs) :
    676 index, 8 poches dont Roto 949–959, ZCrystalKey (35) et ZCrystalHeld (35) → 638 objets uniques
    (38 doublons fusionnés : Pointeau ADN (2) 629 → 671, 35 Cristaux Z « clé » du sac → Cristaux Z « tenus »,
    Necrosol (2) 945 → 989 et Necroluna (2) 946 → 990) ;
    item 1 894 → 1 924 (+30 item PokeAPI, aucun id ≥ 10000) ; item_game 3 362 → 4 000 (+638 usum, dont 12 prix PokeAPI USUM et 56 unreleased) ;
    translation 85 732 → 86 032 (+300) ; external_id 13 893 → 13 953 (+60) ; +7 écarts de noms PKHeX/PokeAPI clos (game-data).
    Données 2027.01.01.8, update_log 99."""

    NEW = (417, 967, 968, 969, 970, 971, 972, 979, 980, 981, 982, 983, 984, 985, 986, 987, 988,
           993, 994, 995, 996, 997, 998, 999, 1000, 1001, 1002, 1003, 1004, 1005)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_usum(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        self.assertEqual(len(self.NEW), 30)
        self.assertEqual([r[0] for r in self.q("SELECT id FROM item WHERE id IN (%s) ORDER BY id" % ",".join(map(str, self.NEW)))], list(self.NEW))
        # Cristaux Z : ids PokeAPI « tenus » ; aucun id « sac » (--bag) créé ; les 6 Cristaux Z propres à USUM
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE slug LIKE '%--bag'"), 0)
        self.assertEqual(self.q("SELECT id, slug FROM item WHERE id BETWEEN 967 AND 972 ORDER BY id"),
                         [(967, "solganium-z--held"), (968, "lunalium-z--held"), (969, "ultranecrozium-z--held"),
                          (970, "mimikium-z--held"), (971, "lycanium-z--held"), (972, "kommonium-z--held")])
        # choix : Canne à Pêche (SM) garde 879 ; Cristal Z Althéo garde son id PokeAPI propre 993
        self.assertEqual(self.q("SELECT slug FROM item WHERE id=879"), [("fishing-rod",)])
        self.assertEqual(self.q("SELECT slug FROM item WHERE id=993"), [("ilimas-normalium-z",)])
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (989, 990) ORDER BY id"), [("n-solarizer--merge",), ("n-lunarizer--merge",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (991, 992)"), 0)
        # 10 langues par objet ; marqueurs internes PKHeX retirés
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name' AND NOT (language_id='fr' AND CAST(entity_id AS INTEGER) BETWEEN 11787 AND 11807) AND (text LIKE '%(2)' "
                                  "OR text LIKE '%(SM)' OR text LIKE '%(G6-8)' OR text LIKE '%[Z]')"), 0)
        self.assertEqual(self.q("SELECT entity_id, text FROM translation WHERE entity_type='item' AND field='name' AND language_id='fr' "
                                "AND entity_id IN ('417', '967', '969', '979', '989', '993', '995') ORDER BY CAST(entity_id AS INTEGER)"),
                         [("417", "Clé Galaxie"), ("967", "Solgazélite"), ("969", "Ultranécrozélite"), ("979", "Super Bracelet Z"),
                          ("989", "Necrosol"), ("993", "Cristal Z Althéo"), ("995", "Moti-Couveuse")])
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"), [("*", "game-data", 2436)])
        self.assertEqual(self.q("SELECT system, COUNT(*) FROM external_id WHERE entity_type='item' GROUP BY 1 ORDER BY 1"),
                         [("game-index", 2436), ("slug", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_usum(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='usum'"), 638)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='usum' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='usum'"), 638)
        # tout objet sm est aussi dans usum
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game s WHERE s.game_id='sm' AND NOT EXISTS "
                                  "(SELECT 1 FROM item_game u WHERE u.game_id='usum' AND u.item_id=s.item_id)"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='usum' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 800), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000), (13, 1000), (14, 300), (15, 1000), (887, 1000)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='usum' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 335, "machine": 100, "berry": 67, "medicine": 54, "zcrystalheld": 34,
                                   "key": 36, "roto": 11, "zcrystalkey": 1})
        # 56 index de la liste Unreleased de PKHeX
        self.assertEqual(self.q("SELECT game_index FROM item_game WHERE game_id='usum' AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index"),
                         [(i,) for i in (5, 16, *range(64, 72), 103, 111, 164, 166, 167, *range(175, 184), 215, *range(260, 265),
                                         499, *range(548, 564), 576, 584, 585, *range(587, 591), 699, 715)])
        # 38 doublons fusionnés
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='usum' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        alt = [(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt]
        self.assertEqual(len(alt), 38)
        self.assertIn((671, 628, [629]), alt)
        self.assertIn((989, 943, [945]), alt)
        self.assertIn((990, 944, [946]), alt)
        zc = [a for a in alt if a[0] not in (671, 989, 990)]
        self.assertEqual(len(zc), 35)
        self.assertEqual(sorted(a[1] for a in zc), [*range(776, 795), *range(798, 807), 835, *range(921, 927)])
        self.assertEqual(sorted(a[2][0] for a in zc), [*range(807, 835), 836, *range(927, 933)])
        self.assertTrue(all(len(a[2]) == 1 for a in zc))
        self.assertIn((967, 921, [927]), zc)
        self.assertIn((877, 835, [836]), zc)
        self.assertEqual(self.q("SELECT game_index, extra FROM item_game WHERE game_id='usum' AND item_id=879"), [(842, '{"pocket":"key"}')])
        self.assertEqual(self.q("SELECT game_index, extra FROM item_game WHERE game_id='usum' AND item_id=993"), [(947, '{"pocket":"key"}')])
        self.assertEqual(self.q("SELECT game_index, extra FROM item_game WHERE game_id='usum' AND item_id=417"), [(440, '{"pocket":"key"}')])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='usum' AND json_extract(extra, '$.pocket') = 'roto'"), 11)
        # Baie Selro : ligne usum ajoutée, lignes précédentes inchangées
        self.assertEqual(self.q("SELECT game_id, game_index, price, extra FROM item_game WHERE item_id=2279 ORDER BY game_id"),
                         [("bdsp", 686, None, '{"pocket":"berry"}'), ("champions", None, 400, '{"currency":"VP"}'), ("oras", 686, None, '{"pocket":"berry"}'), ("sm", 686, None, '{"pocket":"berry"}'),
                          ("sv", 686, None, '{"pocket":"berry"}'), ("sw", 686, None, '{"pocket":"berry"}'),
                          ("usum", 686, None, '{"pocket":"berry"}'), ("xy", 686, None, '{"pocket":"berry"}'), ("za", 686, None, '{"pocket":"berry"}')])
        # non-régression champions + sv + za + sw + sm
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='champions'"), 173)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sv'"), 1103)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='za'"), 524)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sw'"), 956)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='sm'"), 606)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=90"), 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=90 AND rule='game-data' AND closed_update_id=90"), 7)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"), [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=90").startswith("Lot 9m"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        sol = json.loads((API / "item" / "967.json").read_text("utf-8"))
        self.assertEqual((sol["slug"], sol["names"]["fr"], sol["games"]["usum"]["game_index"], sol["games"]["usum"]["extra"]["alt_game_indices"]),
                         ("solganium-z--held", "Solgazélite", 921, [927]))
        roto = json.loads((API / "item" / "995.json").read_text("utf-8"))
        self.assertEqual((roto["slug"], roto["names"]["fr"], roto["games"]["usum"]["extra"]["pocket"]), ("roto-hatch", "Moti-Couveuse", "roto"))


class Phase9nItemsXY(unittest.TestCase):
    """Lot 9n (Objets Lot #6) : tous les objets du sac de Pokémon X / Y (xy), et forme Avatar des Génies en Noir 2 / Blanc 2.
    ItemStorage6XY.cs : 544 entrées, 543 index distincts (Pretty Feather 571 dans General et Medicine) → 540 objets uniques
    (3 doublons fusionnés : Pointeau ADN (2) 629 → 671, Bicyclette (2) 713 → 919, Holokit (2) 714 → 734) ;
    item 1 924 → 1 952 (+28 item PokeAPI, aucun id ≥ 10000) ; item_game 4 000 → 4 540 (+540 xy, dont 12 prix PokeAPI X / Y et 35 unreleased) ;
    translation 86 032 → 86 312 (+280) ; external_id 13 953 → 14 009 (+56) ; +22 écarts de noms PKHeX/PokeAPI clos (game-data).
    Avatar : +6 availability (641, 642, 645 × black-2 / white-2 : form-change item-or-action), availability 55 298 → 55 304.
    Données 2027.01.01.8, update_log 99."""

    NEW = (397, 398, 399, 400, 401, 408, 419, 422, 423, 424, 465, 544, 691, 692, 693, 694,
           734, 735, 736, 738, 739, 740, 741, 742, 743, 744, 762, 919)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_xy(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        self.assertEqual(len(self.NEW), 28)
        self.assertEqual([r[0] for r in self.q("SELECT id FROM item WHERE id IN (%s) ORDER BY id" % ",".join(map(str, self.NEW)))], list(self.NEW))
        # doublons d'état : ids PokeAPI de l'état « (2) » non créés ; Bicyclette = bike--green, Holokit = holo-caster
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 925, 929, 930)"), 0)
        self.assertEqual(self.q("SELECT id, slug FROM item WHERE id IN (919, 734, 671) ORDER BY id"),
                         [(671, "dna-splicers"), (734, "holo-caster"), (919, "bike--green")])
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (397, 401, 691, 739, 762) ORDER BY id"),
                         [("hm01",), ("hm05",), ("rich-mulch",), ("mega-ring",), ("common-stone",)])
        # 10 langues par objet ; marqueurs internes PKHeX retirés
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name' AND NOT (language_id='fr' AND CAST(entity_id AS INTEGER) BETWEEN 11787 AND 11807) AND (text LIKE '%(2)' "
                                  "OR text LIKE '%(SM)' OR text LIKE '%(G6-8)' OR text LIKE '%[Z]')"), 0)
        self.assertEqual(self.q("SELECT entity_id, text FROM translation WHERE entity_type='item' AND field='name' AND language_id='fr' "
                                "AND entity_id IN ('408', '544', '691', '734', '739', '762', '919') ORDER BY CAST(entity_id AS INTEGER)"),
                         [("408", "Poké Radar"), ("544", "Poké Flûte"), ("691", "Fertibondance"), ("734", "Holokit"),
                          ("739", "Méga-Anneau"), ("762", "Pierre Ordinaire"), ("919", "Bicyclette")])
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"), [("*", "game-data", 2436)])
        self.assertEqual(self.q("SELECT system, COUNT(*) FROM external_id WHERE entity_type='item' GROUP BY 1 ORDER BY 1"),
                         [("game-index", 2436), ("slug", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_xy(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='xy'"), 540)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='xy' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='xy'"), 540)
        # Rubis Oméga / Saphir Alpha traité ensuite au lot 9o
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='oras'"), 575)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='xy' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000),
                          (12, 200), (13, 1000), (14, 300), (15, 1000)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='xy' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 289, "machine": 105, "berry": 67, "medicine": 50, "key": 29})
        # Pretty Feather 571 : General et Medicine dans PKHeX → poche General
        self.assertEqual(self.q("SELECT extra FROM item_game WHERE game_id='xy' AND game_index=571"), [('{"pocket":"general"}',)])
        # 35 index de la liste Unreleased de PKHeX
        self.assertEqual(self.q("SELECT game_index FROM item_game WHERE game_id='xy' AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index"),
                         [(i,) for i in (5, 16, *range(492, 501), *range(548, 564), 576, 584, 585, *range(587, 591), 715)])
        # 3 doublons fusionnés
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='xy' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        self.assertEqual([(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt],
                         [(671, 628, [629]), (734, 641, [714]), (919, 450, [713])])
        # objets clé commentés « Illegal » dans PKHeX : absents
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='xy' AND game_index IN (706, 707, 716, 717)"), 0)
        # Baie Selro : ligne xy ajoutée, lignes précédentes inchangées
        self.assertEqual(self.q("SELECT game_id, game_index, price, extra FROM item_game WHERE item_id=2279 ORDER BY game_id"),
                         [("bdsp", 686, None, '{"pocket":"berry"}'), ("champions", None, 400, '{"currency":"VP"}'), ("oras", 686, None, '{"pocket":"berry"}'), ("sm", 686, None, '{"pocket":"berry"}'),
                          ("sv", 686, None, '{"pocket":"berry"}'), ("sw", 686, None, '{"pocket":"berry"}'),
                          ("usum", 686, None, '{"pocket":"berry"}'), ("xy", 686, None, '{"pocket":"berry"}'),
                          ("za", 686, None, '{"pocket":"berry"}')])
        # non-régression champions + sv + za + sw + sm + usum
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)

    def test_avatar_incarnate_b2w2(self):
        for fid in ("641", "642", "645"):
            for ver in ("black-2", "white-2"):
                rows = self.q("SELECT status, detail FROM availability WHERE form_id=? AND version_id=? ORDER BY status", fid, ver)
                self.assertEqual(rows, [("form-change", "item-or-action"), ("trade-version-exclusive", "from:bw")], (fid, ver))
                # la forme Totémique source (Radar des Rêves) est un événement
                self.assertIn(("event",), self.q("SELECT status FROM availability WHERE form_id=? AND version_id=?", fid + "-therian", ver))
                cit = self.q("SELECT observed_value FROM citation WHERE table_name='availability' AND row_key=?",
                             json.dumps([fid, ver, "form-change"], separators=(",", ":")))
                self.assertEqual([json.loads(c[0]) for c in cit],
                                 [{"form_in_game_data": True, "from": [fid + "-therian"], "item": "reveal-glass"}], (fid, ver))
        # exception ciblée : rien en Noir / Blanc (pas de Miroir Sacré), pas de form-change ajouté ailleurs sur ces formes par défaut
        for fid in ("641", "642", "645"):
            for ver in ("black", "white"):
                self.assertNotIn("form-change", {r[0] for r in self.q("SELECT status FROM availability WHERE form_id=? AND version_id=?", fid, ver)})
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability WHERE form_id IN ('641', '642', '645') AND status='form-change'"), 6)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=91"), 22)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=91 AND rule='game-data' AND closed_update_id=91"), 22)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"), [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=91").startswith("Lot 9n"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        bike = json.loads((API / "item" / "919.json").read_text("utf-8"))
        self.assertEqual((bike["slug"], bike["names"]["fr"], bike["games"]["xy"]["game_index"], bike["games"]["xy"]["extra"]["alt_game_indices"]),
                         ("bike--green", "Bicyclette", 450, [713]))
        ring = json.loads((API / "item" / "739.json").read_text("utf-8"))
        self.assertEqual((ring["slug"], ring["names"]["fr"], ring["games"]["xy"]["extra"]["pocket"]), ("mega-ring", "Méga-Anneau", "key"))

class Phase9oItemsORAS(unittest.TestCase):
    """Lot 9o (Objets Lot #7) : tous les objets du sac de Pokémon Rubis Oméga / Saphir Alpha (oras).
    ItemStorage6AO.cs : 580 entrées, 579 index distincts (Pretty Feather 571 dans General et Medicine) → 575 objets uniques
    (4 doublons fusionnés : Pointeau ADN (2) 629 → 671, Météorite (2) / (3) / (4) 751 / 771 / 772 → 537) ;
    item 1 952 → 1 983 (+31 item PokeAPI, aucun id ≥ 10000) ; item_game 4 540 → 5 115 (+575 oras, dont 12 prix PokeAPI ORAS et 35 unreleased) ;
    translation 86 312 → 86 622 (+310) ; external_id 14 009 → 14 071 (+62) ; +30 écarts de noms PKHeX/PokeAPI clos (game-data).
    availability inchangée (55 304).
    Données 2026.12.31.4, update_log 92."""

    NEW = (402, 403, 434, 474, 485, 527, 528, 529, 531, 533, 534, 535, 536, 542, 770, 772, 773, 774, 775, 776, 779, 780, 782, 783, 784, 785, 815, 816, 932, 933, 934)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_oras(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        self.assertEqual(len(self.NEW), 31)
        self.assertEqual([r[0] for r in self.q("SELECT id FROM item WHERE id IN (%s) ORDER BY id" % ",".join(map(str, self.NEW)))], list(self.NEW))
        # les nouveaux objets du lot 9o existent dans oras (CS06 et CS07 aussi dans bdsp)
        for iid in self.NEW:
            if iid in (402, 403):  # CS06 et CS07 aussi dans bdsp depuis le lot 9p, dp (9s), pt (9t) et hgss (9u) ; CS06 aussi dans bw (9q) et b2w2 (9r)
                expected = [("b2w2",), ("bdsp",), ("bw",), ("dp",), ("hgss",), ("oras",), ("pt",)] if iid == 402 else [("bdsp",), ("dp",), ("hgss",), ("oras",), ("pt",)]
            elif iid == 434:  # Pass Concours aussi dans dp depuis le lot 9s et pt depuis le lot 9t
                expected = [("dp",), ("oras",), ("pt",)]
            elif iid in (474, 485):  # Cloche Claria et Cloche Onde aussi dans hgss depuis le lot 9u
                expected = [("hgss",), ("oras",)]
            else:
                expected = [("oras",)]
            if iid in (402, 403, 434, 527, 528, 529, 531, 533, 534, 535, 536, 542):  # aussi dans rs depuis le lot 9v
                expected = sorted(expected + [("rs",)])
            if iid in (402, 403, 434, 527, 528, 529, 531, 533, 534, 535, 536, 542):  # aussi dans e depuis le lot 9w
                expected = sorted(expected + [("e",)])
            if iid in (402, 403):  # aussi dans frlg depuis le lot 9x
                expected = sorted(expected + [("frlg",)])
            if iid in (402, 403):  # aussi dans gs depuis le lot 9y
                expected = sorted(expected + [("gs",)])
            if iid in (402, 403, 474):  # aussi dans c depuis le lot 9z (474 = Glas Transparent)
                expected = sorted(expected + [("c",)])
            self.assertEqual(self.q("SELECT game_id FROM item_game WHERE item_id=? ORDER BY game_id", iid), expected, iid)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 920, 925, 929, 930, 935, 936, 937)"), 0)
        self.assertEqual(self.q("SELECT id, slug FROM item WHERE id IN (402, 403, 537, 780, 815, 932, 933, 934) ORDER BY id"),
                         [(402, "hm06"), (403, "hm07"), (537, "meteorite"), (780, "contest-costume--jacket"),
                          (815, "meteorite-shard"), (932, "storage-key--sea-mauville"), (933, "ss-ticket--hoenn"),
                          (934, "contest-costume--dress")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        rows = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                      "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.NEW))
        self.assertEqual(len(rows), 310)
        for eid, lang, text in rows:
            self.assertIsNone(re.search(r"\s\((?:\d|G6-8|OR/AS|SM)\)$", text), (eid, lang, text))
        self.assertEqual(self.q("SELECT entity_id, text FROM translation WHERE entity_type='item' AND field='name' AND language_id='fr' "
                                "AND entity_id IN ('402', '537', '773', '780', '932', '933', '934') ORDER BY CAST(entity_id AS INTEGER)"),
                         [('402', 'CS06'), ('537', 'Météorite'), ('773', 'Clé Salle 1'), ('780', 'Costume Live'), ('932', 'Clé du Hangar'), ('933', 'Passe Bateau'), ('934', 'Robe Live')])
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"), [("*", "game-data", 2436)])
        self.assertEqual(self.q("SELECT system, COUNT(*) FROM external_id WHERE entity_type='item' GROUP BY 1 ORDER BY 1"),
                         [("game-index", 2436), ("slug", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_oras(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='oras'"), 575)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='oras' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='oras'"), 575)
        # aucun autre jeu traité
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='oras' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000),
                          (13, 1000), (14, 300), (15, 1000), (305, 5000)])
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='oras' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 305, "machine": 107, "berry": 67, "medicine": 53, "key": 43})
        # Pretty Feather 571 : General et Medicine dans PKHeX → poche General
        self.assertEqual(self.q("SELECT extra FROM item_game WHERE game_id='oras' AND game_index=571"), [('{"pocket":"general"}',)])
        # flûtes déplacées dans Medicine en oras ; toujours General en xy
        self.assertEqual(self.q("SELECT game_index, json_extract(extra, '$.pocket') FROM item_game WHERE game_id='oras' "
                                "AND game_index IN (65, 66, 67) ORDER BY game_index"), [(65, "medicine"), (66, "medicine"), (67, "medicine")])
        self.assertEqual(self.q("SELECT json_extract(extra, '$.pocket') FROM item_game WHERE game_id='xy' AND game_index IN (65, 66, 67)"),
                         [("general",)] * 3)
        # 35 index de la liste Unreleased partagée avec ItemStorage6XY
        self.assertEqual(self.q("SELECT game_index FROM item_game WHERE game_id='oras' AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index"),
                         [(i,) for i in (5, 16, *range(492, 501), *range(548, 564), 576, 584, 585, *range(587, 591), 715)])
        # 4 doublons fusionnés
        alt = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='oras' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")
        self.assertEqual([(i, g, json.loads(e)["alt_game_indices"]) for i, g, e in alt],
                         [(537, 729, [751, 771, 772]), (671, 628, [629])])
        # objets clé commentés « Illegal » dans PKHeX : absents
        illegal = {716, 717, 723, 745, 746, 747, 748, 749, 750, 766}
        indices = set()
        for g, e in self.q("SELECT game_index, extra FROM item_game WHERE game_id='oras'"):
            indices.add(g)
            indices.update(json.loads(e).get("alt_game_indices", []))
        self.assertEqual(len(indices), 579)
        self.assertFalse(indices & illegal)
        # objets propres à X / Y absents d'oras
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='oras' AND item_id IN (734, 739, 919)"), 0)
        self.assertEqual(self.q("SELECT game_id, game_index, price, extra FROM item_game WHERE item_id=2279 ORDER BY game_id"),
                         [('bdsp', 686, None, '{"pocket":"berry"}'), ('champions', None, 400, '{"currency":"VP"}'), ('oras', 686, None, '{"pocket":"berry"}'), ('sm', 686, None, '{"pocket":"berry"}'), ('sv', 686, None, '{"pocket":"berry"}'), ('sw', 686, None, '{"pocket":"berry"}'), ('usum', 686, None, '{"pocket":"berry"}'), ('xy', 686, None, '{"pocket":"berry"}'), ('za', 686, None, '{"pocket":"berry"}')])
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=92"), 30)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=92 AND rule='game-data' AND closed_update_id=92"), 30)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"), [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=92").startswith("Lot 9o"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (793, "swampertite", "Laggronite", 752, "general"),
                (794, "sceptilite", "Jungkite", 753, "general"),
                (810, "salamencite", "Drattakite", 769, "general"),
                (467, "red-orb", "Gemme Rouge", 534, "general"),
                (468, "blue-orb", "Gemme Bleue", 535, "general"),
                (806, "prison-bottle", "Vase Scellé", 765, "key"),
                (537, "meteorite", "Météorite", 729, "key")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["oras"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9pItemsBDSP(unittest.TestCase):
    """Lot 9p (Objets Lot #8) : tous les objets du sac de Pokémon Diamant Étincelant / Perle Scintillante (bdsp).
    ItemStorage8BDSP.cs : 472 index distincts → 472 objets (aucun doublon) ; 15 index Unreleased.
    item 1 983 → 2 019 (+21 item PokeAPI, +15 hors PokeAPI 11808–11822) ; item_game 5 115 → 5 587 (+472 bdsp) ;
    translation 86 622 → 86 982 (+360) ; external_id 14 071 → 14 143 (+72) ; +45 écarts clos (game-data).
    availability inchangée (55 304).
    Données 2027.01.01.8, update_log 99."""

    POKEAPI = (404, 405, 409, 410, 415, 416, 420, 425, 426, 428, 429, 430, 431, 432, 436, 437, 438, 439, 440, 441, 445)
    OTHER = tuple(range(11808, 11823))
    NEW = POKEAPI + OTHER

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_bdsp(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid in self.NEW:
            # Plume Lune 430 aussi dans b2w2 depuis le lot 9r ; objets de Sinnoh aussi dans dp depuis le lot 9s et pt depuis le lot 9t
            expected = [("b2w2",), ("bdsp",)] if iid == 430 else [("bdsp",)]
            if iid in (404, 405, 409, 410, 415, 416, 420, 425, 426, 428, 429, 430, 431, 432, 436, 437, 438, 439, 440, 441):
                expected.append(("dp",))
            if iid in (404, 405, 409, 410, 415, 416, 420, 425, 426, 428, 429, 430, 431, 432, 436, 437, 438, 439, 440, 441, 445):
                expected.append(("pt",))
            if iid in (404, 441):  # aussi dans hgss depuis le lot 9u
                expected.append(("hgss",))
                expected.sort()
            if iid in (404, 440):  # aussi dans rs depuis le lot 9v
                expected.append(("rs",))
                expected.sort()
            if iid in (404, 440):  # aussi dans e depuis le lot 9w
                expected.append(("e",))
                expected.sort()
            if iid in (404, 420, 445):  # aussi dans frlg depuis le lot 9x
                expected.append(("frlg",))
                expected.sort()
            if iid == 441:  # Potion Secrète aussi dans gs depuis le lot 9y
                expected.append(("gs",))
                expected.sort()
            if iid == 441:  # Potion Secrète aussi dans c depuis le lot 9z
                expected.append(("c",))
                expected.sort()
            if iid == 445:  # Clé Secrète aussi dans rb depuis le lot 10a
                expected.append(("rb",))
                expected.sort()
            if iid == 445:  # Clé Secrète aussi dans y depuis le lot 10b
                expected.append(("y",))
                expected.sort()
            if iid == 445:  # Clé Secrète aussi dans lgpe depuis le lot 10c
                expected.append(("lgpe",))
                expected.sort()
            if iid in (432, 441):  # aussi dans la depuis le lot 10d
                expected = sorted(expected + [("la",)])
            self.assertEqual(sorted(self.q("SELECT game_id FROM item_game WHERE item_id=?", iid)), expected, iid)
        rows = self.q("SELECT i.id, i.slug, i.category, g.game_index FROM item i JOIN item_game g ON g.item_id=i.id "
                      "WHERE g.game_id='bdsp' AND i.id >= 10000 ORDER BY i.id")
        self.assertEqual([(r[0], r[1]) for r in rows], [
            (11808, "mysterious-shard-s"), (11809, "mysterious-shard-l"), (11810, "digger-drill"),
            (11811, "kanto-slate"), (11812, "johto-slate"), (11813, "soul-slate"), (11814, "rainbow-slate"),
            (11815, "squall-slate"), (11816, "oceanic-slate"), (11817, "tectonic-slate"), (11818, "stratospheric-slate"),
            (11819, "genome-slate"), (11820, "discovery-slate"), (11821, "distortion-slate"), (11822, "ds-sounds")])
        for iid, slug, cat, index in rows:
            self.assertEqual(iid, 10000 + index)
            self.assertEqual(cat, "event-items" if iid == 11822 else "loot")
            self.assertEqual(self.q("SELECT system, value FROM external_id WHERE entity_type='item' AND entity_id=? ORDER BY system", str(iid)),
                             [("game-index", str(index)), ("slug", slug)])
        # les objets hors PokeAPI de SV et Z-A restent inchangés
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (12417, 12588, 12684) ORDER BY id"),
                         [("simple-chairs",), ("key-to-room-202",), ("canari-bread",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.NEW))
        self.assertEqual(len(names), 360)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|G4|HG/SS|DPPt|Pt)\)$", text), (eid, lang, text))
        fr = dict(self.q("SELECT CAST(entity_id AS INTEGER), text FROM translation WHERE entity_type='item' AND field='name' "
                         "AND language_id='fr' AND entity_id IN ('404','436','440','441','445','11810','11822')"))
        self.assertEqual(fr, {404: "CS08", 436: "Colis", 440: "Clé du Hangar", 441: "Remède Secret", 445: "Clé Secrète",
                              11810: "Foreuse", 11822: "Lecteur DS"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_bdsp(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='bdsp'"), 472)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='bdsp'"), 472)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='bdsp' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 179, "machine": 100, "berry": 65, "key": 32, "treasure": 31,
                                   "medicine": 29, "balls": 27, "battle": 9})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='bdsp' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")],
                         [5, 16, 44, 499, 500, 537, 565, 566, 567, 568, 569, 570, 576, 849, 851])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='bdsp' "
                                  "AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='bdsp' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000),
                          (13, 1000), (14, 300), (15, 1000)])
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='bdsp' AND game_index IN (450, 686) ORDER BY game_index"),
                         [(919, 450), (2279, 686)])
        # anciennes CS01–CS08, appelées CT93–CT100 dans BDSP ; distinctes des CT des jeux suivants
        hm = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='bdsp' AND game_index BETWEEN 420 AND 427 ORDER BY game_index")
        self.assertEqual([(i, g) for i, g, e in hm], [(397 + k, 420 + k) for k in range(8)])
        for k, (i, g, e) in enumerate(hm):
            note = json.loads(e)["note"]
            self.assertIn(f"CS{k + 1:02d}", note)
            self.assertIn(f"CT{93 + k}", note)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='bdsp' AND item_id IN (659, 660, 661, 745, 746, 747, 748, 749)"), 0)
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540), ("oras", 575)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=93"), 45)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=93 AND rule='game-data' AND closed_update_id=93"), 45)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=93").startswith("Lot 9p"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (11808, "mysterious-shard-s", "Éclat Étrange S", 1808, "treasure"),
                (11811, "kanto-slate", "Tablette Kanto", 1811, "treasure"),
                (11822, "ds-sounds", "Lecteur DS", 1822, "key"),
                (403, "hm07", "CS07", 426, "machine"),
                (404, "hm08", "CS08", 427, "machine"),
                (405, "explorer-kit", "Explorakit", 428, "key")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["bdsp"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9qItemsBW(unittest.TestCase):
    """Lot 9q (Objets Lot #9) : tous les objets du sac de Pokémon Noir / Blanc (bw).
    ItemStorage5.cs + ItemStorage5BW.cs : 492 entrées, 491 index distincts (Bonbon Rage 504 dans Key et Medicine) → 490 objets
    (1 doublon fusionné : Vokit (F) 626 → Vokit 621, item 662) ; 17 index Unreleased.
    item 2 019 → 2 046 (+27 item PokeAPI, aucun hors PokeAPI) ; item_game 5 587 → 6 077 (+490 bw) ;
    translation 86 982 → 87 252 (+270) ; external_id 14 143 → 14 197 (+54) ; +16 écarts clos (game-data).
    availability inchangée (55 304).
    Données 2026.12.31.6, update_log 94."""

    NEW = (95, 96, 97, 98, 414, 513, 569, 570, 571, 572, 573, 574, 575, 576, 577, 578, 579,
           615, 616, 619, 620, 657, 658, 662, 664, 665, 666)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_bw(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        bw_only = (513, 615, 620, 664, 665, 666)  # objets clé absents du sac de b2w2 (lot 9r)
        for iid in self.NEW:
            games = [r[0] for r in self.q("SELECT game_id FROM item_game WHERE item_id=? ORDER BY game_id", iid)]
            expected = ["bw"] if iid in bw_only else ["b2w2", "bw"]
            if iid in (95, 96, 97, 98, 414):  # aussi dans dp depuis le lot 9s et pt depuis le lot 9t
                expected = sorted(expected + ["dp", "pt"])
            if iid in (95, 96, 97, 98, 414, 513):  # aussi dans hgss depuis le lot 9u
                expected = sorted(expected + ["hgss"])
            self.assertEqual(games, expected, iid)
            index, slug = self.q("SELECT g.game_index, i.slug FROM item_game g JOIN item i ON i.id=g.item_id WHERE g.item_id=? AND g.game_id='bw'", iid)[0]
            self.assertEqual(self.q("SELECT system, value FROM external_id WHERE entity_type='item' AND entity_id=? ORDER BY system", str(iid)),
                             [("game-index", str(index)), ("slug", slug)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 922, 923, 925)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.NEW))
        self.assertEqual(len(names), 270)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F)\)$", text), (eid, lang, text))
        fr = dict(self.q("SELECT CAST(entity_id AS INTEGER), text FROM translation WHERE entity_type='item' AND field='name' "
                         "AND language_id='fr' AND entity_id IN ('615','616','620','657','658','662','664','665','666')"))
        self.assertEqual(fr, {615: "Passe Liberté", 616: "Offrisphère", 620: "Crâne Dragon", 657: "Galet Blanc",
                              658: "Galet Noir", 662: "Vokit", 664: "Courrier 1", 665: "Courrier 2", 666: "Courrier 3"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_bw(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='bw'"), 490)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='bw'"), 490)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        # les objets clé propres à Noir 2 / Blanc 2 restent absents de bw (b2w2 traité au lot 9r)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='b2w2'"), 496)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='bw' AND (game_index >= 627 OR game_index IN (453, 458))"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='bw' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='bw' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 261, "key": 17, "machine": 101, "medicine": 47, "berry": 64})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='bw' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")],
                         [5, 16, *range(260, 265), *range(492, 501), 576])
        self.assertEqual([(i, g, json.loads(e)) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='bw' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL")],
            [(662, 621, {"alt_game_indices": [626], "pocket": "key"})])
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='bw' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000),
                          (11, 1000), (13, 1000), (14, 300), (15, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='bw' AND game_index IN (226, 227, 356, 450, 504)")}
        self.assertEqual(rows, {226: (203, "general"), 227: (204, "general"), 356: (333, "machine"),
                                450: (919, "key"), 504: (466, "medicine")})
        # CS01–CS06 gardent leurs ids de CS ; CT93–CT95 sont les CT propres à Noir / Blanc
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='bw' AND game_index BETWEEN 420 AND 427 ORDER BY game_index"),
                         [(397 + k, 420 + k) for k in range(6)])
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='bw' AND game_index BETWEEN 618 AND 620 ORDER BY game_index"),
                         [(659, 618), (660, 619), (661, 620)])
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=94"), 16)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=94 AND rule='game-data' AND closed_update_id=94"), 16)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=94").startswith("Lot 9q"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (662, "xtransceiver", "Vokit", 621, "key"),
                (615, "liberty-pass", "Passe Liberté", 574, "key"),
                (657, "light-stone", "Galet Blanc", 616, "key"),
                (658, "dark-stone", "Galet Noir", 617, "key"),
                (620, "dragon-skull", "Crâne Dragon", 579, "key"),
                (402, "hm06", "CS06", 425, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["bw"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9rItemsB2W2(unittest.TestCase):
    """Lot 9r (Objets Lot #10) : tous les objets du sac de Pokémon Noir 2 / Blanc 2 (b2w2).
    ItemStorage5.cs + ItemStorage5B2W2.cs : 500 entrées, 499 index distincts (Bonbon Rage 504 dans Key et Medicine) → 496 objets
    (3 doublons fusionnés : Vokit (F) 626 → 621, item 662 ; Pointeau ADN (2) 629 → 628, item 671 ;
    Objet Trouvé (F) 637 → 636, item 679) ; 17 index Unreleased.
    item 2 046 → 2 053 (+7 item PokeAPI, aucun hors PokeAPI) ; item_game 6 077 → 6 573 (+496 b2w2) ;
    translation 87 252 → 87 322 (+70) ; external_id 14 197 → 14 211 (+14) ; +5 écarts clos (game-data).
    availability inchangée (55 304).
    Données 2026.12.31.7, update_log 95."""

    NEW = (435, 670, 673, 676, 677, 678, 679)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_b2w2(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid in self.NEW:
            # Pierre Magma 435 aussi dans dp depuis le lot 9s et pt depuis le lot 9t
            self.assertEqual(sorted(self.q("SELECT game_id FROM item_game WHERE item_id=?", iid)),
                             [("b2w2",), ("dp",), ("pt",)] if iid == 435 else [("b2w2",)], iid)
            index, slug = self.q("SELECT g.game_index, i.slug FROM item_game g JOIN item i ON i.id=g.item_id WHERE g.item_id=? AND g.game_id='b2w2'", iid)[0]
            self.assertEqual(self.q("SELECT system, value FROM external_id WHERE entity_type='item' AND entity_id=? ORDER BY system", str(iid)),
                             [("game-index", str(index)), ("slug", slug)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 922, 923, 924, 925, 926, 927)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.NEW))
        self.assertEqual(len(names), 70)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G5)\)$", text), (eid, lang, text))
        fr = dict(self.q("SELECT CAST(entity_id AS INTEGER), text FROM translation WHERE entity_type='item' AND field='name' "
                         "AND language_id='fr' AND entity_id IN ('435','670','673','676','677','678','679','681')"))
        self.assertEqual(fr, {435: "Pierre Magma", 670: "Boîte Médailles", 673: "Permis", 676: "Carte Plasma",
                              677: "Mouchoir Sale", 678: "Nikodule", 679: "Objet Trouvé", 681: "Miroir Sacré"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_b2w2(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='b2w2'"), 496)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='b2w2'"), 496)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        # objets clé propres à Noir / Blanc absents de b2w2 ; Miroir Sacré présent
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='b2w2' AND game_index IN (533, 574, 579, 623, 624, 625)"), 0)
        self.assertEqual(self.q("SELECT g.item_id, i.slug, json_extract(g.extra, '$.pocket') FROM item_game g JOIN item i ON i.id=g.item_id "
                                "WHERE g.game_id='b2w2' AND g.game_index=638"), [(681, "reveal-glass", "key")])
        # les objets communs à bw et b2w2 ont les mêmes identifiants, poches et doublons
        bw = {i: (g, x) for i, g, x in self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='bw' AND game_index NOT IN (533, 574, 579, 623, 624, 625)")}
        b2 = {i: (g, x) for i, g, x in self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='b2w2'")}
        self.assertEqual({i: b2.get(i) for i in bw}, bw)
        self.assertEqual({i: b2[i][0] for i in set(b2) - set(bw)},
                         {430: 453, 435: 458, 670: 627, 671: 628, 673: 630, 674: 631, 675: 632,
                          676: 633, 677: 634, 678: 635, 679: 636, 681: 638})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='b2w2' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='b2w2' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 261, "key": 23, "machine": 101, "medicine": 47, "berry": 64})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='b2w2' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")],
                         [5, 16, *range(260, 265), *range(492, 501), 576])
        self.assertEqual([(i, g, json.loads(e)) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='b2w2' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL ORDER BY item_id")],
            [(662, 621, {"alt_game_indices": [626], "pocket": "key"}),
             (671, 628, {"alt_game_indices": [629], "pocket": "key"}),
             (679, 636, {"alt_game_indices": [637], "pocket": "key"})])
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='b2w2' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000),
                          (11, 1000), (13, 1000), (14, 300), (15, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='b2w2' AND game_index IN (226, 227, 356, 450, 504)")}
        self.assertEqual(rows, {226: (203, "general"), 227: (204, "general"), 356: (333, "machine"),
                                450: (919, "key"), 504: (466, "medicine")})
        # CS01–CS06 gardent leurs ids de CS ; CT93–CT95 sont les CT propres à Noir 2 / Blanc 2
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='b2w2' AND game_index BETWEEN 420 AND 427 ORDER BY game_index"),
                         [(397 + k, 420 + k) for k in range(6)])
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='b2w2' AND game_index BETWEEN 618 AND 620 ORDER BY game_index"),
                         [(659, 618), (660, 619), (661, 620)])
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=95"), 5)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=95 AND rule='game-data' AND closed_update_id=95"), 5)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=95").startswith("Lot 9r"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (681, "reveal-glass", "Miroir Sacré", 638, "key"),
                (679, "dropped-item", "Objet Trouvé", 636, "key"),
                (671, "dna-splicers", "Pointeau ADN", 628, "key"),
                (662, "xtransceiver", "Vokit", 621, "key"),
                (677, "grubby-hanky", "Mouchoir Sale", 634, "key"),
                (402, "hm06", "CS06", 425, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["b2w2"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9sItemsDP(unittest.TestCase):
    """Lot 9s (Objets Lot #11) : tous les objets du sac de Pokémon Diamant / Perle (dp).
    ItemStorage4.cs + ItemStorage4DP.cs : 440 entrées, 440 index distincts → 440 objets, aucun doublon fusionné ;
    2 index Unreleased dans le sac (16, 147).
    item 2 053 → 2 073 (+20 item PokeAPI, aucun hors PokeAPI) ; item_game 6 573 → 7 013 (+440 dp) ;
    translation 87 322 → 87 522 (+200) ; external_id 14 211 → 14 251 (+40) ; +23 écarts clos (game-data).
    availability inchangée (55 304).
    Données 2027.01.01.8, update_log 99."""

    NEW = (*range(114, 126), 406, 407, 411, 412, 413, 418, 421, 433)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_dp(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid in self.NEW:
            expected = [("dp",), ("hgss",), ("pt",)] if iid in (114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 411, 412, 421, 433) else [("dp",), ("pt",)]  # hgss depuis le lot 9u
            if iid in (421, 433):  # aussi dans rs depuis le lot 9v
                expected = sorted(expected + [("rs",)])
            if iid in (421, 433):  # aussi dans e depuis le lot 9w
                expected = sorted(expected + [("e",)])
            if iid in (421, 433):  # aussi dans frlg depuis le lot 9x
                expected = sorted(expected + [("frlg",)])
            if iid in (421, 433):  # aussi dans gs depuis le lot 9y
                expected = sorted(expected + [("gs",)])
            if iid in (421, 433):  # aussi dans c depuis le lot 9z
                expected = sorted(expected + [("c",)])
            if iid in (421, 433):  # Boîte Jetons et Passe Bateau aussi dans rb depuis le lot 10a
                expected = sorted(expected + [("rb",)])
            if iid in (421, 433):  # Boîte Jetons et Passe Bateau aussi dans y depuis le lot 10b
                expected = sorted(expected + [("y",)])
            if iid == 433:  # Passe Bateau aussi dans lgpe depuis le lot 10c
                expected = sorted(expected + [("lgpe",)])
            if iid in (418,):  # aussi dans la depuis le lot 10d
                expected = sorted(expected + [("la",)])
            self.assertEqual(sorted(self.q("SELECT game_id FROM item_game WHERE item_id=?", iid)), expected, iid)
            index, slug = self.q("SELECT g.game_index, i.slug FROM item_game g JOIN item i ON i.id=g.item_id WHERE g.item_id=? AND g.game_id='dp'", iid)[0]
            self.assertEqual(self.q("SELECT system, value FROM external_id WHERE entity_type='item' AND entity_id=? ORDER BY system", str(iid)),
                             [("game-index", str(index)), ("slug", slug)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à dp
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='dp'")},
                         {"ja", "en", "fr", "de", "it", "es", "ko"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.NEW))
        self.assertEqual(len(names), 200)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G4|HG/SS|DPPt|Pt)\)$", text), (eid, lang, text))
        mail = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='114'"))
        self.assertEqual(mail, {"ja": "グラスメール", "en": "Grass Mail", "fr": "Lettre Herbe", "de": "Wiesenbrief",
                                "it": "Mess. Erba", "es": "Carta Hierba", "es-419": "Carta Hierba", "ko": "잔디메일",
                                "zh-Hans": "青草邮件", "zh-Hant": "青草郵件"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_dp(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='dp'"), 440)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='dp'"), 440)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id = 'hgss'"), 451)
        # ni Orbe Platine, ni objets propres aux jeux suivants
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='dp' AND game_index IN (5, 112, 499, 500, 504, 618)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='dp' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='dp' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 161, "key": 37, "machine": 100, "mail": 12, "medicine": 38,
                                   "berry": 64, "balls": 15, "battle": 13})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='dp' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")], [16, 147])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='dp' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='dp' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (8, 1000), (9, 1000), (10, 1000),
                          (11, 1000), (13, 1000), (14, 300), (15, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='dp' AND game_index IN (226, 227, 356, 450, 453)")}
        self.assertEqual(rows, {226: (203, "general"), 227: (204, "general"), 356: (333, "machine"),
                                450: (919, "key"), 453: (430, "key")})
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='dp' AND game_index BETWEEN 420 AND 427 ORDER BY game_index"),
                         [(397 + k, 420 + k) for k in range(8)])
        # Lettres de gén. 4 distinctes des Lettres modernes qui utilisent les mêmes index dès la gén. 5
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='dp' AND game_index BETWEEN 137 AND 148 ORDER BY game_index")],
                         list(range(114, 126)))
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='bw' AND game_index BETWEEN 137 AND 148 ORDER BY game_index")],
                         list(range(568, 580)))
        bdsp = dict(self.q("SELECT game_index, item_id FROM item_game WHERE game_id='bdsp'"))
        dp = dict(self.q("SELECT game_index, item_id FROM item_game WHERE game_id='dp'"))
        self.assertEqual({g: dp[g] for g in dp if g in bdsp}, {g: bdsp[g] for g in dp if g in bdsp})
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=96"), 23)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=96 AND rule='game-data' AND closed_update_id=96"), 23)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=96").startswith("Lot 9s"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (114, "grass-mail", "Lettre Herbe", 137, "mail"),
                (124, "mosaic-mail", "Lettremosaik", 147, "mail"),
                (418, "red-chain", "Chaîne Rouge", 441, "key"),
                (406, "loot-sack", "Sac Butin", 429, "key"),
                (919, "bike--green", "Bicyclette", 450, "key"),
                (404, "hm08", "CS08", 427, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["dp"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9tItemsPt(unittest.TestCase):
    """Lot 9t (Objets Lot #12) : tous les objets du sac de Pokémon Platine (pt).
    ItemStorage4.cs + ItemStorage4Pt.cs : 444 entrées, 444 index distincts → 444 objets, aucun doublon fusionné ;
    2 index Unreleased dans le sac (16, 147).
    item 2 073 inchangé (444 item existants réutilisés, aucun hors PokeAPI) ; item_game 7 013 → 7 457 (+444 pt) ;
    translation 87 522 inchangé ; external_id 14 251 inchangé ; discrepancy 8 255 inchangé.
    availability inchangée (55 304).
    Données 2027.01.01.8, update_log 99."""

    ADDED = (442, 443, 444, 445)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_pt(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid in self.ADDED:
            self.assertEqual(self.q("SELECT game_index FROM item_game WHERE item_id=? AND game_id='pt'", iid),
                             [(112 if iid == 442 else iid + 22,)], iid)
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE item_id=? AND game_id = 'dp'", iid), 0)
            # HGSS (lot 9u) reprend 442, 443 et 444, mais pas la Clé Secrète 445
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE item_id=? AND game_id = 'hgss'", iid), 0 if iid == 445 else 1)
            slug = self.one("SELECT slug FROM item WHERE id=?", iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à pt
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='pt'")},
                         {"ja", "en", "fr", "de", "it", "es", "ko"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in (*range(114, 126), *self.ADDED)))
        self.assertEqual(len(names), 160)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G4|HG/SS|DPPt|Pt)\)$", text), (eid, lang, text))
        mail = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='114'"))
        self.assertEqual(mail, {"ja": "グラスメール", "en": "Grass Mail", "fr": "Lettre Herbe", "de": "Wiesenbrief",
                                "it": "Mess. Erba", "es": "Carta Hierba", "es-419": "Carta Hierba", "ko": "잔디메일",
                                "zh-Hans": "青草邮件", "zh-Hant": "青草郵件"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_pt(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='pt'"), 444)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='pt'"), 444)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id = 'hgss'"), 451)
        # ni Safari Ball, ni objets propres aux jeux suivants
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='pt' AND game_index IN (5, 499, 500, 504, 618)"), 0)
        self.assertEqual(self.q("SELECT item_id, game_index, json_extract(extra, '$.pocket') FROM item_game "
                                "WHERE game_id='pt' AND game_index IN (112, 465, 466, 467) ORDER BY game_index"),
                         [(442, 112, "general"), (443, 465, "key"), (444, 466, "key"), (445, 467, "key")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='pt' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='pt' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 162, "key": 40, "machine": 100, "mail": 12, "medicine": 38,
                                   "berry": 64, "balls": 15, "battle": 13})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='pt' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")], [16, 147])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='pt' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='pt' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (8, 1000), (9, 1000), (10, 1000),
                          (11, 1000), (13, 1000), (14, 300), (15, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='pt' AND game_index IN (226, 227, 356, 450, 453)")}
        self.assertEqual(rows, {226: (203, "general"), 227: (204, "general"), 356: (333, "machine"),
                                450: (919, "key"), 453: (430, "key")})
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='pt' AND game_index BETWEEN 420 AND 427 ORDER BY game_index"),
                         [(397 + k, 420 + k) for k in range(8)])
        # Lettres de gén. 4 distinctes des Lettres modernes qui utilisent les mêmes index dès la gén. 5
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='pt' AND game_index BETWEEN 137 AND 148 ORDER BY game_index")],
                         list(range(114, 126)))
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='bw' AND game_index BETWEEN 137 AND 148 ORDER BY game_index")],
                         list(range(568, 580)))
        bdsp = dict(self.q("SELECT game_index, item_id FROM item_game WHERE game_id='bdsp'"))
        pt = dict(self.q("SELECT game_index, item_id FROM item_game WHERE game_id='pt'"))
        self.assertEqual({g: pt[g] for g in pt if g in bdsp}, {g: bdsp[g] for g in pt if g in bdsp})
        # mêmes rattachements, poches et prix que dp (lot 9s), plus les 4 objets apparus dans Platine
        dp = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='dp'")}
        pt_rows = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='pt'")}
        self.assertEqual({g: pt_rows[g] for g in dp}, dp)
        self.assertEqual(set(pt_rows) - set(dp), {112, 465, 466, 467})
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496), ("dp", 440)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=97"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=97 AND rule='game-data' AND closed_update_id=97"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=97").startswith("Lot 9t"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (442, "griseous-orb", "Orbe Platiné", 112, "general"),
                (443, "vs-recorder", "Magnéto VS", 465, "key"),
                (444, "gracidea", "Gracidée", 466, "key"),
                (445, "secret-key", "Clé Secrète", 467, "key"),
                (114, "grass-mail", "Lettre Herbe", 137, "mail"),
                (124, "mosaic-mail", "Lettremosaik", 147, "mail"),
                (418, "red-chain", "Chaîne Rouge", 441, "key"),
                (406, "loot-sack", "Sac Butin", 429, "key"),
                (919, "bike--green", "Bicyclette", 450, "key"),
                (404, "hm08", "CS08", 427, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["pt"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9uItemsHGSS(unittest.TestCase):
    """Lot 9u (Objets Lot #13) : tous les objets du sac de Pokémon Or HeartGold / Argent SoulSilver (hgss).
    ItemStorage4.cs + ItemStorage4HGSS.cs : 451 entrées, 451 index distincts → 451 objets, aucun doublon fusionné ;
    4 index Unreleased dans le sac (16, 147, 499, 500).
    item 2 073 → 2 092 (432 item existants réutilisés, 19 nouveaux PokeAPI, aucun hors PokeAPI) ;
    item_game 7 457 → 7 908 (+451 hgss) ; translation 87 522 → 87 712 (+190) ; external_id 14 251 → 14 289 (+38) ;
    discrepancy 8 255 → 8 281 (+26 écarts de noms clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.8, update_log 99."""
    ADDED = (446, 447, 448, 469, 470, 471, 472, 473, 475, 476, 477, 478, 479, 480, 481, 482, 483, 484, 514)

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_hgss(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        expected = {446: 468, 447: 470, 448: 477, 469: 532, 470: 536, 471: 469, 472: 472, 473: 473, 475: 475, 476: 476, 477: 478, 478: 479, 479: 480, 480: 481, 481: 482, 482: 483, 483: 484, 484: 502, 514: 501}
        for iid in self.ADDED:
            want = [("hgss", expected[iid])]
            if iid == 475:  # Carte Magnétique aussi dans frlg depuis le lot 9x
                want = [("frlg", 355)] + want
            gs = {448: 175, 473: 103, 475: 127, 476: 133, 477: 66, 478: 130, 479: 134, 480: 128, 481: 71, 482: 178, 483: 69}
            if iid in gs:  # aussi dans gs depuis le lot 9y
                want = sorted(want + [("gs", gs[iid])])
            crystal = {**gs, 472: 116}
            if iid in crystal:  # aussi dans c depuis le lot 9z
                want = sorted(want + [("c", crystal[iid])])
            if iid == 475:  # Carte Magnétique aussi dans rb depuis le lot 10a
                want = sorted(want + [("rb", 48)])
            if iid == 475:  # Carte Magnétique aussi dans y depuis le lot 10b
                want = sorted(want + [("y", 48)])
            if iid == 475:  # Carte Magnétique aussi dans lgpe depuis le lot 10c
                want = sorted(want + [("lgpe", 876)])
            self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=? ORDER BY game_id", iid), want, iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='game-index'", str(iid)),
                             [(str(expected[iid]),)])
            slug = self.one("SELECT slug FROM item WHERE id=?", iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à hgss
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='hgss'")},
                         {"ja", "en", "fr", "de", "it", "es", "ko"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in (*range(114, 126), *self.ADDED)))
        self.assertEqual(len(names), 310)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G4|HG/SS|DPPt|Pt)\)$", text), (eid, lang, text))
        mail = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='114'"))
        self.assertEqual(mail, {"ja": "グラスメール", "en": "Grass Mail", "fr": "Lettre Herbe", "de": "Wiesenbrief",
                                "it": "Mess. Erba", "es": "Carta Hierba", "es-419": "Carta Hierba", "ko": "잔디메일",
                                "zh-Hans": "青草邮件", "zh-Hant": "青草郵件"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_hgss(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='hgss'"), 451)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='hgss'"), 451)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='y'"), 124)
        # ni Safari Ball, ni Noigrumes (rangées dans la Boîte Noigrume), ni Cartes Données, ni objet des jeux suivants
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='hgss' AND "
                                  "(game_index IN (5, 618) OR game_index BETWEEN 485 AND 491 OR game_index BETWEEN 505 AND 531)"), 0)
        self.assertEqual(self.q("SELECT item_id, game_index, json_extract(extra, '$.pocket') FROM item_game "
                                "WHERE game_id='hgss' AND game_index BETWEEN 492 AND 504 ORDER BY game_index"),
                         [(453, 492, "balls"), (450, 493, "balls"), (449, 494, "balls"), (452, 495, "balls"),
                          (455, 496, "balls"), (454, 497, "balls"), (451, 498, "balls"), (457, 499, "balls"),
                          (456, 500, "balls"), (514, 501, "key"), (484, 502, "key"), (485, 503, "key"), (466, 504, "key")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='hgss' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='hgss' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 162, "key": 38, "machine": 100, "mail": 12, "medicine": 38,
                                   "berry": 64, "balls": 24, "battle": 13})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='hgss' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")], [16, 147, 499, 500])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='hgss' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='hgss' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000), (13, 1000), (14, 300), (15, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='hgss' AND game_index IN (226, 227, 356, 450, 453)")}
        self.assertEqual(rows, {226: (203, "general"), 227: (204, "general"), 356: (333, "machine"),
                                450: (919, "key")})
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='hgss' AND game_index BETWEEN 420 AND 427 ORDER BY game_index"),
                         [(397 + k, 420 + k) for k in range(8)])
        # Lettres de gén. 4 distinctes des Lettres modernes qui utilisent les mêmes index dès la gén. 5
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='hgss' AND game_index BETWEEN 137 AND 148 ORDER BY game_index")],
                         list(range(114, 126)))
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='bw' AND game_index BETWEEN 137 AND 148 ORDER BY game_index")],
                         list(range(568, 580)))
        bdsp = dict(self.q("SELECT game_index, item_id FROM item_game WHERE game_id='bdsp'"))
        pt = dict(self.q("SELECT game_index, item_id FROM item_game WHERE game_id='hgss'"))
        self.assertEqual({g: pt[g] for g in pt if g in bdsp}, {g: bdsp[g] for g in pt if g in bdsp})
        # mêmes rattachements et poches que pt (lot 9t) pour les 416 index communs
        pt = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='pt'")}
        hs = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='hgss'")}
        common = set(pt) & set(hs)
        self.assertEqual(len(common), 416)
        self.assertEqual(len(set(pt) - set(hs)), 28)
        self.assertEqual(set(hs) - set(pt), set(range(468, 485)) | {501, 502, 503, 504, 532, 533, 534, 535, 536} | set(range(492, 501)))
        for g in common:
            self.assertEqual((hs[g][0], hs[g][2]), (pt[g][0], pt[g][2]), g)
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496), ("dp", 440), ("pt", 444)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=98"), 26)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=98 AND rule='game-data' AND closed_update_id=98"), 26)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=98").startswith("Lot 9u"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (446, "apricorn-box", "Boîte Noigrume", 468, "key"),
                (453, "fast-ball", "Speed Ball", 492, "balls"),
                (450, "level-ball", "Niveau Ball", 493, "balls"),
                (475, "card-key", "Carte Magnétique", 475, "key"),
                (469, "jade-orb", "Orbe Vert", 532, "key"),
                (114, "grass-mail", "Lettre Herbe", 137, "mail"),
                (124, "mosaic-mail", "Lettremosaik", 147, "mail"),
                (919, "bike--green", "Bicyclette", 450, "key"),
                (404, "hm08", "CS08", 427, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["hgss"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9vItemsRS(unittest.TestCase):
    """Lot 9v (Objets Lot #14) : tous les objets du sac de Pokémon Rubis / Saphir (rs).
    ItemStorage3RS.cs : 281 entrées, 281 index distincts → 281 objets, aucun doublon fusionné ;
    2 index Unreleased dans le sac (5, 44).
    item 2 092 → 2 111 (262 item existants réutilisés, 19 nouveaux PokeAPI, aucun hors PokeAPI) ;
    item_game 7 908 → 8 189 (+281 rs) ; translation 87 712 → 87 902 (+190) ; external_id 14 289 → 14 327 (+38) ;
    discrepancy 8 281 → 8 304 (+23 écarts de noms clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.4, update_log 99."""
    EXPECTED = {**{515 + k: 121 + k for k in range(12)}, 530: 269, 532: 273, 538: 281, 539: 282, 540: 283, 541: 284, 931: 271}

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_rs(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid, index in self.EXPECTED.items():
            expected = [("e", index), ("rs", index)]
            if 515 <= iid <= 526:  # Lettres de gén. 3 aussi dans frlg depuis le lot 9x
                expected = sorted(expected + [("frlg", index)])
            self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=? ORDER BY game_id", iid),
                             expected, iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='game-index'", str(iid)),
                             [(str(index),)])
            slug = self.one("SELECT slug FROM item WHERE id=?", iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à rs
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='rs'")},
                         {"ja", "en", "fr", "de", "it", "es"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.EXPECTED))
        self.assertEqual(len(names), 190)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G3|RS|RSE|FRLG)\)$", text), (eid, lang, text))
        mail = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='515'"))
        self.assertEqual(mail, {"ja": "オレンジメール", "en": "Orange Mail", "fr": "Lettre Oranj", "de": "Zigzagbrief",
                                "it": "Mess. Agrume", "es": "Carta Naranja", "es-419": "Carta Naranja", "ko": "오렌지메일",
                                "zh-Hans": "橙色邮件", "zh-Hant": "橙色郵件"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)

    def test_item_game_rs(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs'"), 281)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='rs'"), 281)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        # index gén. 3 absents du sac RS
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs' AND "
                                  "(game_index IN (72, 82, 105, 267) OR game_index BETWEEN 52 AND 62 OR game_index BETWEEN 87 AND 92 "
                                  "OR game_index BETWEEN 99 AND 102 OR game_index BETWEEN 112 AND 120 OR game_index BETWEEN 176 AND 178 "
                                  "OR game_index BETWEEN 226 AND 253 OR game_index > 346)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='rs' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 139, "key": 29, "machine": 58, "berry": 43, "balls": 12})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='rs' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")], [5, 44])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='rs' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='rs' "
            "AND game_index IN (1, 5, 13, 133, 192, 193, 259, 261, 271, 272, 289, 317)")}
        self.assertEqual(rows, {1: (1, "balls"), 5: (5, "balls"), 13: (17, "general"), 133: (126, "berry"),
                                192: (203, "general"), 193: (204, "general"), 259: (527, "key"), 261: (465, "key"),
                                271: (931, "key"), 272: (528, "key"), 289: (305, "machine"), 317: (333, "machine")})
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (931, 476) ORDER BY id"), [("basement-key",), ("basement-key--new-mauville",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs' AND item_id IN (476, 921, 919)"), 0)
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='rs' AND game_index BETWEEN 339 AND 346 ORDER BY game_index"),
                         [(397 + k, 339 + k) for k in range(8)])
        # Lettres de gén. 3 distinctes des Lettres de gén. 4 et des Lettres modernes
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='rs' AND game_index BETWEEN 121 AND 132 ORDER BY game_index")],
                         list(range(515, 527)))
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs' AND item_id BETWEEN 114 AND 125"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rs' AND item_id BETWEEN 568 AND 579"), 0)
        # les autres jeux n'ont pas ces Lettres (aussi dans e depuis le lot 9w)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id NOT IN ('rs', 'e', 'frlg') AND item_id BETWEEN 515 AND 526"), 0)
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496), ("dp", 440), ("pt", 444), ("hgss", 451)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=99"), 23)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=99 AND rule='game-data' AND closed_update_id=99"), 23)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=99").startswith("Lot 9v"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (515, "orange-mail", "Lettre Oranj", 121, "general"),
                (530, "devon-goods", "Pack Devon", 269, "key"),
                (532, "pokeblock-case", "Boîte Pokéblocs", 273, "key"),
                (538, "rm-1-key", "Clé Salle 1", 281, "key"),
                (931, "basement-key--new-mauville", "Clé Sous-Sol", 271, "key"),
                (465, "dowsing-machine", "Cherch’Objet", 261, "key"),
                (203, "deep-sea-tooth", "Dent Océan", 192, "general"),
                (527, "mach-bike", "Vélo de Course", 259, "key"),
                (17, "potion", "Potion", 13, "general"),
                (404, "hm08", "CS08", 346, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["rs"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9wItemsE(unittest.TestCase):
    """Lot 9w (Objets Lot #15) : tous les objets du sac de Pokémon Émeraude (e).
    ItemStorage3E.cs (+ listes reprises de ItemStorage3RS.cs) : 284 entrées, 284 index distincts → 284 objets,
    aucun doublon fusionné ; 2 index Unreleased dans le sac (5, 44).
    item 2 111 → 2 116 (279 item existants réutilisés, 5 nouveaux PokeAPI, aucun hors PokeAPI) ;
    item_game 8 189 → 8 473 (+284 e) ; translation 87 902 → 87 952 (+50) ; external_id 14 327 → 14 337 (+10) ;
    discrepancy 8 304 → 8 308 (+4 écarts de noms clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.5, update_log 100."""
    EXPECTED = {556: 370, 557: 371, 558: 372, 561: 375, 562: 376}

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_e(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid, index in self.EXPECTED.items():
            expected = [("e", index)]
            if iid in (556, 557, 558):  # aussi dans frlg depuis le lot 9x
                expected.append(("frlg", index))
            self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=? ORDER BY game_id", iid), expected, iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='game-index'", str(iid)),
                             [(str(index),)])
            slug = self.one("SELECT slug FROM item WHERE id=?", iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à e
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='e'")},
                         {"ja", "en", "fr", "de", "it", "es"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.EXPECTED))
        self.assertEqual(len(names), 50)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G3|RS|RSE|FRLG|E)\)$", text), (eid, lang, text))
        sea = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='562'"))
        self.assertEqual(sea, {"de": "Alte Karte", "en": "Old Sea Map", "es": "Mapa viejo", "es-419": "Mapa viejo", "fr": "Vieillecarte", "it": "Mappa Stinta", "ja": "ふるびたかいず", "ko": "오래된해도", "zh-Hans": "古航海图", "zh-Hant": "古航海圖"})
        self.assertEqual(dict(self.q("SELECT id, category FROM item WHERE id IN (556, 557, 558, 561, 562)")),
                         {556: "event-items", 557: "event-items", 558: "gameplay", 561: "plot-advancement", 562: "event-items"})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])

    def test_item_game_e(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e'"), 284)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='e'"), 284)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        # index gén. 3 absents du sac Émeraude
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e' AND "
                                  "(game_index IN (72, 82, 105, 267) OR game_index BETWEEN 52 AND 62 OR game_index BETWEEN 87 AND 92 "
                                  "OR game_index BETWEEN 99 AND 102 OR game_index BETWEEN 112 AND 120 OR game_index BETWEEN 176 AND 178 "
                                  "OR game_index BETWEEN 226 AND 253 OR game_index IN (276, 277, 367, 368, 369, 373, 374) OR game_index BETWEEN 347 AND 369 OR game_index > 376)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='e' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 139, "key": 32, "machine": 58, "berry": 43, "balls": 12})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='e' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")], [5, 44])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='e' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (7, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='e' "
            "AND game_index IN (1, 5, 13, 133, 192, 193, 259, 261, 271, 272, 289, 317)")}
        self.assertEqual(rows, {1: (1, "balls"), 5: (5, "balls"), 13: (17, "general"), 133: (126, "berry"),
                                192: (203, "general"), 193: (204, "general"), 259: (527, "key"), 261: (465, "key"),
                                271: (931, "key"), 272: (528, "key"), 289: (305, "machine"), 317: (333, "machine")})
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (931, 476) ORDER BY id"), [("basement-key",), ("basement-key--new-mauville",)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e' AND item_id IN (476, 921, 919)"), 0)
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='e' AND game_index BETWEEN 339 AND 346 ORDER BY game_index"),
                         [(397 + k, 339 + k) for k in range(8)])
        # Lettres de gén. 3 distinctes des Lettres de gén. 4 et des Lettres modernes
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='e' AND game_index BETWEEN 121 AND 132 ORDER BY game_index")],
                         list(range(515, 527)))
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e' AND item_id BETWEEN 114 AND 125"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='e' AND item_id BETWEEN 568 AND 579"), 0)
        # les autres jeux n'ont pas ces Lettres
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id NOT IN ('rs', 'e', 'frlg') AND item_id BETWEEN 515 AND 526"), 0)
        # Émeraude par rapport à Rubis / Saphir : 5 objets clé ajoutés, Gemme Rouge et Gemme Bleue absentes du sac PKHeX
        e = {r[0]: r[1:] for r in self.q("SELECT item_id, game_index, price, extra FROM item_game WHERE game_id='e'")}
        rs = {r[0]: r[1:] for r in self.q("SELECT item_id, game_index, price, extra FROM item_game WHERE game_id='rs'")}
        self.assertEqual(set(e) - set(rs), set(self.EXPECTED))
        self.assertEqual(set(rs) - set(e), {467, 468})
        self.assertEqual({i: e[i] for i in set(e) & set(rs)}, {i: rs[i] for i in set(e) & set(rs)})
        self.assertEqual(self.q("SELECT item_id FROM item_game WHERE game_id='e' AND game_index=285"), [(440,)])
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496), ("dp", 440), ("pt", 444), ("hgss", 451), ("rs", 281)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=100"), 4)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=100 AND rule='game-data' AND closed_update_id=100"), 4)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=100").startswith("Lot 9w"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (556, "mysticticket", "Ticketmystik", 370, "key"),
                (557, "auroraticket", "Ticketaurora", 371, "key"),
                (558, "powder-jar", "Pot Poudre", 372, "key"),
                (561, "magma-emblem", "Sceau Magma", 375, "key"),
                (562, "old-sea-map", "Vieillecarte", 376, "key"),
                (440, "storage-key", "Clé du Hangar", 285, "key"),
                (931, "basement-key--new-mauville", "Clé Sous-Sol", 271, "key"),
                (465, "dowsing-machine", "Cherch’Objet", 261, "key"),
                (515, "orange-mail", "Lettre Oranj", 121, "general"),
                (528, "acro-bike", "Vélo Cross", 272, "key"),
                (404, "hm08", "CS08", 346, "machine")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["e"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9xItemsFRLG(unittest.TestCase):
    """Lot 9x (Objets Lot #16) : tous les objets du sac de Pokémon Rouge Feu / Vert Feuille (frlg).
    ItemStorage3FRLG.cs (+ listes reprises de ItemStorage3RS.cs) : 284 entrées, 284 index distincts → 284 objets,
    aucun doublon fusionné ; 2 index Unreleased dans le sac (5, 44).
    item 2 116 → 2 131 (269 item existants réutilisés, 15 nouveaux PokeAPI, aucun hors PokeAPI) ;
    item_game 8 473 → 8 757 (+284 frlg) ; translation 87 952 → 88 102 (+150) ; external_id 14 337 → 14 367 (+30) ;
    discrepancy 8 308 → 8 336 (+28 écarts de noms clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.6, update_log 101."""
    EXPECTED = {543: 349, 545: 352, 546: 353, 547: 356, 548: 359, 427: 360, 549: 363, 550: 364, 551: 365, 552: 366, 553: 367, 554: 368, 555: 369, 559: 373, 560: 374}

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_frlg(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid, index in self.EXPECTED.items():
            want = [("frlg", index)]
            gs = {427: 7, 475: 127}   # Bicyclette et Carte Magnétique aussi dans gs depuis le lot 9y
            if iid in gs:
                want = [("gs", gs[iid])] + want
            if iid in gs:  # aussi dans c depuis le lot 9z
                want = [("c", gs[iid])] + want
            rb = {543: 70, 545: 45, 546: 64, 547: 74, 548: 72, 427: 6}   # aussi dans rb depuis le lot 10a
            if iid in rb:
                want.append(("rb", rb[iid]))
                want.append(("y", rb[iid]))  # aussi dans y depuis le lot 10b
            lgpe = {543: 875, 546: 877, 547: 878, 548: 874, 550: 123, 555: 113}   # aussi dans lgpe depuis le lot 10c
            if iid in lgpe:
                want.append(("lgpe", lgpe[iid]))
            self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=? ORDER BY game_id", iid), sorted(want), iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='game-index'", str(iid)),
                             [(str(index),)])
            slug = self.one("SELECT slug FROM item WHERE id=?", iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à frlg
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='frlg'")},
                         {"ja", "en", "fr", "de", "it", "es"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in self.EXPECTED))
        self.assertEqual(len(names), 150)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"\s\((?:\d|M|F|G3|RS|RSE|FRLG|E)\)$", text), (eid, lang, text))
        parcel = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='543'"))
        self.assertEqual(parcel, {'de': 'Eichs Paket', 'en': "Oak's Parcel", 'es': 'Correo Oak', 'es-419': 'Correo Oak', 'fr': 'Colis Chen', 'it': 'Pacco di Oak', 'ja': 'おとどけもの', 'ko': '전해줄물건', 'zh-Hans': '包裹', 'zh-Hant': '包裹'})
        self.assertEqual(dict(self.q("SELECT id, category FROM item WHERE id IN (%s)" % ",".join(map(str, self.EXPECTED)))),
                         {427: 'gameplay', 543: 'plot-advancement', 545: 'plot-advancement', 546: 'plot-advancement', 547: 'plot-advancement', 548: 'plot-advancement', 549: 'gameplay', 550: 'gameplay', 551: 'gameplay', 552: 'gameplay', 553: 'plot-advancement', 554: 'plot-advancement', 555: 'plot-advancement', 559: 'plot-advancement', 560: 'plot-advancement'})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])

    def test_item_game_frlg(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg'"), 284)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='frlg'"), 284)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        # index gén. 3 absents du sac Rouge Feu / Vert Feuille
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg' AND "
                                  "(game_index IN (72, 82, 105, 259, 266, 267, 271, 276, 277, 285, 375, 376) "
                                  "OR game_index BETWEEN 52 AND 62 OR game_index BETWEEN 87 AND 92 "
                                  "OR game_index BETWEEN 99 AND 102 OR game_index BETWEEN 112 AND 120 OR game_index BETWEEN 176 AND 178 "
                                  "OR game_index BETWEEN 226 AND 253 OR game_index BETWEEN 266 AND 288 OR game_index > 374)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg' AND item_id >= 10000"), 0)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='frlg' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 139, "key": 32, "machine": 58, "berry": 43, "balls": 12})
        self.assertEqual([r[0] for r in self.q("SELECT game_index FROM item_game WHERE game_id='frlg' "
                                              "AND json_extract(extra, '$.unreleased') = 1 ORDER BY game_index")], [5, 44])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='frlg' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (6, 1000), (8, 1000), (9, 1000), (10, 1000), (11, 1000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='frlg' "
            "AND (game_index IN (1, 5, 13, 133, 192, 193, 261, 265, 289, 317) OR game_index BETWEEN 349 AND 374)")}
        self.assertEqual(rows, {1: (1, "balls"), 5: (5, "balls"), 13: (17, "general"), 133: (126, "berry"),
                                192: (203, "general"), 193: (204, "general"), 261: (465, "key"), 265: (433, "key"),
                                289: (305, "machine"), 317: (333, "machine"),
                                349: (543, "key"), 350: (544, "key"), 351: (445, "key"), 352: (545, "key"),
                                353: (546, "key"), 354: (103, "key"), 355: (475, "key"), 356: (547, "key"),
                                357: (101, "key"), 358: (102, "key"), 359: (548, "key"), 360: (427, "key"),
                                361: (419, "key"), 362: (420, "key"), 363: (549, "key"), 364: (550, "key"),
                                365: (551, "key"), 366: (552, "key"), 367: (553, "key"), 368: (554, "key"),
                                369: (555, "key"), 370: (556, "key"), 371: (557, "key"), 372: (558, "key"),
                                373: (559, "key"), 374: (560, "key")})
        self.assertEqual(self.q("SELECT id, slug FROM item WHERE id IN (427, 919, 543, 436) ORDER BY id"),
                         [(427, "bicycle"), (436, "parcel"), (543, "oaks-parcel"), (919, "bike--green")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg' AND item_id IN (436, 476, 527, 528, 919, 921, 931, 933)"), 0)
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='frlg' AND game_index BETWEEN 339 AND 346 ORDER BY game_index"),
                         [(397 + k, 339 + k) for k in range(8)])
        # Lettres de gén. 3 distinctes des Lettres de gén. 4 et des Lettres modernes
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='frlg' AND game_index BETWEEN 121 AND 132 ORDER BY game_index")],
                         list(range(515, 527)))
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg' AND item_id BETWEEN 114 AND 125"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlg' AND item_id BETWEEN 568 AND 579"), 0)
        # les autres jeux n'ont pas ces Lettres
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id NOT IN ('rs', 'e', 'frlg') AND item_id BETWEEN 515 AND 526"), 0)
        # Rouge Feu / Vert Feuille par rapport à Émeraude : objets clé de Kanto ajoutés, objets clé de Hoenn absents
        f = {r[0]: r[1:] for r in self.q("SELECT item_id, game_index, price, extra FROM item_game WHERE game_id='frlg'")}
        e = {r[0]: r[1:] for r in self.q("SELECT item_id, game_index, price, extra FROM item_game WHERE game_id='e'")}
        self.assertEqual(set(f) - set(e), {543, 544, 545, 546, 419, 420, 547, 548, 549, 550, 551, 552, 427, 553, 554, 555, 559, 560, 445, 475, 101, 102, 103})
        self.assertEqual(set(e) - set(f), {527, 528, 529, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539, 540, 541, 542, 931, 561, 434, 562, 440, 99, 100})
        for i in set(f) & set(e):
            self.assertEqual((f[i][0], f[i][2]), (e[i][0], e[i][2]), i)
            self.assertEqual(f[i][1], None if i == 7 else e[i][1], i)
        for g, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                     ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496), ("dp", 440), ("pt", 444), ("hgss", 451), ("rs", 281), ("e", 284)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", g), n, g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=101"), 28)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=101 AND rule='game-data' AND closed_update_id=101"), 28)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=101").startswith("Lot 9x"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (543, "oaks-parcel", "Colis Chen", 349, "key"),
                (427, "bicycle", "Bicyclette", 360, "key"),
                (475, "card-key", "Carte Magnétique", 355, "key"),
                (553, "tri-pass", "Tri-Passe", 367, "key"),
                (554, "rainbow-pass", "Passe Prisme", 368, "key"),
                (544, "poke-flute", "Poké Flûte", 350, "key"),
                (465, "dowsing-machine", "Cherch’Objet", 261, "key"),
                (433, "ss-ticket", "Passe Bateau", 265, "key"),
                (556, "mysticticket", "Ticketmystik", 370, "key"),
                (515, "orange-mail", "Lettre Oranj", 121, "general"),
                (404, "hm08", "CS08", 346, "machine"),
                ):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["frlg"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9yItemsGS(unittest.TestCase):
    """Lot 9y (Objets Lot #17) : tous les objets du sac de Pokémon Or / Argent (gs).
    ItemStorage2.cs (InstanceGS) : 217 entrées, 217 index distincts → 217 objets,
    aucun doublon fusionné ; aucune liste Unreleased dans PKHeX pour la gén. 2.
    item 2 131 → 2 148 (200 item existants réutilisés, 2 nouveaux PokeAPI, 15 hors PokeAPI) ;
    item_game 8 757 → 8 974 (+217 gs) ; translation 88 102 → 88 272 (+170) ; external_id 14 367 → 14 401 (+34) ;
    discrepancy 8 336 → 8 346 (+10 écarts de noms clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.7, update_log 102."""
    EXPECTED = {1029: 75, 1030: 60}
    NON_POKEAPI = {10000 + i: i for i in (152, 158, 167, 168, 170, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189)}

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_gs(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        expected = {**self.EXPECTED, **self.NON_POKEAPI}
        for iid, index in expected.items():
            lgpe = {1029: 890, 1030: 891}   # Feuilles aussi dans lgpe depuis le lot 10c
            self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=? ORDER BY game_id", iid),
                             [("c", index), ("gs", index)] + ([("lgpe", lgpe[iid])] if iid in lgpe else []), iid)  # aussi dans c depuis le lot 9z
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='game-index'", str(iid)),
                             [(str(index),)])
            slug = self.one("SELECT slug FROM item WHERE id=?", iid)
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(dict(self.q("SELECT id, slug FROM item WHERE id IN (%s)" % ",".join(map(str, expected)))),
                         {1029: "gold-leaf", 1030: "silver-leaf", 10152: "berserk-gene", 10158: "flower-mail",
                          10167: "normal-box", 10168: "gorgeous-box", 10170: "polkadot-bow", 10180: "brick-piece",
                          10181: "surf-mail", 10182: "litebluemail", 10183: "portraitmail", 10184: "lovely-mail",
                          10185: "eon-mail", 10186: "morph-mail", 10187: "bluesky-mail", 10188: "music-mail",
                          10189: "mirage-mail"})
        self.assertEqual({r[0] for r in self.q("SELECT category FROM item WHERE id IN (%s)" % ",".join(map(str, expected)))}, {"loot"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id IN (723, 1020, 1022, 1023)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources, comme aux lots précédents ; aucun nom propre à gs
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='gs'")},
                         {"ja", "en", "fr", "de", "it", "es", "ko"})
        names = self.q("SELECT entity_id, language_id, text FROM translation WHERE entity_type='item' AND field='name' "
                       "AND entity_id IN (%s)" % ",".join("'%d'" % i for i in expected))
        self.assertEqual(len(names), 170)
        for eid, lang, text in names:
            self.assertIsNone(re.search(r"(?:\s\((?:\d|M|F|G2|GS|GSC)\)|\*)$", text), (eid, lang, text))
        leaf = dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id='1029'"))
        self.assertEqual(leaf, {'de': 'Goldblatt', 'en': 'Gold Leaf', 'es': 'Hoja oro', 'es-419': 'Hoja oro', 'fr': "Feuille d'Or", 'it': 'Fogliadoro', 'ja': 'きんのはっぱ', 'ko': '금빛 나뭇잎', 'zh-Hans': '金色叶子', 'zh-Hant': '金葉'})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])

    def test_item_game_gs(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs'"), 217)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='gs'"), 217)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        # objets propres à Cristal, Park Ball et emplacements inutilisés absents du sac Or / Argent
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs' AND "
                                  "(game_index IN (0, 6, 70, 115, 116, 129, 177, 195, 220) OR game_index >= 250)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs' AND item_id IN (404, 456, 472, 474, 919, 921, 931, 933)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs' AND item_id >= 10000"), 15)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='gs' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 131, "key": 18, "machine": 57, "balls": 11})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs' AND json_extract(extra, '$.unreleased') = 1"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='gs' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (306, 2000)])
        rows = {g: (i, json.loads(e)["pocket"]) for i, g, e in self.q(
            "SELECT item_id, game_index, extra FROM item_game WHERE game_id='gs' "
            "AND (json_extract(extra, '$.pocket') IN ('key', 'balls') "
            "OR game_index IN (21, 65, 82, 104, 109, 121, 150, 170, 173, 174, 221))")}
        self.assertEqual(rows, {
            7: (427, "key"), 54: (421, "key"), 55: (465, "key"), 58: (422, "key"), 59: (423, "key"), 61: (424, "key"),
            66: (477, "key"), 67: (441, "key"), 68: (433, "key"), 69: (483, "key"), 71: (481, "key"), 127: (475, "key"),
            128: (480, "key"), 130: (478, "key"), 133: (476, "key"), 134: (479, "key"), 175: (448, "key"), 178: (482, "key"),
            1: (1, "balls"), 2: (2, "balls"), 4: (3, "balls"), 5: (4, "balls"), 157: (452, "balls"), 159: (450, "balls"),
            160: (449, "balls"), 161: (453, "balls"), 164: (454, "balls"), 165: (451, "balls"), 166: (455, "balls"),
            21: (41, "general"), 65: (40, "general"), 82: (198, "general"), 104: (228, "general"), 109: (134, "general"),
            121: (34, "general"), 150: (131, "general"), 170: (10170, "general"), 173: (132, "general"),
            174: (135, "general"), 221: (333, "machine")})
        self.assertEqual(self.q("SELECT item_id FROM item_game WHERE game_id='gs' AND game_index BETWEEN 243 AND 249 ORDER BY game_index"),
                         [(397 + k,) for k in range(7)])
        self.assertEqual([r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='gs' AND game_index <= 242 "
                                               "AND json_extract(extra, '$.pocket')='machine' ORDER BY game_index")], list(range(305, 355)))
        # les Lettres de gén. 2 restent distinctes de celles des générations suivantes
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id NOT IN ('gs', 'c') AND item_id IN (%s)" % ",".join(map(str, self.NON_POKEAPI))), 0)
        # mêmes objets qu'en HGSS, hors objets que le sac HGSS de PKHeX ne contient pas
        g = {r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='gs'")}
        h = {r[0] for r in self.q("SELECT item_id FROM item_game WHERE game_id='hgss'")}
        self.assertEqual(g - h, {427, 458, 459, 460, 461, 462, 463, 464, *self.EXPECTED, *self.NON_POKEAPI})
        for gm, n in (("champions", 173), ("sv", 1103), ("za", 524), ("sw", 956), ("sm", 606), ("usum", 638), ("xy", 540),
                      ("oras", 575), ("bdsp", 472), ("bw", 490), ("b2w2", 496), ("dp", 440), ("pt", 444), ("hgss", 451),
                      ("rs", 281), ("e", 284), ("frlg", 284)):
            self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id=?", gm), n, gm)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=102"), 10)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=102 AND rule='game-data' AND closed_update_id=102"), 10)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=102").startswith("Lot 9y"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (1029, "gold-leaf", "Feuille d'Or", 75, "general"),
                (1030, "silver-leaf", "Feuille Arg.", 60, "general"),
                (10152, "berserk-gene", "ADN Berzerk", 152, "general"),
                (10158, "flower-mail", "Letr Fleur", 158, "general"),
                (10170, "polkadot-bow", "Ruban à Pois", 170, "general"),
                (427, "bicycle", "Bicyclette", 7, "key"),
                (41, "max-elixir", "Élixir Max", 21, "general"),
                (452, "heavy-ball", "Masse Ball", 157, "balls"),
                (403, "hm07", "CS07", 249, "machine"),
                ):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["gs"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase9zItemsC(unittest.TestCase):
    """Lot 9z (Objets Lot #18) : tous les objets du sac de Pokémon Cristal (c).
    ItemStorage2.cs (InstanceC) : 221 entrées, 221 index distincts → 221 objets,
    aucun doublon fusionné ; aucune liste Unreleased dans PKHeX pour la gén. 2.
    item 2 148 → 2 150 (219 item existants réutilisés, 2 nouveaux hors PokeAPI) ;
    item_game 8 974 → 9 195 (+221 c) ; translation 88 272 → 88 292 (+20) ; external_id 14 401 → 14 405 (+4) ;
    discrepancy 8 346 inchangé.
    availability inchangée (55 304).
    Données 2027.01.01.8, update_log 103."""
    NEW = {10115: 115, 10129: 129}

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_items_c(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id >= 10000"), 340)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id < 10000"), 2096)
        self.assertEqual(self.one("SELECT COUNT(*) FROM (SELECT slug FROM item GROUP BY slug HAVING COUNT(*) > 1)"), 0)
        for iid, index, slug in ((10115, 115, "gs-ball"), (10129, 129, "egg-ticket")):
            self.assertEqual(self.q("SELECT slug, category FROM item WHERE id=?", iid), [(slug, "event-items")])
            self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=?", iid), [("c", index)])
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='game-index'", str(iid)),
                             [(str(index),)])
            self.assertEqual(self.q("SELECT value FROM external_id WHERE entity_type='item' AND entity_id=? AND system='slug'", str(iid)),
                             [(slug,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND field='name'"), 24316)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item i WHERE (SELECT COUNT(*) FROM translation t WHERE t.entity_type='item' "
                                  "AND t.entity_id=CAST(i.id AS TEXT) AND t.field='name') <> 10"
                                  " AND i.id NOT IN (SELECT item_id FROM item_game WHERE game_id='go' AND item_id >= 10000)"), 0)  # lot 10e : zh-Hans absent des textes GO
        # noms génériques fournis par les sources ; aucun nom propre à c
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual({r[0] for r in self.q("SELECT language_id FROM game_language WHERE game_id='c'")},
                         {"ja", "en", "fr", "de", "it", "es"})
        names = {iid: dict(self.q("SELECT language_id, text FROM translation WHERE entity_type='item' AND field='name' AND entity_id=?",
                                  str(iid))) for iid in self.NEW}
        self.assertEqual(names[10115], {'de': 'GS-Ball', 'en': 'GS Ball', 'es': 'GS Ball', 'es-419': 'GS Ball', 'fr': 'GS Ball',
                                        'it': 'GS Ball', 'ja': 'ジーエスボール', 'ko': 'GS볼', 'zh-Hans': 'ＧＳ球', 'zh-Hant': 'ＧＳ球'})
        self.assertEqual(names[10129], {'de': 'Egg Ticket', 'en': 'Egg Ticket', 'es': 'Ticket huevo', 'es-419': 'Ticket huevo',
                                        'fr': 'Ticket Œuf', 'it': 'Bigl.Uovo', 'ja': 'タマゴけん', 'ko': '알 티켓',
                                        'zh-Hans': '宝可梦的蛋兑换券', 'zh-Hant': '寶可夢蛋兌換券'})
        self.assertEqual(self.q("SELECT column_name, status, COUNT(*) FROM verification WHERE table_name='item' GROUP BY 1, 2"),
                         [("*", "game-data", 2436)])

    def test_item_game_c(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='c'"), 221)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT game_index) FROM item_game WHERE game_id='c'"), 221)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='c' AND "
                                  "(game_index IN (0, 6, 177, 195, 220) OR game_index >= 250)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='c' AND item_id IN (404, 456, 919, 921, 931, 933)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='c' AND item_id >= 10000"), 17)
        pockets = dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='c' GROUP BY 1"))
        self.assertEqual(pockets, {"general": 131, "key": 22, "machine": 57, "balls": 11})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='c' AND json_extract(extra, '$.unreleased') = 1"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='c' AND json_extract(extra, '$.alt_game_indices') IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='c' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (306, 2000)])
        gs = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='gs'")}
        c = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='c'")}
        # les 217 index communs avec Or / Argent ont exactement les mêmes rattachements
        self.assertEqual({i: c[i] for i in gs}, gs)
        self.assertEqual({i: c[i][0] for i in set(c) - set(gs)}, {70: 474, 115: 10115, 116: 472, 129: 10129})
        for i, iid in {221: 333, 21: 41, 121: 34, 7: 427, 133: 476, 134: 479, 69: 483, 116: 472}.items():
            self.assertEqual(c[i][0], iid, i)
        self.assertEqual([c[i][0] for i in range(243, 250)], list(range(397, 404)))
        for iid in Phase9yItemsGS.NON_POKEAPI:
            index = Phase9yItemsGS.NON_POKEAPI[iid]
            self.assertEqual(c[index][0], iid)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='gs'"), 217)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE opened_update_id=103"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=103").startswith("Lot 9z"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        ilist = json.loads((API / "item" / "index.json").read_text("utf-8"))
        self.assertEqual(len(ilist), 2436)
        for iid, slug, fr, index, pocket in (
                (474, "clear-bell", "Glas Transparent", 70, "key"),
                (472, "blue-card", "Carte Bleue", 116, "key"),
                (10115, "gs-ball", "GS Ball", 115, "key"),
                (10129, "egg-ticket", "Ticket Œuf", 129, "key"),
                (479, "pass", "Passe Train", 134, "key"),
                (483, "mystery-egg", "Œuf Mystère", 69, "key"),
                (10152, "berserk-gene", "ADN Berzerk", 152, "general"),
                (333, "tm29", "CT29", 221, "machine"),
                ):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["c"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"], g["extra"]["pocket"]), (slug, fr, index, pocket))


class Phase10aItemsRB(unittest.TestCase):
    """Lot 10a (Objets Lot #19) : tous les objets du sac de Pokémon Rouge / Bleu (rb).
    ItemStorage1.cs : 125 entrées dont 0 (vide) → 124 objets existants réutilisés ; aucun nouvel objet.
    La gén. 1 n'a pas de poches : extra est vide.
    item 2 150 inchangé ; item_game 9 195 → 9 319 (+124 rb) ;
    discrepancy 8 346 → 8 347 (Colis Chen, clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.9, update_log 104."""
    MAPPING = {
        1: 1, 2: 2, 3: 3, 4: 4, 5: 419, 6: 427, 10: 81, 11: 18,
        12: 19, 13: 20, 14: 21, 15: 22, 16: 23, 17: 24, 18: 25, 19: 26,
        20: 17, 29: 78, 30: 79, 31: 103, 32: 82, 33: 83, 34: 84, 35: 45,
        36: 46, 37: 47, 38: 48, 39: 49, 40: 50, 41: 102, 42: 101, 43: 445,
        45: 545, 46: 60, 47: 85, 48: 475, 49: 92, 51: 63, 52: 27, 53: 28,
        54: 29, 55: 55, 56: 76, 57: 77, 58: 56, 60: 30, 61: 31, 62: 32,
        63: 433, 64: 546, 65: 57, 66: 58, 67: 59, 68: 61, 69: 421, 70: 543,
        71: 465, 72: 548, 73: 544, 74: 547, 75: 193, 76: 422, 77: 423, 78: 424,
        79: 51, 80: 38, 81: 39, 82: 40, 83: 41, 196: 397, 197: 398, 198: 399,
        199: 400, 200: 401, 201: 305, 202: 306, 203: 307, 204: 308, 205: 309, 206: 310,
        207: 311, 208: 312, 209: 313, 210: 314, 211: 315, 212: 316, 213: 317, 214: 318,
        215: 319, 216: 320, 217: 321, 218: 322, 219: 323, 220: 324, 221: 325, 222: 326,
        223: 327, 224: 328, 225: 329, 226: 330, 227: 331, 228: 332, 229: 333, 230: 334,
        231: 335, 232: 336, 233: 337, 234: 338, 235: 339, 236: 340, 237: 341, 238: 342,
        239: 343, 240: 344, 241: 345, 242: 346, 243: 347, 244: 348, 245: 349, 246: 350,
        247: 351, 248: 352, 249: 353, 250: 354,
    }

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_item_game_rb(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        rb = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='rb'")}
        self.assertEqual(len(rb), 124)
        self.assertEqual({i: v[0] for i, v in rb.items()}, self.MAPPING)
        self.assertEqual(len({v[0] for v in rb.values()}), 124)
        self.assertEqual({r[0] for r in self.q("SELECT DISTINCT game_id FROM item_game")},
                         {"champions", "sv", "za", "sw", "sm", "usum", "xy", "oras", "bdsp", "bw", "b2w2", "dp", "pt", "hgss", "rs", "e", "frlg", "gs", "c", "rb", "y", "lgpe", "la", "go"})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        excluded = {0, 7, 8, 9, 44, 50, 59, *range(21, 29), *range(84, 196), *range(251, 256)}
        self.assertFalse(excluded & set(rb))
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rb' AND item_id IN (5, 355, 356, 357, 358, 359, 402, 403, 436, 919, 931, 933)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rb' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='rb' AND extra IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='rb' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (305, 3000), (306, 2000)])
        self.assertEqual([rb[i][0] for i in range(196, 201)], list(range(397, 402)))
        self.assertEqual([rb[i][0] for i in range(201, 251)], list(range(305, 355)))
        self.assertEqual(self.q("SELECT table_name, row_key, column_name, chosen_value, rule, closed_update_id FROM discrepancy WHERE opened_update_id=104"),
                         [("item_game", '[543,"rb"]', "item_id", "543", "game-data", 104)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=104").startswith("Lot 10a"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        for iid, slug, fr, index in (
                (543, "oaks-parcel", "Colis Chen", 70),
                (427, "bicycle", "Bicyclette", 6),
                (397, "hm01", "CS01", 196),
                (305, "tm01", "CT01", 201),
                (354, "tm50", "CT50", 250),
                (193, "exp-share", "Multi Exp", 75),
                (465, "dowsing-machine", "Cherch’Objet", 71),
                (61, "x-sp-atk", "Atq. Spé. +", 68),
                (433, "ss-ticket", "Passe Bateau", 63),
                (475, "card-key", "Carte Magnétique", 48),
                ):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["rb"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"]), (slug, fr, index))
            self.assertNotIn("extra", g)


class Phase10bItemsY(unittest.TestCase):
    """Lot 10b (Objets Lot #20) : tous les objets du sac de Pokémon Jaune (y).
    ItemStorage1.cs : mêmes 124 objets existants que Rouge / Bleu ; aucun nouvel objet.
    La gén. 1 n'a pas de poches : extra est vide.
    item 2 150 inchangé ; item_game 9 319 → 9 443 (+124 y) ;
    discrepancy 8 347 → 8 348 (Colis Chen, clos game-data).
    availability inchangée (55 304).
    Données 2027.01.01.10, update_log 105."""
    MAPPING = Phase10aItemsRB.MAPPING

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_item_game_y(self):
        self.assertEqual(self.q("SELECT id, generation_id, pokeapi_version_group FROM game WHERE id='y'"), [("y", 1, "yellow")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM game WHERE id='yellow'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        y = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='y'")}
        rb = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='rb'")}
        self.assertEqual(len(y), 124)
        self.assertEqual({i: v[0] for i, v in y.items()}, self.MAPPING)
        self.assertEqual(len({v[0] for v in y.values()}), 124)
        self.assertEqual(y, rb)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id IN ('frlgsw', 'yellow')"), 0)
        excluded = {0, 7, 8, 9, 44, 50, 59, *range(21, 29), *range(84, 196), *range(251, 256)}
        self.assertFalse(excluded & set(y))
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='y' AND item_id IN (5, 355, 356, 357, 358, 359, 402, 403, 436, 919, 931, 933)"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='y' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='y' AND extra IS NOT NULL"), 0)
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='y' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 1200), (3, 600), (305, 3000), (306, 2000)])
        self.assertEqual(self.q("SELECT table_name, row_key, column_name, chosen_value, rule, closed_update_id FROM discrepancy WHERE opened_update_id=105"),
                         [("item_game", '[543,"y"]', "item_id", "543", "game-data", 105)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation WHERE entity_type='item' AND game_id IS NOT NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_counts_version_and_api(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=105").startswith("Lot 10b"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        for iid, slug, fr, index in (
                (543, "oaks-parcel", "Colis Chen", 70),
                (427, "bicycle", "Bicyclette", 6),
                (397, "hm01", "CS01", 196),
                (305, "tm01", "CT01", 201),
                (354, "tm50", "CT50", 250),
                (193, "exp-share", "Multi Exp", 75),
                (465, "dowsing-machine", "Cherch’Objet", 71),
                (61, "x-sp-atk", "Atq. Spé. +", 68),
                (433, "ss-ticket", "Passe Bateau", 63),
                (475, "card-key", "Carte Magnétique", 48),
                ):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            g = it["games"]["y"]
            self.assertEqual((it["slug"], it["names"]["fr"], g["game_index"]), (slug, fr, index))
            self.assertNotIn("extra", g)
        for iid in (5, 436):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            self.assertNotIn("y", it["games"])



class Phase10cItemsLGPE(unittest.TestCase):
    """Lot 10c (Objets Lot #21) : tous les objets du sac de Pokémon Let's Go, Pikachu / Évoli (lgpe).
    ItemStorage7GG.cs : 280 index → 279 objets ; 155 item existants réutilisés et 124 nouveaux item PokeAPI.
    Lettres Végétales 894 et 895 fusionnées sur 1033.
    item 2 150 → 2 274 ; item_game 9 443 → 9 722 (+279 lgpe) ; discrepancy 8 348 → 8 379 (clos).
    availability inchangée (55 304).
    Données 2027.01.01.11, update_log 106."""
    MAPPING = {
        1: 1, 2: 2, 3: 3, 4: 4, 12: 12, 17: 17, 18: 18, 19: 19,
        20: 20, 21: 21, 22: 22, 23: 23, 24: 24, 25: 25, 26: 26, 27: 27,
        28: 28, 29: 29, 30: 30, 31: 31, 32: 32, 38: 38, 39: 39, 40: 40,
        41: 41, 50: 50, 51: 51, 53: 53, 55: 55, 56: 56, 57: 57, 58: 58,
        59: 59, 60: 60, 61: 61, 62: 62, 76: 76, 77: 77, 78: 78, 79: 79,
        81: 81, 82: 82, 83: 83, 84: 84, 85: 85, 86: 86, 87: 87, 88: 88,
        89: 89, 90: 90, 91: 91, 92: 92, 93: 93, 101: 101, 102: 102, 103: 103,
        113: 555, 115: 1006, 121: 1007, 122: 1008, 123: 550, 124: 1009, 125: 1010, 126: 1011,
        127: 1012, 128: 1013, 164: 141, 166: 143, 168: 145, 328: 305, 329: 306, 330: 307,
        331: 308, 332: 309, 333: 310, 334: 311, 335: 312, 336: 313, 337: 314, 338: 315,
        339: 316, 340: 317, 341: 318, 342: 319, 343: 320, 344: 321, 345: 322, 346: 323,
        347: 324, 348: 325, 349: 326, 350: 327, 351: 328, 352: 329, 353: 330, 354: 331,
        355: 332, 356: 333, 357: 334, 358: 335, 359: 336, 360: 337, 361: 338, 362: 339,
        363: 340, 364: 341, 365: 342, 366: 343, 367: 344, 368: 345, 369: 346, 370: 347,
        371: 348, 372: 349, 373: 350, 374: 351, 375: 352, 376: 353, 377: 354, 378: 355,
        379: 356, 380: 357, 381: 358, 382: 359, 383: 360, 384: 361, 385: 362, 386: 363,
        387: 364, 442: 419, 571: 612, 632: 675, 651: 544, 656: 695, 659: 698, 660: 699,
        661: 700, 662: 701, 663: 702, 671: 710, 672: 711, 675: 714, 676: 715, 678: 717,
        679: 718, 709: 765, 760: 801, 762: 803, 770: 811, 773: 814, 795: 836, 796: 837,
        849: 885, 861: 1014, 862: 1015, 863: 1016, 864: 1017, 865: 1018, 866: 1019, 872: 445,
        873: 433, 874: 548, 875: 543, 876: 475, 877: 546, 878: 547, 885: 1024, 886: 1025,
        887: 1026, 888: 1027, 889: 1028, 890: 1029, 891: 1030, 892: 1031, 893: 1032, 894: 1033,
        896: 1035, 900: 1036, 901: 1037, 902: 1038, 903: 1039, 960: 1040, 961: 1041, 962: 1042,
        963: 1043, 964: 1044, 965: 1045, 966: 1046, 967: 1047, 968: 1048, 969: 1049, 970: 1050,
        971: 1051, 972: 1052, 973: 1053, 974: 1054, 975: 1055, 976: 1056, 977: 1057, 978: 1058,
        979: 1059, 980: 1060, 981: 1061, 982: 1062, 983: 1063, 984: 1064, 985: 1065, 986: 1066,
        987: 1067, 988: 1068, 989: 1069, 990: 1070, 991: 1071, 992: 1072, 993: 1073, 994: 1074,
        995: 1075, 996: 1076, 997: 1077, 998: 1078, 999: 1079, 1000: 1080, 1001: 1081, 1002: 1082,
        1003: 1083, 1004: 1084, 1005: 1085, 1006: 1086, 1007: 1087, 1008: 1088, 1009: 1089, 1010: 1090,
        1011: 1091, 1012: 1092, 1013: 1093, 1014: 1094, 1015: 1095, 1016: 1096, 1017: 1097, 1018: 1098,
        1019: 1099, 1020: 1100, 1021: 1101, 1022: 1102, 1023: 1103, 1024: 1104, 1025: 1105, 1026: 1106,
        1027: 1107, 1028: 1108, 1029: 1109, 1030: 1110, 1031: 1111, 1032: 1112, 1033: 1113, 1034: 1114,
        1035: 1115, 1036: 1116, 1037: 1117, 1038: 1118, 1039: 1119, 1040: 1120, 1041: 1121, 1042: 1122,
        1043: 1123, 1044: 1124, 1045: 1125, 1046: 1126, 1047: 1127, 1048: 1128, 1049: 1129, 1050: 1130,
        1051: 1131, 1052: 1132, 1053: 1133, 1054: 1134, 1055: 1135, 1056: 1136, 1057: 1137,
    }
    NEW_ITEMS = [1006, 1007, 1008, 1009, 1010, 1011, 1012, 1013, 1014, 1015, 1016, 1017, 1018, 1019, 1024, 1025, 1026, 1027, 1028, 1031, 1032, 1033, 1035, 1036, 1037, 1038, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049, 1050, 1051, 1052, 1053, 1054, 1055, 1056, 1057, 1058, 1059, 1060, 1061, 1062, 1063, 1064, 1065, 1066, 1067, 1068, 1069, 1070, 1071, 1072, 1073, 1074, 1075, 1076, 1077, 1078, 1079, 1080, 1081, 1082, 1083, 1084, 1085, 1086, 1087, 1088, 1089, 1090, 1091, 1092, 1093, 1094, 1095, 1096, 1097, 1098, 1099, 1100, 1101, 1102, 1103, 1104, 1105, 1106, 1107, 1108, 1109, 1110, 1111, 1112, 1113, 1114, 1115, 1116, 1117, 1118, 1119, 1120, 1121, 1122, 1123, 1124, 1125, 1126, 1127, 1128, 1129, 1130, 1131, 1132, 1133, 1134, 1135, 1136, 1137]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_item_game_lgpe(self):
        self.assertEqual(self.q("SELECT id, generation_id, pokeapi_version_group FROM game WHERE id='lgpe'"),
                         [("lgpe", 7, "lets-go-pikachu-lets-go-eevee")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        lg = {r[0]: r[1:] for r in self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='lgpe'")}
        self.assertGreaterEqual(len(lg), 279)
        self.assertEqual(len(lg), 279)
        self.assertEqual({i: v[0] for i, v in lg.items()}, self.MAPPING)
        self.assertEqual(len({v[0] for v in lg.values()}), 279)
        self.assertEqual(dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='lgpe' GROUP BY 1")),
                         {'battle': 24, 'candy': 99, 'catching': 14, 'general': 52, 'machine': 60, 'medicine': 22, 'powerup': 8})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='lgpe' AND item_id >= 10000"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='lgpe' AND json_extract(extra, '$.unreleased') = 1"), 0)
        # index inutilisés et objets d'autres jeux de la gén. 7 absents du sac
        self.assertFalse((set(range(859, 861)) | set(range(867, 872)) | set(range(879, 885)) | set(range(897, 900))
                          | set(range(904, 960)) | {1058, 388, 5}) & set(lg))
        self.assertEqual([lg[i][0] for i in range(328, 388)], list(range(305, 365)))
        self.assertEqual(lg[50][0], 50)
        self.assertEqual([lg[i][0] for i in range(960, 1058)], list(range(1040, 1138)))
        self.assertEqual(self.q("SELECT item_id, price FROM item_game WHERE game_id='lgpe' AND price IS NOT NULL ORDER BY item_id"),
                         [(2, 500), (3, 300)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id IN ('frlgsw')"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_links_and_leaf_letters(self):
        links = {
            872: (445, "secret-key", 1020),
            873: (433, "ss-ticket", 1021),
            875: (543, "oaks-parcel", 1022),
            876: (475, "card-key", 1023),
        }
        for index, (iid, slug, pokeapi) in links.items():
            self.assertEqual(self.q("SELECT g.item_id, i.slug FROM item_game g JOIN item i ON i.id=g.item_id "
                                    "WHERE g.game_id='lgpe' AND g.game_index=?", index), [(iid, slug)])
            self.assertGreater(self.one("SELECT COUNT(*) FROM item_game WHERE item_id=? AND game_id<>'lgpe'", iid), 0)
            self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id=?", pokeapi), 0)
        # Boîte Pokémon : le rattachement à 1139 est douteux, l'id PokeAPI 1007 est conservé
        self.assertEqual(self.q("SELECT i.id, i.slug, g.game_index FROM item i JOIN item_game g ON g.item_id=i.id "
                                "WHERE g.game_id='lgpe' AND (g.game_index=121 OR i.id IN (1007, 1139))"),
                         [(1007, "pokemon-box", 121)])
        self.assertEqual(self.q("SELECT game_id, game_index FROM item_game WHERE item_id=1139"), [("sw", 1075)])
        self.assertEqual(self.q("SELECT item_id, game_index FROM item_game WHERE game_id='lgpe' AND item_id IN (547, 436) ORDER BY item_id"),
                         [(547, 878)])
        # Lettres Végétales : 894 (GP) et 895 (GE) fusionnées
        rows = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='lgpe'")
        alts = [(iid, json.loads(e)["alt_game_indices"]) for iid, _, e in rows if "alt_game_indices" in json.loads(e)]
        self.assertEqual(alts, [(1033, [895])])
        self.assertEqual(self.q("SELECT game_index FROM item_game WHERE game_id='lgpe' AND item_id=1033"), [(894,)])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id=1034"), 0)
        self.assertFalse(any(index == 895 for _, index, _ in rows))
        indices = set()
        for _, index, e in rows:
            indices.add(index)
            indices.update(json.loads(e).get("alt_game_indices", []))
        self.assertEqual(len(indices), 280)
        disc = self.q("SELECT row_key, chosen_value, rule, alternatives, closed_update_id FROM discrepancy "
                      "WHERE opened_update_id=106 AND table_name='item_game' ORDER BY id")
        self.assertEqual(sorted((json.loads(k)[0], int(v), rule, json.loads(a)[0]["value"], c) for k, v, rule, a, c in disc),
                         sorted([(445, 445, "game-data", 1020, 106), (433, 433, "game-data", 1021, 106),
                                 (543, 543, "game-data", 1022, 106), (475, 475, "game-data", 1023, 106),
                                 (1007, 1007, "manual", 1139, 106)]))

    def test_new_items_counts_and_api(self):
        self.assertEqual(len(self.NEW_ITEMS), 124)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        for iid in self.NEW_ITEMS:
            names = self.q("SELECT language_id, game_id, text FROM translation WHERE entity_type='item' AND entity_id=? AND field='name'",
                           str(iid))
            self.assertEqual(len(names), 10, iid)
            for _, game, text in names:
                self.assertIsNone(game)
                self.assertFalse(text.endswith(("(1)", "(GP/GE)", "(GP)", "(GE)")), (iid, text))
            self.assertEqual(self.q("SELECT game_id FROM item_game WHERE item_id=?", iid), [("go",), ("lgpe",)] if iid in (1015, 1018) else [("lgpe",)], iid)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=106").startswith("Lot 10c"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        for iid, slug, fr in ((1006, 'autograph', 'Dédicace de Bob'), (1007, 'pokemon-box', 'Boîte Pokémon'), (1014, 'silver-razz-berry', 'Baie Framby argentée'), (1033, 'leaf-letter--pikachu', 'Lettre Végétale'), (1036, 'lure', 'Parfum'), (1040, 'health-candy', 'Bonbon Santé S'), (1058, 'bulbasaur-candy', 'Bonbon Bulbizarre'), (1136, 'meltan-candy', 'Bonbon Meltan'), (1137, 'magmar-candy', 'Bonbon Magmar'), (445, 'secret-key', 'Clé Secrète'), (433, 'ss-ticket', 'Passe Bateau'), (543, 'oaks-parcel', 'Colis Chen'), (475, 'card-key', 'Carte Magnétique'), (1139, 'pokemon-box-link', 'Boîte Pokémon'), (50, 'rare-candy', 'Super Bonbon')):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            self.assertEqual((it["slug"], it["names"]["fr"]), (slug, fr))
            if iid == 1139:
                self.assertNotIn("lgpe", it["games"])
                continue
            g = it["games"]["lgpe"]
            self.assertEqual(self.MAPPING[g["game_index"]], iid)
            self.assertIn("pocket", g["extra"])
        leaf = json.loads((API / "item" / "1033.json").read_text("utf-8"))
        self.assertEqual(leaf["games"]["lgpe"]["extra"], {"alt_game_indices": [895], "pocket": "general"})


class Phase10dItemsLA(unittest.TestCase):
    """Lot 10d (Objets Lot #22) : tous les objets de la besace de Légendes Pokémon : Arceus (la).
    ItemStorage8LA.cs : poches General (166) et Key (77) ; recettes (43) exclues, Poké Ball (-) 1622 exclue (état inutilisé).
    242 index → 238 objets (Objets Perdus 1765–1769 fusionnés sur 11765) ; 113 item existants réutilisés,
    12 nouveaux item PokeAPI (1662, 1664, 2220–2229) et 113 nouveaux item hors PokeAPI (11608–11807).
    item 2 274 → 2 399 ; item_game 9 722 → 9 960 (+238 la) ; discrepancy 8 379 → 8 383 (clos).
    availability inchangée (55 304).
    Données 2027.01.01.13, update_log 107."""
    MAPPING = {
        17: 17, 23: 23, 24: 24, 25: 25, 26: 26, 27: 27, 28: 28, 29: 29,
        39: 39, 41: 41, 50: 50, 54: 54, 72: 72, 73: 73, 75: 75, 80: 80,
        81: 81, 82: 82, 83: 83, 84: 84, 85: 85, 90: 90, 91: 91, 92: 92,
        107: 107, 108: 108, 109: 109, 110: 110, 111: 111, 149: 126, 150: 127, 151: 128,
        152: 129, 153: 130, 154: 131, 155: 132, 157: 134, 158: 135, 159: 136, 160: 137,
        161: 138, 162: 139, 163: 140, 164: 141, 166: 143, 168: 145, 233: 210, 252: 229,
        298: 275, 299: 276, 300: 277, 301: 278, 302: 279, 303: 280, 304: 281, 305: 282,
        306: 283, 307: 284, 308: 285, 309: 286, 310: 287, 311: 288, 312: 289, 313: 290,
        321: 298, 322: 299, 323: 300, 324: 301, 325: 302, 326: 303, 327: 304, 441: 418,
        455: 432, 466: 444, 583: 624, 632: 675, 638: 681, 644: 684, 849: 885, 1125: 1183,
        1126: 1184, 1127: 1185, 1128: 1186, 1231: 1289, 1232: 1290, 1233: 1291, 1234: 1292, 1235: 1293,
        1236: 1294, 1237: 1295, 1238: 1296, 1239: 1297, 1240: 1298, 1241: 1299, 1242: 1300, 1243: 1301,
        1244: 1302, 1245: 1303, 1246: 1304, 1247: 1305, 1248: 1306, 1249: 1307, 1250: 1308, 1251: 1309,
        1608: 11608, 1609: 11609, 1610: 11610, 1611: 2160, 1612: 11612, 1613: 11613, 1614: 11614, 1615: 11615,
        1616: 56, 1617: 11617, 1618: 11618, 1619: 11619, 1620: 11620, 1621: 11621, 1624: 11624, 1625: 11625,
        1626: 11626, 1627: 11627, 1628: 11628, 1629: 11629, 1630: 11630, 1631: 11631, 1632: 11632, 1633: 11633,
        1634: 11634, 1635: 11635, 1636: 11636, 1637: 11637, 1638: 11638, 1639: 11639, 1651: 11651, 1678: 11678,
        1679: 11679, 1681: 11681, 1682: 11682, 1684: 11684, 1686: 11686, 1687: 11687, 1688: 11688, 1689: 11689,
        1690: 11690, 1691: 2230, 1692: 2231, 1693: 11693, 1694: 11694, 1695: 11695, 1696: 11696, 1699: 11699,
        1700: 11700, 1701: 11701, 1702: 11702, 1703: 11703, 1704: 11704, 1705: 11705, 1706: 11706, 1707: 11707,
        1708: 11708, 1709: 11709, 1710: 2220, 1711: 2221, 1712: 2222, 1713: 2226, 1716: 11716, 1717: 11717,
        1720: 11720, 1721: 11721, 1722: 11722, 1723: 11723, 1724: 11724, 1725: 11725, 1726: 11726, 1727: 11727,
        1728: 11728, 1732: 11732, 1733: 11733, 1734: 11734, 1735: 11735, 1736: 11736, 1737: 11737, 1738: 11738,
        1739: 11739, 1740: 11740, 1741: 11741, 1742: 11742, 1743: 11743, 1744: 11744, 1745: 11745, 1746: 2227,
        1747: 2228, 1748: 2223, 1749: 2224, 1750: 2225, 1754: 11754, 1755: 11755, 1756: 11756, 1757: 11757,
        1758: 11758, 1759: 11759, 1760: 11760, 1761: 11761, 1762: 11762, 1763: 441, 1764: 11764, 1765: 11765,
        1766: 11765, 1767: 11765, 1768: 11765, 1769: 11765, 1771: 2229, 1776: 11776, 1777: 1659, 1778: 1660,
        1779: 1661, 1780: 1662, 1782: 11782, 1785: 2219, 1786: 11786, 1787: 11787, 1788: 11788, 1789: 11789,
        1790: 11790, 1792: 11792, 1793: 11793, 1794: 11794, 1795: 11795, 1796: 11796, 1797: 11797, 1798: 11798,
        1799: 11799, 1800: 11800, 1801: 11801, 1802: 11802, 1803: 11803, 1804: 11804, 1805: 11805, 1806: 11806,
        1807: 11807, 1828: 1664,
    }
    NEW_ITEMS = [
        1662, 1664, 2220, 2221, 2222, 2223, 2224, 2225, 2226, 2227, 2228, 2229, 11608, 11609, 11610, 11612, 11613, 11614, 11615, 11617,
        11618, 11619, 11620, 11621, 11624, 11625, 11626, 11627, 11628, 11629, 11630, 11631, 11632, 11633, 11634, 11635, 11636, 11637, 11638, 11639,
        11651, 11678, 11679, 11681, 11682, 11684, 11686, 11687, 11688, 11689, 11690, 11693, 11694, 11695, 11696, 11699, 11700, 11701, 11702, 11703,
        11704, 11705, 11706, 11707, 11708, 11709, 11716, 11717, 11720, 11721, 11722, 11723, 11724, 11725, 11726, 11727, 11728, 11732, 11733, 11734,
        11735, 11736, 11737, 11738, 11739, 11740, 11741, 11742, 11743, 11744, 11745, 11754, 11755, 11756, 11757, 11758, 11759, 11760, 11761, 11762,
        11764, 11765, 11776, 11782, 11786, 11787, 11788, 11789, 11790, 11792, 11793, 11794, 11795, 11796, 11797, 11798, 11799, 11800, 11801, 11802,
        11803, 11804, 11805, 11806, 11807,
    ]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def _indices(self):
        rows = self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='la'")
        idx = {}
        for iid, gi, e in rows:
            idx[gi] = iid
            for a in json.loads(e).get("alt_game_indices", []):
                idx[a] = iid
        return rows, idx

    def test_item_game_la(self):
        self.assertEqual(self.q("SELECT id, generation_id, pokeapi_version_group FROM game WHERE id='la'"),
                         [("la", 8, "legends-arceus")])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        rows, idx = self._indices()
        self.assertEqual(len(rows), 238)
        self.assertEqual(len(idx), 242)
        self.assertEqual(idx, self.MAPPING)
        self.assertEqual(dict(self.q("SELECT json_extract(extra, '$.pocket'), COUNT(*) FROM item_game WHERE game_id='la' GROUP BY 1")),
                         {'general': 166, 'key': 72})
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='lgpe'"), 279)
        # recettes (poche Treasure, hors besace) exclues
        recipes = {1640, 1641, 1642, 1643, 1644, 1646, 1647, 1648, 1649, 1650, 1652, 1653, 1654, 1655, 1656, 1657, 1658,
                   1659, 1660, 1661, 1662, 1663, 1664, 1665, 1666, 1667, 1668, 1669, 1670, 1671, 1673, 1674, 1675, 1676,
                   1677, 1729, 1730, 1731, 1751, 1752, 1753, 1783, 1784}
        self.assertEqual(len(recipes), 43)
        self.assertFalse(recipes & set(idx))
        # Poké Ball (-) 1622 : état inutilisé, exclu
        self.assertNotIn(1622, idx)
        # aucun prix : les prix PokeAPI LA portent sur les Balls modernes, absentes de la besace
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='la' AND price IS NOT NULL"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='frlgsw'"), 0)
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)

    def test_links_balls_and_distinct_items(self):
        rows, idx = self._indices()
        # Muscle + (LA) → 56 ; Remède Secret (LA) → 441
        self.assertEqual(idx[1616], 56)
        self.assertEqual(idx[1763], 441)
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (56, 441) ORDER BY id"), [("dire-hit",), ("secret-potion",)])
        # Étrange Ball → 2219, unreleased comme sv
        self.assertEqual(self.q("SELECT item_id, game_index, extra FROM item_game WHERE game_id='la' AND game_index=1785"),
                         [(2219, 1785, '{"pocket":"general","unreleased":true}')])
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='la' AND json_extract(extra, '$.unreleased') = 1"), 1)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item WHERE id=1663"), 0)
        # Balls Hisui : ids PokeAPI propres 2220–2229
        self.assertEqual([idx[i] for i in (1710, 1711, 1712, 1748, 1749, 1750, 1713, 1746, 1747, 1771)],
                         [2220, 2221, 2222, 2223, 2224, 2225, 2226, 2227, 2228, 2229])
        self.assertFalse({2, 3, 4, 452} & {idx[i] for i in (1710, 1711, 1712, 1748)})
        # Boule de Neige (LA) et Graine Maîtrise : objets distincts de 689 et 12558
        self.assertEqual(self.q("SELECT id, slug FROM item WHERE id IN (11689, 11621) ORDER BY id"),
                         [(11621, "seed-of-mastery--hisui"), (11689, "snowball--hisui")])
        self.assertEqual(self.q("SELECT game_id FROM item_game WHERE item_id=689 AND game_id='la'"), [])
        self.assertEqual(self.q("SELECT game_id FROM item_game WHERE item_id=12558"), [("za",)])
        # Objets Perdus (1)–(5) fusionnés
        alts = [(iid, json.loads(e)["alt_game_indices"]) for iid, _, e in rows if "alt_game_indices" in json.loads(e)]
        self.assertEqual(alts, [(11765, [1766, 1767, 1768, 1769])])
        disc = self.q("SELECT row_key, chosen_value, rule, alternatives FROM discrepancy "
                      "WHERE opened_update_id=107 AND table_name='item_game' ORDER BY id")
        self.assertEqual(sorted((json.loads(k)[0], int(v), rule, json.loads(a)[0]["value"]) for k, v, rule, a in disc),
                         sorted([(11621, 11621, "manual", 12558), (11689, 11689, "manual", 689), (2219, 2219, "game-data", 1663)]))

    def test_new_items_counts_and_api(self):
        self.assertEqual(len(self.NEW_ITEMS), 125)
        self.assertEqual(sum(1 for i in self.NEW_ITEMS if i >= 10000), 113)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)
        self.assertEqual(self.one("SELECT COUNT(DISTINCT slug) FROM item"), 2436)
        for iid in self.NEW_ITEMS:
            names = self.q("SELECT language_id, game_id, text FROM translation WHERE entity_type='item' AND entity_id=? AND field='name'",
                           str(iid))
            self.assertEqual(len(names), 10, iid)
            for _, game, text in names:
                self.assertIsNone(game)
                self.assertFalse(text.endswith(("(LA)", "(-)")), (iid, text))
                if not 11787 <= iid <= 11807:
                    self.assertFalse(text.endswith(("(1)", "(2)", "(3)", "(4)", "(5)")), (iid, text))
            self.assertEqual(self.q("SELECT game_id FROM item_game WHERE item_id=?", iid), [("la",)], iid)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=107").startswith("Lot 10d"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        for iid, slug, fr in ((2220, 'lapoke-ball', 'Poké Ball'), (2229, 'laorigin-ball', 'Origine Ball'), (2219, 'lastrange-ball', 'Étrange Ball'),
                              (1662, 'blank-plate', 'Plaque Renouveau'), (1664, 'legend-plate', 'Plaque Légende'),
                              (11621, 'seed-of-mastery--hisui', 'Graine Maîtrise'), (11689, 'snowball--hisui', 'Boule de Neige'),
                              (11765, 'lost-satchel', 'Objet Perdu'), (11787, 'old-verse-1', 'Vieux Poème (1)'), (11613, 'apricorn', 'Noigrume'),
                              (56, 'dire-hit', 'Muscle +'), (441, 'secret-potion', 'Remède Secret')):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            self.assertEqual((it["slug"], it["names"]["fr"]), (slug, fr), iid)
            self.assertIn("la", it["games"], iid)
        lost = json.loads((API / "item" / "11765.json").read_text("utf-8"))
        self.assertEqual(lost["games"]["la"]["extra"], {"alt_game_indices": [1766, 1767, 1768, 1769], "pocket": "key"})



class Phase10eItemsGO(unittest.TestCase):
    """Lot 10e (Objets Lot #23) : les objets du sac de Pokémon GO (go).
    GAME_MASTER alexelgt du 2026-12-22 : 202 gabarits itemSettings ; ids numériques de l'enum Item extraits des protos
    du jeu (WatWowMap/pogo-data-api), recoupés par proto_enums.json. game_index = id numérique GO.
    63 objets retenus : 26 item existants reliés à go, 37 nouveaux item hors PokeAPI (10000 + id GO), sans collision.
    Exclus 139 : 70 tickets d'événement (versions « To Gift » comprises), 19 points de pass, 3 Balls non stockées,
    5 inutilisés, 3 améliorations de stockage, 8 monnaies ou ressources, 22 ressources masquées, 9 douteux.
    Noms des nouveaux objets : textes officiels du jeu (PokeMiners/pogo_assets), sauf zh-Hans absent de ces fichiers ;
    Incubateur à durée limitée 10904 : Bulbapedia (en, ja), source unique.
    item 2 399 → 2 436 ; item_game 9 960 → 10 023 (+63 go) ; translation 90 782 → 91 108 (+326) ;
    external_id 14 903 → 14 977 ; discrepancy 8 383 inchangé (1 907 ouverts) ; availability 55 304 inchangé.
    Données 2027.01.01.13, update_log 108."""
    MAPPING = {
        1: 4, 2: 3, 3: 2, 4: 1, 7: 10007, 101: 17, 102: 26, 103: 25, 104: 24, 201: 28, 202: 29,
        301: 208, 302: 10302, 303: 10303, 304: 836, 305: 837,
        401: 10401, 405: 10405, 406: 10406, 407: 10407,
        501: 10501, 502: 10502, 503: 10503, 504: 10504, 505: 10505, 506: 10506,
        701: 141, 703: 143, 705: 145, 706: 1015, 708: 1018, 709: 10709, 802: 10802, 803: 10803,
        901: 10901, 902: 10902, 903: 10903, 904: 10904,
        1101: 80, 1102: 198, 1103: 210, 1104: 212, 1105: 229, 1106: 11106, 1107: 11107, 1150: 1938,
        1201: 11201, 1202: 11202, 1203: 11203, 1204: 11204, 1301: 50, 1302: 11302,
        1401: 11401, 1402: 11402, 1404: 91, 1405: 11405, 1406: 11406, 1408: 11408,
        1501: 11501, 1502: 11502, 1503: 11503, 1504: 11504, 1505: 11505,
    }
    NEW_ITEMS = [10007, 10302, 10303, 10401, 10405, 10406, 10407, 10501, 10502, 10503, 10504, 10505, 10506,
                 10709, 10802, 10803, 10901, 10902, 10903, 10904, 11106, 11107, 11201, 11202, 11203, 11204,
                 11302, 11401, 11402, 11405, 11406, 11408, 11501, 11502, 11503, 11504, 11505]

    def setUp(self):
        self.db = sqlite3.connect(BUILD / "pokedata.sqlite")
        self.q = lambda s, *a: self.db.execute(s, a).fetchall()
        self.one = lambda s, *a: self.q(s, *a)[0][0]

    def tearDown(self):
        self.db.close()

    def test_item_game_go(self):
        self.assertEqual(self.one("SELECT COUNT(*) FROM item"), 2436)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game"), 10023)
        rows = self.q("SELECT game_index, item_id, price, extra FROM item_game WHERE game_id='go'")
        self.assertEqual(len(rows), 63)
        self.assertEqual({g: i for g, i, _, _ in rows}, self.MAPPING)
        self.assertTrue(all(p is None for _, _, p, _ in rows))
        for g, i, _, e in rows:
            self.assertEqual(set(json.loads(e)), {"category"}, g)
            if i >= 10000:
                self.assertEqual(i, 10000 + g)
        self.assertEqual(self.one("SELECT COUNT(*) FROM item_game WHERE game_id='go' AND json_extract(extra, '$.category') = 'global_event_ticket'"), 0)
        # tickets d'événement exclus, versions « To Gift » comprises ; Balls non stockées exclues
        for g in (5, 6, 8, 1403, 1507, 1608, 2279, 2307):
            self.assertNotIn(g, {r[0] for r in rows})
        self.assertEqual(self.one("SELECT COUNT(*) FROM availability"), 55304)
        self.assertEqual(self.one("SELECT COUNT(*) FROM encounter"), 73415)

    def test_links_existing_items(self):
        # Baie Nanana argentée : ITEM_GOLDEN_PINAP_BERRY → 1018 silver-pinap-berry ; Pièces de Mordudor → 1938
        self.assertEqual(self.MAPPING[708], 1018)
        self.assertEqual(self.q("SELECT slug FROM item WHERE id IN (836, 837, 1018, 1938) ORDER BY id"),
                         [("bottle-cap",), ("gold-bottle-cap",), ("silver-pinap-berry",), ("gimmighoul-coin",)])
        self.assertEqual(sorted(self.q("SELECT game_id FROM item_game WHERE item_id=1018")), [("go",), ("lgpe",)])
        self.assertEqual(self.one("SELECT COUNT(DISTINCT item_id) FROM item_game WHERE game_id='go' AND item_id < 10000"), 26)

    def test_new_items_counts_and_api(self):
        self.assertEqual(len(self.NEW_ITEMS), 37)
        self.assertEqual(self.one("SELECT COUNT(*) FROM translation"), 91108)
        self.assertEqual(self.one("SELECT COUNT(*) FROM external_id"), 14977)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy"), 8383)
        self.assertEqual(self.one("SELECT COUNT(*) FROM discrepancy WHERE closed_update_id IS NULL"), 1907)
        for iid in self.NEW_ITEMS:
            names = dict((l, t) for l, t in self.q(
                "SELECT language_id, text FROM translation WHERE entity_type='item' AND entity_id=? AND field='name'", str(iid)))
            self.assertNotIn("zh-Hans", names, iid)
            expected = {"en", "ja"} if iid == 10904 else {"ja", "en", "fr", "de", "it", "es", "es-419", "ko", "zh-Hant"}
            self.assertEqual(set(names), expected, iid)
            self.assertEqual(self.q("SELECT game_id FROM item_game WHERE item_id=?", iid), [("go",)], iid)
            self.assertEqual(self.q("SELECT go_template IS NOT NULL FROM item WHERE id=?", iid), [(1,)], iid)
        self.assertEqual(self.q("SELECT data_version, schema_version, id FROM update_log ORDER BY id DESC LIMIT 1"),
                         [("2027.01.01.13", "1.12.0", 108)])
        self.assertTrue(self.one("SELECT trigger FROM update_log WHERE id=108").startswith("Lot 10e"))
        idx = json.loads((API / "index.json").read_text("utf-8"))
        self.assertEqual(idx["data_version"], "2027.01.01.13")
        self.assertEqual((idx["counts"]["items"], idx["counts"]["item_game"], idx["counts"]["translations"]), (2436, 10023, 91108))
        for iid, slug, fr in ((11106, "sinnoh-stone", "Pierre Sinnoh"), (11107, "unova-stone", "Pierre Unys"),
                              (10007, "go-safari-ball", "Safari GO Ball"), (10803, "postcard-book", "Album de Cartes postales"),
                              (11302, "rare-candy-xl", "Super Bonbon L"), (10506, "golden-lure-module", "Module Leurre Doré")):
            it = json.loads((API / "item" / f"{iid}.json").read_text("utf-8"))
            self.assertEqual((it["slug"], it["names"]["fr"]), (slug, fr), iid)
            self.assertEqual(list(it["games"]), ["go"], iid)
        timed = json.loads((API / "item" / "10904.json").read_text("utf-8"))
        self.assertEqual(timed["names"]["en"], "Timed Incubator")
        self.assertNotIn("fr", timed["names"])
