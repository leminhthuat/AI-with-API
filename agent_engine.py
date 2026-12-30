#!/usr/bin/env python3
"""Backend engine for AI-with-API: multi-API profiles, Leader/Helper team, and Agent tools."""

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import uuid


def get_app_dir() -> str:
    """Return the data directory beside AI-with-API.exe when frozen, or the script folder."""
    data_dir = os.environ.get("AI_CHAT_DATA_DIR")
    if data_dir:
        return os.path.abspath(data_dir)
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
    headers: dict[str, str] = {}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if json_body:
        headers["Content-Type"] = "application/json"
    return headers


def api_get_models(base_url: str, api_key: str) -> list[str]:
    base = normalize_base_url(base_url)
    req = urllib.request.Request(
        url=f"{base}/models",
        headers=_build_headers(api_key),
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = [item["id"] for item in data.get("data", []) if isinstance(item, dict) and item.get("id")]
    return sorted(set(models))


def api_chat(
    base_url: str,
    api_key: str,
    model: str,
    messages: list[dict],
    tools: list[dict] | None = None,
    tool_choice: str | None = None,
    timeout: int = 120,
) -> dict:
    base = normalize_base_url(base_url)
    payload: dict = {
        "model": model,
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice or "auto"
    req = urllib.request.Request(
        url=f"{base}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers=_build_headers(api_key, json_body=True),
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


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


def execute_tool(workspace: str, name: str, args: dict) -> str:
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
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", command],
                cwd=os.path.realpath(workspace),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            out = (proc.stdout or "").strip()
            err = (proc.stderr or "").strip()
            parts = [f"Exit code: {proc.returncode}"]
            if out:
                parts.append(f"STDOUT:\n{out[:8000]}")
            if err:
                parts.append(f"STDERR:\n{err[:4000]}")
            return "\n".join(parts)

        return f"Lỗi: Tool không được hỗ trợ: {name}"
    except Exception as e:
        return f"Lỗi khi chạy {name}: {e}"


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
