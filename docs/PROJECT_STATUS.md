# Project status

**M0 Foundation · CLOUD · V0.1.0 đang phát triển · Kiểm tra kỹ thuật PASS · Chờ nghiệm thu**

## Definition of Done M0

| Phạm vi | Kết quả |
| --- | --- |
| Package nguồn | **PASS**. Sáu module Python parse được, entry point chạy từ `src/` và không khai báo runtime dependency. |
| Config và loopback | **PASS**. URL cố định ở `127.0.0.1`, cấu hình port/log level được xác thực. M0 chưa có HTTP listener hoặc adapter thật. |
| Logging | **PASS**. Console ghi sự kiện cố định, không lặp giá trị cấu hình sai và không sửa root logger. |
| Engine interface và mock | **PASS**. Interface độc lập transport. Mock chỉ nằm trong test và có ca kiểm tra job, hủy, timeout, cleanup. |
| Unit và smoke tests | **PASS**. 15 unittest, 0 lỗi, 0 skip tại CPython 3.12.14 trên Debian 13 x86_64. Smoke cho cấu hình hợp lệ và sai lần lượt trả 0 và 2. |
| Ruff và lock | **PASS**. Wheel Linux Ruff 0.17.6 khớp size/SHA-256 trước cài, cài offline theo lock và xác minh binary sau cài. `ruff check .` trả 0. Không cần sửa mã nguồn. |
| Git, tài liệu và secret scan | **PASS** trong phạm vi M0. Review diff, mode tệp, Git exclusions và sáu nhóm mẫu credential. Wheel và venv ngoài checkout Git. [Hồ sơ bảo mật](security/DEPENDENCY_AUDIT.md) · [Manifest](../security/artifact-manifest.json) |
| Giới hạn | Chữ ký, provenance, toàn bộ đồ thị advisory native, Windows, ComfyUI và GPU **NOT VERIFIED**. Build/cài package sản phẩm, CI, Pytest và secret scan chuyên dụng **NOT RUN**. |
| Nghiệm thu/merge | **BLOCKED** cho PR M0 vào `main` trong khi S0 chưa vào `main`. Nhánh M0 sẵn sàng để chủ sở hữu review. |

## GitHub ngày 2026-12-01

- `main` ở `75d17af`, chỉ có README. `docs/s0-cloud-security` ở `e41c9d1`; xác minh S0 chưa vào `main`.
- `feat/m0-foundation` bắt đầu lượt xác minh ở `a520747`. Kết quả cài đặt, lint và hồ sơ nghiệm thu được cập nhật trên nhánh này. GitHub CLI GraphQL trả `Forbidden`.
- Trên điện thoại, mở hoặc dùng lại PR có base `main`, compare `docs/s0-cloud-security`, review và tự merge S0. Nếu có tùy chọn, **Create a merge commit** giữ ancestry S0. [Mở PR S0 thủ công](https://github.com/hoangbacay/local-fashion-ai/compare/main...docs/s0-cloud-security?expand=1)
- Review riêng M0 qua diff từ nhánh S0. Sau khi S0 merge, xác minh lại base và danh sách file trước khi tạo PR M0 vào `main`. Nếu S0 squash/rebase, đối chiếu nội dung S0 trên `main` rồi tạo nhánh mới từ `main` để cherry-pick riêng các commit M0. [Diff M0 từ S0](https://github.com/hoangbacay/local-fashion-ai/compare/docs/s0-cloud-security...feat/m0-foundation)

Dừng tại checkpoint nghiệm thu M0. M1 chưa bắt đầu.
