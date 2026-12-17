# BÁO CÁO TIẾN ĐỘ TUẦN 7 - ĐỒ ÁN CƠ SỞ NGÀNH

- **Đề tài:** Hệ thống nhận diện biển số xe ra vào cổng (ALPR)
- **Sinh viên thực hiện:** Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Ngày báo cáo:** 15/12/2026 (Hạn cuối đồ án: 27/12/2026)
- **Kho mã nguồn GitHub:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107

## 1. Các phần đã chạy được và kiến thức nền tảng đã áp dụng

### 1.1. Cơ sở dữ liệu MS SQL Server 2025 (`DB_NhanDienBienSo.sql`)
- CSDL đã nạp chạy thật trên MS SQL Server 2025 (17.0.1000.7) với 8 bảng dữ liệu. Các bảng gồm: `LoaiPhuongTien`, `KhuVucBaiXe`, `CongKiemSoat`, `NhanVien`, `PhuongTienDangKy`, `DanhSachDen`, `NhatKyVaoRa` và `LichSuSuaBienSo`.
- Cả 8 bảng đều đạt dạng chuẩn 3NF và đạt luôn dạng chuẩn BCNF. Mọi thuộc tính quyết định trong từng bảng đều là khóa chính hoặc khóa duy nhất.
- CSDL có 4 chỉ mục B-Tree (gồm chỉ mục phủ INCLUDE và Filtered Index `IX_DanhSachDen_DangKichHoat WHERE DangKichHoat = 1`) để tăng tốc độ tra cứu.
- CSDL cài đặt 3 Trigger (`trg_KiemTraSucChuaVaCapNhatBaiXe`, `trg_DongBoSuaBienSoThuCong`, `trg_ChanDangKyXeThuocDanhSachDen`) để giữ dữ liệu toàn vẹn khi thêm hoặc sửa.
- CSDL có 47 thủ tục lưu trữ (Stored Procedures) và 3 hàm tự định nghĩa (UDF), trong đó có hàm T-SQL `dbo.fn_TinhKhoangCachLevenshtein` dùng mảng 16 byte nhị phân (VARBINARY(16)) để tìm biển số gần đúng. CSDL phân quyền `DENY UPDATE, DELETE` trên bảng lịch sử sửa và `DENY DELETE` trên nhật ký. Ảnh chụp không lưu nhị phân BLOB trong CSDL mà chỉ lưu đường dẫn tệp.

### 1.2. Dịch vụ nhận diện Python 3.11 (`alpr_ai_service/`)
- Dịch vụ chạy qua FastAPI tại `http://127.0.0.1:8000` và sử dụng ONNX Runtime trên CPU.
- Mã nguồn tổ chức theo phương pháp lập trình hướng đối tượng (OOP) với 6 lớp cơ sở trừu tượng (ABC) tách riêng từng bước: bộ đệm khung hình, bộ lọc trùng phiên, định vị biển số, tiền xử lý ảnh, đọc ký tự OCR và hậu xử lý biển số.
- Các giải thuật tự cài gồm: bộ đệm vòng dung lượng 1 (`FrameRingBuffer` `O(1)`), bộ lọc chống đọc lặp theo thời gian chờ (`PlateSessionCooldownFilter`), tính `IoU` và tham lam `Greedy NMS`, trích màu sơn `HSV`, đo độ nét phương sai `Laplacian (< 55.0)`, xoay thẳng biển nghiêng chiếu ngang `Canny` 10 góc, bảng tra `Gamma LUT 256 mức`, máy trạng thái hữu hạn vị trí `Positional FSM` theo Thông tư 58/2020 và 24/2023, và thuật toán quy hoạch động `Levenshtein` (`O(m)` bộ nhớ).

