# BÁO CÁO TIẾN ĐỘ SƠ BỘ ĐỒ ÁN CƠ SỞ NGÀNH (TUẦN 7/8)

- **Đề tài:** Hệ thống Nhận diện Biển số xe Ra/Vào Cổng (ALPR)
- **Sinh viên thực hiện:** Nguyễn Minh Trí — **MSSV:** 66134107 — **Lớp:** 66.CNTT-3
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Buổi trình bày sơ bộ:** 11:00 Thứ Ba, 15/12/2026 (Phòng NDN 709) — **Hạn cuối:** 27/12/2026

---

## 1. Phần đã chạy được và kiến trúc nền tảng đã áp dụng (CLO1, CLO2, CLO3)

Hệ thống được triển khai bám sát bộ tài liệu thiết kế đã chuẩn bị từ kiến thức các học phần cơ sở ngành (INS330/INS339 CSDL, INS360 PTTKHT, SOT331 OOP, SOT320/INS326 Giải thuật & CTDL, SOT347/SOT355 Web MVC):

1. **Cơ sở dữ liệu MS SQL Server (`DB_NhanDienBienSo.sql`) — Đã nạp chạy thật:**
   - **8 bảng đạt chuẩn 3NF:** `LoaiPhuongTien`, `KhuVucBaiXe`, `CongKiemSoat`, `NhanVien`, `PhuongTienDangKy`, `DanhSachDen`, `NhatKyVaoRa`, `LichSuSuaBienSo`.
   - **Tối ưu truy vấn & toàn vẹn dữ liệu:** 4 chỉ mục Composite/Filtered B-Tree (`O(log D)`), 3 Triggers liên bảng (`trg_KiemTraSucChuaVaCapNhatBaiXe`, `trg_DongBoSuaBienSoThuCong`, `trg_ChanDangKyXeThuocDanhSachDen`), phân quyền `Role_QuanTriVien` / `Role_NhanVienTrucCong` (`DENY DELETE/UPDATE` trên bảng nhật ký & Audit Log) và **47 Stored Procedures / Functions** (gồm bộ CRUD chuẩn SOT355, `sp_GhiNhanVaDoiSanhVaoRa`, `sp_SuaBienSoThuCong`, `sp_TraCuuNhatKyDaNang`, `fn_TinhKhoangCachLevenshtein`...).
   - Không lưu nhị phân ảnh (BLOB) trong CSDL; chỉ lưu đường dẫn tương đối tới ảnh JPEG nén.

2. **Dịch vụ nhận diện Python 3.11 (`alpr_ai_service/`, FastAPI + ONNX CPU) — Đã chạy thật trên `http://127.0.0.1:8000`:**
   - Tách kiến trúc hướng đối tượng OOP (SOT331) với **6 lớp trừu tượng ABC** (`IVideoFrameBuffer`, `ISessionFilter`, `IPlateDetector`, `IPlatePreprocessor`, `IPlateOcrEngine`, `IPlatePostProcessor`) và lớp điều phối `AlprGatePipeline`.
   - Tự cài đặt các giải thuật nền tảng: `FrameRingBuffer` dung lượng 1 (`O(1)`), `PlateSessionCooldownFilter` chống lưu trùng video bằng bảng băm + Levenshtein `<= 1`, `compute_iou` + Tham lam `greedy_nms`, `Gamma LUT` 256 ô, `CLAHE + Integral Image Adaptive Threshold`, `Deskew` chiếu ngang, máy trạng thái vị trí **FSM luật biển số VN** (hỗ trợ song song **TT58/2020** và **TT24/2023**) và **Quy hoạch động Levenshtein** nén bộ nhớ `O(L)`.

