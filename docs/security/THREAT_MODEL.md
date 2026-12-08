# Threat model

Tài sản cần bảo vệ gồm ảnh/mask, kết quả, cấu hình job, credential, toàn vẹn máy và mã nguồn. Ảnh và metadata đi từ giao diện desktop local qua app tới engine local rồi về thư mục xuất. Các biên tin cậy là upload, app ↔ engine, filesystem, nguồn artifact và GitHub/CI. Loopback vẫn có thể nhận yêu cầu từ tiến trình khác trên máy.

| Rủi ro | Kiểm soát dự kiến | Cách xác minh |
| --- | --- | --- |
| Decode ảnh lỗi, kích thước bất thường, decompression bomb | Giới hạn byte và pixel, kiểm tra định dạng giải mã, xử lý cảnh báo như lỗi, giới hạn job. | Fixture ảnh hỏng, ảnh vượt giới hạn và các trường hợp biên. |
| Tên ảnh/output hoặc symlink trỏ ra ngoài phạm vi | Dùng tên do app tạo, giới hạn thư mục sở hữu, xác minh đường dẫn và từ chối đường dẫn không an toàn. | Test đường dẫn tuyệt đối, traversal, symlink và tên Windows. |
| Ảnh, EXIF, prompt hoặc log bị lộ | Bỏ metadata khi xuất, log tối thiểu, dọn file job, giữ dữ liệu local, không đưa ảnh thật lên cloud. | Kiểm tra metadata, log, thư mục tạm, outbound và file staged. |
| Engine bị lỗi, trả dữ liệu sai phạm vi hoặc treo | Endpoint loopback cố định, không redirect/proxy, xác thực schema, kích thước phản hồi, timeout và cleanup. | Mock contract, response sai, timeout, cancel, phục hồi và kiểm tra listener. |
| Checkpoint, wheel hoặc workflow bị giả mạo | Nguồn chính thức, revision và hash đối chiếu, safetensors, chỉ native nodes, audit dependency và kiểm tra tĩnh trước khi chạy cách ly. | Hồ sơ provenance, checksum/chữ ký, lock, kiểm tra workflow và báo cáo audit. |
| Job cạn RAM/VRAM hoặc ổ đĩa | Batch 1, giới hạn tài nguyên, timeout, dọn file và báo OOM rõ ràng. | Test giới hạn trên cloud và đo VRAM ở M7. |
| Lạm dụng chỉnh sửa ảnh nhạy cảm | Hạn chế preset, từ chối theo chính sách, giữ preset đồ bơi tắt nếu chưa có biện pháp phù hợp. | Fixture tổng hợp và kiểm thử trường hợp từ chối. Rà soát pháp lý trước release. |
| CI chạy mã PR với quyền ghi hoặc secret | GitHub-hosted, quyền đọc tối thiểu, khóa action theo SHA, không cung cấp secret cho PR không tin cậy. | Review YAML và quyền khi triển khai CI. |

Các biện pháp ở đây là yêu cầu thiết kế S0. Trạng thái xác minh từng lớp được ghi ở milestone triển khai. Rủi ro còn lại gồm lỗi native decoder, tiến trình khác cùng tài khoản, nguồn upstream bị xâm phạm và giới hạn đánh giá nội dung.