### 1.3. Ứng dụng Web ASP.NET Core MVC (`AlprWebMvc/`)
- Ứng dụng chạy trên `.NET 10` tại `http://127.0.0.1:5000`.
- Tầng truy cập dữ liệu sử dụng Entity Framework Core 10 (`AppDbContext`) kết hợp `FromSqlRaw` và `ExecuteSqlRawAsync` để gọi Stored Procedure cho cả 6 danh mục quản trị, đăng nhập và bảng lịch sử sửa biển số. Các thủ tục thống kê trả về nhiều bảng kết quả dùng `SqlDataReader`.
- Hệ thống đăng nhập bằng Cookie kết hợp băm mật khẩu SHA-256 và chia 3 quyền rõ ràng: Quản trị viên (`Admin`), An ninh PCCC (`SecuritySupervisor`) và Bảo vệ trực cổng (`Guard`). Tài khoản Bảo vệ chỉ vào được trang Trực cổng và Tra cứu nhật ký. Tài khoản An ninh PCCC không vào được mục quản lý tài khoản nhân viên.
- Ứng dụng có đủ các màn hình nghiệp vụ chính:
  - Màn hình Trực cổng (`/GateMonitor`): tải ảnh lên, gọi dịch vụ Python nhận diện, tự đối chiếu lượt vào ra 3 lớp và lưu vào SQL Server. Bảo vệ có thể nhấn phím tắt `Alt+1`, `Alt+2`, `Alt+3` để sửa nhanh biển số và hệ thống tự đo thời gian sửa.
  - Màn hình Tra cứu nhật ký (`/NhatKyVaoRas` và `/NhatKyVaoRas/AuditLog`): lọc theo nhiều tiêu chí, bật tìm gần đúng bằng hàm Levenshtein (`d <= 2`), mở hộp thoại xem ảnh kèm lịch sử sửa tay và xuất tệp CSV (UTF-8) theo phân quyền.
  - Màn hình Thống kê vận hành và PCCC (`/Dashboard`, `/ThongKe`): hiển thị 4 chỉ số tổng quan, biểu đồ cột mật độ 24 giờ theo ngưỡng quá tải, biểu đồ tỷ lệ xe điện và xe xăng (chạy thư viện Chart.js cục bộ không cần mạng), thanh theo dõi trần xe điện PCCC theo từng khu vực và bảng cảnh báo xe gửi quá 24 giờ hoặc ra vào bất thường.
  - Màn hình Thực nghiệm OCR (`/OcrBenchmark`): chạy thử trực tiếp 15 ảnh mẫu qua dịch vụ Python, cho phép bật tắt bước tiền xử lý và FSM để so sánh, mặc định che ký tự giữa của biển số.
- Ứng dụng có đủ 6 danh mục thêm, xem, sửa, xóa (`PhuongTienDangKys`, `DanhSachDens`, `LoaiPhuongTiens`, `KhuVucBaiXes`, `CongKiemSoats`, `NhanViens`). Khi người dùng nhập dữ liệu vi phạm Trigger hoặc ràng buộc khóa, giao diện hiển thị rõ thông báo lỗi từ SQL Server thay vì bị dừng chương trình.

## 2. Mô hình nhận diện đã chọn và kết quả đo thử

Hệ thống chọn chạy thuần CPU để giảm chi phí triển khai tại chốt cổng. Phần định vị biển số dùng mô hình `yolo-v9-t-384-license-plate-end2end` (~7,4 MB). Phần đọc ký tự OCR chọn `cct-xs-v2-global-model` thuộc thư viện `fast-alpr` (~3,2 MB) sau khi so sánh trực tiếp với `RapidOCR` trên cùng 15 ảnh biển số Việt Nam công khai.

| Tiêu chí so sánh (15 ảnh công khai trên CPU) | `fast-alpr` (`cct-xs-v2`) - Đã chọn | `RapidOCR` (ONNX) - Đối chứng |
| :--- | :--- | :--- |
| Thời gian xử lý trung bình | 29,6 - 42,9 ms/ảnh | 195 - 858 ms/ảnh (chậm hơn 8-10 lần) |
| Đọc biển 1 dòng và 2 dòng | Đọc đúng 15/15 ảnh (100%) | Mất dòng trên ở 2 ảnh, lặp ký tự ở 3 ảnh |
| Đáp ứng yêu cầu tại cổng (< 60 ms) | Đạt | Chưa đạt vào giờ cao điểm |

Em đã kiểm tra bằng mắt trên ảnh cắt phóng to để khóa đúng 15 nhãn biển số thật (15/15 ảnh công khai ban ngày đạt chính xác 100%, tỷ lệ lỗi ký tự CER = 0%). Để kiểm tra giới hạn của hệ thống khi ảnh xấu, em chạy thêm thử nghiệm có kiểm soát trên 3 điều kiện mô phỏng gồm đêm tối, lóa đèn pha và mờ nhòe kèm nghiêng 8,5 độ (tổng cộng 60 lượt đo). Phần kiểm thử đơn vị giải thuật cũng đạt 12/12 trường hợp.

