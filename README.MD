# AI-with-API — Hướng dẫn cài đặt và sử dụng / Installation and Usage Guide

## Giới thiệu / About

**Tiếng Việt:** AI-with-API là ứng dụng desktop chat AI và Coding Agent song ngữ, hỗ trợ nhiều dịch vụ tương thích OpenAI, đội ngũ Leader/Helper, cài thêm thư viện ngoài và Agent làm việc trong thư mục do bạn chọn.

**English:** AI-with-API is a bilingual desktop AI chat and coding assistant. It supports OpenAI-compatible providers, optional third-party libraries, parallel Leader/Helper workflows, and an Agent that can work in a folder you choose.

## Tính năng chính / Key features

- **Nhiều API / Multiple providers:** lưu và chuyển đổi giữa các API provider và model.
- **Đội ngũ AI / AI team:** một Leader lập kế hoạch, các Helper xử lý tác vụ song song.
- **Agent Mode:** đọc/tìm kiếm tệp; yêu cầu xác nhận trước các thao tác nhạy cảm như ghi/sửa file hoặc chạy lệnh.
- **Rules và Skills/Plugins:** quản lý quy tắc, nhập và bật/tắt nội dung hỗ trợ.
- **AI Accounts:** mở cổng đăng nhập dịch vụ AI và phát hiện Ollama/LM Studio cục bộ.
- **Song ngữ / Bilingual UI:** chuyển giữa Tiếng Việt và English.

Xem [README_VN.md](README_VN.md) hoặc [README_EN.md](README_EN.md) để đọc mô tả tính năng chi tiết.

## Tiếng Việt

### Tải ứng dụng

