/* ==========================================================================================
   ĐỒ ÁN CƠ SỞ NGÀNH CÔNG NGHỆ THÔNG TIN - TRƯỜNG ĐẠI HỌC NHA TRANG (NTU)
   Đề tài #11 : Hệ thống Nhận diện biển số xe ra/vào cổng (ALPR)
   Sinh viên  : Nguyễn Minh Trí - MSSV: 66134107 - Lớp: 66.CNTT-3
   Kiến trúc  : Web quản trị ASP.NET Core MVC (chuẩn SOT355) + MS SQL Server (INS330/INS339)
                kết nối Python AI Engine (OOP: OpenCV + YOLO ONNX + OCR + FSM TT58/TT24)
   Tệp tin    : DB_NhanDienBienSo.sql (Chuẩn Transact-SQL - MS SQL Server)
   Quy mô     : 08 Bảng chuẩn 3NF | Composite B-Tree Indexes | 40 Thủ tục CRUD chuẩn SOT355
                + 03 Hàm (Functions) + 06 Thủ tục nghiệp vụ + 03 Triggers + Phân quyền Role/User
   ========================================================================================== */

USE master;
GO

IF DB_ID(N'DB_NhanDienBienSo') IS NOT NULL
BEGIN
    ALTER DATABASE DB_NhanDienBienSo SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE DB_NhanDienBienSo;
END
GO

CREATE DATABASE DB_NhanDienBienSo;
GO

USE DB_NhanDienBienSo;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO

/* ==========================================================================================
   PHẦN 1: ĐỊNH NGHĨA CẤU TRÚC 08 BẢNG DỮ LIỆU ĐẠT CHUẨN 3NF (DDL)
   - Tối ưu kiểu dữ liệu vật lý: TINYINT (1 byte) cho các cờ trạng thái/nhiên liệu/hướng/ảnh;
     SMALLINT (2 bytes) cho sức chứa & độ trễ ms; VARCHAR(15) cho biển số; VARCHAR(255) cho
     đường dẫn ảnh nén JPEG (tuyệt đối không lưu BLOB/IMAGE trong CSDL).
   ========================================================================================== */

-- 1. Bảng LoaiPhuongTien: Danh mục phân loại phương tiện cơ giới & quy đổi chỗ đỗ
CREATE TABLE LoaiPhuongTien (
    MaLoaiPT            VARCHAR(10)     NOT NULL,
    TenLoaiPT           NVARCHAR(60)    NOT NULL,
    SoDongBienMacDinh   TINYINT         NOT NULL CONSTRAINT DF_LoaiPT_SoDong DEFAULT (2),
    HeSoChiemCho        TINYINT         NOT NULL CONSTRAINT DF_LoaiPT_HeSo DEFAULT (1),
    MoTa                NVARCHAR(200)   NULL,
    CONSTRAINT PK_LoaiPhuongTien PRIMARY KEY (MaLoaiPT),
    CONSTRAINT UQ_LoaiPhuongTien_Ten UNIQUE (TenLoaiPT),
    CONSTRAINT CK_LoaiPT_SoDong CHECK (SoDongBienMacDinh IN (1, 2)),
    CONSTRAINT CK_LoaiPT_HeSo CHECK (HeSoChiemCho BETWEEN 1 AND 10)
);
GO

-- 2. Bảng KhuVucBaiXe: Danh mục khu vực bãi đỗ xe, sức chứa quy đổi & ngưỡng an toàn PCCC xe điện
CREATE TABLE KhuVucBaiXe (
    MaKhuVuc            VARCHAR(10)     NOT NULL,
    TenKhuVuc           NVARCHAR(100)   NOT NULL,
    SucChuaQuyDoi       SMALLINT        NOT NULL,
    GioiHanXeDienPCCC   SMALLINT        NOT NULL,
    SoChoDangChiem      SMALLINT        NOT NULL CONSTRAINT DF_KhuVuc_DangChiem DEFAULT (0),
    SoXeDienDangDo      SMALLINT        NOT NULL CONSTRAINT DF_KhuVuc_XeDien DEFAULT (0),
    TrangThaiKhuVuc     TINYINT         NOT NULL CONSTRAINT DF_KhuVuc_TrangThai DEFAULT (1),
    -- TrangThaiKhuVuc: 0 = Tạm đóng/Bảo trì, 1 = Hoạt động bình thường, 2 = Cảnh báo đầy/Chạm ngưỡng PCCC
    CONSTRAINT PK_KhuVucBaiXe PRIMARY KEY (MaKhuVuc),
    CONSTRAINT UQ_KhuVucBaiXe_Ten UNIQUE (TenKhuVuc),
    CONSTRAINT CK_KhuVuc_SucChua CHECK (SucChuaQuyDoi > 0),
    CONSTRAINT CK_KhuVuc_GioiHanPCCC CHECK (GioiHanXeDienPCCC >= 0 AND GioiHanXeDienPCCC <= SucChuaQuyDoi),
    CONSTRAINT CK_KhuVuc_DangChiem CHECK (SoChoDangChiem >= 0),
    CONSTRAINT CK_KhuVuc_XeDien CHECK (SoXeDienDangDo >= 0),
    CONSTRAINT CK_KhuVuc_TrangThai CHECK (TrangThaiKhuVuc IN (0, 1, 2))
);
GO

-- 3. Bảng CongKiemSoat: Danh mục làn cổng & Camera IP giám sát ra/vào
CREATE TABLE CongKiemSoat (
    MaCong              VARCHAR(10)     NOT NULL,
    TenCong             NVARCHAR(100)   NOT NULL,
    HuongLan            TINYINT         NOT NULL,
    -- HuongLan: 1 = Làn chuyên VÀO (ENTRY), 2 = Làn chuyên RA (EXIT), 3 = Làn hỗn hợp đảo chiều
    DiaChiLuonCamera    VARCHAR(255)    NOT NULL,
    TrangThaiHoatDong   TINYINT         NOT NULL CONSTRAINT DF_Cong_TrangThai DEFAULT (1),
    -- TrangThaiHoatDong: 0 = Ngừng hoạt động, 1 = Trực tuyến (Online), 2 = Mất kết nối Camera (Offline)
    MaKhuVuc            VARCHAR(10)     NOT NULL,
    CONSTRAINT PK_CongKiemSoat PRIMARY KEY (MaCong),
    CONSTRAINT FK_CongKiemSoat_KhuVuc FOREIGN KEY (MaKhuVuc) REFERENCES KhuVucBaiXe(MaKhuVuc),
    CONSTRAINT CK_Cong_HuongLan CHECK (HuongLan IN (1, 2, 3)),
    CONSTRAINT CK_Cong_TrangThai CHECK (TrangThaiHoatDong IN (0, 1, 2))
);
GO

-- 4. Bảng NhanVien: Tài khoản Quản trị viên, Cán bộ an ninh PCCC & Nhân viên bảo vệ trực cổng
CREATE TABLE NhanVien (
    MaNV                VARCHAR(10)     NOT NULL,
    HoTen               NVARCHAR(80)    NOT NULL,
    DienThoai           VARCHAR(15)     NOT NULL,
    Email               VARCHAR(100)    NULL,
    TenDangNhap         VARCHAR(40)     NOT NULL,
    MatKhauBam          VARCHAR(128)    NOT NULL,
    VaiTro              TINYINT         NOT NULL CONSTRAINT DF_NhanVien_VaiTro DEFAULT (2),
    -- VaiTro: 1 = Quản trị viên (Admin), 2 = Nhân viên trực cổng (Guard), 3 = Giám sát an ninh & PCCC
    TrangThaiLamViec    BIT             NOT NULL CONSTRAINT DF_NhanVien_TrangThai DEFAULT (1),
    CONSTRAINT PK_NhanVien PRIMARY KEY (MaNV),
    CONSTRAINT UQ_NhanVien_DienThoai UNIQUE (DienThoai),
    CONSTRAINT UQ_NhanVien_TenDangNhap UNIQUE (TenDangNhap),
    CONSTRAINT CK_NhanVien_VaiTro CHECK (VaiTro IN (1, 2, 3))
);
GO

-- 5. Bảng PhuongTienDangKy: Hồ sơ phương tiện nội bộ đăng ký cố định (Sinh viên, Giảng viên, CBVC)
CREATE TABLE PhuongTienDangKy (
    MaPT                INT             IDENTITY(1,1) NOT NULL,
    BienSoDangKy        VARCHAR(15)     NOT NULL,
    DinhDangBien        TINYINT         NOT NULL CONSTRAINT DF_PTDK_DinhDang DEFAULT (1),
    -- DinhDangBien: 1 = Biển 5 số chuẩn TT58/2020, 2 = Biển định danh chuẩn TT24/2023, 3 = Biển hệ cũ/Khác
    HoTenNguoiDangKy    NVARCHAR(80)    NOT NULL,
    MaSoDinhDanh        VARCHAR(20)     NOT NULL,
    DienThoaiLienHe     VARCHAR(15)     NOT NULL,
    MauSacDangKy        NVARCHAR(30)    NOT NULL,
    NhanHieuXe          NVARCHAR(50)    NULL,
    LoaiNhienLieu       TINYINT         NOT NULL CONSTRAINT DF_PTDK_NhienLieu DEFAULT (1),
    -- LoaiNhienLieu: 0 = Khác/Thô sơ, 1 = Xe xăng/dầu (ICE), 2 = Xe điện (EV), 3 = Xe Hybrid
    NgayHieuLuc         DATE            NOT NULL CONSTRAINT DF_PTDK_NgayHL DEFAULT (CAST(SYSDATETIME() AS DATE)),
    NgayHetHan          DATE            NULL,
    TrangThaiDangKy     TINYINT         NOT NULL CONSTRAINT DF_PTDK_TrangThai DEFAULT (1),
    -- TrangThaiDangKy: 0 = Hết hạn/Đã hủy, 1 = Đang hiệu lực, 2 = Tạm khóa kiểm tra
    MaLoaiPT            VARCHAR(10)     NOT NULL,
    CONSTRAINT PK_PhuongTienDangKy PRIMARY KEY (MaPT),
    CONSTRAINT UQ_PhuongTienDangKy_BienSo UNIQUE (BienSoDangKy),
    CONSTRAINT FK_PhuongTienDangKy_LoaiPT FOREIGN KEY (MaLoaiPT) REFERENCES LoaiPhuongTien(MaLoaiPT),
    CONSTRAINT CK_PTDK_DinhDang CHECK (DinhDangBien IN (1, 2, 3)),
    CONSTRAINT CK_PTDK_NhienLieu CHECK (LoaiNhienLieu IN (0, 1, 2, 3)),
    CONSTRAINT CK_PTDK_TrangThai CHECK (TrangThaiDangKy IN (0, 1, 2)),
    CONSTRAINT CK_PTDK_HanSuDung CHECK (NgayHetHan IS NULL OR NgayHetHan >= NgayHieuLuc)
);
GO

-- 6. Bảng DanhSachDen: Danh sách biển số cảnh báo an ninh, vi phạm nội quy hoặc xe báo mất cắp
CREATE TABLE DanhSachDen (
    MaDSDen             INT             IDENTITY(1,1) NOT NULL,
    BienSoCanhBao       VARCHAR(15)     NOT NULL,
    MucDoCanhBao        TINYINT         NOT NULL CONSTRAINT DF_DSDen_MucDo DEFAULT (2),
    -- MucDoCanhBao: 1 = Nhắc nhở/Theo dõi, 2 = Chặn cổng kiểm tra, 3 = Khẩn cấp an ninh (xe mất cắp/truy tìm)
    LyDoDuaVao          NVARCHAR(255)   NOT NULL,
    NgayCapNhat         DATETIME2(0)    NOT NULL CONSTRAINT DF_DSDen_Ngay DEFAULT (SYSDATETIME()),
    DangKichHoat        BIT             NOT NULL CONSTRAINT DF_DSDen_KichHoat DEFAULT (1),
    MaNVTao             VARCHAR(10)     NOT NULL,
    CONSTRAINT PK_DanhSachDen PRIMARY KEY (MaDSDen),
    CONSTRAINT UQ_DanhSachDen_BienSo UNIQUE (BienSoCanhBao),
    CONSTRAINT FK_DanhSachDen_NhanVien FOREIGN KEY (MaNVTao) REFERENCES NhanVien(MaNV),
    CONSTRAINT CK_DSDen_MucDo CHECK (MucDoCanhBao IN (1, 2, 3))
);
GO

