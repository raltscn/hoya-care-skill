import base64
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPTS=Path(__file__).resolve().parents[1]/"skills/hoya-care/scripts"
sys.path.insert(0,str(SCRIPTS))
import hoya_store as store
import hoya_rack as rack
import hoya_atlas as atlas

# Synthetic inputs only; these are software fixtures, not observed Hoya results.
PLANT={"plant_id":"P001","display_name":"紫罗兰球兰","scientific_name":"Hoya lacunosa (Violet)",
       "identity_status":"provisional","identity_url":"","stage":"stable","traits":[]}
OBS={"plant_id":"P001","branch_id":"B01","date":"2026-01-01","stage":"stable","metric":"internode_mm",
     "unit":"mm","value":18,"method":"ruler, same branch","mature":True,"sample_count":3}
SOURCE={"claim_id":"C001","plant_id":"P001","claim":"synthetic claim","url":"https://example.com/",
        "grade":"C","status":"verified","checked_date":"2026-01-01"}
CARD={"title":"紫罗兰球兰 <script>alert(1)</script>","subtitle":"暂定身份",
      "label":["H. lacunosa (Violet)","紫罗兰球兰"],"sections":[{"heading":"参数",
      "paragraphs":["<img onerror=alert(1)>"],"table":{"headers":["项目","值"],"rows":[["日温","25℃"]]}}],
      "images":[],"sources":[{"label":"test source","url":"https://example.com/"}]}
RANGES={"day_temp_c":[23,27],"night_temp_c":[18,22],"day_rh_pct":[60,75],
        "night_rh_pct":[60,75],"ppfd":[120,200],"hours":[12,14]}
MEASURED={"day_temp_c":[24,26],"night_temp_c":[19,21],"day_rh_pct":[65,70],
          "night_rh_pct":[65,70],"ppfd":[150,180],"hours":[13,13]}

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.db=self.root/"private.sqlite3"
    def open(self,write=False):
        return closing(store.db_connect(self.db,write))
    def init_plant(self):
        store.init(self.db)
        with self.open(True) as c,c:
            store.plant_put(c,PLANT)
    def test_read_missing_does_not_create(self):
        with self.assertRaises(ValueError):
            store.db_connect(self.db)
        self.assertFalse(self.db.exists())
    def test_init_idempotent_and_upsert(self):
        self.init_plant()
        self.assertFalse(store.init(self.db)["created"])
        with self.open(True) as c,c:
            store.observation_add(c,OBS)
            store.plant_put(c,dict(PLANT,notes="new"))
        with self.open() as c:
            self.assertEqual(store.list_records(c,"plant")[0]["notes"],"new")
            self.assertEqual(len(store.list_records(c,"observation")),1)
            with self.assertRaises(sqlite3.OperationalError):
                store.plant_put(c,PLANT)
    def test_validation_and_foreign_key(self):
        self.init_plant()
        with self.open(True) as c,c:
            for obj in (dict(PLANT,identity_status="verified"),dict(PLANT,plant_id="../private")):
                with self.assertRaises(ValueError): store.plant_put(c,obj)
            for obj in (dict(OBS,unit="cm"),dict(OBS,value=float("nan")),dict(OBS,sample_count=0),dict(OBS,date="2026-02-30")):
                with self.assertRaises(ValueError): store.observation_add(c,obj)
            with self.assertRaises(sqlite3.IntegrityError): store.observation_add(c,dict(OBS,plant_id="OTHER"))
            with self.assertRaises(ValueError): store.source_put(c,dict(SOURCE,url="javascript:alert(1)"))
    def test_trend_grouping(self):
        self.init_plant()
        with self.open(True) as c,c:
            for obs in (OBS,dict(OBS,date="2026-02-01",value=13),dict(OBS,date="2026-03-01",value=2,mature=False),
                        dict(OBS,date="2026-03-01",value=99,method="other"),dict(OBS,date="2026-03-01",value=90,branch_id="B02")):
                store.observation_add(c,obs)
        with self.open() as c:
            result=store.trend(c,"P001","B01","internode_mm")
            self.assertFalse(result["causal_inference"])
            self.assertEqual(len(result["groups"]),2)
            group=next(g for g in result["groups"] if g["method"]==OBS["method"])
            self.assertAlmostEqual(group["delta_pct"],-100*5/18)
            self.assertEqual(len(group["points"]),2)
    def test_zero_and_same_day(self):
        self.init_plant()
        with self.open(True) as c,c:
            store.observation_add(c,dict(OBS,value=0))
            store.observation_add(c,dict(OBS,value=2))
        with self.open() as c:
            group=store.trend(c,"P001","B01","internode_mm")["groups"][0]
            self.assertIsNone(group["delta"])
            self.assertIsNone(group["delta_pct"])
    def test_sources_and_backup(self):
        self.init_plant()
        with self.open(True) as c,c:
            store.source_put(c,SOURCE)
            store.source_put(c,dict(SOURCE,claim_id="C002",status="index-only",checked_date="2026-12-01"))
        dest=self.root/"backup.sqlite3"
        with self.open() as c:
            self.assertTrue(all(x["stale"] for x in store.source_status(c,"2026-12-07",180)))
            self.assertFalse(store.source_status(c,"2026-01-02",180)[0]["stale"])
            store.backup(c,dest)
            with self.assertRaises(FileExistsError): store.backup(c,dest)
        with closing(store.db_connect(dest)) as c:
            self.assertEqual(len(store.list_records(c,"source")),2)
    def test_unknown_version(self):
        with closing(sqlite3.connect(self.db)) as c,c: c.execute("PRAGMA user_version=99")
        with self.assertRaises(ValueError): store.init(self.db)
        with closing(sqlite3.connect(self.db)) as c: self.assertEqual(c.execute("PRAGMA user_version").fetchone()[0],99)
    def test_cli(self):
        script=str(SCRIPTS/"hoya_store.py")
        result=subprocess.run([sys.executable,script,"--db",str(self.db),"init"],capture_output=True,text=True,encoding="utf-8")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertTrue(json.loads(result.stdout)["created"])

