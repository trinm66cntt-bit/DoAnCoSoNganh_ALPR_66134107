# THEO DÕI TIẾN ĐỘ ĐỒ ÁN CƠ SỞ NGÀNH (CLO1 - CLO4)
- Đề tài: Nhận diện biển số xe ra/vào cổng (ALPR)
- Sinh viên: Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3
- Giảng viên hướng dẫn: ThS. Trần Viết Thi
- Mốc kiểm tra quá trình (sơ bộ): 11:00 Thứ Ba 15/12/2026 (Phòng NDN 709)
- Hạn hoàn thành cuối: 27/12/2026

## Pha 1 - Chốt báo cáo sơ bộ trước 11:00 ngày 15/12/2026
- [x] CLO1/CLO2: Hoàn thiện 3 tài liệu thiết kế chuẩn học phần NTU (CSDL 3NF 8 bảng, Backend OOP/Big-O, UX/UI Razor MVC) và kịch bản `DB_NhanDienBienSo.sql`
- [x] CLO2: Nạp chạy thật `DB_NhanDienBienSo.sql` lên MS SQL Server (8 bảng 3NF, 4 Composite/Filtered B-Tree Index, 3 Triggers, 47 SP/UDF)
- [x] CLO3: Hoàn thiện Python 3.11 AI Service (`alpr_ai_service/`, OOP 6 giao diện ABC + ONNX CPU + Tiền xử lý + FSM TT58/TT24 + Levenshtein DP); PASS 9/9 unit tests & đo thử 15 ảnh VN công khai (15/15 định vị, độ trễ TB 36.3 ms/ảnh; đối chứng tốc độ với RapidOCR)
- [x] CLO3: Hoàn thiện bản MVP ASP.NET Core MVC (`AlprWebMvc/`, .NET 10) kết nối SQL Server & Python AI, PASS E2E 4/4 tuyến (Trực cổng upload + lưu SP, sửa tay + Audit Log, tra cứu đa năng, thống kê OCR & PCCC)
- [x] CLO4: Tạo ảnh minh họa đã làm mờ/che biển số thật (`reports/masked_screenshots/`) và Báo cáo tiến độ sơ bộ (`reports/BaoCao_TienDo_SoBo_15_12_2026.md`)
- [ ] CLO4: Push GitHub public & gửi Email báo cáo kèm link Git cho Thầy trước 11:00 ngày 15/12/2026

## Pha 2 - Hoàn thiện theo góp ý giảng viên (16/12 -> 27/12/2026)
- [ ] CLO3/CLO4 (16/12 - 19/12): Gán nhãn Ground Truth đầy đủ và mở rộng tập test 50-150 ảnh đủ 4 điều kiện (Ngày, Đêm/Lóa đèn, Nghiêng 2 dòng, Bùn mờ); đo Ablation trước/sau tiền xử lý & FSM, lập ma trận cặp ký tự nhầm
- [ ] CLO2/CLO3 (20/12 - 23/12): Đồng bộ tầng Data sang EF Core `AppDbContext` + `FromSqlRaw` chuẩn SOT355; hoàn thiện đăng nhập phân quyền Cookie (Admin/Guard), 6 danh mục CRUD 5 trang, Dashboard Chart.js 24h + PCCC, OcrBenchmark UI và SignalR real-time
- [ ] CLO1-CLO4 (24/12 - 27/12): Bổ sung sơ đồ PowerDesigner (CDM Merise, BFD, DFD 3 cấp) & SSMS Database Diagram vào báo cáo khoa học chính thức, kiểm duyệt che biển số 100%, chuẩn bị slide & phản biện