# Ứng viên và kế hoạch xác minh artifact

Danh sách S0 là đề xuất để thẩm định. Xem hồ sơ M0 cập nhật cho [Python](../PYTHON_COMPATIBILITY.md) và [toolchain phát triển](DEPENDENCY_AUDIT.md). Riêng wheel Ruff Linux đã được duyệt tải, xác minh, cài offline và chạy lint trong phạm vi Codex Cloud.

| Thành phần | Nguồn tham chiếu của dự án | Mốc và mục đích |
| --- | --- | --- |
| CPython, venv, pip | [Python](https://www.python.org/) và [pip](https://pip.pypa.io/) | M0 dùng Python 3.12 có sẵn trên cloud. Thẩm định phiên bản và artifact Windows riêng. |
| Ruff, Pytest | [Astral Ruff](https://docs.astral.sh/ruff/), [Pytest](https://docs.pytest.org/) | M0 đề xuất Ruff để lint. Unit tests hiện dùng unittest. Pytest được thẩm định làm ứng viên cho nhu cầu sau này. |
| Gradio | [Gradio](https://www.gradio.app/) | M3, UI. |
| Pillow | [Pillow](https://python-pillow.org/) | M2, giải mã, xử lý và xuất ảnh. |
| HTTPX | [HTTPX](https://www.python-httpx.org/) | M1, ứng viên client cho REST local. Chỉ chọn một client. |
| NumPy | [NumPy](https://numpy.org/) | M2, chỉ đưa vào nếu có nhu cầu trực tiếp hoặc là phụ thuộc đã được kiểm tra. |
| ComfyUI | [Comfy-Org](https://github.com/Comfy-Org/ComfyUI), [ComfyUI Docs](https://docs.comfy.org/) | M1, khóa revision và xác minh schema/native nodes. |
| PyTorch và CUDA runtime | [PyTorch](https://pytorch.org/), [NVIDIA](https://www.nvidia.com/) | Khóa theo ComfyUI và ma trận Python/Windows/driver. Không cài CUDA Toolkit nếu wheel/runtime đã đủ. |
| SD 1.5 Inpainting, safetensors | Model artifact chưa chọn. Dùng [Hugging Face](https://huggingface.co/) để đối chiếu publisher và revision khi được phép. | M1/M6, xác minh checkpoint native tương thích và điều kiện sử dụng/phân phối. |
| Audit và CI | [pip-audit](https://pypi.org/project/pip-audit/), [GitHub Actions](https://docs.github.com/actions) | Chọn công cụ audit dependency và secret scan theo nhu cầu. Khóa action theo SHA đã xác minh khi triển khai. |

## Quy trình

1. Xác minh tài khoản publisher từ tài liệu chính thức và xác nhận version, release/commit, URL artifact, size, format, license, attribution, hạn chế sử dụng/phân phối, checksum kỳ vọng, chữ ký nếu có, phụ thuộc, quyền cần, mục đích, CVE đã biết, phương pháp kiểm tra và rủi ro còn lại. Thiếu bằng chứng thì giữ trạng thái chưa xác minh.
2. Theo V4.0, tự tải trong Codex Cloud từ nguồn chính thức bằng HTTPS vào staging ngoài Git, theo đúng allowlist và phạm vi chi phí hiện có. Nếu thiếu quyền mạng, trình chủ sở hữu đúng hostname và thao tác cần thiết. Triển khai PC vẫn duyệt riêng.
3. So sánh size và SHA-256 với giá trị upstream độc lập đáng tin cậy, xác minh chữ ký nếu có. Kiểm tra format, archive/script, nội dung native, license và advisory của toàn bộ lock. Ghi bằng chứng vào manifest trước cài/chạy. Dừng và cách ly nếu sai lệch hoặc chưa xử lý được rủi ro nghiêm trọng.
4. Khi cổng kiểm tra đạt, tự cài trong Codex Cloud bằng venv cách ly và wheel đã kiểm tra. Khóa phụ thuộc bắc cầu theo nền tảng, dùng `pip --require-hashes --only-binary=:all:` khi tương thích và cài từ wheelhouse local bằng `--no-index --find-links`. Giới hạn quyền, chặn egress không cần thiết, kiểm thử với dữ liệu tổng hợp và ghi kết quả. [Security Policy](SECURITY_POLICY.md)
5. Với model, xác minh publisher, kiến trúc, revision, hash, header, tensor offsets, license, hạn chế sử dụng và yêu cầu RAM/VRAM. Chỉ dùng safetensors đã kiểm tra, tránh remote code và pickle. Nếu chưa đạt, giữ cổng đóng và tìm ứng viên phù hợp trong phạm vi V4.0.

Policy cloud hiện có không bao gồm `huggingface.co` trong allowlist hiệu lực đã quan sát. S0 không cần truy cập model host. Khi có ứng viên ở M1, đối chiếu cả host lưu artifact thực tế trước khi đề xuất thay đổi mạng.
