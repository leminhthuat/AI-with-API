#!/usr/bin/env python3
"""Backend engine for AI with API: multi-API profiles, Leader/Helper team, and Agent tools."""

import gzip
import http.client
import io
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zlib


class RequestCancelledError(Exception):
    """Raised when an active HTTP request or subprocess is cancelled by the user."""


class CancelController:
    """Thread-safe controller that immediately aborts active HTTP sockets and subprocesses."""

    def __init__(self) -> None:
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._conns: set[http.client.HTTPConnection] = set()
        self._procs: set[subprocess.Popen] = set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()

    def register_conn(self, conn: http.client.HTTPConnection) -> None:
        with self._lock:
            cancelled = self._event.is_set()
            if not cancelled:
                self._conns.add(conn)
        if cancelled:
            self._abort_conn(conn)

    def unregister_conn(self, conn: http.client.HTTPConnection) -> None:
        with self._lock:
            self._conns.discard(conn)

    def register_proc(self, proc: subprocess.Popen) -> None:
        with self._lock:
            cancelled = self._event.is_set()
            if not cancelled:
                self._procs.add(proc)
        if cancelled:
            self._abort_proc(proc)

    def unregister_proc(self, proc: subprocess.Popen) -> None:
        with self._lock:
            self._procs.discard(proc)

    @staticmethod
    def _abort_conn(conn: http.client.HTTPConnection) -> None:
        try:
            sock = getattr(conn, "sock", None)
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass
                try:
                    sock.close()
                except Exception:
                    pass
        finally:
            try:
                conn.close()
            except Exception:
                pass

    @staticmethod
    def _abort_proc(proc: subprocess.Popen) -> None:
        try:
            if proc.poll() is None:
                proc.kill()
        except Exception:
            pass

    def cancel(self) -> None:
        self._event.set()
        with self._lock:
            conns = list(self._conns)
            procs = list(self._procs)
            self._conns.clear()
            self._procs.clear()
        for c in conns:
            self._abort_conn(c)
        for p in procs:
            self._abort_proc(p)