Mở [GitHub Releases](https://github.com/leminhthuat/AI-with-API/releases/latest) và tải file phù hợp với hệ điều hành:

- Windows 10/11 64-bit: `AI-with-API.exe`
- Linux/Ubuntu 64-bit (x86_64): file chạy độc lập `ai-with-api` hoặc gói cài đặt `.deb`

File chạy độc lập yêu cầu Linux x86_64 có giao diện desktop. Tải file từ GitHub Releases, cấp quyền chạy bằng `chmod +x ai-with-api`, rồi chạy `./ai-with-api`.

### Mục đích sử dụng và giấy phép

Ứng dụng chỉ dành cho mục đích cá nhân, nghiên cứu và học tập, không nhằm mục đích thương mại. Mã/tài sản gốc tuân theo [LICENSE](LICENSE); runtime và thành phần bên thứ ba tuân theo [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

### Cài đặt trên Windows

1. Tải `AI-with-API.exe` từ GitHub Releases.
2. Đặt file trong một thư mục bạn có quyền ghi, ví dụ `Documents\AI-with-API`.
3. Nhấp đúp `AI-with-API.exe` để mở ứng dụng. Đây là bản portable, không cần cài Python hay chạy bộ cài riêng.
4. Nếu Windows hiện cảnh báo bảo vệ, hãy kiểm tra file được tải từ GitHub Releases chính thức trước khi quyết định chạy.

Để gỡ ứng dụng, đóng ứng dụng rồi xóa `AI-with-API.exe`. Cấu hình và dữ liệu mà ứng dụng lưu cạnh file thực thi sẽ không tự bị xóa.

### Cài đặt trên Ubuntu

**Chạy file độc lập (không cần cài Python):**

1. Tải file `ai-with-api` từ [GitHub Releases](https://github.com/leminhthuat/AI-with-API/releases/latest).
2. Mở Terminal trong thư mục tải về và chạy:

```bash
chmod +x ai-with-api
./ai-with-api
```

Ứng dụng cần môi trường desktop có giao diện đồ họa; không chạy được trong terminal SSH/headless.

**Hoặc cài gói `.deb` amd64:**

Mở file bằng App Center/Software Install, hoặc chạy lệnh sau trong thư mục tải về:

```bash
sudo apt install ./ai-with-api_<phiên-bản>_amd64.deb
```

Gói `.deb` cài các phụ thuộc Python và Tkinter, khởi chạy `gui.py` và lưu dữ liệu mặc định trong `~/.local/share/aichat` (hoặc `$XDG_DATA_HOME/aichat` nếu đã đặt `XDG_DATA_HOME`). Để tương thích với bản cũ, tên gói hệ thống vẫn là `aichat`.

Để gỡ cài đặt:

```bash
sudo apt remove aichat
```

Dữ liệu cá nhân trong thư mục home không bị lệnh gỡ cài đặt xóa. Muốn xóa dữ liệu, hãy tự xóa thư mục `~/.local/share/aichat` sau khi sao lưu nếu cần.

**Chạy trực tiếp từ mã nguồn (tùy chọn):**

```bash
sudo apt install python3 python3-tk
python3 gui.py
```

### Thiết lập và sử dụng

1. Mở **⚙ Cài đặt** và thêm cấu hình dịch vụ API: tên, Base URL và API key. Ứng dụng hỗ trợ các dịch vụ tương thích OpenAI; có thể dùng Ollama hoặc LM Studio đang chạy trên máy.
2. Lưu cấu hình, sau đó chọn API và model trên thanh công cụ. Dùng nút tải model nếu cần lấy danh sách model từ dịch vụ.
3. Nhập câu hỏi vào khung chat và gửi.
4. Dùng nút **🌐 VI / EN** trên thanh công cụ để đổi ngôn ngữ giao diện.

API key và cấu hình được lưu cục bộ trên máy. Không gửi API key cho người khác và chỉ tải ứng dụng từ nguồn phát hành tin cậy.

## English

### Download

Open [GitHub Releases](https://github.com/leminhthuat/AI-with-API/releases/latest) and download the file for your operating system:

- Windows 10/11 64-bit: `AI-with-API.exe`
- Linux/Ubuntu 64-bit (x86_64): standalone executable `ai-with-api` or the `.deb` package

The standalone executable requires a Linux x86_64 desktop environment. Download it from GitHub Releases, run `chmod +x ai-with-api`, then launch it with `./ai-with-api`.

### Intended use and license

The app is intended only for personal use, research, and education, and is not for commercial use. Original app code/assets are covered by [LICENSE](LICENSE); third-party runtimes and components are covered by [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

### Install on Windows

1. Download `AI-with-API.exe` from GitHub Releases.
2. Place it in a folder where you have write access, such as `Documents\AI-with-API`.
3. Double-click `AI-with-API.exe` to launch the app. It is portable and does not require Python or a separate installer.
4. If Windows displays a security warning, verify that the file came from the official GitHub Releases page before deciding whether to run it.

To remove the app, close it and delete `AI-with-API.exe`. Configuration and data saved beside the executable are not automatically deleted.

### Install on Ubuntu

**Run the standalone executable (no Python installation required):**

1. Download `ai-with-api` from [GitHub Releases](https://github.com/leminhthuat/AI-with-API/releases/latest).
2. Open a terminal in the download folder and run:

```bash
chmod +x ai-with-api
./ai-with-api
```

The app requires a graphical desktop environment and will not open in a headless SSH/server terminal.

**Or install the amd64 `.deb` package:**

Open the package with App Center/Software Install, or run this in the download folder:

```bash
sudo apt install ./ai-with-api_<version>_amd64.deb
```

The `.deb` package installs the required Python and Tkinter dependencies. It launches `gui.py` and stores app data in `~/.local/share/aichat` by default (or `$XDG_DATA_HOME/aichat` when `XDG_DATA_HOME` is set). The system package identifier remains `aichat` for compatibility with existing installs.

To uninstall:

```bash
sudo apt remove aichat
```

Personal data in your home directory is not removed by the package uninstaller. To remove it, back up anything you need, then delete `~/.local/share/aichat` yourself.

**Run directly from source (optional):**

```bash
sudo apt install python3 python3-tk
python3 gui.py
```

### Configure and use

1. Open **⚙ Settings** and add an API provider: name, Base URL, and API key. The app supports OpenAI-compatible services; you can also use a running local Ollama or LM Studio server.
2. Save the provider, then select the API and model from the toolbar. Use the model-fetch button if you need to retrieve the provider's model list.
3. Enter a prompt in the chat box and send it.
4. Use **🌐 VI / EN** in the toolbar to switch the interface language.

API keys and configuration are stored locally on your computer. Do not share your API key, and download the app only from a trusted release source.
