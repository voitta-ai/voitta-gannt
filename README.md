# Gantt Chart Editor

Interactive Gantt chart backed by a Mermaid markdown file. Designed to be updated by Claude Code via MCP tool calls to the REST API.

## How it works

- `gantt.md` is the single source of truth, written in standard [Mermaid Gantt syntax](https://mermaid.js.org/syntax/gantt.html)
- A FastAPI server parses the file and serves an interactive UI (drag, resize, edit tasks)
- Every UI change writes back to `gantt.md`
- Every API change pushes live updates to all open browsers via WebSocket
- Task comments are stored as `%% comment:task_id: text` lines inside the Mermaid block

## Quick start

```bash
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8099
```

Open http://localhost:8099

## REST API

All endpoints read/write `gantt.md`. Use `GANTT_FILE` env var to point to a different file.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/gantt` | All tasks with resolved dates |
| `PUT` | `/api/gantt` | Replace entire chart |
| `PATCH` | `/api/gantt/tasks/{id}` | Update a single task |
| `POST` | `/api/gantt/tasks` | Add a new task |
| `DELETE` | `/api/gantt/tasks/{id}` | Delete a task |
| `GET` | `/api/gantt/raw` | Raw markdown content |
| `PUT` | `/api/gantt/raw` | Replace raw markdown |
| `WS` | `/ws` | WebSocket — receives live task updates |

### Example: move a task

```bash
curl -X PATCH http://localhost:8099/api/gantt/tasks/u_tbo_req \
  -H 'Content-Type: application/json' \
  -d '{"start": "2026-03-26", "end": "2026-04-16"}'
```

### Example: add a task

```bash
curl -X POST http://localhost:8099/api/gantt/tasks \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Code Review",
    "id": "cr1",
    "start": "2026-04-01",
    "end": "2026-04-07",
    "section": "UNIVAR — Truck Building Optimizer [P0]"
  }'
```

## MCP integration

The server exposes an MCP (Model Context Protocol) endpoint at `/mcp/mcp` using streamable HTTP transport. Claude Code or any MCP client can connect to it directly.

### MCP tools

| Tool | Description |
|------|-------------|
| `read_gantt` | Read all tasks with resolved dates |
| `read_gantt_raw` | Read the raw Mermaid markdown |
| `update_task` | Update a single task by ID (partial updates) |
| `add_task` | Add a new task with name, id, dates, section |
| `delete_task` | Delete a task by ID |
| `write_gantt_raw` | Replace the entire Mermaid markdown |

All write tools trigger a live WebSocket broadcast — open browser tabs update instantly.

### Claude Code config

Add to your Claude Code MCP settings:

```json
{
  "mcpServers": {
    "gantt": {
      "type": "streamable-http",
      "url": "http://localhost:8099/mcp/mcp"
    }
  }
}
```

## Files

```
gantt.md          Mermaid source (single source of truth)
main.py           FastAPI backend + WebSocket + MCP mount
mcp_tools.py      MCP tool definitions (fastmcp)
parser.py         Mermaid gantt parser/serializer
static/index.html Interactive UI (Frappe Gantt)
requirements.txt  Python dependencies
```
