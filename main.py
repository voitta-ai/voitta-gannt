"""
FastAPI backend for the Mermaid Gantt chart editor.

Serves the interactive UI and provides REST API endpoints
to read and modify the gantt.md file.
"""

from __future__ import annotations

import os
from pathlib import Path

import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from parser import GanttChart, GanttTask, parse_mermaid, serialize_mermaid, resolve_dates
from mcp_tools import mcp as mcp_server, configure as mcp_configure

app = FastAPI(title="Gantt Chart Editor")

GANTT_FILE = Path(os.environ.get("GANTT_FILE", "gantt.md"))


def _read_chart() -> GanttChart:
    if not GANTT_FILE.exists():
        raise HTTPException(404, f"Gantt file not found: {GANTT_FILE}")
    return parse_mermaid(GANTT_FILE.read_text())


def _write_chart(chart: GanttChart) -> None:
    GANTT_FILE.write_text(serialize_mermaid(chart))


# --- WebSocket ---

_ws_clients: set[WebSocket] = set()


async def _broadcast():
    """Push current chart state to all connected WebSocket clients."""
    if not _ws_clients:
        return
    chart = _read_chart()
    resolved = resolve_dates(chart)
    payload = json.dumps({"title": chart.title, "dateFormat": chart.date_format, "tasks": resolved})
    dead = []
    for ws in _ws_clients:
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _ws_clients.discard(ws)


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    _ws_clients.add(ws)
    try:
        while True:
            await ws.receive_text()  # keep alive; we don't use incoming messages
    except WebSocketDisconnect:
        pass
    finally:
        _ws_clients.discard(ws)


# --- UI ---

@app.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse("static/index.html")


# --- API: Read ---

@app.get("/api/gantt")
async def get_gantt():
    """Return the full gantt chart with resolved dates."""
    chart = _read_chart()
    resolved = resolve_dates(chart)
    return {"title": chart.title, "dateFormat": chart.date_format, "tasks": resolved}


@app.get("/api/gantt/raw")
async def get_gantt_raw():
    """Return the raw markdown content."""
    if not GANTT_FILE.exists():
        raise HTTPException(404)
    return {"content": GANTT_FILE.read_text()}


# --- API: Update full chart ---

class TaskUpdate(BaseModel):
    name: str
    id: str
    start: str
    end: str
    section: str = ""
    dependencies: str = ""
    tags: list[str] = []
    comment: str = ""


class ChartUpdate(BaseModel):
    title: str | None = None
    tasks: list[TaskUpdate]


@app.put("/api/gantt")
async def update_gantt(data: ChartUpdate):
    """Replace the entire gantt chart (used by the frontend on drag/drop)."""
    chart = _read_chart()
    if data.title:
        chart.title = data.title

    chart.tasks = []
    for t in data.tasks:
        # Convert absolute dates back to mermaid format
        start = t.start
        duration = _days_between(t.start, t.end)
        if t.dependencies:
            start = f"after {t.dependencies}"

        chart.tasks.append(GanttTask(
            name=t.name,
            id=t.id,
            start=start,
            duration=f"{duration}d",
            section=t.section,
            tags=t.tags,
            comment=t.comment,
        ))

    _write_chart(chart)
    resolved = resolve_dates(chart)
    await _broadcast()
    return {"status": "ok", "tasks": resolved}


# --- API: Single task operations ---

class SingleTaskUpdate(BaseModel):
    name: str | None = None
    start: str | None = None
    end: str | None = None
    section: str | None = None
    dependencies: str | None = None
    tags: list[str] | None = None


@app.patch("/api/gantt/tasks/{task_id}")
async def update_task(task_id: str, data: SingleTaskUpdate):
    """Update a single task by ID (for external API use)."""
    chart = _read_chart()
    task = next((t for t in chart.tasks if t.id == task_id), None)
    if not task:
        raise HTTPException(404, f"Task '{task_id}' not found")

    if data.name is not None:
        task.name = data.name
    if data.section is not None:
        task.section = data.section
    if data.tags is not None:
        task.tags = data.tags
    if data.start is not None and data.end is not None:
        duration = _days_between(data.start, data.end)
        if data.dependencies is not None:
            task.start = f"after {data.dependencies}" if data.dependencies else data.start
        else:
            task.start = data.start
        task.duration = f"{duration}d"
    elif data.start is not None:
        task.start = data.start
    elif data.end is not None:
        # Resolve current start to calculate new duration
        resolved = {t["id"]: t for t in resolve_dates(chart)}
        current = resolved.get(task_id, {})
        if current:
            duration = _days_between(current["start"], data.end)
            task.duration = f"{duration}d"

    _write_chart(chart)
    await _broadcast()
    return {"status": "ok", "task": task.to_dict()}


class NewTask(BaseModel):
    name: str
    id: str
    start: str  # YYYY-MM-DD
    end: str  # YYYY-MM-DD
    section: str = ""
    dependencies: str = ""
    tags: list[str] = []


@app.post("/api/gantt/tasks")
async def add_task(data: NewTask):
    """Add a new task."""
    chart = _read_chart()

    if any(t.id == data.id for t in chart.tasks):
        raise HTTPException(409, f"Task '{data.id}' already exists")

    duration = _days_between(data.start, data.end)
    start = f"after {data.dependencies}" if data.dependencies else data.start

    chart.tasks.append(GanttTask(
        name=data.name,
        id=data.id,
        start=start,
        duration=f"{duration}d",
        section=data.section,
        tags=data.tags,
    ))

    _write_chart(chart)
    resolved = resolve_dates(chart)
    await _broadcast()
    return {"status": "ok", "tasks": resolved}


@app.delete("/api/gantt/tasks/{task_id}")
async def delete_task(task_id: str):
    """Delete a task by ID."""
    chart = _read_chart()
    chart.tasks = [t for t in chart.tasks if t.id != task_id]
    _write_chart(chart)
    resolved = resolve_dates(chart)
    await _broadcast()
    return {"status": "ok", "tasks": resolved}


# --- API: Raw markdown ---

class RawUpdate(BaseModel):
    content: str


@app.put("/api/gantt/raw")
async def update_gantt_raw(data: RawUpdate):
    """Replace the raw markdown content (validates it parses correctly)."""
    try:
        chart = parse_mermaid(data.content)
    except ValueError as e:
        raise HTTPException(400, str(e))
    GANTT_FILE.write_text(data.content)
    resolved = resolve_dates(chart)
    await _broadcast()
    return {"status": "ok", "tasks": resolved}


# --- Helpers ---

def _days_between(start: str, end: str) -> int:
    from datetime import datetime
    fmt = "%Y-%m-%d"
    try:
        d = (datetime.strptime(end, fmt) - datetime.strptime(start, fmt)).days
        return max(d, 1)
    except ValueError:
        return 1


# --- MCP ---

mcp_configure(GANTT_FILE, _broadcast)
_mcp_app = mcp_server.http_app(transport="streamable-http")
app.mount("/mcp", _mcp_app)


@asynccontextmanager
async def _lifespan(a):
    async with _mcp_app.lifespan(a):
        yield


app.router.lifespan_context = _lifespan

# Serve static files (must be last — catches all unmatched paths)
app.mount("/static", StaticFiles(directory="static"), name="static")
