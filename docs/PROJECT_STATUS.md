# Project status

**M0 Foundation · CLOUD · V0.1.0 đang phát triển · PARTIAL**

## Git và môi trường

- Repository `hoangbacay/local-fashion-ai`. Chủ sở hữu báo đã nghiệm thu và merge S0. Ngày 2026-12-01, `git ls-remote` và `git fetch` vẫn quan sát `origin/main` ở `75d17af31ce6eccfb837276429ad09438dfbcf5f`. Commit S0 `e41c9d1` và các tài liệu S0 chưa có trên ref này.
- Nhánh `feat/m0-foundation` bắt đầu từ commit S0. So sánh với `docs/s0-cloud-security` để review riêng diff M0. Khi xác minh S0 trên `main`, đối chiếu lại base trước khi mở PR M0 vào `main`. GitHub CLI GraphQL trả `Forbidden`.
- Cloud Debian 13 x86_64 có CPython 3.12.14 và Git 2.56.1. Policy mạng `restricted/enforced` dùng preset sẵn có. M0 dùng interpreter hiện hữu cho tests với dữ liệu tổng hợp. [Tương thích Python và engine](PYTHON_COMPATIBILITY.md)

## Kết quả

| Hạng mục | Kết quả |
| --- | --- |
| Foundation | Cấu trúc package `src/`, config, logging console, lệnh kiểm tra cấu hình và engine interface. Mock chỉ xuất hiện trong `tests/unit/`. |
| Linux unit test | **PASS** 15, **FAIL** 0, **SKIP** 0 bằng unittest. |
| Smoke test | **PASS** cả hai đường chạy. Config hợp lệ trả mã 0, config sai trả mã 2 và log sự kiện cố định. |
| Toolchain | Pytest và Ruff **NOT RUN**. Chưa chạy build/install package hoặc CI. Dùng mã nguồn qua `PYTHONPATH=src`. |
| Security | Đã xác minh metadata dependency, đối chiếu hash kỳ vọng và tra cứu advisory. Xác minh byte/chữ ký wheel đã tải, cài toolchain và secret scan đầy đủ **NOT RUN**. |
| AI và phần cứng | Inference, Windows 11 và GTX 1660 SUPER **NOT VERIFIED**. Chưa truy cập PC. M0 không có implementation ComfyUI. |

## Phê duyệt và bước tiếp theo

- Chủ sở hữu duyệt tải bộ sáu wheel phát triển Linux x86_64. Sau khi xác minh artifact thực tế, cần duyệt riêng để cài và thực thi Pytest/Ruff trong cloud venv. [Danh sách, nguồn, hash và hồ sơ advisory](security/DEPENDENCY_AUDIT.md)
- Xác minh S0 trên `main` trước khi mở PR M0 vào đó. Sau khi toolchain được duyệt, chạy Pytest và Ruff theo [hướng dẫn](../README.md). Tiếp tục M1 khi M0 được nghiệm thu và được giao.
