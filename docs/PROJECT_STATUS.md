# Project status

**V0.4.0 đang phát triển · CLOUD · M1A PASS · M1B BLOCKED · M2 CLOUD IMPLEMENTATION PASS · M3 CLOUD IMPLEMENTATION PASS · M4 CLOUD IMPLEMENTATION PASS · M5 PARTIAL**

- **S0/M0 PASS.** Đã xác minh tích hợp trên remote main tại `e41c9d1` và `8dea917`.
- **M1A PASS.** Contract REST đối chiếu ComfyUI v0.47.0 tại `4ff9e8438`. Client cố định loopback, từ chối redirect, giới hạn response, kiểm tra cấu trúc PNG và sở hữu job. Cleanup chỉ xóa history theo ID. Submit production từ chối trước khi mở kết nối khi thiếu workflow/model đã xác minh.
- **Kiểm thử PASS.** 35 unittest (20 adapter, 15 Foundation), 0 FAIL, 0 SKIP. Ruff 0.17.6 đã xác minh hash và hai smoke test Foundation đạt.
- **M1B BLOCKED.** Ưu tiên bản lưu trữ SD 1.5 Base của Comfy-Org. Mã Comfy-Org xác nhận revision/digest và nguồn lịch sử ghi cùng digest RunwayML. Cần con trỏ LFS, đối chiếu slug/host Hub và giấy phép tại revision. Workflow DRAFT và production inference vẫn khóa. Artifact, runtime và GPU **NOT VERIFIED**. [Contract](COMFYUI_CONTRACT.md) · [Hồ sơ model](MODEL_VERIFICATION.md)
- **GitHub V3.3.** Repository Public. Checkpoint M1A công bố dưới dạng commit mới từ main để giữ commit DRAFT cũ trong nhánh cục bộ. M2 độc lập chỉ bắt đầu sau khi xác minh M1A trên remote main.

## M2 Backend

- **PASS trong phạm vi cloud implementation.** Controller, preset, job ownership, xử lý PNG/JPEG/WebP, EXIF, mask, PNG không metadata và compositing trên canvas nguồn. Kiểm tra từng pixel ở vùng mask bằng 0 trên fixture RGBA tổng hợp.
- **PASS** 55 unittest (49 hồi quy và 6 ca Pillow), 0 FAIL, 0 SKIP. Ruff và hai smoke test Foundation đạt.
- Pillow 13.0.0 cài offline với lock một wheel. 138 tệp cài khớp byte. Test chạy trong network namespace riêng có seccomp chặn socket, môi trường sạch và không có capability hiệu lực. Provenance đầy đủ và toàn bộ advisory native vẫn **NOT VERIFIED**. [Hồ sơ Pillow](IMAGING_DEPENDENCY.md)
- Inference thật và triển khai Windows vẫn chưa xác minh. M1B tiếp tục chặn chạy job production và phát hành.

## M3 UI

- **PASS cloud implementation.** Tkinter/ttk là MVP, dùng Pillow đã duyệt. Có dark mode VI/EN, preview/mask Canvas, preset, màu, seed, trạng thái, worker theo job, before/after và export không ghi đè. Engine và GPU chưa xác minh. [Thiết kế UI](UI_DESIGN.md)
- **PASS** 70 unittest (gồm 9 desktop session và 1 ca file/preview/mask/export), Ruff, hai smoke test Foundation. Entrypoint GUI xử lý thiếu display với exit 2. GUI runtime và Windows **NOT VERIFIED**.
- Không thêm wheel. Tcl/Tk là runtime native có sẵn trên cloud và cần thẩm định theo bản Windows. Hồ sơ Gradio giữ làm lịch sử. [Dependency desktop](DESKTOP_DEPENDENCIES.md)

## M4 · An toàn và riêng tư

| Kiểm soát | Bằng chứng cloud |
| --- | --- |
| Bytes, decode, mask | Guard PNG/JPEG/WebP, giới hạn byte/pixel, single frame, chống bomb, EXIF, kiểm tra mask và giữ pixel ngoài vùng chỉnh sửa. Fixture tổng hợp chạy offline. |
| Đường dẫn và export | Từ chối path ngoài phạm vi local, leaf symlink/reparse và đối chiếu tệp đã chọn với descriptor. Kiểm thử Linux cho thay tệp, export không ghi đè, metadata và lỗi xuất không để staging. Semantics NTFS/reparse thực tế chưa xác minh. |
| Job và worker | Đúng ID sở hữu, deadline polling hữu hạn, lặp hủy/cleanup an toàn trong phạm vi mock. Worker không bị chủ động ngắt khi đóng. Dọn tệp engine thật chưa xác minh. |
| Quyền sử dụng | Xác nhận mới mỗi job ở UI/session/controller; từ chối trước decode hoặc chạm engine khi thiếu. Không suy ra tuổi, danh tính hoặc sự đồng thuận. |
| Boundary | HTTP chỉ loopback, từ chối redirect, production khóa trước gửi job; lỗi không trả body, prompt hoặc đường dẫn. Chưa chạy ComfyUI thật. |
| Kiểm thử | **PASS** 76 unittest, Ruff và hai smoke test. Rà soát bảo mật trước push gồm diff, tệp văn bản, binary exclusion và sáu nhóm mẫu credential. Quét secret chuyên dụng, toàn bộ native advisory và Windows **NOT VERIFIED**. |

M4 đạt trong phạm vi cloud implementation. Các kiểm thử triển khai giữ nguyên ở M5/M1B và cổng PC.

## M5 · Windows readiness

- Bắt đầu sau khi xác minh M4 trên GitHub tại `bcc4a49`. Có bộ script doctor/security/verify/setup offline/start/test, venv riêng và marker hoàn tất. Không có installer hoặc wheel Windows trong Git.
- Checkpoint mã `6e16a16` có **77 PASS, 0 FAIL, 1 SKIP** Windows-only. Ruff và hai smoke test PASS. Checkpoint tiếp theo cập nhật bằng chứng và phê duyệt, không sửa mã hoặc chạy lại bộ test Linux.
- Một lượt CPU `windows-2025` được duyệt về nguyên tắc. Wheel Pillow 13.0.0 Windows đã tải theo duyệt và kiểm tra tĩnh trên Codex Cloud. Hash, RECORD, metadata và kiểm kê PE đạt. Provenance đầy đủ và advisory native vẫn **NOT VERIFIED**. Chờ duyệt riêng một lượt tải wheel trên runner, cài offline và chạy với action đã khóa. **Windows CI NOT RUN**, GUI rendering và Windows 11 **NOT VERIFIED**. [Hồ sơ CI và artifact](INSTALL_WINDOWS.md)
- GitHub xác nhận `main` ở `b37e005` sau khi tích hợp riêng cấu hình CI. Workflow chỉ nhận kích hoạt thủ công và job bị khóa bằng điều kiện `false`. GitHub ghi 0 run. Mã M5 vẫn ở nhánh riêng và mốc này giữ **PARTIAL**.
- Hồ sơ M1B có 80 wheel CPU ứng viên. Có thể đề nghị duyệt tĩnh Git source đúng commit/tree và 79 wheel mới, tái sử dụng Pillow Linux đã xác minh. Nhóm này chỉ chuẩn bị smoke khởi động và health CPU. Checkpoint model, Windows GPU và inference thật giữ các cổng riêng. [Hồ sơ CPU](COMFYUI_CONTRACT.md#nhóm-artifact-dự-kiến-cho-smoke-test-cpu) · [Đường xác minh M1B](MODEL_VERIFICATION.md#đường-ngắn-nhất-qua-m1b)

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
