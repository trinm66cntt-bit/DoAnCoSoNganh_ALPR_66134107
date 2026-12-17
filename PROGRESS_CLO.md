# ĐỐI CHIẾU CHUẨN ĐẦU RA HỌC PHẦN CHÍNH THỨC (CLO1 ĐẾN CLO4) & SẢN PHẨM BÀN GIAO

- **Đề tài:** Xây dựng hệ thống nhận diện biển số xe ra/vào cổng (ALPR)
- **Sinh viên thực hiện:** Nguyễn Minh Trí (MSSV: 66134107, Lớp: 66.CNTT-3)
- **Giảng viên hướng dẫn:** ThS. Trần Viết Thi
- **Kho mã nguồn công khai:** https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107

## 1. Bảng ánh xạ chuẩn đầu ra học phần (CLO1 đến CLO4)

- [x] **CLO1 (Xác định bài toán, dữ liệu vào/ra và ràng buộc thực tế):**
  - **Đầu vào (Input):** Tệp ảnh tĩnh phương tiện (`.jpg`, `.png`) hoặc tệp video luồng cổng (`.mp4`, `.avi`, `.mov`) ghi nhận xe qua làn kiểm soát trên màn hình `/GateMonitor`.
  - **Đầu ra (Output):** Chuỗi ký tự biển số chuẩn hóa, thời điểm qua cổng tới giây, ảnh chụp toàn cảnh kèm ảnh cắt vùng biển số và kết quả đối sánh (hồ sơ xe đăng ký nội bộ, danh sách đen an ninh, đối sánh Vào/Ra 3 lớp và cảnh báo Anti-Passback).
  - **Ràng buộc thực tế:** Tuân thủ quy chuẩn định dạng biển số xe cơ giới Việt Nam (Thông tư 58/2020/TT-BCA, Thông tư 24/2023/TT-BCA và hệ biển 4 chữ số cũ) dưới 04 nhóm điều kiện gồm ban ngày đủ sáng, thiếu sáng ban đêm, biển số lắp nghiêng và biển số mờ bẩn hoặc che khuất cục bộ.

- [x] **CLO2 (Thiết kế kiến trúc các mô-đun nhận diện, lưu trữ nhật ký và giao diện tra cứu):**
  - **Phát hiện & Nhận dạng OCR:** Tách tầng OOP 06 giao diện `ABC` trong `alpr_ai_service/`, kết hợp định vị vùng biển số `YoloOnnxPlateDetector` (IoU, Greedy NMS, trích màu HSV) và nhận dạng ký tự `OnnxPlateOcr` (`cct-xs-v2` trên ONNX Runtime CPU).
  - **Hậu xử lý FSM:** Máy trạng thái hữu hạn vị trí `VnPlateFsmPostProcessor` kiểm tra mã tỉnh, lọc seri cấm (`I, J, O, Q, W`), sửa lỗi nhầm ký tự khác miền theo vị trí và sinh ứng viên kép TT58/TT24 kết hợp quy hoạch động Levenshtein.
  - **Nhật ký vào/ra & Giao diện tra cứu theo biển số và thời gian:** Cơ sở dữ liệu MS SQL Server 2025 `DB_NhanDienBienSo.sql` (08 bảng 3NF/BCNF, 04 chỉ mục vật lý `B+Tree`, 03 Triggers, 47 SP, 03 UDF) gắn với trang tra cứu `/NhatKyVaoRas` hỗ trợ lọc theo biển số (khớp chính xác hoặc tìm mờ Levenshtein `d <= 2`) và theo khoảng thời gian (`tuThoiGian`, `denThoiGian` liên kết `sp_TraCuuNhatKyDaNang` trên chỉ mục `IX_NhatKyVaoRa_ThoiGianQuaCong`).

