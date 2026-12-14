# BÁO CÁO TIẾN ĐỘ SƠ BỘ ĐỒ ÁN CƠ SỞ NGÀNH (TUẦN 7/8)

- **Đề tài:** Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)
- **Sinh viên thực hiện:** Nguyễn Minh Trí — **MSSV:** 66134107 — **Lớp:** 66.CNTT-3
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Kho mã nguồn GitHub công khai:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- **Buổi trình bày sơ bộ:** 11:00 Thứ Ba, 15/12/2026 (Phòng NDN 709) — **Hạn cuối:** 27/12/2026

---

## 1. Phần đã chạy được và kiến trúc nền tảng đã áp dụng (CLO1, CLO2, CLO3)

1. **Cơ sở dữ liệu MS SQL Server (`DB_NhanDienBienSo.sql`) — Đã nạp chạy thật:**
   - **8 bảng đạt chuẩn 3NF:** `LoaiPhuongTien`, `KhuVucBaiXe`, `CongKiemSoat`, `NhanVien`, `PhuongTienDangKy`, `DanhSachDen`, `NhatKyVaoRa`, `LichSuSuaBienSo`.
   - **Tối ưu & toàn vẹn dữ liệu:** 4 chỉ mục Composite/Filtered B-Tree (`O(log D)`), 3 Triggers liên bảng (`trg_KiemTraSucChuaVaCapNhatBaiXe`, `trg_DongBoSuaBienSoThuCong`, `trg_ChanDangKyXeThuocDanhSachDen`), phân quyền `Role_QuanTriVien` / `Role_NhanVienTrucCong` (`DENY DELETE/UPDATE` chống sửa/xóa lịch sử & Audit Log) và **47 Stored Procedures / Functions** (gồm hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein`). Không lưu ảnh BLOB trong CSDL.

2. **Dịch vụ nhận diện Python 3.11 (`alpr_ai_service/`, FastAPI + ONNX CPU tại `http://127.0.0.1:8000`):**
   - Kiến trúc hướng đối tượng OOP (SOT331) với **6 lớp trừu tượng ABC** (`IVideoFrameBuffer`, `ISessionFilter`, `IPlateDetector`, `IPlatePreprocessor`, `IPlateOcrEngine`, `IPlatePostProcessor`) và lớp điều phối `AlprGatePipeline`.
   - Giải thuật cơ sở ngành tự cài (SOT320/INS326): `FrameRingBuffer` dung lượng 1 (`O(1)`), `PlateSessionCooldownFilter`, `compute_iou` + Tham lam `greedy_nms`, `Gamma LUT` 256 ô, `CLAHE + Integral Image Adaptive Threshold`, `Deskew` chiếu ngang, máy trạng thái vị trí **FSM luật biển VN (TT58/2020 & TT24/2023)** và **Quy hoạch động Levenshtein** nén bộ nhớ `O(L)`.

3. **Ứng dụng Web ASP.NET Core MVC (`AlprWebMvc/`, .NET 10 + EF Core 10 tại `http://127.0.0.1:5000`) — Đã kiểm thử E2E thông suốt toàn bộ phân hệ:**
   - **Tầng dữ liệu chuẩn SOT355 (`AppDbContext` + `AlprSqlRepository`):** Đã chuẩn hóa sang **EF Core 10 (`FromSqlRaw` / `ExecuteSqlRawAsync`)** cho toàn bộ 6 danh mục CRUD, xác thực nhân viên và bảng Audit Log (đã kiểm chứng thực thi thật đủ 6 `*_DS`, 6 `*_CT` và vòng `Create -> Delete` có tham số `NULL`); giữ `SqlDataReader` cho các SP thống kê đa tập kết quả và luồng trực cổng.
   - **Xác thực Cookie + SHA-256 & Phân quyền RBAC (`AccountController`, `_NavbarRolePartial`):** Phân tách quyền rạch ròi giữa `Admin`, `Guard` (Bảo vệ chỉ truy cập Trực cổng & Tra cứu nhật ký, bị chặn khỏi Dashboard/Quản trị/Audit Log/Xuất CSV) và `SecuritySupervisor` (An ninh & PCCC).
   - **Màn hình 1 (`/GateMonitor`):** Upload ảnh -> gọi Python AI -> lưu đối sánh Vào/Ra 3 lớp qua `sp_GhiNhanVaDoiSanhVaoRa` -> sửa tay siêu tốc bằng phím tắt `Alt+1..3` + `Enter` (đo thời gian thao tác thực bằng `performance.now()`) gọi `sp_SuaBienSoThuCong` ghi vết Audit Log.
   - **Màn hình 2 (`/NhatKyVaoRas` & `/NhatKyVaoRas/AuditLog`):** Tra cứu đa năng (`sp_TraCuuNhatKyDaNang`), bật **Tìm mờ Levenshtein (`d <= 2`)** gọi trực tiếp `dbo.fn_TinhKhoangCachLevenshtein`, mở Modal Chi tiết xem song song ảnh Vào/Ra + vết hậu kiểm (`DetailsJson`) và **Xuất báo cáo CSV UTF-8 BOM** theo phân quyền.
   - **Màn hình 3 (`/Dashboard`):** 4 thẻ KPI, biểu đồ Chart.js mật độ 24 khung giờ so với ngưỡng quá tải, tỷ lệ Xe điện/Xe xăng, thanh tiến trình ngưỡng PCCC khu vực (`sp_ThongKeKhungGioQuaTaiVaPCCC`) và bảng 2 tab Xe quá hạn >24h / Bất thường (`sp_PhatHienXeRaVaoBatThuong`).
   - **Màn hình 4 (`/OcrBenchmark`):** Chạy trực tiếp kiểm thử 15 ảnh mẫu qua Python `/api/v1/benchmark` (có tùy chọn Ablation bật/tắt Tiền xử lý & FSM, mặc định che ký tự giữa theo CLO4), kết hợp bảng sai số SQL (`sp_ThongKeSaiSoOCRTheoDieuKienAnh`) và phân tích cặp ký tự nhầm.
   - **Đủ 6/6 danh mục CRUD chuẩn SP SOT355:** `PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens` (`_DS/_CT/_Them/_Sua/_Xoa`), bắt trực tiếp lỗi Trigger/FK/CHECK từ SQL Server.

---

## 2. Mô hình nhận diện đã chọn, đối chứng & kết quả thực nghiệm Ablation (CLO3, CLO4)

- **Định vị biển số:** `yolo-v9-t-384-license-plate-end2end` (ONNX CPU, ~7.4 MB).
- **Nhận diện ký tự OCR:** Chọn **`cct-xs-v2-global-model`** (`fast-alpr`, ONNX CPU, ~3.2 MB) chạy thuần CPU (không cần GPU rời đắt tiền) sau khi đo đối chứng trực tiếp với **`RapidOCR`** trên cùng 15 ảnh biển số VN công khai:

| Tiêu chí đo trên cùng 15 ảnh VN công khai (CPU Windows) | `fast-alpr` (`cct-xs-v2` ONNX) — **Đã chọn** | `RapidOCR` (ONNX) — Đối chứng |
| :--- | :--- | :--- |
| Độ trễ xử lý (ms/ảnh) | **29.6 – 42.9 ms TB** | **195 – 858 ms/ảnh** (chậm hơn ~8–10 lần) |
| Đọc đủ biển 1 dòng & 2 dòng | Đọc đúng **15/15 (100%)** | Rớt dòng trên ở 2 ảnh (`vn_06`, `vn_15`), lặp ký tự ở 3 ảnh |
| Đáp ứng mục tiêu cổng (`< 60 ms`) | **Đạt** | Không đạt vào giờ cao điểm |

- **Kiểm thử đơn vị giải thuật (`test_fsm_and_algorithms.py`):** PASS **9/9** ca sửa lỗi OCR tổng hợp cùng IoU/NMS, Levenshtein DP, RingBuffer và CooldownFilter.
- **Kết quả đối chiếu Ground Truth (15 ảnh gốc đã kiểm duyệt bằng mắt trên ảnh phóng to) & Stress Test Ablation (60 lượt đo = 4 điều kiện × 4 cấu hình):**

| Điều kiện ảnh kiểm thử (15 mẫu/nhóm) | `Raw OCR` (Alnum / VN Format / CER) | `+FSM Only` (Alnum / VN Format / CER) | `Full Pre+FSM` (Alnum / VN Format / CER) | Độ trễ TB Full (ms) |
| :--- | :---: | :---: | :---: | :---: |
| **15 ảnh công khai gốc (Ban ngày/Đủ sáng)** | 15/15 (100%) / 0% / 0.00% | **15/15 (100%) / 100% / 0.00%** | **15/15 (100%) / 100% / 0.00%** | **29.60 ms** |
| **Mô phỏng Đêm tối / Thiếu sáng (gamma 2.3)** | 9/15 (60.0%) / 0% / 25.60% | 9/15 (60.0%) / 60.0% / 25.60% | 9/15 (60.0%) / 60.0% / 25.60% | 52.00 ms |
| **Mô phỏng Lóa đèn pha / Chói cục bộ** | 12/15 (80.0%) / 0% / 12.00% | 12/15 (80.0%) / 80.0% / 12.00% | 12/15 (80.0%) / 80.0% / 12.00% | 35.67 ms |
| **Mô phỏng Mờ nhòe + Nghiêng góc 8.5°** | 10/15 (66.7%) / 0% / 19.20% | **10/15 (66.7%) / 66.7% / 19.20%** | 9/15 (60.0%) / 60.0% / 20.00% | 49.47 ms |

- **Phản biện kỹ thuật rút ra từ số liệu thật (CLO4):**
  1. **FSM rất hiệu quả về chuẩn hóa khuôn dạng VN:** Nâng tỷ lệ khớp đúng định dạng biển số VN (`XX-Y1 XXX.XX`, `XXA-XXX.XX`, biển 4 số) từ **0% lên 100%** trên nhóm ảnh gốc và bảo toàn định dạng trên toàn bộ mẫu đọc đúng trong 3 nhóm khắc nghiệt.
  2. **Tiền xử lý cứng không nên áp mù lên mọi khung hình:** Trên nhóm Mờ nhòe + Nghiêng 8.5°, bật tiền xử lý cổ điển cố định làm giảm nhẹ độ chính xác từ `66.7%` xuống `60.0%` (CER tăng từ `19.2%` lên `20.0%`) vì mạng OCR học sâu `cct-xs-v2` nhạy với biến dạng tương phản cục bộ. Hướng khắc phục Pha 2 là chuyển sang **tiền xử lý thích ứng có điều kiện** theo ngưỡng độ sáng/độ nét.
  3. **Lỗi cùng miền ký tự chứng minh vai trò của Levenshtein & Sửa tay Audit Log:** Các cặp nhầm phổ biến nhất trong kiểm thử khắc nghiệt là `3->5` (4 lần), `0->1` (3 lần), `E->F` (3 lần), `2->7` (2 lần), `Y->V` (2 lần). Do hai ký tự nhầm nằm cùng miền số hoặc cùng miền chữ nên FSM cú pháp không thể tự sửa — khẳng định sự cần thiết của **Tìm mờ Levenshtein DP (`d <= 2`)** kết hợp **sửa tay nhanh `Alt+1..3`** có lưu vết bất biến trong `LichSuSuaBienSo`.
- **Quyền riêng tư (CLO4):** Toàn bộ 4 ảnh minh họa trong `reports/masked_screenshots/` và tệp số liệu `reports/benchmark_verified_summary.json` đều đã làm mờ & che biển số xe thật (đã chạy kiểm duyệt tự động 0 biển số thật trong `reports/`).

---

## 3. Phần chưa hoàn thành & Kế hoạch dự kiến hoàn thiện (16/12 -> 27/12/2026)

| Giai đoạn | Hạng mục chưa xong & dự kiến hoàn thiện | Chuẩn đầu ra |
| :--- | :--- | :---: |
| **16/12 – 19/12** | Mở rộng và gán nhãn Ground Truth thật cho **50–150 ảnh thực tế** đủ 4 điều kiện (Ban ngày, Đêm thật, Lóa đèn thật, Biển bẩn/nghiêng 2 dòng); nâng cấp tiền xử lý từ cố định sang **tiền xử lý thích ứng theo ngưỡng sáng/mờ** và đo lại Ablation so sánh | CLO3, CLO4 |
| **20/12 – 23/12** | Bổ sung **SignalR real-time (`GateMonitorHub`)** với thư viện JS lưu cục bộ offline và nút chụp **Webcam (`getUserMedia`)** trên Màn hình 1 theo Tài liệu 03; chỉnh sửa theo góp ý thực tế của giảng viên | CLO2, CLO3 |
| **24/12 – 27/12** | Hoàn thiện báo cáo khoa học chính thức (bổ sung ảnh sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), kiểm duyệt che mờ 100% ảnh biển số thật và chuẩn bị slide bảo vệ | CLO1 – CLO4 |