-- 7. Bảng NhatKyVaoRa: Nhật ký sự kiện phương tiện qua cổng & Đối sánh Vào/Ra 3 lớp
--    Tách bạch rõ 3 cột: BienSoOCRGoc -> BienSoHauXuLy -> BienSoChinhThuc phục vụ đánh giá CLO3 & CLO4
CREATE TABLE NhatKyVaoRa (
    MaNhatKy                BIGINT          IDENTITY(1,1) NOT NULL,
    HuongVaoRa              TINYINT         NOT NULL,
    -- HuongVaoRa: 1 = Lượt VÀO (ENTRY), 2 = Lượt RA (EXIT)
    ThoiGianQuaCong         DATETIME2(0)    NOT NULL CONSTRAINT DF_NKVR_ThoiGian DEFAULT (SYSDATETIME()),
    BienSoOCRGoc            VARCHAR(15)     NULL,
    BienSoHauXuLy           VARCHAR(15)     NULL,
    BienSoChinhThuc         VARCHAR(15)     NOT NULL,
    DoTinCayOCR             DECIMAL(5,2)    NOT NULL CONSTRAINT DF_NKVR_DoTinCay DEFAULT (0),
    DieuKienAnh             TINYINT         NOT NULL CONSTRAINT DF_NKVR_DieuKienAnh DEFAULT (1),
    -- DieuKienAnh: 1 = Ban ngày rõ nét, 2 = Ban đêm/Thiếu sáng, 3 = Ngược sáng/Lóa đèn pha,
    --              4 = Góc nghiêng lớn/Biển 2 dòng lệch, 5 = Dính bùn/Mờ xước nặng
    DoTreXuLyMs             SMALLINT        NOT NULL CONSTRAINT DF_NKVR_DoTre DEFAULT (0),
    LoaiNhienLieu           TINYINT         NOT NULL CONSTRAINT DF_NKVR_NhienLieu DEFAULT (1),
    -- LoaiNhienLieu: 0 = Khác, 1 = Xe xăng/dầu (ICE), 2 = Xe điện (EV), 3 = Hybrid
    MauXeNhanDien           NVARCHAR(30)    NULL,
    DuongDanAnhToanCanh     VARCHAR(255)    NOT NULL,
    DuongDanAnhBienSo       VARCHAR(255)    NULL,
    TrangThaiLuot           TINYINT         NOT NULL CONSTRAINT DF_NKVR_TrangThai DEFAULT (1),
    -- TrangThaiLuot: 1 = Đang lưu trú trong bãi (chưa ra), 2 = Đã đối sánh Vào-Ra hoàn tất,
    --                3 = Lượt bất thường (Anti-Passback/Danh sách đen), 4 = Đóng cưỡng bức cuối ca
    CoCanhBao               TINYINT         NOT NULL CONSTRAINT DF_NKVR_CanhBao DEFAULT (0),
    -- CoCanhBao: 0 = Hợp lệ, 1 = Trùng Danh sách đen, 2 = Vi phạm Anti-Passback (Vào kép/Ra không Vào),
    --            3 = Lệch loại xe/màu sơn (Nghi tráo biển giả), 4 = Lưu trú quá hạn bất thường
    DaSuaTay                BIT             NOT NULL CONSTRAINT DF_NKVR_DaSuaTay DEFAULT (0),
    MaLuotVaoLienKet        BIGINT          NULL,
    MaCong                  VARCHAR(10)     NOT NULL,
    MaLoaiPT                VARCHAR(10)     NOT NULL,
    MaNVTruc                VARCHAR(10)     NOT NULL,
    MaPTDangKy              INT             NULL,
    CONSTRAINT PK_NhatKyVaoRa PRIMARY KEY (MaNhatKy),
    CONSTRAINT FK_NhatKyVaoRa_LuotVao FOREIGN KEY (MaLuotVaoLienKet) REFERENCES NhatKyVaoRa(MaNhatKy),
    CONSTRAINT FK_NhatKyVaoRa_Cong FOREIGN KEY (MaCong) REFERENCES CongKiemSoat(MaCong),
    CONSTRAINT FK_NhatKyVaoRa_LoaiPT FOREIGN KEY (MaLoaiPT) REFERENCES LoaiPhuongTien(MaLoaiPT),
    CONSTRAINT FK_NhatKyVaoRa_NhanVien FOREIGN KEY (MaNVTruc) REFERENCES NhanVien(MaNV),
    CONSTRAINT FK_NhatKyVaoRa_PTDangKy FOREIGN KEY (MaPTDangKy) REFERENCES PhuongTienDangKy(MaPT),
    CONSTRAINT CK_NKVR_Huong CHECK (HuongVaoRa IN (1, 2)),
    CONSTRAINT CK_NKVR_DoTinCay CHECK (DoTinCayOCR BETWEEN 0 AND 100),
    CONSTRAINT CK_NKVR_DieuKienAnh CHECK (DieuKienAnh IN (1, 2, 3, 4, 5)),
    CONSTRAINT CK_NKVR_DoTre CHECK (DoTreXuLyMs >= 0),
    CONSTRAINT CK_NKVR_NhienLieu CHECK (LoaiNhienLieu IN (0, 1, 2, 3)),
    CONSTRAINT CK_NKVR_TrangThai CHECK (TrangThaiLuot IN (1, 2, 3, 4)),
    CONSTRAINT CK_NKVR_CanhBao CHECK (CoCanhBao IN (0, 1, 2, 3, 4))
);
GO

-- 8. Bảng LichSuSuaBienSo: Nhật ký hậu kiểm chỉnh sửa biển số thủ công (Human-in-the-Loop Audit Trail)
CREATE TABLE LichSuSuaBienSo (
    MaLichSuSua             BIGINT          IDENTITY(1,1) NOT NULL,
    MaNhatKy                BIGINT          NOT NULL,
    BienSoTruocSua          VARCHAR(15)     NOT NULL,
    BienSoSauSua            VARCHAR(15)     NOT NULL,
    LyDoSua                 NVARCHAR(200)   NOT NULL,
    ThoiGianSua             DATETIME2(0)    NOT NULL CONSTRAINT DF_LSSBS_ThoiGian DEFAULT (SYSDATETIME()),
    ThoiGianThaoTacGiay     TINYINT         NULL,
    MaNVSua                 VARCHAR(10)     NOT NULL,
    CONSTRAINT PK_LichSuSuaBienSo PRIMARY KEY (MaLichSuSua),
    CONSTRAINT FK_LichSuSua_NhatKy FOREIGN KEY (MaNhatKy) REFERENCES NhatKyVaoRa(MaNhatKy),
    CONSTRAINT FK_LichSuSua_NhanVien FOREIGN KEY (MaNVSua) REFERENCES NhanVien(MaNV),
    CONSTRAINT CK_LSSBS_KhacNhau CHECK (BienSoSauSua <> BienSoTruocSua),
    CONSTRAINT CK_LSSBS_ThaoTac CHECK (ThoiGianThaoTacGiay IS NULL OR ThoiGianThaoTacGiay >= 0)
);
GO

/* ==========================================================================================
   PHẦN 2: THIẾT KẾ COMPOSITE B-TREE INDEX TỐI ƯU TRUY VẤN O(log D)
   ========================================================================================== */

-- 1. Chỉ mục tổ hợp phục vụ Đối sánh Vào/Ra & kiểm tra Anti-Passback dưới 0.2 ms trên >100.000 lượt
CREATE NONCLUSTERED INDEX IX_NhatKyVaoRa_DoiSanhBienSo
ON NhatKyVaoRa (BienSoChinhThuc ASC, HuongVaoRa ASC, TrangThaiLuot ASC, ThoiGianQuaCong DESC)
INCLUDE (MaLoaiPT, LoaiNhienLieu, MauXeNhanDien, DuongDanAnhToanCanh, DuongDanAnhBienSo, MaCong);
GO

-- 2. Chỉ mục tổ hợp phục vụ Thống kê tần suất khung giờ quá tải, tỷ lệ Xe điện PCCC & tra cứu lịch sử
CREATE NONCLUSTERED INDEX IX_NhatKyVaoRa_ThoiGianQuaCong
ON NhatKyVaoRa (ThoiGianQuaCong DESC, HuongVaoRa ASC)
INCLUDE (BienSoChinhThuc, LoaiNhienLieu, MaCong, MaLoaiPT, DieuKienAnh, DoTreXuLyMs, CoCanhBao);
GO

-- 3. Chỉ mục phục vụ tra cứu nhanh phương tiện nội bộ đang còn hiệu lực
CREATE NONCLUSTERED INDEX IX_PhuongTienDangKy_HieuLuc
ON PhuongTienDangKy (BienSoDangKy ASC, TrangThaiDangKy ASC)
INCLUDE (MaPT, MaLoaiPT, LoaiNhienLieu, MauSacDangKy, HoTenNguoiDangKy, NgayHetHan);
GO

-- 4. Chỉ mục có bộ lọc (Filtered B-Tree Index) quét tức thì biển số thuộc Danh sách đen đang kích hoạt
CREATE NONCLUSTERED INDEX IX_DanhSachDen_DangKichHoat
ON DanhSachDen (BienSoCanhBao ASC)
INCLUDE (MucDoCanhBao, LyDoDuaVao)
WHERE DangKichHoat = 1;
GO

/* ==========================================================================================
   PHẦN 3: CÀI ĐẶT CÁC TRIGGERS TOÀN VẸN DỮ LIỆU LIÊN BẢNG (CHUẨN MÔN INS339)
   ========================================================================================== */

-- Trigger 1: Kiểm tra trạng thái bãi xe, sức chứa quy đổi, cảnh báo ngưỡng Xe điện PCCC
--            và tự động đồng bộ số chỗ đang chiếm / số xe điện đang đỗ trên KhuVucBaiXe
CREATE OR ALTER TRIGGER trg_KiemTraSucChuaVaCapNhatBaiXe
ON NhatKyVaoRa
FOR INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    -- 1. Trường hợp INSERT lượt xe VÀO mới đang lưu trú (HuongVaoRa = 1 AND TrangThaiLuot = 1)
    IF NOT EXISTS (SELECT 1 FROM deleted)
    BEGIN
        -- Kiểm tra khu vực bãi xe có đang bị tạm đóng bảo trì hay không
        IF EXISTS (
            SELECT 1
            FROM inserted i
            INNER JOIN CongKiemSoat c ON i.MaCong = c.MaCong
            INNER JOIN KhuVucBaiXe kv ON c.MaKhuVuc = kv.MaKhuVuc
            WHERE i.HuongVaoRa = 1 AND kv.TrangThaiKhuVuc = 0
        )
        BEGIN
            RAISERROR (N'Lỗi: Khu vực bãi xe tương ứng với cổng này đang tạm đóng bảo trì!', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Kiểm tra vượt sức chứa quy đổi tối đa của khu vực bãi xe
        IF EXISTS (
            SELECT 1
            FROM KhuVucBaiXe kv
            INNER JOIN (
                SELECT c.MaKhuVuc, SUM(lp.HeSoChiemCho) AS ChoTangThem
                FROM inserted i
                INNER JOIN CongKiemSoat c ON i.MaCong = c.MaCong
                INNER JOIN LoaiPhuongTien lp ON i.MaLoaiPT = lp.MaLoaiPT
                WHERE i.HuongVaoRa = 1 AND i.TrangThaiLuot = 1
                GROUP BY c.MaKhuVuc
            ) tang ON kv.MaKhuVuc = tang.MaKhuVuc
            WHERE kv.SoChoDangChiem + tang.ChoTangThem > kv.SucChuaQuyDoi
        )
        BEGIN
            RAISERROR (N'Lỗi: Khu vực bãi xe đã vượt quá sức chứa quy đổi tối đa, không thể tiếp nhận thêm!', 16, 1);
            ROLLBACK TRAN;
            RETURN;
        END

        -- Cộng đồng bộ số chỗ đang chiếm và số lượng xe điện đang đỗ; bật cờ cảnh báo PCCC (TrangThaiKhuVuc = 2) nếu chạm ngưỡng
        UPDATE kv
        SET kv.SoChoDangChiem = kv.SoChoDangChiem + tang.ChoTangThem,
            kv.SoXeDienDangDo = kv.SoXeDienDangDo + tang.XeDienTangThem,
            kv.TrangThaiKhuVuc = CASE
                WHEN (kv.SoXeDienDangDo + tang.XeDienTangThem >= kv.GioiHanXeDienPCCC AND kv.GioiHanXeDienPCCC > 0)
                     OR (kv.SoChoDangChiem + tang.ChoTangThem >= kv.SucChuaQuyDoi)
                THEN 2
                ELSE 1
            END
        FROM KhuVucBaiXe kv
        INNER JOIN (
            SELECT c.MaKhuVuc,
                   SUM(lp.HeSoChiemCho) AS ChoTangThem,
                   SUM(CASE WHEN i.LoaiNhienLieu = 2 THEN 1 ELSE 0 END) AS XeDienTangThem
            FROM inserted i
            INNER JOIN CongKiemSoat c ON i.MaCong = c.MaCong
            INNER JOIN LoaiPhuongTien lp ON i.MaLoaiPT = lp.MaLoaiPT
            WHERE i.HuongVaoRa = 1 AND i.TrangThaiLuot = 1
            GROUP BY c.MaKhuVuc
        ) tang ON kv.MaKhuVuc = tang.MaKhuVuc;
    END

    -- 2. Trường hợp UPDATE đóng lượt VÀO (TrangThaiLuot chuyển từ 1 sang 2 hoặc 4 khi xe đã ra bãi)
    IF EXISTS (SELECT 1 FROM deleted) AND UPDATE(TrangThaiLuot)
    BEGIN
        UPDATE kv
        SET kv.SoChoDangChiem = CASE WHEN kv.SoChoDangChiem >= giam.ChoGiamDi THEN kv.SoChoDangChiem - giam.ChoGiamDi ELSE 0 END,
            kv.SoXeDienDangDo = CASE WHEN kv.SoXeDienDangDo >= giam.XeDienGiamDi THEN kv.SoXeDienDangDo - giam.XeDienGiamDi ELSE 0 END,
            kv.TrangThaiKhuVuc = CASE
                WHEN kv.TrangThaiKhuVuc = 0 THEN 0
                WHEN (kv.SoXeDienDangDo - giam.XeDienGiamDi >= kv.GioiHanXeDienPCCC AND kv.GioiHanXeDienPCCC > 0) THEN 2
                ELSE 1
            END
        FROM KhuVucBaiXe kv
        INNER JOIN (
            SELECT c.MaKhuVuc,
                   SUM(lp.HeSoChiemCho) AS ChoGiamDi,
                   SUM(CASE WHEN d.LoaiNhienLieu = 2 THEN 1 ELSE 0 END) AS XeDienGiamDi
            FROM inserted i
            INNER JOIN deleted d ON i.MaNhatKy = d.MaNhatKy
            INNER JOIN CongKiemSoat c ON i.MaCong = c.MaCong
            INNER JOIN LoaiPhuongTien lp ON i.MaLoaiPT = lp.MaLoaiPT
            WHERE d.HuongVaoRa = 1 AND d.TrangThaiLuot = 1 AND i.TrangThaiLuot IN (2, 4)
            GROUP BY c.MaKhuVuc
        ) giam ON kv.MaKhuVuc = giam.MaKhuVuc;
    END
END;
GO

-- Trigger 2: Kiểm tra hợp lệ thao tác sửa biển số thủ công, tự động đồng bộ ngược sang NhatKyVaoRa
--            và tự động bật cờ cảnh báo nếu biển số sau sửa nằm trong DanhSachDen
CREATE OR ALTER TRIGGER trg_DongBoSuaBienSoThuCong
ON LichSuSuaBienSo
FOR INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    -- Kiểm tra nhân viên thực hiện sửa phải đang ở trạng thái làm việc hoạt động
    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN NhanVien nv ON i.MaNVSua = nv.MaNV
        WHERE nv.TrangThaiLamViec = 0
    )
    BEGIN
        RAISERROR (N'Lỗi: Tài khoản nhân viên đã bị khóa, không có quyền hiệu chỉnh biển số!', 16, 1);
        ROLLBACK TRAN;
        RETURN;
    END

    -- Kiểm tra độ dài tối thiểu của chuỗi biển số sau khi sửa tay
    IF EXISTS (
        SELECT 1
        FROM inserted i
        WHERE LEN(LTRIM(RTRIM(i.BienSoSauSua))) < 5
    )
    BEGIN
        RAISERROR (N'Lỗi: Chuỗi biển số sau khi sửa tay không hợp lệ (độ dài tối thiểu 5 ký tự)!', 16, 1);
        ROLLBACK TRAN;
        RETURN;
    END

    -- Tự động đồng bộ BienSoChinhThuc, bật cờ DaSuaTay = 1 và quét lại DanhSachDen
    UPDATE nk
    SET nk.BienSoChinhThuc = LTRIM(RTRIM(i.BienSoSauSua)),
        nk.DaSuaTay = 1,
        nk.CoCanhBao = CASE
            WHEN EXISTS (
                SELECT 1 FROM DanhSachDen dsd
                WHERE dsd.BienSoCanhBao = LTRIM(RTRIM(i.BienSoSauSua)) AND dsd.DangKichHoat = 1
            ) THEN 1
            ELSE nk.CoCanhBao
        END
    FROM NhatKyVaoRa nk
    INNER JOIN inserted i ON nk.MaNhatKy = i.MaNhatKy;
