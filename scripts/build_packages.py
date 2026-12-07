"""Build reproducible, offline ZIPs and a readable single-file fallback."""
from pathlib import Path
import argparse
import hashlib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/hoya-care"
VERSION = "1.3.0"

def sources(skill=SKILL):
    return sorted((p for p in skill.rglob("*") if p.is_file() and not p.is_symlink()
                  and "__pycache__" not in p.parts and (p.suffix in {".md", ".py", ".csv", ".json", ".yaml"} or p.name == "LICENSE")), key=lambda p: p.relative_to(skill).as_posix())

def build(output, skill=SKILL):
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
        if p.suffix == ".py":
            continue
        parts.append("## Source: " + p.relative_to(skill).as_posix() + "\n\n" + p.read_text(encoding="utf-8").rstrip())
    (output / f"hoya-care-single-v{VERSION}.md").write_bytes(("\n\n".join(parts) + "\n").encode("utf-8"))
    products = sorted(output.glob(f"hoya-care-*-v{VERSION}.*"))
    (output / "SHA256SUMS").write_text("".join(hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name+"\n" for p in products), encoding="ascii", newline="\n")
    return products

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/"build/v1.3.0")
    args = parser.parse_args()
    for product in build(args.output):
        print(product)
