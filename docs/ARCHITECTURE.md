# Kiến trúc MVP

```text
Tkinter/ttk UI → Input Validation → Safety Validation → Fashion Controller
          → Job Manager → Diffusers Worker → Inference → Safety Checker
          → Post-processing → Safety Checker → Output Validation → Local Export
```

| Lớp | Trách nhiệm |
| --- | --- |
| UI | Dark mode, tiếng Việt mặc định, tiếng Anh thứ hai. Upload, mask, preset, tham số, trạng thái thật và so sánh kết quả. |
| Validation và safety | Kiểm tra dữ liệu đầu vào và chính sách trước khi tạo job. Từ chối yêu cầu không hợp lệ. |
| Controller và job manager | Chuyển cấu hình đã xác thực thành job, giới hạn concurrency, lưu trạng thái và thời hạn, dọn tài nguyên trên đường thành công/lỗi. |
| Engine adapter | Diffusers chạy trong worker offline cho profile Cloud CPU đã nghiệm thu. Adapter giữ interface health, model, submit, monitor, output, cleanup và cancel. ComfyUI dự phòng dùng cùng contract. Test doubles chỉ ở test. |
| Imaging | Xác thực format giải mã và kích thước, giới hạn byte/pixel, áp EXIF orientation, chuẩn hóa mode, duy trì aspect ratio, biến đổi ảnh và mask đồng bộ, composite và bỏ metadata khi xuất. |
| Export | Tạo tên file do ứng dụng quản lý, kiểm tra phạm vi thư mục đích, dùng ghi an toàn và giữ nguyên ảnh nguồn. |

Worker Diffusers kiểm tra model/config theo hash, giữ Safety Checker với ảnh sinh và composite, cô lập mạng và dọn job theo deadline. Windows cần thiết kế Job Object và boundary mạng riêng đã kiểm chứng. Endpoint cố định `http://127.0.0.1:8188` thuộc adapter dự phòng ComfyUI. Workflow, native nodes, schema và đường dẫn output của adapter dự phòng áp dụng theo hồ sơ riêng. [Windows M7](INSTALL_WINDOWS.md) · [ComfyUI dự phòng](COMFYUI_CONTRACT.md)

Giới hạn ảnh, workflow, số job và thời gian giữ tệp sẽ được chốt và kiểm thử ở milestone tương ứng. Đặt batch 1 cho profile 6 GB. Khi engine báo OOM, giải phóng tài nguyên do ứng dụng sở hữu và thông báo cấu hình nhỏ hơn đã kiểm chứng. Chỉ công bố hiệu năng quan sát được trên máy đã kiểm thử.

Cloud phát triển với fixture tổng hợp trên CPU. CI dự kiến dùng Linux và Windows GitHub-hosted, không tự tải model. Inference trên GPU, offline và hiệu năng thuộc M7. Xem [threat model](security/THREAT_MODEL.md).

M1A giữ adapter ComfyUI v0.47.0 theo contract lịch sử. M1B đã xác minh checkpoint Safetensors và chạy qua controller với Diffusers Cloud CPU. [Cloud RC](M6_CLOUD_RC.md) · [Model](MODEL_VERIFICATION.md)
