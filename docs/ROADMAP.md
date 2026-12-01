# Roadmap

| Mốc | Phiên bản | Bằng chứng nghiệm thu |
| --- | --- | --- |
| S0 | Chưa phát hành | Xác minh checkout, quyền Git, công cụ và policy mạng cloud. Ghi thiết kế, threat model, danh mục ứng viên và kế hoạch duyệt. Chuẩn bị PR tài liệu. |
| M0 | V0.1.0 | Package, config, logging tối thiểu, contract test-only, unit test và lint chạy thật. Lock dependency có hash và đã xác minh. |
| M1 | V0.2.0 | Adapter ComfyUI, native workflow/API theo revision, health, model availability, job, lỗi, timeout và cleanup. Test contract PASS. |
| M2 | V0.3.0 | Preset, preprocessing, mask, compositing, giới hạn và xuất ảnh. Test pipeline với fixture tổng hợp PASS. |
| M3 | V0.4.0 | Gradio dark mode, upload, mask, settings, before/after và export dùng backend thật. Rà soát địa chỉ bind và trạng thái UI. |
| M4 | V0.5.0 | Safety/privacy controls, giới hạn tài nguyên, regression, dependency audit, static analysis và secret scan có báo cáo. |
| M5 | V0.6.0 | Windows CI GitHub-hosted và script quyền thường. Test đường dẫn, startup, profile và phục hồi lỗi. |
| M6 | V0.9.0-rc.1 | Cloud audit, lock, manifest, license review, hướng dẫn Windows và checklist. Dừng để chờ duyệt triển khai local. |
| M7 | V0.9.x | Windows preflight, xác minh artifact trước thực thi, inference và peak VRAM trên GTX 1660 SUPER, offline/privacy và regression. |
| M8 | V1.0.0 | Đạt tiêu chí cloud và local, hoàn tất rà soát bảo mật/giấy phép, chuẩn bị release để chủ sở hữu duyệt. |

Mỗi mốc có nhánh riêng. Từ V3.2, có thể tích hợp tự động khi tiêu chí đạt, diff và dữ liệu public đã rà soát và quy tắc nhánh cho phép. Dùng PR khi GitHub yêu cầu. Xác minh remote main sau từng mốc, theo thứ tự S0 rồi M0 trước khi bắt đầu M1. Model, binary, cài đặt và chạy mã ngoài lần đầu cần phê duyệt theo [quy trình artifact](security/ARTIFACT_VERIFICATION.md).
