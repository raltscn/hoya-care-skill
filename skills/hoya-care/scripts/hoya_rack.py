"""Compare measured rack ranges against explicit cultivation limits; no device control."""
import argparse
import json
import math
from pathlib import Path
from hoya_calc import es

REQUIRED=("day_temp_c","night_temp_c","day_rh_pct","night_rh_pct","ppfd","hours")
OPTIONAL=("dli","day_air_vpd_kpa","night_air_vpd_kpa")
BOUNDS={"day_temp_c":(-20,60),"night_temp_c":(-20,60),"day_rh_pct":(0,100),
        "night_rh_pct":(0,100),"ppfd":(0,10000),"hours":(0,24),"dli":(0,864),
        "day_air_vpd_kpa":(0,30),"night_air_vpd_kpa":(0,30)}

def interval(value,key):
    if value is None:
        return None
    if not isinstance(value,list) or len(value)!=2 or not all(type(x) in (int,float) and math.isfinite(x) for x in value):
        raise ValueError(f"{key}: expected [min,max] or null")
    lo,hi=BOUNDS[key]
    if not lo<=value[0]<=value[1]<=hi:
        raise ValueError(f"{key}: invalid range")
    return value

def ranges(obj):
    if not isinstance(obj,dict) or set(obj)-set(BOUNDS):
        raise ValueError("invalid range keys")
    return {k:interval(obj.get(k),k) for k in BOUNDS}

def envelope(r):
    out={}
    if r["ppfd"] and r["hours"]:
        out["dli"]=[r["ppfd"][0]*r["hours"][0]*.0036,r["ppfd"][1]*r["hours"][1]*.0036]
    for period in ("day","night"):
        t,h=r[period+"_temp_c"],r[period+"_rh_pct"]
        if t and h:
            out[period+"_air_vpd_kpa"]=[es(t[0])*(1-h[1]/100),es(t[1])*(1-h[0]/100)]
    return out

def classify(limits, measured):
    fields={}
    derived=envelope(measured)
    for key in REQUIRED+tuple(k for k in OPTIONAL if limits[k] is not None):
        a,b=limits[key],measured[key] if measured[key] is not None else derived.get(key)
        if a is None or b is None:
            status="unknown"
        elif b[1]<a[0] or b[0]>a[1]:
            status="conflict"
        elif a[0]<=b[0] and b[1]<=a[1]:
            status="compatible"
        else:
            status="partial"
        fields[key]={"status":status,"limits":a,"observed":b,"basis":"range-envelope" if measured[key] is None and key in derived else "input"}
    flags={x["status"] for x in fields.values()}
    status=next(s for s in ("conflict","unknown","partial","compatible") if s in flags)
    return {"status":status,"fields":fields,"derived_envelopes":derived}

def match(data):
    if not isinstance(data,dict):
        raise ValueError("object required")
    for group,key in (("plants","limits"),("positions","measured")):
        items=data.get(group)
        if not isinstance(items,list) or not items:
            raise ValueError(f"{group} required")
        ids=set()
        for item in items:
            if not isinstance(item,dict) or not isinstance(item.get("id"),str) or not item["id"].strip() or item["id"] in ids:
                raise ValueError(f"invalid or duplicate {group} id")
            ids.add(item["id"])
            ranges(item.get(key))
    return [{"plant_id":p["id"],"position_id":r["id"],**classify(ranges(p["limits"]),ranges(r["measured"]))}
            for p in data["plants"] for r in data["positions"]]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True)
    a=p.parse_args()
    try:
        print(json.dumps(match(json.loads(Path(a.input).read_text(encoding="utf-8-sig"))),ensure_ascii=True,allow_nan=False,indent=2))
    except (ValueError,OSError,OverflowError) as exc:
        p.error(str(exc))
if __name__=="__main__":
    main()
