"""Read-only local dashboard, fertilizer arithmetic and conservative experiment reviews."""
import argparse
from contextlib import closing
from html import escape
import json
import math
from pathlib import Path
import statistics
import hoya_calc as calc
import hoya_manage as manage
import hoya_store as store

def positive(obj,key):
    v=store.number(obj.get(key))
    if v<=0: raise ValueError(f"{key} must be positive")
    return v

def fertilizer(profile,events=()):
    if not isinstance(profile,dict): raise ValueError("profile object required")
    pid=store.ident(profile,"plant_id")
    store.iso(profile.get("date"))
    mode=store.choice(profile,"mode",{"liquid","crf","combined","none"})
    store.choice(profile,"water_type",{"RO","soft","hard","unknown"})
    store.string(profile,"basis")
    liquid,crf=profile.get("liquid"),profile.get("crf")
    if (liquid is not None)!=(mode in ("liquid","combined")) or (crf is not None)!=(mode in ("crf","combined")):
        raise ValueError("fertilizer modes are mutually exclusive; combined must be explicitly reduced")
    result={"plant_id":pid,"mode":mode,"label_verification":[],"warnings":[]}
    for kind,obj in (("liquid",liquid),("crf",crf)):
        if obj is None: continue
        if not isinstance(obj,dict): raise ValueError("product object required")
        store.string(obj,"product")
        status=store.choice(obj,"label_status",{"verified","unverified"})
        store.iso(obj.get("checked_date"))
        result["label_verification"].append({"product":obj["product"],"status":status,"checked_date":obj["checked_date"]})
        if status!="verified": result["warnings"].append("product label not confirmed")
    if liquid is not None:
        dilution=positive(liquid,"dilution")
        liters=positive(liquid,"liters")
        if mode=="combined" and dilution<=positive(liquid,"single_use_dilution"):
            raise ValueError("combined liquid dilution must exceed explicit single-use dilution")
        store.string(liquid,"frequency_basis")
        result["liquid_calculation"]=calc.liquid(liquid["npk"],dilution,liters)
    if crf is not None:
        rate=positive(crf,"rate")
        volume=positive(crf,"substrate_ml")
        if mode=="combined" and rate>=positive(crf,"single_use_rate"):
            raise ValueError("combined CRF rate must be below explicit single-use rate")
        store.string(crf,"release_label")
        result["crf_calculation"]=calc.crf(volume,rate,crf["n"])
    result["actual_events"]=[]
    for e in events:
        if e.get("plant_id")!=pid or e.get("event") not in ("liquid-fertilizer","controlled-release-fertilizer"): continue
        item={k:e.get(k) for k in ("date","event","water_ml","fertilizer_g","n_ppm")}
        if e["event"]=="liquid-fertilizer" and None not in (item["water_ml"],item["n_ppm"]):
            item["applied_solution_n_mg"]=item["water_ml"]/1000*item["n_ppm"]
        else: item["applied_solution_n_mg"]=None
        result["actual_events"].append(item)
    result["warnings"]+=["calculation only, not a dosing or irrigation recommendation",
                          "existing CRF amount and release rate are not inferred; no due date or absorbed nitrogen calculated"]
    return result

def adjustment(conn,experiment_id,as_of):
    r=manage.review(conn,experiment_id,as_of)
    p=next(x for x in manage.care_plan(conn,as_of)["plants"] if x["plant_id"]==r["experiment"]["plant_id"])
    reasons=[]
    if not r["current_health_confirmed"]: reasons.append("health-not-confirmed")
    if p["stage"]!="stable": reasons.append("not-stable-stage")
    if p["rack"]["status"]!="compatible": reasons.append("rack-not-confirmed-compatible")
    if r["delta"] is None: reasons.append("no-comparable-change")
    if any(t in p["tasks"] for t in ("pause-intensified-cultivation","no-intensified-cultivation","complete-missing-observations")):
        reasons.append("care-check-blocks-intensification")
    return {"review":r,"care_tasks":p["tasks"],"rack_status":p["rack"]["status"],"blockers":reasons,
            "next_step":"resolve-blockers-before-adjustment" if reasons else "review-goal-direction-and-single-variable-with-user",
            "automatic_parameter_change":False,"causal_inference":False}

