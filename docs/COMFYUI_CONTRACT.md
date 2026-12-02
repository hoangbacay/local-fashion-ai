# Hợp đồng ComfyUI M1A và cổng M1B

**M1A · Transport và protocol HTTP với fixture tổng hợp**

**M1B · Workflow DRAFT · Engine thật, model và GPU NOT VERIFIED**

M1A khóa hợp đồng tại **ComfyUI v0.47.0**, commit `4ff9e8438fef74e5953a852e9ce22b738f0c837a`. Trang release chính thức của Comfy-Org ghi ngày 2026-12-02 UTC. Cây mã nguồn tại tag xác nhận commit đầy đủ. Bản này cung cấp API theo dõi và hủy theo ID. Phạm vi xác minh gồm metadata và mã nguồn văn bản. Artifact runtime, tính toàn vẹn gói và việc khởi động **NOT VERIFIED**. [Release](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.47.0) · [Manifest](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/pyproject.toml)

## M1A · REST API local

M1A kiểm tra transport, schema và xử lý phản hồi. Khi ứng dụng gọi submit, adapter mặc định báo lỗi trước khi upload hoặc gửi `POST /prompt` vì chưa có workflow đã xác minh. Luồng thành công dùng fixture chỉ có trong kiểm thử. Workflow draft không nằm trong luồng chạy production.

Base URL mặc định `http://127.0.0.1:8188`. Chỉ gửi HTTP trực tiếp đến địa chỉ loopback do ứng dụng cấu hình. Giới hạn thời gian và kích thước body. Từ chối redirect. Ghi lỗi đã lược bỏ dữ liệu thay vì ghi body, prompt, ảnh, đường dẫn máy hoặc tham số runtime.

Socket timeout mặc định 10 giây cho từng thao tác I/O, chưa có deadline tổng cho toàn job. Giới hạn JSON 1 MiB, PNG 16 MiB. Kiểm tra header và kích thước PNG tại adapter. Giải mã hoàn chỉnh và kiểm tra dữ liệu ảnh thuộc lớp imaging. Chạy engine riêng đã thẩm định vì loopback và chuỗi phiên bản chưa xác thực được tiến trình đích.

| Tác vụ | Contract tại commit đã khóa |
| --- | --- |
| Health | `GET /system_stats` trả JSON chứa `system.comfyui_version`. Giá trị version dùng kiểm tra hợp đồng. Route còn trả `argv` và thông tin thiết bị, giữ dữ liệu này trong engine. |
| Model | `GET /models/checkpoints` trả mảng tên checkpoint. Tên xuất hiện xác nhận engine liệt kê tệp. SHA-256, nguồn, giấy phép và khả năng load model cần xác minh riêng. |
| Upload | `POST /upload/image` nhận multipart gồm `image`, `type=temp` và thư mục con do app cấp khi cần. Adapter bỏ tùy chọn overwrite. Phản hồi chứa `name`, `subfolder`, `type`. Xác minh tên, thư mục và loại trước khi dùng làm tham chiếu. |
| Submit trong fixture | `POST /prompt` nhận `prompt` là graph theo ID node. Có thể cung cấp `prompt_id` UUID chuẩn dạng chữ thường. Khi nhận job, JSON có `prompt_id`, `number`, `node_errors`. Khi từ chối graph, HTTP 400 có `error` và `node_errors`. Hết hạn giữa chừng để lại khả năng job đã được nhận. ID do client cấp dùng truy vấn lại. Không tự động gửi lặp yêu cầu. |
| Status | `GET /api/jobs/{id}` trả `id`, `status` thuộc `pending`, `in_progress`, `completed`, `failed`, `cancelled`. Trả 404 nếu job vắng mặt. Job đã vào history có thể kèm `outputs`, `execution_status` và graph đầy đủ. |
| Output | Với trạng thái `completed`, đọc đúng node `SaveImage` từ `outputs[node_id].images`. Mỗi ảnh có `filename`, `subfolder`, `type=output`. Chấp nhận ảnh thuộc prefix ứng dụng cấp và truy xuất bằng `GET /view?filename=…&subfolder=…&type=output`. Kiểm tra prefix, loại, tên file, định dạng và giới hạn kích thước. |
| Cancel | `POST /api/jobs/{id}/cancel` trả `{"cancelled": true}` khi engine đã gửi tín hiệu ngắt job đang chạy hoặc đã gỡ job đang chờ. `false` nếu thao tác không được thực hiện, như job đã kết thúc hoặc không còn tồn tại. Với job đang chạy, chỉ xác nhận đã dừng sau khi trạng thái cuối cho thấy `cancelled`. Job đang chờ có thể biến mất khỏi API mà không sinh history sau khi hủy. |
| Cleanup | `POST /history` với `{"delete":[id]}` xóa mục history theo ID sau khi job kết thúc. Tệp staging và output vẫn thuộc engine. Adapter không gọi API Assets, hủy toàn cục hoặc xóa toàn bộ queue/history. |

