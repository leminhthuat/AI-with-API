#!/usr/bin/env python3
"""Bilingual UI strings (Vietnamese / English) for AI with API."""

TRANSLATIONS: dict[str, dict[str, str]] = {
    "vi": {
        "app_title": "AI with API",
        "new_chat": "+  Cuộc trò chuyện mới",
        "history_header": "LỊCH SỬ TRÒ CHUYỆN",
        "new_chat_title": "Cuộc trò chuyện mới",
        "btn_team_sidebar": "👥  Quản lý Đội ngũ AI",
        "btn_rules_sidebar": "📜  Quy tắc (Rules)",
        "btn_skills_sidebar": "🧩  Skills & Plugins",
        "btn_accounts_sidebar": "🔑  Tài khoản AI (No API)",
        "btn_apis_sidebar": "⚙  Quản lý nhiều API",
        "btn_delete_chat": "Xóa cuộc trò chuyện",
        "label_api": "API",
        "label_model": "Model",
        "agent_off": "🤖 Agent: TẮT",
        "agent_on": "🤖 Agent: BẬT",
        "team_btn_off": "👥 Đội ngũ",
        "team_btn_on": "👑 Team (1+{n})",
        "chk_reasoning": "Suy luận",
        "chk_only_ready": "Chỉ model sẵn sàng",
        "btn_check_models": "✓ Lọc live",
        "status_checking_models": "Đang kiểm tra {n} model trên {name}...",
        "status_check_models_done": "Sẵn sàng: {ok} • Đã ẩn lỗi: {bad} ({name})",
        "status_model_count": "{shown}/{total} model",
        "check_many_title": "Danh sách model lớn",
        "check_many_body": "API này có {total} model chat. Sẽ kiểm tra nhanh {limit} model đầu để tránh chậm/quá hạn mức. Tiếp tục?",
        "btn_settings": "⚙  Cài đặt",
        "btn_tokens": "Tokens: {cur} / {total}",
        "btn_lang": "VI / EN",
        "btn_lang_title": "Switch language to English",
        "composer_paste": "📷 Dán ảnh",
        "composer_file": "📄 Đính file",
        "composer_folder": "📁 Thư mục làm việc",
        "composer_hint": "Enter gửi  •  Shift+Enter xuống dòng",
        "btn_send": "Gửi  ↑",
        "btn_stop": "■ Dừng",
        "status_ready": "Sẵn sàng",
        "status_need_config": "Chưa cấu hình — bấm '⚙ Cài đặt' để thêm API Key & Base URL.",
        "status_using_api": "Đang dùng API: {name} ({endpoint})",
        "status_copied": "Đã sao chép nội dung vào clipboard",
        "status_agent_on_no_ws": "Agent Mode đã BẬT — hãy chọn '📁 Thư mục làm việc' trước khi giao việc.",
        "status_agent_on_ws": "Agent Mode đã BẬT trên: {folder}",
        "status_agent_off": "Agent Mode đã TẮT (chế độ chat thường)",
        "status_stopping": "Đang dừng tác vụ hiện tại...",
        "status_stopped": "Đã dừng theo yêu cầu của bạn.",
        "status_pasted_img": "Đã dán hình: {name}",
        "status_attached_files": "Đã đính kèm {n} file",
        "status_workspace": "Thư mục làm việc: {path}",
        "status_loading_models": "Đang tải danh sách model từ {name}...",
        "status_models_loaded": "Đã tải {n} model",
        "status_models_empty": "Server không trả về danh sách model (có thể nhập tay)",
        "status_models_err": "Không tải được danh sách model (vẫn có thể nhập tay)",
        "status_waiting_reply": "Đang chờ {model} trả lời...",
        "status_leader_planning": "👑 Leader ({model}) đang lập kế hoạch phân công...",
        "status_helpers_running": "⚡ Đang chạy song song {n} Helper...",
        "status_leader_synth": "👑 Leader ({model}) đang tổng hợp kết quả...",
        "status_agent_step": "🤖 Agent bước {step}/{max_steps} ({model})...",
        "status_wait_approval": "Chờ bạn xác nhận quyền cho '{name}'...",
        "status_api_error": "Có lỗi khi gọi API",
        "status_saved_apis": "Đã lưu {n} cấu hình API",
        "status_saved_team": "Đã lưu Đội ngũ AI ({state})",
        "status_saved_rules": "Đã lưu {n} quy tắc ({active} đang bật)",
        "status_saved_ext": "Đã cập nhật Skills & Plugins ({active} đang bật)",
        "status_lang_changed": "Đã chuyển giao diện sang Tiếng Việt",
        "empty_subtitle": (
            "Hỗ trợ nhiều API • Đội ngũ Leader + Helper chọn loại model • Agent Mode\n"
            "Bấm '⚙ Cài đặt' để thêm API, '👥 Đội ngũ' để phân công, '📜 Quy tắc' hoặc '🧩 Skills & Plugins'."
        ),
        "role_you": "Bạn",
        "role_leader_plan": "👑 Leader phân công ({model})",
        "role_error": "Lỗi kết nối / API",
        "label_reasoning": "Suy luận:",
        "btn_copy": "Copy",
        "btn_copied": "✓ Đã copy",
        "ctx_copy": "Sao chép",
        "ctx_select_all": "Chọn tất cả",
        "btn_close": "Đóng",
        "btn_cancel": "Hủy",
        "btn_save": "Lưu",
        "btn_save_all": "Lưu tất cả",
        "btn_add": "+ Thêm",
        "btn_delete": "Xóa",
        "btn_show": "Hiện",
        "btn_hide": "Ẩn",
        "btn_fetch_models": "↻ Tải model",
        "state_on": "BẬT",
        "state_off": "TẮT",
        "endpoint_none": "Chưa thêm API",
        "endpoint_invalid": "Endpoint: (chưa hợp lệ)",
        "no_img_title": "Không có hình trong clipboard",
        "no_img_body": (
            "Hãy chụp màn hình (Win+Shift+S) hoặc copy hình ảnh rồi thử lại, "
            "hoặc dùng nút 'Đính file' để chọn file ảnh."
        ),
        "pick_files_title": "Chọn file làm việc",
        "pick_folder_title": "Chọn thư mục làm việc",
        "pick_agent_folder_title": "Chọn thư mục làm việc cho Agent",
        "warn_no_model_title": "Chưa chọn Model",
        "warn_no_model_body": "Hãy chọn hoặc nhập tên Model ở thanh trên.",
        "err_load_models_title": "Lỗi tải model",
        "token_dlg_title": "Thống kê Token",
        "token_dlg_header": "Thống kê sử dụng Token",
        "token_dlg_body": (
            "Cuộc trò chuyện hiện tại:\n"
            "  • Prompt tokens:      {cp:,}\n"
            "  • Completion tokens:  {cc:,}\n"
            "  • Tổng:               {ct:,}\n\n"
            "Tất cả ({count} cuộc trò chuyện đã lưu):\n"
            "  • Prompt tokens:      {ap:,}\n"
            "  • Completion tokens:  {ac:,}\n"
            "  • Tổng:               {at:,}\n\n"
            "Số API đã lưu: {apis}\n"
            "Quy tắc đang bật: {rules}  •  Skills/Plugins đang bật: {exts}"
        ),
        # Settings dialog
        "settings_title": "Quản lý API — AI with API",
        "settings_header": "⚙  Quản lý nhiều API (OpenAI-compatible)",
        "settings_sub": "Thêm nhiều API từ các nền tảng khác nhau để đổi nhanh hoặc phối hợp Leader + Helper.",
        "settings_name": "Tên hiển thị",
        "settings_key": "API Key (để trống nếu dùng Ollama / LM Studio local)",
        "settings_url": "Base URL (chọn gợi ý hoặc tự chỉnh sửa)",
        "settings_model": "Model mặc định",
        "settings_saved_models": "{n} model đã lưu",
        "settings_loading": "Đang tải model...",
        "settings_keep_one_title": "Không thể xóa",
        "settings_keep_one_body": "Cần giữ lại ít nhất 1 cấu hình API.",
        "settings_bad_url_title": "Base URL chưa hợp lệ",
        "settings_bad_url_body": (
            "API '{name}' có Base URL không hợp lệ.\n"
            "Vui lòng nhập bắt đầu bằng http:// hoặc https://"
        ),
        # Team dialog
        "team_title": "Quản lý Đội ngũ AI — Leader & Helper",
        "team_header": "👑  Đội ngũ AI (Leader phân công + Helper song song)",
        "team_sub": (
            "Chọn API, Loại model (Coding, Reasoning, Fast…) và Model cụ thể cho Leader & từng Helper."
        ),
        "team_enable": "Bật chế độ Leader phân công cho các Helper",
        "team_leader_box": "👑 Leader (phân công & tổng hợp)",
        "team_helpers_label": "⚡ Các model hỗ trợ (chạy song song)",
        "team_col_api": "API",
        "team_col_type": "Loại model",
        "team_col_model": "Model AI",
        "team_col_role": "Vai trò",
        "team_add_helper": "+ Thêm model hỗ trợ",
        "team_save": "Lưu đội ngũ",
        "team_need_api_title": "Chưa có API",
        "team_need_api_body": "Vui lòng vào '⚙ Cài đặt' thêm ít nhất 1 API trước.",
        # Approval dialog
        "approve_title": "Xác nhận thao tác Agent",
        "approve_header": "⚠  Agent muốn chạy: {name}",
        "approve_deny": "Từ chối",
        "approve_allow_all": "Cho phép tất cả lượt này",
        "approve_allow": "Cho phép",
        "tool_denied": "Từ chối",
        "tool_error": "Lỗi",
        "tool_ok": "OK",
        "tool_summary_label": "Tham số: {args}\n\nKết quả:\n{res}",
        # Rules dialog
        "rules_title": "Quản lý Quy tắc (Rules) — AI with API",
        "rules_header": "📜  Quy tắc làm việc (System Rules)",
        "rules_sub": "Các quy tắc đang bật sẽ tự động được áp dụng cho Chat, Leader, Helper và Agent.",
        "rules_name": "Tên quy tắc",
        "rules_enabled": "Bật quy tắc này",
        "rules_content": "Nội dung quy tắc (Markdown / văn bản)",
        "rules_import": "📂 Nhập file",
        "rules_add": "+ Thêm quy tắc",
        "rules_save": "Lưu quy tắc",
        "rules_empty_note": "Chưa có quy tắc nào. Bấm '+ Thêm quy tắc' hoặc 'Nhập file'.",
        "rules_imported": "Đã nhập quy tắc từ file: {name}",
        "rules_pick_file": "Chọn file quy tắc (.md, .txt)",
        # Extensions / Skills & Plugins dialog
        "ext_title": "Skills, Plugins & Extensions — AI with API",
        "ext_header": "🧩  Thư viện Skills, Plugins & Extensions",
        "ext_sub": (
            "Thêm từ Gemini, Claude, OpenAI (Codex), Cursor, URL hoặc đồng bộ trực tiếp từ Antigravity trên PC."
        ),
        "ext_filter_kind": "Loại:",
        "ext_filter_source": "Nguồn:",
        "ext_all": "Tất cả",
        "ext_sync_ag": "⟳ Đồng bộ Antigravity PC",
        "ext_scan_lib": "🔍 Quét thư viện AI",
        "ext_add_local": "+ File / Thư mục",
        "ext_add_url": "+ Từ URL (GitHub)",
        "ext_update_item": "↻ Cập nhật mục này",
        "ext_push_ag": "↗ Đẩy vào Antigravity",
        "ext_enabled": "Kích hoạt (áp dụng vào AI with API / Agent)",
        "ext_name": "Tên",
        "ext_kind": "Loại",
        "ext_source": "Nguồn",
        "ext_version": "Phiên bản",
        "ext_path": "Đường dẫn / URL",
        "ext_desc": "Mô tả",
        "ext_content": "Nội dung hướng dẫn / Metadata",
        "ext_save_changes": "Lưu thay đổi",
        "ext_count": "Hiển thị {shown}/{total} mục  •  {active} đang bật",
        "ext_sync_done_title": "Đồng bộ Antigravity hoàn tất",
        "ext_sync_done_body": (
            "Đã quét Antigravity trên PC:\n"
            "  • Thêm mới: {added}\n"
            "  • Cập nhật: {updated}\n"
            "  • Tổng mục Antigravity: {total}"
        ),
        "ext_lib_done_title": "Quét thư viện AI hoàn tất",
        "ext_lib_done_body": (
            "Nguồn: {provider}\n"
            "  • Thêm mới: {added}\n"
            "  • Cập nhật: {updated}\n"
            "  • Tìm thấy: {total}"
        ),
        "ext_lib_none_body": "Không tìm thấy thư viện/file nào trong thư mục mặc định của {provider} trên PC này.",
        "ext_url_prompt_title": "Thêm Skill / Plugin từ URL",
        "ext_url_prompt_label": "Dán URL GitHub (repo / blob) hoặc raw URL của SKILL.md / plugin.json / AGENTS.md:",
        "ext_url_fetching": "Đang tải từ URL...",
        "ext_push_confirm_title": "Đẩy Skill vào Antigravity",
        "ext_push_confirm_body": (
            "Sẽ ghi bản sao skill '{name}' vào thư mục Antigravity trên PC:\n{dest}\n\nBạn có muốn tiếp tục?"
        ),
        "ext_push_done": "Đã cập nhật skill vào Antigravity: {dest}",
        "ext_update_ok": "Đã cập nhật '{name}' từ nguồn.",
        "ext_update_fail": "Không thể cập nhật: {err}",
        "ext_import_ok": "Đã thêm {n} mục từ {target}.",
        "ext_import_fail": "Không thể nhập: {err}",
        "ext_select_all": "☑ Chọn tất cả",
        "ext_activate_all": "✓ Bật tất cả",
        "ext_deactivate_all": "○ Tắt tất cả",
        "ext_selected_count": "Đã chọn: {sel}",
        "ext_bulk_activated": "Đã bật {n} mục đang hiển thị.",
        "ext_bulk_deactivated": "Đã tắt {n} mục đang hiển thị.",
        # AI Accounts dialog
        "acc_title": "Tài khoản AI (Không cần API) — AI with API",
        "acc_header": "🔑  Đăng nhập tài khoản AI (khi chưa có API Key)",
        "acc_sub": (
            "Mở trực tiếp trang đăng nhập chính thức của từng nền tảng AI trong cửa sổ ứng dụng riêng "
            "(an toàn cookie/2FA/passkey), lấy API Key miễn phí, hoặc kết nối AI local (Ollama / LM Studio)."
        ),
        "acc_note": (
            "Lưu ý bảo mật: Các hãng AI (Google, OpenAI, Anthropic...) không cho phép app bên thứ 3 lấy mật khẩu "
            "hay token web trực tiếp. Hãy đăng nhập qua cửa sổ chính thức bên dưới hoặc dùng Ollama/LM Studio miễn phí."
        ),
        "acc_open_app": "Đăng nhập / Mở",
        "acc_get_key": "Lấy API Key",
        "acc_mark_signed": "Đã đăng nhập",
        "acc_add_custom": "+ Thêm web AI khác",
        "acc_custom_name": "Tên nền tảng AI:",
        "acc_custom_url": "URL đăng nhập:",
        "acc_detect_local": "🔍 Quét AI Local (Ollama / LM Studio)",
        "acc_local_online": "● Online ({n} model) — Kết nối ngay",
        "acc_local_offline": "○ Offline (chưa bật trên máy)",
        "acc_local_added": "Đã thêm '{name}' (không cần API Key) và chuyển sang sử dụng!",
        "acc_opened_app": "Đã mở {name} trong cửa sổ riêng.",
        "acc_opened_browser": "Đã mở {name} trong trình duyệt mặc định.",
        "btn_accounts_top": "🔑 Tài khoản AI",
        "acc_btn_done": "Xong",
    },
    "en": {
        "app_title": "AI with API",
        "new_chat": "+  New chat",
        "history_header": "CONVERSATIONS",
        "new_chat_title": "New conversation",
        "btn_team_sidebar": "👥  AI Team Manager",
        "btn_rules_sidebar": "📜  Rules",
        "btn_skills_sidebar": "🧩  Skills & Plugins",
        "btn_accounts_sidebar": "🔑  AI Accounts (No API)",
        "btn_apis_sidebar": "⚙  Manage APIs",
        "btn_delete_chat": "Delete conversation",
        "label_api": "API",
        "label_model": "Model",
        "agent_off": "🤖 Agent: OFF",
        "agent_on": "🤖 Agent: ON",
        "team_btn_off": "👥 Team",
        "team_btn_on": "👑 Team (1+{n})",
        "chk_reasoning": "Reasoning",
        "chk_only_ready": "Ready models only",
        "btn_check_models": "✓ Check live",
        "status_checking_models": "Checking {n} model(s) on {name}...",
        "status_check_models_done": "Ready: {ok} • Hidden: {bad} ({name})",
        "status_model_count": "{shown}/{total} models",
        "check_many_title": "Large model list",
        "check_many_body": "This API has {total} chat models. Check the first {limit} to avoid slowness/rate limits. Continue?",
        "btn_settings": "⚙  Settings",
        "btn_tokens": "Tokens: {cur} / {total}",
        "btn_lang": "EN / VI",
        "btn_lang_title": "Chuyển ngôn ngữ sang Tiếng Việt",
        "composer_paste": "📷 Paste image",
        "composer_file": "📄 Attach file",
        "composer_folder": "📁 Workspace folder",
        "composer_hint": "Enter to send  •  Shift+Enter for newline",
        "btn_send": "Send  ↑",
        "btn_stop": "■ Stop",
        "status_ready": "Ready",
        "status_need_config": "Not configured — click '⚙ Settings' to add your API Key & Base URL.",
        "status_using_api": "Active API: {name} ({endpoint})",
        "status_copied": "Copied to clipboard",
        "status_agent_on_no_ws": "Agent Mode is ON — pick a '📁 Workspace folder' before sending a task.",
        "status_agent_on_ws": "Agent Mode is ON in: {folder}",
        "status_agent_off": "Agent Mode is OFF (standard chat)",
        "status_stopping": "Stopping current run...",
        "status_stopped": "Stopped by user.",
        "status_pasted_img": "Pasted image: {name}",
        "status_attached_files": "Attached {n} file(s)",
        "status_workspace": "Workspace: {path}",
        "status_loading_models": "Loading models from {name}...",
        "status_models_loaded": "Loaded {n} models",
        "status_models_empty": "Server returned no models (you can type one manually)",
        "status_models_err": "Failed to load models (you can still type manually)",
        "status_waiting_reply": "Waiting for {model}...",
        "status_leader_planning": "👑 Leader ({model}) is planning delegation...",
        "status_helpers_running": "⚡ Running {n} Helper(s) in parallel...",
        "status_leader_synth": "👑 Leader ({model}) is synthesizing results...",
        "status_agent_step": "🤖 Agent step {step}/{max_steps} ({model})...",
        "status_wait_approval": "Waiting for approval to run '{name}'...",
        "status_api_error": "API error occurred",
        "status_saved_apis": "Saved {n} API profile(s)",
        "status_saved_team": "Saved AI Team ({state})",
        "status_saved_rules": "Saved {n} rule(s) ({active} enabled)",
        "status_saved_ext": "Updated Skills & Plugins ({active} enabled)",
        "status_lang_changed": "Switched interface language to English",
        "empty_subtitle": (
            "Multi-API • Leader + Helper team with model types • Agent Mode\n"
            "Open '⚙ Settings' to add APIs, '👥 Team' to assign models, '📜 Rules', or '🧩 Skills & Plugins'."
        ),
        "role_you": "You",
        "role_leader_plan": "👑 Leader plan ({model})",
        "role_error": "Connection / API error",
        "label_reasoning": "Reasoning:",
        "btn_copy": "Copy",
        "btn_copied": "✓ Copied",
        "ctx_copy": "Copy",
        "ctx_select_all": "Select all",
        "btn_close": "Close",
        "btn_cancel": "Cancel",
        "btn_save": "Save",
        "btn_save_all": "Save all",
        "btn_add": "+ Add",
        "btn_delete": "Delete",
        "btn_show": "Show",
        "btn_hide": "Hide",
        "btn_fetch_models": "↻ Load models",
        "state_on": "ON",
        "state_off": "OFF",
        "endpoint_none": "No API configured",
        "endpoint_invalid": "Endpoint: (invalid)",
        "no_img_title": "No image in clipboard",
        "no_img_body": (
            "Take a screenshot (Win+Shift+S) or copy an image first, "
            "or use 'Attach file' to pick an image file."
        ),
        "pick_files_title": "Select files",
        "pick_folder_title": "Select workspace folder",
        "pick_agent_folder_title": "Select workspace folder for Agent",
        "warn_no_model_title": "No model selected",
        "warn_no_model_body": "Please select or enter a model name in the top bar.",
        "err_load_models_title": "Failed to load models",
        "token_dlg_title": "Token Usage",
        "token_dlg_header": "Token Usage Summary",
        "token_dlg_body": (
            "Current conversation:\n"
            "  • Prompt tokens:      {cp:,}\n"
            "  • Completion tokens:  {cc:,}\n"
            "  • Total:              {ct:,}\n\n"
            "All ({count} saved conversation(s)):\n"
            "  • Prompt tokens:      {ap:,}\n"
            "  • Completion tokens:  {ac:,}\n"
            "  • Total:              {at:,}\n\n"
            "Saved API profiles: {apis}\n"
            "Enabled rules: {rules}  •  Enabled skills/plugins: {exts}"
        ),
        # Settings dialog
        "settings_title": "API Manager — AI with API",
        "settings_header": "⚙  Manage Multiple APIs (OpenAI-compatible)",
        "settings_sub": "Add multiple APIs from different providers to switch quickly or pair in Leader + Helper.",
        "settings_name": "Display name",
        "settings_key": "API Key (leave blank for local Ollama / LM Studio)",
        "settings_url": "Base URL (pick a preset or edit manually)",
        "settings_model": "Default model",
        "settings_saved_models": "{n} saved model(s)",
        "settings_loading": "Loading models...",
        "settings_keep_one_title": "Cannot delete",
        "settings_keep_one_body": "At least 1 API profile is required.",
        "settings_bad_url_title": "Invalid Base URL",
        "settings_bad_url_body": (
            "API '{name}' has an invalid Base URL.\n"
            "Please enter a URL starting with http:// or https://"
        ),
        # Team dialog
        "team_title": "AI Team Manager — Leader & Helpers",
        "team_header": "👑  AI Team (Leader delegation + parallel Helpers)",
        "team_sub": (
            "Pick an API, AI Model Type (Coding, Reasoning, Fast…), and exact Model ID for Leader & each Helper."
        ),
        "team_enable": "Enable Leader delegation to Helpers",
        "team_leader_box": "👑 Leader (planning & synthesis)",
        "team_helpers_label": "⚡ Helper models (run in parallel)",
        "team_col_api": "API",
        "team_col_type": "Model type",
        "team_col_model": "AI Model",
        "team_col_role": "Role",
        "team_add_helper": "+ Add helper model",
        "team_save": "Save team",
        "team_need_api_title": "No API configured",
        "team_need_api_body": "Please open '⚙ Settings' and add at least 1 API first.",
        # Approval dialog
        "approve_title": "Agent Action Approval",
        "approve_header": "⚠  Agent wants to run: {name}",
        "approve_deny": "Deny",
        "approve_allow_all": "Allow all this turn",
        "approve_allow": "Allow",
        "tool_denied": "Denied",
        "tool_error": "Error",
        "tool_ok": "OK",
        "tool_summary_label": "Args: {args}\n\nResult:\n{res}",
        # Rules dialog
        "rules_title": "Rules Manager — AI with API",
        "rules_header": "📜  System Rules",
        "rules_sub": "Enabled rules are automatically injected into Chat, Leader, Helpers, and Agent prompts.",
        "rules_name": "Rule name",
        "rules_enabled": "Enable this rule",
        "rules_content": "Rule content (Markdown / plain text)",
        "rules_import": "📂 Import file",
        "rules_add": "+ Add rule",
        "rules_save": "Save rules",
        "rules_empty_note": "No rules yet. Click '+ Add rule' or 'Import file'.",
        "rules_imported": "Imported rule from file: {name}",
        "rules_pick_file": "Select rule file (.md, .txt)",
        # Extensions / Skills & Plugins dialog
        "ext_title": "Skills, Plugins & Extensions — AI with API",
        "ext_header": "🧩  Skills, Plugins & Extensions Library",
        "ext_sub": (
            "Import from Gemini, Claude, OpenAI (Codex), Cursor, URLs, or sync directly with Antigravity on this PC."
        ),
        "ext_filter_kind": "Kind:",
        "ext_filter_source": "Source:",
        "ext_all": "All",
        "ext_sync_ag": "⟳ Sync Antigravity PC",
        "ext_scan_lib": "🔍 Scan AI Library",
        "ext_add_local": "+ File / Folder",
        "ext_add_url": "+ From URL (GitHub)",
        "ext_update_item": "↻ Update selected",
        "ext_push_ag": "↗ Push to Antigravity",
        "ext_enabled": "Enabled (inject into AI with API / Agent)",
        "ext_name": "Name",
        "ext_kind": "Kind",
        "ext_source": "Source",
        "ext_version": "Version",
        "ext_path": "Path / URL",
        "ext_desc": "Description",
        "ext_content": "Instructions / Metadata",
        "ext_save_changes": "Save changes",
        "ext_count": "Showing {shown}/{total} items  •  {active} enabled",
        "ext_sync_done_title": "Antigravity Sync Complete",
        "ext_sync_done_body": (
            "Scanned Antigravity on this PC:\n"
            "  • Added: {added}\n"
            "  • Updated: {updated}\n"
            "  • Total Antigravity items: {total}"
        ),
        "ext_lib_done_title": "AI Library Scan Complete",
        "ext_lib_done_body": (
            "Source: {provider}\n"
            "  • Added: {added}\n"
            "  • Updated: {updated}\n"
            "  • Found: {total}"
        ),
        "ext_lib_none_body": "No library items were found in the default {provider} folders on this PC.",
        "ext_url_prompt_title": "Add Skill / Plugin from URL",
        "ext_url_prompt_label": "Paste a GitHub URL (repo / blob) or raw URL for SKILL.md / plugin.json / AGENTS.md:",
        "ext_url_fetching": "Downloading from URL...",
        "ext_push_confirm_title": "Push Skill to Antigravity",
        "ext_push_confirm_body": (
            "This will write a copy of skill '{name}' to Antigravity on this PC:\n{dest}\n\nContinue?"
        ),
        "ext_push_done": "Updated skill in Antigravity: {dest}",
        "ext_update_ok": "Updated '{name}' from source.",
        "ext_update_fail": "Could not update: {err}",
        "ext_import_ok": "Added {n} item(s) from {target}.",
        "ext_import_fail": "Could not import: {err}",
        "ext_select_all": "☑ Select all",
        "ext_activate_all": "✓ Activate all",
        "ext_deactivate_all": "○ Deactivate all",
        "ext_selected_count": "Selected: {sel}",
        "ext_bulk_activated": "Activated {n} visible item(s).",
        "ext_bulk_deactivated": "Deactivated {n} visible item(s).",
        # AI Accounts dialog
        "acc_title": "AI Accounts (No API Needed) — AI with API",
        "acc_header": "🔑  Sign in to AI Accounts (no API key yet)",
        "acc_sub": (
            "Open official sign-in pages for major AI platforms in a clean standalone app window "
            "(safe cookies/2FA/passkeys), grab API keys, or auto-connect local AI (Ollama / LM Studio)."
        ),
        "acc_note": (
            "Security note: AI providers (Google, OpenAI, Anthropic...) do not allow third-party apps to extract "
            "web passwords or session tokens directly. Sign in via the official window below or run local Ollama/LM Studio for free."
        ),
        "acc_open_app": "Sign in / Open",
        "acc_get_key": "Get API Key",
        "acc_mark_signed": "Signed in",
        "acc_add_custom": "+ Add custom AI site",
        "acc_custom_name": "AI platform name:",
        "acc_custom_url": "Login URL:",
        "acc_detect_local": "🔍 Detect Local AI (Ollama / LM Studio)",
        "acc_local_online": "● Online ({n} model(s)) — Connect now",
        "acc_local_offline": "○ Offline (not running on this PC)",
        "acc_local_added": "Added '{name}' (no API key needed) and switched to it!",
        "acc_opened_app": "Opened {name} in a standalone app window.",
        "acc_opened_browser": "Opened {name} in your default browser.",
        "btn_accounts_top": "🔑 AI Accounts",
        "acc_btn_done": "Done",
    },
}


def tr(lang: str, key: str, **kwargs) -> str:
    table = TRANSLATIONS.get(lang) or TRANSLATIONS["vi"]
    text = table.get(key) or TRANSLATIONS["vi"].get(key) or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
