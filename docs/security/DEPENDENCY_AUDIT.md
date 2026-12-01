# Thẩm định dependency M0

**Metadata PASS · Artifact NOT VERIFIED · Cài đặt NOT RUN.** Lần kiểm tra lại ngày 2026-12-01 dùng PyPI và GitHub Advisory Database trên mạng cloud hiện có. Foundation và unit test dùng thư viện chuẩn. Ruff là công cụ ngoài duy nhất cần cho lint M0. [Lock đề xuất](../../requirements-dev.lock) chỉ khóa wheel Ruff cho CPython 3.12 trên Linux x86_64 với glibc từ 2.17. Pytest và artifact Windows được giữ trong hồ sơ để cân nhắc sau.

## Gói đề xuất

| Thành phần | Nhà phát hành / dự án | Giấy phép công bố | Python theo metadata | Vai trò | Nguồn |
| --- | --- | --- | --- | --- | --- |
| Pytest 9.2.0 | pytest-dev | MIT | ≥3.10 | Chạy unit test. Bản này mới hơn bản vá 9.0.3. | [PyPI](https://pypi.org/project/pytest/9.2.0/), [pytest-dev/pytest](https://github.com/pytest-dev/pytest) |
| Ruff 0.17.6 | Astral, tài khoản PyPI `astral-bot` | MIT | ≥3.7 | Lint từ wheel chính thức. Không khai báo dependency Python. | [PyPI](https://pypi.org/project/ruff/0.17.6/), [astral-sh/ruff](https://github.com/astral-sh/ruff), [release](https://github.com/astral-sh/ruff/releases/tag/0.17.6) |
| iniconfig 2.3.1 | pytest-dev | MIT | ≥3.10 | Phụ thuộc Pytest `>=2`, đọc cấu hình INI. | [PyPI](https://pypi.org/project/iniconfig/2.3.1/), [pytest-dev/iniconfig](https://github.com/pytest-dev/iniconfig) |
| packaging 26.4 | PyPA | Apache-2.0 OR BSD-2-Clause | ≥3.10 | Phụ thuộc Pytest `>=24`, xử lý version và specifier. | [PyPI](https://pypi.org/project/packaging/26.4/), [pypa/packaging](https://github.com/pypa/packaging) |
| pluggy 1.7.0 | pytest-dev | MIT | ≥3.10 | Phụ thuộc Pytest `>=1.6,<2`, hỗ trợ hook. | [PyPI](https://pypi.org/project/pluggy/1.7.0/), [pytest-dev/pluggy](https://github.com/pytest-dev/pluggy), [LICENSE 1.7.0](https://raw.githubusercontent.com/pytest-dev/pluggy/1.7.0/LICENSE) |
| Pygments 2.21.0 | Nhóm Pygments, metadata chỉ định Matthäus G. Chajdas là maintainer | BSD-2-Clause | ≥3.9 | Phụ thuộc Pytest `>=2.15`, tô màu output. Bản này mới hơn bản vá 2.20.0. | [PyPI](https://pypi.org/project/Pygments/2.21.0/), [pygments/pygments](https://github.com/pygments/pygments) |
| Colorama 0.4.6 | Dự án Colorama của Jonathan Hartley, tài khoản PyPI `tartley` và `wiggin15` | BSD-3-Clause | ≥2.7, loại trừ 3.0–3.6 | Phụ thuộc Pytest `>=0.4` trên `sys_platform == "win32"`, hỗ trợ màu terminal. | [PyPI](https://pypi.org/project/colorama/0.4.6/), [tartley/colorama](https://github.com/tartley/colorama), [LICENSE 0.4.6](https://raw.githubusercontent.com/tartley/colorama/0.4.6/LICENSE.txt) |

Metadata của pluggy dùng trường `License: MIT` cũ. Colorama chỉ khai báo classifier BSD. Đã đối chiếu văn bản LICENSE của hai tag tương ứng để xác nhận MIT và BSD-3-Clause.

Cloud có CPython 3.12.14, x86_64 và glibc 2.41. Wheel Ruff Linux tương thích theo metadata với cấu hình này. Đã đối chiếu marker, ràng buộc phiên bản và wheel tag của nhóm ứng viên Pytest cho CPython 3.11 và 3.12 trên Linux x86_64 và Windows x64. Pytest cần thêm bốn gói trên Linux và năm gói trên Windows. `exceptiongroup` và `tomli` của Pytest chỉ dùng với Python dưới 3.11. Các extra của Pytest và Pygments nằm ngoài phạm vi. `iniconfig`, `packaging`, `pluggy` và `colorama` không khai báo phụ thuộc tiếp theo.

## Artifact ứng viên

Bảng ghi kích thước, ngày đăng theo UTC và SHA-256 kỳ vọng từ PyPI Release JSON, đối chiếu cùng PyPI Simple API. Tám wheel đều có trạng thái `yanked=false`. Hash của cả tám tệp văn bản `.whl.metadata` cũng khớp khai báo PEP 658 trên PyPI Simple. Việc kiểm tra chỉ đọc metadata qua HTTPS. Wheel chưa tải, hash của tệp thực và chữ ký mật mã chưa xác minh.

| Wheel | Nền tảng và phạm vi | Ngày UTC | Byte | SHA-256 kỳ vọng | Nguồn |
| --- | --- | --- | ---: | --- | --- |
| `ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` | Linux x86_64, đề nghị duyệt cho lint M0 | 2026-11-19 | 10645279 | `aa3b08254a732acba246891089a152c47c5733dc36b8ecb76ce8602f8326e5e4` | [PyPI CDN](https://files.pythonhosted.org/packages/be/48/3df7d81249fd69ee6a49519b149fb5d11e13118fd7d0e8d65329a237087b/ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl) |
| `ruff-0.17.6-py3-none-win_amd64.whl` | Windows x64, dự kiến | 2026-11-19 | 10365847 | `9cd2fd9923e9806b8b6b67a3469e2258e84bd4d21e45d5a1a690afdfb9c8e57d` | [PyPI CDN](https://files.pythonhosted.org/packages/4b/9d/18ba9730addfc7554c70d6f171fb8dc2c08e774d9fb2b98e7946ef845c59/ruff-0.17.6-py3-none-win_amd64.whl) |
| `pytest-9.2.0-py3-none-any.whl` | Đa nền tảng, hoãn | 2026-10-27 | 411776 | `07acdcf88ec174f907dc01af70bf52d49b014bbab03faeeade31c96b18c2e588` | [PyPI CDN](https://files.pythonhosted.org/packages/51/39/1f5d8c8877a0fa327db959c19341d4be61660de1ab6b7391f9eb805bcd67/pytest-9.2.0-py3-none-any.whl) |
| `iniconfig-2.3.1-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-10-06 | 7552 | `9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7` | [PyPI CDN](https://files.pythonhosted.org/packages/56/43/4ca9e49d27a1fcf6bece6f6aec0ea46bb9112489b93d4b688fb415457bdb/iniconfig-2.3.1-py3-none-any.whl) |
| `packaging-26.4-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-11-23 | 140049 | `81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2` | [PyPI CDN](https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl) |
| `pluggy-1.7.0-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-10-15 | 27082 | `7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec` | [PyPI CDN](https://files.pythonhosted.org/packages/40/9e/2b38731e0fc536806f16490e1a12d7f0dc2a1235aa8cc07bcc75416a7daa/pluggy-1.7.0-py3-none-any.whl) |
| `pygments-2.21.0-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-08-17 | 1250147 | `2363c69b61c4a97c838da3b130dcd6468f4848992b21a82f2a63ec34377137d9` | [PyPI CDN](https://files.pythonhosted.org/packages/71/46/17f022dd3e953bf20a04a028a21ec746d942f8d2af30fa0f124fa0e6a684/pygments-2.21.0-py3-none-any.whl) |
| `colorama-0.4.6-py2.py3-none-any.whl` | Windows theo marker Pytest, dự kiến | 2022-10-25 | 25335 | `4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6` | [PyPI CDN](https://files.pythonhosted.org/packages/d1/d6/3965ed04c63042e047cb6a3e6ed1a63a35087b6a609aa3a15ed8ac56c221/colorama-0.4.6-py2.py3-none-any.whl) |

PyPI cung cấp bản ghi PEP 740 cho Pytest, iniconfig, packaging và pluggy. Tên artifact, SHA-256 trong bản ghi và danh tính workflow đều khớp thông tin dự kiến. Với Ruff, Pygments và Colorama, PyPI Simple không liệt kê bản ghi provenance cho wheel đã chọn. Đối chiếu dự án, maintainer công khai và checksum PyPI là bằng chứng hiện có cho các gói này. [Pytest](https://pypi.org/integrity/pytest/9.2.0/pytest-9.2.0-py3-none-any.whl/provenance) · [iniconfig](https://pypi.org/integrity/iniconfig/2.3.1/iniconfig-2.3.1-py3-none-any.whl/provenance) · [packaging](https://pypi.org/integrity/packaging/26.4/packaging-26.4-py3-none-any.whl/provenance) · [pluggy](https://pypi.org/integrity/pluggy/1.7.0/pluggy-1.7.0-py3-none-any.whl/provenance)

## Lỗ hổng đã công bố

PyPI Release JSON trả danh sách `vulnerabilities` rỗng cho cả bảy pin. GitHub Advisory Database cho các kết quả sau. Các phiên bản đề xuất nằm ngoài dải bị ảnh hưởng trong các bản ghi đã đối chiếu.

| Gói | Advisory đã rà soát | Dải ảnh hưởng | Bản vá |
| --- | --- | --- | --- |
| Pytest | [CVE-2025-71176](https://github.com/advisories/GHSA-6w46-j5rx-g56g) | <9.0.3 | 9.0.3 |
| Pygments | [CVE-2026-4539](https://github.com/advisories/GHSA-5239-wwwm-4pmq) | <2.20.0 | 2.20.0 |
| Pygments | [CVE-2022-40896](https://github.com/advisories/GHSA-mrwq-x4v8-fh7p) | <2.15.0 | 2.15.0 |
| Pygments | [CVE-2021-20270](https://github.com/advisories/GHSA-9w8r-397f-prfh), [CVE-2021-27291](https://github.com/advisories/GHSA-pq64-v7f5-gqh8) | ≥1.5 và <2.7.4, ≥1.1 và <2.7.4 | 2.7.4 |
| Pygments | [CVE-2015-8557](https://github.com/advisories/GHSA-fff8-4w9p-7v76) | ≥1.2.2 và <2.1 | 2.1 |

Tìm kiếm từng package tên chính xác trên GitHub Advisory Database không trả kết quả cho [Ruff](https://github.com/advisories?query=ecosystem%3Apip+affects%3Aruff), [iniconfig](https://github.com/advisories?query=ecosystem%3Apip+affects%3Ainiconfig), [packaging](https://github.com/advisories?query=ecosystem%3Apip+affects%3Apackaging), [pluggy](https://github.com/advisories?query=ecosystem%3Apip+affects%3Apluggy) và [Colorama](https://github.com/advisories?query=ecosystem%3Apip+affects%3Acolorama). Đây là kết quả tra cứu theo thời điểm. Quy trình audit cài đặt và rà soát các thành phần đóng gói trong wheel còn **NOT RUN**.

Truy vấn tên Ruff trong hệ Rust cũng không trả kết quả, nhưng không bao phủ các crate được liên kết vào native binary. Không thấy SBOM trong danh sách asset GitHub của release 0.17.6. Do chưa có danh mục thành phần chính xác của wheel, advisory dành cho các crate trong binary vẫn **NOT VERIFIED**. [GitHub Advisory Database](https://github.com/advisories?query=ecosystem%3Arust+affects%3Aruff) · [Release assets](https://github.com/astral-sh/ruff/releases/expanded_assets/0.17.6)

## Phạm vi phê duyệt

1. **Duyệt tải.** Một wheel Ruff 0.17.6 Linux x86_64 trong bảng cho cloud CPython 3.12. Sau khi tải vào `wheelhouse/`, đối chiếu kích thước và SHA-256, kiểm tra nội dung và chữ ký nếu có trước khi xin duyệt bước tiếp theo.
2. **Duyệt cài và chạy.** Sau xác minh tệp, xin duyệt riêng để cài vào venv quyền thường trong workspace bằng `python -m pip install --no-index --find-links wheelhouse --only-binary=:all: --require-hashes --no-deps -r requirements-dev.lock` rồi chạy `python -m ruff check .`. Các lệnh cài và lint chưa chạy.
3. **Phạm vi hoãn.** Các gói Pytest và artifact Windows chưa thuộc yêu cầu duyệt hiện tại. Unit test tiếp tục chạy bằng `unittest`. Windows dùng quy trình phê duyệt và xác minh riêng khi đến mốc tương ứng. [Kế hoạch Windows](../INSTALL_WINDOWS.md)
