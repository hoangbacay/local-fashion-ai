# M7 · Hồ sơ chuẩn bị triển khai an toàn

**Chuẩn bị trên Cloud. Dừng tại LOCAL DEPLOYMENT APPROVAL GATE.** Source và engine Cloud ghim tại `c44dd4e`. Đã tái lập prefix từ artifact đã xác minh và kiểm tra trên fixture tổng hợp. Tập Windows đã có lock ứng viên và bằng chứng tĩnh, còn các blocker bảo mật ở bên dưới. [Khôi phục Cloud](M6_CLOUD_RC_RESTORE.md) · [Runbook triển khai và rollback](INSTALL_WINDOWS.md)

## Tương thích và Security Gate

| Hạng mục | Bằng chứng Windows theo đúng artifact |
| --- | --- |
| CPython và runtime | Giải closure PEP 508 cho CPython 3.14.11 x64 có GIL bằng METADATA của các wheel chọn. Bổ sung colorama theo marker Windows và dùng mpmath 1.3.0 theo ràng buộc của wheel SymPy. Diffusers 0.43.0, Transformers 5.25.0 và Safetensors có tag phù hợp. CLIP PIL, nạp strict Safety Checker và inference Windows chờ chạy thực tế. |
| PyTorch/CUDA | Wheel `torch-2.15.0+cu132-cp314-cp314-win_amd64.whl` khớp 2.115.653.661 byte và SHA-256 trên index chính thức. NVIDIA cuobjdump đọc section PE `.nv_fatb` của `torch_cuda.dll`, thấy **438 cubin sm_75**. Dùng bằng chứng này cho lựa chọn ứng viên GTX 1660 SUPER. Hỗ trợ CUDA và độ ổn định trên PC đích còn chờ kiểm thử. [Index PyTorch](https://download.pytorch.org/whl/cu132/torch/) |
| Driver và DLL | CUDA 13.x có mức bắt đầu minor compatibility là 580. Bảng CUDA 13.2 GA và ma trận cuDNN 9.26 cho CUDA 13.x đều ghi N/A ở cột driver Windows tương ứng. Ma trận cuDNN liệt kê CUDA 13.2 và Turing 7.5. Chốt driver Windows qua preflight và kiểm thử đường gọi. Đã kiểm kê 86 file PE và import tĩnh, gồm cuDNN 9.26.0.51, CUDA, CPython và VC/UCRT. Cần xác nhận DLL delay-load, DLL động và nguồn DLL thực tế, kể cả `nvcuda.dll`. [NVIDIA CUDA 13.2](https://docs.nvidia.com/cuda/archive/13.2.0/cuda-toolkit-release-notes/index.html#cuda-driver) · [Ma trận cuDNN](https://docs.nvidia.com/deeplearning/cudnn/backend/v9.26.0/reference/support-matrix.html) |
| PyTorch oneMKL | **FIXED theo bằng chứng tĩnh.** Hàm báo phiên bản trong đúng `torch_cpu.dll` tạo oneMKL `2026.2`, build `20260915`, vượt ngưỡng bản vá 2025.2 cho CVE-2025-31948. Còn cần đối chiếu đúng DLL lúc chạy trên Windows. [Intel advisory](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01366.html) |
| CPython tham chiếu | Thay profile 3.14.10 có OpenSSL 3.5.9 bằng **3.14.11** và OpenSSL **3.5.10** theo SPDX. Cùng ABI GIL x64, Tcl/Tk 9.0.5. Đã kiểm tra SHA-256, người ký Python, Fulcio và Rekor. Kiểm tra Authenticode và các DLL của interpreter đã cài ở preflight. [CPython](https://www.python.org/downloads/release/python-31411/) · [Người ký](https://www.python.org/download/sigstore/) · [OpenSSL advisories](https://openssl-library.org/news/vulnerabilities-3.5/) |
| Pillow Windows | **HOLD.** SBOM ghi FreeType 2.14.3 và `_imagingft.pyd` chứa dấu vết libpng 1.6.58. Cần chứng minh bản vá CVE-2026-50811 và CVE-2026-46675 trên đúng binary hoặc thay bằng build Windows đã audit. |
| Rust Windows | **HOLD.** SBOM trên cả năm wheel có `serde_json` 1.0.149 hoặc 1.0.151, khớp RUSTSEC-2026-0649, 0650 và 0659. Ứng viên HF Xet 1.8.2 chính thức vẫn chứa phiên bản 1.0.149. Manifest ghi các match phụ thuộc khác. Cần pin/bản vá và audit theo target Windows trước khi cài. [RustSec](https://rustsec.org/advisories/RUSTSEC-2026-0650.html) |

Danh mục có **49 wheel khớp size/SHA-256**. Tổng wheel nén khoảng **2,03 GiB** và payload wheel giải nén khoảng **3,11 GiB**. Model/config khoảng **5,11 GiB**. Giữ đồng thời archive wheel, payload và một bản model cần khoảng **10,25 GiB** trước CPython, cache và dư địa rollback. Dự trù **20 GiB trống** để thẩm định trên PC; số thực đo khi có prefix Windows đạt. Tập tải tham chiếu ghi nguồn, phiên bản, hash, size, giấy phép và advisory theo từng mục. [Manifest Windows](../security/windows-m7.candidate.json)

Hồ sơ khắc phục tiếp theo đã khóa source build để thay sáu wheel đang HOLD. Đồ thị Rust Windows được dự chiếu bằng Cargo. Kết quả build Windows và SBOM binary còn chờ môi trường được phê duyệt. [Source build và runner](M7_WINDOWS_SOURCE_BUILD.md)

## Ma trận benchmark ứng viên

| Profile | Cách kiểm chứng |
| --- | --- |
| Baseline | GTX 1660 SUPER, batch 1, 512 × 512, DDIM 8 steps, CFG 5, strength 0,55 và seed 31415 như RC. Tách số đo cold/warm. Ghi wall time từng giai đoạn, peak VRAM allocated/reserved, RAM tiến trình, nhiệt độ và mã lỗi đã lược thông tin riêng tư. |
| FP16 | Thử độc lập sau baseline. Đối chiếu output, ổn định số học, verdict và phần pixel ngoài mask. Dùng cấu hình được kiểm chứng ở cả UNet/VAE và checker. |
| Offload hoặc slicing | So từng cách, cùng fixture/seed. Kiểm tra phụ thuộc bổ sung theo lock trước khi bật CPU offload. Chỉ thử slicing khi backend attention cho phép. Giữ Safety Checker ở mọi profile. |
| Portrait | 512 × 768 batch 1 là cấu hình thử riêng sau baseline. Cloud controller đang ghim canvas 512 × 512. |
| OOM, timeout, fallback | Ghi OOM có kiểm soát, dọn toàn bộ worker, thử lại với cấu hình ít VRAM đã đạt hoặc để người dùng chủ động chọn profile CPU đã thẩm định. Kiểm tra egress, cancel và output fail-closed sau mỗi lần. |

Trước benchmark, đối chiếu `nvidia-smi` với driver và device thực. Trong process đã cô lập, xác nhận CUDA mở được context, `torch.cuda.get_device_capability()` trả `(7, 5)`, wheel là `2.15.0+cu132` và chạy một phép nhân tensor FP32/FP16. Ghi DLL đã nạp trước thử inference. Dùng cặp sample và seed cố định cho FP32/FP16, giữ checker FP32 khi cần kiểm tra độ ổn định verdict. CPU offload bằng API Diffusers cần Accelerate, hiện ngoài lock Windows. Giữ offload chưa bật cho đến khi dependency riêng đã xác minh. Ưu tiên PyTorch SDPA đang dùng, chỉ đo slicing nếu attention backend cho phép. Với OOM, dừng job, thu hồi process tree và tệp tạm rồi cho phép người dùng chọn profile đã đạt. [CUDA runtime](https://docs.pytorch.org/docs/main/cuda.html) · [Diffusers memory](https://huggingface.co/docs/diffusers/optimization/memory)

Sau khi chủ sở hữu duyệt benchmark trên PC, chạy tuần tự Casual, Office, Evening và Sport trên mannequin tổng hợp, giữ fixture, mask và seed cố định. Chờ worker dọn xong giữa hai job. Với mỗi preset, ghi verdict của ảnh sinh và ảnh ghép, số pixel đổi ngoài mask và kết quả trong giới hạn thời gian của worker. Chỉ chuyển sang profile tiếp theo sau khi baseline đạt các kiểm tra này. [Cổng triển khai](INSTALL_WINDOWS.md)

## Chất lượng MVP trên prefix Cloud tái lập

Trên Cloud RC v2, chạy tuần tự với cùng mannequin tổng hợp, mask và seed 31415. Casual, Office và Evening qua lượt đầu trong 148,86 giây, 137,75 giây và 228,77 giây. Sport dừng ở giới hạn worker 240 giây khi có tác vụ nền. Chạy riêng Sport đạt trong 240,97 giây tính cả kiểm tra ảnh ghép. Cả bốn kết quả đạt có 0 pixel thay đổi ngoài mask, và digest Casual khớp bản RC. Các số đo là wall time trên máy Cloud này. [Chương trình benchmark](../scripts/cloud/quality_m7.py)

Thử riêng Sport Green với guidance 7, giữ seed, mask, DDIM và strength như baseline. Hai verdict đạt và 0 pixel thay đổi ngoài mask. Chỉ số chênh lệch xanh `ΔG − (ΔR + ΔB)/2` đổi từ −1,268 sang −1,240 trên thang 255. So ảnh cùng kích thước chưa thấy màu xanh hay kiểu áo rõ hơn. Giữ guidance 5 cho cấu hình đã nghiệm thu.

Thử riêng strength 0,80 với guidance 5. Hai verdict đạt, 0 pixel ngoài mask thay đổi và thời gian gồm checker là 258,06 giây. Chỉ số xanh đạt −0,958, vẫn dưới 0. Ảnh sáng hơn nhẹ trong mask và vẫn thiếu màu xanh mong muốn. Giữ strength 0,55 cho cấu hình đã nghiệm thu. Cả hai thử nghiệm dùng bản sao source trong staging và cùng model đã xác minh.

Chạy thực tế bốn preset hiện có bằng mannequin vẽ tổng hợp và mask áo, seed 31415. Cả bốn tạo PNG hợp lệ và qua verdict ảnh sinh cùng ảnh ghép. Mỗi ảnh có 19.990 pixel thay đổi trong mask và **0 pixel thay đổi ngoài mask**. Ca casual tái tạo đúng SHA-256 của RC. Không thấy biến dạng silhouette ở fixture vẽ. Chênh lệch trung bình từng kênh trong mask khoảng 1,52–4,12 trên thang 255. Đánh giá trực quan thấy màu và kiểu trang phục giữa các preset chưa phân biệt rõ; fixture này xác minh bảo toàn ảnh và regression, chưa đủ cho nghiệm thu chất lượng trang phục. Preset đồ bơi vẫn vô hiệu hóa theo phạm vi hiện hành. [Chương trình kiểm thử](../scripts/cloud/quality_m7.py)

Ca nghiệm thu sau phê duyệt dùng thêm nhiều góc chụp mannequin hoặc nhân vật trưởng thành hư cấu, mask khác nhau và nhiều seed. Chấm màu/kiểu theo yêu cầu, lỗi hình thể và texture trong mask, mặt/tóc/tư thế ngoài mask, safety, PNG no-clobber và lặp lại trên cùng cấu hình. Chỉ thử đồ bơi khi cơ chế giới hạn preset đã đủ điều kiện riêng. Fixture Cloud và báo cáo GPU phải tiếp tục tách biệt.

## Phạm vi đã kiểm tra và phê duyệt còn lại

Job Object probe và cấu hình Windows Sandbox đã chuẩn bị; trên Linux chỉ kiểm tra cú pháp, cấu trúc và guard nền tảng. Chưa chạy Job Object, thử egress Windows, cài Windows, kiểm chứng DLL đã nạp hoặc đo GPU thực. Cần giải quyết các hold ở bảng trên trước thử runtime và xin quyền riêng cho preflight PC, chuyển artifact/cài offline và chạy benchmark GPU trong boundary Windows đã duyệt. Giữ bản nháp giấy phép chờ xác nhận năm, chủ sở hữu và lựa chọn giấy phép mã nguồn. [Kế hoạch triển khai](INSTALL_WINDOWS.md) · [MIT dự thảo](licenses/LICENSE-MIT.draft.txt) · [Thông báo bên thứ ba](licenses/THIRD_PARTY_NOTICES.draft.md)