class RackTests(unittest.TestCase):
    def evaluate(self,measured,limits=RANGES):
        return rack.match({"plants":[{"id":"P1","limits":limits}],"positions":[{"id":"R1","measured":measured}]})[0]
    def test_compatible_and_envelopes(self):
        out=self.evaluate(MEASURED)
        self.assertEqual(out["status"],"compatible")
        self.assertAlmostEqual(out["derived_envelopes"]["dli"][0],7.02)
        self.assertGreater(out["derived_envelopes"]["day_air_vpd_kpa"][1],out["derived_envelopes"]["day_air_vpd_kpa"][0])
    def test_partial_conflict_unknown(self):
        self.assertEqual(self.evaluate(dict(MEASURED,ppfd=[100,180]))["status"],"partial")
        self.assertEqual(self.evaluate(dict(MEASURED,ppfd=[220,250],hours=None))["status"],"conflict")
        self.assertEqual(self.evaluate(dict(MEASURED,ppfd=None))["status"],"unknown")
        self.assertEqual(self.evaluate(dict(MEASURED,ppfd=[100,180],hours=None))["status"],"unknown")
    def test_optional_target(self):
        out=self.evaluate(MEASURED,dict(RANGES,dli=[10,12]))
        self.assertEqual(out["status"],"conflict")
        self.assertEqual(out["fields"]["dli"]["basis"],"range-envelope")
    def test_invalid(self):
        for value in ([180,100],[1,10001],[True,2],[0,float("nan")]):
            with self.assertRaises(ValueError): self.evaluate(dict(MEASURED,ppfd=value))
        with self.assertRaises(ValueError): self.evaluate(dict(MEASURED,day_rh_pct=[60,110]))

class AtlasTests(unittest.TestCase):
    def test_escape_and_csp(self):
        h=atlas.render(CARD)
        self.assertIn("&lt;script&gt;",h)
        self.assertNotIn("<script>",h)
        self.assertNotIn("<img onerror=",h)
        self.assertIn("Content-Security-Policy",h)
        self.assertIn("https://example.com/",h)
    def test_reject_url_and_table(self):
        for url in ("javascript:alert(1)","file:///secret","https://u:p@example.com/"):
            with self.assertRaises(ValueError): atlas.render(dict(CARD,sources=[{"label":"bad","url":url}]))
        with self.assertRaises(ValueError): atlas.render(dict(CARD,sections=[{"heading":"bad","table":{"headers":["a"],"rows":[["a","b"]]}}]))
    def test_image_and_traversal(self):
        # A real tiny PNG, used only to validate embedding, not a plant photo.
        png=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/"approved"
            root.mkdir()
            (root/"a.png").write_bytes(png)
            (root.parent/"outside.png").write_bytes(png)
            img={"file":"a.png","caption":"flower","role":"species-flower","rights":"user-owned"}
            html=atlas.render(dict(CARD,images=[img]),root)
            self.assertIn("data:image/png;base64,",html)
            self.assertIn("原种开花参考（非该园艺克隆）",html)
            self.assertNotIn(str(root),html)
            for bad in (dict(img,file="../outside.png"),dict(img,file=str(root/"a.png")),dict(img,rights="unknown"),dict(img,rights="authorized")):
                with self.assertRaises(ValueError): atlas.render(dict(CARD,images=[bad]),root)
            (root/"fake.svg").write_text("<svg/>",encoding="utf-8")
            with self.assertRaises(ValueError): atlas.render(dict(CARD,images=[dict(img,file="fake.svg")]),root)
            try:
                (root/"escape.png").symlink_to(root.parent/"outside.png")
            except OSError:
                pass
            else:
                with self.assertRaises(ValueError): atlas.render(dict(CARD,images=[dict(img,file="escape.png")]),root)
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,out=Path(tmp)/"atlas.json",Path(tmp)/"atlas.html"
            src.write_text(json.dumps(CARD),encoding="utf-8")
            cmd=[sys.executable,str(SCRIPTS/"hoya_atlas.py"),"--input",str(src),"--output",str(out)]
            result=subprocess.run(cmd,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            old=out.read_bytes()
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(out.read_bytes(),old)

if __name__=="__main__":
    unittest.main()