END;
GO

-- Trigger 3: Ràng buộc toàn vẹn liên bảng giữa PhuongTienDangKy và DanhSachDen:
--            Chặn đăng ký lưu hành nội bộ đối với biển số đang bị cảnh báo khẩn cấp trong DanhSachDen
CREATE OR ALTER TRIGGER trg_ChanDangKyXeThuocDanhSachDen
ON PhuongTienDangKy
FOR INSERT, UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    IF EXISTS (
        SELECT 1
        FROM inserted i
        INNER JOIN DanhSachDen dsd ON i.BienSoDangKy = dsd.BienSoCanhBao
        WHERE i.TrangThaiDangKy = 1
          AND dsd.DangKichHoat = 1
          AND dsd.MucDoCanhBao >= 2
    )
    BEGIN
        RAISERROR (N'Lỗi: Phương tiện đang nằm trong Danh sách đen cảnh báo an ninh, không được cấp quyền đăng ký nội bộ!', 16, 1);
        ROLLBACK TRAN;
        RETURN;
    END
END;
GO

/* ==========================================================================================
   PHẦN 4: BỘ 40 THỦ TỤC LƯU TRỮ CRUD CHUẨN MÔN SOT355 (THẦY RẠNG) CHO 08 BẢNG
   Quy ước đặt tên bắt buộc: <TenBang>_DS, <TenBang>_CT, <TenBang>_Them, <TenBang>_Sua, <TenBang>_Xoa
   Tương thích trực tiếp với AppDbContext.cs (FromSqlRaw / ExecuteSqlRaw) trong ASP.NET Core MVC
   ========================================================================================== */

-- ------------------------- 4.1. Bảng LoaiPhuongTien (5 thủ tục) -------------------------
CREATE OR ALTER PROC LoaiPhuongTien_DS
AS
BEGIN
    SELECT * FROM LoaiPhuongTien ORDER BY MaLoaiPT;
END;
GO

CREATE OR ALTER PROC LoaiPhuongTien_CT
    @MaLoaiPT VARCHAR(10)
AS
BEGIN
    SELECT * FROM LoaiPhuongTien WHERE MaLoaiPT = @MaLoaiPT;
END;
GO

CREATE OR ALTER PROC LoaiPhuongTien_Them
    @MaLoaiPT VARCHAR(10),
    @TenLoaiPT NVARCHAR(60),
    @SoDongBienMacDinh TINYINT,
    @HeSoChiemCho TINYINT,
    @MoTa NVARCHAR(200) = NULL
AS
BEGIN
    INSERT INTO LoaiPhuongTien (MaLoaiPT, TenLoaiPT, SoDongBienMacDinh, HeSoChiemCho, MoTa)
    VALUES (@MaLoaiPT, @TenLoaiPT, @SoDongBienMacDinh, @HeSoChiemCho, @MoTa);
END;
GO

CREATE OR ALTER PROC LoaiPhuongTien_Sua
    @MaLoaiPT VARCHAR(10),
    @TenLoaiPT NVARCHAR(60),
    @SoDongBienMacDinh TINYINT,
    @HeSoChiemCho TINYINT,
    @MoTa NVARCHAR(200) = NULL
AS
BEGIN
    UPDATE LoaiPhuongTien
    SET TenLoaiPT = @TenLoaiPT,
        SoDongBienMacDinh = @SoDongBienMacDinh,
        HeSoChiemCho = @HeSoChiemCho,
        MoTa = @MoTa
    WHERE MaLoaiPT = @MaLoaiPT;
END;
GO

CREATE OR ALTER PROC LoaiPhuongTien_Xoa
    @MaLoaiPT VARCHAR(10)
AS
BEGIN
    DELETE FROM LoaiPhuongTien WHERE MaLoaiPT = @MaLoaiPT;
END;
GO

-- ------------------------- 4.2. Bảng KhuVucBaiXe (5 thủ tục) -------------------------
CREATE OR ALTER PROC KhuVucBaiXe_DS
AS
BEGIN
    SELECT * FROM KhuVucBaiXe ORDER BY MaKhuVuc;
END;
GO

CREATE OR ALTER PROC KhuVucBaiXe_CT
    @MaKhuVuc VARCHAR(10)
AS
BEGIN
    SELECT * FROM KhuVucBaiXe WHERE MaKhuVuc = @MaKhuVuc;
END;
GO

CREATE OR ALTER PROC KhuVucBaiXe_Them
    @MaKhuVuc VARCHAR(10),
    @TenKhuVuc NVARCHAR(100),
    @SucChuaQuyDoi SMALLINT,
    @GioiHanXeDienPCCC SMALLINT,
    @TrangThaiKhuVuc TINYINT = 1
AS
BEGIN
    INSERT INTO KhuVucBaiXe (MaKhuVuc, TenKhuVuc, SucChuaQuyDoi, GioiHanXeDienPCCC, SoChoDangChiem, SoXeDienDangDo, TrangThaiKhuVuc)
    VALUES (@MaKhuVuc, @TenKhuVuc, @SucChuaQuyDoi, @GioiHanXeDienPCCC, 0, 0, @TrangThaiKhuVuc);
END;
GO

CREATE OR ALTER PROC KhuVucBaiXe_Sua
    @MaKhuVuc VARCHAR(10),
    @TenKhuVuc NVARCHAR(100),
    @SucChuaQuyDoi SMALLINT,
    @GioiHanXeDienPCCC SMALLINT,
    @TrangThaiKhuVuc TINYINT
AS
BEGIN
    UPDATE KhuVucBaiXe
    SET TenKhuVuc = @TenKhuVuc,
        SucChuaQuyDoi = @SucChuaQuyDoi,
        GioiHanXeDienPCCC = @GioiHanXeDienPCCC,
        TrangThaiKhuVuc = @TrangThaiKhuVuc
    WHERE MaKhuVuc = @MaKhuVuc;
END;
GO

CREATE OR ALTER PROC KhuVucBaiXe_Xoa
    @MaKhuVuc VARCHAR(10)
AS
BEGIN
    DELETE FROM KhuVucBaiXe WHERE MaKhuVuc = @MaKhuVuc;
END;
GO

-- ------------------------- 4.3. Bảng CongKiemSoat (5 + 1 thủ tục lọc FK) -------------------------
CREATE OR ALTER PROC CongKiemSoat_DS
AS
BEGIN
    SELECT * FROM CongKiemSoat ORDER BY MaCong;
END;
GO

CREATE OR ALTER PROC CongKiemSoat_CT
    @MaCong VARCHAR(10)
AS
BEGIN
    SELECT * FROM CongKiemSoat WHERE MaCong = @MaCong;
END;
GO

CREATE OR ALTER PROC CongKiemSoat_Theo_KhuVuc
    @MaKhuVuc VARCHAR(10)
AS
BEGIN
    SELECT * FROM CongKiemSoat WHERE MaKhuVuc = @MaKhuVuc ORDER BY MaCong;
END;
GO

CREATE OR ALTER PROC CongKiemSoat_Them
    @MaCong VARCHAR(10),
    @TenCong NVARCHAR(100),
    @HuongLan TINYINT,
    @DiaChiLuonCamera VARCHAR(255),
    @TrangThaiHoatDong TINYINT,
    @MaKhuVuc VARCHAR(10)
AS
BEGIN
    INSERT INTO CongKiemSoat (MaCong, TenCong, HuongLan, DiaChiLuonCamera, TrangThaiHoatDong, MaKhuVuc)
    VALUES (@MaCong, @TenCong, @HuongLan, @DiaChiLuonCamera, @TrangThaiHoatDong, @MaKhuVuc);
END;
GO

CREATE OR ALTER PROC CongKiemSoat_Sua
    @MaCong VARCHAR(10),
    @TenCong NVARCHAR(100),
    @HuongLan TINYINT,
    @DiaChiLuonCamera VARCHAR(255),
    @TrangThaiHoatDong TINYINT,
    @MaKhuVuc VARCHAR(10)
AS
BEGIN
    UPDATE CongKiemSoat
    SET TenCong = @TenCong,
        HuongLan = @HuongLan,
        DiaChiLuonCamera = @DiaChiLuonCamera,
        TrangThaiHoatDong = @TrangThaiHoatDong,
        MaKhuVuc = @MaKhuVuc
    WHERE MaCong = @MaCong;
END;
GO

CREATE OR ALTER PROC CongKiemSoat_Xoa
    @MaCong VARCHAR(10)
AS
BEGIN
    DELETE FROM CongKiemSoat WHERE MaCong = @MaCong;
END;
GO

-- ------------------------- 4.4. Bảng NhanVien (5 thủ tục) -------------------------
CREATE OR ALTER PROC NhanVien_DS
AS
BEGIN
    SELECT * FROM NhanVien ORDER BY MaNV;
END;
GO

CREATE OR ALTER PROC NhanVien_CT
    @MaNV VARCHAR(10)
AS
BEGIN
    SELECT * FROM NhanVien WHERE MaNV = @MaNV;
END;
GO

CREATE OR ALTER PROC NhanVien_Them
    @MaNV VARCHAR(10),
    @HoTen NVARCHAR(80),
    @DienThoai VARCHAR(15),
    @Email VARCHAR(100) = NULL,
    @TenDangNhap VARCHAR(40),
    @MatKhauBam VARCHAR(128),
    @VaiTro TINYINT = 2,
    @TrangThaiLamViec BIT = 1
