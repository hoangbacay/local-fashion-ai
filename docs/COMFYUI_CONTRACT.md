# Hợp đồng ComfyUI M1A và cổng M1B

> Cập nhật ngày 2026-12-08 về model, mạng và quyết định runtime. [Bằng chứng khôi phục V4.0](M1B_CLOUD_RECOVERY.md)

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

1. Đối chiếu metadata do chủ sở hữu cung cấp với nguồn phát hành. Xác nhận revision bất biến, định dạng safetensors, kiến trúc và tensor, SHA-256, giấy phép và nguồn gốc trước khi chọn workflow. Ưu tiên checkpoint chuyên inpainting và đánh giá Base bằng graph mask tương ứng. [Hồ sơ model](MODEL_VERIFICATION.md)
2. Theo V4.0, tải trong phạm vi quyền mạng và chi phí hiện hành. Cài/chạy trên Cloud khi source, dependency và checkpoint đã qua cổng bảo mật tương ứng. Chạy engine riêng với loopback, ngoài Internet, giới hạn staging/output và môi trường không credential. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)
3. Xác nhận workflow cố định bằng smoke test trên ảnh tổng hợp có mask kiểm soát. Đo hành vi ngoài mask, màu, kích thước, fail/timeout/cancel, dọn tệp và trạng thái offline. Cổng submit production cần bằng chứng nghiệm thu M1B. Kiểm thử Windows 11 và VRAM trên PC mục tiêu thuộc cổng local riêng.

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

**Nhóm đã duyệt cho kiểm tra tĩnh CPU.** Một lượt lấy Git source từ `https://github.com/Comfy-Org/ComfyUI.git` tại commit và tree đã ghi, cộng 79 wheel mới theo danh mục. Hash nhận diện danh mục wheel là `3a3beffd53966f072a2cda4acf254bbe6d02f3c52b30a31f2ae47ab9bdc2dd3b`. Hash này được tính trên danh sách trường định danh artifact theo quy ước trong manifest. Wheel Pillow Linux 13.0.0 đã có ở staging, đối chiếu lại ngày 2026-12-04 khớp 7.144.542 byte và SHA-256 từ M2. Chủ sở hữu chấp nhận rủi ro source chưa ký trong phạm vi tải và kiểm tra tĩnh đã ghi.

1. Lấy Git source trước vào staging riêng, không fetch submodule. Kiểm tra commit SHA, tree SHA và chạy `git fsck --strict`. Nếu tạo archive local từ cây đã kiểm tra, ghi riêng kích thước, SHA-256 và cách tạo. Kiểm tra Git objects và hash tự tính chưa xác thực chữ ký nhà phát hành.
2. Khi xác minh source đạt, mới lấy 79 wheel theo URL, size và SHA-256 trong manifest. Kiểm tra tĩnh archive, package và dữ liệu kèm theo. Dừng nhóm khi có sai lệch. Môi trường CPU chưa được phép cài hoặc chạy ở bước này.

Duyệt cài/chạy là bước riêng sau khi ghi nhận kết quả xác minh tĩnh và rủi ro còn lại. Cổng checkpoint và inference thực vẫn **BLOCKED**. [Hồ sơ model](MODEL_VERIFICATION.md)

### Xác minh tĩnh Git source ngày 2026-12-04