3. **Ứng dụng Web ASP.NET Core MVC (`AlprWebMvc/`, .NET 10) — Đã chạy thật & tích hợp End-to-End trên `http://127.0.0.1:5000`:**
   - Kết nối trực tiếp `DB_NhanDienBienSo` qua các Stored Procedures đã thiết kế và gọi HTTP REST sang Python AI Service.
   - Đã chạy thông suốt 4 tuyến chức năng cốt lõi:
     - `/GateMonitor`: Upload ảnh tại cổng -> gọi AI -> lưu và đối sánh Vào/Ra 3 lớp qua `sp_GhiNhanVaDoiSanhVaoRa` -> sửa biển số thủ công nhanh qua `sp_SuaBienSoThuCong` (kèm gợi ý Levenshtein).
     - `/NhatKyVaoRas`: Tra cứu đa năng lịch sử phương tiện qua `sp_TraCuuNhatKyDaNang`.
     - `/NhatKyVaoRas/AuditLog`: Theo dõi lịch sử hậu kiểm sửa biển số bất biến (`LichSuSuaBienSo_DS`).
     - `/ThongKe`: Thống kê độ chính xác trước/sau hậu xử lý FSM (`sp_ThongKeSaiSoOCRTheoDieuKienAnh`) và giám sát sức chứa / trần an toàn PCCC xe điện (`sp_ThongKeKhungGioQuaTaiVaPCCC`).

---

## 2. Mô hình / Thư viện nhận diện đã chọn, lý do chọn & kết quả đo thử sơ bộ (CLO2, CLO3, CLO4)

### 2.1. Lựa chọn mô hình & lý do kỹ thuật – kinh tế (chạy thuần CPU, không cần GPU)
- **Định vị biển số (Detection):** `yolo-v9-t-384-license-plate-end2end` (ONNX Runtime CPU, dung lượng ~7.4 MB qua `open-image-models`). Lý do: kích thước nhỏ gọn, chạy ổn định trên CPU Windows/Mini PC tại bốt gác mà không cần đầu tư GPU rời đắt tiền, bắt tốt cả biển vuông 2 dòng (xe máy) lẫn biển dài 1 dòng (ô tô).
- **Nhận diện ký tự (OCR):** Chọn **`cct-xs-v2-global-model`** (`fast-alpr`, ONNX CPU, ~3.2 MB) sau khi đo đối chứng trực tiếp với **`RapidOCR` (`rapidocr-onnxruntime`)** trên cùng 15 ảnh biển số VN công khai trên máy cá nhân:

| Tiêu chí đo đối chứng trên cùng 15 ảnh mẫu (CPU Windows) | `fast-alpr` (`cct-xs-v2` ONNX) — **Đã chọn** | `RapidOCR` (ONNX) — Đối chứng |
| :--- | :--- | :--- |
| Thời gian xử lý (ms/ảnh) | **36.3 ms TB** (dao động 19–50 ms sau warm-up; 38–81 ms chạy lạnh) | **195 – 858 ms/ảnh** (chậm hơn ~8–10 lần) |
| Đọc đủ biển 2 dòng & 1 dòng | Đọc đủ ký tự trên cả 15/15 ảnh | Rớt dòng trên ở 2 ảnh (`vn_06`, `vn_15`), dư ký tự lặp ở 3 ảnh |
| Phù hợp mục tiêu cổng thực tế (`< 60 ms`) | **Đạt** | Không đạt khi lưu lượng giờ cao điểm |

- **Lớp hậu xử lý tự cài đặt (FSM TT58/TT24 + Levenshtein DP):** Bổ sung tri thức cấu trúc biển số Việt Nam (mã tỉnh `11..99`, cấm 5 chữ `I, J, O, Q, W` ở ô sê-ri, cơ chế ứng viên kép `Dual-Candidate` tại ô thứ 4 giao thoa TT58/TT24) để khắc phục lỗi nhầm chữ–số cục bộ của OCR thô.

### 2.2. Kết quả kiểm thử & đo đạc sơ bộ (trung thực phạm vi đã đo)
- **Kiểm thử đơn vị giải thuật (`alpr_ai_service/tests/test_fsm_and_algorithms.py`):** Đạt **9/9** ca kiểm thử tổng hợp sửa lỗi OCR (`O/0`, `B/8`, `S/5`, `Z/7`, giao thoa TT58/TT24) cùng IoU/Greedy NMS, Levenshtein DP, `FrameRingBuffer` và `PlateSessionCooldownFilter`.
- **Đo thử sơ bộ trên 15 ảnh biển số xe VN công khai (`scripts/run_benchmark.py`):**
  - Tỷ lệ định vị khung biển số: **15/15 ảnh (100%)**.
  - Tỷ lệ chuẩn hóa đúng khuôn dạng biển số VN sau FSM: **15/15 ảnh**.
  - Độ trễ xử lý trung bình trên CPU (sau warm-up): **36.3 ms/ảnh**.
  - *Lưu ý trung thực về phạm vi đo:* Tập 15 ảnh mới dùng để xác minh pipeline chạy ổn định, tốc độ CPU và chuẩn hóa định dạng — **chưa phải** kết quả đo độ chính xác đối chiếu nhãn chuẩn (Ground Truth) trên tập lớn.
