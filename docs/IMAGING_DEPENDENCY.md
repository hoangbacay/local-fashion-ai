# Đề nghị artifact cho bộ giải mã M2

**Đã xác minh tĩnh và kiểm thử offline trên Codex Cloud.** Controller và interface ảnh hiện chỉ dùng thư viện chuẩn. Cần decoder để xác minh pixel, chuẩn hóa EXIF, giới hạn kích thước giải mã, căn mask, composite và loại metadata. Kiểm thử controller dùng test doubles.

| Hạng mục | Metadata đã đối chiếu |
| --- | --- |
| Package, publisher và mục đích | Pillow **13.0.0**, dự án Pillow của Steve Landey, Jeffrey A. Clark và cộng đồng phát triển. Dependency runtime dự kiến cho bộ giải mã, không phải công cụ dev. |
| Nguồn | [PyPI release JSON](https://pypi.org/pypi/pillow/13.0.0/json) · [PyPI Simple](https://pypi.org/simple/pillow/) · [Repository](https://github.com/python-pillow/Pillow) |
| Wheel | `pillow-13.0.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` |
| Nền tảng và tương thích | Codex Cloud CPython 3.12 Linux x86_64 glibc. Package yêu cầu Python ≥3.11. PyPI cũng liệt kê wheel CPython 3.14 Windows x64, nằm ngoài cổng này. |
| Kích thước | 7.144.542 byte |
| SHA-256 kỳ vọng | `42d63be3af4f9b951b199b0a9d23365d37ab14687e6d77b74940432c8515c4ca` |
| Giấy phép và phụ thuộc | Metadata ghi MIT-CMU. Không có Python dependency khi bỏ extras. Các codec native kèm wheel vẫn cần kiểm tra. |
| Trạng thái | Hai API PyPI thống nhất và ghi `yanked=false`. Hash byte thực đã khớp. PyPI có attestation, chuỗi tin cậy đầy đủ chưa xác minh. |

Rà soát ngày 2026-12-01. PyPI Release JSON không trả advisory gắn với pin. Tám advisory gần nhất đã đọc trong GitHub Advisory Database ghi bản vá 13.0.0, gồm lỗi PNG EXIF và libopenjp2 đi kèm. Đây là kết quả theo phạm vi tra cứu. Xem phạm vi xác minh tĩnh bên dưới. Hành vi decoder vẫn chưa xác minh. [Advisory PNG](https://github.com/advisories/GHSA-g4qv-2jxx-769h) · [Advisory libopenjp2](https://github.com/advisories/GHSA-78g4-xqwv-q3g8)

Wheel nằm ở staging ngoài checkout. Cài và chạy đã được duyệt cho Codex Cloud, với hash khóa riêng. [Lock imaging](../requirements-imaging.lock) [URL artifact chính thức](https://files.pythonhosted.org/packages/e6/99/fdf65cc539e266ab93546c261bdf98411fe165c6e4e13f9dbf597097192b/pillow-13.0.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl)

## Kết quả xác minh wheel

- **PASS metadata và byte thực.** PyPI ghi ngày đăng 2026-10-16 UTC, Trusted Publishing, `yanked=false` và commit `293218ad059d994baf1777d882911bed6a49704a`. SHA-256 trên 7.144.542 byte thực khớp bảng. [Manifest](../security/artifact-manifest.json)
- **PASS cấu trúc.** 144 mục ZIP, 138 hash và kích thước RECORD khớp. METADATA khớp PEP 658. LICENSE có nguyên văn MIT-CMU upstream và các notice native bổ sung theo recipe build. Không thấy đường dẫn bất thường, symlink hoặc tệp .pth. [Recipe build](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/.github/workflows/wheels-dependencies.sh)
- **Provenance NOT VERIFIED đầy đủ.** Attestation ghi `wheels.yml`, môi trường `release-pypi` và subject trùng tên/hash. OpenSSL xác nhận chữ ký DSSE bằng khóa của chứng thư đi kèm. Chuỗi chứng thư tin cậy và Rekor chưa xác minh. [Attestation](https://pypi.org/integrity/pillow/13.0.0/pillow-13.0.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl/provenance)
- **PASS kiểm kê tĩnh native.** Hai SBOM nhúng, 8 module và 18 thư viện ELF x86_64. `readelf` kiểm tra header, DT_NEEDED và đường dẫn tương đối `$ORIGIN` trong bộ nhớ. JPEG, WebP, AVIF, TIFF, PNG và JPEG2000 có thành phần native. ELF tham chiếu `libz.so.1` từ hệ thống. Thư viện được nạp thực tế **NOT RUN**.
- **Advisory theo phạm vi.** Các advisory Pillow JPEG/PNG/APNG đã đọc được vá ở 13.0.0. Advisory libpng đã đọc ảnh hưởng đến 1.6.35, wheel chứa 1.6.58. Recipe OpenJPEG 2.5.4 áp dụng bản vá OSV-2025-219. Truy vấn tên libjpeg-turbo, libwebp và libtiff chưa thấy mục áp dụng. Toàn bộ advisory native **NOT VERIFIED**. [libpng](https://github.com/advisories/GHSA-qwwr-qc2p-6283) · [OpenJPEG](https://github.com/python-pillow/Pillow/blob/293218ad059d994baf1777d882911bed6a49704a/depends/install_openjpeg.sh)

## Contract bộ giải mã M2

- Nhận bytes local và giới hạn định dạng ngay tại `Image.open(..., formats=("PNG", "JPEG", "WEBP"))`. Xác nhận định dạng phát hiện. Từ chối TIFF, GIF, EPS, PDF, JPEG2000 và các định dạng ngoài danh sách. Chỉ nhận bytes, không dùng URL hoặc đường dẫn từ người dùng.
- Guard stdlib kiểm tra khung tệp, dung lượng, kích thước khai báo và tín hiệu animation trước decode. Decoder vẫn phải giới hạn pixel và peak RAM, chuyển `DecompressionBombWarning` thành lỗi, xác minh một frame, từ chối ảnh cắt cụt và hoàn tất decode trong worker có giới hạn thời gian/tài nguyên. Tính peak RAM gồm RGBA, mask và các buffer tạm.
- Áp EXIF orientation, căn mask trắng chỉnh sửa/đen giữ nguyên, composite pixel gốc ngoài mask. Tạo PNG mới và loại metadata nguồn, giữ bytes nguồn bất biến.
- Chỉ dùng dữ liệu tổng hợp. Decoder và so sánh pixel ngoài mask đã kiểm thử bằng fixture tổng hợp trên cloud. Worker triển khai Windows và hành vi native ngoài phạm vi whitelist vẫn chưa xác minh.

## Kiểm thử cloud đã duyệt

Cài đúng wheel vào venv ngoài Git bằng `--no-index --no-deps --require-hashes`. Đối chiếu 138 tệp đã cài với wheel và chạy `PIL.__version__` trong tiến trình cô lập mạng. Bản sao dùng kiểm thử chứa source và fixture tổng hợp, không có checkout Git hoặc credential truyền vào. Linux network namespace riêng và seccomp từ chối socket sau exec. Giới hạn phiên kiểm thử gồm 1 GiB không gian địa chỉ, 75 giây CPU và timeout bên ngoài 85 giây. Không xác nhận cách ly filesystem bổ sung, runtime Windows hoặc khả năng lặp lại các giới hạn đó khi triển khai sản phẩm.

Giới hạn đầu vào 16 MiB, cạnh 8.192 pixel, tối đa 16.777.216 pixel khai báo và ngân sách ảnh chuẩn hóa 64 MiB trước load. Đã kiểm thử allowlist thật, cảnh báo bomb thành lỗi, ảnh cắt cụt/đa khung, EXIF, mask, mất metadata và giữ từng pixel ngoài mask. Không có tệp riêng tư, model hoặc ComfyUI runtime.

Tái rà soát advisory trước cài: CVE-2026-75466 ở API công cụ TurboJPEG đọc PNG; hai symbol bị ảnh hưởng không có trong libjpeg đi kèm. CVE-2026-107080 thuộc encoder JPEG2000. Các advisory TIFF đã đọc thuộc codec hoặc công cụ ngoài whitelist. Bản kiểm thử chỉ mở PNG/JPEG/WebP và xuất PNG. Kết quả vẫn giới hạn, không suy ra toàn bộ native stack an toàn.