def get_app_dir() -> str:
    """Return persistent directory next to AI with API.exe when frozen, or script folder."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


SCRIPT_DIR = get_app_dir()
ENV_PATH = os.path.join(SCRIPT_DIR, ".env")
PROVIDERS_PATH = os.path.join(SCRIPT_DIR, "providers.json")
TEAM_PATH = os.path.join(SCRIPT_DIR, "team.json")

DEFAULT_BASE_URL = "https://api.openai.com/v1"

PRESET_PROVIDERS: list[tuple[str, str]] = [
    ("OpenAI", "https://api.openai.com/v1"),
    ("DeepSeek", "https://api.deepseek.com"),
    ("OpenRouter", "https://openrouter.ai/api/v1"),
    ("Gemini", "https://generativelanguage.googleapis.com/v1beta/openai"),
    ("Groq", "https://api.groq.com/openai/v1"),
    ("Together", "https://api.together.xyz/v1"),
    ("Mistral", "https://api.mistral.ai/v1"),
    ("NVIDIA", "https://integrate.api.nvidia.com/v1"),
    ("xAI", "https://api.x.ai/v1"),
    ("Ollama", "http://localhost:11434/v1"),
    ("LM Studio", "http://localhost:1234/v1"),
]

MODEL_TYPES: list[tuple[str, str, str]] = [
    # (key, label_vi, label_en)
    ("general", "Đa năng (General)", "General"),
    ("reasoning", "Suy luận sâu (Reasoning)", "Reasoning"),
    ("coding", "Lập trình (Coding)", "Coding"),
    ("fast", "Nhanh / Nhẹ (Fast)", "Fast / Light"),
    ("vision", "Hình ảnh (Vision)", "Vision"),
    ("research", "Nghiên cứu (Research)", "Research"),
]


def model_type_label(key: str, lang: str = "vi") -> str:
    idx = 2 if lang == "en" else 1
    for item in MODEL_TYPES:
        if item[0] == key:
            return item[idx]
    return MODEL_TYPES[0][idx]


def model_type_from_label(label: str) -> str:
    lbl = (label or "").strip()
    for key, vi_l, en_l in MODEL_TYPES:
        if lbl in {key, vi_l, en_l}:
            return key
    return "general"

SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "dist",
    "build",
    ".idea",
    ".vscode",
    ".attachments",
}

SENSITIVE_TOOLS = {"write_file", "edit_file", "run_command"}


def normalize_base_url(url: str) -> str:
    u = (url or "").strip().rstrip("/")
    if u.endswith("/chat/completions"):
        u = u[: -len("/chat/completions")].rstrip("/")
    return u


def is_local_base_url(url: str) -> bool:
    u = (url or "").lower()
    return "localhost" in u or "127.0.0.1" in u or "0.0.0.0" in u


def short_endpoint_label(url: str) -> str:
    u = normalize_base_url(url)
    if not u:
        return "Chưa chọn Base URL"
    cleaned = re.sub(r"^https?://", "", u)
    return cleaned if len(cleaned) <= 34 else cleaned[:33] + "…"


def load_dotenv(path: str = ENV_PATH) -> None:
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


def save_env_values(updates: dict[str, str], path: str = ENV_PATH) -> None:
    existing_lines: list[str] = []
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            for ln in f:
                stripped = ln.strip()
                if any(stripped.startswith(f"{k}=") for k in updates):
                    continue
                existing_lines.append(ln)
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(existing_lines)
        if existing_lines and not existing_lines[-1].endswith("\n"):
            f.write("\n")
        for k, v in updates.items():
            f.write(f"{k}={v}\n")
    for k, v in updates.items():
        os.environ[k] = v


# ---------------------------------------------------------------------------
# Multi-API profiles storage
# ---------------------------------------------------------------------------

def make_profile(
    name: str = "API mới",
    base_url: str = DEFAULT_BASE_URL,
    api_key: str = "",
    default_model: str = "",
    models: list[str] | None = None,
) -> dict:
    return {
        "id": uuid.uuid4().hex[:8],
        "name": name.strip() or "API mới",
        "base_url": normalize_base_url(base_url),
        "api_key": api_key.strip(),
        "default_model": default_model.strip(),
        "models": list(models or []),
        "verified_models": [],
        "unavailable_models": [],
    }


def is_profile_configured(profile: dict | None) -> bool:
    if not profile:
        return False
    url = normalize_base_url(profile.get("base_url", ""))
    if not url:
        return False
    return bool((profile.get("api_key") or "").strip()) or is_local_base_url(url)


def load_profiles() -> list[dict]:
    load_dotenv(ENV_PATH)
    profiles: list[dict] = []
    if os.path.isfile(PROVIDERS_PATH):
        try:
            with open(PROVIDERS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("id"):
                        item.setdefault("name", "API")
                        item["base_url"] = normalize_base_url(item.get("base_url", ""))
                        item.setdefault("api_key", "")
                        item.setdefault("default_model", "")
                        item.setdefault("models", [])
                        item.setdefault("verified_models", [])
                        item.setdefault("unavailable_models", [])
                        profiles.append(item)
        except Exception:
            pass

    if not profiles:
        env_key = os.environ.get("AI_API_KEY", "").strip()
        env_url = normalize_base_url(os.environ.get("AI_BASE_URL", DEFAULT_BASE_URL))
        env_model = os.environ.get("AI_MODEL", "").strip()
        if env_key or (env_url and is_local_base_url(env_url)):
            p = make_profile(
                name="API mặc định",
                base_url=env_url,
                api_key=env_key,
                default_model=env_model,
            )
            profiles.append(p)
            save_profiles(profiles)
    return profiles


def save_profiles(profiles: list[dict]) -> None:
    try:
        with open(PROVIDERS_PATH, "w", encoding="utf-8") as f:
            json.dump(profiles, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def load_team_config() -> dict:
    default = {
        "enabled": False,
        "leader": {"profile_id": "", "model": "", "model_type": "reasoning"},
        "helpers": [],  # [{id, profile_id, model, model_type, role, enabled}]
    }
    if not os.path.isfile(TEAM_PATH):
        return default
    try:
        with open(TEAM_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            leader = data.get("leader") if isinstance(data.get("leader"), dict) else {}
            leader.setdefault("profile_id", "")
            leader.setdefault("model", "")
            leader.setdefault("model_type", "reasoning")
            helpers = data.get("helpers") if isinstance(data.get("helpers"), list) else []
            for h in helpers:
                if isinstance(h, dict):
                    h.setdefault("model_type", "general")
            return {
                "enabled": bool(data.get("enabled", False)),
                "leader": leader,
                "helpers": helpers,
            }
    except Exception:
        pass
    return default


def save_team_config(cfg: dict) -> None:
    try:
        with open(TEAM_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# OpenAI-compatible HTTP client
# ---------------------------------------------------------------------------

def _build_headers(api_key: str, json_body: bool = False) -> dict[str, str]:
    headers: dict[str, str] = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AI-with-API/1.0",
        "Accept": "application/json",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if json_body:
        headers["Content-Type"] = "application/json"
    return headers


def _decode_body(raw: bytes, encoding: str) -> bytes:
    enc = (encoding or "").lower()
    if enc == "gzip":
        return gzip.decompress(raw)
    if enc == "deflate":
        try:
            return zlib.decompress(raw)
        except zlib.error:
            return zlib.decompress(raw, -zlib.MAX_WBITS)
    return raw


_SSL_CTX_LOCK = threading.Lock()
_CACHED_SSL_CTX: ssl.SSLContext | None = None


def get_ssl_context() -> ssl.SSLContext:
    """Create a strict TLS context that also loads Windows trusted ROOT CAs (e.g. GlobalSign R46)."""
    global _CACHED_SSL_CTX
    with _SSL_CTX_LOCK:
        if _CACHED_SSL_CTX is not None:
            return _CACHED_SSL_CTX
        ctx = ssl.create_default_context()
        if hasattr(ssl, "enum_certificates"):
            pem_chunks: list[str] = []
            try:
                for cert_bytes, encoding, trust in ssl.enum_certificates("ROOT"):
                    if encoding != "x509_asn":
                        continue
                    if trust is True or (isinstance(trust, set) and "1.3.6.1.5.5.7.3.1" in trust):
                        pem_chunks.append(ssl.DER_cert_to_PEM_cert(cert_bytes))
            except Exception:
                pass
            if pem_chunks:
                try:
                    ctx.load_verify_locations(cadata="".join(pem_chunks))
                except Exception:
                    pass
        _CACHED_SSL_CTX = ctx
        return ctx


def _http_post_json_sync(
    url: str,
    payload: dict,
    headers: dict[str, str],
    timeout: int = 60,
    cancel_ctrl: CancelController | None = None,
    _redirects: int = 0,
) -> dict:
    if cancel_ctrl and cancel_ctrl.is_cancelled():
        raise RequestCancelledError("Cancelled by user.")

    parsed = urllib.parse.urlsplit(url)
    scheme = (parsed.scheme or "https").lower()
    host = parsed.hostname or ""
    port = parsed.port or (443 if scheme == "https" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"

    body_bytes = json.dumps(payload).encode("utf-8")
    req_headers = dict(headers)
    req_headers["Host"] = parsed.netloc
    req_headers["Content-Length"] = str(len(body_bytes))
    req_headers["Connection"] = "close"

    conn: http.client.HTTPConnection
    if scheme == "https":
        conn = http.client.HTTPSConnection(host, port, timeout=timeout, context=get_ssl_context())
    else:
        conn = http.client.HTTPConnection(host, port, timeout=timeout)

    if cancel_ctrl:
        cancel_ctrl.register_conn(conn)

    try:
        conn.request("POST", path, body=body_bytes, headers=req_headers)
        if cancel_ctrl and cancel_ctrl.is_cancelled():
            raise RequestCancelledError("Cancelled by user.")
        resp = conn.getresponse()
        status = resp.status
        raw_resp = resp.read()
        content_enc = resp.getheader("Content-Encoding") or ""
        location = resp.getheader("Location") or ""
    except RequestCancelledError:
        raise
    except Exception as exc:
        if cancel_ctrl and cancel_ctrl.is_cancelled():
            raise RequestCancelledError("Cancelled by user.") from exc
        raise
    finally:
        if cancel_ctrl:
            cancel_ctrl.unregister_conn(conn)
        try:
            conn.close()
        except Exception:
            pass

    if cancel_ctrl and cancel_ctrl.is_cancelled():
        raise RequestCancelledError("Cancelled by user.")

    if status in (301, 302, 303, 307, 308) and location and _redirects < 5:
        next_url = urllib.parse.urljoin(url, location)
        return _http_post_json_sync(next_url, payload, headers, timeout, cancel_ctrl, _redirects + 1)

    decoded = _decode_body(raw_resp, content_enc)
    if status >= 400:
        raise urllib.error.HTTPError(
            url,
            status,
            http.client.responses.get(status, "Error"),
            None,
            io.BytesIO(decoded),
        )
    return json.loads(decoded.decode("utf-8"))


def _http_post_json(
    url: str,
    payload: dict,
    headers: dict[str, str],
    timeout: int = 60,
    cancel_ctrl: CancelController | None = None,
) -> dict:
    if cancel_ctrl is None:
        return _http_post_json_sync(url, payload, headers, timeout=timeout, cancel_ctrl=None)
    if cancel_ctrl.is_cancelled():
        raise RequestCancelledError("Cancelled by user.")

    done = threading.Event()
    box: dict = {}

    def runner() -> None:
        try:
            box["data"] = _http_post_json_sync(url, payload, headers, timeout=timeout, cancel_ctrl=cancel_ctrl)
        except BaseException as exc:
            box["error"] = exc
        finally:
            done.set()

    threading.Thread(target=runner, daemon=True).start()
    while not done.wait(0.1):
        if cancel_ctrl.is_cancelled():
            raise RequestCancelledError("Cancelled by user.")

    if cancel_ctrl.is_cancelled():
        raise RequestCancelledError("Cancelled by user.")
    if "error" in box:
        raise box["error"]
    return box["data"]


def api_get_models(base_url: str, api_key: str) -> list[str]:
    base = normalize_base_url(base_url)
    req = urllib.request.Request(
        url=f"{base}/models",
        headers=_build_headers(api_key),
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30, context=get_ssl_context()) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    items = raw.get("data") if isinstance(raw, dict) else (raw if isinstance(raw, list) else [])
    models = [
        item["id"]
        for item in (items or [])
        if isinstance(item, dict) and item.get("id")
    ]
    return sorted(set(models))


def api_chat(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: str | None = None,
    timeout: int = 60,
    cancel_ctrl: CancelController | None = None,
) -> dict:
    base = normalize_base_url(base_url)
    payload: dict = {
        "model": model,
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice or "auto"
    return _http_post_json(
        url=f"{base}/chat/completions",
        payload=payload,
        headers=_build_headers(api_key, json_body=True),
        timeout=timeout,
        cancel_ctrl=cancel_ctrl,
    )


# ---------------------------------------------------------------------------
# Agent workspace tools (OpenAI function calling schema + executors)
# ---------------------------------------------------------------------------

WORKSPACE_TOOLS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "Liệt kê các file và thư mục con trong thư mục làm việc hiện tại.",
            "parameters": {
                "type": "object",
                "properties": {
                    "subdir": {
                        "type": "string",
                        "description": "Đường dẫn tương đối của thư mục con (để trống nếu là thư mục gốc).",
                    },
                    "max_files": {
                        "type": "integer",
                        "description": "Số file tối đa trả về (mặc định 100).",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_text",
            "description": "Tìm kiếm chuỗi văn bản (không phân biệt hoa thường) trong các file code/văn bản của thư mục làm việc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Từ khóa cần tìm.",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Số dòng kết quả tối đa (mặc định 40).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Đọc nội dung của một file trong thư mục làm việc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Đường dẫn tương đối hoặc tuyệt đối của file.",
                    },
                    "start_line": {
                        "type": "integer",
                        "description": "Dòng bắt đầu (tính từ 1, tùy chọn).",
                    },
                    "end_line": {
                        "type": "integer",
                        "description": "Dòng kết thúc (tính từ 1, tùy chọn).",
                    },
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Tạo mới hoặc ghi đè toàn bộ nội dung một file trong thư mục làm việc. Cần người dùng phê duyệt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Đường dẫn tương đối hoặc tuyệt đối của file cần ghi.",
                    },
                    "content": {
                        "type": "string",
                        "description": "Toàn bộ nội dung mới của file.",
                    },
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Thay thế một đoạn văn bản chính xác trong file hiện có. Cần người dùng phê duyệt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {
                        "type": "string",
                        "description": "Đường dẫn tương đối hoặc tuyệt đối của file cần sửa.",
                    },
                    "target": {
                        "type": "string",
                        "description": "Đoạn văn bản gốc cần tìm (khớp chính xác).",
                    },
                    "replacement": {
                        "type": "string",
                        "description": "Đoạn văn bản mới thay thế.",
                    },
                },
                "required": ["path", "target", "replacement"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_command",
            "description": "Chạy một lệnh PowerShell trong thư mục làm việc (ví dụ: test, build, kiểm tra file). Cần người dùng phê duyệt.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {
                        "type": "string",
                        "description": "Lệnh PowerShell cần chạy.",
                    },
                },
                "required": ["command"],
            },
        },
    },
]


def resolve_workspace_path(workspace: str, path: str) -> str:
    ws_real = os.path.realpath(workspace)
    candidate = path if os.path.isabs(path) else os.path.join(ws_real, path)
    cand_real = os.path.realpath(candidate)
    if os.path.commonpath([ws_real, cand_real]) != ws_real:
        raise ValueError(f"Đường dẫn nằm ngoài thư mục làm việc: {path}")
    return cand_real


def execute_tool(
    workspace: str,
    name: str,
    args: dict,
    cancel_ctrl: CancelController | None = None,
) -> str:
    try:
        if name == "list_files":
            subdir = (args.get("subdir") or "").strip()
            max_files = int(args.get("max_files") or 100)
            target_dir = resolve_workspace_path(workspace, subdir) if subdir else os.path.realpath(workspace)
            if not os.path.isdir(target_dir):
                return f"Lỗi: Không tìm thấy thư mục '{subdir}'."
            results: list[str] = []
            for root_dir, dirs, files in os.walk(target_dir):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for fn in sorted(files):
                    rel = os.path.relpath(os.path.join(root_dir, fn), workspace)
                    results.append(rel)
                    if len(results) >= max_files:
                        break
                if len(results) >= max_files:
                    break
            if not results:
                return "(Thư mục trống)"
            suffix = f"\n... (giới hạn {max_files} file)" if len(results) >= max_files else ""
            return "\n".join(results) + suffix

        if name == "search_text":
            query = str(args.get("query") or "")
            if not query:
                return "Lỗi: Thiếu tham số query."
            q_low = query.lower()
            max_results = int(args.get("max_results") or 40)
            hits: list[str] = []
            ws_real = os.path.realpath(workspace)
            for root_dir, dirs, files in os.walk(ws_real):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                for fn in sorted(files):
                    full = os.path.join(root_dir, fn)
                    try:
                        if os.path.getsize(full) > 500_000:
                            continue
                        with open(full, "rb") as f:
                            raw = f.read()
                        if b"\x00" in raw[:1024]:
                            continue
                        text = raw.decode("utf-8", errors="replace")
                    except OSError:
                        continue
                    rel = os.path.relpath(full, ws_real)
                    for idx, line in enumerate(text.splitlines(), start=1):
                        if q_low in line.lower():
                            hits.append(f"{rel}:{idx}: {line.strip()[:160]}")
                            if len(hits) >= max_results:
                                return "\n".join(hits) + f"\n... (đạt giới hạn {max_results} kết quả)"
            return "\n".join(hits) if hits else f"Không tìm thấy '{query}'."

        if name == "read_file":
            path = str(args.get("path") or "").strip()
            if not path:
                return "Lỗi: Thiếu tham số path."
            full = resolve_workspace_path(workspace, path)
            if not os.path.isfile(full):
                return f"Lỗi: File không tồn tại: {path}"
            with open(full, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            total = len(lines)
            start = max(1, int(args.get("start_line") or 1))
            end = min(total, int(args.get("end_line") or total)) if args.get("end_line") else total
            snippet = "".join(lines[start - 1 : end])
            if len(snippet) > 16000:
                snippet = snippet[:16000] + "\n... (đã cắt bớt do file quá dài)"
            return f"[{path} | dòng {start}-{end}/{total}]\n{snippet}"

        if name == "write_file":
            path = str(args.get("path") or "").strip()
            content = str(args.get("content") or "")
            if not path:
                return "Lỗi: Thiếu tham số path."
            full = resolve_workspace_path(workspace, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(content)
            return f"Đã ghi file '{path}' ({len(content)} ký tự)."

        if name == "edit_file":
            path = str(args.get("path") or "").strip()
            target = str(args.get("target") or "")
            replacement = str(args.get("replacement") or "")
            if not path or not target:
                return "Lỗi: Thiếu tham số path hoặc target."
            full = resolve_workspace_path(workspace, path)
            if not os.path.isfile(full):
                return f"Lỗi: File không tồn tại: {path}"
            with open(full, "r", encoding="utf-8", errors="replace") as f:
                text = f.read()
            count = text.count(target)
            if count == 0:
                return f"Lỗi: Không tìm thấy đoạn target trong '{path}'."
            new_text = text.replace(target, replacement)
            with open(full, "w", encoding="utf-8") as f:
                f.write(new_text)
            return f"Đã sửa file '{path}' (thay thế {count} vị trí)."

        if name == "run_command":
            command = str(args.get("command") or "").strip()
            if not command:
                return "Lỗi: Thiếu tham số command."
            if cancel_ctrl and cancel_ctrl.is_cancelled():
                raise RequestCancelledError("Cancelled by user.")
            proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", command],
                cwd=os.path.realpath(workspace),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if cancel_ctrl:
                cancel_ctrl.register_proc(proc)
            try:
                stdout_s, stderr_s = proc.communicate(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
                stdout_s, stderr_s = proc.communicate()
                return "Lỗi: Lệnh chạy quá thời gian 60s và đã bị dừng."
            finally:
                if cancel_ctrl:
                    cancel_ctrl.unregister_proc(proc)
            if cancel_ctrl and cancel_ctrl.is_cancelled():
                raise RequestCancelledError("Cancelled by user.")
            out = (stdout_s or "").strip()
            err = (stderr_s or "").strip()
            parts = [f"Exit code: {proc.returncode}"]
            if out:
                parts.append(f"STDOUT:\n{out[:8000]}")
            if err:
                parts.append(f"STDERR:\n{err[:4000]}")
            return "\n".join(parts)

        return f"Lỗi: Tool không được hỗ trợ: {name}"
    except RequestCancelledError:
        raise
    except Exception as e:
        return f"Lỗi khi chạy {name}: {e}"


# ---------------------------------------------------------------------------
# Smart chat-model filtering & optional live availability probe
# ---------------------------------------------------------------------------

_NON_CHAT_PATTERNS = re.compile(
    r"("
    r"embed(ding)?|bge-reranker|reranker|rerank|nemoretriever|nvclip|nv-embed|"
    r"whisper|(?<![a-z])stt(?![a-z])|(?<![a-z])tts(?![a-z])|orpheus|transcribe|"
    r"native-audio|speech|(?<![a-z])asr(?![a-z])|"
    r"(?<![a-z])ocr(?![a-z])|mineru|paddleocr|surya-ocr|"
    r"business_registration|car_inspection|car_registration|"
    r"prompt-guard|nemoguard|safety-guard|safeguard|moderation|"
    r"video-detector|gliner2-pii|ising-calibration|"
    r"imagen|(?<![a-z])veo(?![a-z])|lyria|dall-e|stable-diffusion|flux|"
    r"-image($|[-/])|/aqa$|^aqa$|^models/aqa$|"
    r"-live($|-)|-hided($|-)|:batch$"
    r")",
    re.IGNORECASE,
)


def is_chat_capable_model(model_id: str) -> bool:
    """Heuristic filter to hide embeddings, OCR, STT/TTS, guards, image-gen, and batch-only models."""
    m = (model_id or "").strip()
    if not m:
        return False
    return _NON_CHAT_PATTERNS.search(m) is None


def filter_ready_models(profile: dict | None, only_ready: bool = True) -> list[str]:
    """Return display list of models for a profile, optionally hiding non-chat and known-failing models."""
    if not profile:
        return []
    raw_models = [m for m in (profile.get("models") or []) if m]
    if not only_ready:
        return raw_models
    unavailable = set(profile.get("unavailable_models") or [])
    verified = set(profile.get("verified_models") or [])

    ready_verified: list[str] = []
    ready_other: list[str] = []
    for m in raw_models:
        if m in unavailable:
            continue
        if m in verified:
            ready_verified.append(m)
            continue
        if is_chat_capable_model(m):
            ready_other.append(m)
    return ready_verified + ready_other


def probe_single_model(
    base_url: str,
    api_key: str,
    model: str,
    timeout: int = 8,
    cancel_ctrl: CancelController | None = None,
) -> str:
    """Probe one model with a minimal 1-token chat request.

    Returns: 'ok', 'unavailable', 'cancelled', or 'unknown' (timeout/429/5xx).
    """
    if cancel_ctrl and cancel_ctrl.is_cancelled():
        return "cancelled"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "hi"}],
        "max_tokens": 1,
    }
    url = f"{normalize_base_url(base_url)}/chat/completions"
    try:
        _http_post_json(
            url=url,
            payload=payload,
            headers=_build_headers(api_key, json_body=True),
            timeout=timeout,
            cancel_ctrl=cancel_ctrl,
        )
        return "ok"
    except RequestCancelledError:
        return "cancelled"
    except urllib.error.HTTPError as e:
        if e.code in (400, 403, 404, 405, 410, 422):
            return "unavailable"
        return "unknown"
    except Exception:
        return "unknown"


# ---------------------------------------------------------------------------
# Leader delegation plan parsing
# ---------------------------------------------------------------------------

def parse_delegation_plan(text: str) -> dict | None:
    """Extract JSON plan {"strategy": ..., "tasks": [...]} from Leader output."""
    if not text:
        return None
    raw = text.strip()
    candidates = [raw]
    for m in re.finditer(r"```(?:json)?\s*([\s\S]*?)```", raw):
        candidates.insert(0, m.group(1).strip())
    brace = re.search(r"(\{[\s\S]*\})", raw)
    if brace:
        candidates.append(brace.group(1).strip())

    for cand in candidates:
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict) and ("tasks" in obj or "strategy" in obj):
                return obj
        except Exception:
            continue
    return None
