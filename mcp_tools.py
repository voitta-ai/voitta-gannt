"""
MCP tools for the Gantt chart editor.

Exposes tools for reading and writing the gantt.md file.
Designed for Claude Code to connect to remotely via HTTP MCP transport.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

mcp = FastMCP(
    "Gantt Chart",
    instructions=(
        "Manage a Mermaid-based Gantt chart. Tasks are grouped by section "
        "(client — module [priority]). Each task has: name, id, start, end, "
        "section, and optional comment. All writes trigger live UI updates."
    ),
)

# These get set by main.py at startup
_gantt_file: Path | None = None
_broadcast_fn = None


def configure(gantt_file: Path, broadcast_fn):
    global _gantt_file, _broadcast_fn
    _gantt_file = gantt_file
    _broadcast_fn = broadcast_fn


def _get_file() -> Path:
    if _gantt_file is None:
        raise RuntimeError("MCP not configured")
    return _gantt_file


@mcp.tool()
def read_gantt() -> dict:
    """Read the full Gantt chart. Returns title and all tasks with resolved absolute dates."""
    from parser import parse_mermaid, resolve_dates
    chart = parse_mermaid(_get_file().read_text())
    resolved = resolve_dates(chart)
    return {"title": chart.title, "dateFormat": chart.date_format, "tasks": resolved}


@mcp.tool()
def read_gantt_raw() -> str:
    """Read the raw Mermaid markdown content of the Gantt chart."""
    return _get_file().read_text()


@mcp.tool()
async def update_task(
    task_id: str,
    name: str | None = None,
    start: str | None = None,
    end: str | None = None,
    section: str | None = None,
    comment: str | None = None,
) -> dict:
    """Update a single task by ID. Only provided fields are changed. Dates are YYYY-MM-DD."""
    from parser import parse_mermaid, serialize_mermaid, resolve_dates

    f = _get_file()
    chart = parse_mermaid(f.read_text())
    task = next((t for t in chart.tasks if t.id == task_id), None)
    if not task:
        return {"error": f"Task '{task_id}' not found"}

    if name is not None:
        task.name = name
    if section is not None:
        task.section = section
    if comment is not None:
        task.comment = comment
    if start is not None and end is not None:
        days = (datetime.strptime(end, "%Y-%m-%d") - datetime.strptime(start, "%Y-%m-%d")).days
        task.start = start
        task.duration = f"{max(days, 1)}d"
    elif start is not None:
        task.start = start
    elif end is not None:
        resolved = {t["id"]: t for t in resolve_dates(chart)}
        cur = resolved.get(task_id)
        if cur:
            days = (datetime.strptime(end, "%Y-%m-%d") - datetime.strptime(cur["start"], "%Y-%m-%d")).days
            task.duration = f"{max(days, 1)}d"

    f.write_text(serialize_mermaid(chart))
    if _broadcast_fn:
        await _broadcast_fn()
    return {"status": "ok", "task": task.to_dict()}


@mcp.tool()
async def add_task(
    name: str,
    task_id: str,
    start: str,
    end: str,
    section: str = "",
    comment: str = "",
) -> dict:
    """Add a new task. Dates are YYYY-MM-DD. Section groups tasks visually."""
    from parser import GanttTask, parse_mermaid, serialize_mermaid, resolve_dates

    f = _get_file()
    chart = parse_mermaid(f.read_text())

    if any(t.id == task_id for t in chart.tasks):
        return {"error": f"Task '{task_id}' already exists"}

    days = (datetime.strptime(end, "%Y-%m-%d") - datetime.strptime(start, "%Y-%m-%d")).days
    chart.tasks.append(GanttTask(
        name=name,
        id=task_id,
        start=start,
        duration=f"{max(days, 1)}d",
        section=section,
        comment=comment,
    ))

    f.write_text(serialize_mermaid(chart))
    if _broadcast_fn:
        await _broadcast_fn()
    return {"status": "ok", "tasks": resolve_dates(chart)}


@mcp.tool()
async def delete_task(task_id: str) -> dict:
    """Delete a task by ID."""
    from parser import parse_mermaid, serialize_mermaid, resolve_dates

    f = _get_file()
    chart = parse_mermaid(f.read_text())
    before = len(chart.tasks)
    chart.tasks = [t for t in chart.tasks if t.id != task_id]
    if len(chart.tasks) == before:
        return {"error": f"Task '{task_id}' not found"}

    f.write_text(serialize_mermaid(chart))
    if _broadcast_fn:
        await _broadcast_fn()
    return {"status": "ok", "tasks": resolve_dates(chart)}


@mcp.tool()
async def write_gantt_raw(content: str) -> dict:
    """Replace the entire Gantt markdown. Must be valid Mermaid gantt syntax wrapped in ```mermaid``` fences."""
    from parser import parse_mermaid, resolve_dates

    try:
        chart = parse_mermaid(content)
    except ValueError as e:
        return {"error": str(e)}

    _get_file().write_text(content)
    if _broadcast_fn:
        await _broadcast_fn()
    return {"status": "ok", "tasks": resolve_dates(chart)}
