#!/usr/bin/env python3
"""AI with API — Desktop chat & Agent GUI with EN/VI, multi-API, Team, Rules, and Skills/Plugins."""

import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import ctypes
import json
import mimetypes
import os
import queue
import re
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import urllib.error
import uuid

from agent_engine import (
    DEFAULT_BASE_URL,
    MODEL_TYPES,
    PRESET_PROVIDERS,
    SENSITIVE_TOOLS,
    SKIP_DIRS,
    WORKSPACE_TOOLS,
    CancelController,
    RequestCancelledError,
    api_chat,
    api_get_models,
    execute_tool,
    filter_ready_models,
    get_app_dir,
    is_profile_configured,
    load_profiles,
    load_team_config,
    make_profile,
    model_type_from_label,
    model_type_label,
    normalize_base_url,
    parse_delegation_plan,
    probe_single_model,
    save_env_values,
    save_profiles,
    save_team_config,
    short_endpoint_label,
)
from accounts_manager import (
    detect_local_ai_servers,
    load_accounts,
    make_custom_account,
    open_ai_portal,
    save_accounts,
)
from extensions_manager import (
    VALID_KINDS,
    VALID_SOURCES,
    build_system_context,
    get_antigravity_skill_dest,
    import_from_local_path,
    import_from_url,
    load_extensions,
    load_rules,
    load_settings,
    make_rule,
    merge_scanned_items,
    push_skill_to_antigravity,
    refresh_item_from_source,
    save_extensions,
    save_rules,
    save_settings,
    scan_antigravity_pc,
    scan_provider_library,
)
from i18n import tr

SCRIPT_DIR = get_app_dir()
CHATS_PATH = os.path.join(SCRIPT_DIR, "chats.json")
ATTACH_DIR = os.path.join(SCRIPT_DIR, ".attachments")

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
MAX_FILE_CHARS = 12000
MAX_FOLDER_FILES = 40
MAX_FOLDER_TOTAL_CHARS = 24000
MAX_AGENT_STEPS = 12

# Antigravity-inspired dark palette
BG_APP = "#0C0E14"
BG_SIDEBAR = "#11141C"
BG_SIDEBAR_ITEM = "#181C26"
BG_SIDEBAR_HOVER = "#1E2330"
BG_SIDEBAR_ACTIVE = "#252C3D"
BG_TOP = "#11141C"
BG_CHAT = "#0C0E14"
BG_CARD = "#141821"
BG_USER_BUBBLE = "#1A2744"
BORDER_USER = "#2B4170"
BG_AI_BUBBLE = "#141821"
BORDER_AI = "#232938"
BG_TOOL_CARD = "#121620"
BORDER_TOOL = "#2A3245"
BG_PLAN_CARD = "#1A1829"
BORDER_PLAN = "#3C3566"
BG_HELPER_CARD = "#121E24"
BORDER_HELPER = "#224654"
BG_CODE = "#0A0C10"
BG_REASONING = "#10141C"
BG_INPUT = "#151923"
BORDER_SUBTLE = "#1E2432"
BORDER_INPUT = "#2A3142"
BORDER_FOCUS = "#4F8EF7"
BG_ERROR = "#2A1215"
BORDER_ERROR = "#5C2229"
FG_ERROR = "#FCA5A5"
FG_TEXT = "#E6E8EE"
FG_MUTED = "#8B93A7"
FG_DIM = "#5E667A"
FG_CODE = "#A5D6FF"
FG_PLAN = "#C4B5FD"
FG_HELPER = "#5EEAD4"
FG_TOOL = "#FCD34D"
ACCENT = "#4F8EF7"
ACCENT_HOVER = "#3B7DE8"
ACCENT_SOFT = "#1C2E4F"
SUCCESS = "#34D399"
SUCCESS_SOFT = "#122B22"
DANGER_SOFT = "#2B1519"

FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"


def enable_dpi_awareness() -> None:
    """Enable sharp HiDPI rendering on Windows so Vietnamese diacritics stay crisp."""
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def grab_clipboard_image_windows(save_path: str) -> bool:
    """Save clipboard image to save_path on Windows using built-in PowerShell."""
    if os.name != "nt":
        return False
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    ps_path = save_path.replace("'", "''")
    ps_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "Add-Type -AssemblyName System.Drawing; "
        "if ([System.Windows.Forms.Clipboard]::ContainsImage()) { "
        "$img = [System.Windows.Forms.Clipboard]::GetImage(); "
        f"$img.Save('{ps_path}', [System.Drawing.Imaging.ImageFormat]::Png); "
        "Write-Output 'SAVED' "
        "} else { Write-Output 'NONE' }"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-STA", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return "SAVED" in (res.stdout or "") and os.path.isfile(save_path)
    except Exception:
        return False


def encode_image_data_url(path: str) -> str:
    mime, _ = mimetypes.guess_type(path)
    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def read_text_file_safe(path: str, max_chars: int = MAX_FILE_CHARS) -> str:
    try:
        with open(path, "rb") as f:
            raw = f.read(max_chars * 4)
        if b"\x00" in raw[:1024]:
            return "[Binary file — text content skipped]"
        text = raw.decode("utf-8", errors="replace")
        if len(text) > max_chars:
            text = text[:max_chars] + f"\n... (truncated to first {max_chars} chars)"
        return text
    except Exception as e:
        return f"[Cannot read file: {e}]"


