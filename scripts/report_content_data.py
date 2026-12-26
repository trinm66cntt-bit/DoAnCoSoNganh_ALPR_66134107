"""
Structured plain-Vietnamese student prose, compact 13pt-balanced tables, clean academic references,
and single concise Appendix for the unified 4-chapter ALPR report
(BaoCao_DoAnCoSoNganh_66134107_NguyenMinhTri.docx).
All numbers are 100% verified (35/35 unit tests, 60-sample 4-condition Ablation, 5 edge cases,
8 tables, 4 indexes, 3 triggers, 47 SPs, 3 UDFs, .NET 10, EF Core 10, MS SQL Server 2025,
Python 3.11 ONNX CPU) with 0 unmasked plates and 0 STYLE_DRIFT_RE hits.
"""

from __future__ import annotations

REPO_URL = "https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107"

# Filtered dynamically inside build_unified_report.py to ONLY terms appearing in the report text
ABBREVIATIONS_CANDIDATES = [
    ("3NF", "Third Normal Form", "Dạng chuẩn 3 loại phụ thuộc bắc cầu."),
    ("ABC", "Abstract Base Class", "Lớp trừu tượng tạo giao diện Python."),
    ("ALPR", "Automatic License Plate Recognition", "Hệ thống nhận diện biển số tự động."),
    ("BCNF", "Boyce-Codd Normal Form", "Dạng chuẩn chặt hơn 3NF (vế trái siêu khóa)."),
    ("BFD", "Business Function Diagram", "Sơ đồ phân rã chức năng nghiệp vụ."),
    ("CER", "Character Error Rate", "Tỷ lệ lỗi ký tự giữa OCR và biển chuẩn."),
    ("CLO", "Course Learning Outcome", "Chuẩn đầu ra học phần theo chương trình đào tạo."),
    ("CRUD", "Create, Read, Update, Delete", "Bốn thao tác thêm, đọc, sửa, xóa dữ liệu."),
    ("CSDL", "Cơ sở dữ liệu", "Tập hợp dữ liệu lưu trên SQL Server."),
    ("DFD", "Data Flow Diagram", "Sơ đồ luồng dữ liệu tác nhân, tiến trình, kho."),
    ("ERD", "Entity-Relationship Diagram", "Sơ đồ thực thể kết hợp mô hình CSDL."),
    ("EV", "Electric Vehicle", "Phương tiện điện cần đếm theo mức PCCC."),
    ("FD", "Functional Dependency", "Phụ thuộc hàm dùng xác định khóa chuẩn hóa."),
    ("FSM", "Finite State Machine", "Máy trạng thái chuẩn hóa định dạng biển Việt Nam."),
    ("HSV", "Hue, Saturation, Value", "Không gian màu phân loại màu sơn thân xe."),
    ("IoU", "Intersection over Union", "Tỷ số diện tích giao trên hợp 2 khung."),
    ("LUT", "Look-Up Table", "Bảng tra 256 mức chỉnh sáng Gamma nhanh."),
    ("MVC", "Model - View - Controller", "Kiến trúc Web tách dữ liệu, giao diện, xử lý."),
    ("NMS", "Non-Maximum Suppression", "Thuật toán lọc bỏ các khung bao trùng lặp."),
    ("OCR", "Optical Character Recognition", "Kỹ thuật chuyển ảnh biển số thành chuỗi."),
    ("ONNX", "Open Neural Network Exchange", "Định dạng mở chạy mô hình học sâu trên CPU."),
    ("OOP", "Object-Oriented Programming", "Phương pháp lập trình hướng đối tượng."),
    ("PCCC", "Phòng cháy chữa cháy", "Kiểm soát an toàn cháy nổ xe điện tại bãi."),
    ("RBAC", "Role-Based Access Control", "Phân quyền truy cập theo nhóm vai trò."),
    ("SP / UDF", "Stored Procedure / User-Defined Function", "Thủ tục lưu trữ và hàm T-SQL trong CSDL."),
]

PREFACE_PARAGRAPHS = [
    (
        "Tại Trường Đại học Nha Trang (NTU), lưu lượng xe mô tô, xe máy điện và ô tô ra vào cổng rất lớn "
        "vào giờ giao ca sáng và trưa. Kiểm soát xe bằng hình ảnh giúp giảm ùn tắc, tăng an ninh phương tiện "
        "và theo dõi an toàn phòng cháy chữa cháy (PCCC) tại các nhà xe."
    ),
    (
        "Đề tài \"Xây dựng hệ thống nhận diện biển số xe ra/vào cổng (ALPR)\" vận dụng kiến thức các học phần "
        "Cơ sở dữ liệu (INS330), Hệ quản trị cơ sở dữ liệu (INS339), Phân tích thiết kế hệ thống (INS360), "
        "Lập trình hướng đối tượng (SOT331), Kỹ thuật lập trình (SOT320), Cấu trúc dữ liệu và giải thuật (INS326), "
        "Thiết kế và Phát triển ứng dụng Web (SOT347, SOT355), Mạng máy tính (NEC329) và Thống kê máy tính (INS335)."
    ),
    (
        "Hệ thống gồm ba tầng độc lập: ứng dụng Web ASP.NET Core MVC (.NET 10) dùng Entity Framework Core 10, "
        "cơ sở dữ liệu Microsoft SQL Server 2025 gồm 8 bảng chuẩn 3NF/BCNF, và dịch vụ Python 3.11 FastAPI "
        "chạy mô hình ONNX trên CPU. Toàn bộ mã nguồn, kịch bản SQL và dữ liệu kiểm thử đã che biển số thật "
        f"được công khai tại kho GitHub: {REPO_URL}."
    ),
    (
        "Do giới hạn thời gian thực hiện đồ án cơ sở ngành, báo cáo khó tránh khỏi một số thiếu sót. "
        "Em xin chân thành cảm ơn ThS. Trần Viết Thi cùng quý Thầy, Cô Khoa Công nghệ Thông tin, Trường Đại học Nha Trang "
        "đã tận tình giảng dạy và góp ý giúp em hoàn thiện đồ án này."
    ),
]

