# Xác minh model SD 1.5 theo V3.3

**M1 DRAFT · Model thật BLOCKED · Inference NOT RUN.** Ngày 2026-12-01, cloud áp dụng egress hạn chế và `huggingface.co` nằm ngoài allowlist hiệu lực. Đối chiếu độc lập giới hạn ở tài liệu Diffusers và mã nguồn ComfyUI công khai qua miền GitHub được phép. Các liên kết Hub bên dưới là nguồn metadata do chủ sở hữu cung cấp. Chưa chọn hoặc đổi checkpoint mặc định. Chưa tải weights hay chạy inference. [Hợp đồng ComfyUI](COMFYUI_CONTRACT.md)

## Metadata do chủ sở hữu cung cấp

| Mục | Quan sát được cung cấp | Quyết định hiện tại |
| --- | --- | --- |
| SD 1.5 Inpainting | Repository `stable-diffusion-v1-5/stable-diffusion-inpainting` là bản mirror. Checkpoint `.ckpt` ở root được đánh dấu có Pickle. | **REJECTED** cho tệp `.ckpt` theo yêu cầu safetensors. Chưa xác minh được checkpoint inpainting native khác trong repository. [Model card](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting) · [Danh sách file](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/main) |
| SD 1.5 Inpainting dạng Diffusers | Bố cục theo thành phần được nêu, chưa có hồ sơ safetensors đầy đủ cho tất cả tệp cần nạp. | Ứng viên khảo sát. Khả năng nạp native, provenance, revision, giấy phép và hash của từng tệp còn thiếu. [Danh sách file](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/main) |
| SD 1.5 Base | Repository `stable-diffusion-v1-5/stable-diffusion-v1-5`, file `v1-5-pruned-emaonly.safetensors`, revision ngắn `f03de32`, khoảng 4,27 GB, giấy phép được báo là CreativeML OpenRAIL-M. | Ứng viên cho phương án B. Cần commit đầy đủ, size theo byte, model card và giấy phép tại cùng revision. Kích thước tệp chưa cho biết VRAM đỉnh. [Trang metadata tệp](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/blob/main/v1-5-pruned-emaonly.safetensors) |

SHA-256 kỳ vọng của file Base do chủ sở hữu cung cấp là `6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa`. Giá trị đang được ghi theo nguồn cung cấp, chưa đối chiếu với con trỏ LFS ở commit đầy đủ hoặc byte của artifact.

## Bằng chứng độc lập

