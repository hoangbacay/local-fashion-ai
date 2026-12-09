# local-fashion-ai
Thay đồ xxx

## Foundation V0.1.0 — đang phát triển

Từ thư mục gốc, kiểm tra cấu hình và chạy unit tests bằng Python đã có sẵn trên Codex Cloud.

```sh
PYTHONPATH=src python3 -B -m local_fashion_ai
PYTHONPATH=src python3 -B -m unittest discover -s tests/unit -v
```

Lệnh đầu chỉ kiểm tra cấu hình và trả mã 0 khi hợp lệ hoặc 2 khi có giá trị sai.
`LFA_ENGINE_PORT` mặc định là `8188` và chỉ thay đổi port của `127.0.0.1`.
`LFA_LOG_LEVEL` mặc định là `INFO` và nhận `DEBUG`, `INFO`, `WARNING`, `ERROR` hoặc `CRITICAL`.

M0 dùng `unittest` cho bộ test hiện tại. Sau khi Ruff được phê duyệt, cài và xác minh, chạy `check .` bằng [binary Ruff trong venv dev](docs/security/DEPENDENCY_AUDIT.md#cài-và-chạy-trên-codex-cloud).
Xem [tình trạng milestone](docs/PROJECT_STATUS.md) và [đánh giá tương thích Python](docs/PYTHON_COMPATIBILITY.md).

Hồ sơ Cloud CPU có cách chạy Diffusers với runtime và model đã xác minh. [Cloud Release Candidate](docs/M6_CLOUD_RC.md)

Hồ sơ M7 ghi tập artifact Windows, Security Gate và quy trình triển khai offline sau phê duyệt. [Chuẩn bị Windows](docs/M7_PREPARATION.md)
