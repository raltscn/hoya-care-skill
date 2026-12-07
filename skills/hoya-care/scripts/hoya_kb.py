"""Read-only exact lookup of bundled public taxonomy and provisional trade names."""
import argparse
import json
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"

def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())

def load(data=DATA):
    species = {}
    for path in sorted((data / "species").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record["id"] in species:
            raise ValueError("duplicate species id")
        species[record["id"]] = record
    aliases = json.loads((data / "trade-names" / "aliases.json").read_text(encoding="utf-8"))["records"]
    for record in aliases:
        if any(key not in species for key in record["candidate_species_ids"]):
            raise ValueError("unknown candidate id")
    return species, aliases

def lookup(query, data=DATA):
    key = normalize(query)
    if not key:
        raise ValueError("empty query")
    species, aliases = load(data)
    matches = []
    for record in species.values():
        name = record["scientific_name"]
        names = [record["id"], name, name + " " + record["author"], "H. " + name.split(" ", 1)[1]]
        if key in map(normalize, names):
            matches.append({"kind": "species", "record": record})
    for record in aliases:
        if key in map(normalize, record["names"]):
            matches.append({"kind": "trade_name", "record": record,
                            "candidates": [species[k] for k in record["candidate_species_ids"]]})
    return {"query": query, "status": "unknown" if not matches else "ambiguous" if len(matches)>1 else "matched",
            "matches": matches, "warning": "Cached source facts only. Recheck dates and do not infer specimen identity or optimum care."}

def profile(query, data=DATA):
    result = lookup(query, data)
    ids = set()
    for match in result["matches"]:
        if match["kind"] == "species":
            ids.add(match["record"]["id"])
        else:
            ids.update(r["id"] for r in match["candidates"])
    profiles = []
    for key in sorted(ids):
        # IDs only from bundled species data, never interpolate arbitrary query.
        if not key.isascii() or not key.replace("-", "").isalnum():
            raise ValueError("invalid species id")
        path = data / "care-profiles" / (key + ".json")
        if path.is_file():
            profiles.append(json.loads(path.read_text(encoding="utf-8")))
    result["care_trial_profiles"] = profiles
    result["warning"] += " D-grade trial settings; trade-name candidates are not identification."
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    find = sub.add_parser("lookup")
    find.add_argument("query")
    care = sub.add_parser("profile")
    care.add_argument("query")
    args = parser.parse_args()
    if args.command == "lookup":
        out = lookup(args.query)
    elif args.command == "profile":
        out = profile(args.query)
    else:
        species, aliases = load()
        out = {"species": [r["scientific_name"] for r in species.values()], "trade_names": aliases}
    print(json.dumps(out, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
