# Python và tương thích Windows/AI Engine

Đối chiếu ngày 2026-12-01. Kiểm tra interpreter sẵn có trên Codex Cloud và metadata upstream qua HTTPS. Chưa thử Windows, tải wheel/installer/model hoặc chạy mã upstream.

## Đề xuất theo môi trường

| Môi trường | Phiên bản và cơ sở | Trạng thái |
| --- | --- | --- |
| Foundation trên cloud | Dùng CPython **3.12** làm baseline phát triển. Interpreter **3.12.14** đã có trên Linux x86-64, đủ chạy mã Foundation bằng thư viện chuẩn. | Interpreter đã kiểm tra trực tiếp. |
| Ứng dụng độc lập trên Windows 11 x64 | Đánh giá **CPython 3.14 x64 bản có GIL** ở Windows CI và khi chọn artifact triển khai. Dòng 3.14 còn lịch bugfix và binary installers chính thức đến khoảng tháng 10/2027. Giữ mã Foundation tương thích baseline 3.12 và xác nhận thực tế trên 3.14 trước khi chốt. | Có căn cứ từ vòng đời upstream. Runtime ứng dụng và dependency trên Windows **NOT VERIFIED**. |
| ComfyUI trên Windows 11 x64 | Chọn interpreter riêng theo bản ComfyUI đã khóa ở M1. Upstream mô tả bản Windows Portable NVIDIA dùng **Python 3.13 + PyTorch CUDA 13.0**. Đây là một tổ hợp để thẩm định, chưa chọn gói portable hay bản cài thủ công. | Tài liệu và thẻ wheel được đối chiếu. Khả năng chạy trên GTX 1660 SUPER **NOT VERIFIED**. |

Tài liệu CPython 3.12 ghi hỗ trợ Windows 8.1 trở lên. PEP 693 liệt kê 3.12.10 là bản bugfix cuối có binary installers và xếp 3.12.14 vào nhóm bản vá chỉ phát hành mã nguồn. PEP này đã ghi các bản 3.12.15 và 3.12.16. Bản cài đặt Windows từ python.org cho đúng 3.12.14 vì vậy chưa có cơ sở để lên kế hoạch. Dòng 3.12 nhận bản vá mã nguồn đến khoảng tháng 10/2028. [Tài liệu Windows của CPython 3.12](https://raw.githubusercontent.com/python/cpython/3.12/Doc/using/windows.rst) · [PEP 693](https://peps.python.org/pep-0693/)

Nhật ký bảo mật upstream 3.12.16 ghi nhận các bản sửa sau 3.12.14, ví dụ CVE-2026-114583 trong `tarfile` và CVE-2026-115557 trong `ssl`. Mức backport của interpreter cloud chưa được xác minh. Dùng 3.12.14 sẵn có để chạy test Foundation với dữ liệu tổng hợp. Chọn và thẩm định patch riêng trước khi dùng cho bản phát hành. [Nhật ký CPython 3.12.16](https://raw.githubusercontent.com/python/cpython/v3.12.16/Misc/NEWS.d/3.12.16.rst)

Python 3.11 từng được ưu tiên ở S0 nhưng chưa có trong cloud, bước xác minh ở M0 không cần bổ sung interpreter này. Dòng 3.11 đang nhận bản vá mã nguồn đến khoảng tháng 10/2027. Dòng 3.13 cũng đã chuyển sang giai đoạn bản vá mã nguồn, với ngoại lệ 3.13.17 có binary installers. Mọi Python đi kèm engine cần đối chiếu patch thực và nguồn phát hành của chính artifact ở M1/M6. [PEP 664](https://peps.python.org/pep-0664/) · [PEP 719](https://peps.python.org/pep-0719/) · [PEP 745](https://peps.python.org/pep-0745/)

## Bằng chứng cho engine

- Hướng dẫn cài thủ công của ComfyUI đề cập Python 3.12, 3.13 và 3.14. Metadata upstream quan sát ở M0 khai báo `requires-python = ">=3.10"`. Khoảng metadata rộng này mô tả mức khai báo của dự án. Khi chọn bản triển khai, cần kiểm tra tất cả phụ thuộc của revision đó. [Hướng dẫn cài ComfyUI](https://github.com/Comfy-Org/ComfyUI/blob/master/docs/installation.md) · [Manifest upstream](https://github.com/Comfy-Org/ComfyUI/blob/master/pyproject.toml)
- Tài liệu phát hành PyTorch 2.9.1 ghi các build Windows x86-64 tương thích Windows 10 trở lên. Index chính thức có wheel `win_amd64` cho CPython 3.12, 3.13 và 3.14 ở dòng `cu130`. Ví dụ metadata đã đối chiếu gồm `torch 2.9.1`, `torchvision 0.24.1` và `torchaudio 2.9.1`. Các phiên bản này minh họa thẻ nền tảng và ABI. Khóa version, rà soát bảo mật và lựa chọn các package thực sự cần dùng thuộc M1. [Tài liệu phát hành](https://github.com/pytorch/pytorch/blob/v2.9.1/RELEASE.md#operating-systems) · [Index torch](https://download.pytorch.org/whl/cu130/torch/) · [Index torchvision](https://download.pytorch.org/whl/cu130/torchvision/) · [Index torchaudio](https://download.pytorch.org/whl/cu130/torchaudio/)
- Tài liệu ComfyUI mô tả một build `cu126` cho GTX 10 series trở về trước và bản NVIDIA portable chuẩn dùng `cu130`. GTX 1660 SUPER cần xác minh riêng với đúng wheel, kiến trúc GPU được wheel hỗ trợ và driver thực tế. Tên wheel và thẻ CUDA chưa cung cấp kết quả load, inference hay mức VRAM. [Hướng dẫn Windows Portable của ComfyUI](https://github.com/Comfy-Org/ComfyUI/blob/master/docs/installation.md#windows-portable)

## Xác minh tiếp theo

- M1 chọn revision ComfyUI, kiểm tra phiên bản Python nhúng hoặc Python cài thủ công, wheel và dependency bắc cầu. Xác minh CUDA runtime, kiến trúc GPU do wheel hỗ trợ và yêu cầu driver bằng nguồn NVIDIA/PyTorch chính thức. Cấu hình riêng cho tiến trình ứng dụng và ComfyUI để adapter localhost chỉ phụ thuộc contract của engine.
- M5 kiểm tra Foundation và đường dẫn trên Windows GitHub-hosted theo phạm vi đã duyệt. M7 mới xác nhận driver, CUDA, khả năng khởi động và inference trên GTX 1660 SUPER 6 GB khi chủ sở hữu cho phép. Đến lúc đó mới chốt khả năng chạy preset 512 × 512 trong ngân sách VRAM.