- Diffusers hiện tham chiếu cả repository Base và repository Inpainting trong hướng dẫn. Tài liệu mô tả Inpainting là model tinh chỉnh ở 512 × 512 và ví dụ nạp theo bố cục Diffusers. Ví dụ so sánh cho thấy checkpoint Base có thể để lộ đường viền mask. Model Inpainting tạo chuyển tiếp tự nhiên hơn trong ví dụ và cũng có thể thay đổi phần ngoài mask. Tác động trên ảnh thời trang và khả năng giữ pixel cần kiểm thử riêng. [Hướng dẫn Diffusers](https://github.com/huggingface/diffusers/blob/main/docs/source/en/using-diffusers/inpaint.md)
- Tài liệu Diffusers v0.28.0 từng tham chiếu `runwayml/stable-diffusion-inpainting`. Đây là dấu vết lịch sử của dự án Runway. Tài khoản phát hành hiện tại và sự tương đương byte của mirror cần bằng chứng từ Hub. CreativeML Open RAIL-M do CompVis công bố cho weights của họ cung cấp bối cảnh về giới hạn mục đích sử dụng. Cần đối chiếu giấy phép của đúng artifact, gồm attribution, điều kiện phân phối và thương mại. [Diffusers v0.28.0](https://github.com/huggingface/diffusers/blob/v0.28.0/docs/source/en/using-diffusers/inpaint.md) · [Giấy phép CompVis](https://github.com/CompVis/stable-diffusion/blob/main/LICENSE)
- Ví dụ ComfyUI trình diễn chỉnh sửa có mask với cả model inpainting và một model thường. Ở revision ComfyUI đã khóa, mô-đun native có `VAEEncodeForInpaint` và `SetLatentNoiseMask`. Mã nguồn xác nhận các node có mặt, còn graph Base của LFA cần thiết kế và kiểm thử nếu được chọn. [Ví dụ ComfyUI](https://comfyanonymous.github.io/ComfyUI_examples/inpaint/) · [README upstream đã đọc](https://github.com/comfyanonymous/ComfyUI_examples/blob/master/inpaint/README.md) · [Native nodes đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py)
- ComfyUI v0.47.0 có native `DiffusersLoader`, đánh dấu deprecated. Node tìm thư mục chứa `model_index.json`. Loader ưu tiên safetensors và có nhánh fallback sang tệp PyTorch `.bin` khi thiếu thành phần. Để xét phương án C cần bộ UNet, VAE, text encoder đều ở định dạng đã xác minh và cách bảo đảm pipeline fail-closed trước khi gọi loader. [Định nghĩa native node](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) · [Loader đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/diffusers_load.py)

## So sánh phương án

| Phương án | Đường tích hợp | Phạm vi cần xác minh |
| --- | --- | --- |
| **A · SD 1.5 Inpainting safetensors native** | Một checkpoint chứa UNet inpainting 9 kênh, text encoder và VAE cho `CheckpointLoaderSimple` và `InpaintModelConditioning` theo graph M1. | Phù hợp với thiết kế hiện tại nhất khi tìm được artifact đáng tin cậy. Cổng model **BLOCKED** vì chưa xác minh tệp đủ tiêu chí. [UNet Inpainting upstream](https://github.com/huggingface/diffusers/blob/main/src/diffusers/pipelines/stable_diffusion/pipeline_stable_diffusion_inpaint.py) |
| **B · SD 1.5 Base safetensors, masked image editing** | Checkpoint Base thông thường và graph native xử lý latent/mask riêng. Dự kiến UNet Base 4 kênh, cần đối chiếu header thật. | Có tên file và SHA-256 kỳ vọng do chủ sở hữu cung cấp. Cần phê duyệt thiết kế graph, kiểm tra tính toàn vẹn, so sánh chất lượng vùng biên và thực hiện compositing nếu yêu cầu giữ pixel ngoài mask. **CANDIDATE**. |
| **C · SD 1.5 Inpainting dạng Diffusers** | Bố cục nhiều tệp, cần loader native tương thích và kiểm soát format cho từng thành phần. | Nhiều artifact và hash cần xác minh hơn. Native loader có nhánh fallback `.bin` và đã deprecated. Chỉ xét tiếp khi chứng minh được đường nạp safetensors-only native có độ phức tạp thấp. **BLOCKED**. |

## Trạng thái xác minh

| Mốc | Trạng thái |
| --- | --- |
| `OWNER_SUPPLIED_METADATA` | **RECORDED**. Thông tin mirror, định dạng bị loại và metadata Base ở bảng trên. |
| `INDEPENDENTLY_VERIFIED_METADATA` | **PARTIAL**. Đã đọc tài liệu upstream về kiến trúc và mã nguồn loader/node. Metadata của file Hub tại commit bất biến chưa xác minh. |
| `ARTIFACT_HASH_VERIFIED` | **NOT RUN**. Chưa tải artifact để tính SHA-256 tệp thực. |
| `SOURCE_PROVENANCE_VERIFIED` | **NOT VERIFIED**. Chưa đối chiếu publisher của tệp, lịch sử mirror và bằng chứng phát hành tại revision cụ thể. |
| `RUNTIME_VERIFIED` | **NOT VERIFIED**. Chưa nạp checkpoint trên ComfyUI thật. |
| `GPU_INFERENCE_VERIFIED` | **NOT VERIFIED**. Chưa thử inference trên Windows 11 hoặc GTX 1660 SUPER 6 GB. |

## Điều kiện mở cổng model

1. Khi được duyệt quyền đọc nguồn, đối chiếu model card, tài khoản phát hành, lịch sử nguồn, commit đầy đủ, file listing, size theo byte, SHA-256 kỳ vọng và điều khoản giấy phép. Bước này chỉ đọc metadata. Khóa URL theo commit sau khi có bằng chứng.
2. Trình chủ sở hữu phương án và artifact cụ thể để duyệt tải. Kiểm tra kích thước và SHA-256 sau tải, phân tích header safetensors, tensor name/shape, dtype và offset. Giữ quy tắc safetensors-only và không dùng remote code, pickle hay tệp chuyển đổi từ pickle.
3. Xin duyệt riêng trước khi nạp model, thay đổi graph hoặc chạy thử. Dùng ảnh tổng hợp và mask kiểm soát trên runtime được cấp quyền. Chỉ kết luận tương thích Windows/GPU khi có kiểm thử tương ứng. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)

## Đường ngắn nhất qua M1B

1. Nhận metadata chính thức bất biến cho một checkpoint safetensors native: full commit, model card, LICENSE, tên/size tệp và LFS SHA-256. Hub hiện ngoài allowlist. Có thể cung cấp các bằng chứng metadata này mà chưa tải model. Phương án Base chỉ được xét nếu chủ sở hữu chọn sau khi so sánh với dedicated native. Workflow vẫn DRAFT.
2. Sau khi có metadata, chốt một nhóm artifact cụ thể cho smoke test: checkpoint đã chọn, ComfyUI `v0.47.0` tại `4ff9e8438fef74e5953a852e9ce22b738f0c837a`, Python và các wheel runtime tương ứng. Commit SHA định danh source. Trước khi duyệt tải, từng tệp còn cần filename, URL bất biến, size, SHA-256, license, provenance và advisory phạm vi áp dụng. Chưa đủ căn cứ trình duyệt tải hoặc chạy nhóm này. [Contract engine](COMFYUI_CONTRACT.md)
3. Xin duyệt tải tĩnh, xác minh byte và safetensors header, rồi xin duyệt riêng cài/chạy cô lập. Smoke test sớm trên CPU với ảnh tổng hợp chỉ khi khả năng tương thích được xác nhận. Kiểm tra localhost, timeout/cancel, cleanup và output trước khi xin quyền thử Windows 11/GPU.
4. Với GTX 1660 SUPER 6 GB, đối chiếu PyTorch/CUDA, Windows driver và binary chính thức theo cấu hình thật. Chưa xác minh hiệu năng, fit VRAM, native runtime hoặc real inference. Giữ khóa production cho tới khi toàn bộ bằng chứng bắt buộc đạt.
