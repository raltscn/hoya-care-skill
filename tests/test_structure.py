import importlib.util
import re
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/hoya-care"
spec = importlib.util.spec_from_file_location("build_packages", ROOT/"scripts/build_packages.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)

class Structure(unittest.TestCase):
    def test_metadata_and_unique_example(self):
        s = (SKILL/"SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(s, r"(?m)^name: hoya-care$")
        self.assertRegex(s, r'(?m)^  version: "1\.7\.0"$')
        self.assertRegex(s, r"(?m)^description: .+")
        self.assertTrue((SKILL/"LICENSE").is_file())
        self.assertIn("$hoya-care", (SKILL/"agents/openai.yaml").read_text(encoding="utf-8"))
        self.assertEqual([p.name for p in (ROOT/"examples").glob("*.md")], ["hoya-lacunosa-violet.md"])
    def test_relative_links(self):
        files = [ROOT/"README.md", ROOT/"README_EN.md", ROOT/"CHANGELOG.md"]
        files += list((ROOT/"docs").glob("*.md")) + list(SKILL.rglob("*.md")) + list((ROOT/"examples").glob("*.md"))
        for p in files:
            for link in re.findall(r"\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
                if link.startswith(("https://","http://","#","mailto:")):
                    continue
                target = p.parent / link.split("#",1)[0]
                self.assertTrue(target.exists(), f"{p}: {link}")
    def test_modules(self):
        for name in ("vpd-management","leaf-texture","leaf-morphology","compact-growth","coloration","silver-splash","variegation","multi-goal","growth-stages","calculators","codex-workflow","collection-data","rack-matching","html-atlas","daily-management","visual-diagnosis","sensor-data","adaptive-review","workbench","workbench-pro"):
            self.assertTrue((SKILL/"references"/(name+".md")).is_file())
        self.assertTrue((SKILL/"assets/experiment-log.csv").is_file())
    def test_package_excludes_unlisted_private_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            clone=Path(tmp)/"skill"
            shutil.copytree(SKILL,clone)
            (clone/"assets"/"personal-records.json").write_text('{"secret":"test"}',encoding="utf-8")
            out=Path(tmp)/"out"
            build.build(out,clone)
            with zipfile.ZipFile(out/"hoya-care-standard-v1.7.0.zip") as z:
                self.assertNotIn("hoya-care/assets/personal-records.json",z.namelist())
                self.assertIn("hoya-care/scripts/hoya_manage.py",z.namelist())
                for rel in ("scripts/hoya_workbench.py","assets/workbench.html","assets/workbench.js","assets/workbench.css","assets/workbench-pro.js","scripts/hoya_archive.py","scripts/start-workbench.ps1"):
                    self.assertIn("hoya-care/"+rel,z.namelist())
            self.assertNotIn("personal-records.json",(out/"hoya-care-single-v1.7.0.md").read_text(encoding="utf-8"))
    def test_packages(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            a,b = Path(a),Path(b)
            build.build(a)
            build.build(b)
            for name,prefix in (("standard","hoya-care/"),):
                f = f"hoya-care-{name}-v1.7.0.zip"
                self.assertEqual((a/f).read_bytes(),(b/f).read_bytes())
                with zipfile.ZipFile(a/f) as z:
                    self.assertIsNone(z.testzip())
                    expected = {prefix+p.relative_to(SKILL).as_posix():p.read_bytes() for p in build.sources()}
                    self.assertEqual(set(z.namelist()),set(expected))
                    for name,data in expected.items():
                        self.assertEqual(z.read(name),data)
            single = "hoya-care-single-v1.7.0.md"
            self.assertEqual((a/single).read_bytes(),(b/single).read_bytes())
            self.assertIn("Source: references/vpd-management.md",(a/single).read_text(encoding="utf-8"))
            self.assertIn("Source: references/peters-fertilizer.md",(a/single).read_text(encoding="utf-8"))
            self.assertEqual((a/"SHA256SUMS").read_bytes(),(b/"SHA256SUMS").read_bytes())

if __name__ == "__main__":
    unittest.main()
