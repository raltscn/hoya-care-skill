"""Static contract checks; botanical identity and agent output require manual review."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/hoya-care"

class CultivarNaming(unittest.TestCase):
    def test_label_examples(self):
        template = (SKILL / "assets/plant-label-template.md").read_text(encoding="utf-8")
        for example in ("*H. lacunosa* 'Violet'", "*H. lacunosa* 'Asami' (OV)", "*H. lacunosa* 'Asami' (IV)"):
            self.assertIn(example, template)
        self.assertIn("不得仅因中文含义填入 'Pizza'", template)
        self.assertIn("番茄球兰不得因旧映射误归裂瓣", template)

    def test_provisional_trade_name_is_not_verified_identity(self):
        p = json.loads((SKILL / "assets/collection-records.json").read_text(encoding="utf-8"))["plant"]
        self.assertEqual(p["scientific_name"], "Hoya lacunosa 'Violet'")
        self.assertEqual(p["identity_status"], "provisional")
        self.assertIn("暂用流通名", p["notes"])
        self.assertIn("未核实", p["notes"])

    def test_violet_public_example(self):
        example = (ROOT / "examples/hoya-lacunosa-violet.md").read_text(encoding="utf-8")
        self.assertIn("*H. lacunosa* 'Violet'", example)
        self.assertNotIn("*H. lacunosa* (Violet)", example)
        self.assertIn("正式栽培品种命名地位仍未核实", example)

    def test_no_automatic_legacy_reinterpretation(self):
        taxonomy = (SKILL / "references/taxonomy.md").read_text(encoding="utf-8")
        store = (SKILL / "references/collection-data.md").read_text(encoding="utf-8")
        self.assertIn("不能全局替换", taxonomy)
        self.assertIn("Schema 2 不迁移", store)
        self.assertIn("旧括号不自动改写", store)

if __name__ == "__main__":
    unittest.main()
