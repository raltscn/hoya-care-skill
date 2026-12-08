import json
from datetime import datetime,timedelta,timezone
from pathlib import Path
from contextlib import closing
import tempfile
import sys
import unittest

SCRIPTS=Path(__file__).resolve().parents[1]/"skills/hoya-care/scripts"
sys.path.insert(0,str(SCRIPTS))
import hoya_visual as visual
import hoya_sensor as sensor
import hoya_review as review
import hoya_manage as manage
import hoya_store as store
from test_daily_management import data, PLANT, OBS, CHECK, DATE

# Synthetic software fixtures; no real photos or cultivation results.
PHOTO={"photo_id":"PH1","plant_id":"P1","branch_id":"B1","date":"2026-01-01","file":"one.png",
       "rights":"user-owned","stage":"stable","cohort":"same mature sample","view":"front",
       "lighting":"fixed","camera_setup":"fixed","annotation_method":"manual","basis":"manual-annotation",
       "sample_count":1,"mature":True,"health":"normal",
       "annotations":{"leaf_length_px":120,"leaf_width_px":80,"silver_pixels":25,"leaf_pixels":100,"texture_score":2}}
LIQ={"product":"fixture","label_status":"verified","checked_date":DATE,"npk":[13,5,20],
     "dilution":4000,"liters":2,"frequency_basis":"fixture"}
CRF={"product":"fixture","label_status":"verified","checked_date":DATE,"substrate_ml":300,"rate":.8,"n":13,"release_label":"fixture"}
PROFILE={"plant_id":"P1","date":DATE,"mode":"liquid","water_type":"RO","basis":"fixture","liquid":LIQ,"crf":None}

class VisualTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"approved"
        self.root.mkdir()
        for name,suffix in (("one.png",b"fixture1"),("two.png",b"fixture2")):
            (self.root/name).write_bytes(b"\x89PNG\r\n\x1a\n"+suffix)
    def test_manual_annotations(self):
        out=visual.summarize(PHOTO,self.root)
        self.assertEqual(out["metrics"]["projected_leaf_length_width_ratio"],1.5)
        self.assertEqual(out["metrics"]["annotated_silver_pct"],25)
        self.assertNotIn("file",out)
        self.assertNotIn(str(self.root),json.dumps(out))
    def test_comparison(self):
        a=visual.summarize(PHOTO,self.root)
        b=visual.summarize(dict(PHOTO,photo_id="PH2",file="two.png",date="2026-01-02",
                                annotations=dict(PHOTO["annotations"],silver_pixels=40)),self.root)
        out=visual.compare(a,b)
        self.assertTrue(out["comparable_metadata"])
        self.assertEqual(out["changes"]["annotated_silver_pct"]["difference"],15)
        self.assertFalse(out["causal_inference"])
        self.assertFalse(visual.compare(a,a)["comparable_metadata"])
        b["metadata"]["lighting"]="changed"
        self.assertIn("different-lighting",visual.compare(a,b)["reasons"])
    def test_estimates_separate_from_pixels(self):
        with self.assertRaises(ValueError): visual.summarize(dict(PHOTO,basis="visual-estimate"),self.root)
        out=visual.summarize(dict(PHOTO,basis="visual-estimate",annotations={"estimated_silver_pct":35}),self.root)
        self.assertEqual(out["metrics"],{"estimated_silver_pct":35})
    def test_invalid_annotations(self):
        for ann in ({"leaf_width_px":0,"leaf_length_px":10},{"silver_pixels":101,"leaf_pixels":100},
                    {"texture_score":4},{"leaf_thickness_mm":2},{"silver_pixels":1.5,"leaf_pixels":10}):
            with self.assertRaises(ValueError): visual.summarize(dict(PHOTO,annotations=ann),self.root)
    def test_privacy_and_path(self):
        (self.root.parent/"outside.png").write_bytes(b"\x89PNG\r\n\x1a\nfixture")
        for patch in ({"file":"../outside.png"},{"file":str(self.root/"one.png")},{"rights":"unknown"},{"sha256":"wrong"}):
            with self.assertRaises(ValueError): visual.summarize(dict(PHOTO,**patch),self.root)

