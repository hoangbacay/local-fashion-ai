# Project status

**M0 Foundation · CLOUD · V0.1.0 đang phát triển · Kiểm tra kỹ thuật PASS · Chủ sở hữu duyệt có điều kiện theo V3.2**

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
| Nghiệm thu | **PASS** cho các kiểm tra bắt buộc của Foundation trên cloud, được kiểm thử lại theo V3.2. Xác minh remote sau từng lần tích hợp. |

## GitHub ngày 2026-12-01

- Chủ sở hữu duyệt V3.2 cho repository Public. GitHub công khai hiển thị không có ruleset áp dụng hoặc legacy branch protection trên main.
- S0 đã tích hợp fast-forward từ `75d17af` đến `e41c9d1`. Đã xác minh lại ref remote main sau push. Dùng fast-forward thông thường cho M0 sau rà soát các tree sẽ công bố.
- Kiểm tra lại `unittest`, Ruff đã xác minh hash và hai smoke test trước khi tích hợp. Kết quả 15 PASS, 0 FAIL, 0 SKIP, lint và smoke PASS.
- Chỉ bắt đầu M1 sau khi remote main chứa M0. Các cổng phê duyệt mới về artifact, chi phí, quyền và triển khai PC vẫn có hiệu lực.
