import json
import math
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "hoya-care"
sys.path.insert(0, str(SKILL / "scripts"))
import hoya_kb as kb

class CareProfiles(unittest.TestCase):
    def test_coverage_and_calculations(self):
        species, _ = kb.load()
        paths = sorted((kb.DATA / "care-profiles").glob("*.json"))
        self.assertEqual(len(paths), 50)
        self.assertEqual({p.stem for p in paths}, set(species))
        for path in paths:
            r = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(r["species_id"], path.stem)
            self.assertEqual(r["status"], "trial_profile")
            source_ids = {s["id"] for s in r["sources"]}
            self.assertTrue(set(r["trait"]["source_ids"]).issubset(source_ids))
            if r["trait"]["status"] == "unverified_research_target":
                self.assertEqual(r["trait"]["evidence_grade"], "D")
                self.assertEqual(r["trait"]["source_ids"], [])
            for key in ("ordinary", "premium"):
                x = r[key]
                self.assertEqual(x["grade"], "D")
                self.assertEqual(x["status"], "trial_start")
                self.assertIsNone(x["leaf_vpd_kpa"])
                self.assertAlmostEqual(x["dli_mol_m2_day"], x["ppfd_umol_m2_s"]*x["hours"]*.0036, delta=.006)
                self.assertEqual(x["white_led_lux_approx"], x["ppfd_umol_m2_s"]*65)
                self.assertLessEqual(x["winter_min_recommended_c"], x["night_c"])
                for period in ("day", "night"):
                    t,h = x[period+"_c"],x[period+"_rh_pct"]
                    self.assertLessEqual(x["rh_min_recommended_pct"], h)
                    self.assertLessEqual(h,100)
                    v = .6108*math.exp(17.27*t/(t+237.3))*(1-h/100)
                    self.assertAlmostEqual(x[period+"_air_vpd_kpa"],v,delta=.006)
            self.assertEqual(sum(r["root_zone"]["substrate_volume_pct"].values()), 100)
            f = r["fertilizer"]
            self.assertEqual(f["grade"], "D")
            for key in ("ordinary_liquid","premium_liquid","combined_liquid","alternative_hard_water"):
                x = f[key]
                self.assertIn(x["source_id"],source_ids)
                self.assertAlmostEqual(x["g_per_l"],1000/x["dilution"],delta=.0006)
                self.assertAlmostEqual(x["nitrogen_ppm"],10000*x["npk_oxide"][0]/x["dilution"],delta=.06)
            self.assertLessEqual(f["combined_liquid"]["nitrogen_ppm"],f["premium_liquid"]["nitrogen_ppm"])
            c = f["controlled_release"]
            self.assertEqual(c["duration_status"],"check_actual_regional_label")
            if c["single_g_per_l_substrate"] is not None:
                self.assertLessEqual(max(c["combined_g_per_l_substrate"]),min(c["single_g_per_l_substrate"]))
                for key in ("single","combined"):
                    self.assertEqual(c["example_300ml_"+key+"_g"],[round(x*.3,3) for x in c[key+"_g_per_l_substrate"]])
            self.assertTrue(r["goal_plan"]["rollback"])
            self.assertTrue(r["stages"]["cutting"])
    def test_query(self):
        self.assertEqual(kb.profile("Hoya obovata")["care_trial_profiles"][0]["species_id"], "obovata")
        self.assertEqual(kb.profile("淡味西瓜皮")["matches"][0]["record"]["status"], "provisional")
        self.assertEqual(kb.profile("高斑雀斑")["care_trial_profiles"], [])
        self.assertEqual(kb.profile("unknown")["care_trial_profiles"], [])

if __name__ == "__main__":
    unittest.main()