# ==============================================================================
# CHAPTER 1 TABLES (13pt BALANCED WIDTHS SUMMING TO 16.0 cm)
# ==============================================================================

TABLE_1_1_PAIN_POINTS = {
    "caption": "Bảng 1.1. Tổng hợp 6 bất cập tại cổng kiểm soát xe trường học",
    "headers": ["Mã", "Bất cập hiện tại", "Hệ quả", "Giải pháp của đề tài"],
    "widths": [1.7, 4.4, 4.1, 5.8],
    "rows": [
        ["BC-01", "Kiểm thẻ thủ công mất 8–15 giây mỗi lượt.", "Ùn tắc cổng giờ giao ca.", "Đọc biển ONNX CPU (29,6–42,9 ms) và phím sửa Alt+1..3."],
        ["BC-02", "Thiếu kiểm tra chéo nhiều lớp khi xe ra/vào.", "Nguy cơ quay vòng thẻ, tráo biển.", "sp_GhiNhanVaDoiSanhVaoRa kiểm tra Anti-Passback và 3 lớp."],
        ["BC-03", "Song song biển 5 số (TT58), định danh (TT24), 4 số.", "OCR nhầm B/8, D/0, S/5, thiếu dấu.", "Positional FSM chuẩn hóa định dạng biển Việt Nam tự động."],
        ["BC-04", "Chưa có bộ đếm riêng cho xe điện tại bãi.", "Khó giám sát ngưỡng an toàn PCCC.", "Trigger đếm SoXeDienDangDo so với GioiHanXeDienPCCC."],
        ["BC-05", "Sửa biển mờ bằng giấy không lưu vết số.", "Khó truy xuất người sửa sau ca.", "sp_SuaBienSoThuCong ghi LichSuSuaBienSo, khóa bằng DENY."],
        ["BC-06", "Đầu đọc RFID và máy chủ GPU chi phí cao.", "Khó nhân rộng cho các cổng phụ.", "Thuần camera + mô hình nhẹ YOLOv9\u2011t, cct\u2011xs\u2011v2 trên CPU."],
    ],
}

TABLE_1_2_DBMS_COMPARISON = {
    "caption": "Bảng 1.2. Đối sánh MS SQL Server 2025 với các hệ quản trị CSDL",
    "headers": ["Tiêu chí", "MS SQL Server 2025 (Chọn)", "MySQL 8.x", "MongoDB", "SQLite 3"],
    "widths": [2.5, 4.5, 3.0, 3.0, 3.0],
    "rows": [
        [
            "Chỉ mục truy vấn",
            "B+Tree hỗ trợ cột phủ INCLUDE và lọc WHERE DangKichHoat = 1.",
            "Có B+Tree nhưng không hỗ trợ mệnh đề INCLUDE và Filtered Index (WHERE).",
            "Tối ưu tài liệu JSON, kém thuận tiện nối 8 bảng 3NF.",
            "Gọn mức tệp, không hợp nhiều cổng ghi song song.",
        ],
        [
            "Trigger & Toàn vẹn",
            "AFTER Trigger theo tập hợp (inserted, deleted) + ROLLBACK TRAN.",
            "Trigger mức từng dòng, khó kiểm tra tổng hợp.",
            "Không có Trigger quan hệ; phải đẩy lên tầng Web.",
            "Trigger đơn giản nhưng khóa ghi toàn tệp CSDL.",
        ],
        [
            "Thủ tục & Hàm CSDL",
            "Đóng gói 47 SP và 3 UDF (gồm hàm tìm mờ Levenshtein).",
            "Khác cú pháp T-SQL và cách trả đa bảng kết quả.",
            "Không có Stored Procedure quan hệ SQL.",
            "Không lưu thủ tục biên dịch sẵn trong tệp.",
        ],
        [
            "Phân quyền & .NET",
            "ROLE, GRANT và lệnh cấm DENY; nối thẳng .NET 10, EF Core 10, đúng môn CNTT.",
            "Không có lệnh cấm DENY; cần driver bên thứ ba cho .NET.",
            "Phân quyền theo tài liệu, không hợp bài toán chuẩn 3NF.",
            "Dùng quyền tệp hệ điều hành, không có RBAC nội tại.",
        ],
    ],
}

DBMS_CONCLUSION_PARAGRAPH = (
    "Từ Bảng\u00a01.2, Microsoft SQL Server 2025 đáp ứng trực tiếp bài toán kiểm soát cổng nhiều bảng quan hệ: "
    "đóng gói 47 thủ tục lưu trữ, kiểm soát sức chứa và PCCC bằng Trigger, khóa bảng lưu vết chỉnh sửa bằng lệnh DENY "
    "và tích hợp trực tiếp với ASP.NET Core MVC (.NET 10), phù hợp các học phần CSDL ngành CNTT [5], [10], [11]."
)

