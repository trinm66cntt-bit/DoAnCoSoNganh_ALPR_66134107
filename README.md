# Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)

- **Học phần:** Đồ án Cơ sở ngành Công nghệ Thông tin — Trường Đại học Nha Trang (NTU)
- **Sinh viên thực hiện:** Nguyễn Minh Trí (MSSV: 66134107 — Lớp: 66.CNTT-3)
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Kho mã nguồn công khai:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- **Kiến trúc:** ASP.NET Core MVC (`AlprWebMvc/`, .NET 10 + EF Core 10 `AppDbContext`) + MS SQL Server (`DB_NhanDienBienSo.sql`, 8 bảng 3NF, 4 chỉ mục B-Tree, 3 Triggers, 47 SP/UDF) + Python 3.11 AI Service (`alpr_ai_service/`, OOP 6 giao diện ABC + ONNX Runtime CPU + FSM TT58/TT24 + Levenshtein DP).

## Các phân hệ đã hoàn thiện & kiểm thử E2E
- **Cơ sở dữ liệu (`DB_NhanDienBienSo.sql`):** 8 bảng đạt chuẩn 3NF, 4 Composite/Filtered B-Tree Index (`O(log D)`), 3 Triggers liên bảng, phân quyền vai trò và 47 Stored Procedures / UDF (gồm hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein`).
- **Dịch vụ nhận diện (`alpr_ai_service/`):** FastAPI + ONNX CPU (`yolo-v9-t-384` + `fast-alpr` `cct-xs-v2`, ~29.6–42.9 ms/ảnh), kiến trúc OOP 6 giao diện ABC, tiền xử lý ảnh, FSM luật biển VN (TT58/2020 & TT24/2023) và Levenshtein DP; PASS 9/9 unit tests; đạt **15/15 (100%, CER 0.00%)** trên 15 ảnh công khai gốc và đã chạy thực nghiệm đối chứng **60 lượt Ablation (4 điều kiện × 4 cấu hình)**.
- **Ứng dụng Web (`AlprWebMvc/`):**
  - Tầng dữ liệu chuẩn hóa **EF Core 10 (`AppDbContext` + `FromSqlRaw` / `ExecuteSqlRawAsync`)** cho toàn bộ 6 danh mục CRUD, đăng nhập và Audit Log (giữ `SqlDataReader` cho các SP đa tập kết quả và thống kê phức hợp).
  - Xác thực **Cookie + SHA-256** và phân quyền **RBAC** (`Admin`, `Guard`, `SecuritySupervisor`).
  - **4 màn hình trọng tâm:** Trực cổng `/GateMonitor` (phím tắt `Alt+1..3`, đo giây sửa tay thật), Tra cứu `/NhatKyVaoRas` (Modal Chi tiết/Audit Log, Tìm mờ Levenshtein `d <= 2`, Xuất CSV UTF-8 theo quyền), `/Dashboard` (Chart.js 24h quá tải, ngưỡng PCCC xe điện, xe quá hạn/bất thường) và `/OcrBenchmark` (chạy live 15 ảnh mẫu có bật/tắt Tiền xử lý & FSM, mặc định che ký tự theo CLO4).
  - **Đủ 6/6 danh mục CRUD chuẩn SP SOT355:** `PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens`.

## Chạy nhanh trên Windows

    .\scripts\start_demo.ps1

Mở trình duyệt tại `http://127.0.0.1:5000` (tài khoản mẫu: `minhtri_admin / 123456`, `baove_ca1 / 12345678`, `an_ninh_pccc / 123456789`).

## Quyền riêng tư (CLO4)
Toàn bộ ảnh minh họa và bảng số liệu công khai trong `reports/` đều đã làm mờ và che biển số xe thật. Tập ảnh gốc (`datasets/`), file nhãn chuẩn và trọng số model nặng (`.onnx`, `.pt`) được loại trừ khỏi Git qua `.gitignore`.
