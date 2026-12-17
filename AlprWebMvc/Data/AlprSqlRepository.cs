using System.Data;
using AlprWebMvc.Models;
using AlprWebMvc.Data.Entities;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;

namespace AlprWebMvc.Data;

public class AlprSqlRepository
{
    private readonly string _connStr;
    private readonly AppDbContext _db;

    public AlprSqlRepository(IConfiguration config, AppDbContext db)
    {
        _db = db;
        _connStr = config.GetConnectionString("DefaultConnection")
                   ?? throw new InvalidOperationException("Thieu ConnectionStrings:DefaultConnection trong appsettings.json");
    }

    public async Task<List<GateOption>> GetGatesAsync() =>
        (await _db.CongKiemSoats.FromSqlRaw("EXEC dbo.CongKiemSoat_DS").AsNoTracking().ToListAsync())
        .Select(e => new GateOption
        {
            MaCong = e.MaCong,
            TenCong = e.TenCong,
            HuongLan = e.HuongLan,
            MaKhuVuc = e.MaKhuVuc
        }).ToList();

    public async Task<List<AreaOption>> GetAreasAsync() =>
        (await _db.KhuVucBaiXes.FromSqlRaw("EXEC dbo.KhuVucBaiXe_DS").AsNoTracking().ToListAsync())
        .Select(e => new AreaOption
        {
            MaKhuVuc = e.MaKhuVuc,
            TenKhuVuc = e.TenKhuVuc,
            SucChuaQuyDoi = e.SucChuaQuyDoi,
            GioiHanXeDienPCCC = e.GioiHanXeDienPCCC,
            SoChoDangChiem = e.SoChoDangChiem,
            SoXeDienDangDo = e.SoXeDienDangDo,
            TrangThaiKhuVuc = e.TrangThaiKhuVuc
        }).ToList();

