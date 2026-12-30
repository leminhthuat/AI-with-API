# AI-with-API

Ứng dụng chat AI & Coding Agent gọn nhẹ, giao diện tối hiện đại theo phong cách Antigravity, hỗ trợ song ngữ **Tiếng Việt / English**, tương thích mọi nền tảng OpenAI-compatible và có thể cài thêm thư viện ngoài.

## Tải và cài đặt

Tải bộ cài mới nhất tại [GitHub Releases](https://github.com/leminhthuat/AI-with-API/releases/latest):

- **Windows 10/11 (64-bit):** tải `AI-with-API.exe`, sau đó mở file để sử dụng. Đây là bản độc lập, không cần cài Python.
- **Ubuntu (64-bit):** tải file `.deb`, mở bằng App Center/Software Install để cài. Sau khi cài, mở **AI-with-API** từ menu ứng dụng. Gói sẽ cài các phụ thuộc Python và Tkinter cần thiết; ứng dụng chạy `gui.py` và lưu dữ liệu trong `~/.local/share/aichat`.
- Xem [README.MD](README.MD) để biết hướng dẫn cài đặt và sử dụng; xem [README_EN.md](README_EN.md) để đọc tài liệu tiếng Anh.

## Giấy phép và mục đích sử dụng

Ứng dụng này chỉ dành cho mục đích cá nhân, nghiên cứu và học tập, không nhằm mục đích thương mại. Mã và tài sản gốc của ứng dụng thuộc [giấy phép phi thương mại](LICENSE); các thành phần bên thứ ba tuân theo giấy phép riêng trong [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Chạy trực tiếp (Windows)

Nhấp đúp vào `dist\AI-with-API.exe` (bản đóng gói độc lập) hoặc `AI-with-API.bat`.

## Tính năng chính

1. **Chuyển đổi ngôn ngữ (`🌐 VI / EN`):**
   - Nút đổi nhanh giữa Tiếng Việt và English ngay trên thanh công cụ trên cùng, tự động lưu vào `settings.json`.

2. **Quản lý nhiều API (`⚙ Cài đặt`):**
   - Thêm/sửa/xóa nhiều cấu hình API (OpenAI, DeepSeek, OpenRouter, Gemini, Groq, Together, Mistral, xAI, Ollama, LM Studio, hoặc URL tùy chỉnh).
   - Chọn gợi ý Base URL nhanh hoặc tự chỉnh sửa.
   - Đổi nhanh API và Model ngay trên thanh công cụ trên cùng.
   - Cấu hình được lưu cục bộ trong `providers.json` (đã thêm vào `.gitignore`).

3. **Đội ngũ AI — 1 Leader + nhiều Helper (`👥 Đội ngũ`):**
   - Chọn **API**, **Loại model AI** (`General`, `Reasoning`, `Coding`, `Fast / Light`, `Vision`, `Research`) và **Model ID** cụ thể (kèm nút **↻** tải model ngay từng dòng) cho **Leader** và từng **Helper**.
   - Helper chạy song song với vai trò tùy chỉnh (`Code`, `Review`, `Tìm hiểu`…).
   - Hiển thị rõ từng bước trong khung chat: **👑 Leader phân công** → **⚡ Helper trả kết quả song song** → **✦ Kết quả tổng hợp**.

4. **Agent Mode (`🤖 Agent: BẬT/TẮT`):**
   - AI tự gọi công cụ trong **📁 Thư mục làm việc** bạn chọn: `list_files`, `search_text`, `read_file`, `write_file`, `edit_file`, `run_command`.
   - Có hộp thoại xác nhận quyền (**Cho phép** / **Cho phép tất cả lượt này** / **Từ chối**) trước khi ghi file, sửa file hoặc chạy lệnh PowerShell.
   - Nút **■ Dừng** để hủy vòng lặp bất cứ lúc nào.

5. **Quy tắc làm việc (`📜 Quy tắc / Rules`):**
   - Thêm, sửa, xóa, bật/tắt hoặc nhập từ file `.md` / `.txt`.
   - Các quy tắc đang bật sẽ tự động áp dụng cho Chat, Leader, Helper và Agent.

6. **Thư viện Skills, Plugins & Extensions (`🧩 Skills & Plugins`):**
   - **Đồng bộ Antigravity PC (`⟳ Đồng bộ Antigravity PC`):** tự quét và cập nhật các skill, plugin, extension đang cài trong Antigravity trên máy (giữ nguyên trạng thái bật/tắt bạn đã chọn).
   - **Quét thư viện AI:** quét thư mục mặc định của **Gemini** (`~/.gemini`), **Claude** (`~/.claude`), **OpenAI / Codex** (`~/.codex`, `~/.agents`), **Cursor** (`~/.cursor`).
   - **Thêm thủ công:** chọn file/thư mục trên máy hoặc dán URL GitHub (`SKILL.md`, `plugin.json`, `AGENTS.md`, `README.md`).
   - **Thao tác hàng loạt:** hỗ trợ nút **☑ Chọn tất cả**, **✓ Bật tất cả**, **○ Tắt tất cả** ngay dưới danh sách.
   - **Cập nhật & đồng bộ ngược:** cập nhật từng mục từ nguồn gốc, hoặc đẩy skill ngược vào Antigravity trên PC (`~/.gemini/config/skills/<tên>/SKILL.md`) sau khi xác nhận.

7. **Tài khoản AI — Không cần API Key (`🔑 Tài khoản AI (No API)`):**
   - Mở nhanh trang đăng nhập chính thức của **ChatGPT, Google Gemini, Claude, DeepSeek, Grok, Perplexity, Copilot, Mistral, Qwen, Kimi, Poe, Meta AI, OpenRouter, Groq** (hoặc tự thêm web AI khác) trong cửa sổ ứng dụng riêng (`Edge/Chrome --app`) — giữ nguyên cookie, 2FA và passkey an toàn.
   - Kèm nút **Lấy API Key** nhanh và **🔍 Quét AI Local** tự phát hiện **Ollama / LM Studio** chạy miễn phí trên máy.

8. **Copy & hiển thị tiếng Việt sắc nét:**
   - Mọi tin nhắn và thẻ tool đều bôi đen copy trực tiếp (`Ctrl+C`, chuột phải) hoặc bấm nút **Copy**.
   - Bật DPI awareness + giãn dòng thoáng cho dấu tiếng Việt.

## Chạy bản terminal (CLI)

```powershell
python chat.py
```

Tài liệu tiếng Anh: [README_EN.md](README_EN.md)
