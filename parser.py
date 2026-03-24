"""
Mermaid Gantt chart parser and serializer.

Parses Mermaid gantt syntax from markdown files and converts between
Mermaid format and structured task data for the interactive frontend.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class GanttTask:
    name: str
    id: str
    start: str  # YYYY-MM-DD or "after <id>"
    duration: str  # e.g. "14d"
    section: str = ""
    tags: list[str] = field(default_factory=list)  # done, active, crit, milestone
    comment: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "id": self.id,
            "start": self.start,
            "duration": self.duration,
            "section": self.section,
            "tags": self.tags,
            "comment": self.comment,
        }


@dataclass
class GanttChart:
    title: str = "Gantt Chart"
    date_format: str = "YYYY-MM-DD"
    tasks: list[GanttTask] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "dateFormat": self.date_format,
            "tasks": [t.to_dict() for t in self.tasks],
        }


def parse_mermaid(md_content: str) -> GanttChart:
    """Parse a markdown file containing a mermaid gantt block."""
    # Extract mermaid block
    match = re.search(r"```mermaid\s*\n(.*?)```", md_content, re.DOTALL)
    if not match:
        raise ValueError("No mermaid gantt block found in markdown")

    content = match.group(1).strip()
    lines = content.split("\n")

    chart = GanttChart()
    current_section = ""
    # Collect comments first: %% comment:task_id: text
    comments: dict[str, str] = {}
    for line in lines:
        cm = re.match(r"%%\s*comment:(\S+):\s*(.*)", line.strip())
        if cm:
            tid = cm.group(1)
            text = cm.group(2)
            if tid in comments:
                comments[tid] += "\n" + text
            else:
                comments[tid] = text

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped == "gantt" or stripped.startswith("%%"):
            continue

        # Title
        m = re.match(r"title\s+(.+)", stripped)
        if m:
            chart.title = m.group(1).strip()
            continue

        # Date format
        m = re.match(r"dateFormat\s+(.+)", stripped)
        if m:
            chart.date_format = m.group(1).strip()
            continue

        # Excludes
        if stripped.startswith("excludes"):
            continue

        # Section
        m = re.match(r"section\s+(.+)", stripped)
        if m:
            current_section = m.group(1).strip()
            continue

        # Task line: "Name :tags, id, start, duration"
        # Variations:
        #   Task Name  :id, 2026-01-01, 30d
        #   Task Name  :crit, id, after a1, 30d
        #   Task Name  :done, crit, id, 2026-01-01, 30d
        m = re.match(r"(.+?)\s*:(.*)", stripped)
        if m:
            task_name = m.group(1).strip()
            parts = [p.strip() for p in m.group(2).split(",")]

            known_tags = {"done", "active", "crit", "milestone"}
            tags = []
            rest = []

            for p in parts:
                if p in known_tags:
                    tags.append(p)
                else:
                    rest.append(p)

            # rest should be: [id, start, duration] or [id, start_date, end_date]
            # or [start, duration] (no explicit id)
            task_id = ""
            start = ""
            duration = ""

            if len(rest) == 3:
                task_id, start, duration = rest
            elif len(rest) == 2:
                # Could be (id, duration) with implicit start, or (start, duration) with no id
                # If first looks like a date or "after ...", it's start
                if re.match(r"\d{4}-\d{2}-\d{2}", rest[0]) or rest[0].startswith("after "):
                    start, duration = rest
                    task_id = re.sub(r"[^a-zA-Z0-9]", "_", task_name.lower())[:20]
                else:
                    task_id = rest[0]
                    duration = rest[1]
            elif len(rest) == 1:
                duration = rest[0]
                task_id = re.sub(r"[^a-zA-Z0-9]", "_", task_name.lower())[:20]

            chart.tasks.append(GanttTask(
                name=task_name,
                id=task_id,
                start=start,
                duration=duration,
                section=current_section,
                tags=tags,
            ))

    for task in chart.tasks:
        if task.id in comments:
            task.comment = comments[task.id]

    return chart


def serialize_mermaid(chart: GanttChart) -> str:
    """Serialize a GanttChart back to markdown with mermaid block."""
    lines = ["```mermaid", "gantt", f"    title {chart.title}", f"    dateFormat {chart.date_format}", ""]

    current_section = None
    for task in chart.tasks:
        if task.section != current_section:
            current_section = task.section
            if current_section:
                lines.append(f"    section {current_section}")

        # Build task line
        parts = []
        parts.extend(task.tags)
        parts.append(task.id)
        if task.start:
            parts.append(task.start)
        parts.append(task.duration)

        task_line = f"    {task.name:<24}:{', '.join(parts)}"
        lines.append(task_line)
        if task.comment:
            for cline in task.comment.split("\n"):
                lines.append(f"    %% comment:{task.id}: {cline}")

    lines.append("```")
    lines.append("")
    return "\n".join(lines)


def resolve_dates(chart: GanttChart) -> list[dict]:
    """Resolve all tasks to absolute start/end dates for the frontend."""
    fmt = "%Y-%m-%d"
    task_map: dict[str, dict] = {}
    resolved = []

    for task in chart.tasks:
        duration_days = _parse_duration(task.duration)

        if task.start.startswith("after "):
            dep_id = task.start.replace("after ", "").strip()
            dep = task_map.get(dep_id)
            if dep:
                start_date = datetime.strptime(dep["end"], fmt)
            else:
                start_date = datetime.now()
        elif re.match(r"\d{4}-\d{2}-\d{2}", task.start):
            start_date = datetime.strptime(task.start, fmt)
        else:
            start_date = datetime.now()

        end_date = start_date + timedelta(days=duration_days)

        entry = {
            **task.to_dict(),
            "start": start_date.strftime(fmt),
            "end": end_date.strftime(fmt),
            "dependencies": task.start.replace("after ", "") if task.start.startswith("after ") else "",
        }
        task_map[task.id] = entry
        resolved.append(entry)

    return resolved


def _parse_duration(dur: str) -> int:
    """Parse duration string like '14d', '2w', '1m' to days."""
    m = re.match(r"(\d+)(d|w|m)", dur.strip())
    if not m:
        # Try parsing as a date (end date)
        return 1
    val = int(m.group(1))
    unit = m.group(2)
    if unit == "d":
        return val
    if unit == "w":
        return val * 7
    if unit == "m":
        return val * 30
    return val
