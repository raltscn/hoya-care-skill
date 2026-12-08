import json
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

SCRIPTS=Path(__file__).resolve().parents[1]/"skills/hoya-care/scripts"
sys.path.insert(0,str(SCRIPTS))
import hoya_manage as manage
import hoya_store as store

# Synthetic software fixtures, NOT real plant observations or recommended thresholds.
DATE="2026-01-08"
PLANT={"plant_id":"P1","display_name":"紫罗兰球兰 <script>","scientific_name":"Hoya lacunosa (Violet)",
       "identity_status":"provisional","identity_url":"","stage":"stable"}
POSITION={"position_id":"R1","name":"test rack"}
LIMITS={"day_temp_c":[23,27],"night_temp_c":[18,22],"day_rh_pct":[60,75],
        "night_rh_pct":[60,75],"ppfd":[120,200],"hours":[12,14]}
MEASURED={"day_temp_c":[24,26],"night_temp_c":[19,21],"day_rh_pct":[65,70],
          "night_rh_pct":[65,70],"ppfd":[150,180],"hours":[13,13]}
PROFILE={"record_id":"PR1","date":DATE,"plant_id":"P1","stage":"stable","limits":LIMITS,
         "basis":"synthetic software fixture","grade":"D"}
MEASUREMENT={"record_id":"M1","date":DATE,"position_id":"R1","basis":"measured","method":"fixture","measured":MEASURED}
PLACEMENT={"record_id":"L1","date":DATE,"plant_id":"P1","position_id":"R1"}
CHECK={"record_id":"C1","date":DATE,"plant_id":"P1","stage":"stable","substrate":"almost-dry",
       "roots":"healthy","health":"normal","method":"fixture"}
EVENT={"record_id":"EV1","date":"2026-01-07","plant_id":"P1","event":"water","water_ml":20}
OBS={"plant_id":"P1","branch_id":"B1","date":DATE,"stage":"stable","metric":"internode_mm",
     "unit":"mm","value":18,"method":"ruler","mature":True,"sample_count":3}
EXPERIMENT={"record_id":"EX1","date":DATE,"plant_id":"P1","branch_id":"B1","metric":"internode_mm",
            "stage":"stable","method":"ruler","sample_count":3,"goal":"fixture","changed_variable":"light",
            "stop_conditions":"health concern"}
SOURCE={"claim_id":"S1","plant_id":"P1","claim":"test","url":"https://example.com/","grade":"D",
        "status":"unverified","checked_date":DATE}

def data(**overrides):
    d={"plant":[PLANT],"position":[POSITION],"profile":[PROFILE],"measurement":[MEASUREMENT],
       "placement":[PLACEMENT],"check":[CHECK],"event":[EVENT],"observation":[OBS],
       "experiment":[EXPERIMENT],"source":[SOURCE]}
    d.update(overrides)
    return d

