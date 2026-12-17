"""
Structured academic prose, tables, clean academic references, and Appendix A/B/C specifications
for the unified 4-chapter ALPR report (BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx).
All strings strictly obey Gate-5 and Wave-3.2 advisor compliance guards.
"""

from __future__ import annotations

REPO_URL = "https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107"

PREFACE_PARAGRAPHS = [
    (
        "Trong quá trình hiện đại hóa hạ tầng khuôn viên đại học, công tác kiểm soát phương tiện cơ giới "
        "ra vào cổng trường gắn liền với yêu cầu bảo đảm an ninh tài sản, an toàn phòng cháy chữa cháy (PCCC) "
        "và điều tiết giao thông nội bộ. Tại Trường Đại học Nha Trang (NTU), lưu lượng lớn xe mô tô, xe máy điện "
        "và xe ô tô tập trung vào các khung giờ giao ca sáng, trưa tạo áp lực vận hành đáng kể tại các chốt cổng."
    ),
    (
        "Đề tài \"Xây dựng hệ thống nhận diện biển số xe ra/vào cổng (ALPR)\" thuộc học phần Đồ án Cơ sở ngành "
        "Công nghệ Thông tin vận dụng kiến thức từ các học phần Cơ sở dữ liệu (INS330), Hệ quản trị cơ sở dữ liệu "
        "(INS339), Phân tích và thiết kế hệ thống thông tin (INS360), Lập trình hướng đối tượng (SOT331), Kỹ thuật "
        "lập trình (SOT320), Cấu trúc dữ liệu và giải thuật (INS326), Thiết kế và Phát triển ứng dụng Web "
        "(SOT347, SOT355), Mạng máy tính (NEC329) cùng Thống kê máy tính (INS335)."
    ),
    (
        "Hệ thống được tổ chức thành ba tầng độc lập gồm: ứng dụng Web quản trị ASP.NET Core MVC (.NET 10) "
        "kết hợp Entity Framework Core 10, cơ sở dữ liệu Microsoft SQL Server 2025 Standard Developer Edition "
        "(17.0.1000.7) gồm 08 bảng chuẩn 3NF/BCNF, và dịch vụ nhận diện Python 3.11 FastAPI nạp mô hình ONNX "
        "trên CPU. Mã nguồn, kịch bản SQL và tài liệu kiểm thử đã che thông tin định danh phương tiện được lưu trữ "
        f"tại kho GitHub công khai: {REPO_URL}."
    ),
    (
        "Dù đã hoàn thiện các phân hệ phần mềm và thực nghiệm định lượng trên nhiều điều kiện ảnh thực tế, "
        "báo cáo khó tránh khỏi những hạn chế nhất định trong phạm vi thời gian của đồ án cơ sở ngành. Em xin "
        "trân trọng cảm ơn ThS. Trần Viết Thi cùng quý Thầy, Cô Khoa Công nghệ Thông tin, Trường Đại học Nha Trang "
        "đã tận tình giảng dạy và góp ý chuyên môn giúp em hoàn thành đồ án này."
    ),
]

# ==============================================================================
# CHAPTER 1 TABLES & DATA
# ==============================================================================

TABLE_1_1_PAIN_POINTS = {
    "caption": "Bảng 1.1. Tổng hợp 06 bất cập thực tế tại cổng kiểm soát phương tiện khuôn viên trường học",
    "headers": ["Mã", "Hiện trạng bất cập tại cổng", "Hệ quả vận hành & an ninh", "Hướng giải quyết của đề tài"],
    "widths": [1.2, 4.4, 4.8, 5.6],
    "rows": [
        [
            "BC-01",
            "Ùn tắc giờ giao ca (06h45-07h15, 11h15-11h45) do kiểm tra thẻ thủ công mất 8-15 giây mỗi lượt.",
            "Xe dồn ứ ra trục đường Nguyễn Đình Chiểu và Tôn Thất Tùng, gây trễ giờ học.",
            "Nhận diện qua camera trên ONNX Runtime CPU (trễ trung bình 29,6-52,0 ms) kèm phím tắt sửa nhanh Alt+1..3.",
        ],
        [
            "BC-02",
            "Thiếu đối sánh đa lớp giữa lượt vào và lượt ra, dễ bị quay vòng thẻ hoặc gắn biển số khác xe.",
            "Rủi ro mất an ninh tài sản khi phương tiện bị tráo biển số lúc đông xe.",
            "Thủ tục sp_GhiNhanVaDoiSanhVaoRa kiểm tra Anti-Passback và đối sánh 3 lớp (biển số, loại xe, màu sơn HSV).",
        ],
        [
            "BC-03",
            "Lưu hành đan xen biển 5 số (Thông tư 58/2020/TT-BCA), biển định danh (Thông tư 24/2023/TT-BCA) và biển 4 số cũ.",
            "OCR thô xuất chuỗi liền không dấu hoặc nhầm B/8, D/0, S/5 tại seri làm lệch phép so khớp SQL.",
            "Máy trạng thái hữu hạn vị trí (Positional FSM) chuẩn hóa biển Việt Nam và sinh cặp ứng viên kép.",
        ],
        [
            "BC-04",
            "Xe máy điện, ô tô điện tăng nhanh nhưng thiếu công cụ đếm riêng và cảnh báo mật độ theo bãi.",
            "Nguy cơ vượt định mức an toàn PCCC tại các nhà xe có mái che tập trung.",
            "Cột GioiHanXeDienPCCC, SoXeDienDangDo và Trigger trg_KiemTraSucChuaVaCapNhatBaiXe cảnh báo trên Dashboard.",
        ],
        [
            "BC-05",
            "Khi biển số bám bùn hoặc lóa đèn, việc ghi chép giấy tay không để lại vết kiểm toán số hóa.",
            "Khó truy xuất thời điểm và nhân sự xử lý khi đối chiếu sự cố sau ca trực.",
            "Ghi vết qua sp_SuaBienSoThuCong vào bảng LichSuSuaBienSo, khóa sửa/xóa bằng lệnh DENY UPDATE, DELETE.",
        ],
        [
            "BC-06",
            "Giải pháp thương mại dùng đầu đọc thẻ từ RFID chuyên dụng và máy trạm GPU rời có chi phí cao.",
            "Khó nhân rộng đồng loạt cho các cổng phụ và bãi xe phân tán trong trường.",
            "Kiến trúc thuần camera dùng mô hình nhẹ YOLOv9-t và cct-xs-v2 chạy trên CPU phổ thông cùng .NET 10.",
        ],
    ],
}

TABLE_1_2_DBMS_COMPARISON = {
    "caption": "Bảng 1.2. Đối sánh kiến trúc MS SQL Server 2025 với các hệ quản trị cơ sở dữ liệu phổ biến",
    "headers": [
        "Tiêu chí kỹ thuật",
        "MS SQL Server 2025 (17.0.1000.7) (Đã chọn)",
        "MySQL 8.x (InnoDB)",
        "MongoDB (Document NoSQL)",
        "SQLite 3 (Embedded)",
    ],
    "widths": [2.9, 4.3, 3.0, 2.9, 2.9],
    "rows": [
        [
            "Cấu trúc chỉ mục vật lý",
            "Chỉ mục rowstore B-Tree cài đặt vật lý theo cây B+ (B+Tree), hỗ trợ trực tiếp mệnh đề INCLUDE tại trang lá liên kết kép và Filtered Index (WHERE).",
            "InnoDB cũng tổ chức chỉ mục theo cây B+ (B+Tree) hiệu năng cao, nhưng cú pháp chỉ mục phụ chưa tách mệnh đề INCLUDE và Filtered Index bằng WHERE.",
            "Cung cấp chỉ mục B-Tree và Partial Index hiệu quả cho tài liệu JSON, song không tối ưu sẵn cho phép kết nối quan hệ 8 bảng chuẩn hóa.",
            "Cài đặt B-Tree/B+Tree gọn nhẹ kèm Partial Index, nhưng cơ chế khóa ghi mức tệp chưa hướng tới mô hình nhiều tiến trình cổng ghi đồng thời.",
        ],
        [
            "Trigger toàn vẹn liên bảng",
            "Hỗ trợ AFTER Triggers xử lý theo tập hợp (set-based) qua hai bảng ảo inserted và deleted ngay trong giao dịch ACID.",
            "Hỗ trợ Trigger chuẩn mức dòng (FOR EACH ROW), cách viết kiểm tra tổng hợp liên bảng khác mô hình bảng ảo tập hợp của T-SQL.",
            "Xử lý sự kiện thay đổi chủ yếu qua Change Streams bất đồng bộ hoặc đẩy quy tắc kiểm tra sức chứa, PCCC lên tầng ứng dụng.",
            "Hỗ trợ Trigger mức dòng cho ứng dụng cục bộ, thiếu tập câu lệnh thủ tục T-SQL phục vụ giao dịch kiểm soát bãi nhiều bước.",
        ],
        [
            "Thủ tục lưu trữ & Hàm xử lý chuỗi",
            "T-SQL hỗ trợ đóng gói 47 Stored Procedures và 03 UDF, cài đặt được fn_TinhKhoangCachLevenshtein trên mảng 16 byte nhị phân (VARBINARY(16)).",
            "Hỗ trợ đầy đủ Stored Procedures và Functions theo chuẩn SQL/PSM, nhưng khác biệt về kiểu nhị phân cục bộ và tập hàm hệ thống so với T-SQL.",
            "Truy vấn linh hoạt bằng Aggregation Pipeline nhưng không sử dụng Stored Procedure quan hệ SQL để nhúng hàm khoảng cách chỉnh sửa.",
            "Thư viện nhúng không lưu Stored Procedure biên dịch sẵn trong tệp CSDL (hàm mở rộng cần đăng ký từ mã nguồn ứng dụng chủ).",
        ],
        [
            "Phân quyền bảo mật RBAC",
            "Cung cấp ROLE, GRANT EXECUTE và lệnh DENY UPDATE, DELETE có quyền ưu tiên phủ quyết cao hơn GRANT để bảo vệ bảng kiểm toán.",
            "Hỗ trợ quản trị ROLE, GRANT và REVOKE chặt chẽ, nhưng mô hình quyền không dùng lệnh phủ quyết tường minh DENY như SQL Server.",
            "Cung cấp RBAC chi tiết ở mức Database/Collection, song không gắn với cơ chế cấp quyền thực thi từng Stored Procedure quan hệ.",
            "Hoạt động như thư viện đọc/ghi tệp trong tiến trình ứng dụng nên phân quyền dựa vào hệ điều hành thay vì tài khoản CSDL.",
        ],
        [
            "Hệ sinh thái .NET 10 & Đào tạo",
            "Tích hợp trực tiếp với trình điều khiển Microsoft.Data.SqlClient, EF Core 10 và phù hợp với môn học cơ sở của ngành đào tạo Công nghệ thông tin.",
            "Tương thích tốt với .NET qua trình điều khiển cộng đồng/Oracle, nhưng không phải hệ quản trị thực hành chính của học phần INS339 và SOT355.",
            "Phù hợp dữ liệu bán cấu trúc, không hướng tới mục tiêu thực hành chuẩn hóa 3NF/BCNF, thiết kế CDM Merise và ERD quan hệ.",
            "Phù hợp lưu trữ cục bộ đơn trạm hoặc thiết bị nhúng hơn là mô hình máy chủ CSDL tập trung cho nhiều làn cổng trường học.",
        ],
    ],
}