TABLE_1_3_BOM = {
    "caption": "Bảng 1.3. Dự toán chi phí triển khai cho một cụm cổng hai làn",
    "headers": ["STT", "Hạng mục", "Thông số đề xuất", "SL", "Đơn giá (VNĐ)", "Thành tiền (VNĐ)"],
    "widths": [1.1, 3.3, 5.2, 1.0, 2.7, 2.7],
    "rows": [
        ["1", "Camera IP ngoài trời", "2MP Full HD chống ngược sáng, chống nước, ống kính 4\u20116mm", "2", "1.650.000", "3.300.000"],
        ["2", "Máy tính Mini PC", "Core i5 (6 nhân), RAM 16GB, ổ SSD 512GB, màn 21.5 inch", "1", "8.900.000", "8.900.000"],
        ["3", "Switch PoE 4+2 cổng", "Truyền tín hiệu và cấp nguồn qua cáp mạng Cat6", "1", "850.000", "850.000"],
        ["4", "Đèn LED trợ sáng đêm", "Đèn 20W góc hẹp lắp chéo 30 độ hạn chế chói biển", "2", "250.000", "500.000"],
        ["5", "Trụ đỡ & cáp mạng", "Trụ thép 1,4m, hộp nguồn chống nước, 50m cáp Cat6", "1", "1.150.000", "1.150.000"],
        ["6", "Phần mềm hệ thống", ".NET 10, Python 3.11 ONNX CPU, SQL Server 2025 Express", "1", "0", "0"],
        ["", "TỔNG CỘNG (VNĐ)", "Không dùng đầu đọc thẻ RFID và card GPU rời", "", "", "14.700.000"],
    ],
}

# ==============================================================================
# CHAPTER 2 TABLES
# ==============================================================================

TABLE_2_1_DATA_ACCESS = {
    "caption": "Bảng 2.1. Phân vai dữ liệu giữa EF Core 10 và SqlDataReader",
    "headers": ["Nhóm chức năng", "Công nghệ", "Cách gọi thủ tục", "Lý do sử dụng"],
    "widths": [3.3, 3.1, 4.6, 5.0],
    "rows": [
        ["6 danh mục & Đăng nhập", "EF Core 10", "FromSqlRaw, ExecuteSqlRawAsync", "Ánh xạ lớp Model an toàn kiểu, chống SQL Injection."],
        ["Nhật ký sửa biển số", "EF Core 10", "Gọi LichSuSuaBienSo_DS chỉ đọc", "Quản lý vòng đời kết nối gọn theo yêu cầu HTTP."],
        ["Trực cổng & Khớp lượt", "SqlDataReader", "sp_GhiNhanVaDoiSanhVaoRa, sp_SuaBienSoThuCong", "Đọc ngay cảnh báo, ảnh đối ứng và bắt lỗi Trigger."],
        ["Thống kê 24h & PCCC", "SqlDataReader", "NextResultAsync đa bảng kết quả", "Đọc 2 bảng kết quả khác cột trong một lần gọi SQL."],
    ],
}

# ==============================================================================
# CHAPTER 3 TABLES
# ==============================================================================

TABLE_3_1_RBAC_MATRIX = {
    "caption": "Bảng 3.1. Ma trận phân quyền chức năng theo 3 vai trò người dùng",
    "headers": ["Nhóm chức năng / Tuyến màn hình", "Admin (1)", "Supervisor (3)", "Guard (2)"],
    "widths": [7.5, 2.7, 3.1, 2.7],
    "rows": [
        ["Đăng nhập & Trực cổng (/Account/Login, /GateMonitor)", "Cho phép", "Cho phép", "Cho phép"],
        ["Sửa biển tay & Tra cứu nhật ký (/NhatKyVaoRas)", "Cho phép", "Cho phép", "Cho phép"],
        ["Xuất CSV & Kiểm toán (/ExportCsv, /AuditLog)", "Cho phép", "Cho phép", "Chặn (403)"],
        ["Thống kê PCCC & Thực nghiệm OCR (/Dashboard, /OcrBenchmark)", "Cho phép", "Cho phép", "Chặn (403)"],
        ["Quản trị 5 danh mục bãi, cổng, loại xe, xe đăng ký, danh sách đen", "CRUD", "CRUD", "Chặn (403)"],
        ["Quản trị tài khoản nhân viên (/NhanViens)", "CRUD", "Chặn (403)", "Chặn (403)"],
    ],
}

