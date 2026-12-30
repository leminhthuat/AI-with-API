#!/usr/bin/env python3
"""AI Web Accounts hub for signing in to major AI platforms when users have no API key yet."""

import json
import os
import shutil
import subprocess
import sys
import urllib.request
import uuid
import webbrowser

from agent_engine import get_app_dir, api_get_models

ACCOUNTS_PATH = os.path.join(get_app_dir(), "accounts.json")

DEFAULT_WEB_PLATFORMS: list[dict] = [
    {
        "id": "chatgpt",
        "name": "ChatGPT (OpenAI)",
        "category": "general",
        "login_url": "https://chatgpt.com/",
        "api_key_url": "https://platform.openai.com/api-keys",
        "base_url": "https://api.openai.com/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "gemini",
        "name": "Google Gemini",
        "category": "general",
        "login_url": "https://gemini.google.com/",
        "api_key_url": "https://aistudio.google.com/app/apikey",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "claude",
        "name": "Claude (Anthropic)",
        "category": "coding",
        "login_url": "https://claude.ai/",
        "api_key_url": "https://console.anthropic.com/settings/keys",
        "base_url": "https://openrouter.ai/api/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "deepseek",
        "name": "DeepSeek Chat",
        "category": "reasoning",
        "login_url": "https://chat.deepseek.com/",
        "api_key_url": "https://platform.deepseek.com/api_keys",
        "base_url": "https://api.deepseek.com",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "grok",
        "name": "Grok (xAI)",
        "category": "general",
        "login_url": "https://grok.com/",
        "api_key_url": "https://console.x.ai/",
        "base_url": "https://api.x.ai/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "perplexity",
        "name": "Perplexity AI",
        "category": "research",
        "login_url": "https://www.perplexity.ai/",
        "api_key_url": "https://www.perplexity.ai/settings/api",
        "base_url": "https://api.perplexity.ai",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "copilot",
        "name": "Microsoft Copilot",
        "category": "general",
        "login_url": "https://copilot.microsoft.com/",
        "api_key_url": "",
        "base_url": "",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "mistral",
        "name": "Mistral Le Chat",
        "category": "coding",
        "login_url": "https://chat.mistral.ai/",
        "api_key_url": "https://console.mistral.ai/api-keys/",
        "base_url": "https://api.mistral.ai/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "qwen",
        "name": "Qwen Chat",
        "category": "general",
        "login_url": "https://chat.qwen.ai/",
        "api_key_url": "https://dashscope.console.aliyun.com/",
        "base_url": "",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "kimi",
        "name": "Kimi (Moonshot)",
        "category": "research",
        "login_url": "https://kimi.moonshot.cn/",
        "api_key_url": "https://platform.moonshot.cn/console/api-keys",
        "base_url": "https://api.moonshot.cn/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "poe",
        "name": "Poe (Multi-AI)",
        "category": "general",
        "login_url": "https://poe.com/",
        "api_key_url": "",
        "base_url": "",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "meta_ai",
        "name": "Meta AI",
        "category": "general",
        "login_url": "https://www.meta.ai/",
        "api_key_url": "",
        "base_url": "",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "openrouter",
        "name": "OpenRouter (Free/Paid)",
        "category": "general",
        "login_url": "https://openrouter.ai/chat",
        "api_key_url": "https://openrouter.ai/keys",
        "base_url": "https://openrouter.ai/api/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "groq",
        "name": "Groq Console (Fast)",
        "category": "fast",
        "login_url": "https://console.groq.com/playground",
        "api_key_url": "https://console.groq.com/keys",
        "base_url": "https://api.groq.com/openai/v1",
        "signed_in": False,
        "custom": False,
    },
    {
        "id": "nvidia",
        "name": "NVIDIA NIM",
        "category": "coding",
        "login_url": "https://build.nvidia.com/",
        "api_key_url": "https://build.nvidia.com/settings/api-keys",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "signed_in": False,
        "custom": False,
    },
]

LOCAL_SERVERS: list[tuple[str, str]] = [
    ("Ollama Local", "http://localhost:11434/v1"),
    ("LM Studio Local", "http://localhost:1234/v1"),
]


def load_accounts() -> list[dict]:
    saved_map: dict[str, dict] = {}
    customs: list[dict] = []
    if os.path.isfile(ACCOUNTS_PATH):
        try:
            with open(ACCOUNTS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                for item in data:
                    if not isinstance(item, dict) or not item.get("id"):
                        continue
                    if item.get("custom"):
                        customs.append(item)
                    else:
                        saved_map[item["id"]] = item
        except Exception:
            pass

    result: list[dict] = []
    for base in DEFAULT_WEB_PLATFORMS:
        merged = dict(base)
        if base["id"] in saved_map:
            merged["signed_in"] = bool(saved_map[base["id"]].get("signed_in", False))
            if saved_map[base["id"]].get("note"):
                merged["note"] = saved_map[base["id"]]["note"]
        result.append(merged)
    result.extend(customs)
    return result


def save_accounts(accounts: list[dict]) -> None:
    try:
        with open(ACCOUNTS_PATH, "w", encoding="utf-8") as f:
            json.dump(accounts, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def make_custom_account(name: str, login_url: str, api_key_url: str = "", base_url: str = "") -> dict:
    return {
        "id": f"custom_{uuid.uuid4().hex[:6]}",
        "name": (name or "AI Web").strip(),
        "category": "general",
        "login_url": login_url.strip(),
        "api_key_url": api_key_url.strip(),
        "base_url": base_url.strip(),
        "signed_in": False,
        "custom": True,
    }


def _find_chromium_exe() -> str | None:
    """Locate Edge or Chrome on Windows/macOS/Linux for standalone --app window mode."""
    candidates: list[str] = []
    if os.name == "nt":
        for env in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
            root = os.environ.get(env, "")
            if not root:
                continue
            candidates.append(os.path.join(root, "Microsoft", "Edge", "Application", "msedge.exe"))
            candidates.append(os.path.join(root, "Google", "Chrome", "Application", "chrome.exe"))
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            candidates.append(found)

    for path in candidates:
        if path and os.path.isfile(path):
            return path
    return None


def open_ai_portal(url: str, app_window: bool = True) -> str:
    """Open an AI web login URL in a standalone Edge/Chrome app window, or default browser."""
    u = (url or "").strip()
    if not u:
        return "none"
    if not (u.startswith("http://") or u.startswith("https://")):
        u = "https://" + u

    if app_window:
        exe = _find_chromium_exe()
        if exe:
            try:
                subprocess.Popen(
                    [exe, f"--app={u}", "--new-window"],
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
                )
                return "app_window"
            except Exception:
                pass
    webbrowser.open(u)
    return "browser"


def detect_local_ai_servers() -> list[dict]:
    """Probe localhost Ollama / LM Studio servers (no API key required)."""
    found: list[dict] = []
    for name, base_url in LOCAL_SERVERS:
        try:
            models = api_get_models(base_url, "")
            found.append({
                "name": name,
                "base_url": base_url,
                "models": models,
                "online": True,
            })
        except Exception:
            try:
                req = urllib.request.Request(base_url.rstrip("/").replace("/v1", ""), method="GET")
                with urllib.request.urlopen(req, timeout=1.5):
                    found.append({"name": name, "base_url": base_url, "models": [], "online": True})
            except Exception:
                found.append({"name": name, "base_url": base_url, "models": [], "online": False})
    return found
