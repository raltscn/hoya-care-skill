"""Actual Chromium/Chrome E2E, synthetic images and temporary databases only.
Run separately: python -m pip install playwright; python tests/browser_workbench.py
Chrome is installed on the GitHub-hosted runners; override HOYA_CHROME_CHANNEL if needed.
"""
from contextlib import contextmanager, closing
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import zlib
from playwright.sync_api import sync_playwright, expect

SCRIPTS=Path(__file__).resolve().parents[1]/"skills/hoya-care/scripts"
sys.path.insert(0,str(SCRIPTS))
import hoya_workbench as wb
import hoya_store as store
import hoya_manage as manage
from test_daily_management import data,DATE

def png(path,rx,ry):
    def chunk(tag,payload):
        return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload)&0xffffffff)
    w,h=480,360
    rows=bytearray()
    for y in range(h):
        rows.append(0)
        for x in range(w):
            rows.extend((100,160,65) if ((x-240)/rx)**2+((y-180)/ry)**2<=1 else (30,40,50))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(bytes(rows)))+chunk(b"IEND",b""))

@contextmanager
def running(db,archive_dir,write=False):
    app=wb.App(db,write,archive_dir)
    with wb.server(app) as srv:
        thread=threading.Thread(target=srv.serve_forever,daemon=True)
        thread.start()
        try: yield srv.origin
        finally:
            srv.shutdown()
            thread.join(5)

def wait_status(page,text):
    expect(page.locator("#status")).to_contain_text(text,timeout=15000)

def open_page(browser,origin,errors,requests):
    page=browser.new_page(viewport={"width":1366,"height":1000})
    page.on("pageerror",lambda err:errors.append(str(err)))
    page.on("request",lambda req:requests.append(req.url))
    page.on("dialog",lambda d:d.accept())
    page.goto(origin+"/")
    wait_status(page,"已读取本地收藏")
    page.locator("#day").fill(DATE)
    page.locator("#refresh").click()
    wait_status(page,"已读取本地收藏")
    return page

def tab(page,key):
    page.locator(f'nav button[data-tab="{key}"]').click()
    expect(page.locator("#"+key)).to_be_visible()

def click_canvas(page,key,x,y):
    canvas=page.locator("#canvas"+key)
    canvas.scroll_into_view_if_needed()
    box=canvas.bounding_box()
    canvas.click(position={"x":x/480*box["width"],"y":y/360*box["height"]})