TABLE_3_2_BUSINESS_RULES = {
    "caption": "Bảng 3.2. Đặc tả 6 nhóm quy tắc nghiệp vụ của hệ thống ALPR",
    "headers": ["Mã", "Nội dung quy tắc nghiệp vụ", "Thành phần thực thi"],
    "widths": [1.7, 9.2, 5.1],
    "rows": [
        ["BR-01", "Nhận ảnh/video (khoảng 3 FPS, gộp 7 giây, không RFID); chuẩn hóa biển TT58/TT24, tách 3 cột biển.", "GateMonitorController, FSM"],
        ["BR-02", "Chặn xe vào nếu bãi đóng bảo trì hoặc vượt sức chứa SucChuaQuyDoi.", "trg_KiemTraSucChuaVaCapNhatBaiXe"],
        ["BR-03", "Xe nội bộ tự lấy nhiên liệu xăng/điện EV; bật cảnh báo PCCC khi chạm trần.", "sp_GhiNhanVaDoiSanhVaoRa"],
        ["BR-04", "Báo Anti-Passback (CoCanhBao = 2) và nghi tráo biển lệch loại/màu HSV (CoCanhBao = 3).", "sp_GhiNhanVaDoiSanhVaoRa, YOLO"],
        ["BR-05", "Quét danh sách đen mờ Levenshtein ≤ 1; chặn đăng ký xe thuộc danh sách đen mức ≥ 2.", "trg_ChanDangKyXeThuocDanhSachDen"],
        ["BR-06", "Sửa biển tay ghi LichSuSuaBienSo kèm lý do; lưu tệp ảnh và khóa xóa bằng DENY.", "sp_SuaBienSoThuCong, Role bảo vệ"],
    ],
}

TABLE_3_3_BFD_FUNCTIONS = {
    "caption": "Bảng 3.3. Danh mục 4 nhánh chức năng mức 1 và 15 chức năng lá theo sơ đồ BFD",
    "headers": ["Nhánh", "Nhóm mức 1", "15 chức năng lá mức 2", "Tác nhân"],
    "widths": [1.6, 3.6, 7.6, 3.2],
    "rows": [
        ["1.0", "Truy cập & Danh mục", "1.1 Đăng nhập Cookie SHA-256; 1.2 Nhân viên; 1.3 Bãi xe & PCCC; 1.4 Cổng & Loại xe.", "Admin, Supervisor, Guard (1.1)"],
        ["2.0", "Xe nội bộ & danh sách đen", "2.1 Chặn đăng ký xe danh sách đen (mức ≥ 2); 2.2 Xe đăng ký nội bộ; 2.3 Danh sách đen cảnh báo.", "Admin, Supervisor"],
        ["3.0", "Nhận diện & Kiểm toán", "3.1 Phát hiện YOLOv9\u2011t; 3.2 Tiền xử lý, OCR & FSM; 3.3 Đối chiếu 3 lớp; 3.4 Sửa tay ghi vết.", "Guard, Supervisor, Admin"],
        ["4.0", "Tra cứu, PCCC & OCR", "4.1 Tra cứu mờ & CSV; 4.2 Dashboard 24h & PCCC; 4.3 Xe quá hạn; 4.4 Kiểm thử 15 ảnh OCR.", "Admin, Supervisor, Guard (4.1)"],
    ],
}

TABLE_3_4_USECASES = {
    "caption": "Bảng 3.3. Tóm tắt 5 ca sử dụng (Use-case) chính của hệ thống",
    "headers": ["Mã UC", "Tên ca sử dụng", "Tác nhân", "Luồng xử lý chính"],
    "widths": [1.8, 3.3, 2.9, 8.0],
    "rows": [
        ["UC-01", "Nhận diện & ghi nhận cổng", "Cả 3 vai trò", "Tải ảnh/video → FastAPI (/recognize, /recognize-video) → hiện biển FSM, màu HSV → sp_GhiNhanVaDoiSanhVaoRa."],
        ["UC-02", "Sửa biển tay & khớp lại lượt", "Cả 3 vai trò", "Bấm Alt+1..3 chọn gợi ý Levenshtein kèm lý do → sp_SuaBienSoThuCong ghi LichSuSuaBienSo và khớp lại lượt vào."],
        ["UC-03", "Tra cứu nhật ký & CSV", "Cả 3 vai trò", "Lọc biển số, khoảng thời gian, bật tìm mờ (d ≤ 2) → sp_TraCuuNhatKyDaNang, xem ảnh và xuất CSV."],
        ["UC-04", "Dashboard 24h & PCCC", "Admin, Giám sát", "Gọi sp_ThongKeKhungGioQuaTaiVaPCCC và sp_PhatHienXeRaVaoBatThuong vẽ biểu đồ 24h, trần EV và xe quá hạn."],
        ["UC-05", "Thực nghiệm OCR", "Admin, Giám sát", "Bật/tắt Tiền xử lý, FSM gọi /api/v1/benchmark trên 15 ảnh mẫu (che số giữa) và xem sai số 5 điều kiện ảnh."],
    ],
}

TABLE_3_5_DB_OVERVIEW = {
    "caption": "Bảng 3.4. Tổng quan 8 bảng chuẩn 3NF/BCNF trong DB_NhanDienBienSo",
    "headers": ["STT", "Tên bảng", "Khóa chính", "Khóa ngoại / UNIQUE", "Vai trò chính"],
    "widths": [1.2, 3.5, 2.8, 4.6, 3.9],
    "rows": [
        ["1", "LoaiPhuongTien", "MaLoaiPT", "UQ(TenLoaiPT)", "5 loại xe, số dòng biển, hệ số chỗ."],
        ["2", "KhuVucBaiXe", "MaKhuVuc", "UQ(TenKhuVuc)", "Sức chứa, trần EV PCCC, bộ đếm chỗ."],
        ["3", "CongKiemSoat", "MaCong", "FK(MaKhuVuc)", "Làn vào/ra/hỗn hợp và camera."],
        ["4", "NhanVien", "MaNV", "UQ(DienThoai, TenDangNhap)", "Nhân sự, SHA-256, 3 vai trò RBAC."],
        ["5", "PhuongTienDangKy", "MaPT", "UQ(BienSoDangKy), FK(MaLoaiPT)", "Xe nội bộ (màu, EV, hạn đăng ký)."],
        ["6", "DanhSachDen", "MaDSDen", "UQ(BienSoCanhBao), FK(MaNVTao)", "Biển cảnh báo an ninh 3 mức độ."],
        ["7", "NhatKyVaoRa", "MaNhatKy", "FK(MaLuotVaoLienKet), 4 FK", "Lượt qua cổng, 3 cột biển, độ trễ."],
        ["8", "LichSuSuaBienSo", "MaLichSuSua", "FK(MaNhatKy, MaNVSua)", "Vết sửa tay, lý do, giây thao tác."],
    ],
}

