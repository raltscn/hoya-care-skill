"""Private opt-in workbench archive; separate SQLite file, no collection schema migration."""
import base64
import binascii
from contextlib import closing, contextmanager
from datetime import timedelta
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import hoya_store as store

APP_ID=0x484F5941
VERSION=1
MAX_PHOTO=16*1024*1024
MAX_ARCHIVE_BODY=24*1024*1024
MAX_POINTS=10000

def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(",",":"))

def marks(obj):
    if not isinstance(obj,dict) or set(obj)!={"leaf","silver","silver_zero","length","width"}:
        raise ValueError("invalid mark fields")
    count=0
    def points(items,nmin,nmax):
        nonlocal count
        if not isinstance(items,list) or not nmin<=len(items)<=nmax: raise ValueError("invalid mark point count")
        count+=len(items)
        if count>MAX_POINTS: raise ValueError("too many annotation points")
        for p in items:
            if not isinstance(p,list) or len(p)!=2: raise ValueError("invalid point")
            for v,limit in zip(p,(480,360)):
                if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=limit: raise ValueError("point outside canvas")
        return items
    out={}
    for key in ("leaf","silver"):
        if not isinstance(obj[key],list) or len(obj[key])>100: raise ValueError("too many polygons")
        out[key]=[points(poly,3,MAX_POINTS) for poly in obj[key]]
    if type(obj["silver_zero"]) is not bool: raise ValueError("invalid zero flag")
    if obj["silver_zero"] and (out["silver"] or not out["leaf"]): raise ValueError("zero silver requires leaf and no silver polygons")
    if out["silver"] and not out["leaf"]: raise ValueError("silver requires leaf contour")
    out["silver_zero"]=obj["silver_zero"]
    for key in ("length","width"):
        out[key]=None if obj[key] is None else points(obj[key],2,2)
    return out

