# Roadmap

| Mốc | Phiên bản | Bằng chứng nghiệm thu |
| --- | --- | --- |
| S0 | Chưa phát hành | Xác minh checkout, quyền Git, công cụ và policy mạng cloud. Ghi thiết kế, threat model, danh mục ứng viên và kế hoạch duyệt. Chuẩn bị PR tài liệu. |
| M0 | V0.1.0 | Package, config, logging tối thiểu, contract test-only, unit test và lint chạy thật. Lock dependency có hash và đã xác minh. |
| M1A | V0.2.0 | Adapter ComfyUI, contract HTTP theo revision, loopback, lỗi, timeout, quyền sở hữu job, test giả lập, hồi quy và lint. Gửi job production bị chặn đến M1B. |
| M1B | V0.2.0 | Workflow và model đã xác minh, kiểm tra runtime thật sau khi qua cổng bảo mật V4.0, kiểm chứng inference và chất lượng. Cổng phát hành. |
| M2 | V0.3.0 | Preset, preprocessing, mask, compositing, giới hạn và xuất ảnh. Test pipeline với fixture tổng hợp PASS. |
| M3 | V0.4.0 | Tkinter/ttk dark mode, ảnh local, mask, settings, before/after và export. Kiểm thử headless cho logic; GUI Windows xác minh riêng. |
| M4 | V0.5.0 | Safety/privacy controls, giới hạn tài nguyên, regression, dependency audit, static analysis và secret scan có báo cáo. |
| M5 | V0.6.0 | Windows CI GitHub-hosted và script quyền thường. Test đường dẫn, startup, profile và phục hồi lỗi. |
| M6 | V0.9.0-rc.1 | Cloud RC v2 với Diffusers. Đã kiểm chứng dựng lại từ cache dự án trống trên image Codex Cloud phù hợp. Giấy phép mã nguồn chờ chủ sở hữu xác nhận. |
| M7 · Chuẩn bị | V0.9.x | Danh mục bản Windows, isolation, benchmark, runbook offline và rollback. Build và tích hợp Windows chờ runner đạt Security Gate. Triển khai dừng tại LOCAL DEPLOYMENT APPROVAL GATE. |
| M7 · Triển khai | V0.9.x | Sau phê duyệt local, kiểm tra artifact Windows đã đạt, worker/egress, inference và peak VRAM trên GTX 1660 SUPER, chất lượng và regression. |
| M8 | V1.0.0 | Đạt tiêu chí cloud và local, hoàn tất rà soát bảo mật/giấy phép, chuẩn bị release để chủ sở hữu duyệt. |

Mỗi mốc có nhánh riêng. Tích hợp tự động khi tiêu chí đạt, dữ liệu public đã rà soát và quy tắc nhánh cho phép. Dùng PR khi GitHub yêu cầu. M1B đạt ở phạm vi Cloud CPU. Từ V4.0, thao tác artifact trên Codex Cloud theo cổng kiểm tra tự động. Triển khai PC và phát hành stable có phê duyệt riêng. [Security Gate](security/ARTIFACT_VERIFICATION.md) · [Chuẩn bị M7](M7_PREPARATION.md)