DBMS_CONCLUSION_PARAGRAPH = (
    "Từ kết quả đối sánh tại Bảng 1.2, mặc dù MySQL 8.x, MongoDB và SQLite 3 đều là các hệ quản trị dữ liệu trưởng thành "
    "với cơ chế chỉ mục và tối ưu hóa riêng cho từng miền bài toán, Microsoft SQL Server 2025 (17.0.1000.7) đáp ứng sát nhất "
    "cấu trúc nghiệp vụ của hệ thống kiểm soát cổng nhiều bảng quan hệ. Cụ thể, tổ hợp chỉ mục vật lý cây B+ (B+Tree) kèm "
    "INCLUDE/WHERE, AFTER Trigger tập hợp trên inserted/deleted và lệnh phân quyền DENY giúp khóa chặt tính toàn vẹn giao dịch "
    "ngay tại tầng dữ liệu. Do đó, đề tài quyết định lựa chọn MS SQL Server 2025 làm hệ quản trị cơ sở dữ liệu chính thức để "
    "kết nối với ứng dụng ASP.NET Core MVC (.NET 10), đồng thời đảm bảo phù hợp với môn học cơ sở của ngành đào tạo Công nghệ thông tin."
)

TABLE_1_3_BOM = {
    "caption": "Bảng 1.3. Dự toán kinh phí phần cứng và phần mềm triển khai thử nghiệm cụm cổng hai làn (.NET 10 CPU)",
    "headers": ["STT", "Hạng mục thiết bị / Phần mềm", "Thông số kỹ thuật đề xuất", "SL", "Đơn giá (VNĐ)", "Thành tiền (VNĐ)"],
    "widths": [1.0, 4.1, 5.1, 1.0, 2.3, 2.5],
    "rows": [
        ["1", "Camera IP thân trụ PoE ngoài trời", "2MP Full HD, chống ngược sáng WDR 120dB, chuẩn IP67, ống kính 4-6mm soi làn xe", "02", "1.650.000", "3.300.000"],
        ["2", "Máy tính trạm trực cổng (Mini PC)", "Intel Core i5 (6 nhân), RAM 16GB, SSD NVMe 512GB, màn hình 21.5 inch (không dùng GPU rời)", "01", "8.900.000", "8.900.000"],
        ["3", "Thiết bị chuyển mạch Switch PoE 4+2 cổng", "Cấp nguồn và truyền luồng hình ảnh qua cáp mạng Cat6 từ 2 làn cổng về bốt trực", "01", "850.000", "850.000"],
        ["4", "Đèn pha LED trợ sáng góc hẹp ban đêm", "20W ánh sáng trắng 5000K lắp chéo 30 độ hạn chế lóa phản quang mặt biển số", "02", "250.000", "500.000"],
        ["5", "Trụ đỡ camera, hộp kỹ thuật & cáp Cat6", "Ống thép mạ kẽm cao 1,4m, hộp nguồn IP65, 50m cáp Cat6 ngoài trời và phụ kiện", "01", "1.150.000", "1.150.000"],
        ["6", "Nền tảng phần mềm hệ thống", "ASP.NET Core MVC (.NET 10), EF Core 10, Python 3.11 FastAPI, ONNX Runtime CPU, SQL Server 2025 Express Edition (vận hành miễn phí tới 10 GB; bản Developer dùng phát triển)", "01", "0", "0"],
        ["", "TỔNG CỘNG CHI PHÍ DỰ KIẾN", "Giảm chi phí đầu tư ban đầu nhờ không dùng cổng thẻ từ RFID và máy chủ GPU rời", "", "", "14.700.000"],
    ],
}

# ==============================================================================
# CHAPTER 2 TABLES
# ==============================================================================

TABLE_2_1_DATA_ACCESS = {
    "caption": "Bảng 2.1. Phân vai cơ chế truy cập dữ liệu lai giữa Entity Framework Core 10 và SqlDataReader trong AlprSqlRepository",
    "headers": ["Nhóm nghiệp vụ", "Công nghệ sử dụng", "Phương thức thực thi", "Lý do lựa chọn kỹ thuật"],
    "widths": [3.3, 3.3, 4.4, 5.0],
    "rows": [
        [
            "06 danh mục quản trị CRUD & Đăng nhập",
            "Entity Framework Core 10 (AppDbContext)",
            "FromSqlRaw, ExecuteSqlRawAsync kèm SqlParameter định kiểu",
            "Ánh xạ sang lớp thực thể C# an toàn kiểu, mã nguồn rõ ràng theo học phần SOT355 và ngăn ngừa SQL Injection.",
        ],
        [
            "Tra cứu nhật ký hậu kiểm sửa biển số",
            "Entity Framework Core 10 (AppDbContext)",
            "Gọi thủ tục LichSuSuaBienSo_DS qua tập thực thể không theo dõi (AsNoTracking)",
            "Tận dụng cơ chế quản lý vòng đời kết nối theo phiên yêu cầu HTTP (Scoped) của .NET 10.",
        ],
        [
            "Ghi nhận trực cổng & Đối sánh Vào/Ra 3 lớp",
            "ADO.NET SqlDataReader (Microsoft.Data.SqlClient)",
            "ExecuteReaderAsync gọi sp_GhiNhanVaDoiSanhVaoRa và sp_SuaBienSoThuCong",
            "Đọc trực tiếp bản ghi đối sánh tức thời gồm cờ cảnh báo, ảnh lượt vào đối ứng và bắt thông điệp RAISERROR từ Trigger.",
        ],
        [
            "Thống kê quá tải 24h, PCCC & Bất thường",
            "ADO.NET SqlDataReader đa tập kết quả",
            "NextResultAsync trên sp_ThongKeKhungGioQuaTaiVaPCCC, sp_PhatHienXeRaVaoBatThuong",
            "Đọc tuần tự 2 bảng kết quả khác cấu trúc cột trong một lần gọi thủ tục, giảm số vòng kết nối CSDL.",
        ],
    ],
}

# ==============================================================================
# CHAPTER 3 TABLES
# ==============================================================================

TABLE_3_1_RBAC_MATRIX = {
    "caption": "Bảng 3.1. Ma trận phân quyền chức năng ứng dụng theo 03 vai trò người dùng",
    "headers": ["Nhóm chức năng / Tuyến màn hình", "Admin (VaiTro = 1)", "SecuritySupervisor (VaiTro = 3)", "Guard (VaiTro = 2)"],
    "widths": [6.6, 3.1, 3.4, 2.9],
    "rows": [
        ["Đăng nhập / Đăng xuất (/Account/Login, Logout)", "Được phép", "Được phép", "Được phép"],
        ["Giám sát trực cổng & đối sánh Vào/Ra (/GateMonitor)", "Được phép", "Được phép", "Được phép"],
        ["Sửa biển số thủ công có ghi vết (POST /GateMonitor/QuickManualEdit)", "Được phép", "Được phép", "Được phép"],
        ["Tra cứu nhật ký & tìm mờ Levenshtein (/NhatKyVaoRas)", "Được phép", "Được phép", "Được phép"],
        ["Xuất báo cáo nhật ký CSV UTF-8 (/NhatKyVaoRas/ExportCsv)", "Được phép", "Được phép", "Chặn (403)"],
        ["Nhật ký hậu kiểm sửa tay (/NhatKyVaoRas/AuditLog)", "Được phép", "Được phép", "Chặn (403)"],
        ["Bảng điều khiển vận hành & PCCC (/Dashboard, /ThongKe)", "Được phép", "Được phép", "Chặn (403)"],
        ["Thực nghiệm & đối chứng sai số OCR (/OcrBenchmark)", "Được phép", "Được phép", "Chặn (403)"],
        ["Quản trị 5 danh mục bãi xe, cổng, loại xe, xe ĐK, DS đen", "Đầy đủ CRUD", "Đầy đủ CRUD", "Chặn (403)"],
        ["Quản trị hồ sơ và tài khoản nhân sự (/NhanViens)", "Đầy đủ CRUD", "Chặn (403)", "Chặn (403)"],
    ],
}

TABLE_3_2_BUSINESS_RULES = {
    "caption": "Bảng 3.2. Đặc tả 10 quy tắc nghiệp vụ chính (Business Rules) của hệ thống kiểm soát cổng ALPR",
    "headers": ["Mã QT", "Nội dung quy tắc nghiệp vụ", "Thành phần cưỡng chế thực thi"],
    "widths": [1.5, 8.9, 5.6],
    "rows": [
        ["BR-01", "Nhận diện từ ảnh tĩnh (.jpg, .png) hoặc video làn cổng (.mp4, .avi, .mov lấy mẫu ~3 FPS, gộp phiên Cooldown 7s), không dùng thẻ từ RFID.", "GateMonitorController, AlprGatePipeline, PlateSessionCooldownFilter"],
        ["BR-02", "Chuỗi biển số lưu trữ đối sánh được chuẩn hóa song song theo Thông tư 58/2020/TT-BCA và Thông tư 24/2023/TT-BCA.", "VnPlateFsmPostProcessor, fn_ChuanHoaChuoiBienSo"],
        ["BR-03", "Tách riêng 3 cột BienSoOCRGoc, BienSoHauXuLy và BienSoChinhThuc trên từng dòng nhật ký để đo sai số trước và sau FSM.", "Bảng NhatKyVaoRa, sp_ThongKeSaiSoOCRTheoDieuKienAnh"],
        ["BR-04", "Chặn xe vào khi khu vực bãi tạm đóng bảo trì (TrangThaiKhuVuc = 0) hoặc vượt sức chứa quy đổi SucChuaQuyDoi.", "Trigger trg_KiemTraSucChuaVaCapNhatBaiXe"],
        ["BR-05", "Xe nội bộ tự động lấy LoaiNhienLieu (xăng/điện EV) từ PhuongTienDangKy (xe vãng lai theo chọn mặc định/seri EV); đếm riêng xe điện và bật cảnh báo PCCC (TrangThaiKhuVuc = 2) khi chạm GioiHanXeDienPCCC.", "GateMonitorController, sp_GhiNhanVaDoiSanhVaoRa, trg_KiemTraSucChuaVaCapNhatBaiXe"],
        ["BR-06", "Cảnh báo Anti-Passback (CoCanhBao = 2) khi biển số vào mới lúc lượt vào cũ chưa đóng, hoặc ra bãi không có lượt vào.", "sp_GhiNhanVaDoiSanhVaoRa, IX_NhatKyVaoRa_DoiSanhBienSo"],
        ["BR-07", "Đối sánh lớp 3: cảnh báo nghi tráo biển (CoCanhBao = 3) khi loại xe hoặc màu sơn lúc ra khác lúc vào hoặc hồ sơ đăng ký.", "YoloOnnxPlateDetector.extract_core_hsv_color, sp_GhiNhanVaDoiSanhVaoRa"],
        ["BR-08", "Quét danh sách đen khớp chính xác và khớp mờ Levenshtein <= 1; chặn đăng ký xe nội bộ thuộc danh sách đen mức >= 2.", "sp_GhiNhanVaDoiSanhVaoRa, trg_ChanDangKyXeThuocDanhSachDen"],
        ["BR-09", "Thao tác sửa biển số thủ công bắt buộc kèm lý do, số giây thao tác, ghi vào LichSuSuaBienSo và bật cờ DaSuaTay = 1.", "sp_SuaBienSoThuCong, trg_DongBoSuaBienSoThuCong"],
        ["BR-10", "Chỉ lưu đường dẫn tệp ảnh trên đĩa (không lưu BLOB); khóa quyền xóa nhật ký và sửa/xóa lịch sử hậu kiểm của ca trực.", "VARCHAR(255) đường dẫn ảnh, Role_NhanVienTrucCong (DENY)"],
    ],
}