- **Phản biện lỗi phát hiện sớm (CLO3/CLO4):** Trên mẫu `vn_10_10.jpg`, `cct-xs-v2` đọc nhầm 1 ký tự sê-ri (`V -> Y`, độ tin cậy hạ xuống `96.15%` so với mức `99.9%` của các mẫu rõ nét). Vì cả `V` và `Y` đều thuộc tập chữ cái hợp lệ ở ô sê-ri nên FSM cú pháp không thể tự sửa. Thực tế này khẳng định vai trò bắt buộc của quy trình **Human-in-the-Loop** (gợi ý khoảng cách Levenshtein + bảo vệ sửa tay trong 1–3 giây có lưu vết bất biến vào `LichSuSuaBienSo`).
- **Quyền riêng tư (CLO4):** Toàn bộ ảnh minh họa lưu trong `reports/masked_screenshots/` (`masked_01.jpg`..`masked_04.jpg`) và bảng kết quả công khai `reports/benchmark_preliminary.md` đều đã được **làm mờ và che kín biển số xe thật**; tập ảnh gốc và file CSV thô được loại trừ khỏi Git bằng `.gitignore`.

---

## 3. Phần chưa hoàn thành & Kế hoạch dự kiến hoàn thiện (16/12 -> 27/12/2026)

| Giai đoạn | Hạng mục chưa xong & dự kiến hoàn thiện | Chuẩn đầu ra |
| :--- | :--- | :---: |
| **16/12 – 19/12** | Gán nhãn Ground Truth đầy đủ cho tập kiểm thử và mở rộng lên **50–150 ảnh** đủ 4 điều kiện (Ban ngày, Ban đêm/Lóa đèn, Biển nghiêng 2 dòng, Biển bẩn/mờ); chạy đo định lượng Ablation (OCR gốc vs Tiền xử lý + FSM) và lập ma trận cặp ký tự nhầm lẫn | CLO3, CLO4 |
| **20/12 – 23/12** | Đồng bộ tầng truy cập dữ liệu của `AlprWebMvc` từ `SqlClient` MVP sang **EF Core `AppDbContext` + `FromSqlRaw`** đúng chuẩn học phần SOT355; hoàn thiện đăng nhập phân quyền Cookie (Admin/Guard), 6 danh mục CRUD 5 trang, Dashboard biểu đồ Chart.js (24 khung giờ quá tải & ngưỡng PCCC xe điện), trang `OcrBenchmark` và SignalR đẩy ảnh thời gian thực | CLO2, CLO3 |
| **24/12 – 27/12** | Hoàn thiện báo cáo khoa học chính thức (bổ sung ảnh sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), kiểm tra che mờ 100% ảnh biển số thật và chuẩn bị slide bảo vệ | CLO1 – CLO4 |

---

## 4. Kho mã nguồn GitHub công khai (CLO4)
- **URL Repository:** *(Sẽ cập nhật link ngay trong email và README sau khi push lên GitHub Public)*
- **Cấu trúc sạch đã kiểm soát qua `.gitignore`:** Chỉ chứa mã nguồn (`alpr_ai_service/`, `AlprWebMvc/`, `scripts/`), kịch bản CSDL (`DB_NhanDienBienSo.sql`), tài liệu thiết kế (`01..03_*.docx`), báo cáo & ảnh đã che biển số (`reports/`). Tuyệt đối không đưa `.venv/`, `bin/`, `obj/`, trọng số model nặng (`.onnx`/`.pt`) hay ảnh biển số chưa làm mờ lên kho công khai.