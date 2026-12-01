# Đề nghị artifact cho bộ giải mã M2

**Chờ duyệt tải.** Controller và interface ảnh hiện chỉ dùng thư viện chuẩn. Cần decoder để xác minh pixel, chuẩn hóa EXIF, giới hạn kích thước giải mã, căn mask, composite và loại metadata. Kiểm thử controller dùng test doubles.

| Hạng mục | Metadata đã đối chiếu |
| --- | --- |
| Package, publisher và mục đích | Pillow **13.0.0**, dự án Pillow của Steve Landey, Jeffrey A. Clark và cộng đồng phát triển. Dependency runtime dự kiến cho bộ giải mã, không phải công cụ dev. |
| Nguồn | [PyPI release JSON](https://pypi.org/pypi/pillow/13.0.0/json) · [PyPI Simple](https://pypi.org/simple/pillow/) · [Repository](https://github.com/python-pillow/Pillow) |
| Wheel | `pillow-13.0.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` |
| Nền tảng và tương thích | Codex Cloud CPython 3.12 Linux x86_64 glibc. Package yêu cầu Python ≥3.11. PyPI cũng liệt kê wheel CPython 3.14 Windows x64, nằm ngoài cổng này. |
| Kích thước | 7.144.542 byte |
| SHA-256 kỳ vọng | `42d63be3af4f9b951b199b0a9d23365d37ab14687e6d77b74940432c8515c4ca` |
| Giấy phép và phụ thuộc | Metadata ghi MIT-CMU. Không có Python dependency khi bỏ extras. Các codec native kèm wheel vẫn cần kiểm tra. |
| Trạng thái | Hai API PyPI thống nhất và ghi `yanked=false`. PyPI Simple liệt kê provenance, chữ ký và byte wheel chưa được đối chiếu. |

Rà soát ngày 2026-12-01. PyPI Release JSON không trả advisory gắn với pin. Tám advisory gần nhất đã đọc trong GitHub Advisory Database ghi bản vá 13.0.0, gồm lỗi PNG EXIF và libopenjp2 đi kèm. Đây là kết quả theo phạm vi tra cứu. Danh mục native, chữ ký, tệp thực và hành vi decoder vẫn chưa xác minh. [Advisory PNG](https://github.com/advisories/GHSA-g4qv-2jxx-769h) · [Advisory libopenjp2](https://github.com/advisories/GHSA-78g4-xqwv-q3g8)

Cổng tiếp theo chỉ xin tải đúng wheel Linux này vào staging ngoài Git để kiểm tra. Cài/chạy cần phê duyệt riêng sau khi xác minh. [URL artifact chính thức](https://files.pythonhosted.org/packages/e6/99/fdf65cc539e266ab93546c261bdf98411fe165c6e4e13f9dbf597097192b/pillow-13.0.0-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl)