`POST /upload/mask` upstream nhận `original_ref` và chép kênh alpha của mask lên bản RGBA từ ảnh tham chiếu. Fixture M1A mô phỏng hai lần `/upload/image` với ảnh và mask PNG riêng. [Định nghĩa route](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/server.py) · [Trạng thái job](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy_execution/jobs.py)

## M1B · So sánh workflow draft

| Ứng viên | Phương án native trên source đã khóa | Giới hạn |
| --- | --- | --- |
| Checkpoint SD 1.5 inpainting | `InpaintModelConditioning` tạo conditioning chứa mask và latent của ảnh đã che vùng, cùng latent nguồn cho `KSampler`. ComfyUI bật ghép điều kiện inpainting theo cấu hình UNet của model. | Cần checkpoint được thiết kế và xác minh cho kiến trúc inpainting. [Conditioning và native nodes](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) · [Cấu hình model](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/supported_models_base.py) |
| Checkpoint SD 1.5 base | Khảo sát masked img2img bằng `VAEEncode` với `SetLatentNoiseMask`, hoặc `VAEEncodeForInpaint` để mã hóa vùng đã che và tạo mask latent. `KSampler` nhận latent có `noise_mask`. | ComfyUI Examples minh họa khả năng chỉnh mask trên model không chuyên inpainting bằng AnythingV3. Chỉ đối chiếu phần văn bản chính thức. Khả năng, chất lượng và thông số cho ứng viên SD 1.5 base riêng vẫn **NOT VERIFIED**. [ComfyUI Examples](https://github.com/comfyanonymous/ComfyUI_examples/blob/f9431bb000ce792094ff345446e22cac1ea6cef3/inpaint/README.md) · [Native nodes](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) |

Hai draft có thể chia sẻ `CheckpointLoaderSimple`, `LoadImage`, `LoadImageMask`, hai `CLIPTextEncode`, `VAEDecode` và `SaveImage`. Với PNG staging riêng và `LoadImageMask(channel=red)`, mask trắng (255) chỉ vùng chỉnh sửa, đen (0) chỉ vùng giữ lại. Tham chiếu staging dùng hậu tố nội bộ ` [temp]`. Đầu ra dự kiến mang prefix do adapter cấp `lfa/<uuid>/result`. Khi chạy engine thật, **bắt buộc bật `--disable-metadata`** để bỏ prompt và metadata workflow khỏi PNG. [Native nodes](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) · [Quy ước đường dẫn](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/folder_paths.py)

Metadata ứng viên base do chủ sở hữu cung cấp được ghi nguồn riêng trong hồ sơ model. Nguồn gốc, SHA-256 của file thật, giấy phép và khả năng nạp bằng ComfyUI vẫn cần xác minh. [Hồ sơ model](MODEL_VERIFICATION.md)

## Điều kiện mở cổng engine thật

1. Đối chiếu metadata do chủ sở hữu cung cấp với nguồn phát hành. Xác nhận revision bất biến, định dạng safetensors, kiến trúc và tensor, SHA-256, giấy phép và nguồn gốc của checkpoint trước khi chọn workflow. Ưu tiên checkpoint chuyên inpainting. Model base đang là ứng viên dự phòng để nghiên cứu. Việc chọn model base để chạy hoặc đặt làm mặc định cần chủ sở hữu duyệt riêng. [Hồ sơ model](MODEL_VERIFICATION.md)
2. Duyệt tải và duyệt thực thi riêng cho gói engine, dependencies và checkpoint. Xác minh artifact theo hồ sơ đã chốt. Chạy engine riêng với cấu hình loopback, offline và thư mục staging/output đã duyệt. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)
3. Sau khi được cấp quyền chạy, xác nhận workflow cố định bằng smoke test trên ảnh tổng hợp có mask kiểm soát. Đo hành vi ngoài mask, màu, kích thước, fail/timeout/cancel, dọn tệp, trạng thái offline và VRAM trên môi trường mục tiêu. Chỉ mở submit production sau khi workflow phù hợp có bằng chứng và được duyệt. Tới lúc đó M1B vẫn **DRAFT**, inference và tương thích GTX 1660 SUPER **NOT VERIFIED**.

