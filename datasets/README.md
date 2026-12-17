# Bộ dữ liệu kiểm thử cục bộ 04 điều kiện & Quy tắc bảo mật quyền riêng tư (CLO3 & CLO4)

Thư mục `datasets/` lưu trữ bộ ảnh và video kiểm thử cục bộ phục vụ đánh giá thực nghiệm độ chính xác, độ trễ xử lý của hệ thống nhận diện biển số xe ra/vào cổng (ALPR) theo chuẩn đầu ra `CLO3`, đồng thời tuân thủ nghiêm ngặt quy tắc bảo vệ dữ liệu cá nhân theo `CLO4`.

## 1. Cấu trúc tổ chức trên đĩa cục bộ

- `datasets/sample_vn_plates/`: 15 ảnh biển số xe cơ giới Việt Nam công khai gốc dùng cho chức năng đo trực tuyến trên màn hình `/OcrBenchmark` (`POST /api/v1/benchmark`).
- `datasets/bo_anh_test_4_dieu_kien/`: Bộ sản phẩm kiểm thử 04 điều kiện môi trường (60 mẫu ảnh = 15 biển số x 4 điều kiện) kèm tệp nhãn chuẩn và đoạn video luồng cổng mẫu (có thể tái tạo tự động bằng lệnh `.\.venv\Scripts\python.exe scripts\prepare_4cond_testset.py`):
  - `01_BanNgay/`: 15 ảnh chụp ban ngày đủ sáng, rõ nét (`DieuKienAnh = 1`).
  - `02_BanDem/`: 15 ảnh thiếu sáng ban đêm với biến đổi phi tuyến `gamma = 2.3` và nhiễu cảm biến (`DieuKienAnh = 2`).
  - `03_BienNghieng/`: 15 ảnh biển số lắp nghiêng hoặc góc máy lệch `8.5` độ kiểm thử phép nắn nghiêng chiếu ngang Canny (`DieuKienAnh = 4`).
  - `04_BienBan_CheKhuat/`: 15 ảnh biển số mờ nhòe kết hợp vết bùn bám che khuất cục bộ kiểm thử giới hạn OCR, gợi ý mờ Levenshtein và quy trình sửa tay (`DieuKienAnh = 5`).
  - `ground_truth.csv`: Tệp đối chiếu nhãn chuẩn UTF-8 cho toàn bộ 60 mẫu ảnh thuộc 4 thư mục điều kiện.
  - `demo_gate_clip.mp4`: Đoạn video mẫu tại làn cổng (60 khung hình ở 15 FPS, thời lượng 4 giây gồm 2 phương tiện nối tiếp qua cổng) dùng để kiểm thử trực tiếp luồng lấy mẫu ~3 FPS qua `FrameRingBuffer` và gộp trùng phiên xe bằng `PlateSessionCooldownFilter` trên màn hình `/GateMonitor`.

## 2. Chính sách bảo vệ quyền riêng tư trên Git (CLO4)

- Toàn bộ tệp nhị phân ảnh (`.jpg`, `.png`), tệp video (`.mp4`, `.avi`, `.mov`) và tệp nhãn chuẩn chứa chuỗi biển số gốc (`ground_truth.csv`) bên trong `datasets/` đều được loại trừ khỏi kho lưu trữ Git công khai thông qua `.gitignore`.
- Chỉ tệp hướng dẫn `datasets/README.md` và tệp giữ cấu trúc `.gitkeep` được phép xuất hiện trong kho mã nguồn; mọi hình ảnh minh họa đưa vào báo cáo trong `reports/` đều đã được làm mờ và che ký tự định danh.