AS
BEGIN
    INSERT INTO NhanVien (MaNV, HoTen, DienThoai, Email, TenDangNhap, MatKhauBam, VaiTro, TrangThaiLamViec)
    VALUES (@MaNV, @HoTen, @DienThoai, @Email, @TenDangNhap, @MatKhauBam, @VaiTro, @TrangThaiLamViec);
END;
GO

CREATE OR ALTER PROC NhanVien_Sua
    @MaNV VARCHAR(10),
    @HoTen NVARCHAR(80),
    @DienThoai VARCHAR(15),
    @Email VARCHAR(100) = NULL,
    @TenDangNhap VARCHAR(40),
    @MatKhauBam VARCHAR(128),
    @VaiTro TINYINT,
    @TrangThaiLamViec BIT
AS
BEGIN
    UPDATE NhanVien
    SET HoTen = @HoTen,
        DienThoai = @DienThoai,
        Email = @Email,
        TenDangNhap = @TenDangNhap,
        MatKhauBam = @MatKhauBam,
        VaiTro = @VaiTro,
        TrangThaiLamViec = @TrangThaiLamViec
    WHERE MaNV = @MaNV;
END;
GO

CREATE OR ALTER PROC NhanVien_Xoa
    @MaNV VARCHAR(10)
AS
BEGIN
    DELETE FROM NhanVien WHERE MaNV = @MaNV;
END;
GO

-- ------------------------- 4.5. Bảng PhuongTienDangKy (5 thủ tục) -------------------------
CREATE OR ALTER PROC PhuongTienDangKy_DS
AS
BEGIN
    SELECT * FROM PhuongTienDangKy ORDER BY MaPT DESC;
END;
GO

CREATE OR ALTER PROC PhuongTienDangKy_CT
    @MaPT INT
AS
BEGIN
    SELECT * FROM PhuongTienDangKy WHERE MaPT = @MaPT;
END;
GO

CREATE OR ALTER PROC PhuongTienDangKy_Them
    @BienSoDangKy VARCHAR(15),
    @DinhDangBien TINYINT,
    @HoTenNguoiDangKy NVARCHAR(80),
    @MaSoDinhDanh VARCHAR(20),
    @DienThoaiLienHe VARCHAR(15),
    @MauSacDangKy NVARCHAR(30),
    @NhanHieuXe NVARCHAR(50) = NULL,
    @LoaiNhienLieu TINYINT,
    @NgayHieuLuc DATE,
    @NgayHetHan DATE = NULL,
    @TrangThaiDangKy TINYINT = 1,
    @MaLoaiPT VARCHAR(10)
AS
BEGIN
    INSERT INTO PhuongTienDangKy (
        BienSoDangKy, DinhDangBien, HoTenNguoiDangKy, MaSoDinhDanh, DienThoaiLienHe,
        MauSacDangKy, NhanHieuXe, LoaiNhienLieu, NgayHieuLuc, NgayHetHan, TrangThaiDangKy, MaLoaiPT
    )
    VALUES (
        @BienSoDangKy, @DinhDangBien, @HoTenNguoiDangKy, @MaSoDinhDanh, @DienThoaiLienHe,
        @MauSacDangKy, @NhanHieuXe, @LoaiNhienLieu, @NgayHieuLuc, @NgayHetHan, @TrangThaiDangKy, @MaLoaiPT
    );
END;
GO

CREATE OR ALTER PROC PhuongTienDangKy_Sua
    @MaPT INT,
    @BienSoDangKy VARCHAR(15),
    @DinhDangBien TINYINT,
    @HoTenNguoiDangKy NVARCHAR(80),
    @MaSoDinhDanh VARCHAR(20),
    @DienThoaiLienHe VARCHAR(15),
    @MauSacDangKy NVARCHAR(30),
    @NhanHieuXe NVARCHAR(50) = NULL,
    @LoaiNhienLieu TINYINT,
    @NgayHieuLuc DATE,
    @NgayHetHan DATE = NULL,
    @TrangThaiDangKy TINYINT,
    @MaLoaiPT VARCHAR(10)
AS
BEGIN
    UPDATE PhuongTienDangKy
    SET BienSoDangKy = @BienSoDangKy,
        DinhDangBien = @DinhDangBien,
        HoTenNguoiDangKy = @HoTenNguoiDangKy,
        MaSoDinhDanh = @MaSoDinhDanh,
        DienThoaiLienHe = @DienThoaiLienHe,
        MauSacDangKy = @MauSacDangKy,
        NhanHieuXe = @NhanHieuXe,
        LoaiNhienLieu = @LoaiNhienLieu,
        NgayHieuLuc = @NgayHieuLuc,
        NgayHetHan = @NgayHetHan,
        TrangThaiDangKy = @TrangThaiDangKy,
        MaLoaiPT = @MaLoaiPT
    WHERE MaPT = @MaPT;
END;
GO

CREATE OR ALTER PROC PhuongTienDangKy_Xoa
    @MaPT INT
AS
BEGIN
    DELETE FROM PhuongTienDangKy WHERE MaPT = @MaPT;
END;
GO

-- ------------------------- 4.6. Bảng DanhSachDen (5 thủ tục) -------------------------
CREATE OR ALTER PROC DanhSachDen_DS
AS
BEGIN
    SELECT * FROM DanhSachDen ORDER BY DangKichHoat DESC, MucDoCanhBao DESC, NgayCapNhat DESC;
END;
GO

CREATE OR ALTER PROC DanhSachDen_CT
    @MaDSDen INT
AS
BEGIN
    SELECT * FROM DanhSachDen WHERE MaDSDen = @MaDSDen;
END;
GO

CREATE OR ALTER PROC DanhSachDen_Them
    @BienSoCanhBao VARCHAR(15),
    @MucDoCanhBao TINYINT,
    @LyDoDuaVao NVARCHAR(255),
    @DangKichHoat BIT = 1,
    @MaNVTao VARCHAR(10)
AS
BEGIN
    INSERT INTO DanhSachDen (BienSoCanhBao, MucDoCanhBao, LyDoDuaVao, NgayCapNhat, DangKichHoat, MaNVTao)
    VALUES (@BienSoCanhBao, @MucDoCanhBao, @LyDoDuaVao, SYSDATETIME(), @DangKichHoat, @MaNVTao);
END;
GO

CREATE OR ALTER PROC DanhSachDen_Sua
    @MaDSDen INT,
    @BienSoCanhBao VARCHAR(15),
    @MucDoCanhBao TINYINT,
    @LyDoDuaVao NVARCHAR(255),
    @DangKichHoat BIT,
    @MaNVTao VARCHAR(10)
AS
BEGIN
    UPDATE DanhSachDen
    SET BienSoCanhBao = @BienSoCanhBao,
        MucDoCanhBao = @MucDoCanhBao,
        LyDoDuaVao = @LyDoDuaVao,
        NgayCapNhat = SYSDATETIME(),
        DangKichHoat = @DangKichHoat,
        MaNVTao = @MaNVTao
    WHERE MaDSDen = @MaDSDen;
END;
GO

CREATE OR ALTER PROC DanhSachDen_Xoa
    @MaDSDen INT
AS
BEGIN
    DELETE FROM DanhSachDen WHERE MaDSDen = @MaDSDen;
END;
GO

-- ------------------------- 4.7. Bảng NhatKyVaoRa (5 thủ tục) -------------------------
CREATE OR ALTER PROC NhatKyVaoRa_DS
AS
BEGIN
    SELECT * FROM NhatKyVaoRa ORDER BY ThoiGianQuaCong DESC, MaNhatKy DESC;
END;
GO

CREATE OR ALTER PROC NhatKyVaoRa_CT
    @MaNhatKy BIGINT
AS
BEGIN
    SELECT * FROM NhatKyVaoRa WHERE MaNhatKy = @MaNhatKy;
END;
GO

CREATE OR ALTER PROC NhatKyVaoRa_Them
    @HuongVaoRa TINYINT,
    @ThoiGianQuaCong DATETIME2(0) = NULL,
    @BienSoOCRGoc VARCHAR(15) = NULL,
    @BienSoHauXuLy VARCHAR(15) = NULL,
    @BienSoChinhThuc VARCHAR(15),
    @DoTinCayOCR DECIMAL(5,2),
    @DieuKienAnh TINYINT,
    @DoTreXuLyMs SMALLINT,
    @LoaiNhienLieu TINYINT,
    @MauXeNhanDien NVARCHAR(30) = NULL,
    @DuongDanAnhToanCanh VARCHAR(255),
    @DuongDanAnhBienSo VARCHAR(255) = NULL,
    @TrangThaiLuot TINYINT = 1,
    @CoCanhBao TINYINT = 0,
    @MaLuotVaoLienKet BIGINT = NULL,
    @MaCong VARCHAR(10),
    @MaLoaiPT VARCHAR(10),
    @MaNVTruc VARCHAR(10),
    @MaPTDangKy INT = NULL
AS
BEGIN
    INSERT INTO NhatKyVaoRa (
        HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
        DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
        DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
        MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
    )
    VALUES (
        @HuongVaoRa, ISNULL(@ThoiGianQuaCong, SYSDATETIME()), @BienSoOCRGoc, @BienSoHauXuLy, @BienSoChinhThuc,
        @DoTinCayOCR, @DieuKienAnh, @DoTreXuLyMs, @LoaiNhienLieu, @MauXeNhanDien,
        @DuongDanAnhToanCanh, @DuongDanAnhBienSo, @TrangThaiLuot, @CoCanhBao, 0,
        @MaLuotVaoLienKet, @MaCong, @MaLoaiPT, @MaNVTruc, @MaPTDangKy
    );
END;
GO

CREATE OR ALTER PROC NhatKyVaoRa_Sua
    @MaNhatKy BIGINT,
    @BienSoChinhThuc VARCHAR(15),
    @LoaiNhienLieu TINYINT,
    @MauXeNhanDien NVARCHAR(30) = NULL,
    @TrangThaiLuot TINYINT,
    @CoCanhBao TINYINT,
    @MaLoaiPT VARCHAR(10)
AS
BEGIN
    UPDATE NhatKyVaoRa
    SET BienSoChinhThuc = @BienSoChinhThuc,
        LoaiNhienLieu = @LoaiNhienLieu,
        MauXeNhanDien = @MauXeNhanDien,
        TrangThaiLuot = @TrangThaiLuot,
        CoCanhBao = @CoCanhBao,
        MaLoaiPT = @MaLoaiPT
    WHERE MaNhatKy = @MaNhatKy;
END;
GO

CREATE OR ALTER PROC NhatKyVaoRa_Xoa
    @MaNhatKy BIGINT
AS
BEGIN
    DELETE FROM NhatKyVaoRa WHERE MaNhatKy = @MaNhatKy;
END;
GO

-- ------------------------- 4.8. Bảng LichSuSuaBienSo (5 thủ tục) -------------------------
CREATE OR ALTER PROC LichSuSuaBienSo_DS
AS
BEGIN
    SELECT * FROM LichSuSuaBienSo ORDER BY ThoiGianSua DESC, MaLichSuSua DESC;
END;
GO

CREATE OR ALTER PROC LichSuSuaBienSo_CT
    @MaLichSuSua BIGINT
AS
BEGIN
    SELECT * FROM LichSuSuaBienSo WHERE MaLichSuSua = @MaLichSuSua;
END;
GO

CREATE OR ALTER PROC LichSuSuaBienSo_Them
    @MaNhatKy BIGINT,
    @BienSoTruocSua VARCHAR(15),
    @BienSoSauSua VARCHAR(15),
    @LyDoSua NVARCHAR(200),
    @ThoiGianThaoTacGiay TINYINT = NULL,
    @MaNVSua VARCHAR(10)
AS
BEGIN
    INSERT INTO LichSuSuaBienSo (
        MaNhatKy, BienSoTruocSua, BienSoSauSua, LyDoSua, ThoiGianSua, ThoiGianThaoTacGiay, MaNVSua
    )
    VALUES (
        @MaNhatKy, @BienSoTruocSua, @BienSoSauSua, @LyDoSua, SYSDATETIME(), @ThoiGianThaoTacGiay, @MaNVSua
    );
END;
GO

CREATE OR ALTER PROC LichSuSuaBienSo_Sua
    @MaLichSuSua BIGINT,
    @BienSoSauSua VARCHAR(15),
    @LyDoSua NVARCHAR(200),
    @ThoiGianThaoTacGiay TINYINT = NULL,
    @MaNVSua VARCHAR(10)
AS
BEGIN
    UPDATE LichSuSuaBienSo
    SET BienSoSauSua = @BienSoSauSua,
        LyDoSua = @LyDoSua,
        ThoiGianThaoTacGiay = @ThoiGianThaoTacGiay,
        MaNVSua = @MaNVSua
    WHERE MaLichSuSua = @MaLichSuSua;
END;
GO

