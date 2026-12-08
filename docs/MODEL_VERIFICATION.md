# Xác minh model SD 1.5 theo V3.3

> Cập nhật ngày 2026-12-08 về model, mạng và quyết định runtime. [Bằng chứng khôi phục V4.0](M1B_CLOUD_RECOVERY.md)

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

**Ứng viên ưu tiên theo V4.0** là checkpoint Comfy-Org Base tại revision đã khóa. Bằng chứng con trỏ, quan hệ slug, digest đối chiếu và khai báo giấy phép đáp ứng phần nhận diện và rà soát điều khoản tại staging. Tải và kiểm tra tĩnh **PASS** trên revision Cloud mới. [URL ứng viên tại revision](https://huggingface.co/Comfy-Org/stable-diffusion-1.5/resolve/c36740b77a55ec396ace7c8c26589cdf2b4bc3da/v1-5-pruned-emaonly.safetensors) · [URL slug cũ được Comfy-Org ghim](https://huggingface.co/Comfy-Org/stable-diffusion-v1-5-archive/resolve/c36740b77a55ec396ace7c8c26589cdf2b4bc3da/v1-5-pruned-emaonly.safetensors)

- **Host khởi đầu đã biết** là `huggingface.co` qua HTTPS cổng 443, giới hạn ở đường dẫn `/resolve/` của đúng artifact và revision trên. Kiểm tra ngày 2026-12-07 xác nhận policy Restricted đang được thực thi và host này vẫn ngoài allowlist hiệu lực.
- **HEAD bị chặn tại máy đang chạy.** Codex thấy revision cấu hình đã xuất bản mới hơn revision của instance hiện hành. Policy trên instance vẫn Restricted và không có `huggingface.co`. Kiểm tra đúng URL bằng HEAD không theo redirect trả `CONNECT 403` tại proxy, chưa nhận phản hồi HTTP của Hub. CDN **NOT VERIFIED**. Áp dụng revision đã xuất bản cho tác vụ nếu giao diện hỗ trợ. Nếu cần tác vụ mới, dùng checkpoint Git và kiểm tra lại staging trước khi tải lại artifact. Chỉ ghi hostname khi phát hiện redirect, giữ HTTPS và kiểm tra từng hop theo allowlist.
- **Staging sẵn sàng.** `/workspace/scratch/lfa-m1b-model` ngoài Git, quyền `0700`, trống và còn khoảng 58,7 GiB tại lần đo ngày 2026-12-07. Cùng workspace đã giữ Git source ComfyUI và các wheel qua các phiên. Đã kiểm tra lại Git tree và `git fsck --strict`, băm lại đủ 79 wheel M1B và Pillow Linux tái sử dụng. Đây là bằng chứng lưu giữ trong workspace hiện hành. Chưa xác minh lưu giữ khi thay hoặc tái tạo môi trường.
- **Sau khi đủ điều kiện tải**, đối chiếu 4.265.146.304 byte và SHA-256 cả tệp. Đọc độ dài header little-endian có giới hạn và JSON metadata, kiểm tra dtype, shape và vùng byte tương ứng. Từ chối key trùng, offsets ngoài payload hoặc tensor chồng lấn. Dùng số kênh đầu vào trong shape của `input_blocks.0.0.weight` nếu nhận diện được key, kết hợp nhóm keys UNet, VAE và text encoder để phân loại kiến trúc tĩnh. Sau khi hoàn tất thì báo chủ sở hữu thu hồi host tạm. Nạp model và chạy inference trên Cloud chỉ sau khi model, graph và runtime qua cổng V4.0. [Model detection tại pin ComfyUI](https://github.com/Comfy-Org/ComfyUI/blob/4ff9e8438fef74e5953a852e9ce22b738f0c837a/comfy/model_detection.py#L1257-L1275)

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
| `ARTIFACT_HASH_VERIFIED` | **PASS**. Tệp local khớp SHA-256 và kích thước đã ghim. Kiểm tra safetensors nhận 1.145 tensor và UNet 4 kênh. |
| `SOURCE_PROVENANCE_VERIFIED` | **PARTIAL**. Nguồn Comfy-Org, dấu vết RunwayML và con trỏ tại revision thống nhất digest kỳ vọng. Chữ ký và danh tính người ký chưa được xác minh độc lập. Bytes thực đã khớp hash. Nguồn gốc đầy đủ và chữ ký vẫn cần bằng chứng độc lập. |
| `RUNTIME_VERIFIED` | **NOT VERIFIED**. Chưa nạp checkpoint trên ComfyUI thật. |
| `GPU_INFERENCE_VERIFIED` | **NOT VERIFIED**. Chưa thử inference trên Windows 11 hoặc GTX 1660 SUPER 6 GB. |

## Điều kiện mở cổng model V4.0

1. Tự tải đúng artifact khi toàn bộ tuyến HTTPS thuộc allowlist, staging đủ dung lượng và việc tải nằm trong phạm vi chi phí hiện có. Revision Cloud mới đã truy cập được `huggingface.co` và xác minh host chuyển hướng `us.aws.cdn.hf.co`. Hồ sơ license và provenance giữ bằng chứng theo phạm vi đã kiểm tra.
2. Dùng trình kiểm tra Python chuẩn bên dưới trên tệp local sau khi tải. Trình kiểm tra băm luồng, giới hạn header 8 MiB cho profile SD, kiểm tra kiểu tensor và vùng payload, báo dấu hiệu UNet/VAE/text encoder. Kết quả cấu trúc chỉ là một phần của cổng model.
3. Khi cả model, graph và runtime đạt cổng tự động V4.0, chạy thử cách ly ở Cloud với ảnh và mask tổng hợp. Windows 11 và GPU mục tiêu vẫn cần duyệt triển khai PC và kiểm thử thực tế. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)

```sh
PYTHONPATH=src python3 -B -m local_fashion_ai.model_verification \
  /workspace/scratch/lfa-m1b-model/v1-5-pruned-emaonly.safetensors \
  --size 4265146304 \
  --sha256 6ce0161689b3853acaa03779ec93eafe75a02f4ced659bee03f50797806fa2fa
```

## Đường ngắn nhất qua M1B

1. Ưu tiên đúng Comfy-Org Base đã định danh. Chọn graph masked img2img theo kiến trúc đã xác minh. Nội dung thử nghiệm chỉ dùng nhân vật trưởng thành hư cấu hoặc mannequin.
2. Xác minh nhóm runtime CPU riêng để mở đường smoke khởi động và health. Tiếp tục thẩm định artifact model theo hồ sơ tải tĩnh ở trên trước khi chạy graph. [Contract engine](COMFYUI_CONTRACT.md)
3. Khi model và runtime qua cổng V4.0, chạy smoke sớm trên CPU với ảnh tổng hợp. Kiểm tra localhost, timeout/cancel, cleanup và output trước khi xin quyền thử Windows 11/GPU.
4. Với GTX 1660 SUPER 6 GB, đối chiếu PyTorch/CUDA, Windows driver và binary chính thức theo cấu hình thật. Chưa xác minh hiệu năng, fit VRAM, native runtime hoặc real inference. Giữ khóa production cho tới khi toàn bộ bằng chứng bắt buộc đạt.