TABLE_3_6_INDEXES = {
    "caption": "Bảng 3.5. Thiết kế 4 chỉ mục vật lý B+Tree trong DB_NhanDienBienSo",
    "headers": ["Tên chỉ mục", "Bảng", "Khóa & Cột phủ (INCLUDE / WHERE)", "Mục tiêu"],
    "widths": [4.0, 3.0, 5.7, 3.3],
    "rows": [
        ["IX_NhatKyVaoRa_DoiSanhBienSo", "NhatKyVaoRa", "(BienSoChinhThuc, HuongVaoRa, TrangThaiLuot, ThoiGianQuaCong DESC) + INCLUDE", "Khớp lượt 3 lớp O(log D)."],
        ["IX_NhatKyVaoRa_ThoiGianQuaCong", "NhatKyVaoRa", "(ThoiGianQuaCong DESC, HuongVaoRa) + INCLUDE biển, EV, độ trễ", "Lọc ngày & thống kê 24h."],
        ["IX_PhuongTienDangKy_HieuLuc", "PhuongTienDangKy", "(BienSoDangKy, TrangThaiDangKy) + INCLUDE loại, EV, màu", "Tra nhanh xe nội bộ."],
        ["IX_DanhSachDen_DangKichHoat", "DanhSachDen", "(BienSoCanhBao) + INCLUDE; WHERE DangKichHoat = 1", "Quét danh sách đen gọn cây."],
    ],
}

TABLE_3_7_TRIGGERS = {
    "caption": "Bảng 3.6. Đặc tả 3 Trigger giao dịch trên MS SQL Server 2025",
    "headers": ["Tên Trigger", "Bảng", "Nhiệm vụ kiểm soát giao dịch"],
    "widths": [4.8, 3.0, 8.2],
    "rows": [
        ["trg_KiemTraSucChuaVaCapNhatBaiXe", "NhatKyVaoRa", "Chặn khi bãi đóng/đầy (ROLLBACK); cập nhật chỗ, EV và cảnh báo PCCC."],
        ["trg_DongBoSuaBienSoThuCong", "LichSuSuaBienSo", "Kiểm nhân viên hoạt động; đồng bộ BienSoChinhThuc, DaSuaTay = 1, quét danh sách đen."],
        ["trg_ChanDangKyXeThuocDanhSachDen", "PhuongTienDangKy", "Hủy giao dịch (ROLLBACK) nếu biển đăng ký thuộc danh sách đen mức ≥ 2."],
    ],
}

TABLE_3_8_BIG_O = {
    "caption": "Bảng 3.7. Độ phức tạp thời gian và bộ nhớ các giải thuật tự cài",
    "headers": ["Phương thức", "Lớp cài đặt", "Thời gian", "Bộ nhớ", "Vai trò"],
    "widths": [3.2, 3.8, 2.7, 2.0, 4.3],
    "rows": [
        ["push / pop_latest", "FrameRingBuffer", "O(1)", "O(1)", "Giữ khung mới nhất (có khóa luồng)."],
        ["update_and_check", "PlateSessionCooldownFilter", "O(1) trung bình", "O(K)", "Gộp bản đọc lặp 7 giây (d ≤ 1)."],
        ["compute_iou & nms", "YoloOnnxPlateDetector", "O(M log M + M²)", "O(M)", "Loại khung trùng IoU > 0,45."],
        ["extract_hsv_color", "YoloOnnxPlateDetector", "O(W×H)", "O(W×H)", "Phân 7 màu sơn thân xe lớp 3."],
        ["condition & deskew", "PlatePreprocessor", "O(10×W×H)", "O(W×H)", "Laplacian < 55, Canny 10 góc, LUT."],
        ["normalize_repair", "VnPlateFsmPostProcessor", "O(L) ≈ O(1)", "O(1)", "Chuẩn hóa mã tỉnh & seri TT58/24."],
        ["levenshtein_dp", "PostProcessor / SQL UDF", "O(n×m)", "O(m)", "Tìm mờ d ≤ 2 (Python & T-SQL)."],
    ],
}

