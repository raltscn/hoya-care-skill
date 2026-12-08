import http.client
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
import threading
import unittest
import sys
SCRIPTS=Path(__file__).resolve().parents[1]/"skills/hoya-care/scripts"
sys.path.insert(0,str(SCRIPTS))
import hoya_workbench as wb
import hoya_store as store
import hoya_manage as manage
from test_daily_management import data, PLANT, DATE

class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"private.sqlite3"
        store.init(self.db)
        manage.batch(self.db,data(),True)
        self.app=wb.App(self.db)
        self.srv=wb.server(self.app)
        self.thread=threading.Thread(target=self.srv.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.close_server)
    def close_server(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.thread.join(timeout=5)
    def request(self,path,body=None,headers=None,raw=None):
        c=http.client.HTTPConnection("127.0.0.1",self.srv.server_port,timeout=5)
        h={"Host":self.srv.host_header}
        if body is not None or raw is not None:
            h.update({"Origin":self.srv.origin,"X-Hoya-Token":self.app.token,"Content-Type":"application/json"})
        h.update(headers or {})
        try:
            if raw is not None: c.request("POST",path,body=raw,headers=h)
            elif body is not None: c.request("POST",path,body=json.dumps(body).encode("utf-8"),headers=h)
            else: c.request("GET",path,headers=h)
            r=c.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally: c.close()
    def api(self,op,obj):
        status,h,b=self.request("/api/"+op,obj)
        return status,json.loads(b)
    def test_static_and_csp(self):
        code,h,b=self.request("/")
        self.assertEqual(code,200)
        self.assertIn(self.app.token.encode(),b)
        self.assertNotIn(b"__SESSION_TOKEN__",b)
        self.assertIn("default-src 'none'",h["Content-Security-Policy"])
        self.assertEqual(h["Cache-Control"],"no-store")
        self.assertEqual(self.request("/app.js")[0],200)
        self.assertEqual(self.request("/style.css")[0],200)
        self.assertEqual(self.request("/../scripts/hoya_store.py")[0],404)
        self.assertEqual(self.request("/private.sqlite3")[0],404)
    def test_reject_host_origin_token(self):
        for h in ({"Host":"malicious.example"},{"Origin":"https://malicious.example"},{"X-Hoya-Token":"wrong"},{"Origin":"null"}):
            self.assertEqual(self.request("/api/snapshot",{"as_of":DATE},h)[0],403)
        self.assertEqual(self.request("/",headers={"Host":"malicious.example"})[0],403)
    def test_json_and_body_validation(self):
        self.assertEqual(self.request("/api/snapshot",{},{"Content-Type":"text/plain"})[0],400)
        self.assertEqual(self.request("/api/snapshot",raw=b'{"as_of":NaN}')[0],400)
        self.assertEqual(self.request("/api/snapshot",raw=b"x",headers={"Content-Length":str(wb.MAX_BODY+1)})[0],413)
    def test_snapshot_readonly(self):
        before=self.db.read_bytes()
        code,out=self.api("snapshot",{"as_of":DATE})
        self.assertEqual(code,200)
        self.assertFalse(out["write_enabled"])
        self.assertEqual(out["plants"],[PLANT])
        self.assertEqual(out["plan"]["plants"][0]["rack"]["status"],"compatible")
        self.assertEqual(self.db.read_bytes(),before)
    def test_preview_and_default_readonly(self):
        batch={"plant":[dict(PLANT,plant_id="P2")]}
        before=self.db.read_bytes()
        self.assertEqual(self.api("preview",{"batch":batch})[0],200)
        self.assertEqual(self.api("apply",{"batch":batch,"confirm":True})[0],400)
        self.assertEqual(self.db.read_bytes(),before)
    def test_explicit_write_and_replay(self):
        self.app.write=True
        batch={"plant":[dict(PLANT,plant_id="P2")]}
        self.assertEqual(self.api("apply",{"batch":batch})[0],400)
        code,out=self.api("apply",{"batch":batch,"confirm":True})
        self.assertEqual(code,200)
        self.assertEqual(out["counts"]["plant"]["inserted"],1)
        self.assertEqual(self.api("apply",{"batch":batch,"confirm":True})[1]["counts"]["plant"]["skipped"],1)
    def test_update_conflict_and_history(self):
        self.app.write=True
        new=dict(PLANT,display_name="new")
        self.assertEqual(self.api("update-plant",{"expected":PLANT,"plant":new,"confirm":True})[0],200)
        self.assertEqual(self.api("update-plant",{"expected":PLANT,"plant":new,"confirm":True})[0],400)
        code,out=self.api("history",{"as_of":DATE,"plant_id":"P1"})
        self.assertEqual(code,200)
        self.assertTrue(out["event"])
    def test_sensor_coverage(self):
        csv="timestamp,air_temp_c,rh_pct,ppfd_umol_m2_s\n2026-01-01T00:00:00Z,25,65,180\n2026-01-01T01:00:00Z,25,65,180\n"
        code,out=self.api("sensor",{"csv":csv,"start":"2026-01-01","end":"2026-01-02","offset":"+00:00","gap_seconds":3600})
        self.assertEqual(code,200)
        self.assertIsNone(out[0]["daily_dli_mol_m2"])
        self.assertAlmostEqual(out[0]["covered_light_integral_mol_m2"],.648)
        self.assertEqual(out[1]["summary"]["ppfd_umol_m2_s"]["coverage_pct"],0)
    def test_sensor_limits(self):
        code,_=self.api("sensor",{"csv":"","start":"2026-01-01","end":"2026-02-01","offset":"+00:00","gap_seconds":900})
        self.assertEqual(code,400)
    def test_no_implicit_migration_or_creation(self):
        missing=Path(self.tmp.name)/"absent.sqlite3"
        with self.assertRaises(ValueError): wb.App(missing)
        self.assertFalse(missing.exists())
        old=Path(self.tmp.name)/"old.sqlite3"
        store.init(old)
        with closing(store.db_connect(old,True)) as c,c:
            c.execute("DROP TABLE management_records")
            c.execute("DROP TABLE rack_positions")
            c.execute("PRAGMA user_version=1")
        with self.assertRaises(ValueError): wb.App(old)
        with closing(store.db_connect(old)) as c:self.assertEqual(store.schema_version(c),1)
    def test_fertilizer_uses_actual_events_and_plant(self):
        profile={"plant_id":"P1","date":DATE,"mode":"none","water_type":"unknown","basis":"test fixture","liquid":None,"crf":None}
        code,out=self.api("fertilizer",{"as_of":DATE,"profile":profile})
        self.assertEqual(code,200)
        self.assertEqual(out["mode"],"none")
        profile["plant_id"]="missing"
        self.assertEqual(self.api("fertilizer",{"as_of":DATE,"profile":profile})[0],400)

if __name__=="__main__":unittest.main()