TABLE_3_3_BFD_FUNCTIONS = {
    "caption": "Bảng 3.3. Danh mục phân rã 04 nhóm chức năng mức 1 và 15 chức năng lá theo sơ đồ BFD",
    "headers": ["Mã nhánh", "Nhóm chức năng mức 1", "Các chức năng lá mức 2 (15 chức năng)", "Tác nhân sử dụng"],
    "widths": [1.7, 3.9, 7.3, 3.1],
    "rows": [
        [
            "1.0",
            "Quản lý truy cập & danh mục hệ thống",
            "1.1 Đăng nhập SHA-256 & phiên xác thực Cookie; 1.2 Quản lý nhân viên & phân quyền (NhanVien); 1.3 Quản lý khu vực bãi & định mức PCCC (KhuVucBaiXe); 1.4 Quản lý cổng kiểm soát & loại xe (CongKiemSoat, LoaiPhuongTien).",
            "Quản trị viên, Bảo vệ & An ninh (mục 1.1), An ninh PCCC (mục 1.3, 1.4)",
        ],
        [
            "2.0",
            "Quản lý hồ sơ xe nội bộ & danh sách đen",
            "2.1 Quản lý phương tiện đăng ký (PhuongTienDangKy); 2.2 Kiểm tra chặn đăng ký xe thuộc danh sách đen (Trigger mức >= 2); 2.3 Quản lý danh sách đen cảnh báo (DanhSachDen).",
            "Quản trị viên, Cán bộ an ninh PCCC",
        ],
        [
            "3.0",
            "Nhận diện AI, đối sánh vào/ra & hậu kiểm cổng",
            "3.1 Tiếp nhận ảnh/video & phát hiện biển số (YOLOv9-t ONNX, gộp phiên Cooldown 7s); 3.2 Tiền xử lý, đọc OCR & hậu xử lý FSM TT58/TT24; 3.3 Đối sánh vào/ra 3 lớp, Anti-Passback & quét DS đen; 3.4 Sửa biển số thủ công & ghi vết (LichSuSuaBienSo).",
            "Bảo vệ trực cổng, Cán bộ an ninh PCCC, Quản trị viên",
        ],
        [
            "4.0",
            "Tra cứu nhật ký, thống kê PCCC & thực nghiệm OCR",
            "4.1 Tra cứu nhật ký đa năng (theo biển số, thời gian), tìm mờ Levenshtein & xuất CSV; 4.2 Giám sát Dashboard 24h, sức chứa & trần PCCC xe điện; 4.3 Phát hiện xe lưu trú quá hạn & tổng hợp lượt bất thường; 4.4 Kiểm thử lô 15 ảnh mẫu & thống kê sai số OCR theo ảnh.",
            "Quản trị viên, An ninh PCCC, Bảo vệ (tra cứu mục 4.1)",
        ],
    ],
}

TABLE_3_4_USECASES = {
    "caption": "Bảng 3.4. Đặc tả tóm tắt 05 ca sử dụng (Use-case) chính của hệ thống",
    "headers": ["Mã UC", "Tên ca sử dụng", "Tác nhân chính", "Tiền điều kiện & Luồng xử lý chính"],
    "widths": [1.5, 3.6, 2.8, 8.1],
    "rows": [
        [
            "UC-01",
            "Nhận diện ảnh/video và ghi nhận lượt xe qua cổng",
            "Guard, Admin, SecuritySupervisor",
            "Đã đăng nhập và chọn cổng. Tải ảnh (.jpg/.png) hoặc video (.mp4/.avi/.mov) -> gọi FastAPI POST /api/v1/recognize hoặc /api/v1/recognize-video (~3 FPS, gộp trùng Cooldown 7s) -> hiển thị biển sau FSM, màu HSV -> gọi sp_GhiNhanVaDoiSanhVaoRa lưu giao dịch và cảnh báo.",
        ],
        [
            "UC-02",
            "Sửa biển số thủ công và tái đối sánh",
            "Guard, Admin, SecuritySupervisor",
            "Khi biển mờ bùn hoặc che khuất, người trực nhấn phím tắt Alt+1..3 chọn ứng viên Levenshtein hoặc nhập biển đúng kèm lý do -> POST /GateMonitor/QuickManualEdit gọi sp_SuaBienSoThuCong -> ghi LichSuSuaBienSo, bật DaSuaTay = 1 và khớp lại lượt vào mở.",
        ],
        [
            "UC-03",
            "Tra cứu nhật ký theo biển số, thời gian & hậu kiểm",
            "Guard, Admin, SecuritySupervisor",
            "Nhập từ khóa biển số, chọn mốc Từ thời gian, Đến thời gian hoặc bật Tìm mờ Levenshtein (d <= 2) -> gọi sp_TraCuuNhatKyDaNang trên chỉ mục IX_NhatKyVaoRa_ThoiGianQuaCong, xem hộp thoại đối chiếu ảnh, vết sửa tay và xuất CSV.",
        ],
        [
            "UC-04",
            "Giám sát mật độ quá tải và cảnh báo PCCC",
            "Admin, SecuritySupervisor",
            "Truy cập /Dashboard hoặc /ThongKe -> gọi sp_ThongKeKhungGioQuaTaiVaPCCC và sp_PhatHienXeRaVaoBatThuong -> dựng biểu đồ Chart.js 24 giờ, thanh cảnh báo trần xe điện PCCC từng bãi và danh sách xe đỗ quá hạn > 24 giờ.",
        ],
        [
            "UC-05",
            "Thực nghiệm Ablation đánh giá sai số OCR",
            "Admin, SecuritySupervisor",
            "Truy cập /OcrBenchmark -> bật/tắt công tắc Tiền xử lý và Hậu xử lý FSM -> gọi POST /api/v1/benchmark trên 15 ảnh mẫu (mặc định ẩn ký tự giữa bảo mật riêng tư) và kết xuất bảng thống kê sai số theo 5 điều kiện ảnh.",
        ],
    ],
}

TABLE_3_5_DB_OVERVIEW = {
    "caption": "Bảng 3.5. Tổng quan 08 bảng dữ liệu chuẩn 3NF và BCNF trong cơ sở dữ liệu DB_NhanDienBienSo",
    "headers": ["STT", "Tên bảng vật lý", "Khóa chính (PK)", "Khóa ngoại / Ràng buộc UNIQUE", "Vai trò lưu trữ trong hệ thống"],
    "widths": [1.0, 3.4, 2.5, 4.3, 4.8],
    "rows": [
        ["1", "LoaiPhuongTien", "MaLoaiPT", "UQ(TenLoaiPT)", "Danh mục 5 loại phương tiện, số dòng biển mặc định (1, 2) và hệ số chiếm chỗ (1..10)."],
        ["2", "KhuVucBaiXe", "MaKhuVuc", "UQ(TenKhuVuc)", "Danh mục bãi đỗ, sức chứa quy đổi, trần xe điện PCCC và bộ đếm chỗ đang chiếm."],
        ["3", "CongKiemSoat", "MaCong", "FK(MaKhuVuc)", "Danh mục làn cổng vào, ra, hỗn hợp và địa chỉ nguồn camera gắn với từng bãi xe."],
        ["4", "NhanVien", "MaNV", "UQ(DienThoai), UQ(TenDangNhap)", "Hồ sơ nhân sự, mật khẩu băm SHA-256 và vai trò (1: Admin, 2: Guard, 3: SecuritySupervisor)."],
        ["5", "PhuongTienDangKy", "MaPT (IDENTITY)", "UQ(BienSoDangKy), FK(MaLoaiPT)", "Hồ sơ xe nội bộ của sinh viên, giảng viên đăng ký dài hạn (màu sơn, nhiên liệu, hạn đăng ký)."],
        ["6", "DanhSachDen", "MaDSDen (IDENTITY)", "UQ(BienSoCanhBao), FK(MaNVTao)", "Danh sách biển số cảnh báo an ninh hoặc vi phạm nội quy theo 3 mức độ."],
        ["7", "NhatKyVaoRa", "MaNhatKy (BIGINT)", "FK tự tham chiếu MaLuotVaoLienKet, FK(MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy)", "Bảng giao dịch lưu sự kiện qua cổng, tách 3 cột biển số OCR/FSM/Chính thức, độ trễ và cờ cảnh báo."],
        ["8", "LichSuSuaBienSo", "MaLichSuSua (BIGINT)", "FK(MaNhatKy), FK(MaNVSua)", "Nhật ký kiểm toán lưu biển trước sửa, sau sửa, lý do sửa và số giây thao tác."],
    ],
}

TABLE_3_6_INDEXES = {
    "caption": "Bảng 3.6. Thiết kế 04 chỉ mục B-Tree (cấu trúc vật lý B+Tree) trong DB_NhanDienBienSo",
    "headers": ["Tên chỉ mục", "Bảng đích", "Khóa sắp xếp & Cột trang lá (INCLUDE / WHERE)", "Mục tiêu tối ưu truy vấn"],
    "widths": [4.2, 2.5, 5.3, 4.0],
    "rows": [
        [
            "IX_NhatKyVaoRa_DoiSanhBienSo",
            "NhatKyVaoRa",
            "Khóa: (BienSoChinhThuc ASC, HuongVaoRa ASC, TrangThaiLuot ASC, ThoiGianQuaCong DESC); INCLUDE: MaLoaiPT, LoaiNhienLieu, MauXeNhanDien, 2 cột ảnh, MaCong",
            "Tìm lượt vào đang mở và đối sánh 3 lớp, Anti-Passback tại tầng nút lá B+Tree theo thời gian O(log D), tránh Key Lookup.",
        ],
        [
            "IX_NhatKyVaoRa_ThoiGianQuaCong",
            "NhatKyVaoRa",
            "Khóa: (ThoiGianQuaCong DESC, HuongVaoRa ASC); INCLUDE: BienSoChinhThuc, LoaiNhienLieu, MaCong, MaLoaiPT, DieuKienAnh, DoTreXuLyMs, CoCanhBao",
            "Tăng tốc quét dải trang lá liên kết kép khi lọc khoảng thời gian trên /NhatKyVaoRas và thống kê 24 giờ, PCCC, OCR.",
        ],
        [
            "IX_PhuongTienDangKy_HieuLuc",
            "PhuongTienDangKy",
            "Khóa: (BienSoDangKy ASC, TrangThaiDangKy ASC); INCLUDE: MaPT, MaLoaiPT, LoaiNhienLieu, MauSacDangKy, HoTenNguoiDangKy, NgayHetHan",
            "Tra cứu nhanh chủ xe nội bộ, nhiên liệu và màu sơn đăng ký ngay khi phương tiện vào làn cổng.",
        ],
        [
            "IX_DanhSachDen_DangKichHoat",
            "DanhSachDen",
            "Khóa: (BienSoCanhBao ASC); INCLUDE: MucDoCanhBao, LyDoDuaVao; Bộ lọc: WHERE DangKichHoat = 1",
            "Filtered Index chỉ lưu các biển số đang bật cảnh báo, giúp cây chỉ mục nhỏ gọn khi quét an ninh mỗi lượt xe.",
        ],
    ],
}