class DailyManagement(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.db=self.root/"collection.sqlite3"
        self.assertTrue(store.init(self.db)["created"])
    def read(self): return closing(store.db_connect(self.db))
    def seed(self,**kwargs): return manage.batch(self.db,data(**kwargs),True)
    def plan(self,day=DATE,**kwargs):
        with self.read() as c: return manage.care_plan(c,day,**kwargs)["plants"][0]
    def export(self):
        with self.read() as c: return manage.export_data(c)
    def schema1(self):
        # Existing v1.3 tables/rows are preserved; remove only newly created empty tables.
        with closing(store.db_connect(self.db,True)) as c,c:
            store.plant_put(c,PLANT)
            store.observation_add(c,OBS)
            store.source_put(c,SOURCE)
            c.execute("DROP TABLE management_records")
            c.execute("DROP TABLE rack_positions")
            c.execute("PRAGMA user_version=1")
    def test_fresh_schema_and_empty_collection(self):
        with self.read() as c:
            self.assertEqual(store.schema_version(c),2)
            self.assertEqual(manage.care_plan(c,DATE)["plants"],[])
            self.assertTrue(all(not x for x in manage.export_data(c).values()))
    def test_schema1_migration_backup_preserves_data(self):
        self.schema1()
        self.assertEqual(store.init(self.db)["schema_version"],1)
        with self.read() as c:
            self.assertEqual(store.list_records(c,"plant"),[PLANT])
            with self.assertRaises(ValueError): manage.care_plan(c,DATE)
        backup=self.root/"old.sqlite3"
        result=manage.migrate(self.db,backup)
        self.assertTrue(result["migrated"])
        with closing(store.db_connect(backup)) as c:
            self.assertEqual(store.schema_version(c),1)
            self.assertEqual(store.list_records(c,"observation"),[OBS])
        with self.read() as c:
            self.assertEqual(store.schema_version(c),2)
            self.assertEqual(store.list_records(c,"plant"),[PLANT])
            self.assertEqual(store.list_records(c,"source"),[SOURCE])
        self.assertFalse(manage.migrate(self.db,self.root/"unused.sqlite3")["migrated"])
        self.assertFalse((self.root/"unused.sqlite3").exists())
    def test_migration_refuses_existing_backup(self):
        self.schema1()
        backup=self.root/"existing.sqlite3"
        backup.write_bytes(b"keep")
        with self.assertRaises(FileExistsError): manage.migrate(self.db,backup)
        self.assertEqual(backup.read_bytes(),b"keep")
        with self.read() as c: self.assertEqual(store.schema_version(c),1)
    def test_preview_apply_replay(self):
        before=self.db.read_bytes()
        pre=manage.batch(self.db,data())
        self.assertFalse(pre["applied"])
        self.assertEqual(pre["counts"]["plant"]["inserted"],1)
        self.assertEqual(before,self.db.read_bytes())
        self.assertEqual(self.export()["plant"],[])
        applied=self.seed()
        self.assertTrue(applied["applied"])
        replay=self.seed()
        self.assertEqual(sum(x["inserted"] for x in replay["counts"].values()),0)
        self.assertEqual(sum(x["skipped"] for x in replay["counts"].values()),10)
    def test_conflicting_id_atomic_rollback(self):
        self.seed()
        previous=self.export()
        invalid={"plant":[dict(PLANT,plant_id="P2")],"measurement":[dict(MEASUREMENT,basis="estimated")]}
        for apply in (False,True):
            with self.assertRaises(ValueError): manage.batch(self.db,invalid,apply)
            self.assertEqual(self.export(),previous)
    def test_unknown_fk_and_duplicate_names(self):
        with self.assertRaises(ValueError):
            self.seed(placement=[dict(PLACEMENT,position_id="missing")])
        self.assertEqual(self.export()["plant"],[])
        self.seed(plant=[PLANT,dict(PLANT,plant_id="P2")])
        self.assertEqual(len(self.export()["plant"]),2)
    def test_invalid_ranges_and_observation(self):
        for invalid in ({"measurement":[dict(MEASUREMENT,measured=dict(MEASURED,ppfd=[200,100]))]},
                        {"check":[dict(CHECK,date="2026-02-30")]},
                        {"experiment":[dict(EXPERIMENT,sample_count=0)]},
                        {"event":[dict(EVENT,water_ml=-1)]},
                        {"observation":[dict(OBS,value=float("nan"))]}):
            with self.assertRaises(ValueError): self.seed(**invalid)
            self.assertEqual(self.export()["plant"],[])
    def test_daily_plan_measured_and_event(self):
        self.seed()
        p=self.plan()
        self.assertEqual(p["rack"]["status"],"compatible")
        self.assertIn("review-watering-against-stage-and-substrate",p["tasks"])
        self.assertEqual(p["last_events"]["water"],"2026-01-07")
        self.assertIsNone(p["last_events"]["liquid-fertilizer"])
        with self.read() as c: self.assertFalse(manage.care_plan(c,DATE)["automatic_watering_or_fertilizing"])
    def test_stale_estimated_and_future_data(self):
        self.seed(measurement=[dict(MEASUREMENT,basis="estimated"),dict(MEASUREMENT,record_id="M2",date="2026-02-01")])
        p=self.plan()
        self.assertIn("estimated-not-measured",p["rack"]["reasons"])
        self.assertEqual(p["rack"]["status"],"unknown")
        p=self.plan("2026-02-10")
        self.assertIn("stale-measurement",p["rack"]["reasons"])
        self.assertIn("inspect-current-substrate-roots-and-stage",p["tasks"])
        self.assertNotIn("review-watering-against-stage-and-substrate",p["tasks"])
    def test_conflict_and_stage_mismatch(self):
        self.seed(measurement=[dict(MEASUREMENT,measured=dict(MEASURED,ppfd=[250,280]))])
        self.assertEqual(self.plan()["rack"]["status"],"conflict")
        with closing(store.db_connect(self.db,True)) as c,c:
            store.plant_put(c,dict(PLANT,stage="acclimating"))
        p=self.plan()
        self.assertIn("profile-stage-mismatch-or-unknown",p["rack"]["reasons"])
        self.assertIn("no-intensified-cultivation",p["tasks"])
    def test_health_concern_even_when_stale(self):
        self.seed(check=[dict(CHECK,roots="concern")])
        for day in (DATE,"2026-01-09"):
            p=self.plan(day)
            self.assertIn("pause-intensified-cultivation",p["tasks"])
            self.assertNotIn("review-watering-against-stage-and-substrate",p["tasks"])
    def test_unknown_health_and_unassigned(self):
        self.seed(check=[dict(CHECK,roots="unknown")],placement=[dict(PLACEMENT,position_id=None)])
        p=self.plan()
        self.assertIn("unassigned",p["rack"]["reasons"])
        self.assertIn("complete-missing-observations",p["tasks"])
    def test_review_comparable_only(self):
        self.seed(observation=[OBS,dict(OBS,date="2026-01-09",value=13),
                  dict(OBS,date="2026-01-09",value=2,mature=False),
                  dict(OBS,date="2026-01-09",value=99,stage="hardening")],
                  check=[CHECK,dict(CHECK,record_id="C2",date="2026-01-09")])
        with self.read() as c:
            r=manage.review(c,"EX1","2026-01-09")
            self.assertAlmostEqual(r["delta_pct"],-100*5/18)
            self.assertEqual(len(r["points"]),2)
            self.assertTrue(r["current_health_confirmed"])
            self.assertFalse(r["causal_inference"])
            self.assertIsNone(manage.review(c,"EX1",DATE)["delta"])
    def test_ambiguous_baseline_or_final(self):
        self.seed(observation=[OBS,dict(OBS,value=19),dict(OBS,date="2026-01-09",value=13)])
        with self.read() as c:
            r=manage.review(c,"EX1","2026-01-09")
            self.assertEqual(r["comparison_status"],"ambiguous-baseline")
            self.assertIsNone(r["delta"])
    def test_export_roundtrip_and_html_escape(self):
        self.seed()
        exported=self.export()
        other=self.root/"new.sqlite3"
        store.init(other)
        manage.batch(other,exported,True)
        with closing(store.db_connect(other)) as c: self.assertEqual(manage.export_data(c),exported)
        with self.read() as c: h=manage.report_html(manage.care_plan(c,DATE))
        self.assertNotIn("<script>",h)
        self.assertIn("&lt;script&gt;",h)
        self.assertIn("私人本地记录",h)
        self.assertIn("复核浇水需要",h)
    def test_cli_export_refuses_overwrite(self):
        self.seed()
        cmd=[sys.executable,str(SCRIPTS/"hoya_manage.py"),"--db",str(self.db)]
        def run(*a): return subprocess.run(cmd+list(a),capture_output=True,text=True,encoding="utf-8",timeout=20)
        out=self.root/"records.json"
        self.assertEqual(run("export","--output",str(out)).returncode,0)
        old=out.read_bytes()
        self.assertEqual(json.loads(old),self.export())
        self.assertNotEqual(run("export","--output",str(out)).returncode,0)
        self.assertEqual(out.read_bytes(),old)
        report=self.root/"report.html"
        self.assertEqual(run("plan","--as-of",DATE,"--html-output",str(report)).returncode,0)
        self.assertIn("球兰日常管理报告",report.read_text(encoding="utf-8"))
        self.assertNotEqual(run("plan","--as-of",DATE,"--html-output",str(report)).returncode,0)

if __name__=="__main__":
    unittest.main()
