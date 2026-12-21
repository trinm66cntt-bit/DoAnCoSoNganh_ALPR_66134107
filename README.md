# Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)

- **Học phần:** Đồ án Cơ sở ngành Công nghệ Thông tin - Trường Đại học Nha Trang (NTU)
- **Sinh viên thực hiện:** Nguyễn Minh Trí (MSSV: 66134107 - Lớp: 66.CNTT-3)
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Kho mã nguồn công khai:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- **Kiến trúc tổng thể:** ASP.NET Core MVC (`AlprWebMvc/`, `.NET 10` + Entity Framework Core 10 `AppDbContext`) + MS SQL Server (`DB_NhanDienBienSo.sql`, 8 bảng 3NF/BCNF, 4 chỉ mục B-Tree, 3 Triggers, 47 SP + 3 UDF) + Python 3.11 AI Service (`alpr_ai_service/`, OOP 6 giao diện `ABC` + ONNX Runtime CPU + FSM TT58/TT24 + Levenshtein DP).

## 1. Các phân hệ đã hoàn thiện & kiểm thử E2E

- **Cơ sở dữ liệu (`DB_NhanDienBienSo.sql`):** 8 bảng đạt chuẩn 3NF và BCNF, 4 Composite/Filtered B-Tree Index (`O(log D)`), 3 Triggers liên bảng, phân quyền RBAC (`Role_QuanTriVien`, `Role_NhanVienTrucCong`) và 47 Stored Procedures + 3 UDF (gồm hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein`).
- **Dịch vụ nhận diện (`alpr_ai_service/`):** FastAPI + ONNX CPU (`yolo-v9-t-384` + `fast-alpr` `cct-xs-v2`, độ trễ trung bình 29.6 - 52.0 ms/ảnh), kiến trúc OOP 6 giao diện `ABC` vận hành đầy đủ trong cả luồng ảnh tĩnh (`POST /api/v1/recognize`) lẫn luồng video cổng lấy mẫu ~3 FPS qua `FrameRingBuffer` và gộp trùng phiên xe `PlateSessionCooldownFilter` (`POST /api/v1/recognize-video`).
- **Ứng dụng Web (`AlprWebMvc/`):**
  - Truy cập dữ liệu lai giữa **EF Core 10 (`AppDbContext` + `FromSqlRaw` / `ExecuteSqlRawAsync`)** cho 6 danh mục CRUD, đăng nhập, lịch sử sửa tay và `SqlDataReader` cho giao dịch cổng đa bảng.
  - Xác thực **Cookie + SHA-256** và phân quyền **RBAC** (`Admin`, `Guard`, `SecuritySupervisor`).
  - **4 màn hình nghiệp vụ chính:**
    1. Trực cổng `/GateMonitor`: tiếp nhận cả ảnh tĩnh (`.jpg, .png`) và video luồng cổng (`.mp4, .avi, .mov`), hiển thị huy hiệu tóm tắt gộp phiên Video Cooldown, đối sánh Vào/Ra 3 lớp (`sp_GhiNhanVaDoiSanhVaoRa`), gợi ý sửa nhanh phím tắt `Alt+1..3` và đo giây thao tác thật.
    2. Tra cứu nhật ký `/NhatKyVaoRas`: lọc theo biển số, khoảng thời gian `Từ thời gian` - `Đến thời gian` (khai thác chỉ mục `IX_NhatKyVaoRa_ThoiGianQuaCong` trong `sp_TraCuuNhatKyDaNang`), hướng, nhiên liệu, mức cảnh báo, tìm mờ Levenshtein (`d <= 2`), xem hộp thoại đối chiếu ảnh + vết sửa tay và xuất CSV UTF-8.
    3. Bảng điều khiển vận hành & PCCC `/Dashboard`, `/ThongKe`: biểu đồ Chart.js cục bộ 24 giờ, cảnh báo trần xe điện PCCC theo khu vực và danh sách xe quá hạn (> 24h).
    4. Thực nghiệm OCR `/OcrBenchmark`: đo trực tuyến 15 ảnh mẫu có công tắc bật/tắt Tiền xử lý & FSM, mặc định che ký tự định danh theo CLO4.
  - **Đủ 6/6 danh mục CRUD chuẩn Stored Procedure:** `PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens`.

## 2. Hướng dẫn cài đặt, khởi chạy và sử dụng hệ thống (CLO3)

### 2.1. Yêu cầu môi trường
- Hệ điều hành Windows 10/11 (64-bit), PowerShell 5.1.
- Microsoft SQL Server 2022/2025 (`localhost`, bật `TrustServerCertificate=True`) và công cụ `sqlcmd` hoặc SSMS.
- `.NET 10 SDK` và Python `3.11` (tạo môi trường ảo `.venv` ở bước 1).

### 2.2. Bước 1 - Tải mã nguồn và cài đặt môi trường Python 3.11
Tải mã nguồn từ GitHub, tạo môi trường ảo Python `3.11` và cài đặt thư viện cho dịch vụ AI:

    git clone https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107.git
    cd DoAnCoSoNganh_ALPR_66134107
    py -3.11 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r .\alpr_ai_service\requirements.txt

### 2.3. Bước 2 - Khởi tạo Cơ sở dữ liệu MS SQL Server
Mở PowerShell tại thư mục gốc dự án và nạp kịch bản tạo CSDL `DB_NhanDienBienSo` kèm dữ liệu mẫu:

    sqlcmd -S localhost -C -i .\DB_NhanDienBienSo.sql

*(Hoặc mở tệp `DB_NhanDienBienSo.sql` trên SQL Server Management Studio và nhấn `F5` thực thi. Nếu sử dụng SQL Server Express có tên máy chủ `.\SQLEXPRESS`, thay `localhost` bằng `.\SQLEXPRESS` trong lệnh trên và cập nhật tương ứng `ConnectionStrings` tại tệp `AlprWebMvc\appsettings.json`).*

### 2.4. Bước 3 - Khởi chạy hệ thống (Tự động 1 lệnh hoặc Từng dịch vụ)
- **Lưu ý lần chạy đầu:** Cần có kết nối Internet để dịch vụ AI tự tải trọng số mô hình ONNX vào bộ nhớ đệm cục bộ; từ các lần chạy sau hệ thống vận hành hoàn toàn ngoại tuyến (offline).
- **Cách 1 (Khuyên dùng - Nhấp đúp `start_demo.bat` tại thư mục gốc hoặc chạy PowerShell):**

      .\scripts\start_demo.ps1

- **Cách 2 (Khởi chạy từng cửa sổ PowerShell riêng để theo dõi log):**
  - Cửa sổ 1 - Dịch vụ Python 3.11 ONNX AI tại `http://127.0.0.1:8000`:

        $env:PYTHONIOENCODING='utf-8'; .\.venv\Scripts\python.exe -m uvicorn alpr_ai_service.app.main:app --host 127.0.0.1 --port 8000

    Kiểm tra trạng thái sẵn sàng tại `http://127.0.0.1:8000/health`.
  - Cửa sổ 2 - Ứng dụng Web ASP.NET Core MVC `.NET 10` tại `http://127.0.0.1:5000`:

        dotnet run --project .\AlprWebMvc\AlprWebMvc.csproj --urls http://127.0.0.1:5000

### 2.5. Bước 4 - Đăng nhập theo vai trò phân quyền RBAC
Truy cập `http://127.0.0.1:5000/Account/Login` và sử dụng một trong ba tài khoản mẫu:
- Quản trị viên (`Admin`): `minhtri_admin` / `123456` (toàn quyền hệ thống và quản trị nhân sự).
- Giám sát an ninh & PCCC (`SecuritySupervisor`): `an_ninh_pccc` / `123456789` (trực cổng, tra cứu, hậu kiểm, xuất CSV, thống kê PCCC, thực nghiệm OCR và 5 danh mục).
- Bảo vệ trực cổng (`Guard`): `baove_ca1` / `12345678` (chỉ vận hành `/GateMonitor` và tra cứu `/NhatKyVaoRas`).

### 2.6. Bước 5 - Quy trình vận hành thực tế trên giao diện Web
1. **Nhận diện ảnh tĩnh hoặc tệp video tại cổng (`/GateMonitor`):**
   - Chọn làn cổng (`CONG01..CONG05`), hướng (`1 - Lượt VÀO` hoặc `2 - Lượt RA`), mục `Nguồn động lực (mặc định xe vãng lai)` (với xe đăng ký nội bộ đang còn hiệu lực trong `PhuongTienDangKy`, hệ thống tự động lấy `LoaiNhienLieu` xăng/điện EV đã đăng ký) và công tắc `Tiền xử lý`, `FSM biển VN`.
   - Chọn tệp ảnh (`.jpg, .png`) hoặc đoạn video cổng (`.mp4, .avi, .mov`, ví dụ `datasets\bo_anh_test_4_dieu_kien\demo_gate_clip.mp4`) rồi nhấn **Nhận diện & Lưu SQL**.
   - Với tệp video, hệ thống tự động lấy mẫu ~3 FPS qua `FrameRingBuffer`, gom các khung hình trùng xe trong cửa sổ 7 giây bằng `PlateSessionCooldownFilter`, ghi từng lượt xe đã gộp qua `sp_GhiNhanVaDoiSanhVaoRa` và hiển thị huy hiệu tóm tắt số khung lấy mẫu sang số lượt xe thực tế.
2. **Sửa biển số thủ công nhanh & Hậu kiểm vết kiểm toán (`Alt+1..3` -> `LichSuSuaBienSo`):**
   - Khi gặp ca biển số bám bùn, che khuất hoặc cảnh báo lệch lượt, nhấn phím tắt `Alt+1`, `Alt+2`, `Alt+3` để chọn ứng viên gợi ý Levenshtein hoặc nhập biển số đúng kèm lý do rồi nhấn `Enter` (**Lưu sửa tay**).
   - Thủ tục `sp_SuaBienSoThuCong` và Trigger `trg_DongBoSuaBienSoThuCong` tự động cập nhật `BienSoChinhThuc`, bật cờ `DaSuaTay = 1`, lưu số giây thao tác thật và lưu ở chế độ chỉ đọc đối với ca trực (khóa sửa, xóa bằng lệnh `DENY`, đối chiếu tại `/NhatKyVaoRas/AuditLog`).
3. **Tra cứu nhật ký theo biển số và khoảng thời gian (`/NhatKyVaoRas`):**
   - Nhập từ khóa biển số (kết hợp tích chọn **Tìm mờ Levenshtein `d <= 2`** nếu chỉ nhớ gần đúng), chọn mốc **Từ thời gian** và **Đến thời gian**, hướng hoặc mã cảnh báo rồi nhấn **Lọc kết quả** (nhấn **Xóa lọc** để đặt lại toàn bộ).
   - Nhấn **Chi tiết** trên từng dòng để mở hộp thoại xem song song ảnh lúc vào - ảnh hiện tại cùng lịch sử sửa tay, hoặc nhấn **Xuất CSV** để tải báo cáo UTF-8 theo bộ lọc đang chọn.
4. **Tái tạo bộ ảnh kiểm thử 04 điều kiện và chạy thực nghiệm (`/OcrBenchmark`):**
   - Chạy `.\.venv\Scripts\python.exe scripts\prepare_4cond_testset.py` để tạo bộ 60 ảnh kiểm thử cục bộ thuộc 4 thư mục (`01_BanNgay`, `02_BanDem`, `03_BienNghieng`, `04_BienBan_CheKhuat`), tệp `ground_truth.csv` và `demo_gate_clip.mp4` trong `datasets/bo_anh_test_4_dieu_kien/`.
   - Mở `/OcrBenchmark` để đo trực tuyến độ chính xác và độ trễ trung bình khi bật/tắt Tiền xử lý và Hậu xử lý FSM.

## 3. Quyền riêng tư dữ liệu (CLO4)

Toàn bộ ảnh chụp giao diện và bảng số liệu công khai trong `reports/` đều đã được làm mờ và che dải ký tự định danh (ví dụ `79-N2 ***34`). Tập ảnh/video kiểm thử gốc trong `datasets/`, tệp nhãn chuẩn `ground_truth.csv` và trọng số mô hình (`.onnx`, `.pt`) được loại trừ khỏi kho Git công khai qua `.gitignore`.