CREATE OR ALTER PROC LichSuSuaBienSo_Xoa
    @MaLichSuSua BIGINT
AS
BEGIN
    DELETE FROM LichSuSuaBienSo WHERE MaLichSuSua = @MaLichSuSua;
END;
GO

/* ==========================================================================================
   PHẦN 5: CÁC HÀM (FUNCTIONS) & THỦ TỤC NGHIỆP VỤ CHUYÊN SÂU (CHUẨN INS339 & ĐỀ TÀI #11)
   ========================================================================================== */

-- Hàm 1 (Scalar Function): Rút gọn chuỗi biển số về dạng khóa thuần chữ-số (VD: '79-N1 123.45' -> '79N112345')
CREATE OR ALTER FUNCTION fn_ChuanHoaChuoiBienSo (@BienSo VARCHAR(15))
RETURNS VARCHAR(15)
AS
BEGIN
    IF @BienSo IS NULL RETURN NULL;
    DECLARE @KetQua VARCHAR(15) = UPPER(LTRIM(RTRIM(@BienSo)));
    SET @KetQua = REPLACE(REPLACE(REPLACE(@KetQua, '-', ''), '.', ''), ' ', '');
    RETURN @KetQua;
END;
GO

-- Hàm 2 (Scalar Function): Tính khoảng cách chỉnh sửa Levenshtein giữa 2 biển số rút gọn
--                          Hỗ trợ quét khớp mờ Danh sách đen (<= 1 ký tự) & gợi ý sửa tay biển bẩn
CREATE OR ALTER FUNCTION fn_TinhKhoangCachLevenshtein (
    @BienSo1 VARCHAR(15),
    @BienSo2 VARCHAR(15)
)
RETURNS TINYINT
AS
BEGIN
    DECLARE @s VARCHAR(15) = ISNULL(dbo.fn_ChuanHoaChuoiBienSo(@BienSo1), '');
    DECLARE @t VARCHAR(15) = ISNULL(dbo.fn_ChuanHoaChuoiBienSo(@BienSo2), '');
    DECLARE @n INT = LEN(@s), @m INT = LEN(@t);

    IF @n = 0 RETURN CAST(@m AS TINYINT);
    IF @m = 0 RETURN CAST(@n AS TINYINT);
    IF @s = @t RETURN 0;

    -- Biểu diễn hàng quy hoạch động v0, v1 bằng chuỗi nhị phân 16 bytes (mỗi ô 1 byte)
    DECLARE @v0 VARBINARY(16) = 0x000102030405060708090A0B0C0D0E0F;
    DECLARE @v1 VARBINARY(16);
    DECLARE @i INT = 1, @j INT, @cost INT, @ins INT, @del INT, @sub INT, @minVal INT;

    WHILE @i <= @n
    BEGIN
        SET @v1 = CAST(CAST(@i AS TINYINT) AS BINARY(1));
        SET @j = 1;
        WHILE @j <= @m
        BEGIN
            SET @cost = CASE WHEN SUBSTRING(@s, @i, 1) = SUBSTRING(@t, @j, 1) THEN 0 ELSE 1 END;
            SET @del = CAST(SUBSTRING(@v0, @j + 1, 1) AS INT) + 1;
            SET @ins = CAST(SUBSTRING(@v1, @j, 1) AS INT) + 1;
            SET @sub = CAST(SUBSTRING(@v0, @j, 1) AS INT) + @cost;

            SET @minVal = @del;
            IF @ins < @minVal SET @minVal = @ins;
            IF @sub < @minVal SET @minVal = @sub;

            SET @v1 = @v1 + CAST(CAST(@minVal AS TINYINT) AS BINARY(1));
            SET @j = @j + 1;
        END
        SET @v0 = @v1;
        SET @i = @i + 1;
    END

    RETURN CAST(SUBSTRING(@v0, @m + 1, 1) AS TINYINT);
END;
GO

-- Hàm 3 (Inline Table-Valued Function): Liệt kê danh sách xe đang lưu trú trong bãi theo khu vực
CREATE OR ALTER FUNCTION fn_DanhSachXeDangTrongBai (@MaKhuVuc VARCHAR(10) = NULL)
RETURNS TABLE
AS
RETURN (
    SELECT nk.MaNhatKy,
           nk.BienSoChinhThuc,
           nk.ThoiGianQuaCong AS ThoiGianVao,
           DATEDIFF(MINUTE, nk.ThoiGianQuaCong, SYSDATETIME()) AS SoPhutLuuTru,
           lp.TenLoaiPT,
           nk.LoaiNhienLieu,
           CASE nk.LoaiNhienLieu
               WHEN 2 THEN N'Xe điện (EV)'
               WHEN 1 THEN N'Xe xăng/dầu (ICE)'
               WHEN 3 THEN N'Xe Hybrid'
               ELSE N'Khác'
           END AS TenLoaiNhienLieu,
           nk.MauXeNhanDien,
           c.MaCong,
           c.TenCong,
           kv.MaKhuVuc,
           kv.TenKhuVuc,
           nk.DuongDanAnhToanCanh,
           nk.DuongDanAnhBienSo
    FROM NhatKyVaoRa nk
    INNER JOIN CongKiemSoat c ON nk.MaCong = c.MaCong
    INNER JOIN KhuVucBaiXe kv ON c.MaKhuVuc = kv.MaKhuVuc
    INNER JOIN LoaiPhuongTien lp ON nk.MaLoaiPT = lp.MaLoaiPT
    WHERE nk.HuongVaoRa = 1
      AND nk.TrangThaiLuot = 1
      AND (@MaKhuVuc IS NULL OR kv.MaKhuVuc = @MaKhuVuc)
);
GO

-- Thủ tục nghiệp vụ 1: Ghi nhận sự kiện AI Camera & Đối sánh Vào/Ra 3 lớp + Phát hiện Anti-Passback + Quét Danh sách đen
CREATE OR ALTER PROC sp_GhiNhanVaDoiSanhVaoRa
    @MaCong                 VARCHAR(10),
    @HuongVaoRa             TINYINT,
    @BienSoOCRGoc           VARCHAR(15) = NULL,
    @BienSoHauXuLy          VARCHAR(15) = NULL,
    @BienSoChinhThuc        VARCHAR(15),
    @DoTinCayOCR            DECIMAL(5,2),
    @DieuKienAnh            TINYINT,
    @DoTreXuLyMs            SMALLINT,
    @MaLoaiPT               VARCHAR(10),
    @LoaiNhienLieu          TINYINT = NULL,
    @MauXeNhanDien          NVARCHAR(30) = NULL,
    @DuongDanAnhToanCanh    VARCHAR(255),
    @DuongDanAnhBienSo      VARCHAR(255) = NULL,
    @MaNVTruc               VARCHAR(10)
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @MaPTDangKy INT = NULL;
    DECLARE @NhienLieuChot TINYINT = ISNULL(@LoaiNhienLieu, 1);
    DECLARE @MauDangKy NVARCHAR(30) = NULL;
    DECLARE @LoaiPTDangKy VARCHAR(10) = NULL;
    DECLARE @CoCanhBao TINYINT = 0;
    DECLARE @TrangThaiLuot TINYINT = 1;
    DECLARE @MaLuotVao BIGINT = NULL;
    DECLARE @LoaiPTLucVao VARCHAR(10) = NULL;
    DECLARE @MauXeLucVao NVARCHAR(30) = NULL;
    DECLARE @AnhToanCanhLucVao VARCHAR(255) = NULL;
    DECLARE @AnhBienSoLucVao VARCHAR(255) = NULL;
    DECLARE @ThoiGianLucVao DATETIME2(0) = NULL;
    DECLARE @ThongDiepKetQua NVARCHAR(300) = N'Hợp lệ';

    -- Bước 1: Đối chiếu hồ sơ phương tiện nội bộ đang còn hiệu lực
    SELECT TOP 1
        @MaPTDangKy = MaPT,
        @NhienLieuChot = CASE WHEN @LoaiNhienLieu IS NULL OR @LoaiNhienLieu = 0 THEN LoaiNhienLieu ELSE @LoaiNhienLieu END,
        @MauDangKy = MauSacDangKy,
        @LoaiPTDangKy = MaLoaiPT
    FROM PhuongTienDangKy
    WHERE BienSoDangKy = @BienSoChinhThuc
      AND TrangThaiDangKy = 1
      AND (NgayHetHan IS NULL OR NgayHetHan >= CAST(SYSDATETIME() AS DATE));

    -- Bước 2: Quét Danh sách đen (cả khớp chính xác O(log D) lẫn khớp mờ Levenshtein <= 1 chống sửa 1 ký tự)
    IF EXISTS (
        SELECT 1
        FROM DanhSachDen
        WHERE DangKichHoat = 1
          AND (BienSoCanhBao = @BienSoChinhThuc
               OR dbo.fn_TinhKhoangCachLevenshtein(BienSoCanhBao, @BienSoChinhThuc) <= 1)
    )
    BEGIN
        SET @CoCanhBao = 1;
        SET @ThongDiepKetQua = N'CẢNH BÁO ĐỎ: Biển số khớp hoặc nghi vấn biến đổi từ Danh sách đen!';
    END

    -- Bước 3: Kiểm tra Đối sánh Vào/Ra 3 lớp & Anti-Passback thông qua Composite B-Tree Index
    SELECT TOP 1
        @MaLuotVao = MaNhatKy,
        @LoaiPTLucVao = MaLoaiPT,
        @MauXeLucVao = MauXeNhanDien,
        @AnhToanCanhLucVao = DuongDanAnhToanCanh,
        @AnhBienSoLucVao = DuongDanAnhBienSo,
        @ThoiGianLucVao = ThoiGianQuaCong
    FROM NhatKyVaoRa
    WHERE BienSoChinhThuc = @BienSoChinhThuc
      AND HuongVaoRa = 1
      AND TrangThaiLuot = 1
    ORDER BY ThoiGianQuaCong DESC;

    BEGIN TRAN;
    BEGIN TRY
        IF @HuongVaoRa = 1 -- XỬ LÝ LÀN VÀO (ENTRY)
        BEGIN
            IF @MaLuotVao IS NOT NULL -- Xe đang ở trong bãi chưa ra mà lại có lượt vào mới -> Anti-Passback!
            BEGIN
                IF @CoCanhBao = 0 SET @CoCanhBao = 2;
                SET @TrangThaiLuot = 3;
                SET @ThongDiepKetQua = N'CẢNH BÁO ANTI-PASSBACK: Biển số này đang có lượt VÀO chưa đóng trong bãi!';
            END
            ELSE IF @MaPTDangKy IS NOT NULL AND (@LoaiPTDangKy <> @MaLoaiPT OR (@MauDangKy IS NOT NULL AND @MauXeNhanDien IS NOT NULL AND @MauDangKy <> @MauXeNhanDien))
            BEGIN
                IF @CoCanhBao = 0 SET @CoCanhBao = 3;
                SET @ThongDiepKetQua = N'CẢNH BÁO LỚP 3: Loại xe hoặc màu sơn nhận diện khác với hồ sơ đăng ký nội bộ!';
            END

            INSERT INTO NhatKyVaoRa (
                HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
                DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
                DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
                MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
            )
            VALUES (
                1, SYSDATETIME(), @BienSoOCRGoc, @BienSoHauXuLy, @BienSoChinhThuc,
                @DoTinCayOCR, @DieuKienAnh, @DoTreXuLyMs, @NhienLieuChot, @MauXeNhanDien,
                @DuongDanAnhToanCanh, @DuongDanAnhBienSo, @TrangThaiLuot, @CoCanhBao, 0,
                NULL, @MaCong, @MaLoaiPT, @MaNVTruc, @MaPTDangKy
            );
        END
        ELSE -- XỬ LÝ LÀN RA (EXIT)
        BEGIN
            IF @MaLuotVao IS NULL -- Xe ra nhưng không tồn tại lượt vào đang mở -> Anti-Passback / Ghost Exit!
            BEGIN
                IF @CoCanhBao = 0 SET @CoCanhBao = 2;
                SET @TrangThaiLuot = 3;
                SET @ThongDiepKetQua = N'CẢNH BÁO ANTI-PASSBACK: Không tìm thấy lượt VÀO hợp lệ của biển số này!';
            END
            ELSE
            BEGIN
                -- Đối sánh Lớp 3: So khớp loại phương tiện và màu sơn giữa lúc Vào và lúc Ra
                IF (@LoaiPTLucVao <> @MaLoaiPT)
                   OR (@MauXeLucVao IS NOT NULL AND @MauXeNhanDien IS NOT NULL AND @MauXeLucVao <> @MauXeNhanDien)
                BEGIN
                    IF @CoCanhBao = 0 SET @CoCanhBao = 3;
                    SET @TrangThaiLuot = 3;
                    SET @ThongDiepKetQua = N'CẢNH BÁO TRÁO BIỂN (LỚP 3): Loại xe/màu sơn lúc RA không khớp lúc VÀO!';
                END
                ELSE
                BEGIN
                    SET @TrangThaiLuot = 2;
                    IF @CoCanhBao = 0 SET @ThongDiepKetQua = N'Đối sánh Vào/Ra 3 lớp khớp hoàn toàn - Cho phép thông hành.';

                    -- Đóng lượt VÀO tương ứng (kích hoạt Trigger giảm tải chỗ đỗ trên KhuVucBaiXe)
                    UPDATE NhatKyVaoRa
                    SET TrangThaiLuot = 2
                    WHERE MaNhatKy = @MaLuotVao;
                END
            END

            INSERT INTO NhatKyVaoRa (
                HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
                DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
                DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
                MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
            )
            VALUES (
                2, SYSDATETIME(), @BienSoOCRGoc, @BienSoHauXuLy, @BienSoChinhThuc,
                @DoTinCayOCR, @DieuKienAnh, @DoTreXuLyMs, @NhienLieuChot, @MauXeNhanDien,
                @DuongDanAnhToanCanh, @DuongDanAnhBienSo, @TrangThaiLuot, @CoCanhBao, 0,
                @MaLuotVao, @MaCong, @MaLoaiPT, @MaNVTruc, @MaPTDangKy
            );
        END

        DECLARE @MaNhatKyMoi BIGINT = SCOPE_IDENTITY();
        COMMIT TRAN;

        -- Trả kết quả tức thời cho giao diện trực cổng ASP.NET Core MVC
        SELECT @MaNhatKyMoi AS MaNhatKyMoi,
               @BienSoChinhThuc AS BienSoChinhThuc,
               @HuongVaoRa AS HuongVaoRa,
               @TrangThaiLuot AS TrangThaiLuot,
               @CoCanhBao AS CoCanhBao,
               @ThongDiepKetQua AS ThongDiepKetQua,
               @MaLuotVao AS MaLuotVaoDoiUng,
               @ThoiGianLucVao AS ThoiGianLucVao,
               @AnhToanCanhLucVao AS AnhToanCanhLucVao,
               @AnhBienSoLucVao AS AnhBienSoLucVao;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        DECLARE @ErrMsg NVARCHAR(4000) = ERROR_MESSAGE();
        RAISERROR (@ErrMsg, 16, 1);
    END CATCH