- [x] **CLO3 (Hiện thực pipeline, kiểm thử theo điều kiện ảnh, sửa thủ công và tài liệu hướng dẫn):**
  - **Pipeline nhận diện ảnh tĩnh & video Cooldown:** Tích hợp hai điểm cuối `POST /api/v1/recognize` và `POST /api/v1/recognize-video` (đọc video qua `cv2.VideoCapture` lấy mẫu ~3 FPS, đẩy qua `FrameRingBuffer` `O(1)` và gộp trùng phiên xe trong cửa sổ 7,0 giây bằng `PlateSessionCooldownFilter` trước khi ghi giao dịch `sp_GhiNhanVaDoiSanhVaoRa`), vượt qua 21/21 bài kiểm thử đơn vị tự động.
  - **Bộ dữ liệu & Kiểm thử độ chính xác, độ trễ theo điều kiện:** Tổ chức bộ kiểm thử cục bộ `datasets/bo_anh_test_4_dieu_kien/` gồm 4 thư mục (`01_BanNgay`, `02_BanDem`, `03_BienNghieng`, `04_BienBan_CheKhuat` tạo từ biến đổi quang học có kiểm soát trên 15 ảnh biển số thực tế), tệp nhãn chuẩn `ground_truth.csv` và video kiểm thử luồng 02 xe qua cổng `demo_gate_clip.mp4`; đo đối chứng mô hình OCR và thực nghiệm Ablation 60 lượt đo (CER, tỷ lệ chuẩn định dạng VN, độ trễ ms/ảnh).
  - **Sửa biển số thủ công & Tài liệu hướng dẫn sử dụng:** Tuyến `POST /GateMonitor/QuickManualEdit` hỗ trợ phím tắt `Alt+1..3` đo giây thao tác thật, gọi `sp_SuaBienSoThuCong` ghi vết vào `LichSuSuaBienSo` (`/NhatKyVaoRas/AuditLog`); biên soạn hướng dẫn cài đặt và vận hành tại `README.md` và **Phụ lục C** của báo cáo.

- [x] **CLO4 (Trình bày báo cáo đúng biểu mẫu quy định chung, phân tích phản biện lỗi OCR và giới hạn hậu xử lý):**
  - **Biểu mẫu báo cáo quy định chung:** Báo cáo tổng kết 04 chương gọn gàng kèm Danh mục hình ảnh, Danh mục bảng, Tài liệu tham khảo học thuật và 03 Phụ lục (`BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx` & `.pdf`), định dạng chuẩn A4 Times New Roman đen `#000000` không khung viền trang.
  - **Phân tích phản biện lỗi OCR & Giới hạn hậu xử lý:** Phân tích định lượng các cặp nhầm ký tự cùng miền số (`3->5`, `0->1`, `2->7`) và cùng miền chữ (`E->F`, `Y->V`) vượt ngoài khả năng tự sửa của FSM cú pháp, hiện tượng giảm nhẹ độ chính xác khi bật tiền xử lý cố định trên ảnh mờ nghiêng, cùng phản biện 05 ca biên thực tế ngoài tập chuẩn (ốc vít làm lệch chuỗi 8 ký tự, băng keo đen che số cuối vẫn báo độ tin cậy 99,95%, góc xiên phối cảnh, biển nước ngoài và khung 2 xe nghiêng 38 độ).

## 2. Danh mục sản phẩm bàn giao (kèm tuân thủ bảo mật thông tin định danh)

1. **Mã nguồn dịch vụ AI & ứng dụng Web:** `alpr_ai_service/` (Python 3.11 FastAPI ONNX CPU) và `AlprWebMvc/` (ASP.NET Core MVC `.NET 10` + EF Core 10).
2. **Kịch bản cơ sở dữ liệu:** `DB_NhanDienBienSo.sql` (08 bảng 3NF/BCNF, 04 chỉ mục vật lý `B+Tree`, 03 Triggers, 47 SP, 03 UDF, RBAC).
3. **Bộ ảnh & video kiểm thử 04 điều kiện (lưu cục bộ, loại trừ tệp nhị phân khỏi Git qua `.gitignore` để bảo mật thông tin định danh):** `datasets/bo_anh_test_4_dieu_kien/` (`01_BanNgay`, `02_BanDem`, `03_BienNghieng`, `04_BienBan_CheKhuat`, `ground_truth.csv`, `demo_gate_clip.mp4`).
4. **Báo cáo tổng kết & Sổ tay ôn vấn đáp:** `reports/BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx`, `reports/BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.pdf` (kèm Phụ lục C hướng dẫn vận hành), `README.md` và `reports/SoTay_DinhNghia_VietTay.md` (33 định nghĩa).
