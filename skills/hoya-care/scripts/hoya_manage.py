"""Opt-in local collection management, transactional import and observation-based reviews."""
import argparse
from contextlib import closing
import json
import math
from pathlib import Path
import sqlite3
from html import escape
from hoya_rack import ranges, classify
import hoya_store as store

RECORD_KINDS = {"measurement","profile","placement","check","event","experiment"}
IMPORT_KINDS = ("plant","position","source","observation","profile","measurement","placement","check","event","experiment")
EVENTS = {"water","liquid-fertilizer","controlled-release-fertilizer","repot","prune","light-change","other"}
MAX_RECORDS = 10000

def require_v2(conn):
    if store.schema_version(conn) != 2:
        raise ValueError("management requires schema 2; explicitly migrate with a new backup path")

def migrate(path, backup_path):
    # Lock out writers while a separate read connection takes a committed snapshot.
    with closing(store.db_connect(path, True)) as conn, conn:
        conn.execute("BEGIN IMMEDIATE")
        if store.schema_version(conn) == 2:
            return {"schema_version":2,"migrated":False}
        if store.schema_version(conn) != 1:
            raise ValueError("unsupported migration")
        with closing(store.db_connect(path)) as reader:
            dest = store.backup(reader, backup_path)["backup"]
        with closing(store.db_connect(dest)) as check:
            if store.schema_version(check) != 1 or check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("backup verification failed; original unchanged")
        store.create_management_schema(conn)
        if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("foreign key check failed; original unchanged")
        return {"schema_version":2,"migrated":True,"backup":dest}

def existing(conn, table, key_col, key):
    # Table/column names originate only from static internal calls.
    row = conn.execute(f"SELECT data FROM {table} WHERE {key_col}=?", (key,)).fetchone()
    return json.loads(row[0]) if row else None

def same(a,b):
    return store.dump(a)==store.dump(b)

def add_position(conn,obj):
    pid=store.ident(obj,"position_id")
    store.string(obj,"name")
    old=existing(conn,"rack_positions","position_id",pid)
    if old is not None:
        if same(old,obj): return "skipped"
        raise ValueError(f"position ID conflict: {pid}; use another ID or explicitly review correction")
    conn.execute("INSERT INTO rack_positions VALUES(?,?)",(pid,store.dump(obj)))
    return "inserted"

def assert_plant(conn,pid):
    if not conn.execute("SELECT 1 FROM plants WHERE plant_id=?",(pid,)).fetchone():
        raise ValueError(f"unknown plant ID: {pid}")

def assert_position(conn,pid):
    if not conn.execute("SELECT 1 FROM rack_positions WHERE position_id=?",(pid,)).fetchone():
        raise ValueError(f"unknown rack position ID: {pid}")

def add_record(conn,kind,obj):
    if kind not in RECORD_KINDS: raise ValueError("invalid record kind")
    rid=store.ident(obj,"record_id")
    observed=store.iso(obj.get("date")).isoformat()
    plant_id=position_id=None
    if kind!="measurement":
        plant_id=store.ident(obj,"plant_id")
        assert_plant(conn,plant_id)
    if kind=="measurement":
        position_id=store.ident(obj,"position_id")
        assert_position(conn,position_id)
        ranges(obj.get("measured"))
        store.string(obj,"method")
        store.choice(obj,"basis",{"measured","estimated"})
    elif kind=="profile":
        store.choice(obj,"stage",store.STAGES)
        ranges(obj.get("limits"))
        store.string(obj,"basis")
        store.choice(obj,"grade",{"A","B","C","D"})
    elif kind=="placement":
        if obj.get("position_id") is not None:
            position_id=store.ident(obj,"position_id")
            assert_position(conn,position_id)
        elif "position_id" not in obj:
            raise ValueError("placement position_id required (null for unassigned)")
    elif kind=="check":
        store.choice(obj,"stage",store.STAGES)
        store.choice(obj,"substrate",{"unknown","dry","almost-dry","moist","wet"})
        store.choice(obj,"roots",{"unknown","healthy","concern"})
        store.choice(obj,"health",{"unknown","normal","concern"})
        store.string(obj,"method")
    elif kind=="event":
        store.choice(obj,"event",EVENTS)
        for field in ("water_ml","fertilizer_g","n_ppm"):
            if obj.get(field) is not None and store.number(obj[field])<0:
                raise ValueError(f"{field} must be nonnegative")
        store.string(obj,"notes","",False)
    elif kind=="experiment":
        store.ident(obj,"branch_id")
        store.choice(obj,"metric",store.METRICS)
        store.choice(obj,"stage",store.STAGES)
        store.string(obj,"method")
        store.string(obj,"goal")
        store.string(obj,"changed_variable")
        store.string(obj,"stop_conditions")
        n=obj.get("sample_count")
        if type(n) is not int or n<1: raise ValueError("positive sample_count required")
    old=conn.execute("SELECT data FROM management_records WHERE kind=? AND record_id=?",(kind,rid)).fetchone()
    if old:
        if same(json.loads(old[0]),obj): return "skipped"
        raise ValueError(f"{kind} ID conflict: {rid}")
    conn.execute("INSERT INTO management_records(kind,record_id,plant_id,position_id,observed,data) VALUES(?,?,?,?,?,?)",
                 (kind,rid,plant_id,position_id,observed,store.dump(obj)))
    return "inserted"

