import base64
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
import sys
SCRIPTS=Path(__file__).resolve().parents[1]/"skills/hoya-care/scripts"
sys.path.insert(0,str(SCRIPTS))
import hoya_archive as ar
import hoya_workbench as wb
import hoya_store as store
import hoya_manage as manage
from test_daily_management import data, DATE

# Synthetic signature fixtures only. Real PNG decode/interaction tested by browser_workbench.py.
RAW=b"\x89PNG\r\n\x1a\nsynthetic-test-fixture"
SHA=hashlib.sha256(RAW).hexdigest()
MARKS={"leaf":[[[50,50],[150,50],[150,150],[50,150]]],"silver":[],"silver_zero":True,"length":None,"width":None}
PHOTO={"plant_id":"P1","photo_id":"PH1","expected_rev":0,"day":DATE,"cohort":"test fixture","rights":"user-owned",
       "mime":"image/png","sha":SHA,"marks":MARKS,"image_base64":base64.b64encode(RAW).decode("ascii"),"confirm":True}
CSV="timestamp,air_temp_c,rh_pct,ppfd_umol_m2_s\n2026-01-08T00:00:00Z,25,65,180\n2026-01-08T01:00:00Z,25,65,180\n"
SENSOR={"csv":CSV,"start":"2026-01-08","end":"2026-01-09","offset":"+00:00","gap_seconds":3600,"position_id":"R1","confirm":True}

class ProTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.db=self.root/"collection.sqlite3"
        self.archive_dir=self.root/"archive"
        self.archive_dir.mkdir()
        store.init(self.db)
        manage.batch(self.db,data(),True)
        self.app=wb.App(self.db,True,self.archive_dir)
        self.archive=self.app.archive
    def test_readonly_no_creation(self):
        a=wb.App(self.db,False,self.archive_dir)
        self.assertEqual(a.dispatch("archive-list",{"plant_id":"P1"}),[])
        self.assertFalse(self.archive.path.exists())
        with self.assertRaises(ValueError): a.dispatch("archive-save-photo",PHOTO)
        self.assertFalse(self.archive.path.exists())
    def test_no_confirmation_or_missing_plant(self):
        for bad in (dict(PHOTO,confirm=False),dict(PHOTO,plant_id="missing")):
            with self.assertRaises(ValueError): self.app.dispatch("archive-save-photo",bad)
        self.assertFalse(self.archive.path.exists())
    def test_revision_and_reopen(self):
        before=self.db.read_bytes()
        saved=self.app.dispatch("archive-save-photo",PHOTO)
        self.assertEqual(saved["rev"],1)
        new={k:v for k,v in PHOTO.items() if k not in ("mime","image_base64")}
        new.update(expected_rev=1,marks=dict(MARKS,silver_zero=False))
        self.assertEqual(self.app.dispatch("archive-save-photo",new)["rev"],2)
        reopened=wb.App(self.db,False,self.archive_dir)
        self.assertEqual(reopened.dispatch("archive-list",{"plant_id":"P1"})[0]["rev"],2)
        old=reopened.dispatch("archive-load",{"photo_id":"PH1","rev":1})
        self.assertTrue(old["marks"]["silver_zero"])
        self.assertEqual(old["image_base64"],PHOTO["image_base64"])
        latest=reopened.dispatch("archive-load",{"photo_id":"PH1"})
        self.assertFalse(latest["marks"]["silver_zero"])
        self.assertEqual(latest["revisions"],[2,1])
        self.assertEqual(before,self.db.read_bytes())
        with self.archive.connect() as c:
            self.assertEqual(c.execute("SELECT count(*) FROM images").fetchone()[0],1)
    def test_conflicting_edit(self):
        self.app.dispatch("archive-save-photo",PHOTO)
        for patch in ({"expected_rev":0},{"expected_rev":1,"day":"2026-01-09"},{"expected_rev":1,"cohort":"changed"}):
            with self.assertRaises(ValueError): self.app.dispatch("archive-save-photo",dict(PHOTO,**patch))
        self.assertEqual(self.archive.load_photo("PH1")["rev"],1)
    def test_invalid_image_and_marks(self):
        for patch in ({"sha":"0"*64},{"image_base64":"!!"},{"mime":"image/svg+xml"},{"marks":dict(MARKS,leaf=[[[500,0],[1,2],[3,4]]])},{"marks":dict(MARKS,leaf=[])},{"marks":dict(MARKS,silver=[[[1,2],[3,4],[5,6]]])}):
            with self.assertRaises(ValueError): self.app.dispatch("archive-save-photo",dict(PHOTO,**patch))
        self.assertFalse(self.archive.path.exists())
    def test_archive_location_and_collection_binding(self):
        self.app.dispatch("archive-save-photo",PHOTO)
        other=self.root/"other.sqlite3"
        store.init(other)
        with self.assertRaises(ValueError): wb.App(other,False,self.archive_dir)
        git=self.root/"repo"
        git.mkdir()
        (git/".git").mkdir()
        sub=git/"private"
        sub.mkdir()
        with self.assertRaises(ValueError): wb.App(self.db,False,sub)
    def test_unknown_file_unchanged(self):
        with closing(sqlite3.connect(self.archive.path)) as c,c:
            c.execute("CREATE TABLE unrelated(x)")
        before=self.archive.path.read_bytes()
        with self.assertRaises(ValueError): wb.App(self.db,False,self.archive_dir)
        self.assertEqual(before,self.archive.path.read_bytes())
    def test_sensor_replay_and_conflict(self):
        out=self.app.dispatch("archive-save-sensor",SENSOR)
        self.assertEqual(out["inserted"],2)
        self.assertEqual(self.app.dispatch("archive-save-sensor",SENSOR)["skipped"],2)
        history=self.app.dispatch("archive-sensor-history",{k:SENSOR[k] for k in ("position_id","start","end","offset")})
        self.assertEqual(len(history),2)
        self.assertIsNone(history[0]["summary"]["daily_dli_mol_m2"])
        self.assertAlmostEqual(history[0]["summary"]["covered_light_integral_mol_m2"],.648)
        with self.assertRaises(ValueError): self.app.dispatch("archive-save-sensor",dict(SENSOR,csv=CSV.replace("180","200")))
        self.assertEqual(self.app.dispatch("archive-sensor-history",{k:SENSOR[k] for k in ("position_id","start","end","offset")}),history)
    def test_sensor_history_limits_and_position(self):
        for patch in ({"position_id":"missing"},{"end":"2028-01-01"},{"offset":"UTC"}):
            req={k:SENSOR[k] for k in ("position_id","start","end","offset")}
            req.update(patch)
            with self.assertRaises(ValueError): self.app.dispatch("archive-sensor-history",req)
        self.assertFalse(self.archive.path.exists())

if __name__=="__main__": unittest.main()
