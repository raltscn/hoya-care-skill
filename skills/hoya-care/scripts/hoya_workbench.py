"""Local-only Hoya workbench. No network services, uploads of photos, or automatic care."""
import argparse
from contextlib import closing
from datetime import date,timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import sqlite3
import tempfile
import webbrowser
import hoya_manage as manage
import hoya_store as store
import hoya_sensor as sensor
import hoya_review as review
import hoya_archive as archive

ASSETS=Path(__file__).resolve().parents[1]/"assets"
MAX_BODY=2*1024*1024
STATIC={"/":("workbench.html","text/html; charset=utf-8"),
        "/app.js":("workbench.js","text/javascript; charset=utf-8"),
        "/style.css":("workbench.css","text/css; charset=utf-8"),
        "/pro.js":("workbench-pro.js","text/javascript; charset=utf-8")}
CSP="default-src 'none'; script-src 'self'; style-src 'self'; img-src blob: data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"

class App:
    def __init__(self,db,write=False,archive_dir=None):
        self.db=Path(db).expanduser().resolve()
        self.write=write
        self.token=secrets.token_urlsafe(32)
        with closing(store.db_connect(self.db)) as conn:
            manage.require_v2(conn)
        self.archive=archive.Archive(archive_dir,self.db) if archive_dir else None

    def dispatch(self,op,data):
        if not isinstance(data,dict): raise ValueError("object required")
        if op.startswith("archive-"):
            if self.archive is None: raise ValueError("archive directory not configured")
            if op in ("archive-save-photo","archive-save-sensor"): self.allow_write(data)
            if op in ("archive-list","archive-save-photo"):
                with closing(store.db_connect(self.db)) as conn:
                    manage.assert_plant(conn,store.ident(data,"plant_id"))
                return self.archive.list_photos(data["plant_id"]) if op=="archive-list" else self.archive.save_photo(data)
            if op=="archive-load":
                return self.archive.load_photo(data["photo_id"],data.get("rev"))
            if op in ("archive-save-sensor","archive-sensor-history"):
                pid=store.ident(data,"position_id")
                with closing(store.db_connect(self.db)) as conn: manage.assert_position(conn,pid)
                if op=="archive-save-sensor":
                    return self.archive.save_sensor(pid,data["csv"],sensor_days(data),data["gap_seconds"])
                sensor.offset(data["offset"])
                return self.archive.sensor_history(pid,data["start"],data["end"],data["offset"])
            raise ValueError("unknown archive operation")
        if op in ("preview","apply"):
            if op=="apply": self.allow_write(data)
            return manage.batch(self.db,data["batch"],op=="apply")
        if op=="update-plant":
            self.allow_write(data)
            old,new=data["expected"],data["plant"]
            if store.ident(old,"plant_id")!=store.ident(new,"plant_id"): raise ValueError("ID cannot change")
            with closing(store.db_connect(self.db,True)) as conn, conn:
                conn.execute("BEGIN IMMEDIATE")
                current=manage.existing(conn,"plants","plant_id",new["plant_id"])
                if current is None or not manage.same(current,old):
                    raise ValueError("plant changed since loaded; refresh and review")
                return store.plant_put(conn,new)
        if op=="sensor":
            return sensor_days(data)
        day=store.iso(data.get("as_of")).isoformat()
        with closing(store.db_connect(self.db)) as conn:
            conn.execute("BEGIN")
            if op=="snapshot":
                plan=manage.care_plan(conn,day)
                positions=[json.loads(r[0]) for r in conn.execute("SELECT data FROM rack_positions ORDER BY position_id")]
                for p in positions:
                    p["latest_measurement"]=manage.latest(conn,"measurement",day,position_id=p["position_id"])
                return {"plan":plan,"plants":store.list_records(conn,"plant"),
                        "positions":positions,"write_enabled":self.write,"archive_enabled":self.archive is not None}
            if op=="fertilizer":
                profile=data["profile"]
                pid=store.ident(profile,"plant_id")
                manage.assert_plant(conn,pid)
                return review.fertilizer(profile,manage.records(conn,"event",day,plant_id=pid))
            if op=="history":
                pid=store.ident(data,"plant_id")
                manage.assert_plant(conn,pid)
                return {kind:manage.records(conn,kind,day,plant_id=pid) for kind in ("check","event","placement","profile","experiment")}
            raise ValueError("unknown operation")

    def allow_write(self,data):
        if not self.write or data.get("confirm") is not True:
            raise ValueError("writes require --write and explicit confirmation")

