# M1B · Khắc phục oneMKL trong PyTorch CPU

Tiếp tục từ `218f6f7`. Giữ Diffusers làm ứng viên ưu tiên cho ảnh tĩnh và ComfyUI làm phương án dự phòng. [Lock ứng viên Conda Forge](../security/pytorch-cpu-conda.candidate.json)

| Phương án | Bằng chứng ngày 2026-12-08 |
| --- | --- |
| A · Wheel PyTorch CPU chính thức | **AFFECTED** bởi CVE-2025-31948. Wheel 2.15.0+cpu đã kiểm tra ở checkpoint trước nhúng oneMKL 2024.2. Intel ghi nhận tác động từ chối dịch vụ, CVSS 4.0 là 4.8 Medium và CVSS 3.1 là 3.3 Low. Bản vá từ oneMKL 2025.2. Index Linux x86-64 cho CPython 3.12 chưa có wheel thay thế đã xác minh. [Intel advisory](https://www.intel.com/content/www/us/en/security-center/advisory/intel-sa-01366.html) · [PyTorch CPU index](https://download.pytorch.org/whl/cpu/torch/) |
| B · Conda Forge CPU generic | Đã đối chiếu riêng `pytorch` và `libtorch` 2.15.0 với Anaconda và repodata. Recipe khớp commit feedstock đã xác thực và lượt build tương ứng. ELF LibTorch cần `libblas.so.3`, `libcblas.so.3` và `liblapack.so.3`. Cả ba tên link đến `libopenblasp-r0.3.34.so` trong lock. Trạng thái **UNDER_INVESTIGATION** cho đến khi audit và kiểm tra thư viện đã nạp. [Feedstock](https://github.com/conda-forge/pytorch-cpu-feedstock/tree/57c14f00de1113816e57cd23ed9c03ab10592e03) · [Build](https://github.com/conda-forge/pytorch-cpu-feedstock/actions/runs/46493982347) |
| C · Build upstream | Ghi nhận digest do GitHub công bố cho source tarball 2.15.0. Recipe generic cung cấp cấu hình `BLAS=OpenBLAS`. Dành build source cho trường hợp B bị chặn. [PyTorch release](https://github.com/pytorch/pytorch/releases/tag/v2.15.0) · [CMake upstream](https://github.com/pytorch/pytorch/blob/v2.15.0/cmake/Dependencies.cmake) |

Libsolv chạy offline trên repodata chính thức, có pin CPU generic, Python 3.12, OpenBLAS OpenMP và `nomkl`. Đã replay được cùng 59 gói khi solver chỉ nhận các record đã khóa. Cả 59 archive khớp size và SHA-256. Đã kiểm tra hash của các file thường trong `info/paths.json`, đường dẫn symlink và nhận diện 280 file ELF. Các file yêu cầu thay prefix khi cài cần qua cơ chế cài đặt Conda đã thẩm định. [Lock và provenance](../security/pytorch-cpu-conda.candidate.json)

M1B đang **BLOCKED**. Còn chờ đối chiếu advisory của native closure, kiểm tra thư viện nạp lúc chạy, tương thích với wheel đã build và kiểm thử Diffusers. Hồi quy Cloud với Pillow đã build chạy 70 unit test và 12 test imaging, kết quả **81 PASS, 1 SKIP Windows-only**. Ruff và hai smoke cấu hình đạt.