def run():
    with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
        root=Path(tmp)
        db=root/"collection.sqlite3"; archive=root/"archive"; archive.mkdir()
        store.init(db);manage.batch(db,data(),True)
        manage.batch(db,{"position":[{"position_id":"R2","name":"测试位置2"}]},True)
        a,b=root/"leaf-a.png",root/"leaf-b.png";png(a,80,110);png(b,95,110)
        csv=root/"sensor.csv";csv.write_text("timestamp,air_temp_c,rh_pct,ppfd_umol_m2_s\n2026-01-08T00:00:00Z,25,65,180\n2026-01-08T01:00:00Z,25,65,180\n",encoding="utf-8")
        browser=pw.chromium.launch(channel=os.getenv("HOYA_CHROME_CHANNEL","chrome"),headless=True)
        errors=[];requests=[];origins=[]
        before=db.read_bytes()
        with running(db,archive) as origin:
            origins.append(origin)
            page=open_page(browser,origin,errors,requests)
            expect(page.locator("#savePlant")).to_be_disabled()
            tab(page,"photos")
            expect(page.locator("#archiveSaveA")).to_be_disabled()
            page.locator("#archiveRefresh").click();wait_status(page,"暂无照片档案")
            for key in ("rack","sensors","fertilizer","labels","collection"):tab(page,key)
            page.close()
        assert before==db.read_bytes()
        assert not (archive/"hoya-workbench-pro.sqlite3").exists()
        print("PASS actual browser: read-only navigation and no private writes")
        with running(db,archive,True) as origin:
            origins.append(origin)
            page=open_page(browser,origin,errors,requests)
            # Real drag/drop only preselects a position; explicit save records actual move.
            tab(page,"rack")
            page.locator('.rack-target[data-position="R1"] .rack-chip').first.drag_to(page.locator('.rack-target[data-position="R2"]'))
            expect(page.locator("#placementPosition")).to_have_value("R2")
            expect(page.locator("#dragPreview")).to_contain_text("待确认")
            with closing(store.db_connect(db)) as c:
                assert manage.latest(c,"placement",DATE,plant_id="P1")["position_id"]=="R1"
            page.locator("#placementDate").fill(DATE)
            page.locator("#savePlacement").click();wait_status(page,"记录已写入")
            with closing(store.db_connect(db)) as c:
                assert manage.latest(c,"placement",DATE,plant_id="P1")["position_id"]=="R2"
            print("PASS actual browser: rack drag preview and confirmed placement")
            tab(page,"photos")
            page.locator("#photoA").set_input_files(str(a))
            expect(page.locator("#canvasA")).to_have_attribute("data-photo-hash", __import__("hashlib").sha256(a.read_bytes()).hexdigest())
            page.locator("#toolsA [data-mode=assist]").click()
            click_canvas(page,"A",240,180)
            wait_status(page,"候选轮廓")
            page.locator("#toolsA [data-mode=accept]").click()
            page.locator("#toolsA [data-mode=zero]").click()
            expect(page.locator("#photoOutA")).to_contain_text('"annotated_silver_pct": 0')
            page.locator("#photoDateA").fill(DATE)
            page.locator("#photoCohort").fill("synthetic mature cohort")
            page.locator("#archiveRights").check()
            page.locator("#archiveSaveA").click();wait_status(page,"已保存本机档案")
            # Re-load in other pane and revise, preserving immutable prior revision.
            page.locator("#archiveLoadB").click();wait_status(page,"已载入")
            expect(page.locator("#photoOutB")).to_contain_text('"annotated_silver_pct": 0')
            page.locator("#toolsB [data-mode=silver]").click()
            for x,y in ((215,155),(265,155),(265,205),(215,205)):click_canvas(page,"B",x,y)
            page.locator("#toolsB [data-mode=finish]").click()
            page.locator("#archiveRights").check()
            page.locator("#archiveSaveB").click();wait_status(page,"已保存本机档案")
            page.locator("#archiveLoadB").click();wait_status(page,"已载入")
            page.locator("#archiveRev").select_option("1")
            page.locator("#archiveLoadB").click();wait_status(page,"v1")
            expect(page.locator("#photoOutB")).to_contain_text('"annotated_silver_pct": 0')
            # Real file-drop event using a synthetic authorized test image.
            payload=list(b.read_bytes())
            page.locator("#dropB").evaluate("(el,bytes)=>{const dt=new DataTransfer();dt.items.add(new File([new Uint8Array(bytes)],'later.png',{type:'image/png'}));el.dispatchEvent(new DragEvent('drop',{bubbles:true,dataTransfer:dt,cancelable:true}))}",payload)
            expect(page.locator("#canvasB")).to_have_attribute("data-photo-hash", __import__("hashlib").sha256(b.read_bytes()).hexdigest())
            page.locator("#toolsB [data-mode=assist]").click();click_canvas(page,"B",240,180)
            wait_status(page,"候选轮廓")
            page.locator("#toolsB [data-mode=accept]").click()
            page.locator("#toolsB [data-mode=zero]").click()
            page.locator("#photoDateB").fill("2026-01-09")
            page.locator("#photoComparable").check()
            page.locator("#comparePhoto").click()
            expect(page.locator("#photoCompare")).to_contain_text("annotated_silver_pct")
            with page.expect_download() as download:page.locator("#downloadPhoto").click()
            assert download.value.suggested_filename.endswith(".json")
            print("PASS actual browser: photo file/drop, assisted contour, archive revision, compare and export")
            tab(page,"sensors")
            page.locator("#sensorFile").set_input_files(str(csv));page.locator("#sensorPosition").select_option("R1")
            page.locator("#sensorStart").fill(DATE);page.locator("#sensorEnd").fill(DATE)
            page.locator("#offset").fill("+00:00");page.locator("#gap").fill("3600")
            page.locator("#sensorArchiveSave").click();wait_status(page,"已保存 1 天")
            page.locator("#sensorEnd").fill("2026-01-10")
            page.locator("#sensorHistory").click();wait_status(page,"已读取 1 个")
            expect(page.locator("#sensorTable tr")).to_have_count(4)
            expect(page.locator("#sensorTable")).to_contain_text("2026-01-10")
            print("PASS actual browser: sensor archive and history gaps")
            tab(page,"fertilizer")
            page.locator("#fertJson").fill(json.dumps({"plant_id":"P1","date":DATE,"mode":"none","water_type":"unknown","basis":"test","liquid":None,"crf":None}))
            page.locator("#fertCalc").click();expect(page.locator("#fertOut")).to_contain_text('"mode": "none"')
            tab(page,"labels")
            page.locator("#labelSelect input").first.check()
            page.locator("#labelHeight").select_option("22")
            page.locator("#labelCopies").fill("2")
            page.locator("#labelCalibration").check()
            page.locator("#makeLabels").click()
            expect(page.locator(".label-card")).to_have_count(2)
            assert abs(page.locator(".label-card").first.bounding_box()["width"]-50*96/25.4)<1
            page.emulate_media(media="print")
            expect(page.locator("nav")).to_be_hidden()
            expect(page.locator(".calibration")).to_be_visible()
            page.close()
            print("PASS actual browser: fertilizer and 50 mm print CSS")
        # New session reads persisted revision (no browser storage reliance).
        with running(db,archive,False) as origin:
            origins.append(origin)
            page=open_page(browser,origin,errors,requests)
            tab(page,"photos")
            page.locator("#archiveRefresh").click();wait_status(page,"已读取历史照片")
            page.locator("#archiveLoadA").click();wait_status(page,"v2")
            expect(page.locator("#photoOutA")).to_contain_text("annotated_silver_pct")
            expect(page.locator("#archiveSaveA")).to_be_disabled()
            page.close()
        browser.close()
        assert not errors,errors
        assert all(any(url.startswith(origin+"/") for origin in origins) or url.startswith(("blob:","data:")) for url in requests),requests
        print("PASS actual browser: persistence across server restart, no page errors or external HTTP requests")

if __name__=="__main__": run()
