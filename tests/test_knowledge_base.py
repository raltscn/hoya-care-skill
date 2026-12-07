import json
import sys
import unittest
from datetime import date
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "hoya-care"
sys.path.insert(0, str(SKILL / "scripts"))
import hoya_kb as kb

class KnowledgeBase(unittest.TestCase):
    def test_records(self):
        species, aliases = kb.load()
        self.assertGreaterEqual(len(species), 50)
        for key, r in species.items():
            self.assertTrue((kb.DATA / "species" / (key + ".json")).exists())
            self.assertEqual(r["schema_version"], 1)
            self.assertTrue(r["scientific_name"].startswith("Hoya "))
            self.assertEqual(r["care_profiles"], [])
            sources = {s["id"]: s for s in r["sources"]}
            self.assertEqual(len(sources), len(r["sources"]))
            for s in sources.values():
                self.assertTrue(s["url"].startswith("https://"))
                self.assertIn(s["grade"], "ABCD")
                date.fromisoformat(s["checked_on"])
            for claim in r["claims"]:
                self.assertIn(claim["source_id"], sources)
                self.assertTrue(claim["value"])
        self.assertEqual(len({r["id"] for r in aliases}), len(aliases))
        for r in aliases:
            self.assertIn(r["status"], ("provisional", "unresolved"))
            self.assertTrue(r["required_evidence"])
            if r["status"] == "unresolved":
                self.assertEqual(r["candidate_species_ids"], [])

    def test_foliage_index(self):
        species, _ = kb.load()
        index = json.loads((kb.DATA / "foliage-index.json").read_text(encoding="utf-8"))
        self.assertEqual(index["status"], "editorial_research_queue")
        self.assertEqual(index["evidence_grade"], "D")
        ids = [key for g in index["groups"] for key in g["species_ids"]]
        self.assertEqual(len(ids), 50)
        self.assertEqual(len(set(ids)), 50)
        self.assertTrue(set(ids).issubset(species))
        for key in ids:
            r = species[key]
            fields = {c["field"] for c in r["claims"]}
            self.assertTrue({"native_range", "biome"}.issubset(fields))
            self.assertEqual(r["taxonomic_status"], "accepted")
            self.assertEqual(r["care_profiles"], [])
        self.assertNotIn("villosa", species)
        self.assertTrue(any(c["field"] == "synonym" and "Hoya villosa" in c["value"] for c in species["globulosa"]["claims"]))

    def test_lookup(self):
        self.assertEqual(kb.lookup(" Hoya  LACUNOSA ")["matches"][0]["record"]["id"], "lacunosa")
        self.assertEqual(kb.lookup("H. obovata")["matches"][0]["record"]["id"], "obovata")
        r = kb.lookup("淡味西瓜皮")["matches"][0]
        self.assertEqual(r["record"]["status"], "provisional")
        self.assertEqual(r["candidates"][0]["id"], "callistophylla")
        r = kb.lookup("高斑雀斑")["matches"][0]
        self.assertEqual(r["record"]["status"], "unresolved")
        self.assertEqual(r["candidates"], [])
        self.assertEqual(kb.lookup("not-a-hoya")["status"], "unknown")
        with self.assertRaises(ValueError):
            kb.lookup(" ")

if __name__ == "__main__":
    unittest.main()