TABLE_3_7_TRIGGERS = {
    "caption": "Bảng 3.7. Đặc tả 03 Trigger bảo toàn toàn vẹn dữ liệu liên bảng trên MS SQL Server 2025",
    "headers": ["Tên Trigger", "Bảng & Sự kiện", "Cơ chế xử lý trên bảng ảo inserted / deleted"],
    "widths": [4.6, 3.1, 8.3],
    "rows": [
        [
            "trg_KiemTraSucChuaVaCapNhatBaiXe",
            "NhatKyVaoRa (FOR INSERT, UPDATE)",
            "Khi thêm lượt vào mở: kiểm tra bãi không đóng bảo trì (TrangThaiKhuVuc = 0) và chỗ tăng theo HeSoChiemCho không vượt SucChuaQuyDoi (vi phạm sẽ gọi RAISERROR và ROLLBACK TRAN), sau đó cộng SoChoDangChiem, SoXeDienDangDo và bật TrangThaiKhuVuc = 2 nếu chạm GioiHanXeDienPCCC. Khi đóng lượt vào (TrangThaiLuot 1 -> 2 hoặc 4): tự động trừ trả chỗ đỗ và số xe điện.",
        ],
        [
            "trg_DongBoSuaBienSoThuCong",
            "LichSuSuaBienSo (FOR INSERT, UPDATE)",
            "Kiểm tra nhân viên sửa đang làm việc (TrangThaiLamViec = 1) và BienSoSauSua dài >= 5 ký tự; cập nhật ngược cột BienSoChinhThuc, bật DaSuaTay = 1 trên NhatKyVaoRa và quét lại DanhSachDen đang kích hoạt để bật CoCanhBao = 1 nếu trùng khớp.",
        ],
        [
            "trg_ChanDangKyXeThuocDanhSachDen",
            "PhuongTienDangKy (FOR INSERT, UPDATE)",
            "Đối chiếu tập bản ghi inserted với DanhSachDen; nếu biển số có TrangThaiDangKy = 1 nhưng thuộc danh sách đen đang kích hoạt ở mức MucDoCanhBao >= 2 thì hủy giao dịch (ROLLBACK TRAN), từ chối cấp quyền lưu hành nội bộ.",
        ],
    ],
}

TABLE_3_8_BIG_O = {
    "caption": "Bảng 3.8. Phân tích độ phức tạp thời gian và bộ nhớ phụ của các giải thuật tự cài đặt",
    "headers": ["Thành phần / Phương thức", "Lớp cài đặt", "Thời gian", "Bộ nhớ phụ", "Ý nghĩa kỹ thuật trong luồng nhận diện"],
    "widths": [3.8, 3.2, 2.3, 2.0, 4.7],
    "rows": [
        ["push_frame / pop_latest", "FrameRingBuffer", "O(1)", "O(1)", "Ghi đè ô đệm đơn có khóa luồng Lock, giữ khung hình mới nhất không trễ hàng đợi."],
        ["update_and_check", "PlateSessionCooldownFilter", "O(1) TB / O(K * L^2)", "O(K)", "Tra bảng băm biển số kết hợp gộp mờ Levenshtein <= 1 trên K phiên hoạt động trong cửa sổ 7s."],
        ["compute_iou", "YoloOnnxPlateDetector", "O(1)", "O(1)", "Tính tỷ số diện tích phần giao trên diện tích phần hợp giữa 2 khung chữ nhật dự đoán."],
        ["greedy_nms", "YoloOnnxPlateDetector", "O(M log M + M^2)", "O(M)", "Sắp xếp M khung vượt ngưỡng 0,35 giảm dần và loại các khung chồng lấp có IoU > 0,45."],
        ["extract_core_hsv_color", "YoloOnnxPlateDetector", "O(W_r * H_r)", "O(W_r * H_r)", "Chuyển vùng thân xe sang HSV và lấy trung vị phân loại 7 màu sơn phục vụ đối sánh lớp 3."],
        ["estimate_image_condition", "PlatePreprocessor", "O(W_p * H_p)", "O(W_p * H_p)", "Tính độ sáng trung bình, tỷ lệ điểm lóa và phương sai Laplacian (< 55,0) gán DieuKienAnh 1..5."],
        ["deskew_plate (10 góc Canny)", "PlatePreprocessor", "O(10 * W_p * H_p)", "O(W_p * H_p)", "Dò biên Canny và xoay thử 10 góc (-15..+15 độ), chọn góc tăng phương sai chiếu ngang > 12%."],
        ["apply_gamma_lut (256 mức)", "PlatePreprocessor", "O(W_p * H_p)", "O(256) = O(1)", "Biến đổi mức xám thiếu sáng (gamma 0,60) hoặc nén lóa (gamma 1,55) qua tra mảng O(1)/điểm ảnh."],
        ["normalize_and_repair (FSM)", "VnPlateFsmPostProcessor", "O(L) ~ O(1)", "O(1)", "Duyệt L <= 9 ký tự kiểm tra mã tỉnh 11..99, lọc seri cấm I/J/O/Q/W và sinh ứng viên kép TT58/TT24."],
        ["levenshtein_dp & T-SQL UDF", "VnPlateFsmPostProcessor / SQL", "O(n * m)", "O(m)", "Quy hoạch động hai hàng trượt (Python) và mảng 16 byte nhị phân VARBINARY(16) (T-SQL)."],
    ],
}

TABLE_3_9_WEB_ROUTES = {
    "caption": "Bảng 3.9. Ánh xạ 12 Controllers và hệ thống Razor Views thực tế trong dự án AlprWebMvc (.NET 10)",
    "headers": ["STT", "Controller (.cs)", "Tuyến View (.cshtml) tiêu biểu", "Thủ tục SQL / Dịch vụ AI tích hợp"],
    "widths": [1.0, 3.8, 5.2, 6.0],
    "rows": [
        ["1", "AccountController", "Views/Account/Login.cshtml, AccessDenied.cshtml", "NhanVien_DS, băm SHA-256, phát hành Cookie phiên làm việc 8 giờ"],
        ["2", "GateMonitorController", "Views/GateMonitor/Index.cshtml", "POST /api/v1/recognize & /recognize-video, sp_GhiNhanVaDoiSanhVaoRa, QuickManualEdit (sp_SuaBienSoThuCong)"],
        ["3", "NhatKyVaoRasController", "Views/NhatKyVaoRas/Index.cshtml, AuditLog.cshtml", "sp_TraCuuNhatKyDaNang (lọc biển số, thời gian), fn_TinhKhoangCachLevenshtein, LichSuSuaBienSo_DS"],
        ["4", "DashboardController", "Views/Dashboard/Index.cshtml", "sp_ThongKeKhungGioQuaTaiVaPCCC, sp_PhatHienXeRaVaoBatThuong (Chart.js cục bộ)"],
        ["5", "ThongKeController", "Views/ThongKe/Index.cshtml", "sp_ThongKeKhungGioQuaTaiVaPCCC, sp_ThongKeSaiSoOCRTheoDieuKienAnh"],
        ["6", "OcrBenchmarkController", "Views/OcrBenchmark/Index.cshtml", "POST /api/v1/benchmark (Ablation 15 ảnh mẫu), sp_ThongKeSaiSoOCRTheoDieuKienAnh"],
        ["7", "PhuongTienDangKysController", "Views/PhuongTienDangKys/Index, Create, Edit, Delete, _Form", "PhuongTienDangKy_DS, _CT, _Them, _Sua, _Xoa (bắt thông báo Trigger danh sách đen)"],
        ["8", "DanhSachDensController", "Views/DanhSachDens/Index, Create, Edit, Delete, _Form, _Badge", "DanhSachDen_DS, _CT, _Them, _Sua, _Xoa"],
        ["9", "KhuVucBaiXesController", "Views/KhuVucBaiXes/Index, Create, Edit, Delete, _Form", "KhuVucBaiXe_DS, _CT, _Them, _Sua, _Xoa (cấu hình trần PCCC xe điện)"],
        ["10", "CongKiemSoatsController", "Views/CongKiemSoats/Index, Create, Edit, Delete, _Form", "CongKiemSoat_DS, _CT, _Theo_KhuVuc, _Them, _Sua, _Xoa"],
        ["11", "LoaiPhuongTiensController", "Views/LoaiPhuongTiens/Index, Create, Edit, Delete, _Form", "LoaiPhuongTien_DS, _CT, _Them, _Sua, _Xoa"],
        ["12", "NhanViensController", "Views/NhanViens/Index, Create, Edit, Delete, _Form", "NhanVien_DS, _CT, _Them, _Sua, _Xoa (giới hạn riêng vai trò Admin)"],
    ],
}

TABLE_3_10_OCR_BENCHMARK = {
    "caption": "Bảng 3.10. Kết quả đo đối chứng trực tiếp giữa fast-alpr (cct-xs-v2) và RapidOCR trên CPU Windows",
    "headers": ["Tiêu chí đánh giá (15 ảnh biển số thực tế)", "fast-alpr (cct-xs-v2 ONNX) (Đã chọn)", "RapidOCR (ONNX CPU) (Đối chứng)"],
    "widths": [5.4, 5.3, 5.3],
    "rows": [
        ["Dung lượng tệp trọng số ONNX", "Xấp xỉ 3,2 MB (kèm YOLOv9-t ~7,4 MB)", "Tổ hợp 3 tệp Det + Cls + Rec (~14,8 MB)"],
        ["Độ trễ suy luận trung bình trên CPU", "29,6 đến 42,9 ms/ảnh (đạt ngưỡng < 60 ms)", "195,0 đến 858,0 ms/ảnh (chậm hơn 8 đến 10 lần)"],
        ["Khả năng đọc biển 1 dòng & mô tô 2 dòng", "Đọc đúng 15/15 mẫu (100%), ghép đúng thứ tự 2 dòng", "Bỏ sót dòng trên ở 2 ảnh biển 2 dòng, lặp ký tự ở 3 ảnh"],
        ["Tính khả thi vận hành tại bốt cổng", "Phù hợp trên Mini PC phổ thông không lắp GPU rời", "Dễ gây trễ hàng đợi khi nhiều xe nối đuôi giờ giao ca"],
    ],
}

