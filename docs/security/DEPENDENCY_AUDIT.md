# Thẩm định dependency M0

**Ruff Linux · Nguồn, byte thực, kiểm tra tĩnh, cài offline và lint PASS.** Kiểm tra ngày 2026-12-01 dùng PyPI, GitHub Advisory Database và wheel đã duyệt trên Codex Cloud. Foundation và unit test dùng thư viện chuẩn. Ruff chỉ phục vụ lint M0. [Lock](../../requirements-dev.lock) chỉ khóa Ruff cho CPython 3.12 trên Linux x86_64 với glibc từ 2.17. Pytest và artifact Windows vẫn là ứng viên hoãn. [Manifest xác minh](../../security/artifact-manifest.json)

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

Bảng ghi kích thước, ngày đăng theo UTC và SHA-256 kỳ vọng từ PyPI Release JSON và PyPI Simple API. Lượt đối chiếu ứng viên xác nhận tám wheel đều có `yanked=false` và tám tệp văn bản `.whl.metadata` khớp khai báo PEP 658. Chỉ wheel Ruff Linux đã được duyệt tải và đối chiếu byte thực ở bước dưới.

| Wheel | Nền tảng và phạm vi | Ngày UTC | Byte | SHA-256 kỳ vọng | Nguồn |
| --- | --- | --- | ---: | --- | --- |
| `ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl` | Linux x86_64, đã tải và kiểm tra tĩnh | 2026-11-19 | 10645279 | `aa3b08254a732acba246891089a152c47c5733dc36b8ecb76ce8602f8326e5e4` | [PyPI CDN](https://files.pythonhosted.org/packages/be/48/3df7d81249fd69ee6a49519b149fb5d11e13118fd7d0e8d65329a237087b/ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl) |
| `ruff-0.17.6-py3-none-win_amd64.whl` | Windows x64, dự kiến | 2026-11-19 | 10365847 | `9cd2fd9923e9806b8b6b67a3469e2258e84bd4d21e45d5a1a690afdfb9c8e57d` | [PyPI CDN](https://files.pythonhosted.org/packages/4b/9d/18ba9730addfc7554c70d6f171fb8dc2c08e774d9fb2b98e7946ef845c59/ruff-0.17.6-py3-none-win_amd64.whl) |
| `pytest-9.2.0-py3-none-any.whl` | Đa nền tảng, hoãn | 2026-10-27 | 411776 | `07acdcf88ec174f907dc01af70bf52d49b014bbab03faeeade31c96b18c2e588` | [PyPI CDN](https://files.pythonhosted.org/packages/51/39/1f5d8c8877a0fa327db959c19341d4be61660de1ab6b7391f9eb805bcd67/pytest-9.2.0-py3-none-any.whl) |
| `iniconfig-2.3.1-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-10-06 | 7552 | `9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7` | [PyPI CDN](https://files.pythonhosted.org/packages/56/43/4ca9e49d27a1fcf6bece6f6aec0ea46bb9112489b93d4b688fb415457bdb/iniconfig-2.3.1-py3-none-any.whl) |
| `packaging-26.4-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-11-23 | 140049 | `81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2` | [PyPI CDN](https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl) |
| `pluggy-1.7.0-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-10-15 | 27082 | `7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec` | [PyPI CDN](https://files.pythonhosted.org/packages/40/9e/2b38731e0fc536806f16490e1a12d7f0dc2a1235aa8cc07bcc75416a7daa/pluggy-1.7.0-py3-none-any.whl) |
| `pygments-2.21.0-py3-none-any.whl` | Đa nền tảng, phụ thuộc Pytest, hoãn | 2026-08-17 | 1250147 | `2363c69b61c4a97c838da3b130dcd6468f4848992b21a82f2a63ec34377137d9` | [PyPI CDN](https://files.pythonhosted.org/packages/71/46/17f022dd3e953bf20a04a028a21ec746d942f8d2af30fa0f124fa0e6a684/pygments-2.21.0-py3-none-any.whl) |
| `colorama-0.4.6-py2.py3-none-any.whl` | Windows theo marker Pytest, dự kiến | 2022-10-25 | 25335 | `4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6` | [PyPI CDN](https://files.pythonhosted.org/packages/d1/d6/3965ed04c63042e047cb6a3e6ed1a63a35087b6a609aa3a15ed8ac56c221/colorama-0.4.6-py2.py3-none-any.whl) |

PyPI cung cấp bản ghi PEP 740 cho Pytest, iniconfig, packaging và pluggy. Tên artifact, SHA-256 trong bản ghi và danh tính workflow đều khớp thông tin dự kiến. Với Ruff, Pygments và Colorama, PyPI Simple không liệt kê bản ghi provenance cho wheel đã chọn. Đối chiếu dự án, maintainer công khai và checksum PyPI là bằng chứng hiện có cho các gói này. [Pytest](https://pypi.org/integrity/pytest/9.2.0/pytest-9.2.0-py3-none-any.whl/provenance) · [iniconfig](https://pypi.org/integrity/iniconfig/2.3.1/iniconfig-2.3.1-py3-none-any.whl/provenance) · [packaging](https://pypi.org/integrity/packaging/26.4/packaging-26.4-py3-none-any.whl/provenance) · [pluggy](https://pypi.org/integrity/pluggy/1.7.0/pluggy-1.7.0-py3-none-any.whl/provenance)

## Xác minh tệp Ruff Linux

- **PASS — nguồn và hash.** Hai API PyPI đồng nhất về URL HTTPS chính thức, kích thước, SHA-256 và `yanked=false`. Download trả HTTP 200. Byte thực có kích thước 10.645.279 và SHA-256 `aa3b08254a732acba246891089a152c47c5733dc36b8ecb76ce8602f8326e5e4`. Wheel duy nhất nằm trong `/workspace/scratch/lfa-m0-wheelhouse/` ngoài checkout Git. [Chi tiết file trên PyPI](https://pypi.org/project/ruff/0.17.6/#ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl)
- **PASS — cấu trúc và nội dung tĩnh.** Đọc chín mục ZIP trong bộ nhớ, gồm tám mục có hash và kích thước khớp với `RECORD`. Không thấy entry ngoài danh sách, đường dẫn bất thường, symlink, tệp mã hóa hoặc executable thừa. `METADATA` khớp PEP 658, ghi Python ≥3.7, MIT và không có `Requires-Dist`. Tag wheel khớp manylinux x86_64. Ba wrapper Python và LICENSE khớp từng byte với tag upstream. Native binary duy nhất có header ELF64 x86-64. Ghi hash riêng của binary trong manifest để đối chiếu nếu cài. [Nguồn upstream 0.17.6](https://github.com/astral-sh/ruff/tree/0.17.6) · [Manifest](../../security/artifact-manifest.json)
- **PASS — Trusted Publishing do PyPI ghi nhận.** Trang chi tiết của đúng file ghi `Uploaded using Trusted Publishing? Yes`. **NOT VERIFIED — chữ ký và provenance độc lập.** Release JSON ghi `has_sig=false`, PyPI Simple không có provenance và endpoint PyPI Integrity trả 404. Bằng chứng công bố này xác nhận cơ chế upload do registry ghi nhận. Quy trình build và chữ ký vẫn chưa được xác minh độc lập. [Chi tiết file trên PyPI](https://pypi.org/project/ruff/0.17.6/#ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl)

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

**PASS trong phạm vi tra cứu — Ruff và một nhóm crate.** Tra cứu lại theo tên Ruff trong PyPI và GitHub Advisory Database không thấy cảnh báo áp dụng. Wheel có SBOM CycloneDX 1.5 với 330 mục thành phần, gồm 314 `required` và 16 `excluded`. Đối chiếu 27 tên crate `required` với 28 phiên bản, đọc 28 advisory và không thấy pin nào trong nhóm kiểm tra nằm trong dải ảnh hưởng. Ví dụ đã kiểm tra `rkyv 0.8.18`, `regex 1.13.1`, `crossbeam-channel 0.5.15` và `zip 9.5.1`. **NOT VERIFIED** cho toàn bộ đồ thị native và hành vi của binary. [GitHub Advisory Database](https://github.com/advisories?query=ecosystem%3Arust+affects%3Aruff) · [Advisory rkyv](https://github.com/advisories/GHSA-vfvv-c25p-m7mm)

## Phạm vi phê duyệt

1. **Duyệt tải — đã hoàn tất.** Một wheel Ruff 0.17.6 Linux x86_64 đã được tải vào staging ngoài checkout và xác minh theo phạm vi trên.
2. **Duyệt cài và chạy — đã hoàn tất trên cloud.** Chủ sở hữu chấp nhận rủi ro còn lại cho đúng wheel đã xác minh. Phê duyệt giới hạn trong Codex Cloud.
3. **Phạm vi hoãn.** Các gói Pytest và artifact Windows chưa thuộc yêu cầu duyệt hiện tại. Unit test tiếp tục chạy bằng `unittest`. Windows dùng quy trình phê duyệt và xác minh riêng khi đến mốc tương ứng. [Kế hoạch Windows](../INSTALL_WINDOWS.md)

## Cài và chạy trên Codex Cloud

- **PASS — cài offline.** Kiểm tra lại 10.645.279 byte và SHA-256 của wheel ngay trước khi cài. Tạo venv dev quyền thường, ngoài checkout tại `/workspace/scratch/lfa-m0-ruff-venv`. Pip có sẵn trên cloud được dùng với `--python` để cài vào venv, cùng `--no-index --no-deps --require-hashes --only-binary=:all:` và nguồn staging local. Kiểm tra metadata trong venv thấy đúng một distribution là Ruff 0.17.6.
- **PASS — binary sau cài.** SHA-256 `8fb6a01bcc4c3e610aeb445642d4dbd928889bb0aee66aad50bbf9606414757d` khớp cả mục ELF trong wheel lẫn manifest. Gọi trực tiếp binary trong venv để xác nhận `ruff 0.17.6` và chạy `check .`. Ruff báo `All checks passed!` với mã thoát 0. Không cần sửa mã.
- **Giới hạn.** Chữ ký, provenance và toàn bộ đồ thị advisory native vẫn **NOT VERIFIED**. Kết quả thực thi chỉ ghi nhận lần chạy lint đã duyệt trên cloud.
