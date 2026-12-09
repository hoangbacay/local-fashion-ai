# Cloud Release Candidate

Hồ sơ ứng viên Linux x86-64 dùng Diffusers 0.43.0 và PyTorch 2.15.0 CPU generic. Luồng Cloud dùng batch 1, SD 1.5 Base, CLIP PIL và Safety Checker CompVis. ComfyUI tiếp tục là phương án dự phòng. [Roadmap](ROADMAP.md) · [Hồ sơ PyTorch](M1B_PYTORCH_REMEDIATION.md)

Source `c44dd4e` đã được đóng băng và lắp lại trong một prefix mới từ các artifact đã xác minh. [Tái lập RC](M6_CLOUD_RC_RESTORE.md)

## Kiểm tra Cloud

| Hạng mục | Bằng chứng |
| --- | --- |
| Gói và runtime | 64 gói Conda Forge đã khóa, xác minh archive và ELF. 36 wheel tái sử dụng nằm trong thư mục riêng. PyTorch nạp OpenBLAS 0.3.34. Quy trình chạy dùng loader và libc Debian đã xác minh. |
| Artifact model | SD 1.5 Base và Safety Checker CompVis khớp size, SHA-256 và cấu trúc Safetensors. Config, tokenizer và scheduler khóa theo revision và hash. Checker nạp strict đủ 396 tham số. |
| Safety Checker | Kết quả sinh và ảnh ghép đều cần verdict hợp lệ, buộc với SHA-256 của chính ảnh đó. Lượt inference bị checker từ chối không xuất tệp. |
| Inference | Controller thực tế sửa áo khoác trên mannequin tổng hợp, ảnh PNG hợp lệ và mọi pixel ngoài mask giữ nguyên. Kiểm thử worker thật xác nhận hủy, timeout và cleanup. |
| Cách ly | Worker riêng có giới hạn địa chỉ 26 GiB, deadline hữu hạn, thư mục tạm riêng và môi trường chỉ chứa các biến đã liệt kê. Seccomp từ chối tạo socket và kết nối. Input nhạy cảm và ảnh cá nhân nằm ngoài fixture Cloud. |
| Regression | 72 unit và 12 imaging, 83 PASS và 1 SKIP dành riêng cho Windows. Ruff và smoke cấu hình đạt. |

[Lock, run evidence và digest](../security/pytorch-cpu-conda.candidate.json) · [Chính sách bảo mật](security/SECURITY_POLICY.md)

## Chạy từ prefix Cloud đã xác minh

Chuẩn bị các đường dẫn tuyệt đối đến prefix Conda, thư mục glibc Debian đã giải nén, wheel layer, thư mục cấu hình và Safety Checker, và tệp SD 1.5 đã xác minh. Mọi gói và tệp dữ liệu đều lấy theo pin và SHA-256 trong hồ sơ. Wheel layer dùng lock riêng và chỉ được cài offline, không thêm vào site-packages của Conda. Giữ các thư mục runtime và artifact trong vùng cục bộ do người chạy kiểm soát. [Lock và bằng chứng](../security/pytorch-cpu-conda.candidate.json)

```sh
run_cloud() {
  "$glibc/ld-linux-x86-64.so.2" --library-path "$glibc:$prefix/lib" \
    "$prefix/bin/python3.12" -I -S -B \
    -c 'import runpy, sys; sys.path[:0] = sys.argv[1:4]; sys.argv = sys.argv[4:]; runpy.run_path(sys.argv[0], run_name="__main__")' \
    "$PWD/src" "$prefix/lib/python3.12/site-packages" "$wheel_site" "$@"
}

run_cloud scripts/cloud/smoke_diffusers.py \
  --prefix "$prefix" --glibc "$glibc" --wheel-site "$wheel_site" \
  --artifacts "$artifacts" --model "$model"
```

`scripts/cloud/start_diffusers.py` nhận cùng các tham số và khởi động giao diện Tkinter hiện có với controller Cloud khi có display. Chuẩn bị fixture và kiểm thử Cloud qua smoke headless. [Smoke code](../scripts/cloud/smoke_diffusers.py)

## Giấy phép và giới hạn phát hành

Model và Safety Checker dùng CreativeML OpenRAIL-M. Manifest ghi nguồn, giấy phép và điều kiện sử dụng theo từng artifact. Windows CI có hồ sơ riêng ở M5. Nghiệm thu Windows 11 và GTX 1660 SUPER mục tiêu nằm ở M7. Đặc tả ghi MIT là giấy phép mã nguồn đề xuất và đang chờ xác nhận của chủ sở hữu. [Đặc tả](PROJECT_SPEC.md) · [Chuẩn bị Windows](INSTALL_WINDOWS.md) · [Giấy phép model](https://huggingface.co/spaces/CompVis/stable-diffusion-license/blob/main/license.txt)
