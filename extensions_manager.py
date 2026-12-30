#!/usr/bin/env python3
"""Settings, Rules, and Skills/Plugins/Extensions manager (with Antigravity PC sync)."""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid


def _get_app_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


SCRIPT_DIR = _get_app_dir()
SETTINGS_PATH = os.path.join(SCRIPT_DIR, "settings.json")
RULES_PATH = os.path.join(SCRIPT_DIR, "rules.json")
EXTENSIONS_PATH = os.path.join(SCRIPT_DIR, "extensions.json")

MAX_ITEM_CONTENT_CHARS = 24000
MAX_RULE_CONTEXT_CHARS = 6000
MAX_EXT_CONTEXT_CHARS = 8000

VALID_KINDS = ("skill", "plugin", "extension")
VALID_SOURCES = ("antigravity", "gemini", "claude", "openai", "cursor", "custom", "github")


# ---------------------------------------------------------------------------
# App settings (language, preferences)
# ---------------------------------------------------------------------------

def load_settings() -> dict:
    default = {"language": "vi", "only_ready_models": True}
    if not os.path.isfile(SETTINGS_PATH):
        return default
    try:
        with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            lang = data.get("language", "vi")
            if lang not in {"vi", "en"}:
                lang = "vi"
            return {
                "language": lang,
                "only_ready_models": bool(data.get("only_ready_models", True)),
            }
    except Exception:
        pass
    return default


def save_settings(settings: dict) -> None:
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Rules storage (system rules applied across Chat / Team / Agent)
# ---------------------------------------------------------------------------

def make_rule(name: str = "Rule mới", content: str = "", enabled: bool = True, source: str = "custom") -> dict:
    return {
        "id": uuid.uuid4().hex[:8],
        "name": (name or "Rule").strip(),
        "content": content,
        "enabled": bool(enabled),
        "source": source,
        "updated_at": time.time(),
    }