TABLE_3_11_ABLATION = {
    "caption": "Bảng 3.11. Kết quả thực nghiệm Ablation 60 lượt đo trên bộ dữ liệu 04 điều kiện ảnh (datasets/bo_anh_test_4_dieu_kien/)",
    "headers": [
        "Nhóm điều kiện kiểm thử (15 mẫu/nhóm)",
        "Raw OCR (Đúng ký tự / Đúng chuẩn VN / CER)",
        "Preprocess Only (Đúng ký tự / Đúng chuẩn VN / CER)",
        "FSM Only (Đúng ký tự / Đúng chuẩn VN / CER)",
        "Full Pre + FSM (Đúng ký tự / Đúng chuẩn VN / CER / Trễ TB)",
    ],
    "widths": [3.5, 2.9, 3.0, 3.0, 3.6],
    "rows": [
        [
            "1. Ban ngày đủ sáng, rõ nét (01_BanNgay)",
            "15/15 (100%) / 0% / 0,00%",
            "15/15 (100%) / 0% / 0,00%",
            "15/15 (100%) / 100% / 0,00%",
            "15/15 (100%) / 100% / 0,00% / 42,73 ms",
        ],
        [
            "2. Ban đêm thiếu sáng, gamma 2,3 (02_BanDem)",
            "11/15 (73,3%) / 0% / 14,40%",
            "11/15 (73,3%) / 0% / 14,40%",
            "11/15 (73,3%) / 73,3% / 14,40%",
            "11/15 (73,3%) / 73,3% / 14,40% / 40,60 ms",
        ],
        [
            "3. Biển số xoay nghiêng góc 8,5 độ (03_BienNghieng)",
            "11/15 (73,3%) / 0% / 16,00%",
            "10/15 (66,7%) / 0% / 16,80%",
            "11/15 (73,3%) / 73,3% / 16,00%",
            "10/15 (66,7%) / 66,7% / 16,80% / 37,60 ms",
        ],
        [
            "4. Biển số mờ bẩn, che khuất cục bộ (04_BienBan_CheKhuat)",
            "10/15 (66,7%) / 0% / 15,20%",
            "10/15 (66,7%) / 0% / 15,20%",
            "10/15 (66,7%) / 66,7% / 15,20%",
            "10/15 (66,7%) / 66,7% / 15,20% / 41,00 ms",
        ],
    ],
}

TABLE_3_12_EDGE_CASES = {
    "caption": "Bảng 3.12. Phân tích phản biện 05 ca biên thực tế ngoài tập chuẩn về lỗi OCR và giới hạn hậu xử lý (CLO4)",
    "headers": [
        "Ca biên",
        "Mẫu thực tế -> Kết quả xuất (đã ẩn số giữa)",
        "Hiện tượng & Nguyên nhân kỹ thuật gốc",
        "Tác động liên tầng & Cơ chế phòng thủ / Khắc phục",
    ],
    "widths": [1.4, 3.6, 5.5, 5.5],
    "rows": [
        [
            "Ca 1",
            "62-F3 0**2 -> 02F-3**2 (mô tô 2 dòng 4 số rơi sang khuôn ô tô 5 số)",
            "Đinh vít bắt biển dính sát nét cong trên làm số 6 bị đọc nhầm thành 0 (chuỗi 8 ký tự 02F30**2). Do mã giả 02 không nằm trong tập tỉnh mô tô 4 số {53..58}, nhánh 8 ký tự của FSM gán sang khuôn ô tô car5 (LP03).",
            "Khi lưu vào NhatKyVaoRa, Trigger trg_KiemTraSucChuaVaCapNhatBaiXe trừ 4 đơn vị chỗ đỗ (HeSoChiemCho = 4 của LP03) thay vì 1 chỗ của LP01. Khắc phục: lọc danh sách đúng 63 mã tỉnh kết hợp tỷ số khung bao W/H.",
        ],
        [
            "Ca 2",
            "59-D2 ***.9x -> 59D-2**.69 (băng keo đen che số cuối, độ tin cậy 99,95%)",
            "Ký tự cuối bị dán băng keo đen làm chuỗi nhận diện hụt từ 9 xuống 8 ký tự nên rơi vào khuôn ô tô 8 ký tự, nhưng mô hình OCR vẫn báo độ tin cậy trung bình 99,95% trên 8 ký tự còn lại.",
            "Cho thấy điểm tin cậy đầu ra của mô hình OCR không thể dùng làm chốt chặn đơn lẻ. Hệ thống cảnh báo lệch loại xe/lượt vào ở đối sánh lớp 3 và hỗ trợ bảo vệ sửa tay qua sp_SuaBienSoThuCong lưu vào LichSuSuaBienSo.",
        ],
        [
            "Ca 3",
            "51H-***.87 -> 11H-***.87 (góc chụp xiên ngang làm co nét số 5 thành 1)",
            "Biến dạng phối cảnh ngang góc hẹp làm nét ngang chữ số 5 co hẹp giống chữ số 1. Vì mã 11 (Cao Bằng) vẫn thuộc dải mã tỉnh hợp lệ 11..99 nên FSM cú pháp chấp nhận.",
            "Được bù đắp bởi bước gợi ý ứng viên khoảng cách Levenshtein d = 1 trên danh sách xe đang đỗ trong bãi (khớp biển 51H-***.87 đang mở lượt vào) để bảo vệ nhấn Alt+1 xác nhận dưới 3 giây.",
        ],
        [
            "Ca 4",
            "Biển số Nhật Bản 2955 -> giữ nguyên 2955 (valid_vn = False)",
            "Biển số nước ngoài chỉ có 4 chữ số Latin kèm ký tự Kanji/Hiragana ngoài bộ từ vựng. Chuỗi sau lọc strip_plate có độ dài 4 (< 7 ký tự tối thiểu của biển cơ giới Việt Nam).",
            "Cơ chế chặn an toàn trong normalize_and_repair trả về valid_vn = False, giữ nguyên chuỗi thô 2955 mà không chèn dấu gạch/chấm giả, chuyển nhân viên trực cổng xử lý ngoại lệ khách vãng lai.",
        ],
        [
            "Ca 5",
            "Khung hình 2 biển số nghiêng 38 độ -> đọc đúng 43-G1 ***.34 trong 55 ms",
            "Hai xe lọt cùng khung hình với góc nghiêng 38 độ (vượt dải quét -15..+15 độ của deskew_plate). Giải thuật tham lam Greedy NMS xếp hạng độ tin cậy chọn đúng khung biển chính gần camera nhất.",
            "Mô hình OCR cct-xs-v2-global-model huấn luyện sẵn trên tập biển đa góc chụp vẫn đọc đúng cả 2 dòng biển 43-G1 ***.34 với tổng độ trễ 55 ms trên CPU.",
        ],
    ],
}

# ==============================================================================
# ACADEMIC BIBLIOGRAPHY (CLEAN CITATIONS ONLY - ZERO LOCAL FILENAMES)
# ==============================================================================

REFERENCES_LIST = [
    "[1] Bộ Công an (2020), Thông tư số 58/2020/TT-BCA ngày 16/06/2020 quy định quy trình cấp, thu hồi đăng ký, biển số phương tiện giao thông cơ giới đường bộ.",
    "[2] Bộ Công an (2023), Thông tư số 24/2023/TT-BCA ngày 01/07/2023 quy định về cấp, thu hồi đăng ký, biển số xe cơ giới.",
    "[3] Nguyễn Đức Thuần (2007), Giáo trình Cơ sở dữ liệu, Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[4] Khoa Công nghệ Thông tin, Trường Đại học Nha Trang (2025), Bài giảng Phân tích và thiết kế hệ thống thông tin.",
    "[5] Khoa Công nghệ Thông tin, Trường Đại học Nha Trang (2025), Bài giảng Hệ quản trị cơ sở dữ liệu.",
    "[6] Khoa Công nghệ Thông tin, Trường Đại học Nha Trang (2025), Bài giảng Lập trình hướng đối tượng.",
    "[7] Khoa Công nghệ Thông tin, Trường Đại học Nha Trang (2025), Bài giảng Cấu trúc dữ liệu và giải thuật.",
    "[8] Khoa Công nghệ Thông tin, Trường Đại học Nha Trang (2025), Tài liệu giảng dạy Thiết kế Web và Phát triển ứng dụng Web với ASP.NET Core MVC.",
    "[9] Khoa Công nghệ Thông tin, Trường Đại học Nha Trang (2025), Tài liệu giảng dạy Thống kê máy tính với Python.",
    "[10] Microsoft Corporation (2025), ASP.NET Core MVC in .NET 10 and Entity Framework Core 10 Documentation, https://learn.microsoft.com/en-us/aspnet/core/.",
    "[11] Microsoft Corporation (2025), Microsoft SQL Server 2025 Database Engine and Rowstore B+Tree Index Design Guide, https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-index-design-guide.",
    "[12] ONNX Runtime & OpenCV Contributors (2025), ONNX Runtime CPU Execution Provider and OpenCV 4 Technical Documentation, https://onnxruntime.ai/docs/.",
]

# ==============================================================================
# CHAPTER 4 OFFICIAL CLO1-CLO4 RUBRIC ALIGNMENT TABLE
# ==============================================================================

TABLE_4_1_CLO_RUBRIC = {
    "caption": "Bảng 4.1. Đối chiếu kết quả thực hiện đồ án với chuẩn đầu ra học phần chính thức (CLO1 đến CLO4)",
    "headers": ["Mã CLO", "Yêu cầu chuẩn đầu ra học phần của đề tài ALPR", "Kết quả hiện thực & Vị trí minh chứng"],
    "widths": [1.6, 6.5, 7.9],
    "rows": [
        [
            "CLO1",
            "Xác định bài toán với đầu vào ảnh hoặc video xe qua cổng; đầu ra gồm chuỗi biển số, thời gian, ảnh chụp và kết quả tra cứu dưới quy chuẩn biển số Việt Nam và điều kiện ngày, đêm, nghiêng, bẩn/che khuất.",
            "Tiếp nhận ảnh (.jpg, .png) và video cổng (.mp4, .avi, .mov) tại /GateMonitor; xuất biển chuẩn hóa TT58/TT24, thời điểm tới giây, ảnh toàn cảnh, ảnh cắt và kết quả đối sánh 3 lớp, DS đen, Anti-Passback (Chương 1, Mục 3.1, 3.6).",
        ],
        [
            "CLO2",
            "Thiết kế kiến trúc các mô-đun phát hiện vùng biển số, nhận dạng ký tự OCR, hậu xử lý chuẩn hóa FSM, lưu trữ nhật ký xe vào/ra và giao diện tra cứu theo biển số và thời gian.",
            "Thiết kế 06 giao diện OOP ABC, CSDL 8 bảng 3NF/BCNF DB_NhanDienBienSo.sql (4 chỉ mục B+Tree, tệp mô hình designs/*.cdm, *.pdm) và trang /NhatKyVaoRas lọc theo biển số (chính xác, Levenshtein d <= 2) và khoảng thời gian tuThoiGian, denThoiGian (Mục 2.4, 3.5, 3.6).",
        ],
        [
            "CLO3",
            "Cài đặt hoàn chỉnh pipeline nhận diện, kiểm thử độ chính xác và độ trễ xử lý theo từng điều kiện ảnh, hoàn thiện chức năng sửa biển số thủ công và tài liệu hướng dẫn sử dụng.",
            "Tích hợp FastAPI ONNX CPU (:8000, gộp phiên video ~3 FPS qua FrameRingBuffer & PlateSessionCooldownFilter) với Web .NET 10 (:5000), đạt 21/21 unit tests; kiểm thử 4 điều kiện ảnh + video 02 xe (Mục 3.7); sửa tay Alt+1..3 lưu LichSuSuaBienSo; hướng dẫn tại Phụ lục 3.",
        ],
        [
            "CLO4",
            "Trình bày báo cáo theo đúng biểu mẫu quy định chung, phân tích phản biện các lỗi nhận dạng OCR và chỉ rõ giới hạn của bước hậu xử lý biển số.",
            "Báo cáo thống nhất 04 chương theo biểu mẫu chung Khoa CNTT, Trường ĐH Nha Trang; phân tích định lượng lỗi nhầm cùng miền số/chữ (2->7, 3->5, F->G, 1->0), vai trò kép và ngưỡng chọn của tiền xử lý trên ảnh nghiêng cùng phản biện 05 ca biên chỉ rõ giới hạn FSM cú pháp (Mục 3.7.2, 3.7.3, Chương 4).",
        ],
    ],
}