def sensor_days(data):
    content=data.get("csv")
    if not isinstance(content,str) or len(content.encode("utf-8"))>MAX_BODY:
        raise ValueError("CSV text exceeds limit")
    first=store.iso(data.get("start"))
    last=store.iso(data.get("end"))
    count=(last-first).days+1
    if not 1<=count<=31: raise ValueError("choose 1 to 31 days")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"sensor.csv"
        path.write_text(content,encoding="utf-8")
        rows=sensor.read_csv(path)
    return [sensor.summarize(rows,(first+timedelta(days=i)).isoformat(),data["offset"],data["gap_seconds"]) for i in range(count)]

class Handler(BaseHTTPRequestHandler):
    server_version="HoyaLocal/1.7"
    sys_version=""
    protocol_version="HTTP/1.0"
    def log_message(self,*args): pass # no private record paths, data or token in logs

    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    @property
    def app(self): return self.server.app

    def host_ok(self):
        return self.headers.get_all("Host")==[self.server.host_header]

    def reply(self,status,body,mime):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy",CSP)
        self.send_header("Cross-Origin-Resource-Policy","same-origin")
        self.end_headers()
        self.wfile.write(body)

    def json_reply(self,status,obj):
        self.reply(status,json.dumps(obj,ensure_ascii=True,allow_nan=False).encode("utf-8"),"application/json; charset=utf-8")

    def do_GET(self):
        if not self.host_ok():
            self.json_reply(403,{"error":"invalid host"})
            return
        if self.path not in STATIC:
            self.json_reply(404,{"error":"not found"})
            return
        name,mime=STATIC[self.path]
        content=(ASSETS/name).read_bytes()
        if self.path=="/":
            content=content.replace(b"__SESSION_TOKEN__",self.app.token.encode("ascii"))
        self.reply(200,content,mime)

    def do_POST(self):
        if (not self.host_ok() or self.headers.get_all("Origin")!=[self.server.origin]
            or not secrets.compare_digest(self.headers.get("X-Hoya-Token","").encode("utf-8"),self.app.token.encode("ascii"))):
            self.json_reply(403,{"error":"invalid local origin or session"})
            return
        if not self.path.startswith("/api/") or self.headers.get("Transfer-Encoding") or self.headers.get_content_type()!="application/json":
            self.json_reply(400,{"error":"JSON request required"})
            return
        try:
            lengths=self.headers.get_all("Content-Length") or []
            if len(lengths)!=1: raise ValueError("one content length required")
            size=int(lengths[0])
            limit=archive.MAX_ARCHIVE_BODY if self.path=="/api/archive-save-photo" else MAX_BODY
            if not 0<size<=limit:
                self.json_reply(413,{"error":"request too large or empty"})
                return
            raw=self.rfile.read(size)
            if len(raw)!=size: raise ValueError("truncated request")
            data=json.loads(raw.decode("utf-8"),parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
            result=self.app.dispatch(self.path[5:],data)
            self.json_reply(200,result)
        except (ValueError,KeyError,TypeError,OverflowError,sqlite3.Error,UnicodeError,RecursionError) as exc:
            self.json_reply(400,{"error":str(exc)[:500]})
        except OSError:
            self.json_reply(400,{"error":"local file operation failed"})

def server(app,port=0):
    srv=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    srv.app=app
    srv.host_header=f"127.0.0.1:{srv.server_address[1]}"
    srv.origin="http://"+srv.host_header
    return srv

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",required=True,help="existing private schema 2 database")
    p.add_argument("--port",type=int,default=0,help="0 chooses free local port")
    p.add_argument("--write",action="store_true",help="enable explicitly confirmed database changes")
    p.add_argument("--archive-dir",help="existing private directory outside Git; archive created only on confirmed save")
    p.add_argument("--no-browser",action="store_true")
    a=p.parse_args()
    try:
        app=App(a.db,a.write,a.archive_dir)
        with server(app,a.port) as srv:
            print(f"Local workbench: {srv.origin}/ | {'write enabled' if a.write else 'read only'} | Ctrl+C to stop",flush=True)
            if not a.no_browser: webbrowser.open(srv.origin+"/")
            try: srv.serve_forever()
            except KeyboardInterrupt: pass
    except (ValueError,OSError,sqlite3.Error) as exc: p.error(str(exc))
if __name__=="__main__": main()
