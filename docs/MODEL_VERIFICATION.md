# Xác minh model SD 1.5 theo V3.3

**M1B BLOCKED · Workflow DRAFT · Inference NOT RUN.** Kiểm tra ngày 2026-12-02 xác nhận cloud áp dụng egress hạn chế và `huggingface.co` nằm ngoài allowlist hiệu lực. Đối chiếu độc lập dùng tài liệu Diffusers và mã nguồn ComfyUI công khai qua miền GitHub được phép. Các liên kết Hub bên dưới do chủ sở hữu cung cấp. Chưa đổi checkpoint mặc định, tải weights hoặc chạy inference. [Hợp đồng ComfyUI](COMFYUI_CONTRACT.md)

## Metadata do chủ sở hữu cung cấp

| Mục | Quan sát được cung cấp | Quyết định hiện tại |
| --- | --- | --- |
| SD 1.5 Inpainting | Repository `stable-diffusion-v1-5/stable-diffusion-inpainting` là bản mirror. Checkpoint `.ckpt` ở root được đánh dấu có Pickle. | **REJECTED** cho tệp `.ckpt` theo yêu cầu safetensors. Chưa xác minh được checkpoint inpainting native khác trong repository. [Model card](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting) · [Danh sách file](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/main) |
| SD 1.5 Inpainting dạng Diffusers | Bố cục theo thành phần được nêu, chưa có hồ sơ safetensors đầy đủ cho tất cả tệp cần nạp. | Ứng viên khảo sát. Khả năng nạp native, provenance, revision, giấy phép và hash của từng tệp còn thiếu. [Danh sách file](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/main) |
| SD 1.5 Base | Mirror `stable-diffusion-v1-5/stable-diffusion-v1-5`. Checkpoint Safetensors `v1-5-pruned-emaonly.safetensors`, **4.265.146.304 byte**, revision đưa tệp vào repo `f03de327dd89b501a01da37fc5240cf4fdba85a1`. LFS SHA-256 `6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa`. Giấy phép khai báo CreativeML OpenRAIL-M. | **OWNER_SUPPLIED_METADATA**. Ứng viên dự phòng cho phương án B. [Model card](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5) · [Tệp tại revision cố định](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/blob/f03de327dd89b501a01da37fc5240cf4fdba85a1/v1-5-pruned-emaonly.safetensors) · [Commit](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/commit/f03de327dd89b501a01da37fc5240cf4fdba85a1) · [Con trỏ LFS trên main](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/raw/main/v1-5-pruned-emaonly.safetensors) |

