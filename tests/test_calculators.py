import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/hoya-care/scripts/hoya_calc.py"
spec = importlib.util.spec_from_file_location("hoya_calc", SCRIPT)
calc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(calc)

class Calculations(unittest.TestCase):
    def test_air_vpd(self):
        self.assertAlmostEqual(calc.vpd(25, 65)["air_vpd_kpa"], 1.1087, places=3)
    def test_leaf_vpd(self):
        self.assertAlmostEqual(calc.vpd(25, 65, 23)["leaf_vpd_kpa"], 0.751, places=2)
    def test_no_leaf(self):
        self.assertNotIn("leaf_vpd_kpa", calc.vpd(25, 65))
    def test_condensation(self):
        out = calc.vpd(25, 100, 20)
        self.assertLess(out["leaf_vpd_kpa"], 0)
        self.assertTrue(out["potential_condensation"])
    def test_inverse(self):
        out = calc.target_rh(25, 23, 0.8)
        self.assertTrue(out["feasible"])
        self.assertAlmostEqual(calc.vpd(25, out["required_rh_pct"], 23)["leaf_vpd_kpa"], .8)
    def test_infeasible(self):
        self.assertFalse(calc.target_rh(20, 30, 0)["feasible"])
        self.assertFalse(calc.target_rh(25, 25, 5)["feasible"])
    def test_light(self):
        out = calc.light(13, lux=11700)
        self.assertEqual(out["ppfd_umol_m2_s"], 180)
        self.assertAlmostEqual(out["dli_mol_m2_day"], 8.424)
        self.assertAlmostEqual(calc.light(12, ppfd=150)["dli_mol_m2_day"], 6.48)
    def test_liquid(self):
        out = calc.liquid([13,5,20], 4000, 2)
        self.assertEqual(out["fertilizer_g"], .5)
        self.assertEqual(out["n_ppm"], 32.5)
        self.assertEqual(out["total_n_mg"], 65)
        self.assertEqual(out["p2o5_ppm"], 12.5)
        self.assertAlmostEqual(out["p_ppm"], 5.45)
        self.assertAlmostEqual(out["k_ppm"], 41.5)
    def test_crf(self):
        out = calc.crf(300, .8, 13)
        self.assertAlmostEqual(out["granules_g"], .24)
        self.assertAlmostEqual(out["total_contained_n_mg"], 31.2)
    def test_invalid(self):
        for call in (lambda: calc.vpd(25, 101), lambda: calc.vpd(float("nan"), 50),
                     lambda: calc.light(25, ppfd=100), lambda: calc.light(12, lux=100, factor=0),
                     lambda: calc.light(12, ppfd=100,lux=100), lambda: calc.liquid([13,5,20],0,2),
                     lambda: calc.liquid([100,5,20],4000,2), lambda: calc.crf(-300,.8,13)):
            with self.subTest(call=call), self.assertRaises(ValueError):
                call()
    def test_cli(self):
        run = subprocess.run([sys.executable, str(SCRIPT), "vpd", "--air", "25", "--rh", "65"], capture_output=True,text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("air_vpd_kpa", run.stdout)
        run = subprocess.run([sys.executable, str(SCRIPT), "vpd", "--air", "25", "--rh", "101"], capture_output=True,text=True)
        self.assertNotEqual(run.returncode, 0)

if __name__ == "__main__":
    unittest.main()
