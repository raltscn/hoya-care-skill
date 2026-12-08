"""Local photo manifest and human-annotated measurements, not an image classifier."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import hoya_store as store

MAX_BYTES=16*1024*1024
KEYS=("leaf_length_px","leaf_width_px","silver_pixels","leaf_pixels","texture_score","estimated_silver_pct")
MATCH=("plant_id","branch_id","stage","cohort","view","lighting","camera_setup","annotation_method","sample_count","basis")
def finite(v,name,lo=0,hi=math.inf):
    if type(v) not in (float,int) or not math.isfinite(v) or not lo<=v<=hi:
        raise ValueError(f"invalid {name}")
    return v

def photo_file(root,rel):
    root=Path(root).resolve()
    p=Path(rel)
    if p.is_absolute() or ".." in p.parts: raise ValueError("relative photo path required")
    p=(root/p).resolve()
    if not p.is_relative_to(root) or not p.is_file(): raise ValueError("photo outside approved directory or missing")
    if p.stat().st_size>MAX_BYTES: raise ValueError("photo too large")
    raw=p.read_bytes()
    if len(raw)>MAX_BYTES or not raw.startswith((b"\xff\xd8\xff",b"\x89PNG\r\n\x1a\n")):
        raise ValueError("bounded JPEG/PNG required")
    return hashlib.sha256(raw).hexdigest()

def summarize(obj,root=None):
    if not isinstance(obj,dict): raise ValueError("photo object required")
    for key in ("photo_id","plant_id","branch_id"): store.ident(obj,key)
    store.iso(obj.get("date"))
    store.choice(obj,"stage",store.STAGES)
    store.choice(obj,"basis",{"manual-annotation","visual-estimate"})
    for k in ("cohort","view","lighting","camera_setup","annotation_method"): store.string(obj,k)
    if obj.get("rights") not in ("user-owned","authorized"): raise ValueError("explicit photo permission required")
    if type(obj.get("mature")) is not bool: raise ValueError("mature boolean required")
    if type(obj.get("sample_count")) is not int or obj["sample_count"]<1: raise ValueError("sample_count required")
    if obj.get("health") not in ("normal","concern","unknown"): raise ValueError("health required")
    if root is None: raise ValueError("approved image directory required")
    digest=photo_file(root,store.string(obj,"file"))
    if obj.get("sha256") and digest!=obj["sha256"]: raise ValueError("photo hash mismatch")
    metrics={}
    m=obj.get("annotations",{})
    if not isinstance(m,dict) or set(m)-set(KEYS): raise ValueError("unknown annotation field; thickness cannot be inferred")
    if obj["basis"]=="visual-estimate" and any(m.get(k) is not None for k in ("leaf_length_px","leaf_width_px","silver_pixels","leaf_pixels")):
        raise ValueError("visual estimates cannot be represented as pixel measurements")
    if m.get("estimated_silver_pct") is not None:
        if obj["basis"]!="visual-estimate": raise ValueError("estimated silver requires visual-estimate basis")
        metrics["estimated_silver_pct"]=finite(m["estimated_silver_pct"],"estimated_silver_pct",0,100)
    for k,v in m.items(): 
        if v is not None: finite(v,k,0,3 if k=="texture_score" else math.inf)
    if any(m.get(k) is not None for k in ("leaf_length_px","leaf_width_px")):
        length=finite(m.get("leaf_length_px"),"leaf_length_px",1)
        width=finite(m.get("leaf_width_px"),"leaf_width_px",1)
        metrics["projected_leaf_length_width_ratio"]=length/width
    if any(m.get(k) is not None for k in ("silver_pixels","leaf_pixels")):
        total=finite(m.get("leaf_pixels"),"leaf_pixels",1)
        silver=finite(m.get("silver_pixels"),"silver_pixels",0,total)
        if any(int(x)!=x for x in (total,silver)): raise ValueError("pixel counts must be integers")
        metrics["annotated_silver_pct"]=100*silver/total
    if m.get("texture_score") is not None:
        score=m["texture_score"]
        if int(score)!=score: raise ValueError("texture score must be integer 0..3")
        metrics["ordinal_texture_score"]=score
    return {"photo_id":obj["photo_id"],"date":obj["date"],"sha256":digest,"metadata":{k:obj[k] for k in MATCH},
            "mature":obj["mature"],"health":obj["health"],"metrics":metrics,
            "method":"user/Codex annotations; no automated segmentation, identification or diagnosis"}

def compare(before,after):
    reasons=[]
    for key in MATCH:
        if before["metadata"][key]!=after["metadata"][key]: reasons.append("different-"+key)
    if not before["mature"] or not after["mature"]: reasons.append("immature")
    if after["date"]<=before["date"]: reasons.append("nonchronological")
    if before["sha256"]==after["sha256"]: reasons.append("same-photo-content")
    shared=before["metrics"].keys() & after["metrics"].keys()
    if not shared: reasons.append("no-common-metrics")
    change={}
    if not reasons:
        for k in sorted(shared):
            a,b=before["metrics"][k],after["metrics"][k]
            change[k]={"before":a,"after":b,"difference":b-a,
                       "unit":"percentage-points" if k in ("annotated_silver_pct","estimated_silver_pct") else "ordinal-steps" if k=="ordinal_texture_score" else "ratio"}
    return {"comparable_metadata":not reasons,"reasons":reasons,"changes":change,
            "health_confirmed_by_input":before["health"]==after["health"]=="normal",
            "causal_inference":False,"warning":"metadata agreement is not proof of identical perspective, lighting or measurement accuracy"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",required=True);p.add_argument("--image-dir",required=True)
    p.add_argument("--compare",action="store_true")
    a=p.parse_args()
    try:
        obj=store.read_obj(a.input)
        result=compare(summarize(obj["before"],a.image_dir),summarize(obj["after"],a.image_dir)) if a.compare else summarize(obj,a.image_dir)
        print(json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,OverflowError) as exc: p.error(str(exc))
if __name__=="__main__": main()