Chủ sở hữu ghi nhận repo mirror ngoài tổ chức RunwayML, commit hiển thị unverified và chưa tìm thấy LICENSE tại root. Còn thiếu bằng chứng độc lập nối đúng digest với bản phát hành do nhà phát hành gốc công bố và điều khoản giấy phép áp dụng cho artifact đó. Con trỏ LFS do chủ sở hữu cung cấp tham chiếu `main` có thể thay đổi. Cần đối chiếu cả con trỏ LFS lẫn giấy phép tại revision bất biến. [Giấy phép tham chiếu CompVis](https://github.com/CompVis/stable-diffusion/blob/main/LICENSE)

## Bằng chứng độc lập

- Diffusers hiện tham chiếu cả repository Base và repository Inpainting trong hướng dẫn. Tài liệu mô tả Inpainting là model tinh chỉnh ở 512 × 512 và ví dụ nạp theo bố cục Diffusers. Ví dụ so sánh cho thấy checkpoint Base có thể để lộ đường viền mask. Model Inpainting tạo chuyển tiếp tự nhiên hơn trong ví dụ và cũng có thể thay đổi phần ngoài mask. Tác động trên ảnh thời trang và khả năng giữ pixel cần kiểm thử riêng. [Hướng dẫn Diffusers](https://github.com/huggingface/diffusers/blob/main/docs/source/en/using-diffusers/inpaint.md)
- Tài liệu Diffusers v0.28.0 từng tham chiếu `runwayml/stable-diffusion-inpainting`. Đây là dấu vết lịch sử của dự án Runway. Tài khoản phát hành hiện tại và sự tương đương byte của mirror cần bằng chứng từ Hub. CreativeML Open RAIL-M do CompVis công bố cho weights của họ cung cấp bối cảnh về giới hạn mục đích sử dụng. Cần đối chiếu giấy phép của đúng artifact, gồm attribution, điều kiện phân phối và thương mại. [Diffusers v0.28.0](https://github.com/huggingface/diffusers/blob/v0.28.0/docs/source/en/using-diffusers/inpaint.md) · [Giấy phép CompVis](https://github.com/CompVis/stable-diffusion/blob/main/LICENSE)
- Ví dụ ComfyUI trình diễn chỉnh sửa có mask với cả model inpainting và một model thường. Ở revision ComfyUI đã khóa, mô-đun native có `VAEEncodeForInpaint` và `SetLatentNoiseMask`. Mã nguồn xác nhận các node có mặt, còn graph Base của LFA cần thiết kế và kiểm thử nếu được chọn. [Ví dụ ComfyUI](https://comfyanonymous.github.io/ComfyUI_examples/inpaint/) · [README upstream đã đọc](https://github.com/comfyanonymous/ComfyUI_examples/blob/master/inpaint/README.md) · [Native nodes đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py)
- ComfyUI v0.47.0 có native `DiffusersLoader`, đánh dấu deprecated. Node tìm thư mục chứa `model_index.json`. Loader ưu tiên safetensors và có nhánh fallback sang tệp PyTorch `.bin` khi thiếu thành phần. Để xét phương án C cần bộ UNet, VAE, text encoder đều ở định dạng đã xác minh và cách bảo đảm pipeline fail-closed trước khi gọi loader. [Định nghĩa native node](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) · [Loader đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/diffusers_load.py)

## So sánh phương án

| Phương án | Đường tích hợp | Phạm vi cần xác minh |
| --- | --- | --- |
| **A · SD 1.5 Inpainting safetensors native** | Một checkpoint chứa UNet inpainting 9 kênh, text encoder và VAE cho `CheckpointLoaderSimple` và `InpaintModelConditioning` theo graph M1. | Ưu tiên bản do nhà phát hành gốc công bố, với digest bất biến và giấy phép gắn với đúng checkpoint. Chưa tìm được artifact đủ bằng chứng qua các nguồn truy cập được. **BLOCKED**. [UNet Inpainting upstream](https://github.com/huggingface/diffusers/blob/main/src/diffusers/pipelines/stable_diffusion/pipeline_stable_diffusion_inpaint.py) |
| **B · SD 1.5 Base safetensors, masked image editing** | Checkpoint Base thông thường và graph native xử lý latent/mask riêng. Dự kiến UNet Base 4 kênh, cần đối chiếu header thật. | Metadata đầy đủ theo nguồn chủ sở hữu. Thiếu nguồn gốc và giấy phép của đúng artifact. Cần chủ sở hữu duyệt phương án, kiểm tra tính toàn vẹn, so sánh chất lượng vùng biên và xác nhận compositing giữ pixel ngoài mask. **CANDIDATE**. |
| **C · SD 1.5 Inpainting dạng Diffusers** | Bố cục nhiều tệp, cần loader native tương thích và kiểm soát format cho từng thành phần. | Nhiều artifact và hash cần xác minh hơn. Native loader có nhánh fallback `.bin` và đã deprecated. Chỉ xét tiếp khi chứng minh được đường nạp safetensors-only native có độ phức tạp thấp. **BLOCKED**. |

## Trạng thái xác minh

| Mốc | Trạng thái |
| --- | --- |
| `OWNER_SUPPLIED_METADATA` | **RECORDED**. Thông tin mirror, định dạng bị loại và metadata Base ở bảng trên. |
| `INDEPENDENTLY_VERIFIED_METADATA` | **PARTIAL**. Đã đọc tài liệu upstream về kiến trúc và mã nguồn loader/node. Metadata của file Hub tại commit bất biến chưa xác minh. |
| `ARTIFACT_HASH_VERIFIED` | **NOT RUN**. Chưa tải artifact để tính SHA-256 tệp thực. |
| `SOURCE_PROVENANCE_VERIFIED` | **NOT VERIFIED**. Metadata hiện có chưa đủ để xác nhận nguồn gốc của tệp Base hoặc giấy phép áp dụng cho đúng digest. |
| `RUNTIME_VERIFIED` | **NOT VERIFIED**. Chưa nạp checkpoint trên ComfyUI thật. |
| `GPU_INFERENCE_VERIFIED` | **NOT VERIFIED**. Chưa thử inference trên Windows 11 hoặc GTX 1660 SUPER 6 GB. |

## Điều kiện mở cổng model

1. Đối chiếu model card, nguồn phát hành gốc, lịch sử mirror, con trỏ LFS và điều khoản giấy phép gắn với SHA-256 tại revision bất biến. Có thể đối chiếu tài liệu công khai do chủ sở hữu cung cấp ngoài cloud trong khi giữ nguyên allowlist.
2. Trình chủ sở hữu phương án và artifact cụ thể để duyệt tải. Kiểm tra kích thước và SHA-256 sau tải, phân tích header safetensors, tensor name/shape, dtype và offset. Giữ quy tắc safetensors-only và không dùng remote code, pickle hay tệp chuyển đổi từ pickle.
3. Xin duyệt riêng trước khi nạp model, thay đổi graph hoặc chạy thử. Dùng ảnh tổng hợp và mask kiểm soát trên runtime được cấp quyền. Chỉ kết luận tương thích Windows/GPU khi có kiểm thử tương ứng. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)

## Đường ngắn nhất qua M1B

1. Tìm bằng chứng phát hành gốc nối đúng digest với giấy phép cho một checkpoint inpainting safetensors native. Với mirror Base đã có metadata nhận diện, chỉ cần bổ sung bằng chứng còn thiếu về dòng phát hành và giấy phép, rồi xin duyệt quyết định dùng graph Base nếu phương án đó được chọn. Workflow vẫn DRAFT.
2. Sau khi có metadata, chốt một nhóm artifact cụ thể cho smoke test: checkpoint đã chọn, ComfyUI `v0.47.0` tại `4ff9e8438fef74e5953a852e9ce22b738f0c837a`, Python và các wheel runtime tương ứng. Commit SHA định danh source. Trước khi duyệt tải, từng tệp còn cần filename, URL bất biến, size, SHA-256, license, provenance và advisory phạm vi áp dụng. Chưa đủ căn cứ trình duyệt tải hoặc chạy nhóm này. [Contract engine](COMFYUI_CONTRACT.md)
3. Xin duyệt tải tĩnh, xác minh byte và safetensors header, rồi xin duyệt riêng cài/chạy cô lập. Smoke test sớm trên CPU với ảnh tổng hợp chỉ khi khả năng tương thích được xác nhận. Kiểm tra localhost, timeout/cancel, cleanup và output trước khi xin quyền thử Windows 11/GPU.
4. Với GTX 1660 SUPER 6 GB, đối chiếu PyTorch/CUDA, Windows driver và binary chính thức theo cấu hình thật. Chưa xác minh hiệu năng, fit VRAM, native runtime hoặc real inference. Giữ khóa production cho tới khi toàn bộ bằng chứng bắt buộc đạt.
