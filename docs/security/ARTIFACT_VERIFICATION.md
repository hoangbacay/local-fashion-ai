# Ứng viên và kế hoạch xác minh artifact

Danh sách S0 là đề xuất để thẩm định. Chưa khóa version, artifact, checksum hoặc giấy phép của bản phân phối cụ thể. Chưa có artifact nào được duyệt để tải hoặc cài.

| Thành phần | Nguồn tham chiếu của dự án | Mốc và mục đích |
| --- | --- | --- |
| Python 3.11, venv, pip | [Python](https://www.python.org/) và [pip](https://pip.pypa.io/) | M0, kiểm tra Python 3.11 và wheels Linux/Windows. Python cloud hiện hữu dùng để kiểm tra S0. |
| Pytest, Ruff | [Pytest](https://docs.pytest.org/), [Astral Ruff](https://docs.astral.sh/ruff/) | M0, unit tests và lint. |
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
2. Trình chủ sở hữu gói cần duyệt theo từng mốc. M0 ưu tiên Python 3.11 nếu cần bổ sung và các wheel Pytest/Ruff cùng phụ thuộc bắc cầu. Gói engine/model và Windows là yêu cầu riêng. Nếu cần hostname ngoài allowlist, xin duyệt chính xác hostname và thao tác.
3. Sau khi duyệt tải, dùng HTTPS và nguồn chính thức, lưu vào staging phù hợp. So sánh SHA-256 với giá trị upstream độc lập đáng tin cậy và xác minh chữ ký nếu có. Kiểm tra type/size, nội dung archive/script và audit lock. Dừng nếu có sai lệch. Hash tự tính chỉ định danh file khi thiếu mốc đối chiếu.
4. Sau khi duyệt cài/chạy, dùng venv và wheel đã kiểm tra. Khóa cả phụ thuộc bắc cầu theo mục tiêu Linux/Windows, dùng `pip --require-hashes --only-binary=:all:` khi tương thích. Với wheelhouse được duyệt, cài từ local bằng `--no-index --find-links`. Ghi manifest trước khi sử dụng hoặc phân phối artifact.
5. Với model, xác minh publisher, kiến trúc inpainting, revision, format, hash/metadata toàn vẹn, license, hạn chế thương mại, native ComfyUI và yêu cầu RAM/VRAM. Chỉ dùng safetensors, không remote code và không chuyển đổi từ pickle. Nếu thiếu ứng viên đủ điều kiện, ghi BLOCKED và trình phương án thay thế để chủ sở hữu quyết định.

Policy cloud hiện có không bao gồm `huggingface.co` trong allowlist hiệu lực đã quan sát. S0 không cần truy cập model host. Khi có ứng viên ở M1, đối chiếu cả host lưu artifact thực tế trước khi đề xuất thay đổi mạng.