# ==============================================================================
# APPENDIX 1: DATA DICTIONARY FOR 08 RELATIONAL TABLES (READABLE 11PT, NO LOT FLOODING)
# ==============================================================================

APPENDIX_1_INTRO = (
    "Phụ lục này đặc tả từ điển dữ liệu vật lý của 67 thuộc tính thuộc 08 bảng chuẩn hóa 3NF/BCNF trong cơ sở dữ liệu "
    "DB_NhanDienBienSo trên Microsoft SQL Server 2025 (đồng bộ trực tiếp với kịch bản DB_NhanDienBienSo.sql và tệp mô hình "
    "vật lý designs/ALPR_Physical_ERD.pdm)."
)

APPENDIX_1_TABLES = [
    {
        "subheading": "1.1. Bảng LoaiPhuongTien",
        "rows": [
            ["1", "MaLoaiPT", "VARCHAR(10)", "PK, NOT NULL", "Mã loại phương tiện (LP01..LP05)."],
            ["2", "TenLoaiPT", "NVARCHAR(60)", "NOT NULL, UNIQUE", "Tên hiển thị loại phương tiện cơ giới."],
            ["3", "SoDongBienMacDinh", "TINYINT", "NOT NULL, DEFAULT 2, CHECK IN (1, 2)", "Số dòng biển tiêu chuẩn (1 hoặc 2 dòng)."],
            ["4", "HeSoChiemCho", "TINYINT", "NOT NULL, DEFAULT 1, CHECK (1..10)", "Hệ số quy đổi chỗ đỗ (xe máy = 1, ô tô con = 4, xe khách = 6)."],
            ["5", "MoTa", "NVARCHAR(200)", "NULL", "Ghi chú quy cách nhận dạng tại cổng."],
        ],
    },
    {
        "subheading": "1.2. Bảng KhuVucBaiXe",
        "rows": [
            ["1", "MaKhuVuc", "VARCHAR(10)", "PK, NOT NULL", "Mã khu vực bãi xe (KV01..KV04)."],
            ["2", "TenKhuVuc", "NVARCHAR(100)", "NOT NULL, UNIQUE", "Tên khu vực bãi đỗ xe trong trường."],
            ["3", "SucChuaQuyDoi", "SMALLINT", "NOT NULL, CHECK (> 0)", "Tổng sức chứa tối đa theo đơn vị chỗ quy đổi."],
            ["4", "GioiHanXeDienPCCC", "SMALLINT", "NOT NULL, CHECK (0..SucChuaQuyDoi)", "Định mức trần số xe điện lưu trú an toàn PCCC."],
            ["5", "SoChoDangChiem", "SMALLINT", "NOT NULL, DEFAULT 0, CHECK (>= 0)", "Số chỗ quy đổi đang chiếm (cập nhật qua Trigger)."],
            ["6", "SoXeDienDangDo", "SMALLINT", "NOT NULL, DEFAULT 0, CHECK (>= 0)", "Số phương tiện điện hiện đang lưu trú tại bãi."],
            ["7", "TrangThaiKhuVuc", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (0, 1, 2)", "0: Đóng bảo trì; 1: Bình thường; 2: Đầy bãi / chạm trần PCCC."],
        ],
    },
    {
        "subheading": "1.3. Bảng CongKiemSoat",
        "rows": [
            ["1", "MaCong", "VARCHAR(10)", "PK, NOT NULL", "Mã làn cổng kiểm soát (CONG01..CONG05)."],
            ["2", "TenCong", "NVARCHAR(100)", "NOT NULL", "Tên làn cổng và vị trí trong khuôn viên."],
            ["3", "HuongLan", "TINYINT", "NOT NULL, CHECK IN (1, 2, 3)", "1: Làn VÀO; 2: Làn RA; 3: Làn hỗn hợp."],
            ["4", "DiaChiLuonCamera", "VARCHAR(255)", "NOT NULL", "Địa chỉ nguồn thu hình hoặc luồng RTSP của làn."],
            ["5", "TrangThaiHoatDong", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (0, 1, 2)", "0: Ngừng; 1: Trực tuyến; 2: Mất kết nối camera."],
            ["6", "MaKhuVuc", "VARCHAR(10)", "NOT NULL, FK -> KhuVucBaiXe", "Khóa ngoại liên kết cổng với khu vực bãi đích."],
        ],
    },
    {
        "subheading": "1.4. Bảng NhanVien",
        "rows": [
            ["1", "MaNV", "VARCHAR(10)", "PK, NOT NULL", "Mã định danh nhân sự vận hành (NV01..NV05)."],
            ["2", "HoTen", "NVARCHAR(80)", "NOT NULL", "Họ tên quản trị viên, cán bộ an ninh hoặc bảo vệ."],
            ["3", "DienThoai", "VARCHAR(15)", "NOT NULL, UNIQUE", "Số điện thoại liên hệ duy nhất."],
            ["4", "Email", "VARCHAR(100)", "NULL", "Thư điện tử công vụ tại trường."],
            ["5", "TenDangNhap", "VARCHAR(40)", "NOT NULL, UNIQUE", "Tài khoản đăng nhập hệ thống Web."],
            ["6", "MatKhauBam", "VARCHAR(128)", "NOT NULL", "Chuỗi băm mật khẩu SHA-256 (64 ký tự hex)."],
            ["7", "VaiTro", "TINYINT", "NOT NULL, DEFAULT 2, CHECK IN (1, 2, 3)", "1: Admin; 2: Bảo vệ (Guard); 3: Giám sát an ninh PCCC."],
            ["8", "TrangThaiLamViec", "BIT", "NOT NULL, DEFAULT 1", "1: Đang công tác; 0: Khóa tài khoản."],
        ],
    },
    {
        "subheading": "1.5. Bảng PhuongTienDangKy",
        "rows": [
            ["1", "MaPT", "INT IDENTITY(1,1)", "PK, NOT NULL", "Khóa chính tự tăng hồ sơ phương tiện nội bộ."],
            ["2", "BienSoDangKy", "VARCHAR(15)", "NOT NULL, UNIQUE", "Biển số chuẩn hóa của xe đăng ký dài hạn."],
            ["3", "DinhDangBien", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (1, 2, 3)", "1: Biển 5 số TT58; 2: Biển định danh TT24; 3: Biển 4 số/khác."],
            ["4", "HoTenNguoiDangKy", "NVARCHAR(80)", "NOT NULL", "Họ tên sinh viên, giảng viên hoặc viên chức chủ xe."],
            ["5", "MaSoDinhDanh", "VARCHAR(20)", "NOT NULL", "Mã số sinh viên hoặc mã cán bộ viên chức."],
            ["6", "DienThoaiLienHe", "VARCHAR(15)", "NOT NULL", "Số điện thoại liên hệ khi xe đỗ quá hạn."],
            ["7", "MauSacDangKy", "NVARCHAR(30)", "NOT NULL", "Màu sơn đăng ký dùng đối sánh chống tráo biển lớp 3."],
            ["8", "NhanHieuXe", "NVARCHAR(50)", "NULL", "Nhãn hiệu phương tiện (Honda, Yamaha, VinFast...)."],
            ["9", "LoaiNhienLieu", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (0..3)", "0: Khác; 1: Xăng/dầu (ICE); 2: Xe điện (EV); 3: Hybrid."],
            ["10", "NgayHieuLuc", "DATE", "NOT NULL, DEFAULT SYSDATETIME()", "Ngày bắt đầu hiệu lực đăng ký nội bộ."],
            ["11", "NgayHetHan", "DATE", "NULL, CHECK (>= NgayHieuLuc)", "Ngày hết hạn đăng ký (NULL nếu không giới hạn)."],
            ["12", "TrangThaiDangKy", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (0, 1, 2)", "0: Đã hủy/Hết hạn; 1: Hiệu lực; 2: Tạm khóa."],
            ["13", "MaLoaiPT", "VARCHAR(10)", "NOT NULL, FK -> LoaiPhuongTien", "Khóa ngoại phân loại phương tiện."],
        ],
    },
    {
        "subheading": "1.6. Bảng DanhSachDen",
        "rows": [
            ["1", "MaDSDen", "INT IDENTITY(1,1)", "PK, NOT NULL", "Khóa chính tự tăng bản ghi danh sách đen."],
            ["2", "BienSoCanhBao", "VARCHAR(15)", "NOT NULL, UNIQUE", "Chuỗi biển số thuộc diện cảnh báo an ninh."],
            ["3", "MucDoCanhBao", "TINYINT", "NOT NULL, DEFAULT 2, CHECK IN (1, 2, 3)", "1: Nhắc theo dõi; 2: Chặn kiểm tra; 3: Khẩn cấp."],
            ["4", "LyDoDuaVao", "NVARCHAR(255)", "NOT NULL", "Nguyên nhân hoặc thông báo an ninh liên quan."],
            ["5", "NgayCapNhat", "DATETIME2(0)", "NOT NULL, DEFAULT SYSDATETIME()", "Thời điểm tạo hoặc cập nhật gần nhất."],
            ["6", "DangKichHoat", "BIT", "NOT NULL, DEFAULT 1", "1: Đang bật cảnh báo (thuộc Filtered Index); 0: Đã gỡ."],
            ["7", "MaNVTao", "VARCHAR(10)", "NOT NULL, FK -> NhanVien", "Mã nhân sự lập bản ghi cảnh báo."],
        ],
    },
    {
        "subheading": "1.7. Bảng NhatKyVaoRa",
        "rows": [
            ["1", "MaNhatKy", "BIGINT IDENTITY(1,1)", "PK, NOT NULL", "Khóa chính 64-bit định danh sự kiện qua cổng."],
            ["2", "HuongVaoRa", "TINYINT", "NOT NULL, CHECK IN (1, 2)", "1: Lượt xe VÀO (ENTRY); 2: Lượt xe RA (EXIT)."],
            ["3", "ThoiGianQuaCong", "DATETIME2(0)", "NOT NULL, DEFAULT SYSDATETIME()", "Thời điểm ghi nhận phương tiện tới giây."],
            ["4", "BienSoOCRGoc", "VARCHAR(15)", "NULL", "Chuỗi ký tự thô từ mô hình OCR trước FSM."],
            ["5", "BienSoHauXuLy", "VARCHAR(15)", "NULL", "Chuỗi biển số sau khi qua Positional FSM."],
            ["6", "BienSoChinhThuc", "VARCHAR(15)", "NOT NULL", "Biển số chính thức dùng đối sánh (đồng bộ nếu sửa tay)."],
            ["7", "DoTinCayOCR", "DECIMAL(5,2)", "NOT NULL, CHECK (0..100)", "Độ tin cậy nhận diện trung bình của OCR (0..100%)."],
            ["8", "DieuKienAnh", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (1..5)", "1: Rõ nét; 2: Thiếu sáng; 3: Ngược sáng; 4: Nghiêng; 5: Mờ."],
            ["9", "DoTreXuLyMs", "SMALLINT", "NOT NULL, DEFAULT 0, CHECK (>= 0)", "Độ trễ suy luận của dịch vụ Python AI (ms)."],
            ["10", "LoaiNhienLieu", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (0..3)", "1: Xe xăng/dầu; 2: Xe điện EV phục vụ đếm PCCC."],
            ["11", "MauXeNhanDien", "NVARCHAR(30)", "NULL", "Màu sơn thân xe trích từ không gian màu HSV."],
            ["12", "DuongDanAnhToanCanh", "VARCHAR(255)", "NOT NULL", "Đường dẫn tương đối tệp ảnh JPEG toàn cảnh trên đĩa."],
            ["13", "DuongDanAnhBienSo", "VARCHAR(255)", "NULL", "Đường dẫn tương đối tệp ảnh JPEG cắt vùng biển số."],
            ["14", "TrangThaiLuot", "TINYINT", "NOT NULL, DEFAULT 1, CHECK IN (1..4)", "1: Đang đỗ; 2: Đã khớp Vào-Ra; 3: Bất thường; 4: Đóng cưỡng bức."],
            ["15", "CoCanhBao", "TINYINT", "NOT NULL, DEFAULT 0, CHECK IN (0..4)", "0: Hợp lệ; 1: DS đen; 2: Anti-Passback; 3: Lệch màu/loại; 4: Quá hạn."],
            ["16", "DaSuaTay", "BIT", "NOT NULL, DEFAULT 0", "1: Bản ghi đã được nhân viên sửa biển số thủ công."],
            ["17", "MaLuotVaoLienKet", "BIGINT", "NULL, FK -> NhatKyVaoRa", "Khóa ngoại tự tham chiếu nối lượt RA về lượt VÀO mở."],
            ["18", "MaCong", "VARCHAR(10)", "NOT NULL, FK -> CongKiemSoat", "Mã làn cổng ghi nhận sự kiện."],
            ["19", "MaLoaiPT", "VARCHAR(10)", "NOT NULL, FK -> LoaiPhuongTien", "Mã loại phương tiện tính hệ số chiếm chỗ."],
            ["20", "MaNVTruc", "VARCHAR(10)", "NOT NULL, FK -> NhanVien", "Mã nhân viên trực ca tại thời điểm xe qua cổng."],
            ["21", "MaPTDangKy", "INT", "NULL, FK -> PhuongTienDangKy", "Liên kết hồ sơ xe nội bộ (NULL với xe khách vãng lai)."],
        ],
    },
    {
        "subheading": "1.8. Bảng LichSuSuaBienSo",
        "rows": [
            ["1", "MaLichSuSua", "BIGINT IDENTITY(1,1)", "PK, NOT NULL", "Khóa chính tự tăng bản ghi kiểm toán sửa tay."],
            ["2", "MaNhatKy", "BIGINT", "NOT NULL, FK -> NhatKyVaoRa", "Mã bản ghi nhật ký vào/ra gốc được hiệu chỉnh."],
            ["3", "BienSoTruocSua", "VARCHAR(15)", "NOT NULL", "Biển số lưu trên hệ thống trước khi sửa."],
            ["4", "BienSoSauSua", "VARCHAR(15)", "NOT NULL, CHECK (<> BienSoTruocSua)", "Biển số mới sau sửa (khác biển cũ, dài >= 5 ký tự)."],
            ["5", "LyDoSua", "NVARCHAR(200)", "NOT NULL", "Lý do nghiệp vụ giải trình thao tác sửa tay."],
            ["6", "ThoiGianSua", "DATETIME2(0)", "NOT NULL, DEFAULT SYSDATETIME()", "Thời điểm ghi nhận thao tác sửa vào CSDL."],
            ["7", "ThoiGianThaoTacGiay", "TINYINT", "NULL, CHECK (>= 0)", "Số giây nhân viên thực hiện sửa trên giao diện."],
            ["8", "MaNVSua", "VARCHAR(10)", "NOT NULL, FK -> NhanVien", "Mã nhân viên sửa (Trigger kiểm tra đang làm việc)."],
        ],
    },
]

# ==============================================================================
# APPENDIX 2: STORED PROCEDURE CONVENTIONS & VERBATIM T-SQL EXCERPTS
# ==============================================================================

APPENDIX_2_CRUD_PARAGRAPH = (
    "Tầng truy cập dữ liệu của hệ thống đóng gói 47 thủ tục lưu trữ (Stored Procedures) và 03 hàm người dùng định nghĩa "
    "(UDFs) trong kịch bản DB_NhanDienBienSo.sql. Trong đó, nhóm 41 thủ tục danh mục tuân thủ quy ước đặt tên thống nhất "
    "của học phần SOT355 gồm 05 thao tác cơ sở <TenBang>_DS (liệt kê danh sách), <TenBang>_CT (truy xuất chi tiết theo khóa "
    "chính), <TenBang>_Them, <TenBang>_Sua và <TenBang>_Xoa trên cả 08 bảng dữ liệu (40 thủ tục), cộng thêm thủ tục lọc "
    "khóa ngoại CongKiemSoat_Theo_KhuVuc (@MaKhuVuc), được gọi từ AppDbContext (Entity Framework Core 10) qua FromSqlRaw và "
    "ExecuteSqlRawAsync kèm SqlParameter định kiểu. Bên cạnh nhóm CRUD, 06 thủ tục nghiệp vụ giao dịch cổng và 03 hàm UDF "
    "đảm nhiệm xử lý đối sánh Vào/Ra 3 lớp, hậu kiểm sửa tay và thống kê vận hành như tóm tắt dưới đây:"
)

APPENDIX_2_SP_SUMMARY = {
    "headers": ["Nhóm / Tên đối tượng T-SQL", "Tham số chính", "Nhiệm vụ xử lý tại tầng CSDL"],
    "widths": [5.1, 4.1, 6.8],
    "rows": [
        [
            "<TenBang>_DS, _CT, _Them, _Sua, _Xoa & CongKiemSoat_Theo_KhuVuc (41 SP)",
            "Khóa chính & cột thuộc tính của từng bảng (08 bảng)",
            "Thực thi CRUD chuẩn hóa cho 06 phân hệ danh mục, xác thực nhân sự và truy xuất chi tiết nhật ký, vết sửa tay.",
        ],
        [
            "sp_GhiNhanVaDoiSanhVaoRa",
            "@MaCong, @HuongVaoRa, 3 cột biển, @DoTinCayOCR, @DieuKienAnh, @DoTreXuLyMs, @MaLoaiPT, 2 ảnh, @MaNVTruc",
            "Đối chiếu xe đăng ký, quét DS đen (khớp mờ <= 1), kiểm tra Anti-Passback và lớp 3; ghi NhatKyVaoRa, đóng lượt vào mở.",
        ],
        [
            "sp_SuaBienSoThuCong",
            "@MaNhatKy, @BienSoMoi, @LyDoSua, @ThoiGianThaoTacGiay, @MaNVSua",
            "Ghi bản ghi kiểm toán vào LichSuSuaBienSo (kích hoạt Trigger đồng bộ BienSoChinhThuc) và tái đối sánh đóng lượt vào.",
        ],
        [
            "sp_TraCuuNhatKyDaNang",
            "@TuKhoaBienSo, @TuNgay, @DenNgay, @HuongVaoRa, @LoaiNhienLieu, @CoCanhBao, @MaKhuVuc",
            "Kết nối INNER JOIN 05 bảng lọc đa tiêu chí tùy chọn (chấp nhận NULL) phục vụ màn hình tra cứu /NhatKyVaoRas.",
        ],
        [
            "sp_ThongKeKhungGioQuaTaiVaPCCC",
            "@NgayThongKe, @NguongQuaTaiGio (mặc định 120)",
            "Trả 02 tập kết quả: phân bố lưu lượng 24 khung giờ và tỷ lệ chiếm chỗ, mật độ xe điện PCCC theo từng bãi xe.",
        ],
        [
            "sp_ThongKeSaiSoOCRTheoDieuKienAnh",
            "(Không tham số)",
            "Nhóm theo 05 mức DieuKienAnh, tính tỷ lệ khớp OCR gốc và sau FSM so với BienSoChinhThuc, số ca sửa tay và độ trễ TB.",
        ],
        [
            "sp_PhatHienXeRaVaoBatThuong",
            "@SoGioQuaHan (mặc định 24 giờ)",
            "Trả 02 danh sách: phương tiện đỗ quá hạn kèm SĐT chủ xe, cảnh báo EV qua đêm và các lượt có CoCanhBao > 0.",
        ],
        [
            "fn_ChuanHoaChuoiBienSo, fn_TinhKhoangCachLevenshtein, fn_DanhSachXeDangTrongBai (03 UDF)",
            "@BienSo, (@BienSo1, @BienSo2), @MaKhuVuc",
            "Chuẩn hóa khóa chữ-số, tính khoảng cách chỉnh sửa quy hoạch động VARBINARY(16) và liệt kê xe đang lưu trú trong bãi.",
        ],
    ],
}

# ==============================================================================
# APPENDIX 3: STEP-BY-STEP TECHNICAL INSTALLATION & OPERATION MANUAL (CLO3)
# ==============================================================================

APPENDIX_3_INTRO = (
    "Phụ lục này hướng dẫn từng bước quy trình thiết lập môi trường, khởi tạo cơ sở dữ liệu, khởi chạy hai tiến trình "
    "dịch vụ cục bộ, tổ chức bộ dữ liệu kiểm thử 04 điều kiện quang học và thao tác vận hành theo 03 vai trò người dùng."
)

APPENDIX_3_PREREQS = [
    ("Hệ điều hành và trình vỏ lệnh: ", "Windows 10 hoặc Windows 11 (64-bit), sử dụng Windows PowerShell 5.1 với mã hóa đầu ra UTF-8."),
    ("Hệ quản trị cơ sở dữ liệu: ", "Microsoft SQL Server 2022 hoặc 2025 (Express Edition miễn phí tới 10 GB cho vận hành thực tế hoặc Developer Edition cho phát triển) chạy tại máy chủ cục bộ (localhost, cổng 1433, bật TrustServerCertificate=True) kèm tiện ích dòng lệnh sqlcmd."),
    ("Nền tảng ứng dụng Web: ", ".NET 10 SDK (ASP.NET Core MVC 10.0 và Entity Framework Core 10.0) phục vụ biên dịch và chạy dự án AlprWebMvc tại địa chỉ http://127.0.0.1:5000."),
    ("Môi trường dịch vụ AI trên CPU: ", "Python 3.11 cài đặt độc lập trong thư mục môi trường ảo .venv (FastAPI, Uvicorn, OpenCV, ONNX Runtime CPU, fast-alpr, open-image-models) lắng nghe tại http://127.0.0.1:8000."),
]

APPENDIX_3_CLI_DB_SETUP = """# Bước 1: Di chuyển vào thư mục gốc của đồ án và thiết lập mã hóa UTF-8
Set-Location -LiteralPath "D:\\DoAnCoSoNganh_66134107_NguyenMinhTri\\Do_An_Co_So_Nganh"
$env:PYTHONIOENCODING = "utf-8"

# Bước 2: Khởi tạo CSDL DB_NhanDienBienSo (08 bảng, 04 chỉ mục, 03 Trigger, 47 SP, 03 UDF & dữ liệu mẫu)
sqlcmd -S localhost -C -i .\\DB_NhanDienBienSo.sql

# Bước 3: Kiểm tra 21 bài kiểm thử đơn vị Python AI và biên dịch dự án Web .NET 10
.\\.venv\\Scripts\\python.exe -m pytest .\\alpr_ai_service\\tests\\ -q
dotnet build .\\AlprWebMvc\\AlprWebMvc.csproj"""

APPENDIX_3_CLI_STARTUP = """# Cách 1: Khởi chạy đồng thời cả dịch vụ Python AI (:8000) và Web MVC (:5000) qua kịch bản tự động
powershell -ExecutionPolicy Bypass -File .\\scripts\\start_demo.ps1

# Cách 2: Khởi chạy tường minh trên 02 cửa sổ PowerShell riêng biệt để quan sát nhật ký trực tiếp
# [Cửa sổ 1 - Dịch vụ Python 3.11 FastAPI ONNX CPU]
$env:PYTHONIOENCODING = "utf-8"
.\\.venv\\Scripts\\python.exe -m uvicorn alpr_ai_service.app.main:app --host 127.0.0.1 --port 8000

# [Cửa sổ 2 - Ứng dụng Web quản trị ASP.NET Core MVC (.NET 10)]
dotnet run --project .\\AlprWebMvc\\AlprWebMvc.csproj --urls http://127.0.0.1:5000"""

APPENDIX_3_ACCOUNTS = [
    ("Quản trị viên (Admin - VaiTro = 1): ", "Tài khoản minhtri_admin / mật khẩu 123456 - truy cập đầy đủ các phân hệ trực cổng, thống kê PCCC, thực nghiệm OCR, hậu kiểm và quản trị 06 danh mục bao gồm nhân sự (/NhanViens)."),
    ("Cán bộ giám sát an ninh PCCC (SecuritySupervisor - VaiTro = 3): ", "Tài khoản an_ninh_pccc / mật khẩu 123456789 - giám sát bảng điều khiển PCCC, hậu kiểm sửa tay, xuất báo cáo CSV, chạy thực nghiệm OCR và quản lý xe đăng ký, danh sách đen, bãi xe (chặn truy cập /NhanViens)."),
    ("Nhân viên bảo vệ trực cổng (Guard - VaiTro = 2): ", "Tài khoản baove_ca1 / mật khẩu 12345678 - vận hành màn hình trực cổng /GateMonitor, sửa biển số thủ công nhanh qua phím tắt Alt+1..3 và tra cứu nhật ký thông hành /NhatKyVaoRas."),
]

APPENDIX_3_DATASET_TREE = """datasets/
├── sample_vn_plates/                  # 15 ảnh biển số thực tế cơ sở phục vụ /OcrBenchmark
└── bo_anh_test_4_dieu_kien/           # Bộ kiểm thử Ablation 60 mẫu & video luồng cổng (loại trừ khỏi Git)
    ├── 01_BanNgay/                    # 15 ảnh ban ngày đủ sáng, rõ nét (DieuKienAnh = 1)
    ├── 02_BanDem/                     # 15 ảnh biến đổi thiếu sáng gamma = 2,3 (DieuKienAnh = 2)
    ├── 03_BienNghieng/                # 15 ảnh xoay nghiêng góc 8,5 độ (DieuKienAnh = 4)
    ├── 04_BienBan_CheKhuat/           # 15 ảnh làm mờ Laplacian < 55,0 & che cục bộ (DieuKienAnh = 5)
    ├── ground_truth.csv               # 60 dòng nhãn chuẩn UTF-8 (filename, ground_truth, vehicle_type)
    └── demo_gate_clip.mp4             # Video 60 khung (15 FPS, 4s) kiểm thử luồng 02 xe qua cổng"""

APPENDIX_3_ROLE_WORKFLOWS = [
    (
        "1. Nhận diện ảnh tĩnh và luồng video Cooldown 7 giây tại cổng (/GateMonitor): ",
        "Sau khi đăng nhập, nhân viên trực cổng chọn mã cổng (CONG01..CONG05), hướng di chuyển (Lượt VÀO hoặc Lượt RA), "
        "mục Nguồn động lực (mặc định xe vãng lai; khi biển số khớp phương tiện đăng ký nội bộ đang còn hiệu lực trong bảng "
        "PhuongTienDangKy, hệ thống tự động lấy LoaiNhienLieu xăng hoặc điện EV đã đăng ký mà không cần bảo vệ chọn tay) và giữ "
        "bật hai tùy chọn Tiền xử lý, FSM biển VN. "
        "Khi chọn tệp ảnh (.jpg, .png) hoặc tệp video (.mp4, .avi, .mov như demo_gate_clip.mp4) và nhấn Nhận diện & Lưu SQL, "
        "hệ thống gọi dịch vụ Python AI (:8000), tự động lấy mẫu ~3 FPS và gộp phiên trùng trong cửa sổ 7,0 giây (với video), "
        "sau đó thực thi sp_GhiNhanVaDoiSanhVaoRa để hiển thị tức thời biển số sau FSM, màu xe HSV, khung ảnh đối ứng lúc vào "
        "và thông điệp cảnh báo (Danh sách đen, Anti-Passback hoặc lệch màu sơn/loại xe).",
    ),
    (
        "2. Hậu kiểm và sửa biển số thủ công có ghi vết kiểm toán (/GateMonitor & /NhatKyVaoRas/AuditLog): ",
        "Trong trường hợp biển số bị bùn che khuất hoặc xiên góc làm sai khác ký tự cùng miền, khung Sửa biển số thủ công nhanh "
        "hiển thị ngay danh sách ứng viên gợi ý theo khoảng cách chỉnh sửa Levenshtein (d <= 2) từ tập xe đang lưu trú trong bãi "
        "cùng cặp ứng viên song song TT58/TT24. Nhân viên nhấn tổ hợp phím tắt Alt+1, Alt+2, Alt+3 để điền nhanh ứng viên (hoặc "
        "nhập tay biển số đối chiếu trực tiếp), ghi rõ lý do nghiệp vụ và nhấn Enter để gọi sp_SuaBienSoThuCong. Toàn bộ lịch sử "
        "trước sửa, sau sửa, thời gian thao tác (giây) và nhân sự thực hiện được lưu ở chế độ chỉ đọc đối với ca trực "
        "(khóa sửa, xóa bằng lệnh DENY) trong bảng LichSuSuaBienSo và đối chiếu tập trung tại tuyến /NhatKyVaoRas/AuditLog.",
    ),
    (
        "3. Tra cứu nhật ký đa năng theo biển số, khoảng thời gian và xuất báo cáo (/NhatKyVaoRas): ",
        "Người dùng nhập từ khóa biển số (kết hợp bật hộp kiểm Tìm mờ Levenshtein d <= 2 khi chỉ nhớ gần đúng biển số), chọn mốc "
        "Từ thời gian (tuThoiGian), Đến thời gian (denThoiGian), khu vực bãi, hướng qua cổng hoặc trạng thái cảnh báo rồi nhấn "
        "Lọc kết quả để gọi sp_TraCuuNhatKyDaNang trên chỉ mục phủ B+Tree. Người dùng có thể mở hộp thoại xem lại cặp ảnh toàn "
        "cảnh, ảnh cắt biển số của từng lượt xe hoặc nhấn Xuất CSV (dành cho vai trò Admin và SecuritySupervisor) để kết xuất "
        "tệp báo cáo mã hóa UTF-8 phục vụ lưu trữ ca trực.",
    ),
    (
        "4. Giám sát mật độ lưu lượng 24 giờ, trần xe điện PCCC và thực nghiệm OCR (/Dashboard & /OcrBenchmark): ",
        "Cán bộ an ninh PCCC và Quản trị viên mở tuyến /Dashboard để theo dõi biểu đồ cột lưu lượng xe vào/ra theo 24 khung giờ, "
        "tỷ lệ phương tiện điện, thanh tiến trình lấp đầy chỗ quy đổi, cảnh báo sớm khi số xe điện đạt từ 80% định mức "
        "GioiHanXeDienPCCC trở lên và danh sách phương tiện đỗ quá hạn trên 24 giờ kèm số điện thoại liên hệ chủ xe. Tại tuyến "
        "/OcrBenchmark, người dùng bật/tắt độc lập hai công tắc Tiền xử lý ảnh, Hậu xử lý FSM (giữ bật Che số giữa biển để bảo "
        "mật thông tin định danh) và nhấn Chạy kiểm thử 15 ảnh mẫu để đối chứng trực tiếp độ trễ suy luận trung bình trên CPU "
        "cùng bảng thống kê sai số theo 05 điều kiện ảnh từ sp_ThongKeSaiSoOCRTheoDieuKienAnh.",
    ),
    (
        "5. Quản trị danh mục bãi xe, cổng, phương tiện nội bộ, danh sách đen và nhân sự: ",
        "Từ trình đơn Quản trị 6 Danh mục & Hậu kiểm trên thanh điều hướng, vai trò Admin và SecuritySupervisor cập nhật định "
        "mức SucChuaQuyDoi, GioiHanXeDienPCCC tại /KhuVucBaiXes; cấu hình làn camera tại /CongKiemSoats; cấp mới hoặc gia hạn xe "
        "đăng ký tại /PhuongTienDangKys (tự động bắt thông báo từ chối từ Trigger trg_ChanDangKyXeThuocDanhSachDen nếu biển số "
        "đang bị cảnh báo mức >= 2); và cập nhật biển số vi phạm tại /DanhSachDens. Riêng tuyến quản lý tài khoản và phân quyền "
        "vai trò /NhanViens được giới hạn cho duy nhất Quản trị viên (Admin).",
    ),
]