class SensorTests(unittest.TestCase):
    def samples(self):
        start=datetime(2026,1,1,tzinfo=timezone.utc)
        return [(start+timedelta(hours=i),{"air_temp_c":25,"rh_pct":65,"ppfd_umol_m2_s":180,"leaf_temp_c":23}) for i in range(25)]
    def test_complete_dli(self):
        out=sensor.summarize(self.samples(),"2026-01-01","+00:00",3600)
        self.assertTrue(out["dli_complete_coverage"])
        self.assertAlmostEqual(out["daily_dli_mol_m2"],15.552)
        self.assertAlmostEqual(out["summary"]["air_vpd_kpa"]["covered_time_mean"],1.1087,places=3)
        self.assertAlmostEqual(out["summary"]["leaf_vpd_kpa"]["covered_time_mean"],.75,places=2)
    def test_gaps_and_missing(self):
        rows=self.samples()
        rows[5][1]["ppfd_umol_m2_s"]=None
        out=sensor.summarize(rows,"2026-01-01","+00:00",3600)
        self.assertIsNone(out["daily_dli_mol_m2"])
        self.assertAlmostEqual(out["summary"]["ppfd_umol_m2_s"]["coverage_pct"],100*22/24)
        self.assertEqual(sensor.summarize(rows,"2026-01-01","+00:00",1800)["covered_light_integral_mol_m2"],0)
    def test_offset_clipping(self):
        out=sensor.summarize(self.samples(),"2026-01-01","+08:00",3600)
        self.assertAlmostEqual(out["summary"]["ppfd_umol_m2_s"]["coverage_pct"],100*16/24)
    def test_csv_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sensor.csv"
            head="timestamp,air_temp_c,rh_pct,ppfd_umol_m2_s,leaf_temp_c\n"
            p.write_text(head+"2026-01-01T00:00:00+08:00,25,65,0,\n",encoding="utf-8")
            self.assertIsNone(sensor.read_csv(p)[0][1]["leaf_temp_c"])
            for bad in ("2026-01-01T00:00:00,25,65,0,\n","2026-01-01T00:00:00Z,25,101,0,\n",
                        "2026-01-01T00:00:00Z,25,65,nan,\n",
                        "2026-01-01T00:00:00Z,25,65,0,\n2026-01-01T08:00:00+08:00,25,65,0,\n"):
                p.write_text(head+bad,encoding="utf-8")
                with self.assertRaises(ValueError): sensor.read_csv(p)
    def test_missing_leaf_temp(self):
        rows=self.samples()
        for _,v in rows: v["leaf_temp_c"]=None
        out=sensor.summarize(rows,"2026-01-01","+00:00",3600)
        self.assertIsNone(out["summary"]["leaf_vpd_kpa"]["covered_time_mean"])

class ReviewTests(unittest.TestCase):
    def test_liquid_and_actual_events(self):
        out=review.fertilizer(PROFILE,[{"plant_id":"P1","event":"liquid-fertilizer","date":DATE,"water_ml":20,"n_ppm":32.5}])
        self.assertEqual(out["liquid_calculation"]["n_ppm"],32.5)
        self.assertAlmostEqual(out["actual_events"][0]["applied_solution_n_mg"],.65)
    def test_combined_and_modes(self):
        with self.assertRaises(ValueError): review.fertilizer(dict(PROFILE,crf=CRF))
        with self.assertRaises(ValueError):
            review.fertilizer(dict(PROFILE,mode="combined",liquid=dict(LIQ,single_use_dilution=4000),crf=dict(CRF,single_use_rate=1.5)))
        out=review.fertilizer(dict(PROFILE,mode="combined",liquid=dict(LIQ,single_use_dilution=2000),crf=dict(CRF,single_use_rate=1.5)))
        self.assertAlmostEqual(out["crf_calculation"]["granules_g"],.24)
    def test_group_descriptive(self):
        row={"plant_id":"P1","before":18,"after":13,"before_date":"2026-01-01","after_date":"2026-01-08",
             "mature":True,"stage":"stable","method":"ruler","sample_count":3}
        obj={"metric":"internode_mm","unit":"mm","method":"ruler","stage":"stable","sample_count":3,
             "groups":[{"name":"control","plants":[row]},{"name":"trial","plants":[dict(row,plant_id="P2",after=10)]}]}
        out=review.group_stats(obj)
        self.assertEqual(out["groups"][0]["mean_change"],-5)
        self.assertIsNone(out["groups"][0]["sd_change"])
        self.assertFalse(out["causal_inference"])
        obj["groups"][1]["plants"]=[row]
        with self.assertRaises(ValueError): review.group_stats(obj)
    def test_dashboard_and_adjustment_gate(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"test.sqlite3"
            store.init(db)
            manage.batch(db,data(observation=[OBS,dict(OBS,date="2026-01-09",value=13)],
                                 check=[CHECK,dict(CHECK,record_id="C2",date="2026-01-09")]),True)
            with closing(store.db_connect(db)) as c:
                out=review.adjustment(c,"EX1","2026-01-09")
                self.assertFalse(out["automatic_parameter_change"])
                self.assertEqual(out["blockers"],[])
                self.assertIn("health-not-confirmed",review.adjustment(c,"EX1","2026-01-10")["blockers"])
                html=review.dashboard(c,"2026-01-09")
                self.assertIn("收藏总览",html)
                self.assertIn("实验档案",html)
                self.assertNotIn("<script>",html)

if __name__=="__main__": unittest.main()
