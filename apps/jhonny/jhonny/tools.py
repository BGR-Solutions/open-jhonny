"""Ferramentas do Jhonny. Cada ferramenta é uma função Python simples + um schema
no formato de function calling do Ollama. Para adicionar uma nova, escreva a
função e registre-a em TOOLS e TOOL_SPECS."""

import os
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from zoneinfo import ZoneInfo

WORKSPACE = Path(os.getenv("JHONNY_WORKSPACE", "/workspace")).resolve()
MAX_READ_BYTES = int(os.getenv("JHONNY_MAX_READ_BYTES", str(64 * 1024)))


def _safe_path(path: str) -> Path:
    resolved = (WORKSPACE / (path or ".")).resolve()
    if not resolved.is_relative_to(WORKSPACE):
        raise PermissionError("Acesso negado: caminho fora do workspace")
    return resolved


def get_time() -> dict[str, str]:
    tz_name = os.getenv("TZ", "UTC")
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz_name, tz = "UTC", ZoneInfo("UTC")
    return {"now": datetime.now(tz).isoformat(timespec="seconds"), "timezone": tz_name}


def list_directory(path: str = ".") -> list[str]:
    root = _safe_path(path)
    if not root.is_dir():
        raise NotADirectoryError(f"Não é um diretório: {path}")
    return sorted(p.name + ("/" if p.is_dir() else "") for p in root.iterdir())


def read_file(path: str) -> str:
    file_path = _safe_path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")
    with file_path.open("rb") as fh:
        data = fh.read(MAX_READ_BYTES + 1)
    text = data[:MAX_READ_BYTES].decode("utf-8", errors="replace")
    if len(data) > MAX_READ_BYTES:
        text += f"\n...[truncado em {MAX_READ_BYTES} bytes]"
    return text


TOOLS: dict[str, Callable[..., Any]] = {
    "get_time": get_time,
    "list_directory": list_directory,
    "read_file": read_file,
}


def _spec(name: str, description: str, properties: dict | None = None, required: list[str] | None = None) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties or {}, "required": required or []},
        },
    }


TOOL_SPECS = [
    _spec("get_time", "Retorna a data e hora atuais."),
    _spec(
        "list_directory",
        "Lista arquivos e pastas dentro do workspace do usuário.",
        {"path": {"type": "string", "description": "Caminho relativo ao workspace. Use '.' para a raiz."}},
    ),
    _spec(
        "read_file",
        "Lê um arquivo de texto do workspace do usuário.",
        {"path": {"type": "string", "description": "Caminho relativo ao workspace."}},
        ["path"],
    ),
]
