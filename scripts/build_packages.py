"""Build reproducible, offline ZIPs and a readable single-file fallback."""
from pathlib import Path
import argparse
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/hoya-care"
VERSION = "1.7.0"

PACKAGE_FILES = (
    "LICENSE",
    "SKILL.md",
    "agents/openai.yaml",
    "assets/atlas-input.json",
    "assets/care-card-template.md",
    "assets/collection-records.json",
    "assets/experiment-log.csv",
    "assets/experiment-log.md",
    "assets/fertilizer-profile.json",
    "assets/group-comparison.json",
    "assets/management-input.json",
    "assets/photo-annotation.json",
    "assets/plant-label-template.md",
    "assets/rack-input.json",
    "assets/sensor-input.csv",
    "assets/workbench-pro.js",
    "assets/workbench.css",
    "assets/workbench.html",
    "assets/workbench.js",
    "references/adaptive-review.md",
    "references/basic-care.md",
    "references/calculators.md",
    "references/codex-workflow.md",
    "references/collection-data.md",
    "references/coloration.md",
    "references/compact-growth.md",
    "references/daily-management.md",
    "references/growth-stages.md",
    "references/html-atlas.md",
    "references/leaf-morphology.md",
    "references/leaf-texture.md",
    "references/lighting.md",
    "references/multi-goal.md",
    "references/nutricote-fertilizer.md",
    "references/peters-fertilizer.md",
    "references/precision-cultivation.md",
    "references/presentation.md",
    "references/rack-matching.md",
    "references/research-standards.md",
    "references/sensor-data.md",
    "references/silver-splash.md",
    "references/substrate-watering.md",
    "references/taxonomy.md",
    "references/temperature-humidity.md",
    "references/troubleshooting.md",
    "references/variegation.md",
    "references/visual-diagnosis.md",
    "references/vpd-management.md",
    "references/workbench-pro.md",
    "references/workbench.md",
    "scripts/hoya_archive.py",
    "scripts/hoya_atlas.py",
    "scripts/hoya_calc.py",
    "scripts/hoya_manage.py",
    "scripts/hoya_rack.py",
    "scripts/hoya_review.py",
    "scripts/hoya_sensor.py",
    "scripts/hoya_store.py",
    "scripts/hoya_visual.py",
    "scripts/hoya_workbench.py",
    "scripts/start-workbench.ps1",
)

def sources(skill=SKILL):
    # Explicit allowlist: never recursively include user archives, logs or arbitrary JSON.
    skill=Path(skill).resolve()
    result=[]
    for rel in PACKAGE_FILES:
        p=skill/rel
        if not p.is_file() or any(x.is_symlink() for x in [p,*p.parents] if x!=skill and x.is_relative_to(skill)):
            raise ValueError(f"missing or symlinked packaged file: {rel}")
        result.append(p)
    return result

def build(output, skill=SKILL):
    # Use the same canonical root as sources(), including Windows short-path aliases.
    skill = Path(skill).resolve()
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    files = sources(skill)
    for name, prefix in (("standard", "hoya-care/"),):
        dest = output / f"hoya-care-{name}-v{VERSION}.zip"
        with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_STORED) as z:
            for p in files:
                info = zipfile.ZipInfo(prefix + p.relative_to(skill).as_posix(), (1980,1,1,0,0,0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, p.read_bytes())
    parts = ["# Hoya Care Skill — portable reference v" + VERSION,
             "Use these instructions as one document. Relative file references below identify included sections; "
             "on platforms without scripts use formulas in references/calculators.md. "
             "Do not claim network, code or image access unless actually available."]
    for p in sorted(files, key=lambda p: (p.name != "SKILL.md", p.relative_to(skill).as_posix())):
        if p.suffix in {".py", ".js", ".css", ".html", ".ps1"}:
            continue
        parts.append("## Source: " + p.relative_to(skill).as_posix() + "\n\n" + p.read_text(encoding="utf-8").rstrip())
    (output / f"hoya-care-single-v{VERSION}.md").write_bytes(("\n\n".join(parts) + "\n").encode("utf-8"))
    products = sorted([output / f"hoya-care-standard-v{VERSION}.zip", output / f"hoya-care-single-v{VERSION}.md"])
    (output / "SHA256SUMS").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in products), encoding="ascii", newline="\n")
    return products

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"build/v1.7.0")
    args = parser.parse_args()
    for product in build(args.output):
        print(product)
