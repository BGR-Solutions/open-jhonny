"""Jhonny: agente ReAct mínimo. Conversa com o Ollama via /api/chat usando
function calling nativo e executa as ferramentas locais de tools.py."""

import asyncio
import inspect
import json
import logging
import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from .tools import TOOL_SPECS, TOOLS

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
MODEL = os.getenv("JHONNY_MODEL", "llama3.2:3b")
MAX_STEPS = int(os.getenv("JHONNY_MAX_STEPS", "5"))
KEEP_ALIVE = os.getenv("OLLAMA_KEEP_ALIVE", "5m")
NUM_CTX = int(os.getenv("JHONNY_NUM_CTX", "4096"))
HERE = Path(__file__).parent
SYSTEM_PROMPT = Path(os.getenv("JHONNY_SYSTEM_PROMPT", HERE / "system_prompt.md")).read_text(encoding="utf-8")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {"ts": self.formatTime(record), "level": record.levelname, "logger": record.name, "msg": record.getMessage()}
        entry.update(getattr(record, "extra_fields", {}))
        if record.exc_info:
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False)


_handler = logging.StreamHandler(sys.stdout)
_handler.setFormatter(JsonFormatter())
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), handlers=[_handler], force=True)
log = logging.getLogger("jhonny")


def _log(level: int, msg: str, **fields: Any) -> None:
    log.log(level, msg, extra={"extra_fields": fields})


HTTP_REQUESTS = Counter("jhonny_http_requests_total", "HTTP requests", ("method", "path", "status"))
HTTP_LATENCY = Histogram("jhonny_http_request_duration_seconds", "HTTP latency", ("method", "path"))
LLM_LATENCY = Histogram(
    "jhonny_llm_request_duration_seconds", "Ollama chat latency", buckets=(0.5, 1, 2, 5, 10, 20, 30, 60, 120)
)
TOOL_CALLS = Counter("jhonny_tool_calls_total", "Tool calls", ("tool", "status"))

state: dict[str, Any] = {"model_ready": False, "model_error": None}


async def ensure_model(client: httpx.AsyncClient) -> None:
    """Baixa o modelo no Ollama se ainda não existir (substitui o antigo init-models)."""
    for attempt in range(30):
        try:
            tags = (await client.get(f"{OLLAMA_URL}/api/tags")).json()
            break
        except httpx.HTTPError:
            await asyncio.sleep(2)
    else:
        state["model_error"] = f"Ollama inacessível em {OLLAMA_URL}"
        _log(logging.ERROR, "ollama unreachable", url=OLLAMA_URL)
        return

    names = {m.get("name") for m in tags.get("models", [])} | {m.get("model") for m in tags.get("models", [])}
    if MODEL not in names and f"{MODEL}:latest" not in names:
        _log(logging.INFO, "pulling model", model=MODEL)
        try:
            resp = await client.post(f"{OLLAMA_URL}/api/pull", json={"model": MODEL, "stream": False}, timeout=None)
            resp.raise_for_status()
        except httpx.HTTPError as exc:
            state["model_error"] = f"Falha ao baixar {MODEL}: {exc}"
            _log(logging.ERROR, "model pull failed", model=MODEL, error=str(exc))
            return
    state["model_ready"] = True
    _log(logging.INFO, "model ready", model=MODEL)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=httpx.Timeout(300, connect=5))
    pull_task = asyncio.create_task(ensure_model(app.state.http))
    yield
    pull_task.cancel()
    await app.state.http.aclose()


app = FastAPI(title="Jhonny", version="0.2.0", lifespan=lifespan)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    route = request.scope.get("route")
    path = getattr(route, "path", "unmatched")
    HTTP_REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    HTTP_LATENCY.labels(request.method, path).observe(time.perf_counter() - start)
    return response


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)


class ToolStep(BaseModel):
    tool: str
    args: dict[str, Any]
    ok: bool
    result: Any


class ChatResponse(BaseModel):
    reply: str
    steps: list[ToolStep]


def run_tool(name: str, args: dict[str, Any]) -> tuple[bool, Any]:
    fn = TOOLS.get(name)
    if fn is None:
        TOOL_CALLS.labels(name, "not_found").inc()
        return False, f"Ferramenta desconhecida: {name}"
    allowed = inspect.signature(fn).parameters
    kwargs = {k: v for k, v in (args or {}).items() if k in allowed}
    try:
        result = fn(**kwargs)
        TOOL_CALLS.labels(name, "success").inc()
        return True, result
    except (OSError, ValueError, TypeError) as exc:
        TOOL_CALLS.labels(name, "error").inc()
        return False, str(exc)


async def ollama_chat(client: httpx.AsyncClient, messages: list[dict]) -> dict:
    payload = {
        "model": MODEL,
        "messages": messages,
        "tools": TOOL_SPECS,
        "stream": False,
        "keep_alive": KEEP_ALIVE,
        "options": {"num_ctx": NUM_CTX},
    }
    start = time.perf_counter()
    try:
        resp = await client.post(f"{OLLAMA_URL}/api/chat", json=payload)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        _log(logging.ERROR, "ollama chat failed", error=str(exc))
        raise HTTPException(502, f"Erro ao falar com o Ollama: {exc}") from exc
    finally:
        LLM_LATENCY.observe(time.perf_counter() - start)
    return resp.json()["message"]


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, request: Request) -> ChatResponse:
    if not state["model_ready"]:
        raise HTTPException(503, state["model_error"] or f"Modelo {MODEL} ainda está sendo preparado, aguarde.")

    client: httpx.AsyncClient = request.app.state.http
    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [m.model_dump() for m in req.messages]
    steps: list[ToolStep] = []

    for _ in range(MAX_STEPS):
        msg = await ollama_chat(client, messages)
        calls = msg.get("tool_calls") or []
        if not calls:
            return ChatResponse(reply=msg.get("content", "").strip(), steps=steps)

        messages.append({"role": "assistant", "content": msg.get("content", ""), "tool_calls": calls})
        for call in calls:
            fn = call.get("function", {})
            name, args = fn.get("name", ""), fn.get("arguments") or {}
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    args = {}
            ok, result = run_tool(name, args)
            _log(logging.INFO, "tool call", tool=name, args=args, ok=ok)
            steps.append(ToolStep(tool=name, args=args, ok=ok, result=result))
            content = json.dumps(result if ok else {"error": result}, ensure_ascii=False, default=str)
            messages.append({"role": "tool", "content": content})

    return ChatResponse(reply="Desculpe, precisei de passos demais para essa tarefa. Pode reformular?", steps=steps)


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "model": MODEL, "model_ready": state["model_ready"], "model_error": state["model_error"]}


@app.get("/metrics")
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(HERE / "static" / "index.html")
