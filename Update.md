# Cập nhật / Updates

## Tiếng Việt

### Đóng gói ứng dụng Windows và Ubuntu

- Thêm workflow GitHub Actions để tạo ứng dụng Windows 64-bit và gói cài Ubuntu 64-bit (`.deb`).
- Workflow chạy thủ công được hoặc tự chạy khi đẩy tag phiên bản dạng `v*`; với tag, hai bộ cài được đính kèm vào GitHub Release.
- Thêm công cụ tạo gói `.deb`. Gói cài các phụ thuộc Python/Tkinter, thêm mục ứng dụng vào menu và khởi chạy `gui.py`.
- Trên Ubuntu, dữ liệu ứng dụng được lưu trong `$XDG_DATA_HOME/aichat` (mặc định `~/.local/share/aichat`), tránh ghi dữ liệu vào thư mục cài đặt hệ thống.
- Tạo gói Ubuntu 64-bit đầu tiên và bản Windows x64 ban đầu.
- Cập nhật README tiếng Việt và tiếng Anh với hướng dẫn tải và cài đặt.

### Giấy phép và mục đích sử dụng

- Ghi rõ ứng dụng chỉ dành cho mục đích cá nhân, nghiên cứu và học tập, không nhằm mục đích thương mại.
- Thêm giấy phép phi thương mại tùy chỉnh cho mã và tài sản gốc của ứng dụng; các thành phần bên thứ ba tiếp tục tuân theo giấy phép riêng.

## English

### Windows and Ubuntu packaging

- Added a GitHub Actions workflow to build the 64-bit Windows app and Ubuntu installer (`.deb`).
- The workflow can be run manually or is triggered by pushing a version tag matching `v*`; tagged builds attach both packages to a GitHub Release.
- Added a `.deb` packaging script. The package installs the Python/Tkinter dependencies, adds the app to the applications menu, and launches `gui.py`.
- On Ubuntu, app data is stored in `$XDG_DATA_HOME/aichat` (default: `~/.local/share/aichat`) so the app does not write into the system installation directory.
- Created the initial Ubuntu 64-bit package and Windows x64 build.
- Updated the Vietnamese and English READMEs with download and installation instructions.

### License and intended use

- Documented that the app is intended only for personal use, research, and education, not commercial use.
- Added a custom non-commercial license for original app code and assets; third-party components remain under their own licenses.

### Đổi tên ứng dụng và tài liệu / Application and documentation rename

- Đổi tên hiển thị và tên file phát hành thành **AI-with-API**; đổi `README.md` thành `README_VN.md` và chuyển hướng dẫn từ `install.md` sang `README.MD`.
- Giữ định danh gói Ubuntu `aichat` và thư mục dữ liệu `aichat` để tương thích với cấu hình hiện có.
- Renamed the displayed app and release filenames to **AI-with-API**. Renamed `README.md` to `README_VN.md` and moved the installation guide from `install.md` to `README.MD`.
- Kept the Ubuntu package identifier and user data directory as `aichat` for compatibility with existing installs.
