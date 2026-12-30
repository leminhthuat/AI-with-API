# Third-Party Notices / Thông báo thành phần bên thứ ba

The application code is licensed separately under the
[AI-with-API Non-Commercial License](LICENSE). The following third-party
components are not relicensed by it; their respective terms continue to apply.

Ứng dụng được cấp phép riêng theo
[Giấy phép phi thương mại AI-with-API](LICENSE). Giấy phép đó không thay thế
giấy phép của các thành phần bên thứ ba dưới đây.

## Components found in the existing Windows build

The local PyInstaller build manifest identifies Python 3.11, Tcl/Tk 8.6,
OpenSSL 3, zlib 1.3.2, libffi, and the Microsoft Visual C++ runtime. It also
contains the PyInstaller bootloader and runtime support. Tk's `license.terms`
was present in that build.

| Component | License / terms | Notice |
| --- | --- | --- |
| Python 3.11 | Python Software Foundation License 2 | [Python license](https://docs.python.org/3.11/license.html) |
| PyInstaller | GPL-2.0-or-later with Bootloader Exception; runtime hooks are Apache-2.0 | [PyInstaller COPYING](https://raw.githubusercontent.com/pyinstaller/pyinstaller/develop/COPYING.txt) |
| Tcl/Tk 8.6 | Tcl/Tk License Terms | [Tcl/Tk license](https://www.tcl-lang.org/software/tcltk/license.html); `license.terms` was included in the inspected build |
| OpenSSL 3 | Apache License 2.0 | [OpenSSL license](https://openssl-library.org/source/license/index.html) |
| zlib 1.3.2 | zlib License | [zlib license](https://zlib.net/zlib_license.html) |
| libffi | MIT-style license | [libffi license](https://github.com/libffi/libffi/blob/master/LICENSE) |
| Microsoft Visual C++ runtime | Microsoft redistribution terms apply | [Redistributing Visual C++ files](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) |

## Ubuntu package

The `.deb` package ships the application's Python source files and depends on
the system `python3` and `python3-tk` packages. Those system packages retain
their own Ubuntu license and copyright notices; they are not copied into the
`.deb` by this project.

## Audit limits

This inventory describes the existing Windows build inspected for this
project. The GitHub Actions workflow builds with Python 3.12 and installs the
latest PyInstaller version, so versions and bundled components can differ.
Review the final build and its exact runtime licenses before each release,
especially the Microsoft runtime redistribution terms. This notice is an
inventory, not legal advice.

## Giới hạn rà soát

Danh sách trên mô tả bản Windows hiện có đã được kiểm tra. Workflow GitHub
Actions dùng Python 3.12 và cài phiên bản PyInstaller mới nhất, vì vậy phiên
bản và thành phần đi kèm có thể khác. Cần rà soát bản build cuối cùng và giấy
phép runtime tương ứng trước mỗi lần phát hành, đặc biệt là điều khoản phân
phối runtime của Microsoft. Tài liệu này là danh sách kiểm kê, không phải tư
vấn pháp lý.