def photo_bytes(encoded,mime,digest):
    if mime not in ("image/png","image/jpeg") or not isinstance(encoded,str) or len(encoded)>4*((MAX_PHOTO+2)//3):
        raise ValueError("invalid photo format or size")
    try: raw=base64.b64decode(encoded,validate=True)
    except (binascii.Error,ValueError): raise ValueError("invalid image encoding") from None
    if not raw or len(raw)>MAX_PHOTO: raise ValueError("invalid image size")
    if mime=="image/png" and not raw.startswith(b"\x89PNG\r\n\x1a\n"): raise ValueError("PNG signature mismatch")
    if mime=="image/jpeg" and not raw.startswith(b"\xff\xd8\xff"): raise ValueError("JPEG signature mismatch")
    if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError("image hash mismatch")
    return raw

class Archive:
    def __init__(self,root,collection_db):
        root=Path(root).expanduser().resolve()
        if not root.is_dir(): raise ValueError("archive directory must already exist")
        if any((p/".git").exists() for p in (root,*root.parents)) or root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise ValueError("private archive must be outside Git and the skill directory")
        self.collection_fingerprint=hashlib.sha256(str(Path(collection_db).resolve()).encode('utf-8')).hexdigest()
        self.path=root/"hoya-workbench-pro.sqlite3"
        if self.path.resolve()==Path(collection_db).resolve(): raise ValueError("archive must be separate from collection")
        self.check_path()
        if self.path.exists():
            with self.connect() as c: self.verify(c)

    def check_path(self):
        # Reject redirection of the fixed database or its SQLite journal files.
        for p in (self.path,*(Path(str(self.path)+s) for s in ("-journal","-wal","-shm"))):
            if p.is_symlink() or (p.exists() and not p.is_file()): raise ValueError("unsafe archive file")
            if p.exists() and p.stat().st_nlink!=1: raise ValueError("archive hard links are not allowed")

    def verify(self,c):
        if c.execute("PRAGMA application_id").fetchone()[0]!=APP_ID or c.execute("PRAGMA user_version").fetchone()[0]!=VERSION:
            raise ValueError("unknown archive schema; existing file left unchanged")
        if {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}!={"archive_meta","images","photos","sensor_days"}:
            raise ValueError("archive schema mismatch")
        row=c.execute("SELECT collection_fingerprint FROM archive_meta WHERE singleton=1").fetchone()
        if row is None or row[0]!=self.collection_fingerprint: raise ValueError("archive belongs to another collection path; use its original collection or a different private directory")

    @contextmanager
    def connect(self,write=False):
        self.check_path()
        if not write and not self.path.exists(): raise ValueError("archive is empty")
        uri=self.path.as_uri()+("?mode=rwc" if write else "?mode=ro")
        with closing(sqlite3.connect(uri,uri=True,timeout=5)) as c:
            c.row_factory=sqlite3.Row
            c.execute("PRAGMA foreign_keys=ON")
            if write:
                with c:
                    c.execute("BEGIN IMMEDIATE")
                    version=c.execute("PRAGMA user_version").fetchone()[0]
                    app_id=c.execute("PRAGMA application_id").fetchone()[0]
                    if version==0 and app_id==0 and not c.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                        c.execute("CREATE TABLE archive_meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),collection_fingerprint TEXT NOT NULL)")
                        c.execute("INSERT INTO archive_meta VALUES(1,?)",(self.collection_fingerprint,))
                        c.execute("CREATE TABLE images(sha TEXT PRIMARY KEY,mime TEXT NOT NULL,raw BLOB NOT NULL)")
                        c.execute("CREATE TABLE photos(photo_id TEXT NOT NULL,rev INTEGER NOT NULL,plant_id TEXT NOT NULL,day TEXT NOT NULL,cohort TEXT NOT NULL,sha TEXT NOT NULL REFERENCES images(sha),marks TEXT NOT NULL,PRIMARY KEY(photo_id,rev))")
                        c.execute("CREATE INDEX photos_plant ON photos(plant_id,day)")
                        c.execute("CREATE TABLE sensor_days(position_id TEXT NOT NULL,day TEXT NOT NULL,offset TEXT NOT NULL,source_sha TEXT NOT NULL,gap INTEGER NOT NULL,summary TEXT NOT NULL,PRIMARY KEY(position_id,day,offset))")
                        c.execute(f"PRAGMA application_id={APP_ID}")
                        c.execute(f"PRAGMA user_version={VERSION}")
                    self.verify(c)
                    yield c
            else:
                self.verify(c)
                yield c

    def list_photos(self,plant_id):
        store.ident({"plant_id":plant_id},"plant_id")
        if not self.path.exists(): return []
        with self.connect() as c:
            rows=c.execute("""SELECT p.photo_id,p.rev,p.plant_id,p.day,p.cohort,p.sha
                FROM photos p WHERE plant_id=? AND rev=(SELECT max(rev) FROM photos WHERE photo_id=p.photo_id)
                ORDER BY day DESC,photo_id LIMIT 1000""",(plant_id,))
            return [dict(r) for r in rows]

    def save_photo(self,obj):
        pid=store.ident(obj,"plant_id")
        photo_id=store.ident(obj,"photo_id")
        day=store.iso(obj.get("day")).isoformat()
        cohort=store.string(obj,"cohort")
        if len(cohort)>500 or obj.get("rights") not in ("user-owned","authorized"): raise ValueError("photo rights and bounded cohort required")
        expected=obj.get("expected_rev")
        if type(expected) is not int or expected<0: raise ValueError("expected revision required")
        digest=obj.get("sha")
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest): raise ValueError("invalid digest")
        validated=canonical(marks(obj.get("marks")))
        if expected and not self.path.exists(): raise ValueError("photo revision not found")
        raw=photo_bytes(obj["image_base64"],obj.get("mime"),digest) if expected==0 else None
        with self.connect(True) as c:
            previous=c.execute("SELECT * FROM photos WHERE photo_id=? ORDER BY rev DESC LIMIT 1",(photo_id,)).fetchone()
            if (previous["rev"] if previous else 0)!=expected: raise ValueError("archive revision changed; reload before editing")
            if previous:
                if (previous["plant_id"],previous["sha"],previous["day"],previous["cohort"])!=(pid,digest,day,cohort):
                    raise ValueError("photo identity/date/cohort cannot change; create new photo record")
                if "image_base64" in obj: raise ValueError("existing photo revision does not accept replacement image")
            else:
                c.execute("INSERT OR IGNORE INTO images VALUES(?,?,?)",(digest,obj["mime"],raw))
                stored=c.execute("SELECT mime,raw FROM images WHERE sha=?",(digest,)).fetchone()
                if stored["mime"]!=obj["mime"] or stored["raw"]!=raw: raise ValueError("archive image collision")
            rev=expected+1
            c.execute("INSERT INTO photos VALUES(?,?,?,?,?,?,?)",(photo_id,rev,pid,day,cohort,digest,validated))
        return {"photo_id":photo_id,"rev":rev,"sha":digest}

    def load_photo(self,photo_id,rev=None):
        store.ident({"photo_id":photo_id},"photo_id")
        if rev is not None and (type(rev) is not int or rev<1): raise ValueError("invalid revision")
        with self.connect() as c:
            row=c.execute("""SELECT p.*,i.mime,i.raw FROM photos p JOIN images i ON i.sha=p.sha
                WHERE p.photo_id=? AND (? IS NULL OR p.rev=?) ORDER BY p.rev DESC LIMIT 1""",(photo_id,rev,rev)).fetchone()
            if row is None: raise ValueError("photo revision not found")
            if len(row["raw"])>MAX_PHOTO or hashlib.sha256(row["raw"]).hexdigest()!=row["sha"]: raise ValueError("archive image corrupted")
            revisions=[r[0] for r in c.execute("SELECT rev FROM photos WHERE photo_id=? ORDER BY rev DESC",(photo_id,))]
            out={k:row[k] for k in ("photo_id","rev","plant_id","day","cohort","sha","mime")}
            out.update(marks=marks(json.loads(row["marks"])),image_base64=base64.b64encode(row["raw"]).decode("ascii"),revisions=revisions)
            return out

    def save_sensor(self,position_id,content,rows,gap):
        store.ident({"position_id":position_id},"position_id")
        digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
        inserted=skipped=0
        with self.connect(True) as c:
            for row in rows:
                key=(position_id,row["date"],row["fixed_utc_offset"])
                payload=canonical(row)
                old=c.execute("SELECT source_sha,gap,summary FROM sensor_days WHERE position_id=? AND day=? AND offset=?",key).fetchone()
                if old:
                    if (old["source_sha"],old["gap"],old["summary"])!=(digest,gap,payload):
                        raise ValueError("sensor day conflict; original retained (review source and date)")
                    skipped+=1
                else:
                    c.execute("INSERT INTO sensor_days VALUES(?,?,?,?,?,?)",(*key,digest,gap,payload))
                    inserted+=1
        return {"inserted":inserted,"skipped":skipped,"source_sha":digest}

    def sensor_history(self,position_id,start,end,offset):
        store.ident({"position_id":position_id},"position_id")
        first,last=store.iso(start),store.iso(end)
        count=(last-first).days+1
        if not 1<=count<=366: raise ValueError("history range must be 1 to 366 days")
        if not self.path.exists(): return []
        with self.connect() as c:
            return [{"date":r["day"],"source_sha":r["source_sha"],"summary":json.loads(r["summary"])}
                for r in c.execute("SELECT day,source_sha,summary FROM sensor_days WHERE position_id=? AND offset=? AND day BETWEEN ? AND ? ORDER BY day",(position_id,offset,start,end))]
