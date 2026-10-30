import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest, CollectorRegistry
from pydantic import BaseModel, Field

# Create a separate registry to avoid conflicts with the default registry
registry = CollectorRegistry()

app = FastAPI(title="Open Jhonny MCP Server")

HTTP_REQUESTS = Counter(
    "mcp_server_http_requests_total",
    "Total HTTP requests to the MCP server",
    labelnames=("method", "path", "status"),
    registry=registry,
)
HTTP_REQUEST_LATENCY = Histogram(
    "mcp_server_http_request_duration_seconds",
    "HTTP request latency for the MCP server",
    labelnames=("method", "path"),
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0),
    registry=registry,
)
TOOL_CALLS = Counter(
    "mcp_server_tool_calls_total",
    "Total tool calls processed by the MCP server",
    labelnames=("tool", "status"),
    registry=registry,
)
TOOL_LATENCY = Histogram(
    "mcp_server_tool_call_duration_seconds",
    "Tool-call latency for the MCP server",
    labelnames=("tool"),
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0),
    registry=registry,
)

# Security: Restrict file access to base directory
BASE_DIR = Path(os.getenv("MCP_BASE_DIR", os.path.expanduser("~"))).resolve()


class ToolCallRequest(BaseModel):
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class ToolResponse(BaseModel):
    ok: bool
    tool: str
    result: Any


def _validate_path(requested_path: str) -> Path:
    """Validate that requested path is within BASE_DIR to prevent directory traversal."""
    file_path = (BASE_DIR / requested_path).expanduser().resolve()
    if not str(file_path).startswith(str(BASE_DIR)):
        raise PermissionError(f"Access denied: path outside allowed directory")
    return file_path


def _list_dir(path: str) -> list[str]:
    root = _validate_path(path)
    if not root.exists():
        raise FileNotFoundError(f"Path not found: {path}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {path}")
    return sorted(p.name for p in root.iterdir())


def _read_file(path: str) -> str:
    file_path = _validate_path(path)
    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    # 10MB file size limit to prevent memory exhaustion
    if file_path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError(f"File too large (max 10MB): {path}")
    return file_path.read_text(encoding="utf-8")


def _get_time() -> dict[str, str]:
    now = datetime.now(timezone.utc)
    return {
        "utc": now.isoformat(),
        "timezone": "UTC",
    }


TOOLS: dict[str, Any] = {
    "list_directory": _list_dir,
    "read_file": _read_file,
    "get_time": _get_time,
}


@app.middleware("http")
async def monitor_http_requests(request: Request, call_next):
    start = datetime.now(timezone.utc)
    response = await call_next(request)
    elapsed = (datetime.now(timezone.utc) - start).total_seconds()
    path = request.url.path
    method = request.method
    HTTP_REQUESTS.labels(method=method, path=path, status=str(response.status_code)).inc()
    HTTP_REQUEST_LATENCY.labels(method=method, path=path).observe(elapsed)
    return response


@app.get("/metrics")
def metrics() -> Response:
    return Response(content=generate_latest(registry), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "mcp-server"}


@app.get("/tools")
def list_tools() -> dict[str, list[str]]:
    return {"tools": sorted(TOOLS.keys())}


@app.post("/tools/call")
def call_tool(request: ToolCallRequest) -> ToolResponse:
    # Whitelist tool names to prevent injection
    allowed_tools = {"list_directory", "read_file", "get_time"}
    if request.tool not in allowed_tools:
        TOOL_CALLS.labels(tool=request.tool, status="not_found").inc()
        raise HTTPException(status_code=404, detail=f"Tool '{request.tool}' not found")

    tool_fn = TOOLS.get(request.tool)
    if tool_fn is None:
        TOOL_CALLS.labels(tool=request.tool, status="not_found").inc()
        raise HTTPException(status_code=404, detail=f"Tool '{request.tool}' not found")

    started_at = datetime.now(timezone.utc)
    try:
        result = tool_fn(**request.args)
        TOOL_CALLS.labels(tool=request.tool, status="success").inc()
        return ToolResponse(ok=True, tool=request.tool, result=result)
    except (FileNotFoundError, NotADirectoryError, PermissionError, ValueError) as exc:
        TOOL_CALLS.labels(tool=request.tool, status="error").inc()
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # pragma: no cover - keeps the tool call user-friendly
        TOOL_CALLS.labels(tool=request.tool, status="internal_error").inc()
        raise HTTPException(status_code=500, detail="Internal server error") from exc
    finally:
        TOOL_LATENCY.labels(tool=request.tool).observe((datetime.now(timezone.utc) - started_at).total_seconds())


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="0.0.0.0", port=int(os.getenv("PORT", "8080")), reload=False)
