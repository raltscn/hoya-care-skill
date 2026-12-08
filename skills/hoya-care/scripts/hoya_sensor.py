"""Summarize one fixed-offset local day of explicitly timestamped sensor data."""
import argparse
import csv
from datetime import datetime,date,time,timedelta,timezone
import json
import math
import re
from pathlib import Path
from hoya_calc import es

FIELDS=("air_temp_c","rh_pct","ppfd_umol_m2_s","leaf_temp_c")
BOUNDS=((-20,60),(0,100),(0,10000),(-20,60))
MAX_ROWS=200000
def offset(value):
    if not re.fullmatch(r"[+-]\d{2}:\d{2}",value): raise ValueError("offset must be +HH:MM or -HH:MM")
    h,m=map(int,value[1:].split(":"))
    if h>14 or m>59 or (h==14 and m): raise ValueError("invalid UTC offset")
    return timezone(timedelta(minutes=(h*60+m)*(1 if value[0]=="+" else -1)))
def timestamp(v):
    if not isinstance(v,str) or not re.search(r"(Z|[+-]\d{2}:\d{2})$",v): raise ValueError("timestamp needs explicit UTC offset")
    t=datetime.fromisoformat(v.replace("Z","+00:00"))
    if t.tzinfo is None: raise ValueError("timestamp needs offset")
    return t.astimezone(timezone.utc)
def read_csv(path):
    result=[]
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        r=csv.DictReader(f)
        headers=r.fieldnames or []
        if len(set(headers))!=len(headers) or not {"timestamp",*FIELDS[:3]}<=set(headers) or set(headers)-{"timestamp",*FIELDS}:
            raise ValueError("unexpected CSV columns; explicit Celsius/RH/PPFD units required")
        for row in r:
            if len(result)>=MAX_ROWS or None in row or any(v is None for v in row.values()): raise ValueError("invalid or excessive CSV rows")
            t=timestamp(row["timestamp"])
            if result and t<=result[-1][0]: raise ValueError("timestamps must be strictly ascending; duplicate or unordered")
            values={}
            for key,(lo,hi) in zip(FIELDS,BOUNDS):
                v=row.get(key,"").strip()
                if not v: values[key]=None; continue
                n=float(v)
                if not math.isfinite(n) or not lo<=n<=hi: raise ValueError(f"invalid {key}")
                values[key]=n
            result.append((t,values))
    return result

def summarize(rows,day,utc_offset,max_gap_seconds):
    if type(max_gap_seconds) is not int or not 1<=max_gap_seconds<=86400: raise ValueError("invalid max gap")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day): raise ValueError("day must be YYYY-MM-DD")
    start=datetime.combine(date.fromisoformat(day),time.min,offset(utc_offset)).astimezone(timezone.utc)
    end=start+timedelta(days=1)
    keys=(*FIELDS,"air_vpd_kpa","leaf_vpd_kpa")
    totals={k:0.0 for k in keys};coverage={k:0.0 for k in keys}
    def values(v):
        a,r,l=v["air_temp_c"],v["rh_pct"],v["leaf_temp_c"]
        return dict(v,air_vpd_kpa=es(a)*(1-r/100) if a is not None and r is not None else None,
                    leaf_vpd_kpa=es(l)-es(a)*r/100 if None not in (a,r,l) else None)
    for (t0,v0),(t1,v1) in zip(rows,rows[1:]):
        span=(t1-t0).total_seconds()
        if span<=0: raise ValueError("timestamps must increase")
        a,b=max(start,t0),min(end,t1)
        if b<=a or span>max_gap_seconds: continue
        left,right=values(v0),values(v1)
        f0,f1=(a-t0).total_seconds()/span,(b-t0).total_seconds()/span
        seconds=(b-a).total_seconds()
        for k in keys:
            if left[k] is None or right[k] is None: continue
            x=left[k]+(right[k]-left[k])*f0
            y=left[k]+(right[k]-left[k])*f1
            totals[k]+=(x+y)*seconds/2
            coverage[k]+=seconds
    summary={}
    for k in keys:
        observed=[values(v)[k] for t,v in rows if start<=t<end and values(v)[k] is not None]
        summary[k]={"coverage_pct":100*coverage[k]/86400,"covered_seconds":coverage[k],
                    "sample_min":min(observed) if observed else None,"sample_max":max(observed) if observed else None,
                    "covered_time_mean":totals[k]/coverage[k] if coverage[k] else None}
    complete=math.isclose(coverage["ppfd_umol_m2_s"],86400,rel_tol=0,abs_tol=1e-6)
    return {"date":day,"fixed_utc_offset":utc_offset,"max_gap_seconds":max_gap_seconds,"summary":summary,
            "covered_light_integral_mol_m2":totals["ppfd_umol_m2_s"]/1e6,
            "daily_dli_mol_m2":totals["ppfd_umol_m2_s"]/1e6 if complete else None,
            "dli_complete_coverage":complete,"method":"trapezoidal interpolation within valid adjacent pairs; no extrapolation",
            "warning":"fixed-offset 24h day only; paired VPD computed at endpoints, not actual transpiration; do not treat incomplete DLI as full day"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv",required=True);p.add_argument("--date",required=True)
    p.add_argument("--utc-offset",required=True);p.add_argument("--max-gap-seconds",type=int,required=True)
    p.add_argument("--output")
    a=p.parse_args()
    try:
        result=summarize(read_csv(a.csv),a.date,a.utc_offset,a.max_gap_seconds)
        payload=json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2)+"\n"
        if a.output:
            with Path(a.output).open("x",encoding="utf-8") as f: f.write(payload)
        print(payload,end="")
    except (ValueError,OSError,TypeError,OverflowError) as exc: p.error(str(exc))
if __name__=="__main__": main()