def import_rows(conn,data):
    require_v2(conn)
    if not isinstance(data,dict) or set(data)-set(IMPORT_KINDS):
        raise ValueError("unknown import group")
    groups={k:data.get(k,[]) for k in IMPORT_KINDS}
    if any(not isinstance(rows,list) or any(not isinstance(x,dict) for x in rows) for rows in groups.values()):
        raise ValueError("each import group must contain JSON objects")
    if sum(map(len,groups.values()))>MAX_RECORDS: raise ValueError("batch exceeds 10000 records")
    counts={k:{"inserted":0,"skipped":0} for k in IMPORT_KINDS}
    for kind,items in groups.items():
        for obj in items:
            if kind=="plant":
                key=store.ident(obj,"plant_id")
                old=existing(conn,"plants","plant_id",key)
                if old is not None:
                    if not same(old,obj): raise ValueError(f"plant ID conflict: {key}; use explicit plant-put after review")
                    result="skipped"
                else:
                    store.plant_put(conn,obj)
                    result="inserted"
            elif kind=="source":
                key=store.ident(obj,"claim_id")
                old=existing(conn,"sources","claim_id",key)
                if old is not None:
                    if not same(old,obj): raise ValueError(f"source ID conflict: {key}")
                    result="skipped"
                else:
                    store.source_put(conn,obj)
                    result="inserted"
            elif kind=="observation":
                # Exact canonical record replay only; never deduplicate different plants by name.
                old=conn.execute("SELECT 1 FROM observations WHERE plant_id=? AND data=?",
                                 (store.ident(obj,"plant_id"),store.dump(obj))).fetchone()
                if old: result="skipped"
                else:
                    store.observation_add(conn,obj)
                    result="inserted"
            elif kind=="position":
                result=add_position(conn,obj)
            else:
                result=add_record(conn,kind,obj)
            counts[kind][result]+=1
    return counts