TABLE_3_9_WEB_ROUTES = {
    "caption": "Bảng 3.8. Ánh xạ 12 Controllers và Razor Views trong AlprWebMvc",
    "headers": ["STT", "Controller (.cs)", "View tiêu biểu", "Thủ tục SQL / Dịch vụ AI"],
    "widths": [1.3, 4.7, 4.2, 5.8],
    "rows": [
        ["1", "AccountController", "Account/Login", "NhanVien_DS, SHA-256, Cookie 8h"],
        ["2", "GateMonitorController", "GateMonitor/Index", "/api/v1/recognize(-video), sp_GhiNhan..."],
        ["3", "NhatKyVaoRasController", "NhatKyVaoRas/Index, AuditLog", "sp_TraCuuNhatKyDaNang, Levenshtein"],
        ["4–5", "Dashboard, ThongKe", "Dashboard, ThongKe/Index", "sp_ThongKeKhungGio...PCCC, BatThuong"],
        ["6", "OcrBenchmarkController", "OcrBenchmark/Index", "POST /api/v1/benchmark (15 ảnh mẫu)"],
        ["7–12", "6 CRUD Controllers", "Index, Create, Edit, Delete", "41 SP chuẩn <TenBang>_DS.._Xoa"],
    ],
}

TABLE_3_10_OCR_BENCHMARK = {
    "caption": "Bảng 3.9. Đối chứng fast\u2011alpr (cct\u2011xs\u2011v2) và RapidOCR trên CPU",
    "headers": ["Tiêu chí (15 ảnh biển Việt Nam)", "fast\u2011alpr (cct\u2011xs\u2011v2) (Chọn)", "RapidOCR (ONNX CPU)"],
    "widths": [4.8, 5.6, 5.6],
    "rows": [
        ["Dung lượng trọng số", "khoảng 3,2 MB (+ YOLOv9\u2011t 7,4 MB)", "3 tệp Det+Cls+Rec (khoảng 14,8 MB)"],
        ["Độ trễ trung bình trên CPU", "29,6\u201142,9 ms/ảnh (< 60 ms)", "195\u2011858 ms/ảnh (chậm 8\u201110 lần)"],
        ["Biển 1 & 2 dòng", "Đúng 15/15 ảnh (100%)", "Rớt dòng trên 2 ảnh, lặp ký tự 3 ảnh"],
    ],
}

TABLE_3_11_ABLATION = {
    "caption": "Bảng 3.10. Kết quả Ablation 60 lượt đo trên 4 điều kiện ảnh",
    "headers": [
        "Điều kiện\n(15 mẫu)",
        "Raw OCR\n(Đúng / Chuẩn / CER)",
        "Preprocess\n(Đúng / Chuẩn / CER)",
        "FSM Only\n(Đúng / Chuẩn / CER)",
        "Full Pre+FSM\n(Đúng / Chuẩn / CER / Trễ)",
    ],
    "widths": [3.1, 2.8, 2.8, 2.8, 4.5],
    "rows": [
        ["1. Ban ngày\n(01_BanNgay)", "15/15 (100%)\n0% / 0,00%", "15/15 (100%)\n0% / 0,00%", "15/15 (100%)\n100% / 0,00%", "15/15 (100%) / 100%\n0,00% / 52,27 ms"],
        ["2. Ban đêm\n(02_BanDem)", "11/15 (73,3%)\n0% / 14,40%", "11/15 (73,3%)\n0% / 14,40%", "11/15 (73,3%)\n73,3% / 14,40%", "11/15 (73,3%) / 73,3%\n14,40% / 54,13 ms"],
        ["3. Nghiêng 8,5°\n(03_BienNghieng)", "11/15 (73,3%)\n0% / 16,00%", "11/15 (73,3%)\n0% / 16,00%", "11/15 (73,3%)\n73,3% / 16,00%", "11/15 (73,3%) / 73,3%\n16,00% / 37,67 ms"],
        ["4. Mờ bẩn\n(04_BienBan_CheKhuat)", "10/15 (66,7%)\n0% / 15,20%", "10/15 (66,7%)\n0% / 15,20%", "10/15 (66,7%)\n66,7% / 15,20%", "10/15 (66,7%) / 66,7%\n15,20% / 56,13 ms"],
    ],
}

TABLE_3_12_EDGE_CASES = {
    "caption": "Bảng 3.11. Phản biện 5 ca biên thực tế về lỗi OCR và FSM (CLO4)",
    "headers": ["Ca", "Mẫu → Kết quả (ẩn số giữa)", "Nguyên nhân kỹ thuật", "Tác động & Khắc phục"],
    "widths": [1.3, 4.1, 5.4, 5.2],
    "rows": [
        ["Ca 1", "62-F3 0**2 → 02F3**2 (chặn LP03)", "Ốc vít đổi số 6 thành 0; tập 63 mã tỉnh loại mã 02 nên giữ nguyên LP01.", "Tránh trừ nhầm 4 chỗ; bảo vệ đối chiếu sửa tay."],
        ["Ca 2", "59-D2 ***.9x → 59D-2**.69 (99,95%)", "Băng keo che số cuối còn 8 ký tự nhưng OCR vẫn báo tin cậy 99,95%.", "Kiểm tra chéo lớp 3 báo lệch loại xe để sửa tay."],
        ["Ca 3", "51H-***.87 → 11H-***.87 (góc xiên)", "Góc hẹp co nét số 5 thành 1; mã 11 hợp lệ nên FSM không phát hiện.", "Gợi ý Levenshtein (d = 1) khớp xe đỗ bấm Alt+1."],
        ["Ca 4", "Biển Nhật 2955 → 2955 (không hợp lệ)", "Chỉ có 4 chữ số (< 7 ký tự tối thiểu biển Việt Nam).", "FSM chặn an toàn, không chèn dấu giả."],
        ["Ca 5", "2 xe nghiêng 38° → 43-G1 ***.34", "Góc 38° vượt dải \u201115 đến +15°, Greedy NMS chọn biển gần.", "cct\u2011xs\u2011v2 đọc đúng 2 dòng trong 55 ms."],
    ],
}