## Bảo mật, giữ dữ liệu và giấy phép

- Khi được phê duyệt chạy engine, chỉ dùng bind `127.0.0.1`, `--offline`, `--disable-all-custom-nodes`, `--disable-assets`, `--disable-metadata` và các thư mục công việc riêng. Không bật CORS mở, agent, custom/partner nodes, chia sẻ hoặc truy cập public. `--offline` đặt CSP hạn chế cho frontend và tắt partner nodes. Xác minh egress thực tế riêng trước khi công bố chạy offline. [CLI flags](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/cli_args.py)
- Engine vẫn ghi staging và PNG ra đĩa. Xóa history qua REST chỉ dọn bản ghi job. Quản lý thời hạn giữ, giới hạn dung lượng và dọn tệp trên instance riêng sau khi job đã dừng, tránh ảnh hưởng job hoặc dữ liệu bên ngoài. ComfyUI thêm thư mục `temp` dưới đường dẫn `--temp-directory` và dọn vùng tạm khi khởi động trong chế độ Assets tắt. Cơ chế đó không dọn PNG từ `SaveImage` trong thư mục output. Trạng thái dọn tệp và lưu giữ khi chạy thật **NOT VERIFIED**. [Khởi động engine](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/main.py)
- Đã đọc lại bốn advisory do publisher công bố, CVE-2026-56670 đến CVE-2026-56673. Chúng ghi phạm vi `<0.28.0` với bản vá `0.28.0`. Pin M1 nằm ngoài bốn dải này. Audit dependency bắc cầu, chữ ký và SHA-256 của gói runtime vẫn chưa hoàn tất. [Advisory upstream](https://github.com/Comfy-Org/ComfyUI/security/advisories)
- Repository ComfyUI công bố GNU GPL v3. M1 tích hợp tiến trình engine riêng qua REST. Rà soát giấy phép model, dependencies và nghĩa vụ nếu đóng gói/phân phối engine ở mốc phát hành. [LICENSE upstream](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/LICENSE)

## Nhóm artifact dự kiến cho smoke test CPU

Chốt nhóm sau khi chọn checkpoint đủ provenance và giấy phép. Cài riêng trên cloud với CPython 3.12 x64 có sẵn, build CPU, native nodes và egress bị chặn. Kiểm tra khởi động, API/job, graph và dữ liệu tổng hợp trước khi lập nhóm Windows GPU riêng.

| Thành phần | Phạm vi cần chốt trước duyệt tải |
| --- | --- |
| Source ComfyUI | Một artifact source chính thức tại revision đã khóa. Cần URL chính xác, bằng chứng toàn vẹn theo revision, bytes và hồ sơ giấy phép. [Release](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.47.0) |
| Wheels CPU | Metadata cp312 manylinux x86_64 cho `torch==2.14.1+cpu` và `torchvision==0.29.1+cpu` phù hợp về ràng buộc PyTorch. Đây là ứng viên để khóa, còn thiếu lock đầy đủ, rà soát advisory bắc cầu và bằng chứng chạy. PyTorch 2.9.1 trong ghi chú ABI cũ nằm trong phạm vi các advisory đã công bố. [Index torch CPU](https://download.pytorch.org/whl/cpu/torch/) · [Index torchvision CPU](https://download.pytorch.org/whl/cpu/torchvision/) · [CVE-2026-24747](https://github.com/advisories/GHSA-63cw-57p8-fm3p) · [CVE-2025-3000](https://github.com/advisories/GHSA-rrmf-rvhw-rf47) |
| Dependency runtime | Source khóa khai báo 28 dependency trực tiếp trước mục tùy chọn. Cần khóa closure thực tế trên CPU, kể cả frontend, templates, embedded docs, aimdo và kitchen. ComfyUI import aimdo khi startup và gói templates khai báo chín wheel thành phần bắt buộc. Rà soát lý do, giấy phép và advisory theo từng wheel. Loại torchaudio, accelerator wheel và các extra khỏi nhóm CPU khi closure cho phép. [Requirements đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/requirements.txt) · [Templates metadata](https://pypi.org/pypi/comfyui-workflow-templates/0.11.123/json) |
| Weights | Một checkpoint safetensors đã được duyệt cho graph đã chốt. Xác minh header, tensor shapes và hash thật trước khi load. [Cổng model](MODEL_VERIFICATION.md) |

Wheel CPU đã tra metadata, chưa tải. Kích thước lấy từ HTTP HEAD và SHA-256 kỳ vọng lấy từ index PyTorch.

| Ứng viên CPython 3.12 Linux x86_64 | Byte | SHA-256 kỳ vọng |
| --- | ---: | --- |
| [torch 2.14.1+cpu](https://download-r2.pytorch.org/whl/cpu/torch-2.14.1%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl) | 196253677 | `5a6363570c753812540a05eb82380e329469cbe668643e88111414c12627711f` |
| [torchvision 0.29.1+cpu](https://download-r2.pytorch.org/whl/cpu/torchvision-0.29.1%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl) | 1708098 | `ef220d4b21878c58947851beb7337382897159105f012f0c9c07bf7e84174d7e` |

Nhóm này chưa đủ điều kiện xin duyệt tải. Từng tệp cần có URL, size, SHA-256, publisher, giấy phép và phạm vi advisory. Mỗi lượt tải và lần cài/chạy có phê duyệt riêng.

## Windows, CUDA và 6 GB VRAM

Tài liệu upstream ghi hỗ trợ Python 3.12–3.14 cho cài thủ công và mô tả bản portable NVIDIA dùng Python 3.13 với PyTorch CUDA 13.0. Thông tin đó chỉ giúp chọn ứng viên. Windows 11, driver, CUDA runtime, wheel hỗ trợ đúng kiến trúc GTX 1660 SUPER và model cần xác minh như một tổ hợp. Không chọn bản portable, nâng driver hoặc cài CUDA Toolkit trong M1. [Tài liệu cài đặt](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/docs/installation.md) · [Ma trận Python](PYTHON_COMPATIBILITY.md)

PyTorch công bố wheel Windows x64 CPython 3.13 `cu130` cho torch 2.14.1 và torchvision 0.29.1. Ma trận phát hành mô tả Turing SM 7.5 trong nhóm build CUDA 13.0.2 cho PyTorch 2.12–2.13 trên Linux x86 và Windows. Với 2.14.1 vẫn cần xác nhận `sm_75` từ `torch.cuda.get_arch_list()` trên wheel thực, khả năng tương thích driver, ABI, CUDA/cuDNN và dung lượng VRAM khi chạy. [Ma trận PyTorch tại v2.14.1](https://github.com/pytorch/pytorch/blob/v2.14.1/RELEASE.md#pytorch-cuda-support-matrix) · [Index torch cu130](https://download.pytorch.org/whl/cu130/torch/) · [Index torchvision cu130](https://download.pytorch.org/whl/cu130/torchvision/)

Mốc đề xuất là ảnh và mask đồng kích thước **512 × 512**, batch **1**, 20 steps, CFG 7, `euler` và `normal`. Thử mức thấp hơn khi OOM theo profile đã xác minh. `--lowvram` không có tác dụng khi dynamic VRAM bật tại revision này. Chỉ chọn chế độ sau thử nghiệm có phép. GPU inference, chất lượng mask, thời gian xử lý và VRAM đỉnh trên GTX 1660 SUPER 6 GB đều **NOT VERIFIED**. [Sampler upstream](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/samplers.py) · [VRAM flags](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/cli_args.py)