    public async Task<List<string>> GetActiveParkingPlatesAsync()
    {
        var list = new List<string>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("SELECT BienSoChinhThuc FROM dbo.fn_DanhSachXeDangTrongBai(NULL)", conn);
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(rd.GetString(0));
        }
        return list;
    }

    public async Task<byte?> GetActiveRegisteredFuelTypeAsync(string? bienSoChinhThuc)
    {
        if (string.IsNullOrWhiteSpace(bienSoChinhThuc))
        {
            return null;
        }
        var target = bienSoChinhThuc.Trim();
        var today = DateTime.Today;
        var rows = await _db.PhuongTienDangKys
            .FromSqlRaw("EXEC dbo.PhuongTienDangKy_DS")
            .AsNoTracking()
            .ToListAsync();
        var hit = rows.FirstOrDefault(r =>
            string.Equals(r.BienSoDangKy?.Trim(), target, StringComparison.OrdinalIgnoreCase)
            && r.TrangThaiDangKy == 1
            && (!r.NgayHetHan.HasValue || r.NgayHetHan.Value.Date >= today));
        return hit?.LoaiNhienLieu;
    }

    public async Task<GateEventResult> RecordAndMatchGateEventAsync(
        string maCong,
        byte huongVaoRa,
        string? bienSoOcrGoc,
        string? bienSoHauXuLy,
        string bienSoChinhThuc,
        decimal doTinCayOcr,
        byte dieuKienAnh,
        short doTreXuLyMs,
        string maLoaiPt,
        byte loaiNhienLieu,
        string? mauXeNhanDien,
        string duongDanAnhToanCanh,
        string? duongDanAnhBienSo,
        string maNvTruc)
    {
        static string? Trim15(string? s) =>
            string.IsNullOrWhiteSpace(s) ? null : (s.Trim().Length > 15 ? s.Trim()[..15] : s.Trim());

        var plateOfficial = Trim15(bienSoChinhThuc) ?? "NOPLATE-CHECK";
        var confClamped = Math.Clamp(Math.Round(doTinCayOcr, 2), 0m, 100m);
        var condClamped = (byte)Math.Clamp((int)dieuKienAnh, 1, 5);
        var fuelClamped = (byte)Math.Clamp((int)loaiNhienLieu, 0, 3);
        var latClamped = (short)Math.Clamp((int)doTreXuLyMs, 0, short.MaxValue);

        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("sp_GhiNhanVaDoiSanhVaoRa", conn)
        {
            CommandType = CommandType.StoredProcedure
        };

        cmd.Parameters.AddWithValue("@MaCong", maCong);
        cmd.Parameters.AddWithValue("@HuongVaoRa", huongVaoRa);
        cmd.Parameters.AddWithValue("@BienSoOCRGoc", (object?)Trim15(bienSoOcrGoc) ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@BienSoHauXuLy", (object?)Trim15(bienSoHauXuLy) ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@BienSoChinhThuc", plateOfficial);
        cmd.Parameters.AddWithValue("@DoTinCayOCR", confClamped);
        cmd.Parameters.AddWithValue("@DieuKienAnh", condClamped);
        cmd.Parameters.AddWithValue("@DoTreXuLyMs", latClamped);
        cmd.Parameters.AddWithValue("@MaLoaiPT", string.IsNullOrWhiteSpace(maLoaiPt) ? "LP01" : maLoaiPt);
        cmd.Parameters.AddWithValue("@LoaiNhienLieu", fuelClamped);
        cmd.Parameters.AddWithValue("@MauXeNhanDien", (object?)mauXeNhanDien ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@DuongDanAnhToanCanh", duongDanAnhToanCanh);
        cmd.Parameters.AddWithValue("@DuongDanAnhBienSo", (object?)duongDanAnhBienSo ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@MaNVTruc", string.IsNullOrWhiteSpace(maNvTruc) ? "NV02" : maNvTruc);

        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        if (!await rd.ReadAsync())
        {
            throw new InvalidOperationException("sp_GhiNhanVaDoiSanhVaoRa khong tra ve ket qua.");
        }

        return new GateEventResult
        {
            MaNhatKyMoi = rd.GetInt64(rd.GetOrdinal("MaNhatKyMoi")),
            BienSoChinhThuc = rd.GetString(rd.GetOrdinal("BienSoChinhThuc")),
            HuongVaoRa = rd.GetByte(rd.GetOrdinal("HuongVaoRa")),
            TrangThaiLuot = rd.GetByte(rd.GetOrdinal("TrangThaiLuot")),
            CoCanhBao = rd.GetByte(rd.GetOrdinal("CoCanhBao")),
            ThongDiepKetQua = rd.GetString(rd.GetOrdinal("ThongDiepKetQua")),
            MaLuotVaoDoiUng = rd.IsDBNull(rd.GetOrdinal("MaLuotVaoDoiUng")) ? null : rd.GetInt64(rd.GetOrdinal("MaLuotVaoDoiUng")),
            ThoiGianLucVao = rd.IsDBNull(rd.GetOrdinal("ThoiGianLucVao")) ? null : rd.GetDateTime(rd.GetOrdinal("ThoiGianLucVao")),
            AnhToanCanhLucVao = rd.IsDBNull(rd.GetOrdinal("AnhToanCanhLucVao")) ? null : rd.GetString(rd.GetOrdinal("AnhToanCanhLucVao")),
            AnhBienSoLucVao = rd.IsDBNull(rd.GetOrdinal("AnhBienSoLucVao")) ? null : rd.GetString(rd.GetOrdinal("AnhBienSoLucVao"))
        };
    }

    public async Task ManualEditPlateAsync(long maNhatKy, string bienSoMoi, string lyDoSua, byte? thaoTacGiay, string maNvSua)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("sp_SuaBienSoThuCong", conn)
        {
            CommandType = CommandType.StoredProcedure
        };
        cmd.Parameters.AddWithValue("@MaNhatKy", maNhatKy);
        cmd.Parameters.AddWithValue("@BienSoMoi", bienSoMoi.Trim().ToUpperInvariant());
        cmd.Parameters.AddWithValue("@LyDoSua", string.IsNullOrWhiteSpace(lyDoSua) ? "Hieu chinh thu cong tai cong" : lyDoSua.Trim());
        cmd.Parameters.AddWithValue("@ThoiGianThaoTacGiay", (object?)thaoTacGiay ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@MaNVSua", string.IsNullOrWhiteSpace(maNvSua) ? "NV02" : maNvSua);

        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    public async Task<List<LogRowViewModel>> SearchLogsAsync(
        string? tuKhoaBienSo = null,
        byte? huongVaoRa = null,
        byte? loaiNhienLieu = null,
        byte? coCanhBao = null,
        string? maKhuVuc = null,
        bool batTimMoLevenshtein = false,
        byte nguongKhoangCach = 2,
        DateTime? tuThoiGian = null,
        DateTime? denThoiGian = null)
    {
        var list = new List<LogRowViewModel>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand { Connection = conn };

        DateTime? denEffective = denThoiGian.HasValue && denThoiGian.Value.Second == 0
            ? denThoiGian.Value.AddSeconds(59)
            : denThoiGian;

        var useFuzzy = batTimMoLevenshtein && !string.IsNullOrWhiteSpace(tuKhoaBienSo);
        if (!useFuzzy)
        {
            cmd.CommandText = "sp_TraCuuNhatKyDaNang";
            cmd.CommandType = CommandType.StoredProcedure;
            cmd.Parameters.AddWithValue("@TuKhoaBienSo", string.IsNullOrWhiteSpace(tuKhoaBienSo) ? DBNull.Value : tuKhoaBienSo.Trim());
            cmd.Parameters.Add("@TuNgay", SqlDbType.DateTime2).Value = (object?)tuThoiGian ?? DBNull.Value;
            cmd.Parameters.Add("@DenNgay", SqlDbType.DateTime2).Value = (object?)denEffective ?? DBNull.Value;
            cmd.Parameters.AddWithValue("@HuongVaoRa", (object?)huongVaoRa ?? DBNull.Value);
            cmd.Parameters.AddWithValue("@LoaiNhienLieu", (object?)loaiNhienLieu ?? DBNull.Value);
            cmd.Parameters.AddWithValue("@CoCanhBao", (object?)coCanhBao ?? DBNull.Value);
            cmd.Parameters.AddWithValue("@MaKhuVuc", string.IsNullOrWhiteSpace(maKhuVuc) ? DBNull.Value : maKhuVuc.Trim());
        }
        else
        {
            cmd.CommandType = CommandType.Text;
            cmd.CommandText = @"
SELECT
    nk.MaNhatKy,
    nk.ThoiGianQuaCong,
    CASE nk.HuongVaoRa WHEN 1 THEN N'Lượt VÀO' WHEN 2 THEN N'Lượt RA' ELSE N'Khác' END AS TenHuong,
    nk.BienSoOCRGoc,
    nk.BienSoHauXuLy,
    nk.BienSoChinhThuc,
    nk.DoTinCayOCR,
    nk.DoTreXuLyMs,
    ISNULL(lp.TenLoaiPT, N'Chưa rõ') AS TenLoaiPT,
    CASE nk.LoaiNhienLieu WHEN 1 THEN N'Xe xăng' WHEN 2 THEN N'Xe điện' ELSE N'Khác' END AS NhienLieu,
    nk.MauXeNhanDien,
    c.TenCong,
    kv.TenKhuVuc,
    ISNULL(nv.HoTen, N'Hệ thống') AS NhanVienTruc,
    nk.DaSuaTay,
    nk.CoCanhBao,
    ISNULL(nk.DuongDanAnhToanCanh, N'') AS DuongDanAnhToanCanh,
    nk.DuongDanAnhBienSo,
    CAST(dbo.fn_TinhKhoangCachLevenshtein(nk.BienSoChinhThuc, @TuKhoaBienSo) AS INT) AS KhoangCachLevenshtein
FROM NhatKyVaoRa nk
INNER JOIN CongKiemSoat c ON nk.MaCong = c.MaCong
INNER JOIN KhuVucBaiXe kv ON c.MaKhuVuc = kv.MaKhuVuc
LEFT JOIN LoaiPhuongTien lp ON nk.MaLoaiPT = lp.MaLoaiPT
LEFT JOIN NhanVien nv ON nk.MaNVTruc = nv.MaNV
WHERE dbo.fn_TinhKhoangCachLevenshtein(nk.BienSoChinhThuc, @TuKhoaBienSo) <= @NguongKhoangCach
  AND (@TuNgay IS NULL OR nk.ThoiGianQuaCong >= @TuNgay)
  AND (@DenNgay IS NULL OR nk.ThoiGianQuaCong <= @DenNgay)
  AND (@HuongVaoRa IS NULL OR nk.HuongVaoRa = @HuongVaoRa)
  AND (@LoaiNhienLieu IS NULL OR nk.LoaiNhienLieu = @LoaiNhienLieu)
  AND (@CoCanhBao IS NULL OR nk.CoCanhBao = @CoCanhBao)
  AND (@MaKhuVuc IS NULL OR kv.MaKhuVuc = @MaKhuVuc)
ORDER BY KhoangCachLevenshtein ASC, nk.ThoiGianQuaCong DESC;";
            cmd.Parameters.AddWithValue("@TuKhoaBienSo", tuKhoaBienSo!.Trim().ToUpperInvariant());
            cmd.Parameters.AddWithValue("@NguongKhoangCach", (int)nguongKhoangCach);
            cmd.Parameters.Add("@TuNgay", SqlDbType.DateTime2).Value = (object?)tuThoiGian ?? DBNull.Value;
            cmd.Parameters.Add("@DenNgay", SqlDbType.DateTime2).Value = (object?)denEffective ?? DBNull.Value;
            cmd.Parameters.AddWithValue("@HuongVaoRa", (object?)huongVaoRa ?? DBNull.Value);
            cmd.Parameters.AddWithValue("@LoaiNhienLieu", (object?)loaiNhienLieu ?? DBNull.Value);
            cmd.Parameters.AddWithValue("@CoCanhBao", (object?)coCanhBao ?? DBNull.Value);
            cmd.Parameters.AddWithValue("@MaKhuVuc", string.IsNullOrWhiteSpace(maKhuVuc) ? DBNull.Value : maKhuVuc.Trim());
        }

        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(MapLogRow(rd, useFuzzy));
        }
        return list;
    }

    private static LogRowViewModel MapLogRow(SqlDataReader rd, bool includeLevenshtein) => new()
    {
        MaNhatKy = rd.GetInt64(rd.GetOrdinal("MaNhatKy")),
        ThoiGianQuaCong = rd.GetDateTime(rd.GetOrdinal("ThoiGianQuaCong")),
        TenHuong = rd.GetString(rd.GetOrdinal("TenHuong")),
        BienSoOCRGoc = rd.IsDBNull(rd.GetOrdinal("BienSoOCRGoc")) ? null : rd.GetString(rd.GetOrdinal("BienSoOCRGoc")),
        BienSoHauXuLy = rd.IsDBNull(rd.GetOrdinal("BienSoHauXuLy")) ? null : rd.GetString(rd.GetOrdinal("BienSoHauXuLy")),
        BienSoChinhThuc = rd.GetString(rd.GetOrdinal("BienSoChinhThuc")),
        DoTinCayOCR = rd.GetDecimal(rd.GetOrdinal("DoTinCayOCR")),
        DoTreXuLyMs = rd.GetInt16(rd.GetOrdinal("DoTreXuLyMs")),
        TenLoaiPT = rd.GetString(rd.GetOrdinal("TenLoaiPT")),
        NhienLieu = rd.GetString(rd.GetOrdinal("NhienLieu")),
        MauXeNhanDien = rd.IsDBNull(rd.GetOrdinal("MauXeNhanDien")) ? null : rd.GetString(rd.GetOrdinal("MauXeNhanDien")),
        TenCong = rd.GetString(rd.GetOrdinal("TenCong")),
        TenKhuVuc = rd.GetString(rd.GetOrdinal("TenKhuVuc")),
        NhanVienTruc = rd.GetString(rd.GetOrdinal("NhanVienTruc")),
        DaSuaTay = rd.GetBoolean(rd.GetOrdinal("DaSuaTay")),
        CoCanhBao = rd.GetByte(rd.GetOrdinal("CoCanhBao")),
        DuongDanAnhToanCanh = rd.GetString(rd.GetOrdinal("DuongDanAnhToanCanh")),
        DuongDanAnhBienSo = rd.IsDBNull(rd.GetOrdinal("DuongDanAnhBienSo")) ? null : rd.GetString(rd.GetOrdinal("DuongDanAnhBienSo")),
        KhoangCachLevenshtein = includeLevenshtein && !rd.IsDBNull(rd.GetOrdinal("KhoangCachLevenshtein"))
            ? rd.GetInt32(rd.GetOrdinal("KhoangCachLevenshtein"))
            : null
    };

    public async Task<List<AuditLogRow>> GetAuditLogsAsync() =>
        (await _db.LichSuSuaBienSos.FromSqlRaw("EXEC dbo.LichSuSuaBienSo_DS").AsNoTracking().ToListAsync())
        .Select(e => new AuditLogRow
        {
            MaLichSuSua = e.MaLichSuSua,
            MaNhatKy = e.MaNhatKy,
            BienSoTruocSua = e.BienSoTruocSua,
            BienSoSauSua = e.BienSoSauSua,
            LyDoSua = e.LyDoSua,
            ThoiGianSua = e.ThoiGianSua,
            ThoiGianThaoTacGiay = e.ThoiGianThaoTacGiay,
            MaNVSua = e.MaNVSua
        }).ToList();

    public async Task<ThongKePageViewModel> GetThongKeAsync()
    {
        var vm = new ThongKePageViewModel();
        await using var conn = new SqlConnection(_connStr);
        await conn.OpenAsync();

        // 1. CLO3 & CLO4 OCR accuracy before vs after FSM
        await using (var cmd1 = new SqlCommand("sp_ThongKeSaiSoOCRTheoDieuKienAnh", conn) { CommandType = CommandType.StoredProcedure })
        await using (var rd1 = await cmd1.ExecuteReaderAsync())
        {
            while (await rd1.ReadAsync())
            {
                var dk = rd1.GetByte(rd1.GetOrdinal("DieuKienAnh"));
                var moTa = dk == 2
                    ? "2. Ban đêm / Thiếu sáng (Gamma LUT 256)"
                    : rd1.GetString(rd1.GetOrdinal("MoTaDieuKienAnh"));
                vm.OcrStats.Add(new OcrConditionStatRow
                {
                    DieuKienAnh = dk,
                    MoTaDieuKienAnh = moTa,
                    TongSoMau = rd1.GetInt32(rd1.GetOrdinal("TongSoMau")),
                    TyLeChinhXacOCRGoc = rd1.IsDBNull(rd1.GetOrdinal("TyLeChinhXacOCRGoc")) ? 0 : rd1.GetDecimal(rd1.GetOrdinal("TyLeChinhXacOCRGoc")),
                    TyLeChinhXacSauHauXuLy = rd1.IsDBNull(rd1.GetOrdinal("TyLeChinhXacSauHauXuLy")) ? 0 : rd1.GetDecimal(rd1.GetOrdinal("TyLeChinhXacSauHauXuLy")),
                    SoCaPhaiSuaTay = rd1.GetInt32(rd1.GetOrdinal("SoCaPhaiSuaTay")),
                    DoTinCayTrungBinh = rd1.IsDBNull(rd1.GetOrdinal("DoTinCayTrungBinh")) ? 0 : rd1.GetDecimal(rd1.GetOrdinal("DoTinCayTrungBinh")),
                    DoTreTrungBinhMs = rd1.IsDBNull(rd1.GetOrdinal("DoTreTrungBinhMs")) ? 0 : rd1.GetInt32(rd1.GetOrdinal("DoTreTrungBinhMs"))
                });
            }
        }

        // 2. PCCC & Capacity (Result Set 2 of sp_ThongKeKhungGioQuaTaiVaPCCC)
        await using (var cmd2 = new SqlCommand("sp_ThongKeKhungGioQuaTaiVaPCCC", conn) { CommandType = CommandType.StoredProcedure })
        await using (var rd2 = await cmd2.ExecuteReaderAsync())
        {
            if (await rd2.NextResultAsync())
            {
                while (await rd2.ReadAsync())
                {
                    vm.PcccAreas.Add(new PcccAreaStatRow
                    {
                        MaKhuVuc = rd2.GetString(rd2.GetOrdinal("MaKhuVuc")),
                        TenKhuVuc = rd2.GetString(rd2.GetOrdinal("TenKhuVuc")),
                        SucChuaQuyDoi = rd2.GetInt16(rd2.GetOrdinal("SucChuaQuyDoi")),
                        SoChoDangChiem = rd2.GetInt16(rd2.GetOrdinal("SoChoDangChiem")),
                        TyLeLapDayPhanTram = rd2.GetDecimal(rd2.GetOrdinal("TyLeLapDayPhanTram")),
                        SoXeDienDangDo = rd2.GetInt16(rd2.GetOrdinal("SoXeDienDangDo")),
                        GioiHanXeDienPCCC = rd2.GetInt16(rd2.GetOrdinal("GioiHanXeDienPCCC")),
                        TyLeChiemNguongPCCC = rd2.IsDBNull(rd2.GetOrdinal("TyLeChiemNguongPCCC")) ? 0 : rd2.GetDecimal(rd2.GetOrdinal("TyLeChiemNguongPCCC")),
                        TrangThaiAnToanPCCC = rd2.GetString(rd2.GetOrdinal("TrangThaiAnToanPCCC"))
                    });
                }
            }
        }

        return vm;
    }

    public async Task<LogDetailModalDto?> GetLogDetailWithAuditAsync(long maNhatKy)
    {
        LogDetailModalDto? dto = null;
        long? maLuotVaoLienKet = null;

        await using var conn = new SqlConnection(_connStr);
        await conn.OpenAsync();

        await using (var cmd = new SqlCommand("NhatKyVaoRa_CT", conn) { CommandType = CommandType.StoredProcedure })
        {
            cmd.Parameters.AddWithValue("@MaNhatKy", maNhatKy);
            await using var rd = await cmd.ExecuteReaderAsync();
            if (!await rd.ReadAsync())
            {
                return null;
            }

            dto = new LogDetailModalDto
            {
                MaNhatKy = rd.GetInt64(rd.GetOrdinal("MaNhatKy")),
                ThoiGianQuaCong = rd.GetDateTime(rd.GetOrdinal("ThoiGianQuaCong")),
                HuongVaoRa = rd.GetByte(rd.GetOrdinal("HuongVaoRa")),
                BienSoOCRGoc = rd.IsDBNull(rd.GetOrdinal("BienSoOCRGoc")) ? null : rd.GetString(rd.GetOrdinal("BienSoOCRGoc")),
                BienSoHauXuLy = rd.IsDBNull(rd.GetOrdinal("BienSoHauXuLy")) ? null : rd.GetString(rd.GetOrdinal("BienSoHauXuLy")),
                BienSoChinhThuc = rd.GetString(rd.GetOrdinal("BienSoChinhThuc")),
                DoTinCayOCR = rd.GetDecimal(rd.GetOrdinal("DoTinCayOCR")),
                DieuKienAnh = rd.GetByte(rd.GetOrdinal("DieuKienAnh")),
                DoTreXuLyMs = rd.GetInt16(rd.GetOrdinal("DoTreXuLyMs")),
                MauXeNhanDien = rd.IsDBNull(rd.GetOrdinal("MauXeNhanDien")) ? null : rd.GetString(rd.GetOrdinal("MauXeNhanDien")),
                CoCanhBao = rd.GetByte(rd.GetOrdinal("CoCanhBao")),
                DaSuaTay = rd.GetBoolean(rd.GetOrdinal("DaSuaTay")),
                DuongDanAnhToanCanh = rd.IsDBNull(rd.GetOrdinal("DuongDanAnhToanCanh")) ? string.Empty : rd.GetString(rd.GetOrdinal("DuongDanAnhToanCanh")),
                DuongDanAnhBienSo = rd.IsDBNull(rd.GetOrdinal("DuongDanAnhBienSo")) ? null : rd.GetString(rd.GetOrdinal("DuongDanAnhBienSo"))
            };

            if (!rd.IsDBNull(rd.GetOrdinal("MaLuotVaoLienKet")))
            {
                maLuotVaoLienKet = rd.GetInt64(rd.GetOrdinal("MaLuotVaoLienKet"));
            }
        }

        if (maLuotVaoLienKet.HasValue)
        {
            await using var cmdLinked = new SqlCommand("NhatKyVaoRa_CT", conn) { CommandType = CommandType.StoredProcedure };
            cmdLinked.Parameters.AddWithValue("@MaNhatKy", maLuotVaoLienKet.Value);
            await using var rdLinked = await cmdLinked.ExecuteReaderAsync();
            if (await rdLinked.ReadAsync())
            {
                dto.LinkedEntryTime = rdLinked.GetDateTime(rdLinked.GetOrdinal("ThoiGianQuaCong"));
                dto.LinkedEntryFullImage = rdLinked.IsDBNull(rdLinked.GetOrdinal("DuongDanAnhToanCanh")) ? null : rdLinked.GetString(rdLinked.GetOrdinal("DuongDanAnhToanCanh"));
                dto.LinkedEntryPlateImage = rdLinked.IsDBNull(rdLinked.GetOrdinal("DuongDanAnhBienSo")) ? null : rdLinked.GetString(rdLinked.GetOrdinal("DuongDanAnhBienSo"));
            }
        }

        var allAudits = await GetAuditLogsAsync();
        dto.AuditTrail = allAudits.Where(a => a.MaNhatKy == maNhatKy).ToList();

        return dto;
    }

    // ===================== Helpers (doc theo ten cot, chiu duoc khac kieu so) =====================
    private static bool Has(IDataRecord rd, string name)
    {
        for (var i = 0; i < rd.FieldCount; i++)
        {
            if (string.Equals(rd.GetName(i), name, StringComparison.OrdinalIgnoreCase)) return true;
        }
        return false;
    }

    private static object? Raw(IDataRecord rd, string name)
    {
        if (!Has(rd, name)) return null;
        var v = rd.GetValue(rd.GetOrdinal(name));
        return v is DBNull ? null : v;
    }

    private static string? Str(IDataRecord rd, string name) => Raw(rd, name)?.ToString();
    private static string StrReq(IDataRecord rd, string name) => Str(rd, name) ?? string.Empty;
    private static int Int(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToInt32(v) : 0;
    private static int? IntN(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToInt32(v) : null;
    private static long Long(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToInt64(v) : 0;
    private static byte Byte(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToByte(v) : (byte)0;
    private static decimal Dec(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToDecimal(v) : 0m;
    private static decimal? DecN(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToDecimal(v) : null;
    private static bool Bool(IDataRecord rd, string name) => Raw(rd, name) is { } v && Convert.ToBoolean(v);
    private static DateTime Dt(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToDateTime(v) : default;
    private static DateTime? DtN(IDataRecord rd, string name) => Raw(rd, name) is { } v ? Convert.ToDateTime(v) : null;

    // ===================== Dashboard =====================
    public static readonly DateTime NgayMau = new(2026, 12, 7);

    public async Task<DashboardPageViewModel> GetDashboardAsync(DateTime? ngay, int nguongQuaTaiGio = 120, int soGioQuaHan = 24)
    {
        var vm = new DashboardPageViewModel { NguongQuaTaiGio = nguongQuaTaiGio, SoGioQuaHan = soGioQuaHan };
        var chosen = (ngay ?? DateTime.Today).Date;
        await LoadHourlyAsync(vm, chosen, nguongQuaTaiGio);
        if (ngay is null && vm.TongLuot == 0)
        {
            chosen = NgayMau;
            vm.LaNgayMau = true;
            await LoadHourlyAsync(vm, chosen, nguongQuaTaiGio);
        }
        else if (chosen == NgayMau)
        {
            vm.LaNgayMau = true;
        }
        vm.Ngay = chosen;

        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("sp_PhatHienXeRaVaoBatThuong", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@SoGioQuaHan", soGioQuaHan);
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            vm.Overstays.Add(new OverstayRow
            {
                MaNhatKy = Long(rd, "MaNhatKy"),
                BienSoChinhThuc = StrReq(rd, "BienSoChinhThuc"),
                ThoiDiemVao = Dt(rd, "ThoiDiemVao"),
                SoGioDaLuuTru = Int(rd, "SoGioDaLuuTru"),
                PhanLoaiPCCC = Str(rd, "PhanLoaiPCCC"),
                TenKhuVuc = Str(rd, "TenKhuVuc"),
                ChuXe = Str(rd, "ChuXe"),
                DienThoaiLienHe = Str(rd, "DienThoaiLienHe"),
                DuongDanAnhToanCanh = Str(rd, "DuongDanAnhToanCanh")
            });
        }
        if (await rd.NextResultAsync())
        {
            while (await rd.ReadAsync())
            {
                vm.Abnormals.Add(new AbnormalEventRow
                {
                    MaNhatKy = Long(rd, "MaNhatKy"),
                    ThoiGianQuaCong = Dt(rd, "ThoiGianQuaCong"),
                    BienSoChinhThuc = StrReq(rd, "BienSoChinhThuc"),
                    LoaiBatThuong = Str(rd, "LoaiBatThuong"),
                    TenCong = Str(rd, "TenCong"),
                    NhanVienTrucCa = Str(rd, "NhanVienTrucCa"),
                    DuongDanAnhToanCanh = Str(rd, "DuongDanAnhToanCanh"),
                    DuongDanAnhBienSo = Str(rd, "DuongDanAnhBienSo")
                });
            }
        }
        return vm;
    }

    private async Task LoadHourlyAsync(DashboardPageViewModel vm, DateTime ngay, int nguong)
    {
        vm.Hourly.Clear();
        vm.Areas.Clear();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("sp_ThongKeKhungGioQuaTaiVaPCCC", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.Add("@NgayThongKe", SqlDbType.Date).Value = ngay;
        cmd.Parameters.AddWithValue("@NguongQuaTaiGio", nguong);
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            vm.Hourly.Add(new HourlyStatRow
            {
                KhungGio = Int(rd, "KhungGio"),
                TongLuotQuaCong = Int(rd, "TongLuotQuaCong"),
                SoLuotVao = Int(rd, "SoLuotVao"),
                SoLuotRa = Int(rd, "SoLuotRa"),
                SoLuotXeDien = Int(rd, "SoLuotXeDien"),
                SoLuotXeXang = Int(rd, "SoLuotXeXang"),
                TyLeXeDienPhanTram = DecN(rd, "TyLeXeDienPhanTram"),
                DoTreTrungBinhMs = IntN(rd, "DoTreTrungBinhMs"),
                DanhGiaTaiCong = StrReq(rd, "DanhGiaTaiCong")
            });
        }
        if (await rd.NextResultAsync())
        {
            while (await rd.ReadAsync())
            {
                vm.Areas.Add(new PcccAreaStatRow
                {
                    MaKhuVuc = StrReq(rd, "MaKhuVuc"),
                    TenKhuVuc = StrReq(rd, "TenKhuVuc"),
                    SucChuaQuyDoi = (short)Int(rd, "SucChuaQuyDoi"),
                    SoChoDangChiem = (short)Int(rd, "SoChoDangChiem"),
                    TyLeLapDayPhanTram = Dec(rd, "TyLeLapDayPhanTram"),
                    SoXeDienDangDo = (short)Int(rd, "SoXeDienDangDo"),
                    GioiHanXeDienPCCC = (short)Int(rd, "GioiHanXeDienPCCC"),
                    TyLeChiemNguongPCCC = Dec(rd, "TyLeChiemNguongPCCC"),
                    TrangThaiAnToanPCCC = StrReq(rd, "TrangThaiAnToanPCCC")
                });
            }
        }
    }


    // ===================== EF Core helpers (FromSqlRaw / ExecuteSqlRawAsync) =====================
    private static SqlParameter P(string name, object? value) => new(name, value ?? DBNull.Value);
    private static SqlParameter PText(string name, string? value) =>
        new(name, string.IsNullOrWhiteSpace(value) ? DBNull.Value : value.Trim());
    private static SqlParameter PDate(string name, DateTime? value) =>
        new(name, SqlDbType.Date) { Value = value.HasValue ? value.Value.Date : DBNull.Value };

    private Task<int> ExecAsync(string sql, params SqlParameter[] ps) => _db.Database.ExecuteSqlRawAsync(sql, ps);

    // ===================== Lookup =====================
    private async Task<List<LoaiPhuongTienEntity>> LoadLoaiPtAsync() =>
        await _db.LoaiPhuongTiens.FromSqlRaw("EXEC dbo.LoaiPhuongTien_DS").AsNoTracking().ToListAsync();

    private async Task<List<KhuVucBaiXeEntity>> LoadKhuVucAsync() =>
        await _db.KhuVucBaiXes.FromSqlRaw("EXEC dbo.KhuVucBaiXe_DS").AsNoTracking().ToListAsync();

    private async Task<List<NhanVienEntity>> LoadNhanVienAsync() =>
        await _db.NhanViens.FromSqlRaw("EXEC dbo.NhanVien_DS").AsNoTracking().ToListAsync();

    public async Task<List<VehicleTypeOption>> GetVehicleTypesAsync() =>
        (await LoadLoaiPtAsync()).Select(e => new VehicleTypeOption
        {
            MaLoaiPT = e.MaLoaiPT,
            TenLoaiPT = e.TenLoaiPT,
            SoDongBienMacDinh = e.SoDongBienMacDinh,
            HeSoChiemCho = e.HeSoChiemCho,
            MoTa = e.MoTa
        }).ToList();

    public async Task<List<StaffOption>> GetStaffAsync() =>
        (await LoadNhanVienAsync()).Select(e => new StaffOption
        {
            MaNV = e.MaNV,
            HoTen = e.HoTen,
            VaiTro = e.VaiTro.ToString(),
            TrangThaiLamViec = e.TrangThaiLamViec
        }).ToList();

    // ===================== PhuongTienDangKy CRUD =====================
    private static PhuongTienDangKyModel ToModel(PhuongTienDangKyEntity e, string? tenLoaiPt) => new()
    {
        MaPT = e.MaPT,
        BienSoDangKy = e.BienSoDangKy,
        DinhDangBien = e.DinhDangBien,
        HoTenNguoiDangKy = e.HoTenNguoiDangKy,
        MaSoDinhDanh = e.MaSoDinhDanh,
        DienThoaiLienHe = e.DienThoaiLienHe,
        MauSacDangKy = e.MauSacDangKy,
        NhanHieuXe = e.NhanHieuXe,
        LoaiNhienLieu = e.LoaiNhienLieu,
        NgayHieuLuc = e.NgayHieuLuc,
        NgayHetHan = e.NgayHetHan,
        TrangThaiDangKy = e.TrangThaiDangKy,
        MaLoaiPT = e.MaLoaiPT,
        TenLoaiPT = tenLoaiPt
    };

    private static List<SqlParameter> PtParams(PhuongTienDangKyModel m) => new()
    {
        P("@BienSoDangKy", m.BienSoDangKy.Trim().ToUpperInvariant()),
        P("@DinhDangBien", m.DinhDangBien),
        P("@HoTenNguoiDangKy", m.HoTenNguoiDangKy.Trim()),
        PText("@MaSoDinhDanh", m.MaSoDinhDanh),
        PText("@DienThoaiLienHe", m.DienThoaiLienHe),
        PText("@MauSacDangKy", m.MauSacDangKy),
        PText("@NhanHieuXe", m.NhanHieuXe),
        P("@LoaiNhienLieu", m.LoaiNhienLieu),
        PDate("@NgayHieuLuc", m.NgayHieuLuc),
        PDate("@NgayHetHan", m.NgayHetHan),
        P("@TrangThaiDangKy", m.TrangThaiDangKy),
        P("@MaLoaiPT", m.MaLoaiPT)
    };

    private const string PtArgs = "@BienSoDangKy, @DinhDangBien, @HoTenNguoiDangKy, @MaSoDinhDanh, @DienThoaiLienHe, @MauSacDangKy, @NhanHieuXe, @LoaiNhienLieu, @NgayHieuLuc, @NgayHetHan, @TrangThaiDangKy, @MaLoaiPT";

    public async Task<List<PhuongTienDangKyModel>> GetPhuongTienDangKysAsync()
    {
        var rows = await _db.PhuongTienDangKys.FromSqlRaw("EXEC dbo.PhuongTienDangKy_DS").AsNoTracking().ToListAsync();
        var names = (await LoadLoaiPtAsync()).ToDictionary(x => x.MaLoaiPT, x => x.TenLoaiPT);
        return rows.Select(r => ToModel(r, names.GetValueOrDefault(r.MaLoaiPT))).ToList();
    }

    public async Task<PhuongTienDangKyModel?> GetPhuongTienDangKyAsync(int maPt)
    {
        var row = (await _db.PhuongTienDangKys
            .FromSqlRaw("EXEC dbo.PhuongTienDangKy_CT @MaPT", new SqlParameter("@MaPT", maPt))
            .AsNoTracking().ToListAsync()).FirstOrDefault();
        if (row is null) return null;
        var name = (await LoadLoaiPtAsync()).FirstOrDefault(x => x.MaLoaiPT == row.MaLoaiPT)?.TenLoaiPT;
        return ToModel(row, name);
    }

    public Task CreatePhuongTienDangKyAsync(PhuongTienDangKyModel m) =>
        ExecAsync("EXEC dbo.PhuongTienDangKy_Them " + PtArgs, PtParams(m).ToArray());

    public Task UpdatePhuongTienDangKyAsync(PhuongTienDangKyModel m)
    {
        var ps = PtParams(m);
        ps.Insert(0, P("@MaPT", m.MaPT));
        return ExecAsync("EXEC dbo.PhuongTienDangKy_Sua @MaPT, " + PtArgs, ps.ToArray());
    }

    public Task DeletePhuongTienDangKyAsync(int maPt) =>
        ExecAsync("EXEC dbo.PhuongTienDangKy_Xoa @MaPT", P("@MaPT", maPt));

    // ===================== DanhSachDen CRUD =====================
    private static DanhSachDenModel ToModel(DanhSachDenEntity e, string? tenNv) => new()
    {
        MaDSDen = e.MaDSDen,
        BienSoCanhBao = e.BienSoCanhBao,
        MucDoCanhBao = e.MucDoCanhBao,
        LyDoDuaVao = e.LyDoDuaVao,
        DangKichHoat = e.DangKichHoat,
        MaNVTao = e.MaNVTao,
        TenNVTao = tenNv,
        NgayTao = e.NgayCapNhat
    };

    private static List<SqlParameter> DenParams(DanhSachDenModel m) => new()
    {
        P("@BienSoCanhBao", m.BienSoCanhBao.Trim().ToUpperInvariant()),
        P("@MucDoCanhBao", m.MucDoCanhBao),
        P("@LyDoDuaVao", m.LyDoDuaVao.Trim()),
        P("@DangKichHoat", m.DangKichHoat),
        P("@MaNVTao", m.MaNVTao)
    };

    private const string DenArgs = "@BienSoCanhBao, @MucDoCanhBao, @LyDoDuaVao, @DangKichHoat, @MaNVTao";

    public async Task<List<DanhSachDenModel>> GetDanhSachDensAsync()
    {
        var rows = await _db.DanhSachDens.FromSqlRaw("EXEC dbo.DanhSachDen_DS").AsNoTracking().ToListAsync();
        var names = (await LoadNhanVienAsync()).ToDictionary(x => x.MaNV, x => x.HoTen);
        return rows.Select(r => ToModel(r, names.GetValueOrDefault(r.MaNVTao))).ToList();
    }

    public async Task<DanhSachDenModel?> GetDanhSachDenAsync(int maDsDen)
    {
        var row = (await _db.DanhSachDens
            .FromSqlRaw("EXEC dbo.DanhSachDen_CT @MaDSDen", new SqlParameter("@MaDSDen", maDsDen))
            .AsNoTracking().ToListAsync()).FirstOrDefault();
        if (row is null) return null;
        var name = (await LoadNhanVienAsync()).FirstOrDefault(x => x.MaNV == row.MaNVTao)?.HoTen;
        return ToModel(row, name);
    }

    public Task CreateDanhSachDenAsync(DanhSachDenModel m) =>
        ExecAsync("EXEC dbo.DanhSachDen_Them " + DenArgs, DenParams(m).ToArray());

    public Task UpdateDanhSachDenAsync(DanhSachDenModel m)
    {
        var ps = DenParams(m);
        ps.Insert(0, P("@MaDSDen", m.MaDSDen));
        return ExecAsync("EXEC dbo.DanhSachDen_Sua @MaDSDen, " + DenArgs, ps.ToArray());
    }

    public Task DeleteDanhSachDenAsync(int maDsDen) =>
        ExecAsync("EXEC dbo.DanhSachDen_Xoa @MaDSDen", P("@MaDSDen", maDsDen));

    // ===================== OCR stats (cho OcrBenchmark) =====================
    public async Task<List<OcrConditionStatRow>> GetOcrStatsAsync() => (await GetThongKeAsync()).OcrStats;

    // ===================== Auth + danh muc =====================
    private static string Sha256Hex(string s) =>
        Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(s))).ToLowerInvariant();

    public static string HashPassword(string pwd) => Sha256Hex(pwd);

    private static NhanVienModel ToModel(NhanVienEntity e) => new()
    {
        MaNV = e.MaNV,
        HoTen = e.HoTen,
        DienThoai = e.DienThoai,
        Email = e.Email,
        TenDangNhap = e.TenDangNhap,
        MatKhauBam = e.MatKhauBam,
        VaiTro = e.VaiTro,
        TrangThaiLamViec = e.TrangThaiLamViec
    };

    public async Task<NhanVienModel?> AuthenticateStaffAsync(string username, string sha256Hash)
    {
        var all = await LoadNhanVienAsync();
        var hit = all.FirstOrDefault(n =>
            string.Equals(n.TenDangNhap, username?.Trim(), StringComparison.OrdinalIgnoreCase) &&
            string.Equals(n.MatKhauBam?.Trim(), sha256Hash, StringComparison.OrdinalIgnoreCase) &&
            n.TrangThaiLamViec);
        return hit is null ? null : ToModel(hit);
    }

    // --- LoaiPhuongTien ---
    private static List<SqlParameter> LptParams(LoaiPhuongTienModel m) => new()
    {
        P("@MaLoaiPT", m.MaLoaiPT.Trim()),
        P("@TenLoaiPT", m.TenLoaiPT.Trim()),
        P("@SoDongBienMacDinh", m.SoDongBienMacDinh),
        P("@HeSoChiemCho", m.HeSoChiemCho),
        PText("@MoTa", m.MoTa)
    };

    private const string LptArgs = "@MaLoaiPT, @TenLoaiPT, @SoDongBienMacDinh, @HeSoChiemCho, @MoTa";

    private static LoaiPhuongTienModel ToModel(LoaiPhuongTienEntity e) => new()
    {
        MaLoaiPT = e.MaLoaiPT,
        TenLoaiPT = e.TenLoaiPT,
        SoDongBienMacDinh = e.SoDongBienMacDinh,
        HeSoChiemCho = e.HeSoChiemCho,
        MoTa = e.MoTa
    };

    public async Task<List<LoaiPhuongTienModel>> GetLoaiPhuongTiensAsync() =>
        (await LoadLoaiPtAsync()).Select(ToModel).ToList();

    public async Task<LoaiPhuongTienModel?> GetLoaiPhuongTienAsync(string id)
    {
        var row = (await _db.LoaiPhuongTiens
            .FromSqlRaw("EXEC dbo.LoaiPhuongTien_CT @MaLoaiPT", new SqlParameter("@MaLoaiPT", id))
            .AsNoTracking().ToListAsync()).FirstOrDefault();
        return row is null ? null : ToModel(row);
    }

    public Task CreateLoaiPhuongTienAsync(LoaiPhuongTienModel m) =>
        ExecAsync("EXEC dbo.LoaiPhuongTien_Them " + LptArgs, LptParams(m).ToArray());

    public Task UpdateLoaiPhuongTienAsync(LoaiPhuongTienModel m) =>
        ExecAsync("EXEC dbo.LoaiPhuongTien_Sua " + LptArgs, LptParams(m).ToArray());

    public Task DeleteLoaiPhuongTienAsync(string id) =>
        ExecAsync("EXEC dbo.LoaiPhuongTien_Xoa @MaLoaiPT", P("@MaLoaiPT", id));

    // --- KhuVucBaiXe ---
    private static KhuVucBaiXeModel ToModel(KhuVucBaiXeEntity e) => new()
    {
        MaKhuVuc = e.MaKhuVuc,
        TenKhuVuc = e.TenKhuVuc,
        SucChuaQuyDoi = e.SucChuaQuyDoi,
        GioiHanXeDienPCCC = e.GioiHanXeDienPCCC,
        SoChoDangChiem = e.SoChoDangChiem,
        SoXeDienDangDo = e.SoXeDienDangDo,
        TrangThaiKhuVuc = e.TrangThaiKhuVuc
    };

    private static List<SqlParameter> KvParams(KhuVucBaiXeModel m) => new()
    {
        P("@MaKhuVuc", m.MaKhuVuc.Trim()),
        P("@TenKhuVuc", m.TenKhuVuc.Trim()),
        P("@SucChuaQuyDoi", m.SucChuaQuyDoi),
        P("@GioiHanXeDienPCCC", m.GioiHanXeDienPCCC),
        P("@TrangThaiKhuVuc", m.TrangThaiKhuVuc)
    };

    private const string KvArgs = "@MaKhuVuc, @TenKhuVuc, @SucChuaQuyDoi, @GioiHanXeDienPCCC, @TrangThaiKhuVuc";

    public async Task<List<KhuVucBaiXeModel>> GetKhuVucBaiXesAsync() =>
        (await LoadKhuVucAsync()).Select(ToModel).ToList();

    public async Task<KhuVucBaiXeModel?> GetKhuVucBaiXeAsync(string id)
    {
        var row = (await _db.KhuVucBaiXes
            .FromSqlRaw("EXEC dbo.KhuVucBaiXe_CT @MaKhuVuc", new SqlParameter("@MaKhuVuc", id))
            .AsNoTracking().ToListAsync()).FirstOrDefault();
        return row is null ? null : ToModel(row);
    }

    public Task CreateKhuVucBaiXeAsync(KhuVucBaiXeModel m) =>
        ExecAsync("EXEC dbo.KhuVucBaiXe_Them " + KvArgs, KvParams(m).ToArray());

    public Task UpdateKhuVucBaiXeAsync(KhuVucBaiXeModel m) =>
        ExecAsync("EXEC dbo.KhuVucBaiXe_Sua " + KvArgs, KvParams(m).ToArray());

    public Task DeleteKhuVucBaiXeAsync(string id) =>
        ExecAsync("EXEC dbo.KhuVucBaiXe_Xoa @MaKhuVuc", P("@MaKhuVuc", id));

    // --- CongKiemSoat ---
    private static CongKiemSoatModel ToModel(CongKiemSoatEntity e, string? tenKhuVuc) => new()
    {
        MaCong = e.MaCong,
        TenCong = e.TenCong,
        HuongLan = e.HuongLan,
        DiaChiLuonCamera = e.DiaChiLuonCamera,
        TrangThaiHoatDong = e.TrangThaiHoatDong,
        MaKhuVuc = e.MaKhuVuc,
        TenKhuVuc = tenKhuVuc
    };

    private static List<SqlParameter> CongParams(CongKiemSoatModel m) => new()
    {
        P("@MaCong", m.MaCong.Trim()),
        P("@TenCong", m.TenCong.Trim()),
        P("@HuongLan", m.HuongLan),
        P("@DiaChiLuonCamera", m.DiaChiLuonCamera.Trim()),
        P("@TrangThaiHoatDong", m.TrangThaiHoatDong),
        P("@MaKhuVuc", m.MaKhuVuc.Trim())
    };

    private const string CongArgs = "@MaCong, @TenCong, @HuongLan, @DiaChiLuonCamera, @TrangThaiHoatDong, @MaKhuVuc";

    private async Task<List<CongKiemSoatEntity>> LoadCongAsync() =>
        await _db.CongKiemSoats.FromSqlRaw("EXEC dbo.CongKiemSoat_DS").AsNoTracking().ToListAsync();

    public async Task<List<CongKiemSoatModel>> GetCongKiemSoatsAsync()
    {
        var rows = await LoadCongAsync();
        var names = (await LoadKhuVucAsync()).ToDictionary(x => x.MaKhuVuc, x => x.TenKhuVuc);
        return rows.Select(r => ToModel(r, names.GetValueOrDefault(r.MaKhuVuc))).ToList();
    }

    public async Task<CongKiemSoatModel?> GetCongKiemSoatAsync(string id)
    {
        var row = (await _db.CongKiemSoats
            .FromSqlRaw("EXEC dbo.CongKiemSoat_CT @MaCong", new SqlParameter("@MaCong", id))
            .AsNoTracking().ToListAsync()).FirstOrDefault();
        if (row is null) return null;
        var name = (await LoadKhuVucAsync()).FirstOrDefault(x => x.MaKhuVuc == row.MaKhuVuc)?.TenKhuVuc;
        return ToModel(row, name);
    }

    public Task CreateCongKiemSoatAsync(CongKiemSoatModel m) =>
        ExecAsync("EXEC dbo.CongKiemSoat_Them " + CongArgs, CongParams(m).ToArray());

    public Task UpdateCongKiemSoatAsync(CongKiemSoatModel m) =>
        ExecAsync("EXEC dbo.CongKiemSoat_Sua " + CongArgs, CongParams(m).ToArray());

    public Task DeleteCongKiemSoatAsync(string id) =>
        ExecAsync("EXEC dbo.CongKiemSoat_Xoa @MaCong", P("@MaCong", id));

    // --- NhanVien ---
    private static List<SqlParameter> NvParams(NhanVienModel m) => new()
    {
        P("@MaNV", m.MaNV.Trim()),
        P("@HoTen", m.HoTen.Trim()),
        P("@DienThoai", m.DienThoai.Trim()),
        PText("@Email", m.Email),
        P("@TenDangNhap", m.TenDangNhap.Trim()),
        P("@MatKhauBam", m.MatKhauBam),
        P("@VaiTro", m.VaiTro),
        P("@TrangThaiLamViec", m.TrangThaiLamViec)
    };

    private const string NvArgs = "@MaNV, @HoTen, @DienThoai, @Email, @TenDangNhap, @MatKhauBam, @VaiTro, @TrangThaiLamViec";

    public async Task<List<NhanVienModel>> GetNhanViensAsync() =>
        (await LoadNhanVienAsync()).Select(ToModel).ToList();

    public async Task<NhanVienModel?> GetNhanVienAsync(string id)
    {
        var row = (await _db.NhanViens
            .FromSqlRaw("EXEC dbo.NhanVien_CT @MaNV", new SqlParameter("@MaNV", id))
            .AsNoTracking().ToListAsync()).FirstOrDefault();
        return row is null ? null : ToModel(row);
    }

    public Task CreateNhanVienAsync(NhanVienModel m)
    {
        m.MatKhauBam = Sha256Hex(m.MatKhauMoi ?? string.Empty);
        return ExecAsync("EXEC dbo.NhanVien_Them " + NvArgs, NvParams(m).ToArray());
    }

    public async Task UpdateNhanVienAsync(NhanVienModel m)
    {
        if (!string.IsNullOrEmpty(m.MatKhauMoi))
        {
            m.MatKhauBam = Sha256Hex(m.MatKhauMoi);
        }
        else
        {
            var cur = await GetNhanVienAsync(m.MaNV)
                      ?? throw new InvalidOperationException("Không tìm thấy nhân viên " + m.MaNV);
            if (string.IsNullOrEmpty(cur.MatKhauBam))
                throw new InvalidOperationException("Không đọc được mật khẩu băm hiện tại; hãy nhập mật khẩu mới.");
            m.MatKhauBam = cur.MatKhauBam;
        }
        await ExecAsync("EXEC dbo.NhanVien_Sua " + NvArgs, NvParams(m).ToArray());
    }

    public Task DeleteNhanVienAsync(string id) =>
        ExecAsync("EXEC dbo.NhanVien_Xoa @MaNV", P("@MaNV", id));
}