END;
GO

-- Thủ tục nghiệp vụ 2: Bảo vệ sửa biển số thủ công kèm ghi vết Audit Log & tự động tái đối sánh lượt Ra
CREATE OR ALTER PROC sp_SuaBienSoThuCong
    @MaNhatKy               BIGINT,
    @BienSoMoi              VARCHAR(15),
    @LyDoSua                NVARCHAR(200),
    @ThoiGianThaoTacGiay    TINYINT = NULL,
    @MaNVSua                VARCHAR(10)
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @BienSoCu VARCHAR(15), @Huong TINYINT, @TrangThaiHienTai TINYINT, @MaLuotVaoKhop BIGINT = NULL;

    SELECT @BienSoCu = BienSoChinhThuc,
           @Huong = HuongVaoRa,
           @TrangThaiHienTai = TrangThaiLuot
    FROM NhatKyVaoRa
    WHERE MaNhatKy = @MaNhatKy;

    IF @BienSoCu IS NULL
    BEGIN
        RAISERROR (N'Lỗi: Không tìm thấy bản ghi nhật ký cần hiệu chỉnh!', 16, 1);
        RETURN;
    END

    BEGIN TRAN;
    BEGIN TRY
        -- Thêm bản ghi Audit Log (Trigger trg_DongBoSuaBienSoThuCong sẽ tự đồng bộ BienSoChinhThuc & DaSuaTay)
        INSERT INTO LichSuSuaBienSo (
            MaNhatKy, BienSoTruocSua, BienSoSauSua, LyDoSua, ThoiGianSua, ThoiGianThaoTacGiay, MaNVSua
        )
        VALUES (
            @MaNhatKy, @BienSoCu, LTRIM(RTRIM(@BienSoMoi)), @LyDoSua, SYSDATETIME(), @ThoiGianThaoTacGiay, @MaNVSua
        );

        -- Nếu đây là lượt RA bị cảnh báo do biển bùn mờ, tự động tìm lại lượt VÀO mở của biển số mới để hoàn tất đối sánh
        IF @Huong = 2 AND @TrangThaiHienTai = 3
        BEGIN
            SELECT TOP 1 @MaLuotVaoKhop = MaNhatKy
            FROM NhatKyVaoRa
            WHERE BienSoChinhThuc = LTRIM(RTRIM(@BienSoMoi))
              AND HuongVaoRa = 1
              AND TrangThaiLuot = 1
            ORDER BY ThoiGianQuaCong DESC;

            IF @MaLuotVaoKhop IS NOT NULL
            BEGIN
                UPDATE NhatKyVaoRa SET TrangThaiLuot = 2 WHERE MaNhatKy = @MaLuotVaoKhop;
                UPDATE NhatKyVaoRa
                SET MaLuotVaoLienKet = @MaLuotVaoKhop,
                    TrangThaiLuot = 2,
                    CoCanhBao = CASE WHEN CoCanhBao = 2 THEN 0 ELSE CoCanhBao END
                WHERE MaNhatKy = @MaNhatKy;
            END
        END

        COMMIT TRAN;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRAN;
        DECLARE @Err NVARCHAR(4000) = ERROR_MESSAGE();
        RAISERROR (@Err, 16, 1);
    END CATCH
END;
GO

-- Thủ tục nghiệp vụ 3: Thủ tục lưu trữ đa năng tra cứu nhật ký cổng (chuẩn bài giảng INS339)
CREATE OR ALTER PROC sp_TraCuuNhatKyDaNang
    @TuKhoaBienSo   VARCHAR(15) = NULL,
    @TuNgay         DATETIME2(0) = NULL,
    @DenNgay        DATETIME2(0) = NULL,
    @HuongVaoRa     TINYINT = NULL,
    @LoaiNhienLieu  TINYINT = NULL,
    @CoCanhBao      TINYINT = NULL,
    @MaKhuVuc       VARCHAR(10) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    SELECT nk.MaNhatKy,
           nk.ThoiGianQuaCong,
           CASE nk.HuongVaoRa WHEN 1 THEN N'Lượt VÀO' ELSE N'Lượt RA' END AS TenHuong,
           nk.BienSoOCRGoc,
           nk.BienSoHauXuLy,
           nk.BienSoChinhThuc,
           nk.DoTinCayOCR,
           nk.DoTreXuLyMs,
           lp.TenLoaiPT,
           CASE nk.LoaiNhienLieu WHEN 2 THEN N'Xe điện' WHEN 1 THEN N'Xe xăng' ELSE N'Khác' END AS NhienLieu,
           nk.MauXeNhanDien,
           c.TenCong,
           kv.TenKhuVuc,
           nv.HoTen AS NhanVienTruc,
           nk.DaSuaTay,
           nk.CoCanhBao,
           nk.DuongDanAnhToanCanh,
           nk.DuongDanAnhBienSo
    FROM NhatKyVaoRa nk
    INNER JOIN CongKiemSoat c ON nk.MaCong = c.MaCong
    INNER JOIN KhuVucBaiXe kv ON c.MaKhuVuc = kv.MaKhuVuc
    INNER JOIN LoaiPhuongTien lp ON nk.MaLoaiPT = lp.MaLoaiPT
    INNER JOIN NhanVien nv ON nk.MaNVTruc = nv.MaNV
    WHERE (@TuKhoaBienSo IS NULL OR nk.BienSoChinhThuc LIKE '%' + @TuKhoaBienSo + '%')
      AND (@TuNgay IS NULL OR nk.ThoiGianQuaCong >= @TuNgay)
      AND (@DenNgay IS NULL OR nk.ThoiGianQuaCong <= @DenNgay)
      AND (@HuongVaoRa IS NULL OR nk.HuongVaoRa = @HuongVaoRa)
      AND (@LoaiNhienLieu IS NULL OR nk.LoaiNhienLieu = @LoaiNhienLieu)
      AND (@CoCanhBao IS NULL OR nk.CoCanhBao = @CoCanhBao)
      AND (@MaKhuVuc IS NULL OR kv.MaKhuVuc = @MaKhuVuc)
    ORDER BY nk.ThoiGianQuaCong DESC;
END;
GO

