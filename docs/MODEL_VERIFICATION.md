# Xác minh model SD 1.5 theo V3.3

**M1B BLOCKED · Workflow DRAFT · Inference NOT RUN.** Cloud áp dụng egress hạn chế và `huggingface.co` nằm ngoài allowlist hiệu lực. Đối chiếu độc lập dùng tài liệu Diffusers và mã nguồn ComfyUI công khai qua miền GitHub được phép. Các liên kết Hub bên dưới do chủ sở hữu cung cấp. Chưa đổi checkpoint mặc định, tải weights hoặc chạy inference. [Hợp đồng ComfyUI](COMFYUI_CONTRACT.md)

## Metadata do chủ sở hữu cung cấp

| Mục | Quan sát được cung cấp | Quyết định hiện tại |
| --- | --- | --- |
| SD 1.5 Inpainting | Repository `stable-diffusion-v1-5/stable-diffusion-inpainting` là bản mirror. Checkpoint `.ckpt` ở root được đánh dấu có Pickle. | **REJECTED** cho tệp `.ckpt` theo yêu cầu safetensors. Chưa xác minh được checkpoint inpainting native khác trong repository. [Model card](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting) · [Danh sách file](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/main) |
| SD 1.5 Inpainting dạng Diffusers | Bố cục theo thành phần được nêu, chưa có hồ sơ safetensors đầy đủ cho tất cả tệp cần nạp. | Ứng viên khảo sát. Khả năng nạp native, provenance, revision, giấy phép và hash của từng tệp còn thiếu. [Danh sách file](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-inpainting/tree/main) |
| SD 1.5 Base · Comfy-Org | `Comfy-Org/stable-diffusion-1.5`, `v1-5-pruned-emaonly.safetensors`, revision `c36740b77a55ec396ace7c8c26589cdf2b4bc3da`. Chủ sở hữu cung cấp con trỏ LFS tại đúng revision với `version https://git-lfs.github.com/spec/v1`, `oid sha256:6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa` và `size 4265146304`. Trang cây tại revision hiển thị `creativeml-openrail-m` và nhãn **Verified** cho commit. | **OWNER_SUPPLIED_METADATA** cho con trỏ LFS, trạng thái Hub và giấy phép. Revision và digest đã được đối chiếu riêng với mã nguồn Comfy-Org. [Con trỏ LFS](https://huggingface.co/Comfy-Org/stable-diffusion-1.5/raw/c36740b77a55ec396ace7c8c26589cdf2b4bc3da/v1-5-pruned-emaonly.safetensors) · [Cây tại revision](https://huggingface.co/Comfy-Org/stable-diffusion-1.5/tree/c36740b77a55ec396ace7c8c26589cdf2b4bc3da) |
| SD 1.5 Base · mirror trước | `stable-diffusion-v1-5/stable-diffusion-v1-5`, cùng filename và SHA-256 kỳ vọng, revision `f03de327dd89b501a01da37fc5240cf4fdba85a1`. | **OWNER_SUPPLIED_METADATA**. Đã ưu tiên ứng viên Comfy-Org cho hồ sơ tải. [Tệp mirror](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5/blob/f03de327dd89b501a01da37fc5240cf4fdba85a1/v1-5-pruned-emaonly.safetensors) |

## Provenance Comfy-Org và hồ sơ tải tĩnh có điều kiện

| Hạng mục | Kết luận |
| --- | --- |
| Publisher và nguồn lưu trữ | **CORROBORATED**. Repository chính thức `Comfy-Org/comfy-action` ghim đúng filename, revision và digest của bản lưu trữ trong tổ chức Comfy-Org. Chủ sở hữu xác nhận cây tại slug `stable-diffusion-v1-5-archive` chuyển hướng sang `stable-diffusion-1.5` tại cùng revision. Bằng chứng chuyển hướng thuộc **OWNER_SUPPLIED_METADATA**. Mã Comfy-Org được đọc dưới dạng văn bản. [Khai báo](https://github.com/Comfy-Org/comfy-action/blob/2239a587d36772deab9605f1543abf0dc8aa8f92/default-models-prep.py#L5-L9) · [Kiểm tra SHA-256 trong mã](https://github.com/Comfy-Org/comfy-action/blob/2239a587d36772deab9605f1543abf0dc8aa8f92/default-models-prep.py#L53-L73) · [Slug cũ tại revision](https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive/tree/c36740b77a55ec396ace7c8c26589cdf2b4bc3da) |
| SHA-256 lịch sử | AUTOMATIC1111 ghim cùng digest cho URL RunwayML gốc. Issue năm 2023 ghi nhận cùng hash. Hai nguồn hỗ trợ đối chiếu digest kỳ vọng. [Mã nguồn tại commit cố định](https://github.com/AUTOMATIC1111/stable-diffusion-webui/blob/82a973c04367123ae98bd9abdf80d9eda9b910e2/modules/sd_models.py#L157-L165) · [Dấu vết lịch sử](https://github.com/AUTOMATIC1111/stable-diffusion-webui/issues/8418) |
| Chữ ký commit | **OWNER_SUPPLIED_METADATA**. Chủ sở hữu ghi nhận Hub hiển thị **Verified** cho commit `c36740b`. Xác minh chữ ký, danh tính người ký, nguồn gốc đầy đủ và SHA-256 của bytes tải là các kiểm tra riêng. |
| Giấy phép | **DECLARED AT PINNED REVISION**. Khai báo CreativeML OpenRAIL-M trên cây và con trỏ LFS cùng revision gắn điều khoản khai báo với đúng filename và digest ở mức metadata. Văn bản CompVis quy định giới hạn mục đích sử dụng. Khi phân phối lại, cần chuyển giao giấy phép và thông báo gốc, giữ các hạn chế sử dụng và ghi chú nếu đã sửa tệp. Rà soát áp dụng cho cách dùng và phát hành thực tế vẫn chờ trước khi nạp hoặc phân phối. [Toàn văn từ CompVis](https://huggingface.co/spaces/CompVis/stable-diffusion-license/blob/main/license.txt) · [Văn bản đã đối chiếu qua GitHub](https://github.com/CompVis/stable-diffusion/blob/main/LICENSE) · [Model card tham chiếu](https://huggingface.co/stable-diffusion-v1-5/stable-diffusion-v1-5) · [Bản lưu model card RunwayML](https://archive.ph/OqBQR) |

**Chủ sở hữu đã duyệt có điều kiện** tải đúng một checkpoint Comfy-Org Base vào staging Codex Cloud để kiểm tra tĩnh. Bằng chứng con trỏ, quan hệ slug, digest đối chiếu và khai báo giấy phép tại revision đáp ứng phần nhận diện và rà soát điều khoản cho phạm vi này. Tải **BLOCKED** theo chính sách egress hiện tại. Phê duyệt chỉ bao gồm tệp đã định danh và kiểm tra tĩnh. [URL ứng viên tại revision](https://huggingface.co/Comfy-Org/stable-diffusion-1.5/resolve/c36740b77a55ec396ace7c8c26589cdf2b4bc3da/v1-5-pruned-emaonly.safetensors) · [URL slug cũ được Comfy-Org ghim](https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive/resolve/c36740b77a55ec396ace7c8c26589cdf2b4bc3da/v1-5-pruned-emaonly.safetensors)

- **Host khởi đầu đã biết** là `huggingface.co` qua HTTPS cổng 443, giới hạn ở đường dẫn `/resolve/` của đúng artifact và revision trên. Host này ngoài allowlist hiệu lực.
- **Host chuyển hướng của artifact: NOT VERIFIED.** Chuyển hướng slug do chủ sở hữu cung cấp là của trang `/tree/`. Host phục vụ bytes tại `/resolve/` và mọi hop còn phải được xác nhận rồi đối chiếu với quyền mạng hiện có trước khi theo redirect. Phạm vi cần thiết là host khởi đầu và chỉ các host chuyển hướng đã xác nhận cho đúng tệp. Phiên này giữ nguyên allowlist và chưa gửi request tới Hub.
- **Sau khi đủ điều kiện tải**, xác minh 4.265.146.304 byte, SHA-256 cả tệp, cấu trúc Safetensors, giới hạn header và tài nguyên, metadata, dtype, shape UNet và tensor offsets. Nạp model, graph thử nghiệm, cài runtime và inference cần phê duyệt thực thi riêng.

Attachment A giới hạn các mục đích như hoạt động trái pháp luật và hành vi gây hại trẻ vị thành niên. LFA quản lý giấy phép weights riêng với giấy phép mã ứng dụng. [Điều khoản CompVis](https://github.com/CompVis/stable-diffusion/blob/main/LICENSE#L42-L69)

## Bằng chứng độc lập

- Diffusers hiện tham chiếu cả repository Base và repository Inpainting trong hướng dẫn. Tài liệu mô tả Inpainting là model tinh chỉnh ở 512 × 512 và ví dụ nạp theo bố cục Diffusers. Ví dụ so sánh cho thấy checkpoint Base có thể để lộ đường viền mask. Model Inpainting tạo chuyển tiếp tự nhiên hơn trong ví dụ và cũng có thể thay đổi phần ngoài mask. Tác động trên ảnh thời trang và khả năng giữ pixel cần kiểm thử riêng. [Hướng dẫn Diffusers](https://github.com/huggingface/diffusers/blob/main/docs/source/en/using-diffusers/inpaint.md)
- Tài liệu Diffusers v0.28.0 từng tham chiếu `runwayml/stable-diffusion-inpainting`. Đây là dấu vết lịch sử của dự án Runway. Tài khoản phát hành hiện tại và sự tương đương byte của mirror cần bằng chứng từ Hub. CreativeML Open RAIL-M do CompVis công bố cho weights của họ cung cấp bối cảnh về giới hạn mục đích sử dụng. Cần đối chiếu giấy phép của đúng artifact, gồm attribution, điều kiện phân phối và thương mại. [Diffusers v0.28.0](https://github.com/huggingface/diffusers/blob/v0.28.0/docs/source/en/using-diffusers/inpaint.md) · [Giấy phép CompVis](https://github.com/CompVis/stable-diffusion/blob/main/LICENSE)
- Ví dụ ComfyUI trình diễn chỉnh sửa có mask với cả model inpainting và một model thường. Ở revision ComfyUI đã khóa, mô-đun native có `VAEEncodeForInpaint` và `SetLatentNoiseMask`. Mã nguồn xác nhận các node có mặt, còn graph Base của LFA cần thiết kế và kiểm thử nếu được chọn. [Ví dụ ComfyUI](https://comfyanonymous.github.io/ComfyUI_examples/inpaint/) · [README upstream đã đọc](https://github.com/comfyanonymous/ComfyUI_examples/blob/master/inpaint/README.md) · [Native nodes đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py)
- ComfyUI v0.47.0 có native `DiffusersLoader`, đánh dấu deprecated. Node tìm thư mục chứa `model_index.json`. Loader ưu tiên safetensors và có nhánh fallback sang tệp PyTorch `.bin` khi thiếu thành phần. Để xét phương án C cần bộ UNet, VAE, text encoder đều ở định dạng đã xác minh và cách bảo đảm pipeline fail-closed trước khi gọi loader. [Định nghĩa native node](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/nodes.py) · [Loader đã khóa](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/diffusers_load.py)

## So sánh phương án

| Phương án | Đường tích hợp | Phạm vi cần xác minh |
| --- | --- | --- |
| **A · SD 1.5 Inpainting safetensors native** | Một checkpoint chứa UNet inpainting 9 kênh, text encoder và VAE cho `CheckpointLoaderSimple` và `InpaintModelConditioning` theo graph M1. | Ưu tiên bản do nhà phát hành gốc công bố, với digest bất biến và giấy phép gắn với đúng checkpoint. Chưa tìm được artifact đủ bằng chứng qua các nguồn truy cập được. **BLOCKED**. [UNet Inpainting upstream](https://github.com/huggingface/diffusers/blob/main/src/diffusers/pipelines/stable_diffusion/pipeline_stable_diffusion_inpaint.py) |
| **B · SD 1.5 Base safetensors, masked image editing** | Checkpoint Base thông thường và graph native xử lý latent/mask riêng. Dự kiến UNet Base 4 kênh, cần đối chiếu header thật. | Ưu tiên bản lưu trữ Comfy-Org cho thẩm định. Cần chủ sở hữu duyệt phương án, kiểm tra nguyên vẹn, so sánh chất lượng vùng biên và xác nhận compositing giữ pixel ngoài mask. **CANDIDATE**. |
| **C · SD 1.5 Inpainting dạng Diffusers** | Bố cục nhiều tệp, cần loader native tương thích và kiểm soát format cho từng thành phần. | Nhiều artifact và hash cần xác minh hơn. Native loader có nhánh fallback `.bin` và đã deprecated. Chỉ xét tiếp khi chứng minh được đường nạp safetensors-only native có độ phức tạp thấp. **BLOCKED**. |

## Trạng thái xác minh

| Mốc | Trạng thái |
| --- | --- |
| `OWNER_SUPPLIED_METADATA` | **RECORDED**. Thông tin mirror, định dạng bị loại và metadata Base ở bảng trên. |
| `INDEPENDENTLY_VERIFIED_METADATA` | **PARTIAL**. Mã Comfy-Org ghim đúng revision, filename và digest. Nguồn AUTOMATIC1111 đối chiếu digest RunwayML lịch sử. Kích thước, chuyển hướng, nhãn Verified và khai báo trên Hub có nguồn chủ sở hữu. |
| `ARTIFACT_HASH_VERIFIED` | **NOT RUN**. Chưa tải artifact để tính SHA-256 tệp thực. |
| `SOURCE_PROVENANCE_VERIFIED` | **PARTIAL**. Nguồn Comfy-Org, dấu vết RunwayML và con trỏ tại revision thống nhất digest kỳ vọng. Chữ ký và danh tính người ký chưa được xác minh độc lập. Nguồn gốc đầy đủ của artifact và bytes thực chờ xác minh riêng. |
| `RUNTIME_VERIFIED` | **NOT VERIFIED**. Chưa nạp checkpoint trên ComfyUI thật. |
| `GPU_INFERENCE_VERIFIED` | **NOT VERIFIED**. Chưa thử inference trên Windows 11 hoặc GTX 1660 SUPER 6 GB. |

## Điều kiện mở cổng model

1. Áp dụng phê duyệt tải tĩnh cho đúng artifact sau khi xác minh toàn bộ tuyến được phép, staging đủ dung lượng và việc tải nằm trong phạm vi chi phí đã duyệt. Giữ các nhãn bằng chứng về license và provenance theo phạm vi đã kiểm tra.
2. Kiểm tra kích thước và SHA-256 sau tải, phân tích header safetensors, tensor name/shape, dtype và offset. Giữ quy tắc safetensors-only và không dùng remote code, pickle hay tệp chuyển đổi từ pickle.
3. Xin duyệt riêng trước khi nạp model, thay đổi graph hoặc chạy thử. Dùng ảnh tổng hợp và mask kiểm soát trên runtime được cấp quyền. Chỉ kết luận tương thích Windows/GPU khi có kiểm thử tương ứng. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)

## Đường ngắn nhất qua M1B

1. Giữ phê duyệt tĩnh chỉ cho Comfy-Org Base đã định danh. Nếu chọn Base để chạy, cần duyệt graph nghiên cứu riêng. Graph inpainting chuyên dụng và mặc định production giữ ở cổng hiện tại. Nội dung thử nghiệm chỉ dùng nhân vật trưởng thành hư cấu hoặc mannequin.
2. Xác minh nhóm runtime CPU riêng để mở đường smoke khởi động và health. Tiếp tục thẩm định artifact model theo hồ sơ tải tĩnh ở trên trước khi chạy graph. [Contract engine](COMFYUI_CONTRACT.md)
3. Khi tuyến tải được xác nhận và đủ quyền, dùng phê duyệt đã cấp để tải và kiểm tra tĩnh. Xác minh byte và safetensors header rồi xin duyệt riêng cài/chạy cô lập. Smoke test sớm trên CPU với ảnh tổng hợp chỉ khi khả năng tương thích được xác nhận. Kiểm tra localhost, timeout/cancel, cleanup và output trước khi xin quyền thử Windows 11/GPU.
4. Với GTX 1660 SUPER 6 GB, đối chiếu PyTorch/CUDA, Windows driver và binary chính thức theo cấu hình thật. Chưa xác minh hiệu năng, fit VRAM, native runtime hoặc real inference. Giữ khóa production cho tới khi toàn bộ bằng chứng bắt buộc đạt.
