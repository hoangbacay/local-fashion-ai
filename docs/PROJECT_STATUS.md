# Project status

**V0.2.0 đang phát triển · CLOUD · M1A PASS · M1B BLOCKED · M2 PARTIAL**

- **S0/M0 PASS.** Đã xác minh tích hợp trên remote main tại `e41c9d1` và `8dea917`.
- **M1A PASS.** Contract REST đối chiếu ComfyUI v0.47.0 tại `4ff9e8438`. Client cố định loopback, từ chối redirect, giới hạn response, kiểm tra cấu trúc PNG và sở hữu job. Cleanup chỉ xóa history theo ID. Submit production từ chối trước khi mở kết nối khi thiếu workflow/model đã xác minh.
- **Kiểm thử PASS.** 35 unittest (20 adapter, 15 Foundation), 0 FAIL, 0 SKIP. Ruff 0.17.6 đã xác minh hash và hai smoke test Foundation đạt.
- **M1B BLOCKED.** Workflow DRAFT chỉ trong tài liệu. Metadata checkpoint Base do chủ sở hữu cung cấp, nguồn model ngoài allowlist cloud. Artifact, engine thật, Windows và GPU **NOT VERIFIED**. Chưa tải model hoặc runtime. [Contract](COMFYUI_CONTRACT.md) · [Hồ sơ model](MODEL_VERIFICATION.md)
- **GitHub V3.3.** Repository Public. Checkpoint M1A công bố dưới dạng commit mới từ main để giữ commit DRAFT cũ trong nhánh cục bộ. M2 độc lập chỉ bắt đầu sau khi xác minh M1A trên remote main.

## Checkpoint M2 độc lập

- Xác minh M1A trên remote main tại `35c4926` trước khi mở nhánh `feat/m2-backend`.
- Controller đã có config, preset và seed có kiểu, giới hạn payload/capacity, sở hữu job, theo dõi, hủy, dọn tài nguyên và đối chiếu submit không chắc chắn. Interface imaging tách riêng decode, chuẩn hóa mask và kiểm tra đầu ra. Test doubles chỉ có trong unit tests.
- **PASS** 49 unittest gồm 14 ca controller, 20 ca adapter và 15 ca Foundation. Ruff và hai smoke test đạt.
- **BLOCKED** cho decoder/compositing thật. Guard stdlib PNG/JPEG/WebP đã có kiểm thử. Wheel Pillow Linux đã xác minh tĩnh, đang chờ duyệt cài và chạy. Provenance đầy đủ và toàn bộ advisory native chưa xác minh. [Hồ sơ dependency](IMAGING_DEPENDENCY.md)
- M2 là checkpoint code độc lập trên nhánh phát triển, chưa đủ điều kiện tích hợp vào main. M1B vẫn chặn phát hành.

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
- S0 đã tích hợp fast-forward từ `75d17af` đến `e41c9d1`. M0 đã tích hợp fast-forward từ `e41c9d1` đến `8dea917` sau rà soát 62 blob văn bản qua sáu nhóm mẫu credential. Đã xác minh riêng commit remote main sau mỗi push.
- Kiểm tra lại `unittest`, Ruff đã xác minh hash và hai smoke test trước khi tích hợp. Kết quả M0 là 15 PASS, 0 FAIL, 0 SKIP, lint và smoke PASS. Sau đó mới mở nhánh M1.