-- Thủ tục nghiệp vụ 4: Thống kê tần suất khung giờ quá tải tại cổng & Tỷ lệ Xe điện cảnh báo PCCC
CREATE OR ALTER PROC sp_ThongKeKhungGioQuaTaiVaPCCC
    @NgayThongKe    DATE = NULL,
    @NguongQuaTaiGio INT = 120
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @NgayChon DATE = ISNULL(@NgayThongKe, CAST(SYSDATETIME() AS DATE));

    -- Bảng kết quả 1: Phân bố lưu lượng phương tiện qua cổng theo khung giờ (0h..23h)
    SELECT DATEPART(HOUR, nk.ThoiGianQuaCong) AS KhungGio,
           COUNT(*) AS TongLuotQuaCong,
           SUM(CASE WHEN nk.HuongVaoRa = 1 THEN 1 ELSE 0 END) AS SoLuotVao,
           SUM(CASE WHEN nk.HuongVaoRa = 2 THEN 1 ELSE 0 END) AS SoLuotRa,
           SUM(CASE WHEN nk.LoaiNhienLieu = 2 THEN 1 ELSE 0 END) AS SoLuotXeDien,
           SUM(CASE WHEN nk.LoaiNhienLieu = 1 THEN 1 ELSE 0 END) AS SoLuotXeXang,
           CAST(100.0 * SUM(CASE WHEN nk.LoaiNhienLieu = 2 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS TyLeXeDienPhanTram,
           AVG(CAST(nk.DoTreXuLyMs AS INT)) AS DoTreTrungBinhMs,
           CASE
               WHEN COUNT(*) >= @NguongQuaTaiGio THEN N'QUÁ TẢI - Cần mở thêm làn phụ'
               WHEN COUNT(*) >= (@NguongQuaTaiGio * 0.75) THEN N'Cao điểm - Tăng cường trực cổng'
               ELSE N'Thông thoáng'
           END AS DanhGiaTaiCong
    FROM NhatKyVaoRa nk
    WHERE CAST(nk.ThoiGianQuaCong AS DATE) = @NgayChon
    GROUP BY DATEPART(HOUR, nk.ThoiGianQuaCong)
    ORDER BY KhungGio ASC;

    -- Bảng kết quả 2: Giám sát mật độ Xe điện lưu trú hiện tại & Cảnh báo an toàn PCCC theo từng Khu vực
    SELECT kv.MaKhuVuc,
           kv.TenKhuVuc,
           kv.SucChuaQuyDoi,
           kv.SoChoDangChiem,
           CAST(100.0 * kv.SoChoDangChiem / kv.SucChuaQuyDoi AS DECIMAL(5,2)) AS TyLeLapDayPhanTram,
           kv.SoXeDienDangDo,
           kv.GioiHanXeDienPCCC,
           CAST(100.0 * kv.SoXeDienDangDo / NULLIF(kv.GioiHanXeDienPCCC, 0) AS DECIMAL(5,2)) AS TyLeChiemNguongPCCC,
           CASE
               WHEN kv.SoXeDienDangDo >= kv.GioiHanXeDienPCCC AND kv.GioiHanXeDienPCCC > 0
                   THEN N'NGUY CƠ CAO: Chạm/Vượt trần xe điện PCCC - Điều phối sang khu cách ly!'
               WHEN kv.SoXeDienDangDo >= (kv.GioiHanXeDienPCCC * 0.8) AND kv.GioiHanXeDienPCCC > 0
                   THEN N'CẢNH BÁO SỚM: Đạt trên 80% định mức xe điện PCCC'
               ELSE N'An toàn PCCC'
           END AS TrangThaiAnToanPCCC
    FROM KhuVucBaiXe kv
    ORDER BY TyLeChiemNguongPCCC DESC;
END;
GO

-- Thủ tục nghiệp vụ 5: Thống kê độ chính xác OCR Gốc vs. Hậu xử lý FSM (TT58 & TT24) theo Điều kiện ảnh (CLO3 & CLO4)
CREATE OR ALTER PROC sp_ThongKeSaiSoOCRTheoDieuKienAnh
AS
BEGIN
    SET NOCOUNT ON;

    SELECT nk.DieuKienAnh,
           CASE nk.DieuKienAnh
               WHEN 1 THEN N'1. Ban ngày rõ nét'
               WHEN 2 THEN N'2. Ban đêm / Thiếu sáng (Gamma + CLAHE)'
               WHEN 3 THEN N'3. Ngược sáng / Lóa đèn pha'
               WHEN 4 THEN N'4. Góc nghiêng lớn / Biển 2 dòng (Deskew)'
               WHEN 5 THEN N'5. Dính bùn / Mờ xước nặng'
           END AS MoTaDieuKienAnh,
           COUNT(*) AS TongSoMau,
           -- Tỷ lệ OCR thô ban đầu khớp luôn với biển chính thức (trước hậu xử lý FSM)
           CAST(100.0 * SUM(CASE WHEN dbo.fn_ChuanHoaChuoiBienSo(nk.BienSoOCRGoc) = dbo.fn_ChuanHoaChuoiBienSo(nk.BienSoChinhThuc) THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS TyLeChinhXacOCRGoc,
           -- Tỷ lệ sau Hậu xử lý FSM (TT58 & TT24) khớp với biển chính thức (chứng minh giá trị thuật toán tự cài)
           CAST(100.0 * SUM(CASE WHEN dbo.fn_ChuanHoaChuoiBienSo(nk.BienSoHauXuLy) = dbo.fn_ChuanHoaChuoiBienSo(nk.BienSoChinhThuc) THEN 1 ELSE 0 END)
                / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS TyLeChinhXacSauHauXuLy,
           -- Tỷ lệ ca buộc phải dùng tính năng bảo vệ sửa tay
           SUM(CASE WHEN nk.DaSuaTay = 1 THEN 1 ELSE 0 END) AS SoCaPhaiSuaTay,
           AVG(nk.DoTinCayOCR) AS DoTinCayTrungBinh,
           AVG(CAST(nk.DoTreXuLyMs AS INT)) AS DoTreTrungBinhMs
    FROM NhatKyVaoRa nk
    GROUP BY nk.DieuKienAnh
    ORDER BY nk.DieuKienAnh ASC;
END;
GO

-- Thủ tục nghiệp vụ 6: Phát hiện xe lưu trú quá hạn (Overstay) & Tổng hợp sự kiện ra/vào bất thường
CREATE OR ALTER PROC sp_PhatHienXeRaVaoBatThuong
    @SoGioQuaHan INT = 24
AS
BEGIN
    SET NOCOUNT ON;

    -- Danh sách 1: Các xe đang nằm trong bãi vượt quá số giờ quy định (nghi bỏ quên xe hoặc trốn lượt ra)
    SELECT nk.MaNhatKy,
           nk.BienSoChinhThuc,
           nk.ThoiGianQuaCong AS ThoiDiemVao,
           DATEDIFF(HOUR, nk.ThoiGianQuaCong, SYSDATETIME()) AS SoGioDaLuuTru,
           CASE nk.LoaiNhienLieu WHEN 2 THEN N'Xe điện (Lưu ý PCCC qua đêm)' ELSE N'Xe xăng' END AS PhanLoaiPCCC,
           kv.TenKhuVuc,
           ISNULL(pt.HoTenNguoiDangKy, N'Khách vãng lai') AS ChuXe,
           ISNULL(pt.DienThoaiLienHe, N'Chưa có SĐT') AS DienThoaiLienHe,
           nk.DuongDanAnhToanCanh
    FROM NhatKyVaoRa nk
    INNER JOIN CongKiemSoat c ON nk.MaCong = c.MaCong
    INNER JOIN KhuVucBaiXe kv ON c.MaKhuVuc = kv.MaKhuVuc
    LEFT JOIN PhuongTienDangKy pt ON nk.MaPTDangKy = pt.MaPT
    WHERE nk.HuongVaoRa = 1
      AND nk.TrangThaiLuot = 1
      AND DATEDIFF(HOUR, nk.ThoiGianQuaCong, SYSDATETIME()) >= @SoGioQuaHan
    ORDER BY SoGioDaLuuTru DESC;

    -- Danh sách 2: Các lượt vi phạm Danh sách đen, Anti-Passback hoặc nghi tráo biển số giả
    SELECT nk.MaNhatKy,
           nk.ThoiGianQuaCong,
           nk.BienSoChinhThuc,
           CASE nk.CoCanhBao
               WHEN 1 THEN N'Trùng Danh sách đen'
               WHEN 2 THEN N'Vi phạm Anti-Passback (Vào kép / Ra không có Vào)'
               WHEN 3 THEN N'Lệch màu sơn/loại xe (Nghi gắn biển giả)'
               WHEN 4 THEN N'Lưu trú quá hạn'
           END AS LoaiBatThuong,
           c.TenCong,
           nv.HoTen AS NhanVienTrucCa,
           nk.DuongDanAnhToanCanh,
           nk.DuongDanAnhBienSo
    FROM NhatKyVaoRa nk
    INNER JOIN CongKiemSoat c ON nk.MaCong = c.MaCong
    INNER JOIN NhanVien nv ON nk.MaNVTruc = nv.MaNV
    WHERE nk.CoCanhBao > 0
    ORDER BY nk.ThoiGianQuaCong DESC;
END;
GO

/* ==========================================================================================
   PHẦN 6: THIẾT LẬP PHÂN QUYỀN BẢO MẬT CSDL (ROLE / USER / GRANT / DENY - CHUẨN INS339)
   ========================================================================================== */

-- Tạo 2 nhóm quyền (Database Roles) tách biệt rõ Quản trị viên và Nhân viên trực cổng
IF DATABASE_PRINCIPAL_ID(N'Role_QuanTriVien') IS NULL
    CREATE ROLE Role_QuanTriVien;
IF DATABASE_PRINCIPAL_ID(N'Role_NhanVienTrucCong') IS NULL
    CREATE ROLE Role_NhanVienTrucCong;
GO

-- Tạo Database Users mẫu (dùng WITHOUT LOGIN để script chạy độc lập trên mọi máy chủ SQL Server;
-- khi triển khai thực tế có thể ánh xạ với Server Login: CREATE LOGIN ... WITH PASSWORD = '...')
IF DATABASE_PRINCIPAL_ID(N'usr_quantri_minhtri') IS NULL
    CREATE USER usr_quantri_minhtri WITHOUT LOGIN;
IF DATABASE_PRINCIPAL_ID(N'usr_baove_ca1') IS NULL
    CREATE USER usr_baove_ca1 WITHOUT LOGIN;
IF DATABASE_PRINCIPAL_ID(N'usr_baove_ca2') IS NULL
    CREATE USER usr_baove_ca2 WITHOUT LOGIN;
GO

ALTER ROLE Role_QuanTriVien ADD MEMBER usr_quantri_minhtri;
ALTER ROLE Role_NhanVienTrucCong ADD MEMBER usr_baove_ca1;
ALTER ROLE Role_NhanVienTrucCong ADD MEMBER usr_baove_ca2;
GO

-- 1. Cấp toàn quyền thao tác dữ liệu & thực thi thủ tục cho Quản trị viên
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::dbo TO Role_QuanTriVien;
GO

-- 2. Cấp quyền tối thiểu (Least Privilege) cho Nhân viên bảo vệ trực cổng
GRANT SELECT ON dbo.LoaiPhuongTien TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.KhuVucBaiXe TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.CongKiemSoat TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.PhuongTienDangKy TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.DanhSachDen TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.NhatKyVaoRa TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.LichSuSuaBienSo TO Role_NhanVienTrucCong;

-- Chỉ cho phép Nhân viên trực cổng ghi dữ liệu thông qua các Stored Procedures nghiệp vụ có kiểm soát
GRANT EXECUTE ON dbo.sp_GhiNhanVaDoiSanhVaoRa TO Role_NhanVienTrucCong;
GRANT EXECUTE ON dbo.sp_SuaBienSoThuCong TO Role_NhanVienTrucCong;
GRANT EXECUTE ON dbo.sp_TraCuuNhatKyDaNang TO Role_NhanVienTrucCong;
GRANT EXECUTE ON dbo.sp_ThongKeKhungGioQuaTaiVaPCCC TO Role_NhanVienTrucCong;
GRANT EXECUTE ON dbo.NhatKyVaoRa_DS TO Role_NhanVienTrucCong;
GRANT EXECUTE ON dbo.NhatKyVaoRa_CT TO Role_NhanVienTrucCong;
GRANT SELECT ON dbo.fn_DanhSachXeDangTrongBai TO Role_NhanVienTrucCong;

-- Cấm tuyệt đối (DENY) Nhân viên trực cổng xóa nhật ký vào/ra, xóa vết Audit Log sửa tay hoặc tự sửa Danh sách đen / Nhân sự
DENY DELETE ON dbo.NhatKyVaoRa TO Role_NhanVienTrucCong;
DENY UPDATE, DELETE ON dbo.LichSuSuaBienSo TO Role_NhanVienTrucCong;
DENY INSERT, UPDATE, DELETE ON dbo.DanhSachDen TO Role_NhanVienTrucCong;
DENY SELECT, INSERT, UPDATE, DELETE ON dbo.NhanVien TO Role_NhanVienTrucCong;
DENY INSERT, UPDATE, DELETE ON dbo.KhuVucBaiXe TO Role_NhanVienTrucCong;
DENY INSERT, UPDATE, DELETE ON dbo.CongKiemSoat TO Role_NhanVienTrucCong;
GO

/* ==========================================================================================
   PHẦN 7: KHỞI TẠO DỮ LIỆU MẪU THỰC TẾ TẠI KHÁNH HÒA (BIỂN SỐ 79-... CHUẨN TT58 & TT24/2023)
   Bối cảnh triển khai: Hệ thống cổng kiểm soát phương tiện Trường Đại học Nha Trang (NTU)
   ========================================================================================== */

-- 7.1. Bảng LoaiPhuongTien
INSERT INTO LoaiPhuongTien (MaLoaiPT, TenLoaiPT, SoDongBienMacDinh, HeSoChiemCho, MoTa) VALUES
('LP01', N'Xe mô tô - Xe máy phổ thông', 2, 1, N'Biển số 2 dòng gắn phía sau, chiếm 1 đơn vị chỗ tiêu chuẩn'),
('LP02', N'Xe gắn máy dưới 50cc / Xe máy điện nhỏ', 2, 1, N'Biển 2 dòng seri MĐ/AA hoặc xe học sinh - sinh viên'),
('LP03', N'Xe ô tô con từ 4 đến 9 chỗ', 1, 4, N'Biển 1 dòng hoặc 2 dòng nền trắng, quy đổi 4 đơn vị chỗ'),
('LP04', N'Xe ô tô khách / Xe đưa đón đoàn', 1, 6, N'Xe từ 16 chỗ trở lên vào liên hệ công tác, quy đổi 6 chỗ'),
('LP05', N'Xe tải nhẹ / Xe dịch vụ hậu cần', 2, 5, N'Xe giao nhận thiết bị, vật tư nhà trường');
GO

-- 7.2. Bảng KhuVucBaiXe
INSERT INTO KhuVucBaiXe (MaKhuVuc, TenKhuVuc, SucChuaQuyDoi, GioiHanXeDienPCCC, SoChoDangChiem, SoXeDienDangDo, TrangThaiKhuVuc) VALUES
('KV01', N'Bãi xe Sinh viên Khu A (Cổng Nguyễn Đình Chiểu)', 600, 150, 0, 0, 1),
('KV02', N'Bãi xe Giảng viên & Viên chức Khu Hiệu bộ', 200, 60, 0, 0, 1),
('KV03', N'Bãi đỗ Ô tô & Khách liên hệ công tác', 120, 30, 0, 0, 1),
('KV04', N'Bãi xe Sinh viên Khu Giảng đường G6 - G8 (Tôn Thất Tùng)', 500, 140, 0, 0, 1);
GO

-- 7.3. Bảng CongKiemSoat
INSERT INTO CongKiemSoat (MaCong, TenCong, HuongLan, DiaChiLuonCamera, TrangThaiHoatDong, MaKhuVuc) VALUES
('CONG01', N'Làn VÀO 1 - Cổng chính 02 Nguyễn Đình Chiểu', 1, 'rtsp://192.168.10.101:554/Streaming/Channels/101', 1, 'KV01'),
('CONG02', N'Làn RA 1 - Cổng chính 02 Nguyễn Đình Chiểu', 2, 'rtsp://192.168.10.102:554/Streaming/Channels/101', 1, 'KV01'),
('CONG03', N'Làn Hỗn hợp Ô tô & Giảng viên - Cổng chính', 3, 'rtsp://192.168.10.103:554/Streaming/Channels/101', 1, 'KV02'),
('CONG04', N'Làn VÀO 2 - Cổng phụ Tôn Thất Tùng', 1, 'rtsp://192.168.10.104:554/Streaming/Channels/101', 1, 'KV04'),
('CONG05', N'Làn RA 2 - Cổng phụ Tôn Thất Tùng', 2, 'rtsp://192.168.10.105:554/Streaming/Channels/101', 1, 'KV04');
GO

-- 7.4. Bảng NhanVien (Dòng đầu tiên là thông tin sinh viên thực hiện đúng chuẩn bài thực hành SOT355)
INSERT INTO NhanVien (MaNV, HoTen, DienThoai, Email, TenDangNhap, MatKhauBam, VaiTro, TrangThaiLamViec) VALUES
('NV01', N'Nguyễn Minh Trí', '0333584206', 'tri.nm.66cntt@ntu.edu.vn', 'minhtri_admin', '8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92', 1, 1),
('NV02', N'Trần Quốc Bảo', '0905123451', 'bao.tq@ntu.edu.vn', 'baove_ca1', 'ef797c8118f02dfb649607dd5d3f8c7623048c9c063d532cc95c5ed7a898a64f', 2, 1),
('NV03', N'Lê Hoàng Nam', '0905123452', 'nam.lh@ntu.edu.vn', 'baove_ca2', 'ef797c8118f02dfb649607dd5d3f8c7623048c9c063d532cc95c5ed7a898a64f', 2, 1),
('NV04', N'Phạm Minh Quân', '0905123453', 'quan.pm@ntu.edu.vn', 'an_ninh_pccc', '15e2b0d3c33891ebb0f1ef609ec419420c20e320ce94c65fbc8c3312448eb225', 3, 1),
('NV05', N'Võ Thành Trung', '0905123454', 'trung.vt@ntu.edu.vn', 'baove_ca3', 'ef797c8118f02dfb649607dd5d3f8c7623048c9c063d532cc95c5ed7a898a64f', 2, 1);
GO

-- 7.5. Bảng DanhSachDen (Xe vi phạm an ninh / xe báo mất cắp tại Khánh Hòa)
INSERT INTO DanhSachDen (BienSoCanhBao, MucDoCanhBao, LyDoDuaVao, NgayCapNhat, DangKichHoat, MaNVTao) VALUES
('79-N1 999.88', 3, N'Xe mô tô được Công an P. Vĩnh Thọ thông báo mất cắp ngày 01/12/2026', '2026-12-01 08:30:00', 1, 'NV01'),
('79-AB 135.79', 2, N'Phương tiện từng cố tình dùng biển giả tráo xe tại bãi Khu A', '2026-11-25 14:15:00', 1, 'NV04'),
('79A-404.04',   1, N'Ô tô đỗ chắn lối xe chữa cháy 3 lần, yêu cầu nhắc nhở ký cam kết', '2026-11-20 09:00:00', 1, 'NV04'),
('79-H1 222.33', 2, N'Vi phạm nội quy cổng năm học cũ - Đã xử lý xong và gỡ cảnh báo', '2026-09-10 10:00:00', 0, 'NV01');
GO

-- 7.6. Bảng PhuongTienDangKy (Kết hợp biển 5 số cũ TT58: 79-N1/N2/Z1/V1 và biển định danh mới TT24/2023: 79-AA/AB/AC, cả Xe xăng & Xe điện)
INSERT INTO PhuongTienDangKy (
    BienSoDangKy, DinhDangBien, HoTenNguoiDangKy, MaSoDinhDanh, DienThoaiLienHe,
    MauSacDangKy, NhanHieuXe, LoaiNhienLieu, NgayHieuLuc, NgayHetHan, TrangThaiDangKy, MaLoaiPT
) VALUES
('79-N2 661.34', 1, N'Nguyễn Minh Trí',     '66134107', '0333584206', N'Đen',   N'Honda AirBlade 125', 1, '2026-09-01', '2027-08-31', 1, 'LP01'),
('79-AA 128.45', 2, N'Trần Thị Mỹ Linh',    '66131024', '0914223344', N'Trắng', N'VinFast Feliz S',    2, '2026-09-01', '2027-08-31', 1, 'LP01'),
('79-AB 056.78', 2, N'Lê Quốc Khánh',       '65130811', '0987654321', N'Xanh',  N'VinFast Evo200',     2, '2026-09-01', '2027-08-31', 1, 'LP02'),
('79-N1 234.56', 1, N'Phạm Văn Hùng',       'GV0102',   '0905888999', N'Đỏ',    N'Honda Vision',       1, '2026-09-01', '2027-08-31', 1, 'LP01'),
('79-Z1 045.67', 1, N'Đặng Thu Thảo',       '66132509', '0935112233', N'Xám',   N'Yamaha Grande',      1, '2026-09-01', '2027-08-31', 1, 'LP01'),
('79-AC 209.11', 2, N'Ngô Gia Huy',         '66133901', '0977334455', N'Đen',   N'Yadea Ocean',        2, '2026-09-01', '2027-08-31', 1, 'LP02'),
('79A-512.39',   2, N'TS. Nguyễn Hoàng An', 'GV0018',   '0903555666', N'Trắng', N'VinFast VF 5 Plus',  2, '2026-09-01', '2027-08-31', 1, 'LP03'),
('79A-368.79',   1, N'PGS. Trần Minh Đức',  'GV0005',   '0903777888', N'Đen',   N'Toyota Corolla Altis',1,'2026-09-01', '2027-08-31', 1, 'LP03');
GO

-- 7.7. Bảng NhatKyVaoRa (Mô phỏng đầy đủ các kịch bản thực tế: Ban ngày, Ban đêm FSM sửa lỗi, Giao thoa TT58/TT24, Xe điện PCCC, Bùn mờ sửa tay, Danh sách đen, Anti-Passback)
-- Lượt 1 (VÀO - Ban ngày rõ nét, chuẩn TT58, Xe xăng) & Lượt 2 (RA đối ứng hoàn tất)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 06:50:12', '79N266134', '79-N2 661.34', '79-N2 661.34', 98.40, 1, 38, 1, N'Đen',
 '/captures/2026/12/07/in_0001_full.jpg', '/captures/2026/12/07/in_0001_plate.jpg', 1, 0, 0,
 NULL, 'CONG01', 'LP01', 'NV02', 1);

-- Cập nhật đóng lượt 1 và chèn lượt 2 (RA hợp lệ lúc trưa)
UPDATE NhatKyVaoRa SET TrangThaiLuot = 2 WHERE MaNhatKy = 1;
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(2, '2026-12-07 11:35:40', '79N266134', '79-N2 661.34', '79-N2 661.34', 97.80, 1, 36, 1, N'Đen',
 '/captures/2026/12/07/out_0002_full.jpg', '/captures/2026/12/07/out_0002_plate.jpg', 2, 0, 0,
 1, 'CONG02', 'LP01', 'NV02', 1);

-- Lượt 3 (VÀO - Biển định danh mới TT24 '79-AA 128.45', Xe điện EV, OCR nhầm '12B4S' được FSM hậu xử lý tự sửa thành '128.45'!)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 07:02:18', '79AA12B4S', '79-AA 128.45', '79-AA 128.45', 89.50, 3, 49, 2, N'Trắng',
 '/captures/2026/12/07/in_0003_full.jpg', '/captures/2026/12/07/in_0003_plate.jpg', 1, 0, 0,
 NULL, 'CONG01', 'LP01', 'NV02', 2);

-- Lượt 4 (VÀO - Giao thoa TT58 vs TT24 ở ô thứ 4: Xe điện '79-AB 056.78', góc nghiêng lớn 18 độ, Deskew + FSM cứu thành công)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 07:05:44', '79A8O5678', '79-AB 056.78', '79-AB 056.78', 86.20, 4, 55, 2, N'Xanh',
 '/captures/2026/12/07/in_0004_full.jpg', '/captures/2026/12/07/in_0004_plate.jpg', 1, 0, 0,
 NULL, 'CONG04', 'LP02', 'NV03', 3);

-- Lượt 5 (VÀO - Ô tô điện VinFast VF 5 của giảng viên '79A-512.39')
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 07:15:09', '79A51239', '79A-512.39', '79A-512.39', 99.10, 1, 34, 2, N'Trắng',
 '/captures/2026/12/07/in_0005_full.jpg', '/captures/2026/12/07/in_0005_plate.jpg', 1, 0, 0,
 NULL, 'CONG03', 'LP03', 'NV02', 7);

-- Lượt 6 (VÀO - Ca biển dính bùn nặng sau mưa '79-Z1 045.67', OCR chỉ đọc ra '79Z104500', bảo vệ sửa tay trong 2 giây)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 07:22:31', '79Z1O45OO', '79-Z1 045.00', '79-Z1 045.00', 61.50, 5, 58, 1, N'Xám',
 '/captures/2026/12/07/in_0006_full.jpg', '/captures/2026/12/07/in_0006_plate.jpg', 1, 0, 0,
 NULL, 'CONG01', 'LP01', 'NV02', 5);

