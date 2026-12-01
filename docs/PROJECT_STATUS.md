# Project status

**M0 Foundation · CLOUD · V0.1.0 đang phát triển · PARTIAL · Installation Approval Gate**

## GitHub ngày 2026-12-01

| Ref hoặc commit | Quan sát |
| --- | --- |
| `main` | `75d17af31ce6eccfb837276429ad09438dfbcf5f`. Trùng HEAD mặc định từ GitHub và kết quả fetch. S0 chưa vào main. |
| `docs/s0-cloud-security` | `e41c9d137fd1b1d6c0ecf2d89778417c797ab24f`, con trực tiếp của `75d17af`. |
| `feat/m0-foundation` trước lượt xác minh wheel | `270214a`, nối tiếp `3ad48cd`, là con trực tiếp của `e41c9d1`. Hồ sơ xác minh wheel được cập nhật trên nhánh M0. |

GitHub CLI GraphQL trả `Forbidden`. [Mở PR S0 thủ công](https://github.com/hoangbacay/local-fashion-ai/compare/main...docs/s0-cloud-security?expand=1). Trên điện thoại, chọn base `main` và compare `docs/s0-cloud-security`, xem **Files changed** gồm 12 tệp, chọn **Create pull request**, rồi review và tự merge khi đạt. Nếu GitHub cho chọn, **Create a merge commit** giữ ancestry của S0 và đơn giản hóa PR M0. Giữ nhánh S0 trong lúc đối chiếu M0.

Sau khi chủ sở hữu merge S0, kiểm tra lại ref bằng Git. Nếu `e41c9d1` là ancestor của `origin/main`, kiểm tra danh sách commit và diff ba chấm `origin/main...feat/m0-foundation` trước khi mở PR M0. Nếu GitHub squash/rebase, trước hết xác minh nội dung S0 đã vào `main`, sau đó tạo nhánh review mới từ `origin/main` và cherry-pick riêng commit M0 từ dải `e41c9d1..feat/m0-foundation` theo thứ tự. Chỉ dùng nhánh hiện tại trực tiếp cho PR vào main khi diff đã loại đúng phạm vi S0. [Diff M0 từ S0](https://github.com/hoangbacay/local-fashion-ai/compare/docs/s0-cloud-security...feat/m0-foundation)

## Kết quả

| Hạng mục | Kết quả |
| --- | --- |
| Diff S0 | **PASS**. 12 tệp UTF-8 thường, mode 100644 và 233 dòng thêm. Diff sạch whitespace, chỉ có tài liệu và .gitignore. Rà soát 6 nhóm mẫu credential không thấy khớp. Secret scan đầy đủ **NOT RUN**. |
| Foundation trên cloud | **PASS** 15 unit tests với unittest trên Debian 13 x86_64, Python 3.12.14. Smoke lệnh cấu hình trả 0 với input hợp lệ và 2 với input sai, log sự kiện cố định. |
| Toolchain | Ruff chưa cài và chưa chạy, chờ phê duyệt. Unit tests tiếp tục dùng unittest. Pytest được hoãn. Build/install package và CI **NOT RUN**. |
| Artifact M0 | **PASS** cho đúng một wheel Ruff Linux. Nguồn, kích thước và SHA-256 thực, ZIP/RECORD, metadata, LICENSE và nội dung tĩnh đều đã đối chiếu. Wheel nằm ngoài checkout Git. [Manifest](../security/artifact-manifest.json) |
| Provenance và advisory | PyPI ghi Trusted Publishing và `yanked=false`. Không thấy advisory áp dụng trong tra cứu Ruff và 27 tên crate đã chọn. Attestation, chữ ký, toàn bộ đồ thị native và hành vi của binary **NOT VERIFIED**. [Hồ sơ dependency](security/DEPENDENCY_AUDIT.md) |
| Python/AI/phần cứng | [Đánh giá compatibility](PYTHON_COMPATIBILITY.md). Windows 11, ComfyUI runtime, inference và GTX 1660 SUPER **NOT VERIFIED**. |

## Installation Approval Gate

Phê duyệt tải **Ruff 0.17.6** Linux x86_64 đã được thực hiện và kiểm tra. Chờ chủ sở hữu duyệt riêng cài offline wheel đã xác minh vào venv quyền thường trên Codex Cloud và chạy lint bằng đúng binary đã đối chiếu. Windows, Pytest, runtime sản phẩm và M1 nằm ngoài cổng này. [Hồ sơ artifact và phạm vi phê duyệt](security/DEPENDENCY_AUDIT.md)