def batch(path,data,apply=False):
    if apply:
        with closing(store.db_connect(path,True)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            counts=import_rows(conn,data)
    else:
        # Validate with the same constraints against an in-memory copy; no persistent writes.
        with closing(store.db_connect(path)) as reader, closing(sqlite3.connect(":memory:")) as copy:
            reader.backup(copy)
            copy.row_factory=sqlite3.Row
            copy.execute("PRAGMA foreign_keys=ON")
            with copy:
                counts=import_rows(copy,data)
    return {"applied":bool(apply),"counts":counts}

def records(conn,kind,as_of=None,plant_id=None,position_id=None):
    require_v2(conn)
    if kind not in RECORD_KINDS: raise ValueError("invalid record kind")
    sql="SELECT data FROM management_records WHERE kind=?"
    args=[kind]
    for col,val in (("plant_id",plant_id),("position_id",position_id)):
        if val is not None: sql+=f" AND {col}=?"; args.append(val)
    if as_of is not None:
        sql+=" AND observed<=?"; args.append(store.iso(as_of).isoformat())
    sql+=" ORDER BY observed,seq"
    return [json.loads(r[0]) for r in conn.execute(sql,args)]

def latest(conn,kind,as_of,plant_id=None,position_id=None):
    result=records(conn,kind,as_of,plant_id,position_id)
    return result[-1] if result else None

def age_days(item,as_of):
    return (store.iso(as_of)-store.iso(item["date"])).days if item else None

def rack_status(conn,plant,as_of,measurement_max_age_days=7):
    pid=plant["plant_id"]
    profile=latest(conn,"profile",as_of,plant_id=pid)
    placement=latest(conn,"placement",as_of,plant_id=pid)
    pos=placement.get("position_id") if placement else None
    measurement=latest(conn,"measurement",as_of,position_id=pos) if pos else None
    age=age_days(measurement,as_of)
    reasons=[]
    if not profile: reasons.append("missing-profile")
    elif profile["stage"]!=plant["stage"] or plant["stage"]=="unknown":
        reasons.append("profile-stage-mismatch-or-unknown")
    if not pos: reasons.append("unassigned")
    if not measurement: reasons.append("missing-measurement")
    elif measurement["basis"]!="measured": reasons.append("estimated-not-measured")
    elif age>measurement_max_age_days: reasons.append("stale-measurement")
    out={"status":"unknown","reasons":reasons,"position_id":pos,
         "profile_id":profile["record_id"] if profile else None,
         "measurement_id":measurement["record_id"] if measurement else None,"measurement_age_days":age}
    if not reasons:
        out.update(classify(ranges(profile["limits"]),ranges(measurement["measured"])))
    return out

def care_plan(conn,as_of,check_max_age_days=0,measurement_max_age_days=7):
    require_v2(conn)
    store.iso(as_of)
    if min(check_max_age_days,measurement_max_age_days)<0: raise ValueError("age limits must be nonnegative")
    result=[]
    for plant in store.list_records(conn,"plant"):
        pid=plant["plant_id"]
        check=latest(conn,"check",as_of,plant_id=pid)
        age=age_days(check,as_of)
        rack=rack_status(conn,plant,as_of,measurement_max_age_days)
        tasks=[]
        if plant["identity_status"]!="verified": tasks.append("verify-identity")
        if rack["status"]!="compatible": tasks.append("review-rack-or-measure")
        if plant["stage"] in {"unknown","cutting","acclimating","dormant","unhealthy"}:
            tasks.append("no-intensified-cultivation")
        concern=bool(check and (check["health"]=="concern" or check["roots"]=="concern"))
        if concern:
            tasks.append("diagnose-root-or-health-concern")
            tasks.append("pause-intensified-cultivation")
        if not check or age>check_max_age_days or check["stage"]!=plant["stage"]:
            tasks.append("inspect-current-substrate-roots-and-stage")
        elif concern:
            pass
        elif "unknown" in (check["health"],check["roots"],check["substrate"]) or check["stage"]=="unknown":
            tasks.append("complete-missing-observations")
        elif check["substrate"] in {"dry","almost-dry"}:
            tasks.append("review-watering-against-stage-and-substrate")
        else:
            tasks.append("monitor-no-water-trigger-from-this-record")
        events=records(conn,"event",as_of,plant_id=pid)
        last_events={event:next((x["date"] for x in reversed(events) if x["event"]==event),None) for event in sorted(EVENTS)}
        result.append({"plant_id":pid,"display_name":plant["display_name"],"stage":plant["stage"],"identity_status":plant["identity_status"],
                       "check":check,"check_age_days":age,"rack":rack,"last_events":last_events,"tasks":tasks})
    return {"as_of":as_of,"plants":result,"automatic_watering_or_fertilizing":False,
            "scope":"current plant identity/stage; dated records as of date, same-day last-entered record wins"}

def review(conn,experiment_id,as_of):
    require_v2(conn)
    store.iso(as_of)
    experiments=[x for x in records(conn,"experiment",as_of) if x["record_id"]==experiment_id]
    if not experiments: raise ValueError("experiment not found as of date")
    exp=experiments[0]
    # Filter stage from stored JSON in Python to avoid depending on SQLite JSON extensions.
    # Query the data alongside the values, not just the metric.
    rows=conn.execute("""SELECT observed,value,data FROM observations
        WHERE plant_id=? AND branch_id=? AND metric=? AND method=? AND sample_count=? AND mature=1
        AND observed>=? AND observed<=? ORDER BY observed,id""",
        (exp["plant_id"],exp["branch_id"],exp["metric"],exp["method"],exp["sample_count"],exp["date"],as_of))
    points=[{"date":r["observed"],"value":r["value"]} for r in rows if json.loads(r["data"])["stage"]==exp["stage"]]
    baseline=[p for p in points if p["date"]==exp["date"]]
    follow=[p for p in points if p["date"]>exp["date"]]
    delta=None
    reason="missing-baseline-or-followup"
    if len(baseline)>1:
        reason="ambiguous-baseline"
    elif len(baseline)==1 and follow:
        last_day=follow[-1]["date"]
        final=[p for p in follow if p["date"]==last_day]
        if len(final)==1:
            delta=final[0]["value"]-baseline[0]["value"]
            reason="observed-change-only"
        else:
            reason="ambiguous-final-date"
    check=latest(conn,"check",as_of,plant_id=exp["plant_id"])
    plant=existing(conn,"plants","plant_id",exp["plant_id"])
    healthy=bool(check and check["date"]==as_of and check["stage"]==plant["stage"]==exp["stage"]
                 and check["health"]=="normal" and check["roots"]=="healthy")
    return {"experiment":exp,"as_of":as_of,"points":points,"delta":delta,
            "delta_pct":100*delta/baseline[0]["value"] if delta is not None and baseline[0]["value"] else None,
            "comparison_status":reason,"current_health_confirmed":healthy,"check":check,
            "causal_inference":False,"recommendation":"review-measured-change-and-other-variables" if healthy else "inspect-health-before-continuing"}

def export_data(conn):
    require_v2(conn)
    data={k:store.list_records(conn,k) for k in ("plant","source","observation")}
    data["position"]=[json.loads(r[0]) for r in conn.execute("SELECT data FROM rack_positions ORDER BY position_id")]
    for kind in sorted(RECORD_KINDS): data[kind]=records(conn,kind)
    return data

TASK_LABELS={
    "verify-identity":"核对品种身份",
    "review-rack-or-measure":"检查养护架匹配或补测",
    "no-intensified-cultivation":"暂不强化控养",
    "inspect-current-substrate-roots-and-stage":"重新检查基质、根系和生长阶段",
    "diagnose-root-or-health-concern":"诊断根系或健康异常",
    "pause-intensified-cultivation":"暂停强化控养",
    "complete-missing-observations":"补齐观察数据",
    "review-watering-against-stage-and-substrate":"按生长阶段及基质复核浇水需要",
    "monitor-no-water-trigger-from-this-record":"继续观察；本条记录未触发浇水复核"
}
def report_html(plan):
    e=lambda value:escape(str(value),quote=True)
    parts=['<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">',
           '<meta http-equiv="Content-Security-Policy" content="default-src &apos;none&apos;; style-src &apos;unsafe-inline&apos;; base-uri &apos;none&apos;">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>球兰日常管理报告</title><style>body{font-family:system-ui,sans-serif;max-width:960px;margin:24px auto;padding:16px;color:#294333}table{border-collapse:collapse;width:100%}th,td{border:1px solid #becdbb;padding:8px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#e4edde}@media print{tr{break-inside:avoid}}</style></head><body>',
           '<h1>球兰日常管理报告</h1>',f'<p>日期：{e(plan["as_of"])} · 私人本地记录 · 非自动浇水或施肥指令</p>',
           '<table><thead><tr><th>植株</th><th>阶段/身份</th><th>位置匹配</th><th>检查日期</th><th>待检查事项</th></tr></thead><tbody>']
    for p in plan["plants"]:
        parts.append("<tr>"+"".join(f"<td>{e(v)}</td>" for v in
          (p["display_name"]+" ("+p["plant_id"]+")",p["stage"]+" / "+p["identity_status"],
           p["rack"]["status"]+" / "+str(p["rack"]["position_id"] or "未分配"),
           p["check"]["date"] if p["check"] else "待检查","；".join(TASK_LABELS.get(t,t) for t in p["tasks"])))+"</tr>")
    parts.append('</tbody></table><p>缺失、估算、过期或不匹配的数据需要复查；所有记录仅为管理依据，不构成品种实证。</p></body></html>')
    return "\n".join(parts)+"\n"

def write_new(path,content):
    p=Path(path).expanduser()
    with p.open("x",encoding="utf-8",newline="\n") as f: f.write(content)
    return str(p.resolve())

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("status")
    sub.add_parser("init")
    sub.add_parser("migrate").add_argument("--backup",required=True)
    p=sub.add_parser("import")
    p.add_argument("--input",required=True)
    p.add_argument("--apply",action="store_true")
    p=sub.add_parser("plan")
    p.add_argument("--as-of",required=True)
    p.add_argument("--check-max-age-days",type=int,default=0)
    p.add_argument("--measurement-max-age-days",type=int,default=7)
    p.add_argument("--html-output")
    p=sub.add_parser("review")
    p.add_argument("--experiment-id",required=True)
    p.add_argument("--as-of",required=True)
    sub.add_parser("export").add_argument("--output",required=True)
    a=parser.parse_args(argv)
    try:
        if a.command=="init": out=store.init(a.db)
        elif a.command=="migrate": out=migrate(a.db,a.backup)
        elif a.command=="import": out=batch(a.db,store.read_obj(a.input),a.apply)
        else:
            with closing(store.db_connect(a.db)) as conn:
                conn.execute("BEGIN") # consistent read snapshot across related records
                if a.command=="status":
                    version=store.schema_version(conn)
                    out={"schema_version":version,"management_ready":version==2,
                         "plants":conn.execute("SELECT count(*) FROM plants").fetchone()[0]}
                elif a.command=="plan":
                    out=care_plan(conn,a.as_of,a.check_max_age_days,a.measurement_max_age_days)
                    if a.html_output:
                        out["html_output"]=write_new(a.html_output,report_html(out))
                elif a.command=="review": out=review(conn,a.experiment_id,a.as_of)
                else:
                    out={"output":write_new(a.output,json.dumps(export_data(conn),ensure_ascii=False,allow_nan=False,indent=2)+"\n")}
        print(json.dumps(out,ensure_ascii=True,allow_nan=False,indent=2))
    except (ValueError,OSError,sqlite3.Error,OverflowError,KeyError,TypeError) as exc:
        parser.error(str(exc))
    return 0

if __name__=="__main__":
    main()
