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
- Đã đọc lại bốn advisory do publisher công bố, CVE-2026-56670 đến CVE-2026-56673. Chúng ghi phạm vi `<0.28.0` với bản vá `0.28.0`. Pin M1 nằm ngoài bốn dải này. Phạm vi đã rà soát cho các wheel CPU được ghi ở mục bên dưới. Chữ ký, byte gói runtime và thành phần native vẫn chưa xác minh. [Advisory upstream](https://github.com/Comfy-Org/ComfyUI/security/advisories)
- Repository ComfyUI công bố GNU GPL v3. M1 tích hợp tiến trình engine riêng qua REST. Rà soát giấy phép model, dependencies và nghĩa vụ nếu đóng gói/phân phối engine ở mốc phát hành. [LICENSE upstream](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/LICENSE)

## Nhóm artifact dự kiến cho smoke test CPU

Mục tiêu là CPython 3.12.14 x64 trên Linux glibc 2.41. Danh mục ứng viên giải đủ marker, ràng buộc phiên bản và wheel tag trên 28 dependency bắt buộc của source pin. Kiểm tra khởi động và health CPU có thể lập phạm vi duyệt riêng. Kiểm thử graph và inference vẫn cần checkpoint được duyệt. [Danh mục wheel và quan hệ dependency](../security/comfyui-cpu-candidate-metadata.json)

| Thành phần | Phạm vi cần chốt trước duyệt tải |
| --- | --- |
| Source ComfyUI | GitHub API xác nhận tag trỏ trực tiếp tới commit đã khóa và Git tree `f38afe1afbc9153f6aa6359973c9945b8adee412`. Trường chữ ký báo `verified=false`, lý do `unsigned`. Codeload trả HTTP 200 cho URL tar.gz theo commit. HEAD không công bố kích thước byte hoặc SHA-256 của archive. ETag phục vụ HTTP cache. Bằng chứng toàn vẹn của archive còn thiếu. Giấy phép source GPL v3. [Git tag metadata](https://api.github.com/repos/Comfy-Org/ComfyUI/git/ref/tags/v0.47.0) · [Commit metadata](https://api.github.com/repos/Comfy-Org/ComfyUI/git/commits/4ff9e8438fef74e5953a852e9ce22b738f0c837a) · [Release assets](https://github.com/Comfy-Org/ComfyUI/releases/expanded_assets/v0.47.0) |
| Wheels CPU | `torch==2.14.1+cpu` và `torchvision==0.29.1+cpu` khớp metadata ABI và quan hệ dependency. Cả hai đã đối chiếu SHA-256 tệp `.metadata` từ index. PyTorch 2.9.1 nằm trong phạm vi các advisory đã công bố. [Index torch CPU](https://download.pytorch.org/whl/cpu/torch/) · [Index torchvision CPU](https://download.pytorch.org/whl/cpu/torchvision/) · [CVE-2026-24747](https://github.com/advisories/GHSA-63cw-57p8-fm3p) · [CVE-2025-3000](https://github.com/advisories/GHSA-rrmf-rvhw-rf47) |
| Dependency runtime | 80 wheel ứng viên, 995.082.946 byte, gồm Pillow 13.0.0 đã thẩm định M2. Chín wheel thành phần bắt buộc của templates chiếm 592.455.840 byte. Lựa chọn CPU dùng wheel `py3-none-any` của aimdo và kitchen. Source vẫn import aimdo lúc khởi động, còn `--cpu` tắt dynamic VRAM theo mặc định. Khả năng khởi động với hai wheel này cần kiểm thử. Không chọn torchaudio, CUDA/NVIDIA wheels hoặc extra. [Requirements đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/requirements.txt) · [Templates metadata](https://pypi.org/pypi/comfyui-workflow-templates/0.11.123/json) |
| Weights | Một checkpoint safetensors đã được duyệt cho graph đã chốt. Xác minh header, tensor shapes và hash thật trước khi load. [Cổng model](MODEL_VERIFICATION.md) |

Wheel CPU đã tra metadata, chưa tải. Kích thước lấy từ HTTP HEAD và SHA-256 kỳ vọng lấy từ index PyTorch.

| Ứng viên CPython 3.12 Linux x86_64 | Byte | SHA-256 kỳ vọng |
| --- | ---: | --- |
| [torch 2.14.1+cpu](https://download-r2.pytorch.org/whl/cpu/torch-2.14.1%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl) | 196253677 | `5a6363570c753812540a05eb82380e329469cbe668643e88111414c12627711f` |
| [torchvision 0.29.1+cpu](https://download-r2.pytorch.org/whl/cpu/torchvision-0.29.1%2Bcpu-cp312-cp312-manylinux_2_28_x86_64.whl) | 1708098 | `ef220d4b21878c58947851beb7337382897159105f012f0c9c07bf7e84174d7e` |

Kết quả metadata ngày 2026-12-02:

- URL, kích thước và SHA-256 kỳ vọng khớp cho toàn bộ 80 wheel. Nội dung `.metadata` khớp digest PEP 658 và xác nhận quan hệ dependency hiệu lực theo CPython 3.12 Linux x64. Có 40 bản ghi provenance PEP 740 khớp tên và hash công bố. Xác minh mật mã provenance và byte wheel mới **NOT RUN**.
- Đã đối chiếu 344 advisory duy nhất theo tên package và dải phiên bản. Có 57 tên được tra cứu mới và 23 pin giữ nguyên từ đợt rà soát trước. Không thấy dải package được công bố bao gồm một pin đã chọn. `transformers==5.25.0` tránh các dải từng bao gồm 4.x. Pin này thêm `kernels` và Hugging Face Hub/hf-xet vào closure nên cần kiểm chứng egress thật. [CVE-2026-4372](https://github.com/advisories/GHSA-29pf-2h5f-8g72) · [CVE-2026-80047](https://github.com/advisories/GHSA-x9r9-c232-4q39)
- Danh mục ghi license theo metadata wheel hoặc LICENSE tại tag nguồn. Giấy phép và advisory của binary kèm theo, JavaScript và media templates còn cần kiểm tra. Dung lượng hiện tại là tổng wheel nén. Cần dự trù riêng vùng giải nén, archive và dữ liệu smoke test.

### Phạm vi cố định cho 79 wheel mới

Đã đối chiếu lại từng mục trong manifest với bằng chứng registry và PEP 658 đã lưu. Đồ thị có đúng 28 dependency trực tiếp và 52 dependency bắc cầu. Cả 80 pin đều đi tới được từ một yêu cầu bắt buộc trong source pin. Wheel, URL, phiên bản, kích thước, digest, trường nguồn, hồ sơ license và danh sách advisory khớp với lần rà soát metadata. Bằng chứng publisher hiện gồm 40 khai báo provenance PEP 740 và liên kết dự án cho các mục còn lại. Việc xác minh chữ ký mật mã và byte của 79 wheel mới vẫn chờ phê duyệt. [Danh mục và phân loại từng mục](../security/comfyui-cpu-candidate-metadata.json)

| Nhóm tải | Wheel mới | Byte |
| --- | ---: | ---: |
| PyTorch CPU core, gồm torch và torchvision | 2 | 197.961.775 |
| Direct bắt buộc khác, ngoài Pillow tái sử dụng | 22 | 114.734.110 |
| Frontend, embedded docs, templates và assets | 12 | 649.247.404 |
| Bắc cầu runtime còn lại | 43 | 25.995.115 |
| **Tổng** | **79** | **987.938.404** |

- Trong tổng trên có 23 wheel gắn tag nền tảng, chiếm 309.156.644 byte. Tag ABI xác nhận khả năng chọn wheel trên CPython 3.12 Linux x64. Thư viện native đóng gói và tương thích khi nạp vẫn cần kiểm tra tĩnh và chạy smoke sau duyệt.
- Pydantic được ghi ở phần tùy chọn upstream nhưng được Typer kéo vào closure qua Transformers. Các mục tùy chọn `kornia`, `spandrel`, `pydantic-settings`, `PyOpenGL` và `comfy-angle` đã loại khỏi nhóm. `setuptools` là yêu cầu runtime của torch ở pin này. Nhóm không chứa dependency chỉ dùng cho phát triển, torchaudio, CUDA wheel hoặc extra. [Requirements upstream](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/requirements.txt)
- Bundle frontend mặc định và chín wheel con của templates nằm trong yêu cầu của source và package pin. Giữ nhóm này để thẩm định runtime upstream nguyên trạng. Gate smoke sẽ báo thiếu dependency nếu đường khởi động cần thành phần ngoài phạm vi đã duyệt. [Frontend mặc định](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/app/frontend_management.py) · [Template metadata](https://pypi.org/pypi/comfyui-workflow-templates/0.11.123/json)

**Nhóm trình duyệt cho kiểm tra tĩnh CPU.** Một lượt lấy Git source từ `https://github.com/Comfy-Org/ComfyUI.git` tại commit và tree đã ghi, cộng 79 wheel mới theo danh mục. Hash nhận diện danh mục wheel là `3a3beffd53966f072a2cda4acf254bbe6d02f3c52b30a31f2ae47ab9bdc2dd3b`. Hash này được tính trên danh sách trường định danh artifact theo quy ước trong manifest. Wheel Pillow Linux 13.0.0 đã có ở staging, đối chiếu lại ngày 2026-12-04 khớp 7.144.542 byte và SHA-256 từ M2. Phê duyệt nhóm cần chấp nhận rủi ro source chưa ký và thống nhất phương thức kiểm tra Git thay cho tarball upstream thiếu digest.

1. Lấy Git source trước vào staging riêng, không fetch submodule. Kiểm tra commit SHA, tree SHA và chạy `git fsck --strict` trước khi tạo archive local. Ghi kích thước và SHA-256 của archive cùng cách tạo. Git objects và hash archive tự tính chưa xác thực chữ ký nhà phát hành.
2. Khi xác minh source đạt, mới lấy 79 wheel theo URL, size và SHA-256 trong manifest. Kiểm tra tĩnh archive, package và dữ liệu kèm theo. Dừng nhóm khi có sai lệch. Môi trường CPU chưa được phép cài hoặc chạy ở bước này.

Duyệt tải từng wheel và duyệt cài/chạy là các bước riêng sau khi chốt hồ sơ, kích thước staging, hash, nội dung và provenance theo chính sách dự án. Chuẩn bị cài offline theo nhóm đã duyệt. Giữ frontend mặc định để dùng package local, chạy native nodes, bind loopback với `--cpu` và kiểm chứng egress. Cổng checkpoint và inference thực vẫn **BLOCKED**. [Hồ sơ model](MODEL_VERIFICATION.md)

### Tài nguyên CPU cloud quan sát ngày 2026-12-04

Cgroup v2 báo CPU quota `400000/100000`, tương đương 4 CPU hiệu dụng, với affinity 5 CPU logic. RAM hard limit là 32 GiB và host không có swap. Workspace và `/tmp` chia sẻ cùng overlay còn khoảng 59,64 GiB ở thời điểm kiểm tra. Shell không đặt trần cho CPU time và virtual memory. Giới hạn wall time của dịch vụ và chi phí thực thi từng job chưa xác minh. Không thấy device GPU trong môi trường hiện tại.

Dung lượng còn đủ cho tổng wheel nén đã nêu. Smoke khởi động và health CPU có thể xem xét sau khi artifact và cổng cài/chạy được duyệt. RAM đỉnh, lượng đĩa sau giải nén và thời gian inference chưa đo. Với quota 4 CPU và chưa có checkpoint được duyệt, **suy luận thật vẫn NOT VERIFIED**. Dữ liệu này không được dùng để bảo đảm tốc độ 512 × 512 hoặc nghiệm thu GPU.

## Windows, CUDA và 6 GB VRAM

Tài liệu upstream ghi hỗ trợ Python 3.12–3.14 cho cài thủ công và mô tả bản portable NVIDIA dùng Python 3.13 với PyTorch CUDA 13.0. Thông tin đó chỉ giúp chọn ứng viên. Windows 11, driver, CUDA runtime, wheel hỗ trợ đúng kiến trúc GTX 1660 SUPER và model cần xác minh như một tổ hợp. Không chọn bản portable, nâng driver hoặc cài CUDA Toolkit trong M1. [Tài liệu cài đặt](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/docs/installation.md) · [Ma trận Python](PYTHON_COMPATIBILITY.md)

PyTorch công bố wheel Windows x64 CPython 3.13 `cu130` cho torch 2.14.1 và torchvision 0.29.1. Ma trận phát hành mô tả Turing SM 7.5 trong nhóm build CUDA 13.0.2 cho PyTorch 2.12–2.13 trên Linux x86 và Windows. Với 2.14.1 vẫn cần xác nhận `sm_75` từ `torch.cuda.get_arch_list()` trên wheel thực, khả năng tương thích driver, ABI, CUDA/cuDNN và dung lượng VRAM khi chạy. [Ma trận PyTorch tại v2.14.1](https://github.com/pytorch/pytorch/blob/v2.14.1/RELEASE.md#pytorch-cuda-support-matrix) · [Index torch cu130](https://download.pytorch.org/whl/cu130/torch/) · [Index torchvision cu130](https://download.pytorch.org/whl/cu130/torchvision/)

Mốc đề xuất là ảnh và mask đồng kích thước **512 × 512**, batch **1**, 20 steps, CFG 7, `euler` và `normal`. Thử mức thấp hơn khi OOM theo profile đã xác minh. `--lowvram` không có tác dụng khi dynamic VRAM bật tại revision này. Chỉ chọn chế độ sau thử nghiệm có phép. GPU inference, chất lượng mask, thời gian xử lý và VRAM đỉnh trên GTX 1660 SUPER 6 GB đều **NOT VERIFIED**. [Sampler upstream](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/samplers.py) · [VRAM flags](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/cli_args.py)
