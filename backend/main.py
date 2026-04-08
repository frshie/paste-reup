from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, HTMLResponse
from pydantic import BaseModel
from typing import List, Optional
import sqlite3, json, uuid, zipfile, io, os, re, asyncio
from datetime import datetime, timezone

app = FastAPI(title="AI Paste API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB = "projects.db"
FRONTEND = os.path.join(os.path.dirname(__file__), "..", "frontend", "index.html")

# ── WebSocket connection manager ───────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.connections.append(ws)

    def disconnect(self, ws: WebSocket):
        self.connections.remove(ws)

    async def broadcast(self, data: dict):
        dead = []
        for ws in self.connections:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.connections.remove(ws)

manager = ConnectionManager()

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            files TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS changelog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT NOT NULL,
            project_name TEXT NOT NULL,
            event TEXT NOT NULL,
            detail TEXT,
            ts DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

def sanitize_path(path: str) -> str:
    path = path.lstrip("/")
    path = re.sub(r"\.\.", "", path)
    parts = [p for p in path.replace("\\", "/").split("/") if p and p != ".."]
    return "/".join(parts)

def log_event(conn, project_id, project_name, event, detail=None):
    conn.execute(
        "INSERT INTO changelog (project_id, project_name, event, detail) VALUES (?, ?, ?, ?)",
        (project_id, project_name, event, detail)
    )

class FileEntry(BaseModel):
    path: str
    content: str

class ProjectCreate(BaseModel):
    name: str
    files: List[FileEntry]

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    files: Optional[List[FileEntry]] = None

# ── Frontend ───────────────────────────────────────────────────────────────────
def read_frontend():
    try:
        with open(FRONTEND, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        raise HTTPException(500, "frontend/index.html not found.")

@app.get("/", response_class=HTMLResponse)
def serve_home():
    return HTMLResponse(content=read_frontend())

@app.get("/p/{project_id}", response_class=HTMLResponse)
def serve_project(project_id: str):
    return HTMLResponse(content=read_frontend())

# ── WebSocket ──────────────────────────────────────────────────────────────────
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)

# ── API reference ──────────────────────────────────────────────────────────────
@app.get("/api")
def api_reference(request: Request):
    base = str(request.base_url).rstrip("/")
    return {
        "name": "AI Paste API",
        "description": "Upload entire project file trees via API. Users get a shareable link to browse and download code as ZIP.",
        "version": "1.0",
        "base_url": base,
        "docs": f"{base}/api",
        "interactive_docs": f"{base}/docs",
        "limits": {"max_project_size": "10MB", "path_rules": "Relative paths only. No leading slashes or ../ sequences."},
        "endpoints": [
            {"method": "POST", "path": "/api/project", "description": "Create a new project.", "body": {"name": "string", "files": "array of { path, content }"}, "response": {"id": "string", "url": "string"}},
            {"method": "PUT",  "path": "/api/project/{id}", "description": "Update existing project. Replaces ALL files."},
            {"method": "GET",  "path": "/api/project/{id}", "description": "Fetch full project data including files."},
            {"method": "GET",  "path": "/api/project/{id}/download", "description": "Download project as ZIP."},
            {"method": "GET",  "path": "/api/projects", "description": "List all projects (no file contents)."},
            {"method": "GET",  "path": "/api/changelog", "description": "Get latest change events."},
            {"method": "WS",   "path": "/ws", "description": "WebSocket — receive real-time project events."},
        ],
        "ai_instructions": {
            "step_1": "Ask the user for their AI Paste URL before making any calls.",
            "step_2": "POST all files to {base_url}/api/project when done coding.",
            "step_3": "Give the user the returned localhost URL to open in their browser.",
            "step_4": "Use PUT /api/project/{id} for updates — include ALL files every time.",
            "note": "The returned URL uses localhost — intentional. User opens it in their own browser."
        }
    }

# ── Changelog ──────────────────────────────────────────────────────────────────
@app.get("/api/changelog")
def get_changelog(limit: int = 50):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM changelog ORDER BY ts DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [{"id": r["id"], "project_id": r["project_id"], "project_name": r["project_name"],
             "event": r["event"], "detail": r["detail"], "ts": r["ts"]} for r in rows]

# ── Project CRUD ───────────────────────────────────────────────────────────────
@app.post("/api/project")
async def create_project(payload: ProjectCreate):
    if not payload.files:
        raise HTTPException(400, "At least one file is required")
    total_size = sum(len(f.content.encode()) for f in payload.files)
    if total_size > 10 * 1024 * 1024:
        raise HTTPException(400, "Total project size exceeds 10MB limit")

    project_id = uuid.uuid4().hex[:8]
    files_data = [{"path": sanitize_path(f.path), "content": f.content} for f in payload.files]
    file_count = len(files_data)

    conn = get_db()
    conn.execute("INSERT INTO projects (id, name, files) VALUES (?, ?, ?)",
                 (project_id, payload.name, json.dumps(files_data)))
    log_event(conn, project_id, payload.name, "created", f"{file_count} file{'s' if file_count!=1 else ''}")
    conn.commit()
    conn.close()

    await manager.broadcast({
        "event": "created",
        "project_id": project_id,
        "project_name": payload.name,
        "detail": f"{file_count} file{'s' if file_count!=1 else ''}",
        "ts": datetime.now(timezone.utc).isoformat()
    })

    return {"id": project_id, "url": f"http://localhost:8000/p/{project_id}"}

@app.put("/api/project/{project_id}")
async def update_project(project_id: str, payload: ProjectUpdate):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(404, "Project not found")

    name = payload.name or row["name"]
    if payload.files is not None:
        total_size = sum(len(f.content.encode()) for f in payload.files)
        if total_size > 10 * 1024 * 1024:
            conn.close()
            raise HTTPException(400, "Total project size exceeds 10MB limit")
        files_data = [{"path": sanitize_path(f.path), "content": f.content} for f in payload.files]
    else:
        files_data = json.loads(row["files"])

    file_count = len(files_data)
    conn.execute("UPDATE projects SET name=?, files=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                 (name, json.dumps(files_data), project_id))
    log_event(conn, project_id, name, "updated", f"{file_count} file{'s' if file_count!=1 else ''}")
    conn.commit()
    conn.close()

    await manager.broadcast({
        "event": "updated",
        "project_id": project_id,
        "project_name": name,
        "detail": f"{file_count} file{'s' if file_count!=1 else ''}",
        "ts": datetime.now(timezone.utc).isoformat()
    })

    return {"id": project_id, "url": f"http://localhost:8000/p/{project_id}"}

@app.get("/api/project/{project_id}")
def get_project(project_id: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Project not found")
    return {"id": row["id"], "name": row["name"], "files": json.loads(row["files"]),
            "created_at": row["created_at"], "updated_at": row["updated_at"]}

@app.get("/api/project/{project_id}/download")
def download_project(project_id: str):
    conn = get_db()
    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Project not found")
    files_data = json.loads(row["files"])
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files_data:
            zf.writestr(f"{row['name']}/{f['path']}", f["content"])
    zip_buffer.seek(0)
    return StreamingResponse(zip_buffer, media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{row["name"]}.zip"'})

@app.get("/api/projects")
def list_projects():
    conn = get_db()
    rows = conn.execute("SELECT id, name, created_at, updated_at FROM projects ORDER BY updated_at DESC").fetchall()
    conn.close()
    return [{"id": r["id"], "name": r["name"], "created_at": r["created_at"], "updated_at": r["updated_at"]} for r in rows]