# ==============================================================================
# CHAPTER 4 CLO RUBRIC TABLE
# ==============================================================================

TABLE_4_1_CLO_RUBRIC = {
    "caption": "Bảng 4.1. Đối chiếu kết quả thực hiện với chuẩn đầu ra CLO1–CLO4",
    "headers": ["CLO", "Yêu cầu chuẩn đầu ra ALPR", "Kết quả hiện thực & Minh chứng"],
    "widths": [1.7, 6.3, 8.0],
    "rows": [
        ["CLO1", "Đầu vào ảnh/video; xuất biển chuẩn Việt Nam, giờ, ảnh và tra cứu dưới 4 điều kiện.", "Tải ảnh/video tại /GateMonitor; xuất biển TT58/TT24, ảnh và đối chiếu 3 lớp (Chương\u00a01, Mục 3.1, 3.6)."],
        ["CLO2", "Thiết kế phát hiện biển, OCR, FSM, CSDL nhật ký 3NF và tra cứu biển số, thời gian.", "6 giao diện OOP ABC, CSDL 8 bảng 3NF/BCNF (4 chỉ mục B+Tree) và /NhatKyVaoRas (Mục 2.4, 3.5, 3.6)."],
        ["CLO3", "Cài đặt pipeline, kiểm thử độ chính xác/trễ theo ảnh, sửa tay và hướng dẫn sử dụng.", "FastAPI ONNX CPU + Web .NET 10, 35/35 unit tests; Ablation 4 điều kiện; sửa Alt\u2060+\u20601\u2060.\u2060.\u20603; Phụ lục."],
        ["CLO4", "Báo cáo đúng biểu mẫu, phản biện lỗi OCR và chỉ rõ giới hạn hậu xử lý.", "GitHub sạch (che biển số); báo cáo 4 chương chuẩn Khoa CNTT; phân tích lỗi cùng miền & 5 ca biên."],
    ],
}

# ==============================================================================
# ACADEMIC BIBLIOGRAPHY (CLEAN CITATIONS ONLY - ZERO LOCAL FILENAMES)
# ==============================================================================

REFERENCES_LIST = [
    "[1] Bộ Công an (2020), Thông tư số 58/2020/TT-BCA ngày 16/06/2020 quy định quy trình cấp, thu hồi đăng ký, biển số phương tiện giao thông cơ giới đường bộ.",
    "[2] Bộ Công an (2023), Thông tư số 24/2023/TT-BCA ngày 01/07/2023 quy định về cấp, thu hồi đăng ký, biển số xe cơ giới.",
    "[3] Nguyễn Đức Thuần (2007), Giáo trình Cơ sở dữ liệu, Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[4] Nguyễn Thị Hương Lý (2025), Bài giảng Phân tích và thiết kế hệ thống thông tin (INS360), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[5] Phạm Thị Thu Thúy (2025), Bài giảng Hệ quản trị cơ sở dữ liệu (INS339), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[6] Nguyễn Phạm Thế Vinh (2025), Bài giảng Lập trình hướng đối tượng (SOT331), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[7] Nguyễn Đức Nghĩa (2013), Giáo trình Cấu trúc dữ liệu và giải thuật, NXB Bách Khoa Hà Nội; Trần Minh Văn và Phạm Thị Kim Ngoan (2025), Học liệu Cấu trúc dữ liệu và giải thuật (INS326) và Kỹ thuật lập trình (SOT320), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[8] Nguyễn Văn Rạng và Nguyễn Đình Hoàng Sơn (2025), Bài giảng Phát triển ứng dụng Web (SOT355) và Thiết kế Web (SOT347), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[9] Nguyễn Thị Hương Lý (2025), Bài giảng Thống kê máy tính (INS335), Khoa Công nghệ Thông tin, Trường Đại học Nha Trang.",
    "[10] Microsoft Corporation (2025), ASP.NET Core MVC in .NET 10 and Entity Framework Core 10 Documentation, https://learn.microsoft.com/en-us/aspnet/core/ (Ngày truy cập: 15/12/2026).",
    "[11] Microsoft Corporation (2025), Microsoft SQL Server 2025 Database Engine and Rowstore B+Tree Index Design Guide, https://learn.microsoft.com/en-us/sql/relational-databases/sql-server-index-design-guide (Ngày truy cập: 15/12/2026).",
    "[12] ONNX Runtime & OpenCV Contributors (2025), ONNX Runtime CPU Execution Provider and OpenCV 4 Technical Documentation, https://onnxruntime.ai/docs/ (Ngày truy cập: 15/12/2026).",
]

# ==============================================================================
# SINGLE CONCISE APPENDIX (STRICTLY 2 PAGES FOR CLO3, SYNCED WITH README.md)
# ==============================================================================

APPENDIX_INTRO = (
    "Phụ lục này hướng dẫn cài đặt môi trường, khởi tạo cơ sở dữ liệu, khởi chạy hệ thống và thao tác theo 3 vai trò. "
    "Toàn bộ định nghĩa 8 bảng, 4 chỉ mục, 3 Trigger, 47 thủ tục lưu trữ và 3 UDF được lưu trong tệp "
    f"DB_NhanDienBienSo.sql trên kho GitHub: {REPO_URL}."
)

