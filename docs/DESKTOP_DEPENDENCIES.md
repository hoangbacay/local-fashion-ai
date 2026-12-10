# Dependency cho UI desktop M3

Ngày 2026-12-01, Tkinter và `_tkinter` import thành công trên CPython 3.12.14, Debian 13 x86_64. `tkinter.Tcl()` trả Tcl **9.0.4** mà không khởi tạo giao diện. Tkinter báo Tk **9.0** theo header biên dịch. Extension liên kết thư viện Tcl/Tk 9.0. Chưa xác minh patchlevel Tk bằng cửa sổ thật.

## Khả năng hiển thị trên cloud

`DISPLAY`, `WAYLAND_DISPLAY` và `XAUTHORITY` chưa đặt trong shell. `xdpyinfo` thoát mã 1 với thông báo không mở được display. Xvfb và xvfb-run không có sẵn. Cloud báo khả năng remote desktop được cấu hình, trạng thái chưa xác minh. Kiểm thử GUI với display và kiểm thử Windows vẫn **NOT RUN**. Không cài package hoặc mở ứng dụng desktop trong lần kiểm tra này.

## So sánh lựa chọn

| | Tkinter | Gradio |
| --- | --- | --- |
| Runtime | UI cửa sổ native qua thư viện chuẩn tùy chọn của CPython và Tcl/Tk. Cloud đã có thành phần này. | UI trình duyệt cục bộ qua HTTP. Gradio 6.32.0 có 52 wheel ứng viên, gồm Pillow từ M2 và 51 wheel ngoài phạm vi duyệt hiện tại. |
| Tích hợp | Có thể dùng UI state và lớp xử lý ảnh hiện có. Pillow phục vụ ảnh xem trước. Các thao tác UI phải tôn trọng thread của Tcl/Tk. | Cần khóa và duyệt dependency, xác minh frontend bundle và hành vi egress. |
| Kiểm thử | Logic có thể kiểm thử không màn hình. Widget, sự kiện chuột, clipboard và hiển thị cần display được cấp quyền. | Cần runtime Gradio và kiểm thử client/server qua trình duyệt. |

Hồ sơ Gradio được lưu để tra cứu, gồm hai license chưa xác minh. Chọn Tkinter cho UI hiện tại chưa cấp quyền tải hoặc cài các wheel đó. [Hồ sơ Gradio](UI_DEPENDENCIES.md) · [Danh mục wheel](../security/gradio-candidate-metadata.json)

## Linux, Windows và giấy phép

- Tkinter là thành phần tùy chọn của CPython. Máy Linux khác có thể cần bản CPython có `_tkinter`, thư viện Tcl/Tk đồng bộ và X11 để mở cửa sổ. Với Windows 11, dự án ưu tiên CPython 3.14 x64 bản có GIL. Kiểm tra Tcl/Tk trên đúng bản runtime sau khi được duyệt. Tài liệu Tkinter dòng 3.14 đề cập 8.6, trong khi cấu hình build Windows của nhánh 3.14 tham chiếu Tcl/Tk 9.0.4. Phiên bản cài thực tế cần kiểm chứng theo bản phân phối cụ thể. [Tài liệu Tkinter](https://github.com/python/cpython/blob/3.14/Doc/library/tkinter.rst) · [Nguồn build Windows](https://github.com/python/cpython/blob/3.14/PCbuild/get_externals.bat) · [Ma trận dự án](PYTHON_COMPATIBILITY.md)
- CPython công bố PSF License Version 2 cùng các thông báo đi kèm. Tcl và Tk có điều khoản permissive riêng trong `license.terms`. Khi đóng gói runtime, giữ thông báo bản quyền và rà soát điều khoản của đúng bản phân phối Tcl/Tk, CPython và Pillow. [CPython LICENSE](https://github.com/python/cpython/blob/3.14/LICENSE) · [Tcl license.terms](https://github.com/tcltk/tcl/blob/core-9-0-4/license.terms) · [Tk license.terms](https://github.com/tcltk/tk/blob/core-9-0-4/license.terms)

## Phạm vi bảo mật

Dùng Pillow đã duyệt và lớp giới hạn format, kích thước từ M2 để giải mã ảnh nhập. Truyền ảnh xem trước đã xử lý sang Tk. Không chuyển nội dung nhập thành mã Tcl. Giữ ComfyUI trên loopback và không tạo HTTP listener cho giao diện desktop. Đối chiếu advisory GitHub theo tên Tcl/Tk và đọc kết quả liên quan không phát hiện dải phiên bản đã công bố khớp Tcl 9.0.4. Việc rà soát binary, runtime Windows và các nguồn advisory khác vẫn **NOT VERIFIED**. [Tcl upstream](https://github.com/tcltk/tcl/security/advisories) · [Tk upstream](https://github.com/tcltk/tk/security/advisories)

## Font tiếng Việt trên Codex Cloud

Các chuỗi tiếng Việt đã ở dạng UTF-8 NFC. Trên bản Tk 9.0.4 của máy Cloud, các font X11 mặc định trả độ rộng 0 cho các glyph như `ả` và `ệ`. Python hệ thống dùng Tk 8.6.16 với Xft hiển thị đúng cùng chuỗi. Font GNU Unifont ISO 10646 của Debian cung cấp các glyph thiếu cho Tk 9 hiện có. Đã đối chiếu archive, PCF và font index theo hồ sơ, rồi xác minh các nhãn và chuyển đổi VI/EN trên cửa sổ thật. [Manifest font](../security/cloud-x11-font.json)

Dùng `run_build_tool` trong [hướng dẫn Cloud RC](M6_CLOUD_RC_RESTORE.md) với Python hệ thống hoặc Python Cloud đã xác minh. Từ thư mục repo, chạy `run_build_tool scripts/cloud/stage_x11_font.py /workspace/scratch/local-fashion-ai-dev` để chuẩn bị font. Trong terminal thuộc phiên desktop Cloud, chạy lại với `--register` trước khi mở ứng dụng. Bước đăng ký thêm thư mục font đã xác minh cho display hiện tại. Với Tk có font mặc định đủ glyph, ứng dụng sử dụng font do Tk chọn.
