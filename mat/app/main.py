from __future__ import annotations
import html, json, os, secrets, sqlite3, uuid
from datetime import datetime, timezone
from pathlib import Path
from fastapi import BackgroundTasks, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .analyzer import analyze_jar
BASE=Path(__file__).resolve().parent
DATA=Path(os.getenv("DATA_DIR","/data")); UPLOADS=DATA/"uploads"; DB=DATA/"mat.sqlite3"
MAX_UPLOAD=100*1024*1024
DATA.mkdir(parents=True,exist_ok=True); UPLOADS.mkdir(parents=True,exist_ok=True)
app=FastAPI(title="Minecraft Autonomous Tester",version="0.1.0")
app.mount("/static",StaticFiles(directory=BASE/"static"),name="static")
def now(): return datetime.now(timezone.utc).isoformat()
def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,filename TEXT NOT NULL,file_path TEXT NOT NULL,size_bytes INTEGER NOT NULL,status TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,analysis TEXT,report TEXT,error TEXT)""")
def auth(token):
    expected=os.getenv("WORKER_TOKEN")
    return bool(expected and token and secrets.compare_digest(expected,token))
def get_job(job_id):
    with conn() as c: row=c.execute("SELECT * FROM jobs WHERE id=?",(job_id,)).fetchone()
    if not row: raise HTTPException(404,"Không tìm thấy job")
    d=dict(row)
    for k in ("analysis","report"):
        if d[k]: d[k]=json.loads(d[k])
    d.pop("file_path",None)
    return d
def analyze_job(job_id,path):
    try:
        a=analyze_jar(path)
        checks=[
          {"name":"JAR integrity","status":"PASS" if a["valid_jar"] else "FAIL","detail":"Archive đọc được." if a["valid_jar"] else "JAR không hợp lệ."},
          {"name":"Loader identification","status":"PASS" if a["loaders"] else "NOT TESTED","detail":", ".join(a["loaders"]) or "Không nhận diện được."},
          {"name":"Minecraft version","status":"PASS" if a["minecraft_versions"] else "NOT TESTED","detail":", ".join(a["minecraft_versions"]) or "Không có metadata."},
          {"name":"Dependencies","status":"PASS" if a["dependencies"] else "NOT TESTED","detail":str(len(a["dependencies"]))+" dependency declarations."},
          {"name":"Minecraft startup","status":"NOT TESTED","detail":"Chưa có sandbox worker."},
          {"name":"World loading","status":"NOT TESTED","detail":"Chưa chạy Minecraft."},
          {"name":"Gameplay / AI player","status":"NOT TESTED","detail":"Chưa có client thực thi."},
          {"name":"Crash / performance","status":"NOT TESTED","detail":"Chưa có game process để giám sát."}]
        report={"schema_version":"1.0","job_id":job_id,"created_at":now(),"overall":"PARTIAL" if a["valid_jar"] else "FAIL","summary":"Đã phân tích tĩnh JAR; bài test cần Minecraft runtime giữ NOT TESTED.","mod":a,"checks":checks,"crashes":[],"screenshots":[],"limitations":["Render Free dashboard không phải sandbox chạy mod Minecraft GUI.","JAR không được thực thi trong dashboard.","Metadata không chứng minh mod hoạt động trong game."]}
        with conn() as c:
            c.execute("UPDATE jobs SET status=?,updated_at=?,analysis=?,report=? WHERE id=?",("ANALYZED" if a["valid_jar"] else "FAILED_ANALYSIS",now(),json.dumps(a),json.dumps(report),job_id))
    except Exception as e:
        with conn() as c: c.execute("UPDATE jobs SET status='FAILED_ANALYSIS',updated_at=?,error=? WHERE id=?",(now(),type(e).__name__+": "+str(e),job_id))
@app.on_event("startup")
def startup(): init_db()
@app.get("/",response_class=HTMLResponse)
def home(): return (BASE/"static"/"index.html").read_text(encoding="utf-8")
@app.get("/health")
def health(): return {"status":"ok","service":"mat-api","mode":"metadata-only"}
@app.get("/api/stats")
def stats():
    with conn() as c: rows=c.execute("SELECT status,COUNT(*) n FROM jobs GROUP BY status").fetchall()
    d={r["status"]:r["n"] for r in rows}
    return {"total_mods":sum(d.values()),"analyzed":d.get("ANALYZED",0),"failed":d.get("FAILED_ANALYSIS",0),"running":d.get("ANALYZING",0)}
@app.get("/api/jobs")
def jobs():
    with conn() as c: rows=c.execute("SELECT id,filename,size_bytes,status,created_at,updated_at FROM jobs ORDER BY created_at DESC LIMIT 100").fetchall()
    return [dict(r) for r in rows]
@app.post("/api/upload")
async def upload(background:BackgroundTasks,file:UploadFile=File(...)):
    filename=Path(file.filename or "mod.jar").name
    if not filename.lower().endswith(".jar"): raise HTTPException(400,"Chỉ nhận file .jar")
    job_id=str(uuid.uuid4()); target=UPLOADS/(job_id+".jar"); total=0; prefix=b""
    try:
        with target.open("wb") as out:
            while chunk:=await file.read(1024*1024):
                total+=len(chunk)
                if total>MAX_UPLOAD: raise HTTPException(413,"File vượt 100 MB")
                if len(prefix)<4: prefix+=chunk[:4-len(prefix)]
                out.write(chunk)
    except Exception:
        target.unlink(missing_ok=True); raise
    finally: await file.close()
    if prefix[:2]!=b"PK": target.unlink(missing_ok=True); raise HTTPException(400,"File không có chữ ký ZIP/JAR")
    stamp=now()
    with conn() as c:
        c.execute("INSERT INTO jobs(id,filename,file_path,size_bytes,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",(job_id,filename,str(target),total,"ANALYZING",stamp,stamp))
    background.add_task(analyze_job,job_id,str(target))
    return {"job_id":job_id,"status":"ANALYZING","filename":filename}
@app.get("/api/jobs/{job_id}")
def job_detail(job_id): return get_job(job_id)
@app.get("/api/jobs/{job_id}/report.json")
def report_json(job_id):
    j=get_job(job_id)
    if not j.get("report"): raise HTTPException(409,"Báo cáo chưa sẵn sàng")
    return JSONResponse(j["report"],headers={"Content-Disposition":'attachment; filename="MAT-'+job_id+'.json"'})
@app.get("/api/jobs/{job_id}/report.html",response_class=HTMLResponse)
def report_html(job_id):
    j=get_job(job_id); r=j.get("report")
    if not r: raise HTTPException(409,"Báo cáo chưa sẵn sàng")
    rows="".join("<tr><td>"+html.escape(x["name"])+"</td><td>"+html.escape(x["status"])+"</td><td>"+html.escape(x["detail"])+"</td></tr>" for x in r["checks"])
    body="<!doctype html><html lang='vi'><meta charset='utf-8'><title>MAT report</title><style>body{font:16px system-ui;max-width:900px;margin:40px auto;padding:0 16px;background:#101820;color:#edf4f8}table{width:100%;border-collapse:collapse}td,th{padding:12px;border-bottom:1px solid #34434d;text-align:left}</style><h1>Minecraft Autonomous Tester</h1><h2>"+html.escape(j["filename"])+"</h2><p>Overall: "+html.escape(r["overall"])+"</p><table><tr><th>Test</th><th>Status</th><th>Details</th></tr>"+rows+"</table><h3>Giới hạn</h3><ul>"+"".join("<li>"+html.escape(x)+"</li>" for x in r["limitations"])+"</ul></html>"
    return HTMLResponse(body,headers={"Content-Disposition":'attachment; filename="MAT-'+job_id+'.html"'})
@app.get("/api/worker/health")
def worker_health(): return {"worker":"not-connected","mode":"metadata-only"}
@app.post("/api/worker/heartbeat")
def worker_heartbeat(x_worker_token:str|None=Header(default=None)):
    if not auth(x_worker_token): raise HTTPException(401,"Worker auth failed or WORKER_TOKEN missing")
    return {"status":"accepted","note":"Protocol endpoint only; execution adapter is not enabled."}