- Blob manifest tại checkpoint `6f3fda1` khớp `ab77c4c3322c38bfaab1b9adbfa1158b14e7a2a0`. Tính lại digest danh sách 79 wheel được `3a3beffd53966f072a2cda4acf254bbe6d02f3c52b30a31f2ae47ab9bdc2dd3b`, tổng 987.938.404 byte. Giai đoạn source dùng đúng phạm vi duyệt tĩnh. [Danh mục artifact](../security/comfyui-cpu-candidate-metadata.json)
- **PASS kiểm tra Git objects.** Lấy HTTPS đúng commit `4ff9e8438fef74e5953a852e9ce22b738f0c837a` ở depth 1 vào bare repository riêng ngoài checkout LFA. Tree khớp `f38afe1afbc9153f6aa6359973c9945b8adee412`, `git fsck --strict` thoát mã 0. Staging có một pack chứa 1.534 object, thư mục bare đo được 13.338.818 byte. Template và hooks directory trống, không checkout hay fetch submodule. Chữ ký commit vẫn **UNSIGNED**, provenance đầy đủ **NOT VERIFIED**. Không có digest tarball upstream. [Commit đã khóa](https://github.com/Comfy-Org/ComfyUI/commit/4ff9e8438fef74e5953a852e9ce22b738f0c837a)
- **PASS phạm vi nội dung đã rà soát.** Cây Git có 1.370 mục, không có symlink hoặc gitlink. Kiểm kê đường dẫn không thấy hậu tố wheel, checkpoint, thư viện chia sẻ, bộ cài hay archive phổ biến trong tập hậu tố đã kiểm tra. Có 15 tệp với mode đánh dấu thực thi, gồm script và văn bản upstream. Chỉ đọc metadata và source text. `requirements.txt` khớp chính xác 28 mục bắt buộc và 6 mục upstream đánh dấu không thiết yếu theo manifest. Giấy phép source GPL v3. [Requirements](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/requirements.txt) · [LICENSE](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/LICENSE)
- Trước lượt fetch, kiểm tra lại bốn advisory của publisher và 10 kết quả High/Critical từ tra cứu rộng theo tên ComfyUI. Bốn advisory publisher có phạm vi `<0.28.0`. CVE-2026-68771 nêu v0.23.0. Source đã lấy có phần sửa `weights_only=True` của upstream. CVE-2026-92816 nêu phạm vi trước 0.30.0. Source đã lấy có helper giới hạn đường dẫn dataset. Các mục còn lại liên quan phiên bản cũ, Manager hoặc custom nodes. Chưa thấy advisory nghiêm trọng đã công bố khớp pin trong phạm vi tra cứu này. [Advisories publisher](https://github.com/Comfy-Org/ComfyUI/security/advisories) · [CVE-2026-68771](https://github.com/advisories/GHSA-6p72-9j26-4rmx) · [CVE-2026-92816](https://github.com/advisories/GHSA-xhvx-vf8p-rh4x)
- Source vẫn có node dataset dùng `torch.load`, tùy chọn startup Manager/agent/custom nodes và đường tải frontend khi đổi phiên bản. Cổng chạy sau này chỉ dùng graph native đã khóa, checkpoint safetensors đã duyệt, frontend mặc định, `--listen 127.0.0.1` với giá trị rõ, custom-node whitelist rỗng và egress bị chặn. Runtime và việc nạp model vẫn **NOT RUN**. [Dataset nodes](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy_extras/nodes_dataset.py) · [Startup](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/main.py) · [Frontend](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/app/frontend_management.py)

### Xác minh tĩnh 79 wheel ngày 2026-12-04

- **PASS SHA-256 và size 79/79.** Tải đúng các URL registry đã khóa trong manifest. Tổng 987.938.404 byte. Đối chiếu 44.928 mục ZIP, 43.736 hash/kích thước ghi trong RECORD và digest PEP 658 của 79 tệp METADATA. Kiểm tra cấu trúc, đường dẫn, kiểu mục, giới hạn giải nén và phiên bản. Không giải nén wheel vào Git. [Danh mục cố định](../security/comfyui-cpu-candidate-metadata.json)
- **Giấy phép và provenance theo phạm vi.** Kiểm tra trường giấy phép trong metadata và dấu vết nguồn đối chiếu. Có 212 mục tên theo nhóm LICENSE/NOTICE/COPYING/COPYRIGHT. 14 wheel không có mục khớp mẫu này, trong đó có media/templates, frontend, tokenizers và sentencepiece. Đã ghi giấy phép ở mức metadata hoặc nguồn upstream, quyền phân phối lại từng thành phần nhúng vẫn cần rà soát. 40 công bố PEP 740 trong đồ thị kèm Pillow vẫn ở mức metadata. Chuỗi chứng thư và transparency proof của từng wheel **NOT VERIFIED**.
- **Advisory trước tải.** 80 phiên bản public tra trên PyPI gồm 79 wheel mới và Pillow đều có kết quả, không có mục đang áp dụng trong dữ liệu trả về. Đối chiếu thêm High/Critical trên 20 tên package ưu tiên trong GitHub Advisory Database không phát hiện ID mới ngoài hồ sơ trước. Thành phần native, JavaScript, template và media có phạm vi advisory riêng. [Nguồn kiểm tra](https://github.com/advisories)
- **Nội dung nhúng.** Đã kiểm kê và quét dấu hiệu trong 1.133 tệp JavaScript. Có 35 tệp khớp mẫu API kết nối và 215 tệp có URL, chưa xác minh hành vi hay SBOM hoàn chỉnh. Đọc 736 JSON template, 466 tệp có mẫu URL hoặc tên weights. Kiểm tra cấu trúc và CRC của 32 ZIP và 4 GZIP nhúng. Có 15 archive chứa fixture pickle, gồm test PyTorch và NumPy. Không nạp fixture hay template. Giữ UI/frontend ngoài smoke API đầu tiên và chặn egress khi thực thi được duyệt.
- **Launcher và startup.** Tám PE launcher Windows trong setuptools 84.2.1 khớp Git blob chính xác tại tag upstream. Tệp `distutils-precedence.pth` chứa lệnh import startup. Bước kiểm thử cần kiểm soát `site` và module path. Kiểm kê tĩnh 391 tệp ELF x86_64 trong 23 wheel, gồm 130 tệp kiểu ET_EXEC của PyTorch. RPATH/RUNPATH có đường dẫn tuyệt đối trong một số tệp PyTorch. Kiểm tra bảng dynamic/headers không thấy TEXTREL hoặc GNU_STACK đánh dấu thực thi. Việc chọn thư viện thực tế vẫn **NOT VERIFIED**. Không cài, import hoặc thực thi thành phần trong wheel. [Launchers setuptools upstream](https://github.com/pypa/setuptools/tree/v84.2.1/setuptools)
- **BLOCKED · PyAV.** Wheel `av==19.0.2` khớp hash phê duyệt. Kiểm tra tĩnh `libavcodec` nhúng thấy FFmpeg 9.0.2 và cấu hình `--enable-libwebp`. CVE-2026-125204 mức High áp dụng cho FFmpeg đến 9.0.2. Rà soát mở rộng thấy các dải ảnh hưởng khác chứa phiên bản này, gồm decoder LCEVC, VVC và FLIC. Khả năng chạm từng đường mã chưa xác minh. Recipe PyAV ghim bản FFmpeg `9.0.2-1`, chưa có bằng chứng backport cho đúng wheel. FFmpeg 9.0.3 công bố bản vá CVE-2026-125204. Tại thời điểm đối chiếu, PyAV 19.0.2 vẫn là release mới nhất trên GitHub và PyPI. Đã tách wheel AV khỏi thư mục wheel dự định dùng khi cài. PyAV là yêu cầu bắt buộc tại pin ComfyUI, nên cả nhóm giữ cổng cài/chạy đóng. [Advisory FFmpeg](https://github.com/advisories/GHSA-44g2-w5qj-hv47) · [Changelog FFmpeg 9.0.3](https://github.com/FFmpeg/FFmpeg/blob/n9.0.3/Changelog) · [Recipe PyAV](https://github.com/PyAV-Org/PyAV/blob/v19.0.2/scripts/ffmpeg-latest.json)

### Rà lại phương án PyAV ngày 2026-12-07

- PyPI và GitHub Latest vẫn chọn PyAV 19.0.2. Wheel bảo trì 18.1.1 tương thích ABI CPython 3.12 trên Linux x86_64 và recipe ghim FFmpeg `8.1.3-1`. Chưa xác minh bản vá tương đương cho CVE-2026-125204 ở nhánh này. Giữ wheel 19.0.2 cách ly và chưa chọn 18.1.1. [PyPI](https://pypi.org/pypi/av/json) · [Recipe 18.1.1](https://github.com/PyAV-Org/PyAV/blob/d12635cad7465c12c16f6b9755800c6c6cc32ae6/scripts/ffmpeg-latest.json)
- Commit PyAV `6826b0e99633556c0f201739e58ef4d5e697b54e` chuyển recipe sang FFmpeg `9.1-2`. Source FFmpeg 9.1 có kiểm tra kích thước frame tương ứng với bản vá. Mã PyAV tại revision đã đọc ghi `19.1.0pre0`. PyPI chưa có artifact dòng 19.1. Khi có wheel chính thức phù hợp, đối chiếu publisher, hash, ABI và FFmpeg nhúng qua cổng V4.0 trước khi thay đúng một wheel. [Recipe đã ghim](https://github.com/PyAV-Org/PyAV/blob/6826b0e99633556c0f201739e58ef4d5e697b54e/scripts/ffmpeg-latest.json) · [Phiên bản source](https://github.com/PyAV-Org/PyAV/blob/73d2edb806b1cf4eaf56787810d2fc28af23b04e/av/about.py) · [FFmpeg 9.1](https://github.com/FFmpeg/FFmpeg/blob/n9.1/libavcodec/encode.c)
- ComfyUI nạp PyAV khi khởi động qua `nodes.py`, `comfy_api.latest` và module video. Chế độ offline và graph chỉ xử lý ảnh vẫn đi qua chuỗi import này. Giữ nguyên yêu cầu `av>=17.1.0` của source đã khóa. [Nodes](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) · [API](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy_api/latest/__init__.py) · [Video import](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy_api/latest/_input_impl/video_types.py)

### Kế hoạch chạy CPU sau khi qua cổng V4.0

1. Giải quyết PyAV trước. Ngày 2026-12-08, PyPI và GitHub Latest vẫn ghi PyAV 19.0.2, chưa có wheel chính thức 19.1. Nếu có wheel phù hợp, xác minh bản vá, khóa lại pin và closure rồi tự cài offline sau cổng V4.0. Dùng Python 3.12.14 riêng và kiểm soát startup `.pth`. Chạy quyền tối thiểu trong môi trường cách ly có loopback, egress bị chặn và môi trường không credential. Smoke khởi động và `/system_stats` trước khi thử inference. [PyPI](https://pypi.org/pypi/av/json) · [Release chính thức](https://github.com/PyAV-Org/PyAV/releases/latest)
2. Xác minh model độc lập với PyAV. Chỉ nạp khi tuyến tải, size, SHA-256, header, license, kiến trúc, graph và runtime đã qua cổng V4.0. Khóa graph native masked img2img phù hợp SD 1.5 Base, loại node API, dataset và tải động. Dùng nhân vật trưởng thành hư cấu hoặc mannequin, ảnh và mask tổng hợp 512 × 512, batch 1 và steps thấp. Giới hạn 4 CPU, đặt ngân sách RAM và timeout, ghi peak RAM và thời gian. Kiểm tra đầu ra, vùng ngoài mask và dọn tệp. [Hồ sơ model](MODEL_VERIFICATION.md)

### Phương án Conda Forge · xác minh tĩnh

PyAV hướng dẫn cài qua Conda Forge. Hai package Linux x86_64 dưới đây đã tải vào staging riêng và đối chiếu SHA-256 theo index chính thức. Wheel PyPI chứa FFmpeg 9.0.2 vẫn cách ly. [PyAV hướng dẫn cài đặt](https://github.com/PyAV-Org/PyAV/blob/v19.0.2/docs/overview/installation.rst) · [Nguồn Conda Forge](https://conda.anaconda.org/conda-forge/linux-64/)

| Package | Byte | SHA-256 đối chiếu | License trong archive |
| --- | ---: | --- | --- |
| `av-19.0.2-py312hc7def48_1.conda` | 1.413.182 | `babb9f75a222fdc274a73d1fdd081fc3e1ea61e928fbd28afb0901876a2f127e` | BSD-3-Clause |
| `ffmpeg-9.1.0-lgpl_h8b0610f_1.conda` | 14.246.422 | `d3e28bfd9e94463d3c2e38dd3b6309202177dbf82d387bb8a5ecf112eaef2cf5` | LGPL-2.1-or-later |

- Kiểm tra ZIP, tar paths, 488 hash nội bộ, 14 link tương đối, metadata và 60 ELF x86-64. PyAV tham chiếu 7 thư viện FFmpeg qua DT_NEEDED. Đã đối chiếu 7 SONAME trong package FFmpeg, thấy marker phiên bản 9.1. Source FFmpeg 9.1 có phần kiểm tra kích thước frame của bản vá CVE-2026-125204. Kết quả chỉ kiểm tra tĩnh, chưa xác minh cách hệ điều hành nạp các thư viện thực tế. [Recipe PyAV](https://github.com/conda-forge/av-feedstock/blob/main/recipe/meta.yaml) · [Recipe FFmpeg](https://github.com/conda-forge/ffmpeg-feedstock/blob/main/recipe/meta.yaml) · [FFmpeg 9.1](https://github.com/FFmpeg/FFmpeg/blob/n9.1/libavcodec/encode.c)
- **Cổng chạy vẫn đóng.** Candidate FFmpeg có 51 dependency trực tiếp ngoài glibc, gồm 13 package plugin hoặc frontend OpenVINO. Cần resolver đã thẩm định, lock toàn bộ Conda environment, kiểm tra native dependencies và ABI Python/NumPy/Pillow trước khi cài vào prefix cách ly. Hai archive chưa được cài hoặc chạy. Không ghép trực tiếp các thư viện Conda vào wheelhouse đang khóa cho pip.

### Tài nguyên CPU cloud quan sát ngày 2026-12-04

Cgroup v2 báo CPU quota `400000/100000`, tương đương 4 CPU hiệu dụng, với affinity 5 CPU logic. RAM hard limit là 32 GiB và host không có swap. Workspace và `/tmp` chia sẻ cùng overlay còn khoảng 59,64 GiB ở thời điểm kiểm tra. Shell không đặt trần cho CPU time và virtual memory. Giới hạn wall time của dịch vụ và chi phí thực thi từng job chưa xác minh. Không thấy device GPU trong môi trường hiện tại.

Dung lượng còn đủ cho tổng wheel nén đã nêu. Smoke khởi động và health CPU có thể xem xét sau khi artifact và cổng cài/chạy được duyệt. RAM đỉnh, lượng đĩa sau giải nén và thời gian inference chưa đo. Với quota 4 CPU và chưa có checkpoint được duyệt, **suy luận thật vẫn NOT VERIFIED**. Dữ liệu này không được dùng để bảo đảm tốc độ 512 × 512 hoặc nghiệm thu GPU.

## Windows, CUDA và 6 GB VRAM

Tài liệu upstream ghi hỗ trợ Python 3.12–3.14 cho cài thủ công và mô tả bản portable NVIDIA dùng Python 3.13 với PyTorch CUDA 13.0. Thông tin đó chỉ giúp chọn ứng viên. Windows 11, driver, CUDA runtime, wheel hỗ trợ đúng kiến trúc GTX 1660 SUPER và model cần xác minh như một tổ hợp. Không chọn bản portable, nâng driver hoặc cài CUDA Toolkit trong M1. [Tài liệu cài đặt](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/docs/installation.md) · [Ma trận Python](PYTHON_COMPATIBILITY.md)

PyTorch công bố wheel Windows x64 CPython 3.13 `cu130` cho torch 2.14.1 và torchvision 0.29.1. Ma trận phát hành mô tả Turing SM 7.5 trong nhóm build CUDA 13.0.2 cho PyTorch 2.12–2.13 trên Linux x86 và Windows. Với 2.14.1 vẫn cần xác nhận `sm_75` từ `torch.cuda.get_arch_list()` trên wheel thực, khả năng tương thích driver, ABI, CUDA/cuDNN và dung lượng VRAM khi chạy. [Ma trận PyTorch tại v2.14.1](https://github.com/pytorch/pytorch/blob/v2.14.1/RELEASE.md#pytorch-cuda-support-matrix) · [Index torch cu130](https://download.pytorch.org/whl/cu130/torch/) · [Index torchvision cu130](https://download.pytorch.org/whl/cu130/torchvision/)

Mốc đề xuất là ảnh và mask đồng kích thước **512 × 512**, batch **1**, 20 steps, CFG 7, `euler` và `normal`. Thử mức thấp hơn khi OOM theo profile đã xác minh. `--lowvram` không có tác dụng khi dynamic VRAM bật tại revision này. Chỉ chọn chế độ sau thử nghiệm có phép. GPU inference, chất lượng mask, thời gian xử lý và VRAM đỉnh trên GTX 1660 SUPER 6 GB đều **NOT VERIFIED**. [Sampler upstream](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/samplers.py) · [VRAM flags](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/cli_args.py)
