# Thẩm định metadata dependency UI M3

**Metadata đồ thị PASS · Giấy phép hai gói chưa rõ · Artifact M3 chưa được duyệt.** Đề xuất Gradio 6.32.0 trên CPython 3.12.14, Linux x86_64 glibc 2.41. Kế hoạch này giữ Pillow 13.0.0 đã thẩm định ở M2. Windows và runtime Gradio chưa xác minh. [Danh mục từng wheel, quan hệ dependency, hash, license và nguồn](../security/gradio-candidate-metadata.json) · [Pillow M2](IMAGING_DEPENDENCY.md)

## Đồ thị ứng viên

- Gradio 6.32.0 có license Apache-2.0, yêu cầu Python từ 3.10 và hỗ trợ Pillow từ 8 đến dưới 14. `gradio-client` bị khóa ở 2.7.2 theo upstream. Không chọn extra OAuth hay MCP. `audioop-lts` chỉ có hiệu lực từ Python 3.13, ngoài target này. [Gradio Release JSON](https://pypi.org/pypi/gradio/6.32.0/json)
- Giải marker và ràng buộc phiên bản từ PyPI Release JSON theo platform/ABI đã nêu. Đồ thị hội tụ ở 52 pin ổn định, gồm 51 wheel chưa duyệt và Pillow đã thẩm định. Dung lượng công bố cả đồ thị là 81.723.887 byte, chưa tính venv hoặc dữ liệu giải nén. URL, kích thước và SHA-256 kỳ vọng khớp giữa PyPI Release JSON và PyPI Simple cho cả 52 wheel. Các wheel đã chọn không yanked. [PyPI Simple API](https://docs.pypi.org/api/index-api/)
- PyPI công bố PEP 740 cho 30 wheel. Tên và SHA-256 trong statement khớp metadata đã ghi. Còn 22 wheel không có provenance trên PyPI Simple. Xác minh danh tính bằng chứng mật mã, hash của byte thực và code trong các wheel mới **NOT RUN**.
- Legacy license fields và classifier được ghi theo nguồn. Với `groovy==0.1.2` và `safehttpx==0.1.7`, PyPI ghi classifier MIT và LICENSE ở nhánh mặc định upstream ghi Apache-2.0. Không tìm được LICENSE ở các tag theo đúng hai phiên bản trong lượt kiểm tra này. Chưa có căn cứ chọn license cho hai wheel. [Groovy trên PyPI](https://pypi.org/project/groovy/0.1.2/) · [Groovy upstream LICENSE](https://github.com/gradio-app/groovy/blob/main/LICENSE) · [SafeHTTPX trên PyPI](https://pypi.org/project/safehttpx/0.1.7/) · [SafeHTTPX upstream LICENSE](https://github.com/gradio-app/safehttpx/blob/main/LICENSE)

## Advisory và quyền mạng

- PyPI Release JSON cho các bản đã chọn không ghi lỗ hổng. Đã rà soát 277 advisory duy nhất từ tìm kiếm theo 52 tên package và đối chiếu dải ảnh hưởng trong GitHub Advisory Database. Không thấy dải ảnh hưởng của cùng package chứa pin đã chọn. Kết quả liên đới cho Brotli ghi Scrapy hoặc NuGet. Advisory mang tên HTTPX2 khai báo phạm vi `httpcore2 <2.10.0`; pin ứng viên là 2.17.0. [Scrapy](https://github.com/advisories/GHSA-2qfp-q593-8484) · [NuGet](https://github.com/advisories/GHSA-5v8v-66v8-mwm7) · [HTTPCore2](https://github.com/advisories/GHSA-7mj9-2mp8-4m2p)
- Truy vấn tìm theo `affects:package@version` không được dùng làm căn cứ. Thử với Pytest 9.0.0 không tìm thấy advisory đã biết. Hồ sơ này chỉ bao phủ nguồn và thời điểm đã kiểm tra. Thành phần native trong wheel và frontend bundle chưa audit. [Advisory đối chứng](https://github.com/advisories/GHSA-6w46-j5rx-g56g)
- Đồ thị có Hugging Face Hub và hf-xet qua yêu cầu Gradio. Cũng có OpenTelemetry API qua FastAPI. Không có OpenTelemetry SDK trong đồ thị. Cần kiểm chứng offline với bind loopback, tắt share/analytics, kiểm tra trình duyệt và server ở runtime được phê duyệt. Metadata package chưa xác nhận hành vi mạng.

## Cổng tải và chạy

Làm rõ giấy phép Groovy và SafeHTTPX từ nguồn bất biến hoặc tài liệu cho đúng bản phân phối. Trình danh sách wheel đủ điều kiện để chủ sở hữu quyết định. Nếu phải thẩm định LICENSE trong wheel thì xin duyệt tải riêng cho đúng tệp ở trạng thái cách ly trước khi kiểm tra. Duyệt tải và duyệt cài/chạy là hai bước riêng. Chưa tạo lock cài đặt M3, chưa tải hoặc chạy 51 wheel mới. [Quy trình artifact](security/ARTIFACT_VERIFICATION.md)
