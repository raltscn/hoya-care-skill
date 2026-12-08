"""Explicit local SQLite collection, observations and evidence cache; no network."""
import argparse
from contextlib import closing
from datetime import date
import json
import math
from pathlib import Path
import re
import sqlite3
from urllib.parse import urlsplit

VERSION = 2
SUPPORTED_VERSIONS = {1, 2}
METRICS = {"internode_mm":"mm", "leaf_length_mm":"mm", "leaf_width_mm":"mm",
           "leaf_thickness_mm":"mm", "leaf_ratio":"ratio", "silver_pct":"%",
           "variegation_pct":"%", "color_pct":"%", "leaf_count":"count"}
STAGES = {"unknown","cutting","acclimating","bud","expanding","hardening","stable","flowering","dormant","unhealthy"}

def string(obj, key, default=None, required=True):
    val = obj.get(key, default)
    if not isinstance(val, str) or (required and not val.strip()):
        raise ValueError(f"invalid {key}")
    return val.strip()

def ident(obj, key):
    val = string(obj, key)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", val):
        raise ValueError(f"invalid {key}: use letters, digits, _ or -")
    return val

def choice(obj, key, choices):
    val = string(obj, key)
    if val not in choices:
        raise ValueError(f"invalid {key}")
    return val

def iso(val):
    if not isinstance(val, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", val):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(val)

def url(value, required=True):
    if not value and not required:
        return ""
    if not isinstance(value,str) or any(ord(c)<33 for c in value):
        raise ValueError("invalid source URL")
    u = urlsplit(value)
    if u.scheme not in ("http","https") or not u.hostname or u.username or u.password:
        raise ValueError("only HTTP(S) source URLs without credentials")
    return value

def number(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError("expected finite numeric value")
    return value

def read_obj(path):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not isinstance(data,dict):
        raise ValueError("JSON object required")
    return data

def db_connect(path, write=False):
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise ValueError("database missing; use explicit init")
    conn = sqlite3.connect(p.as_uri()+("?mode=rw" if write else "?mode=ro"), uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    if schema_version(conn) not in SUPPORTED_VERSIONS:
        conn.close()
        raise ValueError("unknown database schema; backup and migrate separately")
    return conn

def schema_version(conn):
    return conn.execute("PRAGMA user_version").fetchone()[0]

def create_management_schema(conn):
    # Individual statements preserve the caller's transaction during migration.
    conn.execute("CREATE TABLE rack_positions(position_id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    conn.execute("""CREATE TABLE management_records(
        seq INTEGER PRIMARY KEY,
        kind TEXT NOT NULL CHECK(kind IN ('measurement','profile','placement','check','event','experiment')),
        record_id TEXT NOT NULL,
        plant_id TEXT REFERENCES plants(plant_id),
        position_id TEXT REFERENCES rack_positions(position_id),
        observed TEXT NOT NULL,
        data TEXT NOT NULL,
        UNIQUE(kind,record_id))""")
    conn.execute("CREATE INDEX management_plant ON management_records(kind,plant_id,observed,seq)")
    conn.execute("CREATE INDEX management_position ON management_records(kind,position_id,observed,seq)")
    conn.execute("PRAGMA user_version=2")

def init(path):
    p = Path(path).expanduser().resolve()
    if p.exists():
        with closing(db_connect(p)) as conn:
            conn.execute("SELECT plant_id FROM plants LIMIT 1")
            version = schema_version(conn)
        return {"schema_version":version,"created":False,"path":str(p)}
    p.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive create avoids overwriting a concurrently created database.
    with p.open("xb"):
        pass
    with closing(sqlite3.connect(p)) as conn, conn:
        conn.executescript("""
        CREATE TABLE plants(plant_id TEXT PRIMARY KEY, data TEXT NOT NULL);
        CREATE TABLE observations(id INTEGER PRIMARY KEY, plant_id TEXT NOT NULL REFERENCES plants(plant_id),
            branch_id TEXT NOT NULL, observed TEXT NOT NULL, metric TEXT NOT NULL, unit TEXT NOT NULL,
            method TEXT NOT NULL, mature INTEGER NOT NULL, sample_count INTEGER NOT NULL,
            value REAL NOT NULL, data TEXT NOT NULL);
        CREATE INDEX observations_plant ON observations(plant_id,branch_id,metric,observed);
        CREATE TABLE sources(claim_id TEXT PRIMARY KEY, plant_id TEXT REFERENCES plants(plant_id),
            checked_date TEXT NOT NULL, data TEXT NOT NULL);
        PRAGMA user_version=1;
        """)
        conn.execute("BEGIN IMMEDIATE")
        create_management_schema(conn)
    return {"schema_version":VERSION,"created":True,"path":str(p)}

def dump(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,sort_keys=True)

def plant_put(conn, obj):
    pid = ident(obj,"plant_id")
    string(obj,"display_name")
    string(obj,"scientific_name","",False)
    status = choice(obj,"identity_status",{"unknown","provisional","verified"})
    url(obj.get("identity_url",""),status=="verified")
    choice(obj,"stage",STAGES)
    traits = obj.get("traits",[])
    if not isinstance(traits,list) or not all(isinstance(t,str) for t in traits):
        raise ValueError("traits must be a string list")
    conn.execute("INSERT INTO plants VALUES(?,?) ON CONFLICT(plant_id) DO UPDATE SET data=excluded.data",(pid,dump(obj)))
    return {"plant_id":pid}

def observation_add(conn,obj):
    pid,bid = ident(obj,"plant_id"),ident(obj,"branch_id")
    observed = iso(obj.get("date")).isoformat()
    choice(obj,"stage",STAGES)
    metric = choice(obj,"metric",METRICS)
    unit = string(obj,"unit")
    if unit != METRICS[metric]:
        raise ValueError("wrong metric unit")
    value = number(obj.get("value"))
    if value < 0 or (unit=="%" and value>100) or (unit=="count" and int(value)!=value):
        raise ValueError("metric outside valid range")
    method = string(obj,"method")
    mature = obj.get("mature")
    samples = obj.get("sample_count")
    if not isinstance(mature,bool) or type(samples) is not int or samples < 1:
        raise ValueError("mature boolean and positive integer sample_count required")
    if not isinstance(obj.get("context",{}),dict):
        raise ValueError("context must be object")
    cur = conn.execute("INSERT INTO observations(plant_id,branch_id,observed,metric,unit,method,mature,sample_count,value,data) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (pid,bid,observed,metric,unit,method,int(mature),samples,value,dump(obj)))
    return {"observation_id":cur.lastrowid}

def source_put(conn,obj):
    cid = ident(obj,"claim_id")
    pid = obj.get("plant_id")
    if pid is not None:
        pid = ident(obj,"plant_id")
    string(obj,"claim")
    url(obj.get("url"))
    choice(obj,"grade",{"A","B","C","D"})
    choice(obj,"status",{"verified","index-only","unavailable","unverified"})
    checked = iso(obj.get("checked_date")).isoformat()
    conn.execute("INSERT INTO sources VALUES(?,?,?,?) ON CONFLICT(claim_id) DO UPDATE SET plant_id=excluded.plant_id,checked_date=excluded.checked_date,data=excluded.data",
                 (cid,pid,checked,dump(obj)))
    return {"claim_id":cid}

def list_records(conn,kind):
    queries = {"plant":"SELECT data FROM plants ORDER BY plant_id",
               "observation":"SELECT data FROM observations ORDER BY observed,id",
               "source":"SELECT data FROM sources ORDER BY claim_id"}
    return [json.loads(r[0]) for r in conn.execute(queries[kind])]

def source_status(conn, as_of, max_age_days):
    when = iso(as_of)
    if max_age_days < 0:
        raise ValueError("max-age-days must be nonnegative")
    result=[]
    for item in list_records(conn,"source"):
        age=(when-iso(item["checked_date"])).days
        result.append(dict(item, age_days=age, stale=age<0 or age>max_age_days or item["status"]!="verified"))
    return result

def trend(conn,plant_id,branch_id,metric):
    if metric not in METRICS:
        raise ValueError("unknown metric")
    if not conn.execute("SELECT 1 FROM plants WHERE plant_id=?",(plant_id,)).fetchone():
        raise ValueError("unknown plant_id")
    rows=conn.execute("SELECT * FROM observations WHERE plant_id=? AND branch_id=? AND metric=? AND mature=1 ORDER BY observed,id",(plant_id,branch_id,metric))
    grouped={}
    for r in rows:
        obj=json.loads(r["data"])
        key=(r["unit"],r["method"],r["sample_count"],obj["stage"])
        grouped.setdefault(key,[]).append({"date":r["observed"],"value":r["value"]})
    result=[]
    for (unit,method,samples,stage), points in grouped.items():
        first,last=points[0],points[-1]
        comparable=len(points)>1 and last["date"]>first["date"]
        delta=last["value"]-first["value"] if comparable else None
        result.append({"unit":unit,"method":method,"sample_count":samples,"stage":stage,"points":points,
                       "delta":delta,"delta_pct":100*delta/first["value"] if delta is not None and first["value"] else None})
    return {"plant_id":plant_id,"branch_id":branch_id,"metric":metric,"groups":result,"causal_inference":False}

def backup(conn,output):
    p=Path(output).expanduser().resolve()
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb"):
        pass
    with closing(sqlite3.connect(p)) as target:
        conn.backup(target)
    return {"backup":str(p)}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True)
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("init")
    for name in ("plant-put","observation-add","source-put"):
        sub.add_parser(name).add_argument("--input",required=True)
    sub.add_parser("list").add_argument("--kind",choices=["plant","observation","source"],required=True)
    p=sub.add_parser("trend")
    p.add_argument("--plant-id",required=True)
    p.add_argument("--branch-id",required=True)
    p.add_argument("--metric",required=True,choices=sorted(METRICS))
    p=sub.add_parser("sources")
    p.add_argument("--as-of",required=True)
    p.add_argument("--max-age-days",type=int,default=180)
    sub.add_parser("backup").add_argument("--output",required=True)
    a=parser.parse_args(argv)
    try:
        if a.command=="init":
            out=init(a.db)
        else:
            handlers={"plant-put":plant_put,"observation-add":observation_add,"source-put":source_put}
            with closing(db_connect(a.db,a.command in handlers)) as conn, conn:
                if a.command in handlers:
                    out=handlers[a.command](conn,read_obj(a.input))
                elif a.command=="list":
                    out=list_records(conn,a.kind)
                elif a.command=="trend":
                    out=trend(conn,a.plant_id,a.branch_id,a.metric)
                elif a.command=="sources":
                    out=source_status(conn,a.as_of,a.max_age_days)
                else:
                    out=backup(conn,a.output)
        print(json.dumps(out,ensure_ascii=True,allow_nan=False,indent=2))
    except (ValueError,OSError,sqlite3.Error,OverflowError) as exc:
        parser.error(str(exc))
    return 0

if __name__=="__main__":
    main()