def group_stats(obj):
    if not isinstance(obj,dict): raise ValueError("object required")
    metric=store.choice(obj,"metric",store.METRICS)
    if store.string(obj,"unit")!=store.METRICS[metric]: raise ValueError("wrong metric unit")
    method=store.string(obj,"method")
    stage=store.choice(obj,"stage",store.STAGES)
    groups=obj.get("groups")
    if not isinstance(groups,list) or len(groups)<2: raise ValueError("at least two groups required")
    seen=set(); names=set(); out=[]
    for g in groups:
        name=store.string(g,"name")
        if name in names: raise ValueError("duplicate group")
        names.add(name)
        rows=g.get("plants")
        if not isinstance(rows,list) or not rows: raise ValueError("nonempty plant list required")
        changes=[]
        for r in rows:
            pid=store.ident(r,"plant_id")
            if pid in seen: raise ValueError("plant cannot occur twice across groups")
            seen.add(pid)
            if r.get("mature") is not True or r.get("method")!=method or r.get("stage")!=stage:
                raise ValueError("incomparable observation")
            if type(r.get("sample_count")) is not int or r["sample_count"]<1 or r["sample_count"]!=obj.get("sample_count"):
                raise ValueError("incomparable sample count")
            if store.iso(r.get("after_date"))<=store.iso(r.get("before_date")): raise ValueError("chronology required")
            a,b=store.number(r.get("before")),store.number(r.get("after"))
            if min(a,b)<0 or (obj["unit"]=="%" and max(a,b)>100) or (obj["unit"]=="count" and any(int(x)!=x for x in (a,b))):
                raise ValueError("metric outside valid range")
            changes.append(b-a)
        out.append({"name":name,"n_plants":len(changes),"mean_change":statistics.mean(changes),
                    "median_change":statistics.median(changes),"sd_change":statistics.stdev(changes) if len(changes)>1 else None,
                    "min_change":min(changes),"max_change":max(changes)})
    return {"metric":metric,"unit":"percentage-points" if obj["unit"]=="%" else obj["unit"],"groups":out,
            "inferential_test":False,"causal_inference":False,"warning":"descriptive plant-level differences only; check control, allocation, duration and confounding"}

def dashboard(conn,as_of):
    p=manage.care_plan(conn,as_of)
    plants=p["plants"]
    counts={k:sum(x["rack"]["status"]==k for x in plants) for k in ("compatible","partial","conflict","unknown")}
    exp=manage.records(conn,"experiment",as_of)
    h=manage.report_html(p)
    cards="<h2>收藏总览</h2><p>植株数："+str(len(plants))+"；匹配："+str(counts["compatible"])+"；部分匹配："+str(counts["partial"])+"；冲突："+str(counts["conflict"])+"；未知："+str(counts["unknown"])+"</p>"
    cards+="<h2>实验档案（非验收结论）</h2><table><thead><tr><th>编号</th><th>植株</th><th>目标</th><th>基线日期</th><th>观测变化</th></tr></thead><tbody>"
    for x in exp:
        r=manage.review(conn,x["record_id"],as_of)
        cells=[x["record_id"],x["plant_id"],x["goal"],x["date"],str(r["delta"])+" "+store.METRICS[x["metric"]] if r["delta"] is not None else "不可比较"]
        cards+="<tr>"+"".join("<td>"+escape(str(v),quote=True)+"</td>" for v in cells)+"</tr>"
    cards+="</tbody></table>"
    return h.replace("</body>",cards+"</body>")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    f=sub.add_parser("fertilizer");f.add_argument("--input",required=True);f.add_argument("--db");f.add_argument("--as-of")
    g=sub.add_parser("groups");g.add_argument("--input",required=True)
    for name in ("dashboard","adjust"):
        x=sub.add_parser(name);x.add_argument("--db",required=True);x.add_argument("--as-of",required=True)
        x.add_argument("--output" if name=="dashboard" else "--experiment-id",required=True)
    a=p.parse_args()
    try:
        if a.command=="groups": result=group_stats(store.read_obj(a.input))
        elif a.command=="fertilizer":
            profile=store.read_obj(a.input)
            events=[]
            if a.db:
                if not a.as_of: raise ValueError("--as-of required with --db")
                with closing(store.db_connect(a.db)) as conn:
                    conn.execute("BEGIN")
                    events=manage.records(conn,"event",a.as_of,plant_id=store.ident(profile,"plant_id"))
            result=fertilizer(profile,events)
        else:
            with closing(store.db_connect(a.db)) as conn:
                conn.execute("BEGIN")
                if a.command=="adjust": result=adjustment(conn,a.experiment_id,a.as_of)
                else: result={"output":manage.write_new(a.output,dashboard(conn,a.as_of))}
        print(json.dumps(result,ensure_ascii=True,allow_nan=False,indent=2))
    except (ValueError,KeyError,TypeError,OSError,OverflowError,store.sqlite3.Error) as exc: p.error(str(exc))
if __name__=="__main__": main()