def build_folder_context(folder_path: str) -> str:
    rel_files: list[str] = []
    for root_dir, dirs, files in os.walk(folder_path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            full = os.path.join(root_dir, name)
            rel = os.path.relpath(full, folder_path)
            rel_files.append(rel)
            if len(rel_files) >= MAX_FOLDER_FILES:
                break
        if len(rel_files) >= MAX_FOLDER_FILES:
            break

    lines = [f"[Workspace: {folder_path}]", f"File tree (max {MAX_FOLDER_FILES} files):"]
    for rel in rel_files:
        lines.append(f"- {rel}")

    total_chars = 0
    for rel in rel_files:
        if total_chars >= MAX_FOLDER_TOTAL_CHARS:
            lines.append("\n... (reached folder context size limit)")
            break
        ext = os.path.splitext(rel)[1].lower()
        if ext in IMAGE_EXTS:
            continue
        full = os.path.join(folder_path, rel)
        try:
            if os.path.getsize(full) > 200_000:
                continue
        except OSError:
            continue
        snippet = read_text_file_safe(full, max_chars=min(4000, MAX_FOLDER_TOTAL_CHARS - total_chars))
        if snippet.startswith("[Binary file") or snippet.startswith("[Cannot read"):
            continue
        lines.append(f"\n--- {rel} ---\n{snippet}")
        total_chars += len(snippet)

    return "\n".join(lines)


def _insert_formatted_text(widget: tk.Text, content: str, base_tag: str = "body") -> None:
    """Insert content with light markdown styling for code blocks and inline code."""
    parts = re.split(r"(```[\s\S]*?```)", content)
    for part in parts:
        if not part:
            continue
        if part.startswith("```") and part.endswith("```") and len(part) >= 6:
            inner = part[3:-3]
            if "\n" in inner:
                first_line, rest = inner.split("\n", 1)
                if re.fullmatch(r"[a-zA-Z0-9_+#.-]{1,20}", first_line.strip()):
                    inner = rest
            widget.insert(tk.END, inner.rstrip("\n"), ("code_block",))
            widget.insert(tk.END, "\n", (base_tag,))
        else:
            inline_parts = re.split(r"(`[^`\n]+`)", part)
            for ip in inline_parts:
                if not ip:
                    continue
                if ip.startswith("`") and ip.endswith("`") and len(ip) >= 2:
                    widget.insert(tk.END, ip[1:-1], ("inline_code",))
                else:
                    widget.insert(tk.END, ip, (base_tag,))
    if widget.get("end-2c", "end-1c") == "\n":
        widget.delete("end-2c", "end-1c")


def _extract_http_error(err: urllib.error.HTTPError) -> str:
    try:
        body = err.read().decode("utf-8", errors="replace")
    except Exception:
        body = str(err)
    return f"HTTP {err.code}: {body[:1200]}"


class AIChatApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.settings: dict = load_settings()
        self.lang: str = self.settings.get("language", "vi")

        self.root.title(self.t("app_title"))
        self.root.geometry("1220x780")
        self.root.minsize(920, 600)
        self.root.configure(bg=BG_APP)

        # Persistent stores
        self.profiles: list[dict] = load_profiles()
        self.team_config: dict = load_team_config()
        self.rules: list[dict] = load_rules()
        self.extensions: list[dict] = load_extensions()
        self.accounts: list[dict] = load_accounts()
        self.active_profile_id: str = self.profiles[0]["id"] if self.profiles else ""

        self.is_sending = False
        self.stop_event = threading.Event()
        self._run_gen: int = 0
        self._active_cancel: CancelController | None = None
        self._pending_approval_close = None
        self.auto_approve_turn = False
        self._ui_queue: queue.Queue = queue.Queue()
        self.root.after(40, self._drain_ui_queue)
        self.bubble_texts: list[tk.Text] = []
        self.attached_images: list[str] = []
        self.attached_files: list[str] = []
        self.attached_folder: str | None = None

        active_prof = self._get_active_profile()
        self.profile_var = tk.StringVar(value=self._profile_label(active_prof) if active_prof else "")
        self.model_var = tk.StringVar(value=(active_prof.get("default_model") if active_prof else "") or "")
        self.show_reasoning_var = tk.BooleanVar(value=False)
        self.only_ready_var = tk.BooleanVar(value=bool(self.settings.get("only_ready_models", True)))
        self.model_count_var = tk.StringVar(value="")
        self.agent_mode_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value=self.t("status_ready"))
        self.token_summary_var = tk.StringVar(value=self.t("btn_tokens", cur="0", total="0"))
        self.team_btn_var = tk.StringVar(value=self._team_badge_text())
        self.endpoint_badge_var = tk.StringVar(
            value=short_endpoint_label(active_prof.get("base_url", "")) if active_prof else self.t("endpoint_none")
        )

        self.conversations: list[dict] = self._load_conversations()
        if not self.conversations:
            self.conversations.append(self._make_conversation())
        self.active_id: str = self.conversations[0]["id"]

        self.main_container: tk.Frame | None = None
        self._setup_style()
        self._build_context_menu()
        self._build_ui()
        self._refresh_profile_selector()
        self._refresh_sidebar()
        self._render_active_conversation()
        self._update_token_summary()

        if active_prof and is_profile_configured(active_prof):
            if not active_prof.get("models"):
                self.fetch_models(silent=True)
        else:
            self.status_var.set(self.t("status_need_config"))
            self.root.after(250, self.open_settings_dialog)

    def t(self, key: str, **kwargs) -> str:
        return tr(self.lang, key, **kwargs)

    def toggle_language(self) -> None:
        draft = ""
        if hasattr(self, "input_box") and self.input_box.winfo_exists():
            draft = self.input_box.get("1.0", "end-1c")

        self.lang = "en" if self.lang == "vi" else "vi"
        self.settings["language"] = self.lang
        save_settings(self.settings)

        self.root.title(self.t("app_title"))
        self._build_context_menu()
        self._build_ui()
        self._refresh_profile_selector()
        self._refresh_sidebar()
        self._refresh_chips()
        self._render_active_conversation()
        self._update_token_summary()
        self._sync_agent_button_visual()
        self._set_running_state(self.is_sending)
        if draft:
            self.input_box.insert("1.0", draft)
        self.status_var.set(self.t("status_lang_changed"))

    # ------------------------------------------------------------------
    # Profile & Team helpers
    # ------------------------------------------------------------------

    def _profile_label(self, prof: dict | None) -> str:
        if not prof:
            return self.t("endpoint_none")
        return prof.get("name") or "API"

    def _get_profile_by_id(self, pid: str) -> dict | None:
        for p in self.profiles:
            if p.get("id") == pid:
                return p
        return None

    def _get_active_profile(self) -> dict | None:
        prof = self._get_profile_by_id(self.active_profile_id)
        if prof:
            return prof
        if self.profiles:
            self.active_profile_id = self.profiles[0]["id"]
            return self.profiles[0]
        return None

    def _get_enabled_helpers(self) -> list[dict]:
        helpers = []
        for h in self.team_config.get("helpers", []):
            if not h.get("enabled", True):
                continue
            prof = self._get_profile_by_id(h.get("profile_id", ""))
            model = (h.get("model") or "").strip() or (prof.get("default_model", "") if prof else "")
            if prof and is_profile_configured(prof) and model:
                helpers.append({
                    "id": h.get("id") or uuid.uuid4().hex[:6],
                    "profile": prof,
                    "model": model,
                    "model_type": h.get("model_type") or "general",
                    "role": (h.get("role") or "Helper").strip() or "Helper",
                })
        return helpers

    def _get_leader(self) -> tuple[dict | None, str, str]:
        if self.team_config.get("enabled"):
            ld = self.team_config.get("leader") or {}
            prof = self._get_profile_by_id(ld.get("profile_id", ""))
            model = (ld.get("model") or "").strip()
            mtype = ld.get("model_type") or "reasoning"
            if prof and is_profile_configured(prof):
                return prof, (model or prof.get("default_model", "") or self.model_var.get().strip()), mtype
        prof = self._get_active_profile()
        return prof, self.model_var.get().strip(), "general"

    def _team_badge_text(self) -> str:
        if not self.team_config.get("enabled"):
            return self.t("team_btn_off")
        helpers = self._get_enabled_helpers()
        return self.t("team_btn_on", n=len(helpers))

    def _widen_combobox_popdown(self, cb: ttk.Combobox, min_width: int = 38, max_width: int = 86) -> None:
        """Ensure a ttk.Combobox dropdown listbox is wide enough to show full model names."""
        try:
            values = list(cb.cget("values") or [])
            longest = max((len(str(v)) for v in values), default=min_width)
            target = max(min_width, min(max_width, longest + 4))
            popdown = cb.tk.eval(f"ttk::combobox::PopdownWindow {cb}")
            cb.tk.call(f"{popdown}.f.l", "configure", "-width", target)
        except Exception:
            pass

    def _toggle_only_ready(self) -> None:
        self.settings["only_ready_models"] = bool(self.only_ready_var.get())
        save_settings(self.settings)
        self._refresh_profile_selector()

    def _refresh_profile_selector(self) -> None:
        labels = [f"{p['name']} [{p['id'][:4]}]" for p in self.profiles]
        self.profile_combo.configure(values=labels)
        active = self._get_active_profile()
        if active:
            self.profile_var.set(f"{active['name']} [{active['id'][:4]}]")
            all_models = list(active.get("models") or [])
            only_ready = bool(self.only_ready_var.get())
            display = filter_ready_models(active, only_ready=only_ready)
            cur_model = (active.get("default_model") or "").strip()
            if cur_model and cur_model not in display and (not only_ready or cur_model not in set(active.get("unavailable_models") or [])):
                display.insert(0, cur_model)
            self.model_combo.configure(values=display)
            self._widen_combobox_popdown(self.model_combo)
            if cur_model and cur_model in display:
                self.model_var.set(cur_model)
            elif display:
                self.model_var.set(display[0])
            else:
                self.model_var.set(cur_model)
            self.model_count_var.set(self.t("status_model_count", shown=len(display), total=len(all_models)) if all_models else "")
            self.endpoint_badge_var.set(short_endpoint_label(active.get("base_url", "")))
        else:
            self.profile_var.set("")
            self.model_combo.configure(values=[])
            self.model_var.set("")
            self.model_count_var.set("")
            self.endpoint_badge_var.set(self.t("endpoint_none"))
        self.team_btn_var.set(self._team_badge_text())

    def _on_profile_selected(self, _event: tk.Event | None = None) -> None:
        selected = self.profile_var.get()
        for p in self.profiles:
            if selected == f"{p['name']} [{p['id'][:4]}]":
                self.active_profile_id = p["id"]
                self._refresh_profile_selector()
                self.status_var.set(
                    self.t("status_using_api", name=p["name"], endpoint=short_endpoint_label(p["base_url"]))
                )
                if is_profile_configured(p) and not p.get("models"):
                    self.fetch_models(silent=True)
                break

    def _active_system_context(self) -> str:
        return build_system_context(self.rules, self.extensions)

    # ------------------------------------------------------------------
    # Conversations persistence
    # ------------------------------------------------------------------

    def _make_conversation(self, title: str | None = None) -> dict:
        return {
            "id": uuid.uuid4().hex[:10],
            "title": title or self.t("new_chat_title"),
            "updated_at": time.time(),
            "messages": [],
        }

    def _load_conversations(self) -> list[dict]:
        if not os.path.isfile(CHATS_PATH):
            return []
        try:
            with open(CHATS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception:
            pass
        return []

    def _save_conversations(self) -> None:
        try:
            with open(CHATS_PATH, "w", encoding="utf-8") as f:
                json.dump(self.conversations, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _get_active_conversation(self) -> dict:
        for conv in self.conversations:
            if conv["id"] == self.active_id:
                return conv
        conv = self._make_conversation()
        self.conversations.insert(0, conv)
        self.active_id = conv["id"]
        return conv

    # ------------------------------------------------------------------
    # Styling & context menu
    # ------------------------------------------------------------------

    def _setup_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=BG_TOP)
        style.configure("Top.TFrame", background=BG_TOP)
        style.configure("TLabel", background=BG_TOP, foreground=FG_TEXT, font=(FONT_UI, 9))
        style.configure(
            "TCheckbutton",
            background=BG_TOP,
            foreground=FG_MUTED,
            font=(FONT_UI, 9),
            focuscolor=BG_TOP,
        )
        style.map(
            "TCheckbutton",
            background=[("active", BG_TOP)],
            foreground=[("active", FG_TEXT), ("selected", FG_TEXT)],
            indicatorcolor=[("selected", ACCENT), ("!selected", BG_INPUT)],
        )

        style.configure(
            "Dark.TCombobox",
            fieldbackground=BG_INPUT,
            background=BG_SIDEBAR_ITEM,
            foreground=FG_TEXT,
            arrowcolor=FG_MUTED,
            bordercolor=BORDER_INPUT,
            lightcolor=BORDER_INPUT,
            darkcolor=BORDER_INPUT,
            padding=(7, 4),
            font=(FONT_UI, 9),
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", BG_INPUT), ("focus", BG_INPUT)],
            foreground=[("readonly", FG_TEXT), ("focus", FG_TEXT)],
            selectbackground=[("readonly", BG_INPUT), ("focus", ACCENT_SOFT)],
            selectforeground=[("readonly", FG_TEXT), ("focus", FG_TEXT)],
            bordercolor=[("focus", BORDER_FOCUS)],
            arrowcolor=[("active", FG_TEXT)],
        )
        self.root.option_add("*TCombobox*Listbox.background", BG_SIDEBAR_ITEM)
        self.root.option_add("*TCombobox*Listbox.foreground", FG_TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_SOFT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", FG_TEXT)
        self.root.option_add("*TCombobox*Listbox.font", (FONT_UI, 9))

        style.configure(
            "Dark.Vertical.TScrollbar",
            gripcount=0,
            background="#262D3D",
            darkcolor=BG_APP,
            lightcolor=BG_APP,
            troughcolor=BG_APP,
            bordercolor=BG_APP,
            arrowcolor=FG_DIM,
            width=8,
        )
        style.map("Dark.Vertical.TScrollbar", background=[("active", "#3A445C")])

    def _build_context_menu(self) -> None:
        self.active_ctx_widget: tk.Text | None = None
        self.ctx_menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            activebackground=ACCENT_SOFT,
            activeforeground=FG_TEXT,
            borderwidth=1,
            relief=tk.FLAT,
            font=(FONT_UI, 9),
        )
        self.ctx_menu.add_command(label=self.t("ctx_copy"), command=self._ctx_copy_selection)
        self.ctx_menu.add_command(label=self.t("ctx_select_all"), command=self._ctx_select_all)

    def _show_text_ctx_menu(self, event: tk.Event, widget: tk.Text) -> None:
        self.active_ctx_widget = widget
        try:
            self.ctx_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.ctx_menu.grab_release()

    def _ctx_copy_selection(self) -> None:
        w = self.active_ctx_widget
        if not w or not w.winfo_exists():
            return
        try:
            text = w.get(tk.SEL_FIRST, tk.SEL_LAST)
        except tk.TclError:
            text = w.get("1.0", "end-1c")
        if text:
            self._copy_text(text)

    def _ctx_select_all(self) -> None:
        w = self.active_ctx_widget
        if not w or not w.winfo_exists():
            return
        w.tag_add(tk.SEL, "1.0", "end-1c")
        w.mark_set(tk.INSERT, "1.0")
        w.focus_set()

    def _make_flat_btn(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg: str = BG_SIDEBAR_ITEM,
        fg: str = FG_TEXT,
        hover_bg: str = BG_SIDEBAR_HOVER,
        hover_fg: str | None = None,
        font_size: int = 9,
        bold: bool = False,
        padx: int = 10,
        pady: int = 5,
        textvariable: tk.StringVar | None = None,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text if textvariable is None else "",
            textvariable=textvariable,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover_bg,
            activeforeground=hover_fg or fg,
            disabledforeground=FG_DIM,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=(FONT_UI, font_size, "bold" if bold else "normal"),
            padx=padx,
            pady=pady,
            cursor="hand2",
        )
        btn.bind(
            "<Enter>",
            lambda _e: btn.configure(bg=hover_bg, fg=hover_fg or fg) if btn["state"] != tk.DISABLED else None,
        )
        btn.bind(
            "<Leave>",
            lambda _e: btn.configure(bg=bg, fg=fg) if btn["state"] != tk.DISABLED else None,
        )
        return btn

    def _drain_ui_queue(self) -> None:
        try:
            while True:
                fn = self._ui_queue.get_nowait()
                try:
                    fn()
                except Exception:
                    pass
        except queue.Empty:
            pass
        try:
            if self.root.winfo_exists():
                self.root.after(40, self._drain_ui_queue)
        except Exception:
            pass

    def _safe_after(self, fn) -> None:
        """Thread-safe dispatch to the Tkinter main thread via queue."""
        if threading.current_thread() is threading.main_thread():
            try:
                fn()
            except Exception:
                pass
        else:
            self._ui_queue.put(fn)

    # ------------------------------------------------------------------
    # Main UI Layout
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        if self.main_container is not None and self.main_container.winfo_exists():
            self.main_container.destroy()

        container = tk.Frame(self.root, bg=BG_APP)
        container.pack(fill=tk.BOTH, expand=True)
        self.main_container = container

        # --- Sidebar ---
        self.sidebar = tk.Frame(
            container,
            bg=BG_SIDEBAR,
            width=250,
            highlightthickness=1,
            highlightbackground=BORDER_SUBTLE,
        )
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        brand_row = tk.Frame(self.sidebar, bg=BG_SIDEBAR)
        brand_row.pack(fill=tk.X, padx=16, pady=(16, 12))

        tk.Label(brand_row, text="✦", bg=BG_SIDEBAR, fg=ACCENT, font=(FONT_UI, 14, "bold")).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        tk.Label(
            brand_row, text=self.t("app_title"), bg=BG_SIDEBAR, fg=FG_TEXT, font=(FONT_UI, 13, "bold"), anchor="w"
        ).pack(side=tk.LEFT)

        self._make_flat_btn(
            self.sidebar,
            text=self.t("new_chat"),
            command=self.new_chat,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            hover_fg="#FFFFFF",
            font_size=9,
            bold=True,
            pady=8,
        ).pack(fill=tk.X, padx=14, pady=(0, 14))

        tk.Label(
            self.sidebar,
            text=self.t("history_header"),
            bg=BG_SIDEBAR,
            fg=FG_DIM,
            font=(FONT_UI, 8, "bold"),
            anchor="w",
            padx=16,
        ).pack(fill=tk.X, pady=(2, 6))

        self.conv_list_frame = tk.Frame(self.sidebar, bg=BG_SIDEBAR)
        self.conv_list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=2)

        sidebar_footer = tk.Frame(self.sidebar, bg=BG_SIDEBAR)
        sidebar_footer.pack(fill=tk.X, padx=12, pady=(6, 12))

        self._make_flat_btn(
            sidebar_footer,
            text=self.t("btn_team_sidebar"),
            command=self.open_team_dialog,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_PLAN,
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=9,
            pady=6,
        ).pack(fill=tk.X, pady=(0, 5))

        self._make_flat_btn(
            sidebar_footer,
            text=self.t("btn_rules_sidebar"),
            command=self.open_rules_dialog,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TOOL,
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=9,
            pady=6,
        ).pack(fill=tk.X, pady=(0, 5))

        self._make_flat_btn(
            sidebar_footer,
            text=self.t("btn_skills_sidebar"),
            command=self.open_extensions_dialog,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_HELPER,
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=9,
            pady=6,
        ).pack(fill=tk.X, pady=(0, 5))

        self._make_flat_btn(
            sidebar_footer,
            text=self.t("btn_accounts_sidebar"),
            command=self.open_accounts_dialog,
            bg=BG_SIDEBAR_ITEM,
            fg="#93C5FD",
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=9,
            pady=6,
        ).pack(fill=tk.X, pady=(0, 5))

        self._make_flat_btn(
            sidebar_footer,
            text=self.t("btn_apis_sidebar"),
            command=self.open_settings_dialog,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=9,
            pady=6,
        ).pack(fill=tk.X, pady=(0, 5))

        self._make_flat_btn(
            sidebar_footer,
            text=self.t("btn_delete_chat"),
            command=self.delete_active_chat,
            bg=BG_SIDEBAR,
            fg="#F87171",
            hover_bg=DANGER_SOFT,
            hover_fg="#FCA5A5",
            font_size=8,
            pady=5,
        ).pack(fill=tk.X)

        # --- Main pane ---
        main = tk.Frame(container, bg=BG_CHAT)
        main.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Top bar (2 clean rows so the Model picker has plenty of width for full names)
        top = tk.Frame(main, bg=BG_TOP, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        top.pack(fill=tk.X)

        row_top = tk.Frame(top, bg=BG_TOP)
        row_top.pack(fill=tk.X, padx=14, pady=(8, 4))

        # Pack right-side controls first so Model picker expands smoothly in remaining width
        self._make_flat_btn(
            row_top,
            text=self.t("btn_settings"),
            command=self.open_settings_dialog,
            bg=ACCENT_SOFT,
            fg="#93C5FD",
            hover_bg="#243B66",
            hover_fg="#BFDBFE",
            font_size=8,
            bold=True,
            padx=9,
            pady=5,
        ).pack(side=tk.RIGHT)

        self._make_flat_btn(
            row_top,
            text=f"🌐 {self.t('btn_lang')}",
            command=self.toggle_language,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=8,
            bold=True,
            padx=8,
            pady=5,
        ).pack(side=tk.RIGHT, padx=(0, 6))

        self._make_flat_btn(
            row_top,
            text="",
            textvariable=self.token_summary_var,
            command=self.open_token_stats,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_MUTED,
            hover_bg=BG_SIDEBAR_HOVER,
            hover_fg=FG_TEXT,
            font_size=8,
            padx=8,
            pady=5,
        ).pack(side=tk.RIGHT, padx=(0, 8))

        tk.Label(row_top, text=self.t("label_api"), bg=BG_TOP, fg=FG_MUTED, font=(FONT_UI, 8, "bold")).pack(
            side=tk.LEFT, padx=(0, 5)
        )
        self.profile_combo = ttk.Combobox(
            row_top,
            textvariable=self.profile_var,
            values=[],
            width=18,
            state="readonly",
            style="Dark.TCombobox",
            font=(FONT_UI, 9),
        )
        self.profile_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.profile_combo.bind("<<ComboboxSelected>>", self._on_profile_selected)

        tk.Label(row_top, text=self.t("label_model"), bg=BG_TOP, fg=FG_MUTED, font=(FONT_UI, 8, "bold")).pack(
            side=tk.LEFT, padx=(0, 5)
        )
        self.model_combo = ttk.Combobox(
            row_top,
            textvariable=self.model_var,
            values=[],
            width=38,
            style="Dark.TCombobox",
            font=(FONT_UI, 9),
            postcommand=lambda: self._widen_combobox_popdown(self.model_combo),
        )
        self.model_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        self.refresh_btn = self._make_flat_btn(
            row_top,
            text="↻",
            command=lambda: self.fetch_models(silent=False),
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            hover_bg=BG_SIDEBAR_HOVER,
            font_size=10,
            padx=8,
            pady=3,
        )
        self.refresh_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.check_models_btn = self._make_flat_btn(
            row_top,
            text=self.t("btn_check_models"),
            command=self.check_models_live,
            bg=SUCCESS_SOFT,
            fg=SUCCESS,
            hover_bg="#183D30",
            hover_fg="#6EE7B7",
            font_size=8,
            bold=True,
            padx=9,
            pady=5,
        )
        self.check_models_btn.pack(side=tk.LEFT, padx=(0, 10))

        # Second compact row: mode switches & model filter
        row_modes = tk.Frame(top, bg=BG_TOP)
        row_modes.pack(fill=tk.X, padx=14, pady=(0, 7))

        self.agent_btn = tk.Button(
            row_modes,
            text=self.t("agent_off"),
            command=self.toggle_agent_mode,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_MUTED,
            activebackground=BG_SIDEBAR_HOVER,
            activeforeground=FG_TEXT,
            relief=tk.FLAT,
            bd=0,
            font=(FONT_UI, 8, "bold"),
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.agent_btn.pack(side=tk.LEFT, padx=(0, 6))

        self._make_flat_btn(
            row_modes,
            text="",
            textvariable=self.team_btn_var,
            command=self.open_team_dialog,
            bg=BG_PLAN_CARD,
            fg=FG_PLAN,
            hover_bg="#26223D",
            hover_fg="#DDD6FE",
            font_size=8,
            bold=True,
            padx=10,
            pady=4,
        ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Checkbutton(
            row_modes,
            text=self.t("chk_reasoning"),
            variable=self.show_reasoning_var,
            command=self._render_active_conversation,
        ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Checkbutton(
            row_modes,
            text=self.t("chk_only_ready"),
            variable=self.only_ready_var,
            command=self._toggle_only_ready,
        ).pack(side=tk.LEFT)

        tk.Label(
            row_modes,
            textvariable=self.model_count_var,
            bg=BG_TOP,
            fg=FG_DIM,
            font=(FONT_MONO, 8),
        ).pack(side=tk.RIGHT)

        # Scrollable chat area
        chat_wrap = tk.Frame(main, bg=BG_CHAT)
        chat_wrap.pack(fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(chat_wrap, bg=BG_CHAT, highlightthickness=0, bd=0)
        self.scrollbar = ttk.Scrollbar(
            chat_wrap,
            orient=tk.VERTICAL,
            command=self.canvas.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.messages_frame = tk.Frame(self.canvas, bg=BG_CHAT)
        self.canvas_window = self.canvas.create_window((0, 0), window=self.messages_frame, anchor="nw")

        self.messages_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)

        # Composer area
        composer_outer = tk.Frame(main, bg=BG_CHAT)
        composer_outer.pack(fill=tk.X, padx=22, pady=(6, 12))

        composer_card = tk.Frame(
            composer_outer,
            bg=BG_INPUT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
        )
        composer_card.pack(fill=tk.X)
        self.composer_card = composer_card

        self.chips_frame = tk.Frame(composer_card, bg=BG_INPUT)
        self.chips_frame.pack(fill=tk.X, padx=12, pady=(6, 0))

        self.input_box = tk.Text(
            composer_card,
            height=3,
            wrap=tk.WORD,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            selectbackground=ACCENT_SOFT,
            selectforeground=FG_TEXT,
            font=(FONT_UI, 10),
            relief=tk.FLAT,
            bd=0,
            padx=14,
            pady=8,
            spacing1=2,
            spacing2=5,
            spacing3=2,
            undo=True,
            autoseparators=True,
        )
        self.input_box.pack(fill=tk.X, expand=True)
        self.input_box.bind("<Return>", self._on_enter_pressed)
        self.input_box.bind("<Control-v>", self._on_ctrl_v)
        self.input_box.bind("<Control-V>", self._on_ctrl_v)
        self.input_box.bind("<FocusIn>", lambda _e: composer_card.configure(highlightbackground=BORDER_FOCUS))
        self.input_box.bind("<FocusOut>", lambda _e: composer_card.configure(highlightbackground=BORDER_INPUT))
        self.input_box.focus_set()

        toolbar = tk.Frame(composer_card, bg=BG_INPUT)
        toolbar.pack(fill=tk.X, padx=10, pady=(0, 8))

        self._make_flat_btn(
            toolbar,
            text=self.t("composer_paste"),
            command=self.paste_image_from_clipboard,
            bg=BG_INPUT,
            fg=FG_MUTED,
            hover_bg=BG_SIDEBAR_HOVER,
            hover_fg=FG_TEXT,
            font_size=8,
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT, padx=(0, 4))

        self._make_flat_btn(
            toolbar,
            text=self.t("composer_file"),
            command=self.pick_files,
            bg=BG_INPUT,
            fg=FG_MUTED,
            hover_bg=BG_SIDEBAR_HOVER,
            hover_fg=FG_TEXT,
            font_size=8,
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT, padx=(0, 4))

        self._make_flat_btn(
            toolbar,
            text=self.t("composer_folder"),
            command=self.pick_folder,
            bg=BG_INPUT,
            fg=FG_MUTED,
            hover_bg=BG_SIDEBAR_HOVER,
            hover_fg=FG_TEXT,
            font_size=8,
            padx=8,
            pady=4,
        ).pack(side=tk.LEFT)

        self.send_btn = self._make_flat_btn(
            toolbar,
            text=self.t("btn_send"),
            command=self.send_message,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            hover_fg="#FFFFFF",
            font_size=9,
            bold=True,
            padx=16,
            pady=5,
        )
        self.send_btn.pack(side=tk.RIGHT)

        self.stop_btn = self._make_flat_btn(
            toolbar,
            text=self.t("btn_stop"),
            command=self.stop_current_run,
            bg=DANGER_SOFT,
            fg="#FCA5A5",
            hover_bg="#471C22",
            hover_fg="#FFFFFF",
            font_size=9,
            bold=True,
            padx=12,
            pady=5,
        )

        tk.Label(
            toolbar,
            text=self.t("composer_hint"),
            bg=BG_INPUT,
            fg=FG_DIM,
            font=(FONT_UI, 8),
        ).pack(side=tk.RIGHT, padx=(0, 10))

        # Status bar
        status_bar = tk.Frame(main, bg=BG_TOP, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        status_bar.pack(fill=tk.X)

        tk.Label(
            status_bar,
            textvariable=self.status_var,
            anchor="w",
            bg=BG_TOP,
            fg=FG_MUTED,
            font=(FONT_UI, 8),
            padx=16,
            pady=4,
        ).pack(side=tk.LEFT)

        tk.Label(
            status_bar,
            textvariable=self.endpoint_badge_var,
            anchor="e",
            bg=BG_TOP,
            fg=FG_DIM,
            font=(FONT_MONO, 8),
            padx=16,
            pady=4,
        ).pack(side=tk.RIGHT)

    def _sync_agent_button_visual(self) -> None:
        if not hasattr(self, "agent_btn") or not self.agent_btn.winfo_exists():
            return
        if self.agent_mode_var.get():
            self.agent_btn.configure(text=self.t("agent_on"), bg=SUCCESS_SOFT, fg=SUCCESS)
        else:
            self.agent_btn.configure(text=self.t("agent_off"), bg=BG_SIDEBAR_ITEM, fg=FG_MUTED)

    def toggle_agent_mode(self) -> None:
        new_val = not self.agent_mode_var.get()
        self.agent_mode_var.set(new_val)
        self._sync_agent_button_visual()
        if new_val:
            if not self.attached_folder:
                self.status_var.set(self.t("status_agent_on_no_ws"))
            else:
                self.status_var.set(self.t("status_agent_on_ws", folder=os.path.basename(self.attached_folder)))
        else:
            self.status_var.set(self.t("status_agent_off"))

    def _set_running_state(self, running: bool) -> None:
        self.is_sending = running
        if not hasattr(self, "send_btn") or not self.send_btn.winfo_exists():
            return
        if running:
            self.send_btn.configure(state=tk.DISABLED)
            self.stop_btn.pack(side=tk.RIGHT, padx=(0, 6))
        else:
            self.send_btn.configure(state=tk.NORMAL)
            self.stop_btn.pack_forget()

    def _is_run_active(self, run_gen: int, cancel_ctrl: CancelController | None) -> bool:
        if run_gen != self._run_gen:
            return False
        if cancel_ctrl is not None and cancel_ctrl.is_cancelled():
            return False
        return not self.stop_event.is_set()

    def stop_current_run(self) -> None:
        self._run_gen += 1
        self.stop_event.set()
        ctrl = self._active_cancel
        self._active_cancel = None
        if ctrl is not None:
            threading.Thread(target=ctrl.cancel, daemon=True).start()
        closer = self._pending_approval_close
        self._pending_approval_close = None
        if closer is not None:
            try:
                closer()
            except Exception:
                pass
        self._set_running_state(False)
        self.status_var.set(self.t("status_stopped"))

    # ------------------------------------------------------------------
    # Scroll & text sizing
    # ------------------------------------------------------------------

    def _on_frame_configure(self, _event: tk.Event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: tk.Event) -> None:
        self.canvas.itemconfigure(self.canvas_window, width=event.width)
        target_chars = max(36, int((event.width * 0.78) / 7.8))
        for tw in self.bubble_texts:
            if tw.winfo_exists():
                tw.configure(width=target_chars)
                self._resize_text_widget(tw, force_layout=False)

    def _estimate_lines(self, widget: tk.Text, width_chars: int) -> int:
        raw = widget.get("1.0", "end-1c")
        if not raw:
            return 1
        eff_w = max(20, width_chars - 2)
        total = 0
        for line in raw.split("\n"):
            total += max(1, (len(line) + eff_w - 1) // eff_w)
        return max(1, total)

    def _resize_text_widget(self, widget: tk.Text, force_layout: bool = False) -> None:
        if not widget.winfo_exists():
            return
        if force_layout:
            try:
                count = widget.count("1.0", "end-1c", "displaylines")
                lines = int(count[0]) if count else 1
                widget.configure(height=max(1, lines))
                return
            except Exception:
                pass
        try:
            w_chars = int(widget.cget("width"))
        except Exception:
            w_chars = 60
        widget.configure(height=self._estimate_lines(widget, w_chars))

    def _resize_all_bubbles(self) -> None:
        try:
            self.root.update_idletasks()
        except Exception:
            return
        for tw in self.bubble_texts:
            if tw.winfo_exists():
                self._resize_text_widget(tw, force_layout=True)

    def _on_mousewheel(self, event: tk.Event) -> None:
        widget = event.widget
        if widget == self.input_box:
            return
        if widget.winfo_toplevel() != self.root:
            return
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _scroll_to_bottom(self) -> None:
        self.root.update_idletasks()
        self.canvas.yview_moveto(1.0)

    # ------------------------------------------------------------------
    # Attachments
    # ------------------------------------------------------------------

    def _on_ctrl_v(self, _event: tk.Event) -> str | None:
        if self.paste_image_from_clipboard(silent=True):
            return "break"
        return None

    def paste_image_from_clipboard(self, silent: bool = False) -> bool:
        os.makedirs(ATTACH_DIR, exist_ok=True)
        path = os.path.join(ATTACH_DIR, f"paste_{uuid.uuid4().hex[:8]}.png")
        if grab_clipboard_image_windows(path):
            self.attached_images.append(path)
            self._refresh_chips()
            self.status_var.set(self.t("status_pasted_img", name=os.path.basename(path)))
            return True
        if not silent:
            messagebox.showinfo(self.t("no_img_title"), self.t("no_img_body"))
        return False

    def pick_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title=self.t("pick_files_title"),
            filetypes=[
                ("All files", "*.*"),
                ("Images", "*.png;*.jpg;*.jpeg;*.webp;*.gif;*.bmp"),
                ("Code & text", "*.py;*.js;*.ts;*.json;*.md;*.txt;*.html;*.css;*.csv;*.yml;*.yaml"),
            ],
        )
        if not paths:
            return
        for p in paths:
            ext = os.path.splitext(p)[1].lower()
            if ext in IMAGE_EXTS:
                if p not in self.attached_images:
                    self.attached_images.append(p)
            else:
                if p not in self.attached_files:
                    self.attached_files.append(p)
        self._refresh_chips()
        self.status_var.set(self.t("status_attached_files", n=len(paths)))

    def pick_folder(self) -> None:
        folder = filedialog.askdirectory(title=self.t("pick_folder_title"))
        if not folder:
            return
        self.attached_folder = folder
        self._refresh_chips()
        self.status_var.set(self.t("status_workspace", path=folder))

    def _remove_image(self, path: str) -> None:
        self.attached_images = [p for p in self.attached_images if p != path]
        self._refresh_chips()

    def _remove_file(self, path: str) -> None:
        self.attached_files = [p for p in self.attached_files if p != path]
        self._refresh_chips()

    def _clear_folder(self) -> None:
        self.attached_folder = None
        self._refresh_chips()

    def _refresh_chips(self) -> None:
        for w in self.chips_frame.winfo_children():
            w.destroy()

        def make_chip(label: str, bg: str, fg: str, on_remove) -> None:
            chip = tk.Frame(self.chips_frame, bg=bg, padx=8, pady=3)
            chip.pack(side=tk.LEFT, padx=(0, 6), pady=(2, 2))
            tk.Label(chip, text=label, bg=bg, fg=fg, font=(FONT_UI, 8)).pack(side=tk.LEFT)
            tk.Button(
                chip,
                text="×",
                command=on_remove,
                bg=bg,
                fg=fg,
                activebackground=bg,
                activeforeground="#FFFFFF",
                relief=tk.FLAT,
                bd=0,
                font=(FONT_UI, 9, "bold"),
                padx=4,
                pady=0,
                cursor="hand2",
            ).pack(side=tk.LEFT)

        if self.attached_folder:
            make_chip(
                f"📁 {os.path.basename(self.attached_folder) or self.attached_folder}",
                "#2E2514",
                "#FCD34D",
                self._clear_folder,
            )
        for p in self.attached_files:
            make_chip(f"📄 {os.path.basename(p)}", "#1C2540", "#93C5FD", lambda path=p: self._remove_file(path))
        for p in self.attached_images:
            make_chip(f"🖼 {os.path.basename(p)}", "#142D26", "#6EE7B7", lambda path=p: self._remove_image(path))

    # ------------------------------------------------------------------
    # Token stats
    # ------------------------------------------------------------------

    def _conv_token_totals(self, conv: dict) -> tuple[int, int, int]:
        prompt_t = 0
        comp_t = 0
        total_t = 0
        for m in conv.get("messages", []):
            if m.get("role") in {"assistant", "helper", "plan"} and not m.get("error"):
                prompt_t += int(m.get("prompt_tokens") or 0)
                comp_t += int(m.get("completion_tokens") or 0)
                total_t += int(m.get("tokens") or 0)
        return prompt_t, comp_t, total_t

    def _update_token_summary(self) -> None:
        conv = self._get_active_conversation()
        _, _, cur_total = self._conv_token_totals(conv)
        all_total = sum(self._conv_token_totals(c)[2] for c in self.conversations)
        self.token_summary_var.set(self.t("btn_tokens", cur=f"{cur_total:,}", total=f"{all_total:,}"))

    def open_token_stats(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("token_dlg_title"))
        dlg.geometry("470x340")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.configure(bg=BG_CARD)

        cur = self._get_active_conversation()
        cp, cc, ct = self._conv_token_totals(cur)
        ap = sum(self._conv_token_totals(c)[0] for c in self.conversations)
        ac = sum(self._conv_token_totals(c)[1] for c in self.conversations)
        at = sum(self._conv_token_totals(c)[2] for c in self.conversations)

        tk.Label(
            dlg,
            text=self.t("token_dlg_header"),
            bg=BG_CARD,
            fg=FG_TEXT,
            font=(FONT_UI, 12, "bold"),
            anchor="w",
        ).pack(fill=tk.X, padx=22, pady=(18, 10))

        body = self.t(
            "token_dlg_body",
            cp=cp,
            cc=cc,
            ct=ct,
            count=len(self.conversations),
            ap=ap,
            ac=ac,
            at=at,
            apis=len(self.profiles),
            rules=sum(1 for r in self.rules if r.get("enabled")),
            exts=sum(1 for e in self.extensions if e.get("enabled")),
        )
        tk.Label(
            dlg,
            text=body,
            bg=BG_CARD,
            fg=FG_MUTED,
            font=(FONT_MONO, 9),
            justify=tk.LEFT,
            anchor="nw",
            padx=22,
        ).pack(fill=tk.BOTH, expand=True)

        self._make_flat_btn(
            dlg,
            text=self.t("btn_close"),
            command=dlg.destroy,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            bold=True,
            padx=18,
            pady=6,
        ).pack(pady=(6, 16))

    # ------------------------------------------------------------------
    # Sidebar & conversation switching
    # ------------------------------------------------------------------

    def _on_enter_pressed(self, event: tk.Event) -> str | None:
        if event.state & 0x0001:
            return None
        self.send_message()
        return "break"

    def _refresh_sidebar(self) -> None:
        for w in self.conv_list_frame.winfo_children():
            w.destroy()

        for conv in self.conversations:
            is_active = conv["id"] == self.active_id
            title = conv.get("title") or self.t("new_chat_title")
            if len(title) > 25:
                title = title[:24] + "…"
            btn = tk.Button(
                self.conv_list_frame,
                text=title,
                anchor="w",
                padx=12,
                pady=8,
                relief=tk.FLAT,
                bd=0,
                highlightthickness=0,
                font=(FONT_UI, 9, "bold" if is_active else "normal"),
                bg=BG_SIDEBAR_ACTIVE if is_active else BG_SIDEBAR,
                fg=FG_TEXT if is_active else FG_MUTED,
                activebackground=BG_SIDEBAR_HOVER,
                activeforeground=FG_TEXT,
                cursor="hand2",
                command=lambda cid=conv["id"]: self.select_chat(cid),
            )
            if not is_active:
                btn.bind("<Enter>", lambda _e, b=btn: b.configure(bg=BG_SIDEBAR_HOVER, fg=FG_TEXT))
                btn.bind("<Leave>", lambda _e, b=btn: b.configure(bg=BG_SIDEBAR, fg=FG_MUTED))
            btn.pack(fill=tk.X, pady=2)

    def new_chat(self) -> None:
        if self.is_sending:
            return
        conv = self._make_conversation()
        self.conversations.insert(0, conv)
        self.active_id = conv["id"]
        self._save_conversations()
        self._refresh_sidebar()
        self._render_active_conversation()
        self._update_token_summary()
        self.input_box.focus_set()

    def select_chat(self, conv_id: str) -> None:
        if self.is_sending or conv_id == self.active_id:
            return
        self.active_id = conv_id
        self._refresh_sidebar()
        self._render_active_conversation()
        self._update_token_summary()

    def delete_active_chat(self) -> None:
        if self.is_sending:
            return
        self.conversations = [c for c in self.conversations if c["id"] != self.active_id]
        if not self.conversations:
            self.conversations.append(self._make_conversation())
        self.active_id = self.conversations[0]["id"]
        self._save_conversations()
        self._refresh_sidebar()
        self._render_active_conversation()
        self._update_token_summary()

    # ------------------------------------------------------------------
    # Rendering messages & cards
    # ------------------------------------------------------------------

    def _render_active_conversation(self) -> None:
        for w in self.messages_frame.winfo_children():
            w.destroy()
        self.bubble_texts.clear()

        conv = self._get_active_conversation()
        msgs = conv.get("messages", [])
        if not msgs:
            empty_wrap = tk.Frame(self.messages_frame, bg=BG_CHAT)
            empty_wrap.pack(fill=tk.X, pady=(100, 40))

            tk.Label(empty_wrap, text="✦", bg=BG_CHAT, fg=ACCENT, font=(FONT_UI, 28, "bold")).pack()
            tk.Label(
                empty_wrap, text=self.t("app_title"), bg=BG_CHAT, fg=FG_TEXT, font=(FONT_UI, 18, "bold"), pady=6
            ).pack()
            tk.Label(
                empty_wrap,
                text=self.t("empty_subtitle"),
                bg=BG_CHAT,
                fg=FG_MUTED,
                font=(FONT_UI, 10),
                justify=tk.CENTER,
                pady=4,
            ).pack()
            return

        for msg in msgs:
            self._add_bubble(msg)
        self._resize_all_bubbles()
        self._scroll_to_bottom()

    def _copy_text(self, text: str, btn: tk.Button | None = None) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.status_var.set(self.t("status_copied"))
        if btn is not None and btn.winfo_exists():
            orig_text = btn.cget("text")
            orig_fg = btn.cget("fg")
            btn.configure(text=self.t("btn_copied"), fg=SUCCESS)
            self.root.after(
                1400,
                lambda: btn.configure(text=orig_text, fg=orig_fg) if btn.winfo_exists() else None,
            )

    def _create_selectable_text(
        self,
        parent: tk.Widget,
        content: str,
        bg: str,
        fg: str,
        font_size: int = 10,
        italic: bool = False,
        markdown: bool = True,
        mono: bool = False,
        width_chars: int = 72,
    ) -> tk.Text:
        if mono:
            font_spec = (FONT_MONO, font_size)
        else:
            font_spec = (FONT_UI, font_size, "italic") if italic else (FONT_UI, font_size)

        tw = tk.Text(
            parent,
            wrap=tk.WORD,
            bg=bg,
            fg=fg,
            font=font_spec,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            selectbackground=ACCENT_SOFT,
            selectforeground="#FFFFFF",
            cursor="xterm",
            spacing1=2,
            spacing2=5,
            spacing3=2,
            width=width_chars,
            height=1,
            padx=2,
            pady=2,
        )
        tw.tag_configure("body", font=font_spec, foreground=fg, spacing1=2, spacing2=5, spacing3=2)
        tw.tag_configure(
            "code_block",
            font=(FONT_MONO, max(9, font_size - 1)),
            foreground=FG_CODE,
            background=BG_CODE,
            lmargin1=10,
            lmargin2=10,
            rmargin=10,
            spacing1=4,
            spacing2=3,
            spacing3=4,
        )
        tw.tag_configure(
            "inline_code",
            font=(FONT_MONO, max(9, font_size - 1)),
            foreground=FG_CODE,
            background=BG_CODE,
        )

        if markdown:
            _insert_formatted_text(tw, content, base_tag="body")
        else:
            tw.insert(tk.END, content, ("body",))

        def on_key(event: tk.Event) -> str | None:
            ctrl = bool(event.state & 0x0004)
            key = event.keysym.lower()
            if ctrl and key in {"c", "a"}:
                return None
            if key in {
                "left", "right", "up", "down", "home", "end",
                "prior", "next", "shift_l", "shift_r", "control_l", "control_r",
            }:
                return None
            return "break"

        tw.bind("<Key>", on_key)
        tw.bind("<Button-3>", lambda e, w=tw: self._show_text_ctx_menu(e, w))
        tw.bind("<Button-1>", lambda _e, w=tw: w.focus_set())

        self._resize_text_widget(tw, force_layout=False)
        self.bubble_texts.append(tw)
        return tw

    def _add_card(
        self,
        title: str,
        title_fg: str,
        content: str,
        bg: str,
        border: str,
        fg: str = FG_TEXT,
        side: str = tk.LEFT,
        badge: str = "",
        markdown: bool = True,
        mono: bool = False,
        font_size: int = 10,
        reasoning: str = "",
    ) -> None:
        canvas_w = max(self.canvas.winfo_width(), 760)
        width_chars = max(36, int((canvas_w * 0.78) / 7.8))

        row = tk.Frame(self.messages_frame, bg=BG_CHAT)
        row.pack(fill=tk.X, padx=22, pady=6)

        bubble = tk.Frame(
            row,
            bg=bg,
            highlightthickness=1,
            highlightbackground=border,
            padx=15,
            pady=10,
        )
        bubble.pack(side=side, anchor="e" if side == tk.RIGHT else "w")

        header = tk.Frame(bubble, bg=bg)
        header.pack(fill=tk.X, pady=(0, 5))

        tk.Label(header, text=title, bg=bg, fg=title_fg, font=(FONT_UI, 9, "bold")).pack(side=tk.LEFT)
        if badge:
            tk.Label(header, text=f"  •  {badge}", bg=bg, fg=FG_DIM, font=(FONT_UI, 8)).pack(side=tk.LEFT)

        copy_btn = tk.Button(
            header,
            text=self.t("btn_copy"),
            bg=bg,
            fg=FG_MUTED,
            activebackground=BG_SIDEBAR_HOVER,
            activeforeground=FG_TEXT,
            relief=tk.FLAT,
            bd=0,
            font=(FONT_UI, 8),
            padx=7,
            pady=1,
            cursor="hand2",
        )
        copy_btn.configure(command=lambda t=content, b=copy_btn: self._copy_text(t, b))
        copy_btn.pack(side=tk.RIGHT, padx=(16, 0))

        if self.show_reasoning_var.get() and reasoning:
            r_box = tk.Frame(
                bubble,
                bg=BG_REASONING,
                highlightthickness=1,
                highlightbackground=BORDER_SUBTLE,
                padx=10,
                pady=7,
            )
            r_box.pack(fill=tk.X, pady=(2, 7))
            tk.Label(
                r_box,
                text=self.t("label_reasoning"),
                bg=BG_REASONING,
                fg=FG_DIM,
                font=(FONT_UI, 8, "bold"),
                anchor="w",
            ).pack(fill=tk.X, pady=(0, 2))
            r_tw = self._create_selectable_text(
                r_box,
                reasoning,
                bg=BG_REASONING,
                fg=FG_MUTED,
                font_size=9,
                italic=True,
                markdown=False,
                width_chars=max(32, width_chars - 4),
            )
            r_tw.pack(anchor="w")

        tw = self._create_selectable_text(
            bubble,
            content,
            bg=bg,
            fg=fg,
            font_size=font_size,
            markdown=markdown,
            mono=mono,
            width_chars=min(width_chars, max(24, min(68, len(content) + 4))) if side == tk.RIGHT else width_chars,
        )
        tw.pack(anchor="w")

    def _add_bubble(self, msg: dict) -> None:
        role = msg.get("role", "assistant")
        content = msg.get("content", "")
        is_error = bool(msg.get("error"))
        tokens = msg.get("tokens")
        badge = ""
        if tokens:
            pt = msg.get("prompt_tokens")
            ct = msg.get("completion_tokens")
            badge = f"{tokens:,} tok" + (f" ({pt:,} in / {ct:,} out)" if pt is not None and ct is not None else "")

        if role == "user":
            self._add_card(
                title=self.t("role_you"),
                title_fg="#93C5FD",
                content=content,
                bg=BG_USER_BUBBLE,
                border=BORDER_USER,
                side=tk.RIGHT,
                markdown=False,
            )
        elif role == "plan":
            self._add_card(
                title=self.t("role_leader_plan", model=msg.get("model") or "Leader"),
                title_fg=FG_PLAN,
                badge=badge,
                content=content,
                bg=BG_PLAN_CARD,
                border=BORDER_PLAN,
                fg="#DDD6FE",
                font_size=9,
                markdown=False,
            )
        elif role == "helper":
            mtype = msg.get("model_type") or ""
            type_tag = f" [{model_type_label(mtype, self.lang)}]" if mtype else ""
            self._add_card(
                title=f"⚡ {msg.get('helper_role') or 'Helper'}{type_tag} ({msg.get('model') or ''})",
                title_fg=FG_HELPER,
                badge=badge,
                content=content,
                bg=BG_HELPER_CARD,
                border=BORDER_HELPER,
                font_size=9,
                markdown=True,
            )
        elif role == "tool":
            status = msg.get("status", "ok")
            t_fg = FG_ERROR if status in {"denied", "error"} else FG_TOOL
            self._add_card(
                title=f"🔧 Tool: {msg.get('tool_name', 'tool')}",
                title_fg=t_fg,
                badge=msg.get("summary", ""),
                content=content,
                bg=BG_TOOL_CARD,
                border=BORDER_TOOL,
                fg=FG_MUTED,
                font_size=9,
                markdown=False,
                mono=True,
            )
        elif is_error:
            self._add_card(
                title=self.t("role_error"),
                title_fg=FG_ERROR,
                content=content,
                bg=BG_ERROR,
                border=BORDER_ERROR,
                fg=FG_ERROR,
                font_size=9,
                markdown=False,
            )
        else:
            model_label = msg.get("model") or self.model_var.get().strip() or "AI"
            self._add_card(
                title=f"✦  {model_label}",
                title_fg=ACCENT,
                badge=badge,
                content=content,
                bg=BG_AI_BUBBLE,
                border=BORDER_AI,
                reasoning=msg.get("reasoning") or "",
                markdown=True,
            )

    def _append_msg_live(self, conv_id: str, msg: dict) -> None:
        conv = next((c for c in self.conversations if c["id"] == conv_id), None)
        if conv is not None:
            conv["messages"].append(msg)
            conv["updated_at"] = time.time()
            self._save_conversations()
            self._update_token_summary()
            if conv_id == self.active_id:
                prev_len = len(self.bubble_texts)
                self._add_bubble(msg)
                new_widgets = self.bubble_texts[prev_len:]
                if new_widgets:
                    try:
                        self.root.update_idletasks()
                    except Exception:
                        pass
                    for tw in new_widgets:
                        if tw.winfo_exists():
                            self._resize_text_widget(tw, force_layout=True)
                self._scroll_to_bottom()

    # ------------------------------------------------------------------
    # Multi-API Manager dialog
    # ------------------------------------------------------------------

    def open_settings_dialog(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("settings_title"))
        dlg.geometry("790x545")
        dlg.minsize(710, 485)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=BG_CARD)

        working: list[dict] = [json.loads(json.dumps(p)) for p in self.profiles]
        if not working:
            working.append(make_profile(name="API 1", base_url=DEFAULT_BASE_URL))
        selected_idx = [0]
        if self.active_profile_id:
            for i, p in enumerate(working):
                if p["id"] == self.active_profile_id:
                    selected_idx[0] = i
                    break

        tk.Label(
            dlg, text=self.t("settings_header"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold"), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(16, 2))
        tk.Label(
            dlg, text=self.t("settings_sub"), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(0, 12))

        body = tk.Frame(dlg, bg=BG_CARD)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        left = tk.Frame(body, bg=BG_SIDEBAR, width=210, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))
        left.pack_propagate(False)

        listbox = tk.Listbox(
            left,
            bg=BG_SIDEBAR,
            fg=FG_TEXT,
            selectbackground=ACCENT_SOFT,
            selectforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=(FONT_UI, 9),
            activestyle="none",
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        l_btns = tk.Frame(left, bg=BG_SIDEBAR)
        l_btns.pack(fill=tk.X, padx=6, pady=(0, 8))

        right = tk.Frame(body, bg=BG_CARD)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        name_var = tk.StringVar()
        key_var = tk.StringVar()
        url_var = tk.StringVar()
        model_var = tk.StringVar()
        show_key = tk.BooleanVar(value=False)
        preview_var = tk.StringVar()
        fetch_status_var = tk.StringVar(value="")

        def make_label(text: str) -> None:
            tk.Label(right, text=text, bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="w").pack(
                fill=tk.X, pady=(6, 3)
            )

        make_label(self.t("settings_name"))
        name_entry = tk.Entry(
            right,
            textvariable=name_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            highlightcolor=BORDER_FOCUS,
            font=(FONT_UI, 10),
        )
        name_entry.pack(fill=tk.X, ipady=5)

        make_label(self.t("settings_key"))
        key_row = tk.Frame(right, bg=BG_CARD)
        key_row.pack(fill=tk.X)
        key_entry = tk.Entry(
            key_row,
            textvariable=key_var,
            show="•",
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            highlightcolor=BORDER_FOCUS,
            font=(FONT_MONO, 10),
        )
        key_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5, padx=(0, 8))

        def toggle_eye() -> None:
            show_key.set(not show_key.get())
            key_entry.configure(show="" if show_key.get() else "•")
            eye_btn.configure(text=self.t("btn_hide") if show_key.get() else self.t("btn_show"))

        eye_btn = self._make_flat_btn(
            key_row, text=self.t("btn_show"), command=toggle_eye, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, font_size=8, padx=10, pady=5
        )
        eye_btn.pack(side=tk.RIGHT)

        make_label(self.t("settings_url"))
        ttk.Combobox(
            right,
            textvariable=url_var,
            values=[u for _, u in PRESET_PROVIDERS],
            style="Dark.TCombobox",
            font=(FONT_MONO, 9),
        ).pack(fill=tk.X)

        presets_frame = tk.Frame(right, bg=BG_CARD)
        presets_frame.pack(fill=tk.X, pady=(6, 2))
        preset_buttons: list[tuple[str, tk.Button]] = []

        def refresh_preset_highlight() -> None:
            cur = normalize_base_url(url_var.get())
            for purl, btn in preset_buttons:
                if cur == normalize_base_url(purl):
                    btn.configure(bg=ACCENT_SOFT, fg="#93C5FD")
                else:
                    btn.configure(bg=BG_SIDEBAR_ITEM, fg=FG_MUTED)

        row_f = None
        for idx, (label, purl) in enumerate(PRESET_PROVIDERS):
            if idx % 6 == 0:
                row_f = tk.Frame(presets_frame, bg=BG_CARD)
                row_f.pack(fill=tk.X, pady=2)
            b = tk.Button(
                row_f,
                text=label,
                bg=BG_SIDEBAR_ITEM,
                fg=FG_MUTED,
                activebackground=ACCENT_SOFT,
                activeforeground="#93C5FD",
                relief=tk.FLAT,
                bd=0,
                font=(FONT_UI, 8, "bold"),
                padx=8,
                pady=4,
                cursor="hand2",
                command=lambda u=purl: url_var.set(u),
            )
            b.pack(side=tk.LEFT, padx=(0, 5))
            preset_buttons.append((purl, b))

        def update_preview(*_args) -> None:
            norm = normalize_base_url(url_var.get())
            preview_var.set(f"Endpoint: {norm}/chat/completions" if norm else self.t("endpoint_invalid"))
            refresh_preset_highlight()

        url_var.trace_add("write", update_preview)
        tk.Label(right, textvariable=preview_var, bg=BG_CARD, fg=FG_DIM, font=(FONT_MONO, 8), anchor="w").pack(
            fill=tk.X, pady=(2, 4)
        )

        make_label(self.t("settings_model"))
        m_row = tk.Frame(right, bg=BG_CARD)
        m_row.pack(fill=tk.X)
        model_combo = ttk.Combobox(m_row, textvariable=model_var, values=[], style="Dark.TCombobox", font=(FONT_MONO, 9))
        model_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        def fetch_for_current() -> None:
            url = normalize_base_url(url_var.get())
            key = key_var.get().strip()
            if not url:
                return
            fetch_status_var.set(self.t("settings_loading"))
            cur_i = selected_idx[0]

            def w() -> None:
                try:
                    ms = api_get_models(url, key)
                    self._safe_after(lambda i=cur_i, m=ms: _on_fetched(i, m, ""))
                except urllib.error.HTTPError as e:
                    err_txt = _extract_http_error(e)
                    self._safe_after(lambda i=cur_i, t=err_txt: _on_fetched(i, [], t))
                except Exception as e:
                    err_txt = str(e)
                    self._safe_after(lambda i=cur_i, t=err_txt: _on_fetched(i, [], t))

            threading.Thread(target=w, daemon=True).start()

        def _on_fetched(idx: int, ms: list[str], err: str) -> None:
            if not dlg.winfo_exists():
                return
            if err:
                fetch_status_var.set(f"Error: {err[:120]}")
                return
            if 0 <= idx < len(working):
                working[idx]["models"] = ms
            if selected_idx[0] == idx:
                model_combo.configure(values=ms)
                if ms and not model_var.get().strip():
                    model_var.set(ms[0])
            fetch_status_var.set(self.t("status_models_loaded", n=len(ms)))

        self._make_flat_btn(
            m_row,
            text=self.t("btn_fetch_models"),
            command=fetch_for_current,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            font_size=8,
            padx=10,
            pady=5,
        ).pack(side=tk.RIGHT)

        tk.Label(right, textvariable=fetch_status_var, bg=BG_CARD, fg=FG_DIM, font=(FONT_UI, 8), anchor="w").pack(
            fill=tk.X, pady=(4, 0)
        )

        def commit_editor_to_working() -> None:
            i = selected_idx[0]
            if 0 <= i < len(working):
                working[i]["name"] = name_var.get().strip() or f"API {i + 1}"
                working[i]["api_key"] = key_var.get().strip()
                working[i]["base_url"] = normalize_base_url(url_var.get())
                working[i]["default_model"] = model_var.get().strip()

        def refresh_listbox() -> None:
            listbox.delete(0, tk.END)
            for p in working:
                dot = "●" if is_profile_configured(p) else "○"
                listbox.insert(tk.END, f" {dot}  {p['name']}")
            if working:
                listbox.selection_clear(0, tk.END)
                listbox.selection_set(selected_idx[0])

        def load_selected_to_editor() -> None:
            i = selected_idx[0]
            if not (0 <= i < len(working)):
                return
            p = working[i]
            name_var.set(p.get("name", ""))
            key_var.set(p.get("api_key", ""))
            url_var.set(p.get("base_url", DEFAULT_BASE_URL))
            ms = list(p.get("models") or [])
            model_combo.configure(values=ms)
            model_var.set(p.get("default_model", ""))
            fetch_status_var.set(self.t("settings_saved_models", n=len(ms)) if ms else "")
            update_preview()

        def on_list_select(_event: tk.Event) -> None:
            sel = listbox.curselection()
            if not sel or sel[0] == selected_idx[0]:
                return
            commit_editor_to_working()
            selected_idx[0] = sel[0]
            refresh_listbox()
            load_selected_to_editor()

        def add_new_profile() -> None:
            commit_editor_to_working()
            np = make_profile(name=f"API {len(working) + 1}", base_url=DEFAULT_BASE_URL)
            working.append(np)
            selected_idx[0] = len(working) - 1
            refresh_listbox()
            load_selected_to_editor()
            name_entry.focus_set()

        def delete_profile() -> None:
            if len(working) <= 1:
                messagebox.showinfo(self.t("settings_keep_one_title"), self.t("settings_keep_one_body"), parent=dlg)
                return
            del working[selected_idx[0]]
            selected_idx[0] = max(0, selected_idx[0] - 1)
            refresh_listbox()
            load_selected_to_editor()

        listbox.bind("<<ListboxSelect>>", on_list_select)
        self._make_flat_btn(
            l_btns,
            text=self.t("btn_add"),
            command=add_new_profile,
            bg=ACCENT_SOFT,
            fg="#93C5FD",
            font_size=8,
            bold=True,
            padx=10,
            pady=5,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self._make_flat_btn(
            l_btns,
            text=self.t("btn_delete"),
            command=delete_profile,
            bg=DANGER_SOFT,
            fg="#FCA5A5",
            font_size=8,
            padx=10,
            pady=5,
        ).pack(side=tk.RIGHT)

        refresh_listbox()
        load_selected_to_editor()

        footer = tk.Frame(dlg, bg=BG_CARD)
        footer.pack(fill=tk.X, padx=20, pady=(4, 16))

        def save_all() -> None:
            commit_editor_to_working()
            for p in working:
                u = p.get("base_url", "")
                if not u or not (u.startswith("http://") or u.startswith("https://")):
                    messagebox.showwarning(
                        self.t("settings_bad_url_title"),
                        self.t("settings_bad_url_body", name=p["name"]),
                        parent=dlg,
                    )
                    return

            self.profiles = working
            save_profiles(self.profiles)
            self.active_profile_id = self.profiles[selected_idx[0]]["id"]
            active = self._get_active_profile()
            if active:
                save_env_values({
                    "AI_API_KEY": active.get("api_key", ""),
                    "AI_BASE_URL": active.get("base_url", ""),
                    "AI_MODEL": active.get("default_model", ""),
                })
            self._refresh_profile_selector()
            self.status_var.set(self.t("status_saved_apis", n=len(self.profiles)))
            dlg.destroy()
            if active and is_profile_configured(active) and not active.get("models"):
                self.fetch_models(silent=True)

        self._make_flat_btn(
            footer, text=self.t("btn_cancel"), command=dlg.destroy, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, padx=16, pady=7
        ).pack(side=tk.RIGHT)
        self._make_flat_btn(
            footer,
            text=self.t("btn_save_all"),
            command=save_all,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            bold=True,
            padx=18,
            pady=7,
        ).pack(side=tk.RIGHT, padx=(0, 8))

    # ------------------------------------------------------------------
    # Team Manager dialog (Leader + Helpers with Model Type + Model ID + ↻)
    # ------------------------------------------------------------------

    def open_team_dialog(self) -> None:
        if not self.profiles:
            messagebox.showinfo(self.t("team_need_api_title"), self.t("team_need_api_body"))
            return

        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("team_title"))
        dlg.geometry("920x560")
        dlg.minsize(820, 480)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=BG_CARD)

        tk.Label(
            dlg, text=self.t("team_header"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold"), anchor="w"
        ).pack(fill=tk.X, padx=22, pady=(16, 4))
        tk.Label(
            dlg, text=self.t("team_sub"), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9), anchor="w"
        ).pack(fill=tk.X, padx=22, pady=(0, 10))

        enabled_var = tk.BooleanVar(value=bool(self.team_config.get("enabled", False)))
        tk.Checkbutton(
            dlg,
            text=self.t("team_enable"),
            variable=enabled_var,
            bg=BG_CARD,
            fg=FG_PLAN,
            selectcolor=BG_INPUT,
            activebackground=BG_CARD,
            activeforeground=FG_PLAN,
            font=(FONT_UI, 9, "bold"),
        ).pack(anchor="w", padx=22, pady=(0, 10))

        profile_labels = [f"{p['name']} [{p['id'][:4]}]" for p in self.profiles]
        label_to_id = {f"{p['name']} [{p['id'][:4]}]": p["id"] for p in self.profiles}
        id_to_label = {p["id"]: f"{p['name']} [{p['id'][:4]}]" for p in self.profiles}
        type_labels = [model_type_label(k, self.lang) for k, _, _ in MODEL_TYPES]

        def fetch_models_for_combo(prof_var: tk.StringVar, model_cb: ttk.Combobox, model_v: tk.StringVar, btn: tk.Button) -> None:
            pid = label_to_id.get(prof_var.get(), "")
            prof = self._get_profile_by_id(pid)
            if not prof or not is_profile_configured(prof):
                return
            btn.configure(state=tk.DISABLED)

            def w() -> None:
                try:
                    ms = api_get_models(prof["base_url"], prof.get("api_key", ""))
                    prof["models"] = ms
                    save_profiles(self.profiles)
                    self._safe_after(lambda m=ms: _done(m, ""))
                except urllib.error.HTTPError as e:
                    err_txt = _extract_http_error(e)
                    self._safe_after(lambda t=err_txt: _done([], t))
                except Exception as e:
                    err_txt = str(e)
                    self._safe_after(lambda t=err_txt: _done([], t))

            def _done(ms: list[str], err: str) -> None:
                if btn.winfo_exists():
                    btn.configure(state=tk.NORMAL)
                if err:
                    self.status_var.set(f"{prof['name']}: {err[:60]}")
                    return
                if model_cb.winfo_exists():
                    model_cb.configure(values=ms)
                    if ms and not model_v.get().strip():
                        model_v.set(ms[0])
                if pid == self.active_profile_id:
                    self._refresh_profile_selector()

            threading.Thread(target=w, daemon=True).start()

        # Leader section
        leader_box = tk.Frame(dlg, bg=BG_PLAN_CARD, highlightthickness=1, highlightbackground=BORDER_PLAN, padx=14, pady=10)
        leader_box.pack(fill=tk.X, padx=22, pady=(0, 12))

        tk.Label(
            leader_box, text=self.t("team_leader_box"), bg=BG_PLAN_CARD, fg=FG_PLAN, font=(FONT_UI, 9, "bold")
        ).pack(anchor="w", pady=(0, 6))

        ld_hdr = tk.Frame(leader_box, bg=BG_PLAN_CARD)
        ld_hdr.pack(fill=tk.X, pady=(0, 2))
        tk.Label(ld_hdr, text=self.t("team_col_api"), bg=BG_PLAN_CARD, fg=FG_DIM, font=(FONT_UI, 8), width=20, anchor="w").pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(ld_hdr, text=self.t("team_col_type"), bg=BG_PLAN_CARD, fg=FG_DIM, font=(FONT_UI, 8), width=22, anchor="w").pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(ld_hdr, text=self.t("team_col_model"), bg=BG_PLAN_CARD, fg=FG_DIM, font=(FONT_UI, 8), anchor="w").pack(side=tk.LEFT)

        ld_row = tk.Frame(leader_box, bg=BG_PLAN_CARD)
        ld_row.pack(fill=tk.X)

        cur_ld = self.team_config.get("leader") or {}
        ld_prof_id = cur_ld.get("profile_id") or self.active_profile_id
        ld_prof_var = tk.StringVar(value=id_to_label.get(ld_prof_id, profile_labels[0]))
        ld_type_var = tk.StringVar(value=model_type_label(cur_ld.get("model_type") or "reasoning", self.lang))
        ld_model_var = tk.StringVar(value=cur_ld.get("model") or self.model_var.get().strip())

        ld_p_combo = ttk.Combobox(
            ld_row, textvariable=ld_prof_var, values=profile_labels, state="readonly", width=18, style="Dark.TCombobox"
        )
        ld_p_combo.pack(side=tk.LEFT, padx=(0, 6))

        ld_t_combo = ttk.Combobox(
            ld_row, textvariable=ld_type_var, values=type_labels, state="readonly", width=20, style="Dark.TCombobox"
        )
        ld_t_combo.pack(side=tk.LEFT, padx=(0, 6))

        ld_m_combo = ttk.Combobox(ld_row, textvariable=ld_model_var, values=[], width=30, style="Dark.TCombobox")
        ld_m_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))

        ld_ref_btn = self._make_flat_btn(
            ld_row,
            text="↻",
            command=lambda: fetch_models_for_combo(ld_prof_var, ld_m_combo, ld_model_var, ld_ref_btn),
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            font_size=10,
            padx=8,
            pady=3,
        )
        ld_ref_btn.pack(side=tk.RIGHT)

        def sync_ld_models(_e=None) -> None:
            pid = label_to_id.get(ld_prof_var.get(), "")
            prof = self._get_profile_by_id(pid)
            ms = filter_ready_models(prof, only_ready=bool(self.only_ready_var.get())) if prof else []
            dm = prof.get("default_model", "") if prof else ""
            if dm and dm not in ms:
                ms.insert(0, dm)
            ld_m_combo.configure(values=ms)
            self._widen_combobox_popdown(ld_m_combo, min_width=32)
            if not ld_model_var.get().strip() or _e is not None:
                ld_model_var.set(dm or (ms[0] if ms else ""))

        ld_p_combo.bind("<<ComboboxSelected>>", sync_ld_models)
        sync_ld_models()

        # Helpers section
        tk.Label(
            dlg, text=self.t("team_helpers_label"), bg=BG_CARD, fg=FG_HELPER, font=(FONT_UI, 9, "bold"), anchor="w"
        ).pack(fill=tk.X, padx=22, pady=(2, 4))

        col_hdr = tk.Frame(dlg, bg=BG_CARD)
        col_hdr.pack(fill=tk.X, padx=26)
        tk.Label(col_hdr, text="", bg=BG_CARD, width=3).pack(side=tk.LEFT)
        tk.Label(col_hdr, text=self.t("team_col_api"), bg=BG_CARD, fg=FG_DIM, font=(FONT_UI, 8), width=17, anchor="w").pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(col_hdr, text=self.t("team_col_type"), bg=BG_CARD, fg=FG_DIM, font=(FONT_UI, 8), width=20, anchor="w").pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(col_hdr, text=self.t("team_col_model"), bg=BG_CARD, fg=FG_DIM, font=(FONT_UI, 8), width=26, anchor="w").pack(side=tk.LEFT, padx=(0, 6))
        tk.Label(col_hdr, text=self.t("team_col_role"), bg=BG_CARD, fg=FG_DIM, font=(FONT_UI, 8), anchor="w").pack(side=tk.LEFT)

        helpers_frame = tk.Frame(dlg, bg=BG_SIDEBAR, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        helpers_frame.pack(fill=tk.BOTH, expand=True, padx=22, pady=(2, 10))

        helper_rows: list[dict] = []

        def add_helper_row(item: dict | None = None) -> None:
            if len(helper_rows) >= 8:
                return
            data = item or {
                "id": uuid.uuid4().hex[:6],
                "profile_id": self.active_profile_id,
                "model_type": "coding",
                "model": self.model_var.get().strip(),
                "role": f"Helper {len(helper_rows) + 1}",
                "enabled": True,
            }
            rf = tk.Frame(helpers_frame, bg=BG_SIDEBAR, pady=5, padx=8)
            rf.pack(fill=tk.X)

            en_v = tk.BooleanVar(value=bool(data.get("enabled", True)))
            tk.Checkbutton(
                rf, variable=en_v, bg=BG_SIDEBAR, selectcolor=BG_INPUT, activebackground=BG_SIDEBAR
            ).pack(side=tk.LEFT, padx=(0, 4))

            p_v = tk.StringVar(value=id_to_label.get(data.get("profile_id", ""), profile_labels[0]))
            t_v = tk.StringVar(value=model_type_label(data.get("model_type") or "general", self.lang))
            m_v = tk.StringVar(value=data.get("model", ""))
            r_v = tk.StringVar(value=data.get("role", "Helper"))

            p_cb = ttk.Combobox(rf, textvariable=p_v, values=profile_labels, state="readonly", width=15, style="Dark.TCombobox")
            p_cb.pack(side=tk.LEFT, padx=(0, 5))

            t_cb = ttk.Combobox(rf, textvariable=t_v, values=type_labels, state="readonly", width=18, style="Dark.TCombobox")
            t_cb.pack(side=tk.LEFT, padx=(0, 5))

            m_cb = ttk.Combobox(rf, textvariable=m_v, values=[], width=23, style="Dark.TCombobox")
            m_cb.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

            ref_b = self._make_flat_btn(
                rf,
                text="↻",
                command=lambda: None,
                bg=BG_SIDEBAR_ITEM,
                fg=FG_TEXT,
                font_size=9,
                padx=6,
                pady=3,
            )
            ref_b.configure(command=lambda pv=p_v, cb=m_cb, mv=m_v, b=ref_b: fetch_models_for_combo(pv, cb, mv, b))
            ref_b.pack(side=tk.LEFT, padx=(0, 5))

            def sync_hm(_e=None, pv=p_v, mv=m_v, cb=m_cb) -> None:
                pid = label_to_id.get(pv.get(), "")
                prof = self._get_profile_by_id(pid)
                ms = filter_ready_models(prof, only_ready=bool(self.only_ready_var.get())) if prof else []
                dm = prof.get("default_model", "") if prof else ""
                if dm and dm not in ms:
                    ms.insert(0, dm)
                cb.configure(values=ms)
                self._widen_combobox_popdown(cb, min_width=30)
                if not mv.get().strip() or _e is not None:
                    mv.set(dm or (ms[0] if ms else ""))

            p_cb.bind("<<ComboboxSelected>>", sync_hm)
            sync_hm()

            r_en = tk.Entry(
                rf,
                textvariable=r_v,
                width=12,
                bg=BG_INPUT,
                fg=FG_TEXT,
                insertbackground=FG_TEXT,
                relief=tk.FLAT,
                highlightthickness=1,
                highlightbackground=BORDER_INPUT,
                font=(FONT_UI, 9),
            )
            r_en.pack(side=tk.LEFT, ipady=4, padx=(0, 5))

            row_entry = {"id": data["id"], "frame": rf, "en": en_v, "p": p_v, "t": t_v, "m": m_v, "r": r_v}
            helper_rows.append(row_entry)

            def remove_row(re_obj=row_entry) -> None:
                if re_obj in helper_rows:
                    helper_rows.remove(re_obj)
                    re_obj["frame"].destroy()

            tk.Button(
                rf,
                text="×",
                command=remove_row,
                bg=BG_SIDEBAR,
                fg="#F87171",
                activebackground=DANGER_SOFT,
                relief=tk.FLAT,
                bd=0,
                font=(FONT_UI, 10, "bold"),
                padx=6,
                cursor="hand2",
            ).pack(side=tk.RIGHT)

        for existing in self.team_config.get("helpers", []):
            add_helper_row(existing)

        ctrl_row = tk.Frame(dlg, bg=BG_CARD)
        ctrl_row.pack(fill=tk.X, padx=22, pady=(0, 14))

        self._make_flat_btn(
            ctrl_row,
            text=self.t("team_add_helper"),
            command=lambda: add_helper_row(None),
            bg=BG_HELPER_CARD,
            fg=FG_HELPER,
            hover_bg="#1A303B",
            bold=True,
            padx=12,
            pady=6,
        ).pack(side=tk.LEFT)

        def save_team() -> None:
            new_helpers = []
            for hr in helper_rows:
                new_helpers.append({
                    "id": hr["id"],
                    "profile_id": label_to_id.get(hr["p"].get(), ""),
                    "model_type": model_type_from_label(hr["t"].get()),
                    "model": hr["m"].get().strip(),
                    "role": hr["r"].get().strip() or "Helper",
                    "enabled": bool(hr["en"].get()),
                })
            self.team_config = {
                "enabled": bool(enabled_var.get()),
                "leader": {
                    "profile_id": label_to_id.get(ld_prof_var.get(), ""),
                    "model_type": model_type_from_label(ld_type_var.get()),
                    "model": ld_model_var.get().strip(),
                },
                "helpers": new_helpers,
            }
            save_team_config(self.team_config)
            self.team_btn_var.set(self._team_badge_text())
            state_lbl = self.t("state_on") if self.team_config["enabled"] else self.t("state_off")
            self.status_var.set(self.t("status_saved_team", state=state_lbl))
            dlg.destroy()

        self._make_flat_btn(
            ctrl_row, text=self.t("btn_cancel"), command=dlg.destroy, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, padx=16, pady=6
        ).pack(side=tk.RIGHT)
        self._make_flat_btn(
            ctrl_row,
            text=self.t("team_save"),
            command=save_team,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            bold=True,
            padx=18,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 8))

    # ------------------------------------------------------------------
    # Rules Manager dialog
    # ------------------------------------------------------------------

    def open_rules_dialog(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("rules_title"))
        dlg.geometry("820x560")
        dlg.minsize(700, 480)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=BG_CARD)

        working: list[dict] = [json.loads(json.dumps(r)) for r in self.rules]
        selected_idx = [0 if working else -1]

        tk.Label(
            dlg, text=self.t("rules_header"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold"), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(16, 2))
        tk.Label(
            dlg, text=self.t("rules_sub"), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(0, 12))

        body = tk.Frame(dlg, bg=BG_CARD)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        left = tk.Frame(body, bg=BG_SIDEBAR, width=240, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))
        left.pack_propagate(False)

        listbox = tk.Listbox(
            left,
            bg=BG_SIDEBAR,
            fg=FG_TEXT,
            selectbackground=ACCENT_SOFT,
            selectforeground="#FFFFFF",
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=(FONT_UI, 9),
            activestyle="none",
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        l_btns = tk.Frame(left, bg=BG_SIDEBAR)
        l_btns.pack(fill=tk.X, padx=6, pady=(0, 8))

        right = tk.Frame(body, bg=BG_CARD)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        r_name_var = tk.StringVar()
        r_en_var = tk.BooleanVar(value=True)

        tk.Label(right, text=self.t("rules_name"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="w").pack(
            fill=tk.X, pady=(2, 3)
        )
        name_entry = tk.Entry(
            right,
            textvariable=r_name_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            highlightcolor=BORDER_FOCUS,
            font=(FONT_UI, 10),
        )
        name_entry.pack(fill=tk.X, ipady=5)

        tk.Checkbutton(
            right,
            text=self.t("rules_enabled"),
            variable=r_en_var,
            bg=BG_CARD,
            fg=FG_TOOL,
            selectcolor=BG_INPUT,
            activebackground=BG_CARD,
            activeforeground=FG_TOOL,
            font=(FONT_UI, 9, "bold"),
        ).pack(anchor="w", pady=(8, 6))

        tk.Label(right, text=self.t("rules_content"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="w").pack(
            fill=tk.X, pady=(0, 3)
        )
        content_box = tk.Text(
            right,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            selectbackground=ACCENT_SOFT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            highlightcolor=BORDER_FOCUS,
            wrap=tk.WORD,
            height=8,
            font=(FONT_UI, 10),
            spacing1=2,
            spacing2=4,
            spacing3=2,
            padx=10,
            pady=8,
        )
        content_box.pack(fill=tk.BOTH, expand=True)

        def commit_current() -> None:
            i = selected_idx[0]
            if 0 <= i < len(working):
                working[i]["name"] = r_name_var.get().strip() or "Rule"
                working[i]["enabled"] = bool(r_en_var.get())
                working[i]["content"] = content_box.get("1.0", "end-1c")

        def refresh_list() -> None:
            listbox.delete(0, tk.END)
            for r in working:
                mark = "✓" if r.get("enabled") else "○"
                listbox.insert(tk.END, f" {mark}  {r.get('name', 'Rule')}")
            if 0 <= selected_idx[0] < len(working):
                listbox.selection_clear(0, tk.END)
                listbox.selection_set(selected_idx[0])

        def load_current() -> None:
            i = selected_idx[0]
            content_box.delete("1.0", tk.END)
            if 0 <= i < len(working):
                r = working[i]
                r_name_var.set(r.get("name", ""))
                r_en_var.set(bool(r.get("enabled", True)))
                content_box.insert("1.0", r.get("content", ""))
            else:
                r_name_var.set("")
                r_en_var.set(True)
                content_box.insert("1.0", self.t("rules_empty_note"))

        def on_select(_e=None) -> None:
            sel = listbox.curselection()
            if not sel or sel[0] == selected_idx[0]:
                return
            commit_current()
            selected_idx[0] = sel[0]
            refresh_list()
            load_current()

        def add_rule() -> None:
            commit_current()
            nr = make_rule(name=f"Rule {len(working) + 1}", content="", enabled=True)
            working.append(nr)
            selected_idx[0] = len(working) - 1
            refresh_list()
            load_current()
            name_entry.focus_set()

        def import_rule_file() -> None:
            path = filedialog.askopenfilename(
                parent=dlg,
                title=self.t("rules_pick_file"),
                filetypes=[("Markdown / Text", "*.md;*.txt"), ("All files", "*.*")],
            )
            if not path:
                return
            commit_current()
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read(20000)
                nr = make_rule(name=os.path.basename(path), content=text, enabled=True, source="file")
                working.append(nr)
                selected_idx[0] = len(working) - 1
                refresh_list()
                load_current()
                self.status_var.set(self.t("rules_imported", name=os.path.basename(path)))
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        def del_rule() -> None:
            i = selected_idx[0]
            if not (0 <= i < len(working)):
                return
            del working[i]
            selected_idx[0] = min(i, len(working) - 1)
            refresh_list()
            load_current()

        listbox.bind("<<ListboxSelect>>", on_select)
        self._make_flat_btn(
            l_btns, text=self.t("rules_add"), command=add_rule, bg=ACCENT_SOFT, fg="#93C5FD", font_size=8, bold=True, padx=8, pady=5
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self._make_flat_btn(
            l_btns, text=self.t("btn_delete"), command=del_rule, bg=DANGER_SOFT, fg="#FCA5A5", font_size=8, padx=8, pady=5
        ).pack(side=tk.RIGHT)

        refresh_list()
        load_current()

        footer = tk.Frame(dlg, bg=BG_CARD)
        footer.pack(fill=tk.X, padx=20, pady=(4, 16))

        self._make_flat_btn(
            footer, text=self.t("rules_import"), command=import_rule_file, bg=BG_SIDEBAR_ITEM, fg=FG_TEXT, padx=12, pady=6
        ).pack(side=tk.LEFT)

        def save_all() -> None:
            commit_current()
            # Filter out placeholder empty default if list empty
            self.rules = working
            save_rules(self.rules)
            active = sum(1 for r in self.rules if r.get("enabled"))
            self.status_var.set(self.t("status_saved_rules", n=len(self.rules), active=active))
            dlg.destroy()

        self._make_flat_btn(
            footer, text=self.t("btn_cancel"), command=dlg.destroy, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, padx=16, pady=6
        ).pack(side=tk.RIGHT)
        self._make_flat_btn(
            footer,
            text=self.t("rules_save"),
            command=save_all,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            bold=True,
            padx=18,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 8))

    # ------------------------------------------------------------------
    # Skills, Plugins & Extensions Library dialog (Antigravity PC Sync)
    # ------------------------------------------------------------------

    def open_extensions_dialog(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("ext_title"))
        dlg.geometry("980x640")
        dlg.minsize(860, 540)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=BG_CARD)

        working: list[dict] = [json.loads(json.dumps(x)) for x in self.extensions]
        filtered_indices: list[int] = []
        selected_real_idx = [-1]

        tk.Label(
            dlg, text=self.t("ext_header"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold"), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(14, 2))
        tk.Label(
            dlg, text=self.t("ext_sub"), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 9), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(0, 8))

        # Action toolbar
        act_bar = tk.Frame(dlg, bg=BG_CARD)
        act_bar.pack(fill=tk.X, padx=20, pady=(0, 8))

        kind_filter_var = tk.StringVar(value=self.t("ext_all"))
        src_filter_var = tk.StringVar(value=self.t("ext_all"))
        count_var = tk.StringVar(value="")

        def commit_editor() -> None:
            ri = selected_real_idx[0]
            if 0 <= ri < len(working):
                working[ri]["name"] = e_name_var.get().strip() or working[ri].get("name", "Item")
                working[ri]["enabled"] = bool(e_en_var.get())
                working[ri]["description"] = e_desc_var.get().strip()
                working[ri]["content"] = e_content_box.get("1.0", "end-1c")

        def persist_working() -> None:
            commit_editor()
            self.extensions = working
            save_extensions(self.extensions)
            active = sum(1 for x in self.extensions if x.get("enabled"))
            self.status_var.set(self.t("status_saved_ext", active=active))

        def do_sync_antigravity() -> None:
            commit_editor()
            scanned = scan_antigravity_pc()
            merged, added, updated, total = merge_scanned_items(working, scanned)
            working[:] = merged
            persist_working()
            refresh_list()
            messagebox.showinfo(
                self.t("ext_sync_done_title"),
                self.t("ext_sync_done_body", added=added, updated=updated, total=total),
                parent=dlg,
            )

        def do_scan_provider(provider: str) -> None:
            commit_editor()
            scanned = scan_provider_library(provider)
            if not scanned:
                messagebox.showinfo(
                    self.t("ext_lib_done_title"),
                    self.t("ext_lib_none_body", provider=provider.capitalize()),
                    parent=dlg,
                )
                return
            merged, added, updated, total = merge_scanned_items(working, scanned)
            working[:] = merged
            persist_working()
            refresh_list()
            messagebox.showinfo(
                self.t("ext_lib_done_title"),
                self.t("ext_lib_done_body", provider=provider.capitalize(), added=added, updated=updated, total=total),
                parent=dlg,
            )

        scan_menu = tk.Menu(
            dlg,
            tearoff=0,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            activebackground=ACCENT_SOFT,
            activeforeground="#FFFFFF",
            font=(FONT_UI, 9),
        )
        for prov_key, prov_lbl in [
            ("gemini", "Gemini (~/.gemini)"),
            ("claude", "Claude (~/.claude)"),
            ("openai", "OpenAI / Codex (~/.codex, ~/.agents)"),
            ("cursor", "Cursor (~/.cursor)"),
        ]:
            scan_menu.add_command(label=prov_lbl, command=lambda p=prov_key: do_scan_provider(p))

        scan_btn = self._make_flat_btn(
            act_bar,
            text=self.t("ext_scan_lib"),
            command=lambda: scan_menu.tk_popup(scan_btn.winfo_rootx(), scan_btn.winfo_rooty() + scan_btn.winfo_height()),
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            font_size=8,
            bold=True,
            padx=10,
            pady=5,
        )

        self._make_flat_btn(
            act_bar,
            text=self.t("ext_sync_ag"),
            command=do_sync_antigravity,
            bg=BG_HELPER_CARD,
            fg=FG_HELPER,
            hover_bg="#1A303B",
            font_size=8,
            bold=True,
            padx=10,
            pady=5,
        ).pack(side=tk.LEFT, padx=(0, 6))
        scan_btn.pack(side=tk.LEFT, padx=(0, 6))

        def do_add_local() -> None:
            commit_editor()
            choice_dlg = tk.Toplevel(dlg)
            choice_dlg.title(self.t("ext_add_local"))
            choice_dlg.geometry("360x160")
            choice_dlg.transient(dlg)
            choice_dlg.grab_set()
            choice_dlg.configure(bg=BG_CARD)

            tk.Label(
                choice_dlg, text=self.t("ext_add_local"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 10, "bold")
            ).pack(pady=(18, 12))
            row = tk.Frame(choice_dlg, bg=BG_CARD)
            row.pack()

            def pick_f() -> None:
                choice_dlg.destroy()
                p = filedialog.askopenfilename(
                    parent=dlg,
                    filetypes=[("Skill / Plugin / Config", "*.md;*.json;*.txt"), ("All files", "*.*")],
                )
                if p:
                    try:
                        items = import_from_local_path(p, kind="skill", source="custom")
                        merged, added, updated, total = merge_scanned_items(working, items)
                        working[:] = merged
                        persist_working()
                        refresh_list()
                        self.status_var.set(self.t("ext_import_ok", n=len(items), target=os.path.basename(p)))
                    except Exception as e:
                        messagebox.showerror("Error", self.t("ext_import_fail", err=e), parent=dlg)

            def pick_d() -> None:
                choice_dlg.destroy()
                d = filedialog.askdirectory(parent=dlg)
                if d:
                    try:
                        items = import_from_local_path(d, kind="skill", source="custom")
                        merged, added, updated, total = merge_scanned_items(working, items)
                        working[:] = merged
                        persist_working()
                        refresh_list()
                        self.status_var.set(self.t("ext_import_ok", n=len(items), target=os.path.basename(d)))
                    except Exception as e:
                        messagebox.showerror("Error", self.t("ext_import_fail", err=e), parent=dlg)

            self._make_flat_btn(row, text="📄 File", command=pick_f, bg=ACCENT_SOFT, fg="#93C5FD", padx=16, pady=6).pack(
                side=tk.LEFT, padx=8
            )
            self._make_flat_btn(row, text="📁 Folder", command=pick_d, bg=BG_SIDEBAR_ITEM, fg=FG_TEXT, padx=16, pady=6).pack(
                side=tk.LEFT, padx=8
            )

        def do_add_url() -> None:
            commit_editor()
            u_dlg = tk.Toplevel(dlg)
            u_dlg.title(self.t("ext_url_prompt_title"))
            u_dlg.geometry("540x175")
            u_dlg.transient(dlg)
            u_dlg.grab_set()
            u_dlg.configure(bg=BG_CARD)

            tk.Label(
                u_dlg, text=self.t("ext_url_prompt_label"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9), anchor="w"
            ).pack(fill=tk.X, padx=18, pady=(16, 6))
            u_var = tk.StringVar()
            u_entry = tk.Entry(
                u_dlg,
                textvariable=u_var,
                bg=BG_INPUT,
                fg=FG_TEXT,
                insertbackground=FG_TEXT,
                relief=tk.FLAT,
                highlightthickness=1,
                highlightbackground=BORDER_INPUT,
                font=(FONT_MONO, 9),
            )
            u_entry.pack(fill=tk.X, padx=18, ipady=6)
            u_entry.focus_set()

            msg_v = tk.StringVar(value="")
            tk.Label(u_dlg, textvariable=msg_v, bg=BG_CARD, fg=FG_DIM, font=(FONT_UI, 8), anchor="w").pack(
                fill=tk.X, padx=18, pady=(4, 0)
            )

            btn_r = tk.Frame(u_dlg, bg=BG_CARD)
            btn_r.pack(fill=tk.X, padx=18, pady=12)

            def submit_url() -> None:
                raw_url = u_var.get().strip()
                if not raw_url:
                    return
                msg_v.set(self.t("ext_url_fetching"))

                def w() -> None:
                    try:
                        item = import_from_url(raw_url, kind="skill", source="github")
                        self._safe_after(lambda it=item: _done(it, ""))
                    except Exception as e:
                        err_txt = str(e)
                        self._safe_after(lambda t=err_txt: _done(None, t))

                def _done(item: dict | None, err: str) -> None:
                    if not dlg.winfo_exists():
                        return
                    if err:
                        if u_dlg.winfo_exists():
                            msg_v.set(err[:90])
                        return
                    if u_dlg.winfo_exists():
                        u_dlg.destroy()
                    if item:
                        merged, added, updated, total = merge_scanned_items(working, [item])
                        working[:] = merged
                        persist_working()
                        refresh_list()
                        self.status_var.set(self.t("ext_import_ok", n=1, target=item["name"]))

                threading.Thread(target=w, daemon=True).start()

            self._make_flat_btn(btn_r, text=self.t("btn_cancel"), command=u_dlg.destroy, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, padx=14, pady=5).pack(side=tk.RIGHT)
            self._make_flat_btn(btn_r, text=self.t("btn_add"), command=submit_url, bg=ACCENT, fg="#FFFFFF", bold=True, padx=16, pady=5).pack(side=tk.RIGHT, padx=(0, 8))
            u_entry.bind("<Return>", lambda _e: submit_url())

        self._make_flat_btn(
            act_bar, text=self.t("ext_add_local"), command=do_add_local, bg=BG_SIDEBAR_ITEM, fg=FG_TEXT, font_size=8, padx=10, pady=5
        ).pack(side=tk.LEFT, padx=(0, 6))
        self._make_flat_btn(
            act_bar, text=self.t("ext_add_url"), command=do_add_url, bg=ACCENT_SOFT, fg="#93C5FD", font_size=8, bold=True, padx=10, pady=5
        ).pack(side=tk.LEFT, padx=(0, 6))

        # Filter controls on right side of action bar
        all_lbl = self.t("ext_all")
        src_cb = ttk.Combobox(
            act_bar, textvariable=src_filter_var, values=[all_lbl, *VALID_SOURCES], state="readonly", width=12, style="Dark.TCombobox"
        )
        src_cb.pack(side=tk.RIGHT)
        tk.Label(act_bar, text=self.t("ext_filter_source"), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8)).pack(side=tk.RIGHT, padx=(8, 4))

        kind_cb = ttk.Combobox(
            act_bar, textvariable=kind_filter_var, values=[all_lbl, *VALID_KINDS], state="readonly", width=10, style="Dark.TCombobox"
        )
        kind_cb.pack(side=tk.RIGHT)
        tk.Label(act_bar, text=self.t("ext_filter_kind"), bg=BG_CARD, fg=FG_MUTED, font=(FONT_UI, 8)).pack(side=tk.RIGHT, padx=(0, 4))

        # Split body
        body = tk.Frame(dlg, bg=BG_CARD)
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 8))

        left = tk.Frame(body, bg=BG_SIDEBAR, width=340, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        left.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))
        left.pack_propagate(False)

        listbox = tk.Listbox(
            left,
            bg=BG_SIDEBAR,
            fg=FG_TEXT,
            selectbackground=ACCENT_SOFT,
            selectforeground="#FFFFFF",
            selectmode=tk.EXTENDED,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=(FONT_UI, 9),
            activestyle="none",
        )
        listbox.pack(fill=tk.BOTH, expand=True, padx=6, pady=(6, 4))

        bulk_bar = tk.Frame(left, bg=BG_SIDEBAR)
        bulk_bar.pack(fill=tk.X, padx=6, pady=(0, 4))

        def do_select_all() -> None:
            if listbox.size() == 0:
                return
            listbox.selection_set(0, tk.END)
            sel_n = len(listbox.curselection())
            count_var.set(
                f"{self.t('ext_count', shown=len(filtered_indices), total=len(working), active=sum(1 for x in working if x.get('enabled')))}  •  {self.t('ext_selected_count', sel=sel_n)}"
            )

        def do_activate_all() -> None:
            commit_editor()
            for idx in filtered_indices:
                working[idx]["enabled"] = True
            persist_working()
            load_selected()
            refresh_list()
            self.status_var.set(self.t("ext_bulk_activated", n=len(filtered_indices)))

        def do_deactivate_all() -> None:
            commit_editor()
            for idx in filtered_indices:
                working[idx]["enabled"] = False
            persist_working()
            load_selected()
            refresh_list()
            self.status_var.set(self.t("ext_bulk_deactivated", n=len(filtered_indices)))

        self._make_flat_btn(
            bulk_bar,
            text=self.t("ext_select_all"),
            command=do_select_all,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_TEXT,
            font_size=8,
            padx=7,
            pady=4,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))
        self._make_flat_btn(
            bulk_bar,
            text=self.t("ext_activate_all"),
            command=do_activate_all,
            bg=SUCCESS_SOFT,
            fg=SUCCESS,
            font_size=8,
            bold=True,
            padx=7,
            pady=4,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))
        self._make_flat_btn(
            bulk_bar,
            text=self.t("ext_deactivate_all"),
            command=do_deactivate_all,
            bg=BG_SIDEBAR_ITEM,
            fg=FG_MUTED,
            font_size=8,
            padx=7,
            pady=4,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(left, textvariable=count_var, bg=BG_SIDEBAR, fg=FG_DIM, font=(FONT_UI, 8), anchor="w", padx=10, pady=4).pack(
            fill=tk.X
        )

        # Right detail editor
        right = tk.Frame(body, bg=BG_CARD)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        e_name_var = tk.StringVar()
        e_en_var = tk.BooleanVar(value=False)
        e_meta_var = tk.StringVar(value="")
        e_path_var = tk.StringVar(value="")
        e_desc_var = tk.StringVar(value="")

        top_meta = tk.Frame(right, bg=BG_CARD)
        top_meta.pack(fill=tk.X, pady=(0, 4))
        tk.Label(top_meta, text=self.t("ext_name"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold")).pack(side=tk.LEFT)
        tk.Label(top_meta, textvariable=e_meta_var, bg=BG_CARD, fg=FG_HELPER, font=(FONT_MONO, 8)).pack(side=tk.RIGHT)

        tk.Entry(
            right,
            textvariable=e_name_var,
            bg=BG_INPUT,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            font=(FONT_UI, 10),
        ).pack(fill=tk.X, ipady=4)

        tk.Checkbutton(
            right,
            text=self.t("ext_enabled"),
            variable=e_en_var,
            bg=BG_CARD,
            fg=FG_HELPER,
            selectcolor=BG_INPUT,
            activebackground=BG_CARD,
            activeforeground=FG_HELPER,
            font=(FONT_UI, 9, "bold"),
        ).pack(anchor="w", pady=(6, 4))

        tk.Label(right, text=self.t("ext_desc"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 8, "bold"), anchor="w").pack(fill=tk.X)
        tk.Entry(
            right,
            textvariable=e_desc_var,
            bg=BG_INPUT,
            fg=FG_MUTED,
            insertbackground=FG_TEXT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            font=(FONT_UI, 9),
        ).pack(fill=tk.X, ipady=3, pady=(2, 4))

        tk.Label(right, textvariable=e_path_var, bg=BG_CARD, fg=FG_DIM, font=(FONT_MONO, 8), anchor="w").pack(
            fill=tk.X, pady=(0, 4)
        )

        tk.Label(right, text=self.t("ext_content"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 8, "bold"), anchor="w").pack(
            fill=tk.X, pady=(0, 2)
        )
        e_content_box = tk.Text(
            right,
            bg=BG_CODE,
            fg=FG_TEXT,
            insertbackground=FG_TEXT,
            selectbackground=ACCENT_SOFT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_INPUT,
            wrap=tk.WORD,
            height=8,
            font=(FONT_MONO, 9),
            spacing1=1,
            spacing2=3,
            padx=8,
            pady=6,
        )
        e_content_box.pack(fill=tk.BOTH, expand=True)

        def refresh_list() -> None:
            listbox.delete(0, tk.END)
            filtered_indices.clear()
            kf = kind_filter_var.get()
            sf = src_filter_var.get()
            for idx, item in enumerate(working):
                if kf != all_lbl and item.get("kind") != kf:
                    continue
                if sf != all_lbl and item.get("source") != sf:
                    continue
                filtered_indices.append(idx)
                mark = "✓" if item.get("enabled") else "○"
                tag = item.get("kind", "skill")[0].upper()
                listbox.insert(tk.END, f" {mark} [{tag}|{item.get('source', '')}] {item.get('name', '')}")

            active_n = sum(1 for x in working if x.get("enabled"))
            count_var.set(self.t("ext_count", shown=len(filtered_indices), total=len(working), active=active_n))

            if selected_real_idx[0] in filtered_indices:
                pos = filtered_indices.index(selected_real_idx[0])
                listbox.selection_set(pos)
            elif filtered_indices:
                selected_real_idx[0] = filtered_indices[0]
                listbox.selection_set(0)
                load_selected()
            else:
                selected_real_idx[0] = -1
                load_selected()

        def load_selected() -> None:
            ri = selected_real_idx[0]
            e_content_box.delete("1.0", tk.END)
            if 0 <= ri < len(working):
                it = working[ri]
                e_name_var.set(it.get("name", ""))
                e_en_var.set(bool(it.get("enabled", False)))
                ver = f" v{it['version']}" if it.get("version") else ""
                e_meta_var.set(f"{it.get('kind', '')} • {it.get('source', '')}{ver}")
                e_desc_var.set(it.get("description", ""))
                e_path_var.set(it.get("path", "") or "-")
                e_content_box.insert("1.0", it.get("content", ""))
            else:
                e_name_var.set("")
                e_en_var.set(False)
                e_meta_var.set("")
                e_desc_var.set("")
                e_path_var.set("")

        def on_list_select(_e=None) -> None:
            sel = listbox.curselection()
            if not sel:
                return
            active_pos = listbox.index(tk.ACTIVE)
            pick_pos = active_pos if active_pos in sel else sel[-1]
            new_ri = filtered_indices[pick_pos]
            if new_ri != selected_real_idx[0]:
                commit_editor()
                selected_real_idx[0] = new_ri
                load_selected()
            active_n = sum(1 for x in working if x.get("enabled"))
            base_c = self.t("ext_count", shown=len(filtered_indices), total=len(working), active=active_n)
            if len(sel) > 1:
                count_var.set(f"{base_c}  •  {self.t('ext_selected_count', sel=len(sel))}")
            else:
                count_var.set(base_c)

        def do_update_selected() -> None:
            ri = selected_real_idx[0]
            if not (0 <= ri < len(working)):
                return
            try:
                refresh_item_from_source(working[ri])
                persist_working()
                load_selected()
                refresh_list()
                self.status_var.set(self.t("ext_update_ok", name=working[ri]["name"]))
            except Exception as e:
                messagebox.showerror("Error", self.t("ext_update_fail", err=e), parent=dlg)

        def do_push_antigravity() -> None:
            ri = selected_real_idx[0]
            if not (0 <= ri < len(working)):
                return
            commit_editor()
            it = working[ri]
            dest = get_antigravity_skill_dest(it.get("name", "custom-skill"))
            if not messagebox.askyesno(
                self.t("ext_push_confirm_title"),
                self.t("ext_push_confirm_body", name=it.get("name", ""), dest=dest),
                parent=dlg,
            ):
                return
            try:
                written = push_skill_to_antigravity(it)
                self.status_var.set(self.t("ext_push_done", dest=written))
                messagebox.showinfo(self.t("ext_push_confirm_title"), self.t("ext_push_done", dest=written), parent=dlg)
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=dlg)

        def do_delete_selected() -> None:
            ri = selected_real_idx[0]
            if not (0 <= ri < len(working)):
                return
            del working[ri]
            selected_real_idx[0] = -1
            persist_working()
            refresh_list()

        listbox.bind("<<ListboxSelect>>", on_list_select)
        kind_cb.bind("<<ComboboxSelected>>", lambda _e: (commit_editor(), refresh_list()))
        src_cb.bind("<<ComboboxSelected>>", lambda _e: (commit_editor(), refresh_list()))

        refresh_list()

        # Footer
        footer = tk.Frame(dlg, bg=BG_CARD)
        footer.pack(fill=tk.X, padx=20, pady=(4, 14))

        self._make_flat_btn(
            footer, text=self.t("ext_update_item"), command=do_update_selected, bg=BG_SIDEBAR_ITEM, fg=FG_TEXT, font_size=8, padx=10, pady=6
        ).pack(side=tk.LEFT, padx=(0, 6))
        self._make_flat_btn(
            footer, text=self.t("ext_push_ag"), command=do_push_antigravity, bg=BG_PLAN_CARD, fg=FG_PLAN, font_size=8, bold=True, padx=10, pady=6
        ).pack(side=tk.LEFT, padx=(0, 6))
        self._make_flat_btn(
            footer, text=self.t("btn_delete"), command=do_delete_selected, bg=DANGER_SOFT, fg="#FCA5A5", font_size=8, padx=10, pady=6
        ).pack(side=tk.LEFT)

        def save_and_close() -> None:
            persist_working()
            dlg.destroy()

        self._make_flat_btn(
            footer, text=self.t("btn_close"), command=dlg.destroy, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, padx=14, pady=6
        ).pack(side=tk.RIGHT)
        self._make_flat_btn(
            footer,
            text=self.t("ext_save_changes"),
            command=save_and_close,
            bg=ACCENT,
            fg="#FFFFFF",
            hover_bg=ACCENT_HOVER,
            bold=True,
            padx=16,
            pady=6,
        ).pack(side=tk.RIGHT, padx=(0, 8))

    # ------------------------------------------------------------------
    # AI Accounts Hub (Sign in to Gemini / ChatGPT / Claude... w/o API)
    # ------------------------------------------------------------------

    def open_accounts_dialog(self) -> None:
        dlg = tk.Toplevel(self.root)
        dlg.title(self.t("acc_title"))
        dlg.geometry("820x620")
        dlg.minsize(720, 520)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.configure(bg=BG_CARD)

        tk.Label(
            dlg, text=self.t("acc_header"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 13, "bold"), anchor="w"
        ).pack(fill=tk.X, padx=20, pady=(14, 2))
        tk.Label(
            dlg,
            text=self.t("acc_sub"),
            bg=BG_CARD,
            fg=FG_MUTED,
            font=(FONT_UI, 9),
            anchor="w",
            wraplength=770,
            justify=tk.LEFT,
        ).pack(fill=tk.X, padx=20, pady=(0, 6))

        note_box = tk.Frame(dlg, bg=BG_REASONING, highlightthickness=1, highlightbackground=BORDER_SUBTLE, padx=10, pady=6)
        note_box.pack(fill=tk.X, padx=20, pady=(0, 10))
        tk.Label(
            note_box,
            text=self.t("acc_note"),
            bg=BG_REASONING,
            fg=FG_TOOL,
            font=(FONT_UI, 8),
            anchor="w",
            justify=tk.LEFT,
            wraplength=750,
        ).pack(fill=tk.X)

        # Local AI detection bar
        local_bar = tk.Frame(dlg, bg=BG_CARD)
        local_bar.pack(fill=tk.X, padx=20, pady=(0, 8))

        local_status_frame = tk.Frame(dlg, bg=BG_CARD)
        local_status_frame.pack(fill=tk.X, padx=20, pady=(0, 8))

        def connect_local_server(srv_name: str, base_url: str, models: list[str]) -> None:
            existing = next(
                (p for p in self.profiles if normalize_base_url(p.get("base_url", "")) == normalize_base_url(base_url)),
                None,
            )
            if existing is None:
                existing = make_profile(
                    name=srv_name,
                    base_url=base_url,
                    api_key="",
                    default_model=models[0] if models else "",
                    models=models,
                )
                self.profiles.append(existing)
            else:
                existing["models"] = models or existing.get("models", [])
                if not existing.get("default_model") and models:
                    existing["default_model"] = models[0]
            save_profiles(self.profiles)
            self.active_profile_id = existing["id"]
            self._refresh_profile_selector()
            self.status_var.set(self.t("acc_local_added", name=srv_name))
            messagebox.showinfo(self.t("acc_title"), self.t("acc_local_added", name=srv_name), parent=dlg)

        def run_local_scan() -> None:
            detect_btn.configure(state=tk.DISABLED)
            for w in local_status_frame.winfo_children():
                w.destroy()

            def worker() -> None:
                res = detect_local_ai_servers()
                self._safe_after(lambda: show_local_results(res))

            def show_local_results(results: list[dict]) -> None:
                if not dlg.winfo_exists():
                    return
                detect_btn.configure(state=tk.NORMAL)
                for w in local_status_frame.winfo_children():
                    w.destroy()
                for srv in results:
                    row = tk.Frame(
                        local_status_frame,
                        bg=BG_SIDEBAR,
                        highlightthickness=1,
                        highlightbackground=BORDER_SUBTLE,
                        padx=10,
                        pady=5,
                    )
                    row.pack(fill=tk.X, pady=2)
                    tk.Label(
                        row,
                        text=f"{srv['name']}  ({srv['base_url']})",
                        bg=BG_SIDEBAR,
                        fg=FG_TEXT,
                        font=(FONT_MONO, 8),
                    ).pack(side=tk.LEFT)
                    if srv["online"]:
                        self._make_flat_btn(
                            row,
                            text=self.t("acc_local_online", n=len(srv["models"])),
                            command=lambda s=srv: connect_local_server(s["name"], s["base_url"], s["models"]),
                            bg=SUCCESS_SOFT,
                            fg=SUCCESS,
                            font_size=8,
                            bold=True,
                            padx=10,
                            pady=3,
                        ).pack(side=tk.RIGHT)
                    else:
                        tk.Label(
                            row,
                            text=self.t("acc_local_offline"),
                            bg=BG_SIDEBAR,
                            fg=FG_DIM,
                            font=(FONT_UI, 8),
                        ).pack(side=tk.RIGHT)

            threading.Thread(target=worker, daemon=True).start()

        detect_btn = self._make_flat_btn(
            local_bar,
            text=self.t("acc_detect_local"),
            command=run_local_scan,
            bg=BG_HELPER_CARD,
            fg=FG_HELPER,
            hover_bg="#1A303B",
            font_size=8,
            bold=True,
            padx=12,
            pady=5,
        )
        detect_btn.pack(side=tk.LEFT)

        def add_custom_site() -> None:
            cd = tk.Toplevel(dlg)
            cd.title(self.t("acc_add_custom"))
            cd.geometry("460x220")
            cd.transient(dlg)
            cd.grab_set()
            cd.configure(bg=BG_CARD)

            nv = tk.StringVar()
            uv = tk.StringVar()
            tk.Label(cd, text=self.t("acc_custom_name"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="w").pack(
                fill=tk.X, padx=18, pady=(16, 4)
            )
            tk.Entry(
                cd, textvariable=nv, bg=BG_INPUT, fg=FG_TEXT, insertbackground=FG_TEXT, relief=tk.FLAT,
                highlightthickness=1, highlightbackground=BORDER_INPUT, font=(FONT_UI, 9),
            ).pack(fill=tk.X, padx=18, ipady=5)

            tk.Label(cd, text=self.t("acc_custom_url"), bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="w").pack(
                fill=tk.X, padx=18, pady=(10, 4)
            )
            tk.Entry(
                cd, textvariable=uv, bg=BG_INPUT, fg=FG_TEXT, insertbackground=FG_TEXT, relief=tk.FLAT,
                highlightthickness=1, highlightbackground=BORDER_INPUT, font=(FONT_MONO, 9),
            ).pack(fill=tk.X, padx=18, ipady=5)

            def commit_custom() -> None:
                name = nv.get().strip()
                url = uv.get().strip()
                if not name or not url:
                    return
                if not (url.startswith("http://") or url.startswith("https://")):
                    url = "https://" + url
                self.accounts.append(make_custom_account(name, url))
                save_accounts(self.accounts)
                cd.destroy()
                render_account_rows()

            br = tk.Frame(cd, bg=BG_CARD)
            br.pack(fill=tk.X, padx=18, pady=16)
            self._make_flat_btn(br, text=self.t("btn_cancel"), command=cd.destroy, bg=BG_SIDEBAR_ITEM, fg=FG_MUTED, padx=12, pady=5).pack(side=tk.RIGHT)
            self._make_flat_btn(br, text=self.t("btn_add"), command=commit_custom, bg=ACCENT, fg="#FFFFFF", bold=True, padx=16, pady=5).pack(side=tk.RIGHT, padx=(0, 8))

        self._make_flat_btn(
            local_bar,
            text=self.t("acc_add_custom"),
            command=add_custom_site,
            bg=ACCENT_SOFT,
            fg="#93C5FD",
            font_size=8,
            bold=True,
            padx=12,
            pady=5,
        ).pack(side=tk.RIGHT)

        # Scrollable accounts list
        list_wrap = tk.Frame(dlg, bg=BG_SIDEBAR, highlightthickness=1, highlightbackground=BORDER_SUBTLE)
        list_wrap.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 10))

        acc_canvas = tk.Canvas(list_wrap, bg=BG_SIDEBAR, highlightthickness=0, bd=0)
        acc_sb = ttk.Scrollbar(list_wrap, orient=tk.VERTICAL, command=acc_canvas.yview, style="Dark.Vertical.TScrollbar")
        acc_canvas.configure(yscrollcommand=acc_sb.set)
        acc_sb.pack(side=tk.RIGHT, fill=tk.Y)
        acc_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        acc_inner = tk.Frame(acc_canvas, bg=BG_SIDEBAR)
        acc_win = acc_canvas.create_window((0, 0), window=acc_inner, anchor="nw")
        acc_inner.bind("<Configure>", lambda _e: acc_canvas.configure(scrollregion=acc_canvas.bbox("all")))
        acc_canvas.bind("<Configure>", lambda e: acc_canvas.itemconfigure(acc_win, width=e.width))

        def open_and_mark(acc: dict) -> None:
            mode = open_ai_portal(acc.get("login_url", ""), app_window=True)
            acc["signed_in"] = True
            save_accounts(self.accounts)
            msg_key = "acc_opened_app" if mode == "app_window" else "acc_opened_browser"
            self.status_var.set(self.t(msg_key, name=acc["name"]))
            render_account_rows()

        def render_account_rows() -> None:
            for w in acc_inner.winfo_children():
                w.destroy()
            for acc in self.accounts:
                row = tk.Frame(
                    acc_inner,
                    bg=BG_CARD,
                    highlightthickness=1,
                    highlightbackground=BORDER_SUBTLE,
                    padx=12,
                    pady=7,
                )
                row.pack(fill=tk.X, padx=8, pady=3)

                sv = tk.BooleanVar(value=bool(acc.get("signed_in", False)))

                def toggle_signed(a=acc, v=sv) -> None:
                    a["signed_in"] = bool(v.get())
                    save_accounts(self.accounts)

                tk.Checkbutton(
                    row,
                    text="",
                    variable=sv,
                    command=toggle_signed,
                    bg=BG_CARD,
                    selectcolor=BG_INPUT,
                    activebackground=BG_CARD,
                ).pack(side=tk.LEFT, padx=(0, 4))

                info = tk.Frame(row, bg=BG_CARD)
                info.pack(side=tk.LEFT, fill=tk.X, expand=True)
                tk.Label(info, text=acc["name"], bg=BG_CARD, fg=FG_TEXT, font=(FONT_UI, 9, "bold"), anchor="w").pack(
                    fill=tk.X
                )
                sub_lbl = acc.get("login_url", "")
                if acc.get("signed_in"):
                    sub_lbl = f"✓ {self.t('acc_mark_signed')}  •  {sub_lbl}"
                tk.Label(
                    info,
                    text=sub_lbl,
                    bg=BG_CARD,
                    fg=SUCCESS if acc.get("signed_in") else FG_DIM,
                    font=(FONT_MONO, 7),
                    anchor="w",
                ).pack(fill=tk.X)

                if acc.get("custom"):
                    def del_acc(a=acc) -> None:
                        self.accounts = [x for x in self.accounts if x["id"] != a["id"]]
                        save_accounts(self.accounts)
                        render_account_rows()

                    tk.Button(
                        row, text="×", command=del_acc, bg=BG_CARD, fg="#F87171", relief=tk.FLAT, bd=0,
                        font=(FONT_UI, 10, "bold"), padx=6, cursor="hand2",
                    ).pack(side=tk.RIGHT, padx=(4, 0))

                if acc.get("api_key_url"):
                    self._make_flat_btn(
                        row,
                        text=self.t("acc_get_key"),
                        command=lambda u=acc["api_key_url"]: open_ai_portal(u, app_window=False),
                        bg=BG_SIDEBAR_ITEM,
                        fg=FG_MUTED,
                        hover_bg=BG_SIDEBAR_HOVER,
                        hover_fg=FG_TEXT,
                        font_size=8,
                        padx=8,
                        pady=4,
                    ).pack(side=tk.RIGHT, padx=(6, 0))

                self._make_flat_btn(
                    row,
                    text=self.t("acc_open_app"),
                    command=lambda a=acc: open_and_mark(a),
                    bg=ACCENT,
                    fg="#FFFFFF",
                    hover_bg=ACCENT_HOVER,
                    font_size=8,
                    bold=True,
                    padx=12,
                    pady=4,
                ).pack(side=tk.RIGHT, padx=(6, 0))

        render_account_rows()

        # Footer
        footer = tk.Frame(dlg, bg=BG_CARD)
        footer.pack(fill=tk.X, padx=20, pady=(0, 14))
        self._make_flat_btn(
            footer, text=self.t("acc_btn_done"), command=dlg.destroy, bg=ACCENT, fg="#FFFFFF", bold=True, padx=18, pady=6
        ).pack(side=tk.RIGHT)

    # ------------------------------------------------------------------
    # Safety Approval dialog (called from Agent worker thread)
    # ------------------------------------------------------------------

    def _request_tool_approval(
        self,
        tool_name: str,
        args: dict,
        cancel_ctrl: CancelController | None = None,
        run_gen: int | None = None,
    ) -> bool:
        if cancel_ctrl is not None and cancel_ctrl.is_cancelled():
            return False
        if run_gen is not None and run_gen != self._run_gen:
            return False
        if self.auto_approve_turn:
            return True

        evt = threading.Event()
        result = {"approved": False}
        dlg_holder: dict = {"dlg": None}

        def finish_any(ok: bool, allow_all: bool = False) -> None:
            result["approved"] = ok
            if allow_all:
                self.auto_approve_turn = True
            self._pending_approval_close = None
            d = dlg_holder.get("dlg")
            if d is not None:
                dlg_holder["dlg"] = None
                try:
                    if d.winfo_exists():
                        d.destroy()
                except Exception:
                    pass
            evt.set()

        def show_dialog() -> None:
            if (cancel_ctrl is not None and cancel_ctrl.is_cancelled()) or (
                run_gen is not None and run_gen != self._run_gen
            ):
                evt.set()
                return
            dlg = tk.Toplevel(self.root)
            dlg_holder["dlg"] = dlg
            dlg.title(self.t("approve_title"))
            dlg.geometry("620x440")
            dlg.minsize(520, 320)
            dlg.transient(self.root)
            dlg.grab_set()
            dlg.configure(bg=BG_CARD)

            def finish(ok: bool, allow_all: bool = False) -> None:
                finish_any(ok, allow_all=allow_all)

            self._pending_approval_close = lambda: finish_any(False)
            dlg.protocol("WM_DELETE_WINDOW", lambda: finish(False))
            dlg.bind("<Escape>", lambda _e: finish(False))
            dlg.bind("<Control-Return>", lambda _e: finish(True))

            # Pack header first (TOP) and button row second (BOTTOM) so buttons are ALWAYS visible
            header = tk.Label(
                dlg,
                text=self.t("approve_header", name=tool_name),
                bg=BG_CARD,
                fg=FG_TOOL,
                font=(FONT_UI, 12, "bold"),
                anchor="w",
            )
            header.pack(side=tk.TOP, fill=tk.X, padx=20, pady=(16, 6))

            btn_row = tk.Frame(dlg, bg=BG_CARD)
            btn_row.pack(side=tk.BOTTOM, fill=tk.X, padx=20, pady=(8, 16))

            allow_btn = self._make_flat_btn(
                btn_row,
                text=self.t("approve_allow"),
                command=lambda: finish(True),
                bg=ACCENT,
                fg="#FFFFFF",
                hover_bg=ACCENT_HOVER,
                bold=True,
                padx=18,
                pady=7,
            )
            allow_btn.pack(side=tk.RIGHT)

            allow_all_btn = self._make_flat_btn(
                btn_row,
                text=self.t("approve_allow_all"),
                command=lambda: finish(True, allow_all=True),
                bg=BG_SIDEBAR_ITEM,
                fg=FG_TEXT,
                padx=14,
                pady=7,
            )
            allow_all_btn.pack(side=tk.RIGHT, padx=(0, 8))

            deny_btn = self._make_flat_btn(
                btn_row,
                text=self.t("approve_deny"),
                command=lambda: finish(False),
                bg=DANGER_SOFT,
                fg="#FCA5A5",
                bold=True,
                padx=14,
                pady=7,
            )
            deny_btn.pack(side=tk.LEFT)

            # Scrollable preview box fills remaining space cleanly
            preview_wrap = tk.Frame(
                dlg,
                bg=BG_CODE,
                highlightthickness=1,
                highlightbackground=BORDER_INPUT,
            )
            preview_wrap.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=20, pady=(0, 4))

            preview = json.dumps(args, ensure_ascii=False, indent=2)
            box = tk.Text(
                preview_wrap,
                bg=BG_CODE,
                fg=FG_CODE,
                font=(FONT_MONO, 9),
                relief=tk.FLAT,
                bd=0,
                highlightthickness=0,
                wrap=tk.WORD,
                height=10,
                padx=10,
                pady=8,
            )
            sb = ttk.Scrollbar(
                preview_wrap,
                orient=tk.VERTICAL,
                command=box.yview,
                style="Dark.Vertical.TScrollbar",
            )
            box.configure(yscrollcommand=sb.set)
            sb.pack(side=tk.RIGHT, fill=tk.Y)
            box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

            box.insert("1.0", preview[:6000])
            box.configure(state=tk.DISABLED)

            dlg.lift()
            dlg.focus_force()
            allow_btn.focus_set()

        self._safe_after(show_dialog)
        while not evt.wait(0.15):
            if (cancel_ctrl is not None and cancel_ctrl.is_cancelled()) or (
                run_gen is not None and run_gen != self._run_gen
            ):
                self._safe_after(lambda: finish_any(False))
                return False
        return result["approved"]

    # ------------------------------------------------------------------
    # Model fetching
    # ------------------------------------------------------------------

    def fetch_models(self, silent: bool = False) -> None:
        prof = self._get_active_profile()
        if not prof or not is_profile_configured(prof):
            if not silent:
                self.open_settings_dialog()
            return

        self.refresh_btn.configure(state=tk.DISABLED)
        self.status_var.set(self.t("status_loading_models", name=prof["name"]))

        pid = prof["id"]
        url = prof["base_url"]
        key = prof.get("api_key", "")

        def worker() -> None:
            try:
                models = api_get_models(url, key)
                self._safe_after(lambda p=pid, m=models: self._on_models_loaded(p, m))
            except urllib.error.HTTPError as e:
                err_txt = _extract_http_error(e)
                self._safe_after(lambda t=err_txt: self._on_models_error(t, silent))
            except Exception as e:
                err_txt = str(e)
                self._safe_after(lambda t=err_txt: self._on_models_error(t, silent))

        threading.Thread(target=worker, daemon=True).start()

    def _on_models_loaded(self, pid: str, models: list[str]) -> None:
        if self.refresh_btn.winfo_exists():
            self.refresh_btn.configure(state=tk.NORMAL)
        prof = self._get_profile_by_id(pid)
        if prof:
            prof["models"] = models
            # Clear stale unavailable marks if server no longer lists them
            mset = set(models)
            prof["verified_models"] = [m for m in (prof.get("verified_models") or []) if m in mset]
            prof["unavailable_models"] = [m for m in (prof.get("unavailable_models") or []) if m in mset]
            save_profiles(self.profiles)
        if pid == self.active_profile_id:
            if models:
                self._refresh_profile_selector()
                shown = len(filter_ready_models(prof, only_ready=bool(self.only_ready_var.get()))) if prof else len(models)
                self.status_var.set(f"{self.t('status_models_loaded', n=len(models))}  •  {self.t('status_model_count', shown=shown, total=len(models))}")
            else:
                self.status_var.set(self.t("status_models_empty"))

    def check_models_live(self) -> None:
        prof = self._get_active_profile()
        if not prof or not is_profile_configured(prof):
            self.open_settings_dialog()
            return
        candidates = filter_ready_models(prof, only_ready=True)
        if not candidates:
            self.fetch_models(silent=False)
            return

        limit = 30
        if len(candidates) > limit:
            if not messagebox.askyesno(
                self.t("check_many_title"),
                self.t("check_many_body", total=len(candidates), limit=limit),
            ):
                return
            to_test = candidates[:limit]
        else:
            to_test = candidates

        self.check_models_btn.configure(state=tk.DISABLED)
        self.status_var.set(self.t("status_checking_models", n=len(to_test), name=prof["name"]))

        pid = prof["id"]
        url = prof["base_url"]
        key = prof.get("api_key", "")
        pname = prof["name"]

        def worker() -> None:
            ok_list: list[str] = []
            bad_list: list[str] = []
            pool = ThreadPoolExecutor(max_workers=6)
            try:
                futs = {pool.submit(probe_single_model, url, key, m, 8): m for m in to_test}
                for fut in as_completed(futs):
                    m = futs[fut]
                    try:
                        status = fut.result()
                    except Exception:
                        status = "unknown"
                    if status == "ok":
                        ok_list.append(m)
                    elif status == "unavailable":
                        bad_list.append(m)
            finally:
                pool.shutdown(wait=False, cancel_futures=True)
            self._safe_after(lambda p=pid, ok=ok_list, bad=bad_list, pn=pname: self._on_models_checked(p, ok, bad, pn))

        threading.Thread(target=worker, daemon=True).start()

    def _on_models_checked(self, pid: str, ok_list: list[str], bad_list: list[str], pname: str) -> None:
        if hasattr(self, "check_models_btn") and self.check_models_btn.winfo_exists():
            self.check_models_btn.configure(state=tk.NORMAL)
        prof = self._get_profile_by_id(pid)
        if prof:
            v_set = set(prof.get("verified_models") or []) | set(ok_list)
            u_set = set(prof.get("unavailable_models") or []) | set(bad_list)
            v_set -= set(bad_list)
            u_set -= set(ok_list)
            prof["verified_models"] = sorted(v_set)
            prof["unavailable_models"] = sorted(u_set)
            save_profiles(self.profiles)
        if pid == self.active_profile_id:
            self._refresh_profile_selector()
        self.status_var.set(self.t("status_check_models_done", ok=len(ok_list), bad=len(bad_list), name=pname))

    def _on_models_error(self, err: str, silent: bool) -> None:
        if self.refresh_btn.winfo_exists():
            self.refresh_btn.configure(state=tk.NORMAL)
        self.status_var.set(self.t("status_models_err"))
        if not silent:
            messagebox.showerror(self.t("err_load_models_title"), err)

    # ------------------------------------------------------------------
    # Sending messages (Chat / Team / Agent + Rules & Skills injection)
    # ------------------------------------------------------------------

    def send_message(self) -> None:
        if self.is_sending:
            return

        leader_prof, leader_model, leader_type = self._get_leader()
        if not leader_prof or not is_profile_configured(leader_prof):
            self.open_settings_dialog()
            return

        text = self.input_box.get("1.0", tk.END).strip()
        if not text and not self.attached_images and not self.attached_files and not self.attached_folder:
            return

        if not leader_model:
            messagebox.showwarning(self.t("warn_no_model_title"), self.t("warn_no_model_body"))
            return

        agent_on = bool(self.agent_mode_var.get())
        workspace = self.attached_folder
        if agent_on and not workspace:
            picked = filedialog.askdirectory(title=self.t("pick_agent_folder_title"))
            if not picked:
                return
            workspace = picked
            self.attached_folder = picked
            self._refresh_chips()

        active = self._get_active_profile()
        if active and active["id"] == leader_prof["id"]:
            active["default_model"] = self.model_var.get().strip()
            save_profiles(self.profiles)

        self.input_box.delete("1.0", tk.END)
        self.stop_event.clear()
        self.auto_approve_turn = False

        display_parts: list[str] = []
        context_blocks: list[str] = []

        if self.attached_folder:
            display_parts.append(f"[📁 {os.path.basename(self.attached_folder) or self.attached_folder}]")
            if not agent_on:
                context_blocks.append(build_folder_context(self.attached_folder))

        for fp in self.attached_files:
            display_parts.append(f"[📄 {os.path.basename(fp)}]")
            context_blocks.append(f"[File: {fp}]\n{read_text_file_safe(fp)}")

        images_to_send = list(self.attached_images)
        for ip in images_to_send:
            display_parts.append(f"[🖼 {os.path.basename(ip)}]")

        display_text = "\n".join(filter(None, [" ".join(display_parts), text]))
        api_text = "\n\n".join(filter(None, [*context_blocks, text]))

        self.attached_images.clear()
        self.attached_files.clear()
        self._refresh_chips()

        conv = self._get_active_conversation()
        if not conv["messages"]:
            title_src = text or " ".join(display_parts) or self.t("new_chat_title")
            conv["title"] = title_src.replace("\n", " ").strip()[:36]
            self._refresh_sidebar()

        user_msg = {"role": "user", "content": display_text}
        conv["messages"].append(user_msg)
        conv["updated_at"] = time.time()

        sys_ctx = self._active_system_context()
        payload_messages: list[dict] = []
        if sys_ctx:
            payload_messages.append({"role": "system", "content": sys_ctx})

        for idx, m in enumerate(conv["messages"]):
            if m.get("role") not in {"system", "user", "assistant"} or m.get("error"):
                continue
            if idx == len(conv["messages"]) - 1 and m.get("role") == "user":
                if images_to_send:
                    parts: list[dict] = []
                    if api_text:
                        parts.append({"type": "text", "text": api_text})
                    for ip in images_to_send:
                        try:
                            parts.append({"type": "image_url", "image_url": {"url": encode_image_data_url(ip)}})
                        except Exception:
                            pass
                    payload_messages.append({"role": "user", "content": parts})
                else:
                    payload_messages.append({"role": "user", "content": api_text})
            else:
                payload_messages.append({"role": m["role"], "content": m["content"]})

        self._render_active_conversation()
        self._save_conversations()
        self._run_gen += 1
        run_gen = self._run_gen
        cancel_ctrl = CancelController()
        self._active_cancel = cancel_ctrl
        self._set_running_state(True)

        helpers = self._get_enabled_helpers() if self.team_config.get("enabled") else []
        conv_id = conv["id"]

        def worker() -> None:
            try:
                if helpers:
                    self._run_team_pipeline(
                        conv_id=conv_id,
                        leader_prof=leader_prof,
                        leader_model=leader_model,
                        leader_type=leader_type,
                        helpers=helpers,
                        base_messages=payload_messages,
                        user_text=api_text,
                        sys_ctx=sys_ctx,
                        agent_on=agent_on,
                        workspace=workspace,
                        run_gen=run_gen,
                        cancel_ctrl=cancel_ctrl,
                    )
                elif agent_on and workspace:
                    self._run_agent_loop(
                        conv_id=conv_id,
                        prof=leader_prof,
                        model=leader_model,
                        messages=payload_messages,
                        workspace=workspace,
                        sys_ctx=sys_ctx,
                        run_gen=run_gen,
                        cancel_ctrl=cancel_ctrl,
                    )
                else:
                    self._safe_after(
                        lambda rg=run_gen: self.status_var.set(self.t("status_waiting_reply", model=leader_model))
                        if rg == self._run_gen
                        else None
                    )
                    data = api_chat(
                        leader_prof["base_url"],
                        leader_prof.get("api_key", ""),
                        leader_model,
                        payload_messages,
                        timeout=60,
                        cancel_ctrl=cancel_ctrl,
                    )
                    self._safe_after(lambda d=data, rg=run_gen: self._finish_single_reply(conv_id, leader_model, d, rg))
            except RequestCancelledError:
                self._safe_after(lambda rg=run_gen: self._finish_stopped(rg))
            except urllib.error.HTTPError as e:
                err_txt = _extract_http_error(e)
                self._safe_after(lambda t=err_txt, rg=run_gen: self._finish_error(conv_id, t, rg))
            except Exception as e:
                err_txt = str(e)
                self._safe_after(lambda t=err_txt, rg=run_gen: self._finish_error(conv_id, t, rg))

        threading.Thread(target=worker, daemon=True).start()

    def _run_team_pipeline(
        self,
        conv_id: str,
        leader_prof: dict,
        leader_model: str,
        leader_type: str,
        helpers: list[dict],
        base_messages: list[dict],
        user_text: str,
        sys_ctx: str,
        agent_on: bool,
        workspace: str | None,
        run_gen: int,
        cancel_ctrl: CancelController,
    ) -> None:
        if not self._is_run_active(run_gen, cancel_ctrl):
            raise RequestCancelledError("Cancelled")
        self._safe_after(
            lambda rg=run_gen: self.status_var.set(self.t("status_leader_planning", model=leader_model))
            if rg == self._run_gen
            else None
        )

        roster_lines = [
            f'- id="{h["id"]}", role="{h["role"]}", model_type="{h.get("model_type", "general")}", model="{h["model"]}"'
            for h in helpers
        ]
        plan_system = (
            f"You are the Leader AI (model_type={leader_type}) coordinating a parallel team of helper models. "
            "Assign subtasks based on each helper's model_type and role for maximum speed and quality.\n"
            "Available helpers:\n"
            + "\n".join(roster_lines)
            + "\n\nRespond ONLY with valid JSON:\n"
            '{"strategy": "short plan", "tasks": [{"helper_id": "<id>", "task": "<specific task>"}]}'
        )
        if sys_ctx:
            plan_system = f"{sys_ctx}\n\n{plan_system}"

        plan_msgs = [{"role": "system", "content": plan_system}, {"role": "user", "content": user_text}]
        plan_resp = api_chat(
            leader_prof["base_url"],
            leader_prof.get("api_key", ""),
            leader_model,
            plan_msgs,
            timeout=60,
            cancel_ctrl=cancel_ctrl,
        )
        plan_msg = (plan_resp.get("choices") or [{}])[0].get("message") or {}
        plan_raw = plan_msg.get("content") or ""
        plan_usage = plan_resp.get("usage") or {}

        plan_obj = parse_delegation_plan(plan_raw)
        helper_map = {h["id"]: h for h in helpers}
        assigned_tasks: list[tuple[dict, str]] = []
        strategy = ""

        if plan_obj and isinstance(plan_obj.get("tasks"), list):
            strategy = str(plan_obj.get("strategy") or "").strip()
            for t in plan_obj["tasks"]:
                if not isinstance(t, dict):
                    continue
                hid = str(t.get("helper_id") or "")
                htask = str(t.get("task") or "").strip()
                if hid in helper_map and htask:
                    assigned_tasks.append((helper_map[hid], htask))

        if not assigned_tasks:
            strategy = "Parallel broadcast to all enabled helpers."
            assigned_tasks = [(h, user_text) for h in helpers]

        plan_lines = [strategy] if strategy else []
        for h, t in assigned_tasks:
            plan_lines.append(f"• [{h['role']} | {h.get('model_type', 'general')} | {h['model']}]: {t}")

        plan_card = {
            "role": "plan",
            "model": plan_resp.get("model") or leader_model,
            "content": "\n".join(plan_lines),
            "prompt_tokens": plan_usage.get("prompt_tokens"),
            "completion_tokens": plan_usage.get("completion_tokens"),
            "tokens": plan_usage.get("total_tokens"),
        }
        self._safe_after(
            lambda c=plan_card, rg=run_gen: self._append_msg_live(conv_id, c) if rg == self._run_gen else None
        )

        if not self._is_run_active(run_gen, cancel_ctrl):
            raise RequestCancelledError("Cancelled")

        self._safe_after(
            lambda rg=run_gen, n=len(assigned_tasks): self.status_var.set(self.t("status_helpers_running", n=n))
            if rg == self._run_gen
            else None
        )

        def call_helper(h: dict, task: str) -> tuple[dict, str, dict, str]:
            try:
                if cancel_ctrl.is_cancelled():
                    return h, "[Cancelled]", {}, h["model"]
                sys_p = (
                    f"You are a helper AI (role='{h['role']}', model_type='{h.get('model_type', 'general')}'). "
                    "Complete the assigned task concisely and accurately."
                )
                if sys_ctx:
                    sys_p = f"{sys_ctx}\n\n{sys_p}"
                resp = api_chat(
                    h["profile"]["base_url"],
                    h["profile"].get("api_key", ""),
                    h["model"],
                    [{"role": "system", "content": sys_p}, {"role": "user", "content": task}],
                    timeout=60,
                    cancel_ctrl=cancel_ctrl,
                )
                txt = ((resp.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
                return h, txt, resp.get("usage") or {}, resp.get("model") or h["model"]
            except RequestCancelledError:
                return h, "[Cancelled]", {}, h["model"]
            except Exception as e:
                return h, f"[Helper error]: {e}", {}, h["model"]

        helper_results: list[str] = []
        pool = ThreadPoolExecutor(max_workers=min(len(assigned_tasks), 6))
        try:
            futs = [pool.submit(call_helper, h, t) for h, t in assigned_tasks]
            for fut in as_completed(futs):
                if not self._is_run_active(run_gen, cancel_ctrl):
                    raise RequestCancelledError("Cancelled")
                h, h_txt, h_usage, h_model = fut.result()
                if not self._is_run_active(run_gen, cancel_ctrl):
                    raise RequestCancelledError("Cancelled")
                helper_results.append(f"--- [{h['role']} | {h.get('model_type', 'general')} | {h_model}] ---\n{h_txt}")
                h_card = {
                    "role": "helper",
                    "helper_role": h["role"],
                    "model_type": h.get("model_type", "general"),
                    "model": h_model,
                    "content": h_txt,
                    "prompt_tokens": h_usage.get("prompt_tokens"),
                    "completion_tokens": h_usage.get("completion_tokens"),
                    "tokens": h_usage.get("total_tokens"),
                }
                self._safe_after(
                    lambda c=h_card, rg=run_gen: self._append_msg_live(conv_id, c) if rg == self._run_gen else None
                )
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

        if not self._is_run_active(run_gen, cancel_ctrl):
            raise RequestCancelledError("Cancelled")

        reply_lang_hint = "English" if self.lang == "en" else "Vietnamese"
        synth_msgs = list(base_messages) + [
            {
                "role": "user",
                "content": (
                    f"Below are the parallel Helper results. Synthesize a clear, cohesive final answer in {reply_lang_hint} "
                    "(and invoke workspace tools if Agent Mode is enabled):\n\n"
                    + "\n\n".join(helper_results)
                ),
            }
        ]
        if agent_on and workspace:
            self._run_agent_loop(
                conv_id=conv_id,
                prof=leader_prof,
                model=leader_model,
                messages=synth_msgs,
                workspace=workspace,
                sys_ctx=sys_ctx,
                run_gen=run_gen,
                cancel_ctrl=cancel_ctrl,
            )
        else:
            self._safe_after(
                lambda rg=run_gen: self.status_var.set(self.t("status_leader_synth", model=leader_model))
                if rg == self._run_gen
                else None
            )
            final_resp = api_chat(
                leader_prof["base_url"],
                leader_prof.get("api_key", ""),
                leader_model,
                synth_msgs,
                timeout=60,
                cancel_ctrl=cancel_ctrl,
            )
            self._safe_after(lambda d=final_resp, rg=run_gen: self._finish_single_reply(conv_id, leader_model, d, rg))

    def _run_agent_loop(
        self,
        conv_id: str,
        prof: dict,
        model: str,
        messages: list[dict],
        workspace: str,
        sys_ctx: str = "",
        run_gen: int = 0,
        cancel_ctrl: CancelController | None = None,
    ) -> None:
        reply_lang_hint = "English" if self.lang == "en" else "Vietnamese"
        agent_sys = (
            f"You are an AI Coding Agent working directly in folder: {workspace}\n"
            "Use the available tools (list_files, search_text, read_file, write_file, edit_file, run_command) "
            f"to inspect and complete the user's request. Reply clearly in {reply_lang_hint} when done."
        )
        if sys_ctx:
            agent_sys = f"{sys_ctx}\n\n{agent_sys}"

        loop_msgs = [{"role": "system", "content": agent_sys}] + [m for m in messages if m.get("role") != "system"]

        for step in range(1, MAX_AGENT_STEPS + 1):
            if not self._is_run_active(run_gen, cancel_ctrl):
                raise RequestCancelledError("Cancelled")

            self._safe_after(
                lambda s=step, rg=run_gen: self.status_var.set(
                    self.t("status_agent_step", step=s, max_steps=MAX_AGENT_STEPS, model=model)
                )
                if rg == self._run_gen
                else None
            )
            resp = api_chat(
                prof["base_url"],
                prof.get("api_key", ""),
                model,
                loop_msgs,
                tools=WORKSPACE_TOOLS,
                tool_choice="auto",
                timeout=60,
                cancel_ctrl=cancel_ctrl,
            )
            if not self._is_run_active(run_gen, cancel_ctrl):
                raise RequestCancelledError("Cancelled")
            choice = (resp.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            tool_calls = msg.get("tool_calls") or []
            content = msg.get("content") or ""

            if not tool_calls:
                self._safe_after(lambda r=resp, rg=run_gen: self._finish_single_reply(conv_id, model, r, rg))
                return

            loop_msgs.append({"role": "assistant", "content": content or None, "tool_calls": tool_calls})

            if content.strip():
                note_card = {
                    "role": "assistant",
                    "model": resp.get("model") or model,
                    "content": content.strip(),
                    "reasoning": msg.get("reasoning_content") or "",
                }
                self._safe_after(
                    lambda c=note_card, rg=run_gen: self._append_msg_live(conv_id, c) if rg == self._run_gen else None
                )

            for tc in tool_calls:
                if not self._is_run_active(run_gen, cancel_ctrl):
                    raise RequestCancelledError("Cancelled")

                tc_id = tc.get("id") or uuid.uuid4().hex[:8]
                fn = tc.get("function") or {}
                fn_name = fn.get("name") or "unknown"
                raw_args = fn.get("arguments") or "{}"
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except Exception:
                    args = {}

                if fn_name in SENSITIVE_TOOLS:
                    self._safe_after(
                        lambda n=fn_name, rg=run_gen: self.status_var.set(self.t("status_wait_approval", name=n))
                        if rg == self._run_gen
                        else None
                    )
                    approved = self._request_tool_approval(fn_name, args, cancel_ctrl=cancel_ctrl, run_gen=run_gen)
                    if not self._is_run_active(run_gen, cancel_ctrl):
                        raise RequestCancelledError("Cancelled")
                    if not approved:
                        tool_result = "User denied executing this tool action."
                        status_tag = "denied"
                    else:
                        tool_result = execute_tool(workspace, fn_name, args, cancel_ctrl=cancel_ctrl)
                        status_tag = "error" if tool_result.startswith("Lỗi") else "ok"
                else:
                    tool_result = execute_tool(workspace, fn_name, args, cancel_ctrl=cancel_ctrl)
                    status_tag = "error" if tool_result.startswith("Lỗi") else "ok"

                preview_arg = json.dumps(args, ensure_ascii=False)
                if len(preview_arg) > 220:
                    preview_arg = preview_arg[:220] + "…"
                preview_res = tool_result if len(tool_result) <= 900 else tool_result[:900] + "\n... (truncated)"

                summary_lbl = (
                    self.t("tool_denied")
                    if status_tag == "denied"
                    else (self.t("tool_error") if status_tag == "error" else self.t("tool_ok"))
                )
                tool_card = {
                    "role": "tool",
                    "tool_name": fn_name,
                    "status": status_tag,
                    "summary": summary_lbl,
                    "content": self.t("tool_summary_label", args=preview_arg, res=preview_res),
                }
                self._safe_after(
                    lambda c=tool_card, rg=run_gen: self._append_msg_live(conv_id, c) if rg == self._run_gen else None
                )

                loop_msgs.append({
                    "role": "tool",
                    "tool_call_id": tc_id,
                    "content": tool_result[:12000],
                })

        self._safe_after(
            lambda rg=run_gen: self._finish_error(conv_id, f"Reached max limit of {MAX_AGENT_STEPS} agent steps.", rg)
        )

    def _finish_single_reply(self, conv_id: str, requested_model: str, data: dict, run_gen: int | None = None) -> None:
        if run_gen is not None and run_gen != self._run_gen:
            return
        self._active_cancel = None
        self._set_running_state(False)
        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        content = msg.get("content") or ""
        reasoning = msg.get("reasoning_content") or ""
        returned_model = data.get("model") or requested_model
        usage = data.get("usage") or {}
        total_tokens = usage.get("total_tokens")

        ai_msg = {
            "role": "assistant",
            "content": content,
            "model": returned_model,
            "reasoning": reasoning,
            "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"),
            "tokens": total_tokens,
        }
        # Auto-mark responding model as verified on active profile
        active = self._get_active_profile()
        if active and requested_model:
            vs = set(active.get("verified_models") or [])
            us = set(active.get("unavailable_models") or [])
            if requested_model not in vs or requested_model in us:
                vs.add(requested_model)
                us.discard(requested_model)
                active["verified_models"] = sorted(vs)
                active["unavailable_models"] = sorted(us)
                save_profiles(self.profiles)

        self._append_msg_live(conv_id, ai_msg)
        if total_tokens:
            self.status_var.set(f"{self.t('status_ready')}  •  {returned_model}  •  {total_tokens:,} tokens")
        else:
            self.status_var.set(f"{self.t('status_ready')}  •  {returned_model}")

    def _finish_stopped(self, run_gen: int | None = None) -> None:
        if run_gen is not None and run_gen != self._run_gen:
            return
        self._active_cancel = None
        self._set_running_state(False)
        self.status_var.set(self.t("status_stopped"))

    def _finish_error(self, conv_id: str, err: str, run_gen: int | None = None) -> None:
        if run_gen is not None and run_gen != self._run_gen:
            return
        self._active_cancel = None
        self._set_running_state(False)
        err_msg = {"role": "assistant", "content": f"Error: {err}", "error": True}
        if conv_id == self.active_id:
            prev_len = len(self.bubble_texts)
            self._add_bubble(err_msg)
            for tw in self.bubble_texts[prev_len:]:
                if tw.winfo_exists():
                    self._resize_text_widget(tw, force_layout=True)
            self._scroll_to_bottom()
        self.status_var.set(self.t("status_api_error"))


def main() -> None:
    enable_dpi_awareness()
    root = tk.Tk()
    AIChatApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
