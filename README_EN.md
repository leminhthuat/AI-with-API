# AI-with-API

A lightweight AI chat & Coding Agent desktop app featuring a modern Antigravity-inspired dark UI, **Vietnamese / English** bilingual switching, full compatibility with any OpenAI-compatible API, and support for installing additional libraries.

## Download and Install

Download the latest builds from [GitHub Releases](https://github.com/leminhthuat/AI-with-API/releases/latest):

- **Windows 10/11 (64-bit):** download and run `AI-with-API.exe`. It is standalone and does not require Python.
- **Ubuntu (64-bit):** download the `.deb` file and open it with App Center/Software Install. Then launch **AI-with-API** from the applications menu. The package installs the required Python and Tkinter dependencies, runs `gui.py`, and stores app data in `~/.local/share/aichat`.
- See [README.MD](README.MD) for installation and usage, and [README_VN.md](README_VN.md) for Vietnamese documentation.

## License and Intended Use

This application is intended only for personal use, research, and education, and is not for commercial use. Original application code and assets are covered by the [Non-Commercial License](LICENSE); third-party components remain under their own terms in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Run Directly (Windows)

Double-click `dist\AI-with-API.exe` (standalone executable) or `AI-with-API.bat`.

## Key Features

1. **Language Switcher (`🌐 EN / VI`):**
   - Toggle instantaneously between English and Vietnamese from the top bar; preference is saved in `settings.json`.

2. **Multi-API Manager (`⚙ Settings`):**
   - Add, edit, and remove multiple API profiles (OpenAI, DeepSeek, OpenRouter, Gemini, Groq, Together, Mistral, xAI, Ollama, LM Studio, or any custom URL).
   - Pick from Base URL presets or edit the URL manually.
   - Switch active API and Model directly from the top toolbar.
   - Saved locally in `providers.json` (excluded via `.gitignore`).

3. **AI Team — 1 Leader + Multiple Helpers (`👥 Team`):**
   - Select the **API**, **AI Model Type** (`General`, `Reasoning`, `Coding`, `Fast / Light`, `Vision`, `Research`), and specific **Model ID** (with a per-row **↻** fetch-models button) for the **Leader** and each **Helper**.
   - Helpers run in parallel with custom roles (`Code`, `Review`, `Research`, etc.).
   - Clear step-by-step cards in chat: **👑 Leader plan** → **⚡ Parallel Helper results** → **✦ Final synthesis**.

4. **Agent Mode (`🤖 Agent: ON/OFF`):**
   - Automatically invokes workspace tools in your chosen **📁 Workspace folder**: `list_files`, `search_text`, `read_file`, `write_file`, `edit_file`, `run_command`.
   - Safety approval prompt (**Allow** / **Allow all this turn** / **Deny**) before writing files, editing files, or running PowerShell commands.
   - **■ Stop** button to cancel execution at any time.

5. **System Rules (`📜 Rules`):**
   - Add, edit, delete, toggle on/off, or import rules from `.md` / `.txt` files.
   - Enabled rules are automatically injected into Chat, Leader, Helper, and Agent prompts.

6. **Skills, Plugins & Extensions Library (`🧩 Skills & Plugins`):**
   - **Sync Antigravity PC (`⟳ Sync Antigravity PC`):** scans and updates skills, plugins, and extensions installed in Antigravity on your PC (preserving your enabled toggles).
   - **Scan AI Libraries:** scans standard local folders for **Gemini** (`~/.gemini`), **Claude** (`~/.claude`), **OpenAI / Codex** (`~/.codex`, `~/.agents`), and **Cursor** (`~/.cursor`).
   - **Manual Import:** add any local file/folder or paste a GitHub URL (`SKILL.md`, `plugin.json`, `AGENTS.md`, `README.md`).
   - **Bulk Actions:** built-in **☑ Select all**, **✓ Activate all**, and **○ Deactivate all** buttons directly under the list.
   - **Update & Push Back:** refresh any item from its source, or push a selected skill back into Antigravity on this PC (`~/.gemini/config/skills/<name>/SKILL.md`) with confirmation.

7. **AI Accounts — No API Key Yet (`🔑 AI Accounts (No API)`):**
   - Quickly open official sign-in portals for **ChatGPT, Google Gemini, Claude, DeepSeek, Grok, Perplexity, Copilot, Mistral, Qwen, Kimi, Poe, Meta AI, OpenRouter, Groq** (plus custom AI sites) in a clean standalone app window (`Edge/Chrome --app`), keeping cookies, 2FA, and passkeys safe.
   - Includes **Get API Key** shortcuts and **🔍 Detect Local AI** to auto-connect free local **Ollama / LM Studio** servers.

8. **Full Copy Support & Crisp Vietnamese Rendering:**
   - Select and copy any message or tool card directly (`Ctrl+C`, right-click) or via the **Copy** button.
   - DPI awareness and tuned line spacing keep Vietnamese diacritics crisp and legible.

## Terminal Mode (CLI)

```powershell
python chat.py
```

Vietnamese documentation: [README_VN.md](README_VN.md)