-- Lượt 7 (VÀO - Phát hiện tức thì xe nằm trong Danh sách đen báo mất cắp '79-N1 999.88' -> CoCanhBao = 1)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 08:10:05', '79N1999B8', '79-N1 999.88', '79-N1 999.88', 92.30, 1, 41, 1, N'Đen',
 '/captures/2026/12/07/alert_0007_full.jpg', '/captures/2026/12/07/alert_0007_plate.jpg', 3, 1, 0,
 NULL, 'CONG01', 'LP01', 'NV02', NULL);

-- Lượt 8 (VÀO ban đêm hôm trước chưa ra - Lưu trú quá hạn > 36 giờ để kiểm thử cảnh báo Overstay)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, DATEADD(HOUR, -38, SYSDATETIME()), 'Z9AC2O911', '79-AC 209.11', '79-AC 209.11', 84.00, 2, 52, 2, N'Đen',
 '/captures/2026/12/05/night_0008_full.jpg', '/captures/2026/12/05/night_0008_plate.jpg', 1, 4, 0,
 NULL, 'CONG04', 'LP02', 'NV05', 6);

-- Lượt 9 & 10 (VÀO & RA thông suốt bằng thủ tục nghiệp vụ sp_GhiNhanVaDoiSanhVaoRa cho xe giảng viên '79-N1 234.56')
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 07:25:10', '79N1234S6', '79-N1 234.56', '79-N1 234.56', 91.20, 2, 46, 1, N'Đỏ',
 '/captures/2026/12/07/in_0009_full.jpg', '/captures/2026/12/07/in_0009_plate.jpg', 2, 0, 0,
 NULL, 'CONG03', 'LP01', 'NV02', 4),
(2, '2026-12-07 11:40:22', '79N123456', '79-N1 234.56', '79-N1 234.56', 98.00, 1, 35, 1, N'Đỏ',
 '/captures/2026/12/07/out_0010_full.jpg', '/captures/2026/12/07/out_0010_plate.jpg', 2, 0, 0,
 9, 'CONG03', 'LP01', 'NV02', 4);

-- Lượt 11 (RA bất thường không có lượt VÀO - Kiểm thử phát hiện Anti-Passback Ghost Exit -> CoCanhBao = 2)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(2, '2026-12-07 11:45:03', '79V131289', '79-V1 312.89', '79-V1 312.89', 95.40, 1, 39, 1, N'Trắng',
 '/captures/2026/12/07/alert_0011_full.jpg', '/captures/2026/12/07/alert_0011_plate.jpg', 3, 2, 0,
 NULL, 'CONG02', 'LP01', 'NV02', NULL);

-- Lượt 12 (VÀO - Nghi vấn tráo biển số giả: Biển '79A-368.79' của Ô tô đen nhưng gắn lên xe màu Bạc -> CoCanhBao = 3)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 13:15:50', '79A36879', '79A-368.79', '79A-368.79', 96.80, 1, 37, 1, N'Bạc',
 '/captures/2026/12/07/alert_0012_full.jpg', '/captures/2026/12/07/alert_0012_plate.jpg', 3, 3, 0,
 NULL, 'CONG03', 'LP03', 'NV03', 8);

-- Lượt 13 (VÀO - Xe máy điện mới mua chưa kịp bấm biển số, bảo vệ cấp mã tạm qua chức năng sửa tay)
INSERT INTO NhatKyVaoRa (
    HuongVaoRa, ThoiGianQuaCong, BienSoOCRGoc, BienSoHauXuLy, BienSoChinhThuc,
    DoTinCayOCR, DieuKienAnh, DoTreXuLyMs, LoaiNhienLieu, MauXeNhanDien,
    DuongDanAnhToanCanh, DuongDanAnhBienSo, TrangThaiLuot, CoCanhBao, DaSuaTay,
    MaLuotVaoLienKet, MaCong, MaLoaiPT, MaNVTruc, MaPTDangKy
) VALUES
(1, '2026-12-07 13:20:15', NULL, 'NOPLATE-TEMP', 'NOPLATE-TEMP', 0.00, 5, 31, 2, N'Xanh ngọc',
 '/captures/2026/12/07/in_0013_full.jpg', NULL, 1, 0, 0,
 NULL, 'CONG04', 'LP02', 'NV03', NULL);
GO

-- 7.8. Bảng LichSuSuaBienSo (Kích hoạt tự động Trigger trg_DongBoSuaBienSoThuCong cập nhật BienSoChinhThuc & DaSuaTay = 1)
EXEC sp_SuaBienSoThuCong
    @MaNhatKy = 6,
    @BienSoMoi = '79-Z1 045.67',
    @LyDoSua = N'Vết bùn che khuất 2 chữ số cuối 67, bảo vệ đối chiếu mắt trực tiếp và chọn gợi ý',
    @ThoiGianThaoTacGiay = 2,
    @MaNVSua = 'NV02';

EXEC sp_SuaBienSoThuCong
    @MaNhatKy = 13,
    @BienSoMoi = 'NOPLATE-0712A',
    @LyDoSua = N'Xe máy điện mới mua có hóa đơn chưa gắn biển, cấp mã định danh tạm trong ca chiều',
    @ThoiGianThaoTacGiay = 3,
    @MaNVSua = 'NV03';
GO
