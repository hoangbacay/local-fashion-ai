# Kiến trúc MVP

```text
Tkinter/ttk UI → Input Validation → Safety Validation → Fashion Controller
          → Job Manager → Engine Adapter → ComfyUI Local API → Inference
          → Post-processing → Output Validation → Local Export
```

| Lớp | Trách nhiệm |
| --- | --- |
| UI | Dark mode, tiếng Việt mặc định, tiếng Anh thứ hai. Upload, mask, preset, tham số, trạng thái thật và so sánh kết quả. |
| Validation và safety | Kiểm tra dữ liệu đầu vào và chính sách trước khi tạo job. Từ chối yêu cầu không hợp lệ. |
| Controller và job manager | Chuyển cấu hình đã xác thực thành job, giới hạn concurrency, lưu trạng thái và thời hạn, dọn tài nguyên trên đường thành công/lỗi. |
| Engine adapter | Một implementation ComfyUI với interface cho health, model, submit, monitor, output, cleanup và cancel nếu API hỗ trợ. Test doubles chỉ ở test. |
| Imaging | Xác thực format giải mã và kích thước, giới hạn byte/pixel, áp EXIF orientation, chuẩn hóa mode, duy trì aspect ratio, biến đổi ảnh và mask đồng bộ, composite và bỏ metadata khi xuất. |
| Export | Tạo tên file do ứng dụng quản lý, kiểm tra phạm vi thư mục đích, dùng ghi an toàn và giữ nguyên ảnh nguồn. |

Engine mặc định `http://127.0.0.1:8188`. Dùng endpoint cố định trên loopback, không theo redirect, không gửi request qua proxy môi trường và chỉ chấp nhận dữ liệu phản hồi trong giới hạn. Workflow được quản lý trong repo, xác thực native node, tham số, ánh xạ mask, checkpoint và API schema theo revision đã khóa ở M1. Đường dẫn/tên file từ phản hồi cần được xác minh trước khi lấy kết quả. Với timeout/cancel, phân biệt hết thời gian chờ phía app và xác nhận job đã dừng ở engine.

Giới hạn ảnh, workflow, số job và thời gian giữ tệp sẽ được chốt và kiểm thử ở milestone tương ứng. Đặt batch 1 cho profile 6 GB. Khi engine báo OOM, giải phóng tài nguyên do ứng dụng sở hữu và thông báo cấu hình nhỏ hơn đã kiểm chứng. Chỉ công bố hiệu năng quan sát được trên máy đã kiểm thử.

Cloud phát triển với fixture tổng hợp trên CPU. CI dự kiến dùng Linux và Windows GitHub-hosted, không tự tải model. Inference trên GPU, offline và hiệu năng thuộc M7. Xem [threat model](security/THREAT_MODEL.md).

M1 đã triển khai adapter thư viện chuẩn theo [contract ComfyUI v0.47.0](COMFYUI_CONTRACT.md). Client chỉ dọn history theo ID. Staging và ảnh đầu ra do engine quản lý trong thư mục riêng. Giao tiếp engine thật và [checkpoint](MODEL_VERIFICATION.md) chưa được xác minh.