| Điều kiện ảnh (15 ảnh mỗi nhóm) | Chỉ đọc OCR thô (Đúng ký tự / Đúng định dạng VN / CER) | Bật FSM (Đúng ký tự / Đúng định dạng VN / CER) | Bật Tiền xử lý + FSM (Đúng ký tự / Đúng định dạng VN / CER) | Thời gian TB (Full) |
| :--- | :---: | :---: | :---: | :---: |
| 15 ảnh công khai gốc (đủ sáng) | 15/15 (100%) / 0% / 0,00% | 15/15 (100%) / 100% / 0,00% | 15/15 (100%) / 100% / 0,00% | 29,60 ms |
| Mô phỏng đêm tối (gamma 2,3) | 9/15 (60,0%) / 0% / 25,60% | 9/15 (60,0%) / 60,0% / 25,60% | 9/15 (60,0%) / 60,0% / 25,60% | 52,00 ms |
| Mô phỏng lóa đèn pha | 12/15 (80,0%) / 0% / 12,00% | 12/15 (80,0%) / 80,0% / 12,00% | 12/15 (80,0%) / 80,0% / 12,00% | 35,67 ms |
| Mô phỏng mờ nhòe và nghiêng 8,5 độ | 10/15 (66,7%) / 0% / 19,20% | 10/15 (66,7%) / 66,7% / 19,20% | 9/15 (60,0%) / 60,0% / 20,00% | 49,47 ms |

Từ kết quả đo thử trên, em rút ra 3 nhận xét thực tế:
- Bước kiểm tra định dạng FSM giúp chuẩn hóa toàn bộ biển số đọc đúng về đúng quy cách dấu gạch và dấu chấm của biển Việt Nam (từ 0% lên 100% ở nhóm ảnh gốc). Nhờ đó bước đối chiếu lượt vào ra trong SQL Server khớp chính xác.
- Khi bật bước tiền xử lý ảnh cố định trên mọi khung hình, độ chính xác ở nhóm mờ và nghiêng giảm nhẹ từ 66,7% xuống 60,0%. Nguyên nhân là mô hình OCR học sâu bị ảnh hưởng khi biến đổi mức xám và xoay nội suy không cần thiết. Định hướng cải tiến là chuyển sang tiền xử lý có điều kiện theo ngưỡng độ sáng và phương sai Laplacian.
- Các cặp ký tự bị nhầm nhiều nhất khi ảnh xấu là `3 -> 5` (4 lần), `0 -> 1` (3 lần), `E -> F` (3 lần), `2 -> 7` (2 lần) và `Y -> V` (2 lần). Những cặp này cùng là chữ số hoặc cùng là chữ cái nên luật kiểm tra định dạng FSM không thể tự sửa được. Vì vậy hệ thống cần kết hợp tìm gần đúng bằng Levenshtein và cho phép bảo vệ sửa tay có lưu vết lịch sử.

## 3. Ảnh minh họa kết quả nhận diện (đã che biển số thật)

Để bảo vệ quyền riêng tư, toàn bộ biển số thật trong ảnh minh họa và bảng số liệu công khai đều đã được làm mờ và che kín.

## 4. Kế hoạch hoàn thiện báo cáo tổng kết đồ án (16/12 đến 27/12/2026)

| Thời gian | Công việc thực hiện |
| :--- | :--- |
| 16/12 - 19/12 | Phân tích phản biện chuyên sâu 05 ca biên thực tế ngoài tập chuẩn (nhiễu ốc vít va chạm 8 ký tự, băng keo đen che số cuối độ tự tin ảo 99,95%, góc xiên phối cảnh, biển số nước ngoài và khung hình 2 xe nghiêng 38 độ). |
| 20/12 - 23/12 | Chuẩn hóa trọn bộ 11 sơ đồ kỹ thuật đen trắng sắc nét (kiến trúc hệ thống, BFD, Use-case, DFD Mức 0 - Mức 1 - 4 nhánh Mức 2, CDM Merise, ERD vật lý) và 08 ảnh chụp giao diện thực tế .NET 10 đã che mờ biển số. |
| 24/12 - 27/12 | Tổng hợp báo cáo đồ án cơ sở ngành thống nhất 04 chương kèm Phụ lục đặc tả 8 bảng và 47 SP/3 UDF, kiểm duyệt tự động 0 biển số thật lộ lọt và chuẩn bị sổ tay ôn vấn đáp bảo vệ. |
