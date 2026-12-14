# THEO DÕI TIẾN ĐỘ ĐỒ ÁN CƠ SỞ NGÀNH (CLO1 - CLO4)
- Đề tài: Nhận diện biển số xe ra/vào cổng (ALPR)
- Sinh viên: Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3
- Giảng viên hướng dẫn: ThS. Trần Viết Thi
- Kho mã nguồn công khai: https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107
- Mốc trình bày sơ bộ: 11:00 Thứ Ba 15/12/2026 (Phòng NDN 709) — Hạn cuối: 27/12/2026

## Pha 1 - Hoàn thành trước buổi gặp sơ bộ 15/12/2026
- [x] CLO1/CLO2: 3 tài liệu thiết kế chuẩn học phần NTU (CSDL 3NF 8 bảng, Backend OOP/Big-O, UX/UI Razor MVC) và kịch bản `DB_NhanDienBienSo.sql`
- [x] CLO2: Nạp chạy thật `DB_NhanDienBienSo.sql` lên MS SQL Server (8 bảng 3NF, 4 Composite/Filtered B-Tree Index, 3 Triggers, 47 SP/UDF)
- [x] CLO3: Python 3.11 AI Service (`alpr_ai_service/`, OOP 6 giao diện ABC + ONNX CPU + Tiền xử lý + FSM TT58/TT24 + Levenshtein DP); PASS 9/9 unit tests; đối chứng với RapidOCR; xác minh nhãn Ground Truth 15 ảnh gốc (**15/15 = 100%, CER 0.00%**) và chạy Ablation Stress Test 60 lượt (4 điều kiện × 4 cấu hình)
- [x] CLO2/CLO3: ASP.NET Core MVC (`AlprWebMvc/`, .NET 10) chuẩn hóa **EF Core 10 `AppDbContext` + `FromSqlRaw` / `ExecuteSqlRawAsync`** cho 6 danh mục CRUD, đăng nhập & Audit Log; PASS E2E 13/13 tuyến GET + 6/6 `*_CT` + vòng ghi/xóa thật + Cookie Auth SHA-256 RBAC + 4 màn hình trọng tâm + Tìm mờ Levenshtein + Xuất CSV UTF-8
- [x] CLO4: Đẩy kho mã nguồn công khai lên GitHub, kiểm duyệt che mờ 100% biển số thật trong `reports/`, xuất Báo cáo tiến độ sơ bộ `.docx` & `.md` kèm phân tích phản biện lỗi cùng miền ký tự và tiền xử lý

## Pha 2 - Hoàn thiện theo góp ý giảng viên (16/12 -> 27/12/2026)
- [ ] CLO3/CLO4 (16/12 - 19/12): Thu thập và gán nhãn Ground Truth thật **50–150 ảnh thực tế** đủ 4 điều kiện (Ban ngày, Đêm thật, Lóa đèn thật, Biển bẩn/nghiêng 2 dòng); nâng cấp tiền xử lý từ cố định sang **tiền xử lý thích ứng theo ngưỡng độ sáng/mờ** (khắc phục điểm suy giảm ở nhóm Mờ+Nghiêng vừa phát hiện)
- [ ] CLO2/CLO3 (20/12 - 23/12): Bổ sung SignalR real-time (`GateMonitorHub`, lưu thư viện JS cục bộ offline) và nút chụp Webcam (`getUserMedia`) trên Màn hình 1 theo Tài liệu 03; tinh chỉnh theo góp ý trực tiếp của giảng viên
- [ ] CLO1-CLO4 (24/12 - 27/12): Hoàn thiện báo cáo khoa học chính thức (bổ sung sơ đồ PowerDesigner 16.7: CDM Merise, BFD, DFD 3 cấp và SSMS Database Diagram), rà soát che mờ 100% biển số thật và chuẩn bị slide bảo vệ