APPENDIX_PREREQS = [
    "Hệ điều hành Windows 10/11 (64-bit), dùng PowerShell 5.1 với mã hóa UTF-8 ($env:PYTHONIOENCODING=\"utf-8\").",
    "MS SQL Server 2022/2025 (Express hoặc Developer) tại localhost cổng 1433 (có sqlcmd/SSMS), .NET 10 SDK (:5000) và Python 3.11 (.venv, :8000).",
]

APPENDIX_INSTALL_STEPS = [
    (
        "Bước 1 - Tải mã nguồn và cài đặt môi trường Python 3.11:",
        [
            "git clone https://github.com/trinm66cntt-bit/DoAnCoSoNganh_ALPR_66134107.git",
            "cd DoAnCoSoNganh_ALPR_66134107; py -3.11 -m venv .venv",
            ".\\.venv\\Scripts\\python.exe -m pip install -r .\\alpr_ai_service\\requirements.txt",
        ],
    ),
    (
        "Bước 2 - Khởi tạo cơ sở dữ liệu MS SQL Server (nếu dùng SQL Server Express .\\SQLEXPRESS, thay localhost và cập nhật ConnectionStrings trong AlprWebMvc\\appsettings.json):",
        [
            "sqlcmd -S localhost -C -i .\\DB_NhanDienBienSo.sql",
        ],
    ),
    (
        "Bước 3 - Chạy 35 bài kiểm thử đơn vị Python và biên dịch dự án Web .NET 10:",
        [
            ".\\.venv\\Scripts\\python.exe .\\alpr_ai_service\\tests\\test_fsm_and_algorithms.py",
            "dotnet build .\\AlprWebMvc\\AlprWebMvc.csproj",
        ],
    ),
    (
        "Bước 4 - Khởi chạy dịch vụ AI (:8000) và Web MVC (:5000) bằng cách nhấp đúp start_demo.bat tại thư mục gốc hoặc chạy lệnh sau (lần đầu cần Internet để tự tải trọng số ONNX về bộ nhớ đệm, các lần sau vận hành ngoại tuyến):",
        [
            "powershell -ExecutionPolicy Bypass -File .\\scripts\\start_demo.ps1",
        ],
    ),
]

APPENDIX_ACCOUNTS = [
    "Quản trị viên (Admin, VaiTro = 1): minhtri_admin / 123456 (toàn quyền trực cổng, PCCC, OCR và 6 danh mục gồm nhân viên).",
    "An ninh PCCC (Supervisor, VaiTro = 3): an_ninh_pccc / 123456789 (giám sát PCCC, kiểm toán, xuất CSV, quản lý xe đăng ký và danh sách đen).",
    "Bảo vệ (Guard, VaiTro = 2): baove_ca1 / 12345678 (trực cổng /GateMonitor, sửa tay Alt+1..3 và tra cứu /NhatKyVaoRas).",
]

APPENDIX_DATASET_BULLETS = [
    "Thư mục datasets/bo_anh_test_4_dieu_kien/ được loại trừ khỏi Git theo CLO4 (tái tạo cục bộ bằng lệnh .\\.venv\\Scripts\\python.exe scripts\\prepare_4cond_testset.py).",
    "01_BanNgay/ gồm 15 ảnh ban ngày rõ nét; 02_BanDem/ gồm 15 ảnh ban đêm (gamma 2,3).",
    "03_BienNghieng/ gồm 15 ảnh góc nghiêng 8,5°; 04_BienBan_CheKhuat/ gồm 15 ảnh bám bẩn, che khuất.",
    "ground_truth.csv lưu 60 nhãn biển số chuẩn và demo_gate_clip.mp4 chứa đoạn video luồng cổng 2 xe.",
]

APPENDIX_WORKFLOWS = [
    (
        "1. Trực cổng (/GateMonitor): ",
        "Chọn làn cổng, hướng vào/ra, tải ảnh (.jpg, .png) hoặc video (.mp4) rồi nhấn Nhận diện & Lưu SQL. "
        "Xe nội bộ tự lấy nhiên liệu xăng/điện từ hồ sơ đăng ký và bật cảnh báo khi trùng danh sách đen hoặc Anti-Passback.",
    ),
    (
        "2. Sửa biển thủ công và kiểm toán (/GateMonitor, /AuditLog): ",
        "Khi biển mờ hoặc che khuất, nhấn Alt+1..3 chọn gợi ý Levenshtein, nhập lý do và nhấn Enter. "
        "Lịch sử sửa lưu bất biến trong LichSuSuaBienSo để cán bộ an ninh kiểm tra lại tại /NhatKyVaoRas/AuditLog.",
    ),
    (
        "3. Tra cứu nhật ký (/NhatKyVaoRas): ",
        "Lọc theo biển số (hỗ trợ tìm mờ d ≤ 2), khoảng thời gian hoặc khu vực bãi, xem ảnh đối chiếu và xuất tệp CSV UTF-8.",
    ),
    (
        "4. Giám sát PCCC và thực nghiệm (/Dashboard, /OcrBenchmark): ",
        "Theo dõi lưu lượng 24 giờ, trần xe điện PCCC và xe quá hạn 24 giờ tại /Dashboard; bật/tắt Tiền xử lý, FSM trên 15 ảnh mẫu "
        "tại /OcrBenchmark; cập nhật 6 danh mục trên thanh quản trị.",
    ),
]