def load_rules() -> list[dict]:
    if not os.path.isfile(RULES_PATH):
        return []
    try:
        with open(RULES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            out = []
            for item in data:
                if isinstance(item, dict) and item.get("id"):
                    item.setdefault("name", "Rule")
                    item.setdefault("content", "")
                    item.setdefault("enabled", True)
                    item.setdefault("source", "custom")
                    out.append(item)
            return out
    except Exception:
        pass
    return []


def save_rules(rules: list[dict]) -> None:
    try:
        with open(RULES_PATH, "w", encoding="utf-8") as f:
            json.dump(rules, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Extensions / Skills / Plugins storage
# ---------------------------------------------------------------------------

def make_extension_item(
    name: str,
    kind: str = "skill",
    source: str = "custom",
    description: str = "",
    path: str = "",
    version: str = "",
    content: str = "",
    enabled: bool = False,
) -> dict:
    return {
        "id": uuid.uuid4().hex[:10],
        "name": (name or "Unnamed").strip(),
        "kind": kind if kind in VALID_KINDS else "skill",
        "source": source if source in VALID_SOURCES else "custom",
        "description": (description or "").strip(),
        "path": (path or "").strip(),
        "version": (version or "").strip(),
        "content": (content or "")[:MAX_ITEM_CONTENT_CHARS],
        "enabled": bool(enabled),
        "updated_at": time.time(),
    }


def load_extensions() -> list[dict]:
    if not os.path.isfile(EXTENSIONS_PATH):
        return []
    try:
        with open(EXTENSIONS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            out = []
            for item in data:
                if isinstance(item, dict) and item.get("id"):
                    item.setdefault("name", "Item")
                    item.setdefault("kind", "skill")
                    item.setdefault("source", "custom")
                    item.setdefault("description", "")
                    item.setdefault("path", "")
                    item.setdefault("version", "")
                    item.setdefault("content", "")
                    item.setdefault("enabled", False)
                    out.append(item)
            return out
    except Exception:
        pass
    return []


def save_extensions(items: list[dict]) -> None:
    try:
        with open(EXTENSIONS_PATH, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Metadata parsers
# ---------------------------------------------------------------------------

def _read_text_safe(path: str, max_chars: int = MAX_ITEM_CONTENT_CHARS) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read(max_chars)
    except Exception:
        return ""


def _parse_frontmatter(md_text: str) -> tuple[dict[str, str], str]:
    """Parse minimal YAML frontmatter (name, description, version) from SKILL.md."""
    meta: dict[str, str] = {}
    if not md_text.startswith("---"):
        return meta, md_text
    end = md_text.find("\n---", 3)
    if end == -1:
        return meta, md_text
    header = md_text[3:end]
    body = md_text[end + 4 :].lstrip("\r\n")
    for line in header.splitlines():
        m = re.match(r"^\s*([a-zA-Z0-9_-]+)\s*:\s*(.+?)\s*$", line)
        if m:
            k = m.group(1).lower()
            v = m.group(2).strip().strip('"').strip("'")
            meta[k] = v
    return meta, body


def _parse_skill_file(skill_md_path: str, source: str) -> dict | None:
    text = _read_text_safe(skill_md_path)
    if not text.strip():
        return None
    meta, body = _parse_frontmatter(text)
    fallback_name = os.path.basename(os.path.dirname(skill_md_path)) or os.path.splitext(os.path.basename(skill_md_path))[0]
    name = meta.get("name") or fallback_name
    desc = meta.get("description") or ""
    if not desc:
        for ln in body.splitlines():
            s = ln.strip().lstrip("#").strip()
            if s:
                desc = s[:180]
                break
    return make_extension_item(
        name=name,
        kind="skill",
        source=source,
        description=desc[:260],
        path=skill_md_path,
        version=meta.get("version", ""),
        content=text,
        enabled=False,
    )


def _parse_plugin_dir(plugin_dir: str, source: str) -> dict | None:
    pjson_path = os.path.join(plugin_dir, "plugin.json")
    if not os.path.isfile(pjson_path):
        return None
    try:
        with open(pjson_path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
    except Exception:
        data = {}
    name = str(data.get("name") or os.path.basename(plugin_dir))
    desc = str(data.get("description") or "")
    version = str(data.get("version") or "")

    content_parts = [f"Plugin: {name}"]
    if desc:
        content_parts.append(f"Description: {desc}")
    if version:
        content_parts.append(f"Version: {version}")

    # Include plugin rules/AGENTS.md or README.md if present
    for rel in ("rules/AGENTS.md", "AGENTS.md", "README.md"):
        cand = os.path.join(plugin_dir, rel.replace("/", os.sep))
        if os.path.isfile(cand):
            snippet = _read_text_safe(cand, max_chars=8000).strip()
            if snippet:
                content_parts.append(f"\n--- {rel} ---\n{snippet}")
                break

    return make_extension_item(
        name=name,
        kind="plugin",
        source=source,
        description=desc[:260],
        path=plugin_dir,
        version=version,
        content="\n".join(content_parts),
        enabled=False,
    )


def _parse_vscode_extension_dir(ext_dir: str, source: str) -> dict | None:
    pkg_path = os.path.join(ext_dir, "package.json")
    if not os.path.isfile(pkg_path):
        return None
    try:
        with open(pkg_path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
    except Exception:
        return None
    name = str(data.get("displayName") or data.get("name") or os.path.basename(ext_dir))
    if name.startswith("%") and data.get("name"):
        name = str(data.get("name"))
    desc = str(data.get("description") or "")
    if desc.startswith("%"):
        desc = ""
    version = str(data.get("version") or "")
    publisher = str(data.get("publisher") or "")
    meta_lines = [f"Extension: {name}"]
    if publisher:
        meta_lines.append(f"Publisher: {publisher}")
    if version:
        meta_lines.append(f"Version: {version}")
    if desc:
        meta_lines.append(f"Description: {desc}")
    return make_extension_item(
        name=name,
        kind="extension",
        source=source,
        description=desc[:260],
        path=ext_dir,
        version=version,
        content="\n".join(meta_lines),
        enabled=False,
    )


def _scan_skills_root(root_dir: str, source: str) -> list[dict]:
    found: list[dict] = []
    if not os.path.isdir(root_dir):
        return found
    for entry in sorted(os.listdir(root_dir)):
        full = os.path.join(root_dir, entry)
        if os.path.isdir(full):
            sk = os.path.join(full, "SKILL.md")
            if os.path.isfile(sk):
                item = _parse_skill_file(sk, source=source)
                if item:
                    found.append(item)
        elif entry.lower().endswith(".md") and os.path.isfile(full):
            item = _parse_skill_file(full, source=source)
            if item:
                found.append(item)
    return found


def _scan_plugins_root(root_dir: str, source: str) -> list[dict]:
    found: list[dict] = []
    if not os.path.isdir(root_dir):
        return found
    for entry in sorted(os.listdir(root_dir)):
        full = os.path.join(root_dir, entry)
        if not os.path.isdir(full):
            continue
        p_item = _parse_plugin_dir(full, source=source)
        if p_item:
            found.append(p_item)
        # Also detect skills bundled inside plugin/skills/*
        nested_skills = os.path.join(full, "skills")
        if os.path.isdir(nested_skills):
            found.extend(_scan_skills_root(nested_skills, source=source))
    return found


def _scan_extensions_root(root_dir: str, source: str) -> list[dict]:
    found: list[dict] = []
    if not os.path.isdir(root_dir):
        return found
    for entry in sorted(os.listdir(root_dir)):
        full = os.path.join(root_dir, entry)
        if not os.path.isdir(full):
            continue
        ext_item = _parse_vscode_extension_dir(full, source=source)
        if ext_item:
            found.append(ext_item)
    return found


# ---------------------------------------------------------------------------
# PC & provider library scanners
# ---------------------------------------------------------------------------

def _user_home() -> str:
    return os.path.expanduser("~")


def scan_antigravity_pc() -> list[dict]:
    """Read-only scan of Antigravity skills, plugins, and extensions on this PC."""
    home = _user_home()
    found: list[dict] = []

    skill_roots = [
        os.path.join(home, ".gemini", "antigravity", "builtin", "skills"),
        os.path.join(home, ".gemini", "config", "skills"),
        os.path.join(home, ".gemini", "antigravity", "skills"),
    ]
    for sr in skill_roots:
        found.extend(_scan_skills_root(sr, source="antigravity"))

    plugin_roots = [
        os.path.join(home, ".gemini", "config", "plugins"),
        os.path.join(home, ".gemini", "antigravity", "plugins"),
    ]
    for pr in plugin_roots:
        found.extend(_scan_plugins_root(pr, source="antigravity"))

    ext_roots = [
        os.path.join(home, ".antigravity", "extensions"),
        os.path.join(home, ".gemini", "antigravity", "extensions"),
        os.path.join(home, ".vscode", "extensions"),
    ]
    seen_ext_paths: set[str] = set()
    for er in ext_roots:
        if er in seen_ext_paths:
            continue
        seen_ext_paths.add(er)
        found.extend(_scan_extensions_root(er, source="antigravity"))

    return found


def scan_provider_library(provider: str) -> list[dict]:
    """Scan local standard directories for gemini, claude, openai (codex), or cursor."""
    home = _user_home()
    p = (provider or "").lower().strip()
    found: list[dict] = []

    if p == "gemini":
        found.extend(_scan_skills_root(os.path.join(home, ".gemini", "skills"), "gemini"))
        found.extend(_scan_skills_root(os.path.join(home, ".gemini", "config", "skills"), "gemini"))
        found.extend(_scan_plugins_root(os.path.join(home, ".gemini", "extensions"), "gemini"))
        g_md = os.path.join(home, ".gemini", "GEMINI.md")
        if os.path.isfile(g_md):
            found.append(make_extension_item(
                name="GEMINI.md (Global)",
                kind="skill",
                source="gemini",
                description="Global Gemini instructions",
                path=g_md,
                content=_read_text_safe(g_md),
            ))
    elif p == "claude":
        found.extend(_scan_skills_root(os.path.join(home, ".claude", "skills"), "claude"))
        found.extend(_scan_skills_root(os.path.join(home, ".claude", "commands"), "claude"))
        found.extend(_scan_plugins_root(os.path.join(home, ".claude", "plugins"), "claude"))
        c_md = os.path.join(home, ".claude", "CLAUDE.md")
        if os.path.isfile(c_md):
            found.append(make_extension_item(
                name="CLAUDE.md (Global)",
                kind="skill",
                source="claude",
                description="Global Claude instructions",
                path=c_md,
                content=_read_text_safe(c_md),
            ))
    elif p == "openai":
        found.extend(_scan_skills_root(os.path.join(home, ".codex", "skills"), "openai"))
        found.extend(_scan_skills_root(os.path.join(home, ".agents", "skills"), "openai"))
        found.extend(_scan_plugins_root(os.path.join(home, ".codex", "plugins"), "openai"))
        a_md = os.path.join(home, ".codex", "AGENTS.md")
        if os.path.isfile(a_md):
            found.append(make_extension_item(
                name="AGENTS.md (Codex Global)",
                kind="skill",
                source="openai",
                description="Global OpenAI Codex instructions",
                path=a_md,
                content=_read_text_safe(a_md),
            ))
    elif p == "cursor":
        found.extend(_scan_skills_root(os.path.join(home, ".cursor", "skills"), "cursor"))
        found.extend(_scan_skills_root(os.path.join(home, ".cursor", "rules"), "cursor"))
        found.extend(_scan_extensions_root(os.path.join(home, ".cursor", "extensions"), "cursor"))

    return found


def merge_scanned_items(existing: list[dict], scanned: list[dict]) -> tuple[list[dict], int, int, int]:
    """Merge scanned items into existing list, preserving user's enabled toggle."""
    by_key: dict[tuple[str, str, str], dict] = {}
    for item in existing:
        k = (item.get("kind", ""), item.get("name", "").lower(), os.path.normcase(item.get("path", "")))
        by_key[k] = item

    added = 0
    updated = 0
    for sc in scanned:
        k = (sc.get("kind", ""), sc.get("name", "").lower(), os.path.normcase(sc.get("path", "")))
        if k in by_key:
            old = by_key[k]
            old["description"] = sc.get("description") or old.get("description", "")
            old["version"] = sc.get("version") or old.get("version", "")
            old["content"] = sc.get("content") or old.get("content", "")
            old["updated_at"] = time.time()
            updated += 1
        else:
            existing.append(sc)
            by_key[k] = sc
            added += 1

    return existing, added, updated, len(scanned)


# ---------------------------------------------------------------------------
# Manual import (local file/folder, GitHub/raw URL) & update/export helpers
# ---------------------------------------------------------------------------

def import_from_local_path(target_path: str, kind: str = "skill", source: str = "custom") -> list[dict]:
    if not target_path or not os.path.exists(target_path):
        raise FileNotFoundError(f"Path not found: {target_path}")

    if os.path.isfile(target_path):
        base = os.path.basename(target_path)
        if base.lower() == "plugin.json":
            item = _parse_plugin_dir(os.path.dirname(target_path), source=source)
            return [item] if item else []
        if base.lower() == "package.json":
            item = _parse_vscode_extension_dir(os.path.dirname(target_path), source=source)
            return [item] if item else []
        text = _read_text_safe(target_path)
        meta, body = _parse_frontmatter(text)
        name = meta.get("name") or os.path.splitext(base)[0]
        desc = meta.get("description") or ""
        if not desc:
            for ln in body.splitlines():
                s = ln.strip().lstrip("#").strip()
                if s:
                    desc = s[:180]
                    break
        return [make_extension_item(
            name=name,
            kind=kind,
            source=source,
            description=desc,
            path=target_path,
            version=meta.get("version", ""),
            content=text,
            enabled=True,
        )]

    # Directory import
    p_item = _parse_plugin_dir(target_path, source=source)
    if p_item:
        items = [p_item]
        nested = os.path.join(target_path, "skills")
        if os.path.isdir(nested):
            items.extend(_scan_skills_root(nested, source=source))
        return items

    sk = os.path.join(target_path, "SKILL.md")
    if os.path.isfile(sk):
        item = _parse_skill_file(sk, source=source)
        return [item] if item else []

    pkg = os.path.join(target_path, "package.json")
    if os.path.isfile(pkg):
        item = _parse_vscode_extension_dir(target_path, source=source)
        return [item] if item else []

    # Try scanning child skills/plugins
    multi = _scan_skills_root(target_path, source=source)
    if multi:
        return multi
    raise ValueError("No SKILL.md, plugin.json, package.json, or .md files found in selected folder.")


def _to_raw_github_urls(url: str) -> list[str]:
    u = (url or "").strip()
    if "raw.githubusercontent.com" in u:
        return [u]
    blob = re.match(r"^https?://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$", u)
    if blob:
        owner, repo, branch, path = blob.groups()
        return [f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"]
    tree = re.match(r"^https?://github\.com/([^/]+)/([^/]+)/tree/([^/]+)/(.+)$", u)
    if tree:
        owner, repo, branch, path = tree.groups()
        p = path.rstrip("/")
        return [
            f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{p}/SKILL.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{p}/plugin.json",
            f"https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{p}/README.md",
        ]
    repo_m = re.match(r"^https?://github\.com/([^/]+)/([^/#?]+?)(?:\.git)?/?$", u)
    if repo_m:
        owner, repo = repo_m.groups()
        return [
            f"https://raw.githubusercontent.com/{owner}/{repo}/main/SKILL.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/main/plugin.json",
            f"https://raw.githubusercontent.com/{owner}/{repo}/main/AGENTS.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/main/README.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/master/SKILL.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/master/README.md",
        ]
    return [u]


def _fetch_url_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "AI-with-API-Desktop/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def import_from_url(url: str, kind: str = "skill", source: str = "github") -> dict:
    candidates = _to_raw_github_urls(url)
    last_err = ""
    for cand in candidates:
        try:
            text = _fetch_url_text(cand)
            if not text.strip():
                continue
            fname = os.path.basename(cand.split("?", 1)[0]) or "imported"
            if fname.lower().endswith(".json"):
                try:
                    data = json.loads(text)
                    name = str(data.get("name") or fname)
                    desc = str(data.get("description") or "")
                    version = str(data.get("version") or "")
                except Exception:
                    name, desc, version = fname, "", ""
                inferred_kind = "plugin" if fname.lower() == "plugin.json" else kind
            else:
                meta, body = _parse_frontmatter(text)
                name = meta.get("name") or os.path.splitext(fname)[0]
                if name.lower() in {"skill", "readme", "agents"}:
                    parts = [p for p in cand.split("/") if p]
                    if len(parts) >= 2:
                        name = parts[-2]
                desc = meta.get("description") or ""
                if not desc:
                    for ln in body.splitlines():
                        s = ln.strip().lstrip("#").strip()
                        if s:
                            desc = s[:180]
                            break
                version = meta.get("version", "")
                inferred_kind = kind
            return make_extension_item(
                name=name,
                kind=inferred_kind,
                source=source,
                description=desc,
                path=cand,
                version=version,
                content=text,
                enabled=True,
            )
        except Exception as e:
            last_err = str(e)
    raise RuntimeError(last_err or "Failed to download from URL.")


def refresh_item_from_source(item: dict) -> dict:
    """Re-read content/metadata of a single item from its local path or URL."""
    path = (item.get("path") or "").strip()
    if not path:
        raise ValueError("Item has no source path or URL.")
    if path.startswith("http://") or path.startswith("https://"):
        fresh = import_from_url(path, kind=item.get("kind", "skill"), source=item.get("source", "github"))
    else:
        imported = import_from_local_path(path, kind=item.get("kind", "skill"), source=item.get("source", "custom"))
        if not imported:
            raise ValueError("No data read from source path.")
        fresh = imported[0]

    item["description"] = fresh.get("description") or item.get("description", "")
    item["version"] = fresh.get("version") or item.get("version", "")
    item["content"] = fresh.get("content") or item.get("content", "")
    item["updated_at"] = time.time()
    return item


def _slugify(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "-", (name or "skill").strip().lower()).strip("-")
    return s or "custom-skill"


def get_antigravity_skill_dest(name: str) -> str:
    slug = _slugify(name)
    return os.path.join(_user_home(), ".gemini", "config", "skills", slug, "SKILL.md")


def push_skill_to_antigravity(item: dict) -> str:
    """Write a skill item into ~/.gemini/config/skills/<slug>/SKILL.md."""
    dest = get_antigravity_skill_dest(item.get("name", "custom-skill"))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    content = (item.get("content") or "").strip()
    if not content.startswith("---"):
        name = item.get("name") or "custom-skill"
        desc = (item.get("description") or f"Custom skill: {name}").replace("\n", " ")
        content = f"---\nname: {_slugify(name)}\ndescription: {desc}\n---\n\n{content}\n"
    with open(dest, "w", encoding="utf-8") as f:
        f.write(content)
    return dest


# ---------------------------------------------------------------------------
# System prompt builder for Rules + active Skills/Plugins
# ---------------------------------------------------------------------------

def build_system_context(rules: list[dict], extensions: list[dict]) -> str:
    blocks: list[str] = []

    active_rules = [r for r in rules if r.get("enabled") and (r.get("content") or "").strip()]
    if active_rules:
        r_lines = ["=== USER RULES ==="]
        used = 0
        for r in active_rules:
            chunk = f"[{r.get('name', 'Rule')}]\n{r['content'].strip()}"
            if used + len(chunk) > MAX_RULE_CONTEXT_CHARS:
                r_lines.append("... (rules truncated to fit context limit)")
                break
            r_lines.append(chunk)
            used += len(chunk)
        blocks.append("\n\n".join(r_lines))

    active_exts = [e for e in extensions if e.get("enabled") and (e.get("content") or "").strip()]
    if active_exts:
        e_lines = ["=== ACTIVE SKILLS & PLUGINS ==="]
        used = 0
        for e in active_exts:
            text = e["content"].strip()
            if len(text) > 2500:
                text = text[:2500] + "\n... (truncated)"
            chunk = f"[{e.get('kind', 'skill').upper()}: {e.get('name', 'Item')} ({e.get('source', 'custom')})]\n{text}"
            if used + len(chunk) > MAX_EXT_CONTEXT_CHARS:
                e_lines.append("... (skills/plugins truncated to fit context limit)")
                break
            e_lines.append(chunk)
            used += len(chunk)
        blocks.append("\n\n".join(e_lines))

    return "\n\n".join(blocks)
