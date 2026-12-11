# Project status

**V0.4.0 đang phát triển · M1A PASS · M1B CLOUD CPU PASS · M2–M4 CLOUD IMPLEMENTATION PASS · M5 WINDOWS CI PASS · M6 CLOUD RC KỸ THUẬT**

- **Cloud RC v2 dựng lại từ cache dự án trống.** Dựng riêng trên Codex Cloud, tái tạo đúng hash của năm ELF Rust và sáu wheel nội bộ gồm Pillow. Prefix mới nạp đủ các extension và đạt 83 PASS, 1 SKIP Windows-only. Inference mannequin đi qua Safety Checker, giữ nguyên mọi pixel ngoài mask và khớp hash PNG của RC v2. [Quy trình và kết quả](M6_CLOUD_RC_RESTORE.md)
- **Cloud RC v2.** Đã lắp lại prefix Diffusers CPU từ năm wheel Rust dựng offline, glibc Debian đã vá DSA-6693-1, và các archive/model đã khóa. Smoke mannequin khớp digest RC, bảo toàn pixel ngoài mask và qua Safety Checker, hủy, timeout, cleanup. Font GNU Unifont đã sửa glyph tiếng Việt trên Tk 9 X11. [Manifest Cloud v2](../security/cloud-rc.rebuild-v2.json) · [Font desktop](DESKTOP_DEPENDENCIES.md)
- **Bản nháp môi trường Cloud revision 8 sẵn sàng để chủ sở hữu duyệt và Publish.** `install_script` gọi trình cài trong repo. `start_skill` ghi quy trình đã kiểm chứng từ cache dự án trống trên image Codex Cloud Linux x86-64 có toolchain nền phù hợp. Giữ pin `7aa7810` sau khi đối chiếu mã Cloud và manifest với cây đã merge trong PR #2. Cấu hình revision 8 đang ở bản nháp. [PR #2](https://github.com/hoangbacay/local-fashion-ai/pull/2) · [Quy trình khôi phục](M6_CLOUD_RC_RESTORE.md)
- **Runner M7 chờ bản vá.** Hồ sơ chính thức xác nhận image đã cấp dùng VS Enterprise 2026 18.12.1 và có thành phần MSVC 14.44. Các image Windows Server 2025 mới nhất được công bố vẫn thấp hơn các bản Microsoft ghi đã sửa CVE-2026-122215. Một lượt build thay thế đã được cấp và chưa dùng. Lượt Windows CPU tích hợp tiếp tục chờ đủ sáu wheel, cách tái tạo artifact an toàn và bằng chứng cách ly. [Hồ sơ runner](../security/windows-m7.runner-review.json) · [Manifest Windows offline](../security/windows-m7.offline-deployment.json)
- **M7 Windows CI số 1 dừng ở preflight.** Runner cấp image có VS 2026 khác profile đã thẩm định. Không có wheel thay thế từ lượt này. Tiếp tục giữ **LOCAL DEPLOYMENT APPROVAL GATE** và điều kiện của lượt tích hợp. [Job M7](https://github.com/hoangbacay/local-fashion-ai/actions/runs/48504154468) · [Manifest Windows offline](../security/windows-m7.offline-deployment.json)
- **M7 native Windows HOLD.** Đã đối chiếu 14 đầu vào build nguồn. Sáu wheel Windows cần thay và xác minh trên runner Windows được duyệt. Lượt M5 thủ công đã hoàn tất trong phạm vi M5. [Manifest triển khai offline](../security/windows-m7.offline-deployment.json)
- **M7 PREPARATION trên Cloud.** Prefix RC lắp lại thành công và tái tạo SHA-256 của fixture casual. Tập Windows 49 wheel khớp SHA-256, xác nhận tĩnh 438 cubin `sm_75` trong đúng PyTorch CUDA. Các hold của Windows và kiểm thử worker/GPU còn mở. Dừng tại **LOCAL DEPLOYMENT APPROVAL GATE**. [Hồ sơ M7](M7_PREPARATION.md)
- **M1B PASS trên Cloud CPU.** PyTorch 2.15.0 CPU generic nạp OpenBLAS 0.3.34 và trả `mkl.is_available() == False`. Diffusers chạy qua controller thật trên mannequin, bảo toàn pixel ngoài mask, kiểm tra ảnh đích và dọn job sau hủy hoặc timeout. Hồi quy ghi **83 PASS, 1 SKIP Windows-only**. [Hồ sơ PyTorch](M1B_PYTORCH_REMEDIATION.md)
- **Cloud RC kỹ thuật.** Hồ sơ chạy, lock, chứng cứ và giới hạn triển khai đã lưu. Đặc tả ghi giấy phép MIT cho mã nguồn đang chờ chủ sở hữu xác nhận. [Hồ sơ Cloud RC](M6_CLOUD_RC.md)

## Lịch sử trước Cloud RC v2

- **Khắc phục Rust.** Đã build và smoke offline năm extension, gồm safetensors, tokenizers, pydantic-core, hf-xet và kernels. Lock 48 wheel qua pip dry-run. M1B vẫn BLOCKED vì PyTorch 2.15.0+cpu nhúng oneMKL 2024.2 trong dải CVE-2025-31948. [Hồ sơ Rust](M1B_RUST_REMEDIATION.md)
- **Pillow build từ source đạt hồi quy Cloud.** Hai build offline cho wheel giống hệt, các codec MVP dùng thư viện Debian đã đối chiếu. Lock Diffusers ứng viên còn 48 wheel và bỏ torchvision theo metadata. M1B vẫn BLOCKED vì advisory crate Rust nhúng và cổng nạp checker thật chưa đạt. [Hồ sơ xử lý native](M1B_NATIVE_REMEDIATION.md)
- **Diffusers là ứng viên ưu tiên cho ảnh tĩnh.** Đã tái xác minh SD 1.5 Base, xác minh tĩnh checker safetensors từ CompVis và kiểm tra lock 49 wheel. M1B vẫn BLOCKED vì cần binary native đã vá cùng kiểm chứng nạp checker. Hồi quy đủ suite chạy 81 PASS, 0 FAIL, 1 SKIP Windows-only. [Hồ sơ Diffusers](M1B_DIFFUSERS.md)
- **Khôi phục V4.0 trên revision Cloud mới, ngày 2026-12-08.** GitHub và checkpoint đã xác minh. Hub/CDN truy cập được, SD 1.5 Base qua SHA-256 và kiểm tra safetensors tĩnh. Hai archive Conda đã kiểm tra lại và có lock ứng viên 159 gói. M1B vẫn **BLOCKED** vì cổng runtime và safety checker chưa đạt. 70 unit test, Ruff và hai smoke cấu hình đạt. [Bằng chứng khôi phục](M1B_CLOUD_RECOVERY.md)
- **S0/M0 PASS.** Đã xác minh tích hợp trên remote main tại `e41c9d1` và `8dea917`.
- **M1A PASS.** Contract REST đối chiếu ComfyUI v0.47.0 tại `4ff9e8438`. Client cố định loopback, từ chối redirect, giới hạn response, kiểm tra cấu trúc PNG và sở hữu job. Cleanup chỉ xóa history theo ID. Submit production từ chối trước khi mở kết nối khi thiếu workflow/model đã xác minh.
- **Kiểm thử PASS.** 35 unittest (20 adapter, 15 Foundation), 0 FAIL, 0 SKIP. Ruff 0.17.6 đã xác minh hash và hai smoke test Foundation đạt.
- **ComfyUI dự phòng đang bị chặn.** Git source ComfyUI khớp commit/tree, 79/79 wheel khớp size và SHA-256. Wheel PyAV 19.0.2 chứa FFmpeg 9.0.2 nằm trong dải ảnh hưởng CVE-2026-125204. Đã tách wheel này. Tải model Comfy-Org đã được duyệt có điều kiện. `huggingface.co` đã truy cập được ở revision mới, hồ sơ provenance của bản mirror ghi **PARTIAL**. [Contract](COMFYUI_CONTRACT.md) · [Hồ sơ model](MODEL_VERIFICATION.md)
- **V4.0 có hiệu lực.** Chính sách tự chủ Cloud đã vào `main` tại `51aa1fd`. Trình kiểm tra Safetensors dùng thư viện chuẩn đã qua ca kiểm thử cấu trúc, hash và đường dẫn. Hồi quy Cloud cách ly ngày 2026-12-08 ghi **81 PASS, 0 FAIL, 1 SKIP** Windows-only. Ruff, hai smoke cấu hình và smoke CLI trên fixture tổng hợp đạt. Runtime thật, inference và số đo hiệu năng vẫn chờ M1B. Cloud RC chờ các bằng chứng này. [Security Policy](security/SECURITY_POLICY.md) · [Cách kiểm tra model](MODEL_VERIFICATION.md)
- **Kiểm tra quyền mạng ở checkpoint trước.** Instance cũ dùng revision cấu hình cũ, HEAD Hugging Face bị proxy từ chối 403. Hai archive Conda Forge PyAV và FFmpeg 9.1 qua kiểm tra tĩnh. Phương án này chờ lock và audit toàn bộ dependency trước khi cài hoặc chạy. [Tuyến tải model](MODEL_VERIFICATION.md) · [Phương án runtime](COMFYUI_CONTRACT.md)
- **GitHub V3.3.** Repository Public. Checkpoint M1A công bố dưới dạng commit mới từ main để giữ commit DRAFT cũ trong nhánh cục bộ. M2 độc lập chỉ bắt đầu sau khi xác minh M1A trên remote main.
- Ở checkpoint trước 2026-12-08, ComfyUI từng được chọn làm engine chính. Các bằng chứng Hub/CDN, kiểm tra tệp local và quyết định cũ vẫn nằm trong lịch sử dự án. [Quyết định](DECISIONS.md) · [Preflight model](MODEL_VERIFICATION.md)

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
- **M5 PASS trong phạm vi Windows CI.** GitHub xác nhận một job `windows-2025` thành công. `OWNER_SUPPLIED_CI_LOG_EVIDENCE` ghi **78 PASS, 0 FAIL, 0 SKIP**, toolchain, Pillow 13.0.0, PowerShell, Unicode, NTFS reparse/locking, setup/startup và Tkinter GUI smoke đạt. Source `24a9ea6` giữ nguyên so với checkpoint `6f3fda1`. Windows 11 và GTX 1660 SUPER trên PC mục tiêu vẫn **NOT VERIFIED**. [Hồ sơ CI và artifact](INSTALL_WINDOWS.md)
- Lượt CI đã duyệt hoàn tất. Giữ nguyên workflow `if: false` từ `7b988c5` khi tích hợp M5. [Lượt CI](https://github.com/hoangbacay/local-fashion-ai/actions/runs/47246343237)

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
