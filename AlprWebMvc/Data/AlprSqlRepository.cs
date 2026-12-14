using System.Data;
using AlprWebMvc.Models;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Data;

public class AlprSqlRepository
{
    private readonly string _connStr;

    public AlprSqlRepository(IConfiguration config)
    {
        _connStr = config.GetConnectionString("DefaultConnection")
                   ?? throw new InvalidOperationException("Thieu ConnectionStrings:DefaultConnection trong appsettings.json");
    }

    public async Task<List<GateOption>> GetGatesAsync()
    {
        var list = new List<GateOption>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("CongKiemSoat_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(new GateOption
            {
                MaCong = rd.GetString(rd.GetOrdinal("MaCong")),
                TenCong = rd.GetString(rd.GetOrdinal("TenCong")),
                HuongLan = rd.GetByte(rd.GetOrdinal("HuongLan")),
                MaKhuVuc = rd.GetString(rd.GetOrdinal("MaKhuVuc"))
            });
        }
        return list;
    }

    public async Task<List<AreaOption>> GetAreasAsync()
    {
        var list = new List<AreaOption>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("KhuVucBaiXe_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(new AreaOption
            {
                MaKhuVuc = rd.GetString(rd.GetOrdinal("MaKhuVuc")),
                TenKhuVuc = rd.GetString(rd.GetOrdinal("TenKhuVuc")),
                SucChuaQuyDoi = rd.GetInt16(rd.GetOrdinal("SucChuaQuyDoi")),
                GioiHanXeDienPCCC = rd.GetInt16(rd.GetOrdinal("GioiHanXeDienPCCC")),
                SoChoDangChiem = rd.GetInt16(rd.GetOrdinal("SoChoDangChiem")),
                SoXeDienDangDo = rd.GetInt16(rd.GetOrdinal("SoXeDienDangDo")),
                TrangThaiKhuVuc = rd.GetByte(rd.GetOrdinal("TrangThaiKhuVuc"))
            });
        }
        return list;
    }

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
        byte nguongKhoangCach = 2)
    {
        var list = new List<LogRowViewModel>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand { Connection = conn };

        var useFuzzy = batTimMoLevenshtein && !string.IsNullOrWhiteSpace(tuKhoaBienSo);
        if (!useFuzzy)
        {
            cmd.CommandText = "sp_TraCuuNhatKyDaNang";
            cmd.CommandType = CommandType.StoredProcedure;
            cmd.Parameters.AddWithValue("@TuKhoaBienSo", string.IsNullOrWhiteSpace(tuKhoaBienSo) ? DBNull.Value : tuKhoaBienSo.Trim());
            cmd.Parameters.AddWithValue("@TuNgay", DBNull.Value);
            cmd.Parameters.AddWithValue("@DenNgay", DBNull.Value);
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
  AND (@HuongVaoRa IS NULL OR nk.HuongVaoRa = @HuongVaoRa)
  AND (@LoaiNhienLieu IS NULL OR nk.LoaiNhienLieu = @LoaiNhienLieu)
  AND (@CoCanhBao IS NULL OR nk.CoCanhBao = @CoCanhBao)
  AND (@MaKhuVuc IS NULL OR kv.MaKhuVuc = @MaKhuVuc)
ORDER BY KhoangCachLevenshtein ASC, nk.ThoiGianQuaCong DESC;";
            cmd.Parameters.AddWithValue("@TuKhoaBienSo", tuKhoaBienSo!.Trim().ToUpperInvariant());
            cmd.Parameters.AddWithValue("@NguongKhoangCach", (int)nguongKhoangCach);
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

    public async Task<List<AuditLogRow>> GetAuditLogsAsync()
    {
        var list = new List<AuditLogRow>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("LichSuSuaBienSo_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(new AuditLogRow
            {
                MaLichSuSua = rd.GetInt64(rd.GetOrdinal("MaLichSuSua")),
                MaNhatKy = rd.GetInt64(rd.GetOrdinal("MaNhatKy")),
                BienSoTruocSua = rd.GetString(rd.GetOrdinal("BienSoTruocSua")),
                BienSoSauSua = rd.GetString(rd.GetOrdinal("BienSoSauSua")),
                LyDoSua = rd.GetString(rd.GetOrdinal("LyDoSua")),
                ThoiGianSua = rd.GetDateTime(rd.GetOrdinal("ThoiGianSua")),
                ThoiGianThaoTacGiay = rd.IsDBNull(rd.GetOrdinal("ThoiGianThaoTacGiay")) ? null : rd.GetByte(rd.GetOrdinal("ThoiGianThaoTacGiay")),
                MaNVSua = rd.GetString(rd.GetOrdinal("MaNVSua"))
            });
        }
        return list;
    }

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
                vm.OcrStats.Add(new OcrConditionStatRow
                {
                    DieuKienAnh = rd1.GetByte(rd1.GetOrdinal("DieuKienAnh")),
                    MoTaDieuKienAnh = rd1.GetString(rd1.GetOrdinal("MoTaDieuKienAnh")),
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

    // ===================== Lookup =====================
    public async Task<List<VehicleTypeOption>> GetVehicleTypesAsync()
    {
        var list = new List<VehicleTypeOption>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("LoaiPhuongTien_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(new VehicleTypeOption
            {
                MaLoaiPT = StrReq(rd, "MaLoaiPT"),
                TenLoaiPT = StrReq(rd, "TenLoaiPT"),
                SoDongBienMacDinh = Byte(rd, "SoDongBienMacDinh"),
                HeSoChiemCho = Dec(rd, "HeSoChiemCho"),
                MoTa = Str(rd, "MoTa")
            });
        }
        return list;
    }

    public async Task<List<StaffOption>> GetStaffAsync()
    {
        var list = new List<StaffOption>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("NhanVien_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(new StaffOption
            {
                MaNV = StrReq(rd, "MaNV"),
                HoTen = StrReq(rd, "HoTen"),
                VaiTro = Str(rd, "VaiTro"),
                TrangThaiLamViec = Bool(rd, "TrangThaiLamViec")
            });
        }
        return list;
    }

    // ===================== PhuongTienDangKy CRUD =====================
    private static PhuongTienDangKyModel ReadPt(IDataRecord rd) => new()
    {
        MaPT = Int(rd, "MaPT"),
        BienSoDangKy = StrReq(rd, "BienSoDangKy"),
        DinhDangBien = Byte(rd, "DinhDangBien"),
        HoTenNguoiDangKy = StrReq(rd, "HoTenNguoiDangKy"),
        MaSoDinhDanh = Str(rd, "MaSoDinhDanh"),
        DienThoaiLienHe = Str(rd, "DienThoaiLienHe"),
        MauSacDangKy = Str(rd, "MauSacDangKy"),
        NhanHieuXe = Str(rd, "NhanHieuXe"),
        LoaiNhienLieu = Byte(rd, "LoaiNhienLieu"),
        NgayHieuLuc = Dt(rd, "NgayHieuLuc"),
        NgayHetHan = DtN(rd, "NgayHetHan"),
        TrangThaiDangKy = Byte(rd, "TrangThaiDangKy"),
        MaLoaiPT = StrReq(rd, "MaLoaiPT"),
        TenLoaiPT = Str(rd, "TenLoaiPT")
    };

    private static void AddPtParams(SqlCommand cmd, PhuongTienDangKyModel m)
    {
        static object N(string? s) => string.IsNullOrWhiteSpace(s) ? DBNull.Value : s.Trim();
        cmd.Parameters.AddWithValue("@BienSoDangKy", m.BienSoDangKy.Trim().ToUpperInvariant());
        cmd.Parameters.AddWithValue("@DinhDangBien", m.DinhDangBien);
        cmd.Parameters.AddWithValue("@HoTenNguoiDangKy", m.HoTenNguoiDangKy.Trim());
        cmd.Parameters.AddWithValue("@MaSoDinhDanh", N(m.MaSoDinhDanh));
        cmd.Parameters.AddWithValue("@DienThoaiLienHe", N(m.DienThoaiLienHe));
        cmd.Parameters.AddWithValue("@MauSacDangKy", N(m.MauSacDangKy));
        cmd.Parameters.AddWithValue("@NhanHieuXe", N(m.NhanHieuXe));
        cmd.Parameters.AddWithValue("@LoaiNhienLieu", m.LoaiNhienLieu);
        cmd.Parameters.Add("@NgayHieuLuc", SqlDbType.Date).Value = m.NgayHieuLuc.Date;
        cmd.Parameters.Add("@NgayHetHan", SqlDbType.Date).Value = m.NgayHetHan.HasValue ? m.NgayHetHan.Value.Date : DBNull.Value;
        cmd.Parameters.AddWithValue("@TrangThaiDangKy", m.TrangThaiDangKy);
        cmd.Parameters.AddWithValue("@MaLoaiPT", m.MaLoaiPT);
    }

    public async Task<List<PhuongTienDangKyModel>> GetPhuongTienDangKysAsync()
    {
        var list = new List<PhuongTienDangKyModel>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("PhuongTienDangKy_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync()) list.Add(ReadPt(rd));
        return list;
    }

    public async Task<PhuongTienDangKyModel?> GetPhuongTienDangKyAsync(int maPt)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("PhuongTienDangKy_CT", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@MaPT", maPt);
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        return await rd.ReadAsync() ? ReadPt(rd) : null;
    }

    public async Task CreatePhuongTienDangKyAsync(PhuongTienDangKyModel m)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("PhuongTienDangKy_Them", conn) { CommandType = CommandType.StoredProcedure };
        AddPtParams(cmd, m);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    public async Task UpdatePhuongTienDangKyAsync(PhuongTienDangKyModel m)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("PhuongTienDangKy_Sua", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@MaPT", m.MaPT);
        AddPtParams(cmd, m);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    public async Task DeletePhuongTienDangKyAsync(int maPt)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("PhuongTienDangKy_Xoa", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@MaPT", maPt);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    // ===================== DanhSachDen CRUD =====================
    private static DanhSachDenModel ReadDen(IDataRecord rd) => new()
    {
        MaDSDen = Int(rd, "MaDSDen"),
        BienSoCanhBao = StrReq(rd, "BienSoCanhBao"),
        MucDoCanhBao = Byte(rd, "MucDoCanhBao"),
        LyDoDuaVao = StrReq(rd, "LyDoDuaVao"),
        DangKichHoat = Bool(rd, "DangKichHoat"),
        MaNVTao = StrReq(rd, "MaNVTao"),
        TenNVTao = Str(rd, "HoTen") ?? Str(rd, "TenNVTao"),
        NgayTao = DtN(rd, "NgayTao") ?? DtN(rd, "ThoiGianTao")
    };

    private static void AddDenParams(SqlCommand cmd, DanhSachDenModel m)
    {
        cmd.Parameters.AddWithValue("@BienSoCanhBao", m.BienSoCanhBao.Trim().ToUpperInvariant());
        cmd.Parameters.AddWithValue("@MucDoCanhBao", m.MucDoCanhBao);
        cmd.Parameters.AddWithValue("@LyDoDuaVao", m.LyDoDuaVao.Trim());
        cmd.Parameters.AddWithValue("@DangKichHoat", m.DangKichHoat);
        cmd.Parameters.AddWithValue("@MaNVTao", m.MaNVTao);
    }

    public async Task<List<DanhSachDenModel>> GetDanhSachDensAsync()
    {
        var list = new List<DanhSachDenModel>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("DanhSachDen_DS", conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync()) list.Add(ReadDen(rd));
        return list;
    }

    public async Task<DanhSachDenModel?> GetDanhSachDenAsync(int maDsDen)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("DanhSachDen_CT", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@MaDSDen", maDsDen);
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        return await rd.ReadAsync() ? ReadDen(rd) : null;
    }

    public async Task CreateDanhSachDenAsync(DanhSachDenModel m)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("DanhSachDen_Them", conn) { CommandType = CommandType.StoredProcedure };
        AddDenParams(cmd, m);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    public async Task UpdateDanhSachDenAsync(DanhSachDenModel m)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("DanhSachDen_Sua", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@MaDSDen", m.MaDSDen);
        AddDenParams(cmd, m);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    public async Task DeleteDanhSachDenAsync(int maDsDen)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("DanhSachDen_Xoa", conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue("@MaDSDen", maDsDen);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    // ===================== OCR stats (cho OcrBenchmark) =====================
    public async Task<List<OcrConditionStatRow>> GetOcrStatsAsync() => (await GetThongKeAsync()).OcrStats;

    // ===================== Auth + 4 danh muc =====================
    private static string Sha256Hex(string s) =>
        Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(System.Text.Encoding.UTF8.GetBytes(s))).ToLowerInvariant();

    public static string HashPassword(string pwd) => Sha256Hex(pwd);

    private static byte ParseVaiTro(IDataRecord rd)
    {
        var raw = Str(rd, "VaiTro")?.Trim() ?? "";
        if (byte.TryParse(raw, out var b) && b is >= 1 and <= 3) return b;
        var l = raw.ToLowerInvariant();
        if (l.Contains("admin") || l.Contains("quản trị")) return 1;
        if (l.Contains("guard") || l.Contains("bảo vệ")) return 2;
        return 3;
    }

    private static NhanVienModel ReadNv(IDataRecord rd) => new()
    {
        MaNV = StrReq(rd, "MaNV"),
        HoTen = StrReq(rd, "HoTen"),
        DienThoai = StrReq(rd, "DienThoai"),
        Email = Str(rd, "Email"),
        TenDangNhap = StrReq(rd, "TenDangNhap"),
        MatKhauBam = StrReq(rd, "MatKhauBam"),
        VaiTro = ParseVaiTro(rd),
        TrangThaiLamViec = Bool(rd, "TrangThaiLamViec")
    };

    private async Task<List<T>> ListSpAsync<T>(string sp, Func<IDataRecord, T> read)
    {
        var list = new List<T>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand(sp, conn) { CommandType = CommandType.StoredProcedure };
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync()) list.Add(read(rd));
        return list;
    }

    private async Task<T?> OneSpAsync<T>(string sp, string param, string key, Func<IDataRecord, T> read) where T : class
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand(sp, conn) { CommandType = CommandType.StoredProcedure };
        cmd.Parameters.AddWithValue(param, key);
        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        return await rd.ReadAsync() ? read(rd) : null;
    }

    private async Task ExecSpAsync(string sp, Action<SqlCommand> bind)
    {
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand(sp, conn) { CommandType = CommandType.StoredProcedure };
        bind(cmd);
        await conn.OpenAsync();
        await cmd.ExecuteNonQueryAsync();
    }

    // --- Authenticate ---
    public async Task<NhanVienModel?> AuthenticateStaffAsync(string username, string sha256Hash)
    {
        var all = await ListSpAsync("NhanVien_DS", ReadNv);
        return all.FirstOrDefault(n =>
            string.Equals(n.TenDangNhap, username?.Trim(), StringComparison.OrdinalIgnoreCase) &&
            string.Equals(n.MatKhauBam?.Trim(), sha256Hash, StringComparison.OrdinalIgnoreCase) &&
            n.TrangThaiLamViec);
    }

    // --- LoaiPhuongTien ---
    private static LoaiPhuongTienModel ReadLpt(IDataRecord rd) => new()
    {
        MaLoaiPT = StrReq(rd, "MaLoaiPT"),
        TenLoaiPT = StrReq(rd, "TenLoaiPT"),
        SoDongBienMacDinh = Byte(rd, "SoDongBienMacDinh"),
        HeSoChiemCho = Convert.ToByte(Math.Round(Dec(rd, "HeSoChiemCho"))),
        MoTa = Str(rd, "MoTa")
    };

    private static void BindLpt(SqlCommand c, LoaiPhuongTienModel m)
    {
        c.Parameters.AddWithValue("@MaLoaiPT", m.MaLoaiPT.Trim());
        c.Parameters.AddWithValue("@TenLoaiPT", m.TenLoaiPT.Trim());
        c.Parameters.AddWithValue("@SoDongBienMacDinh", m.SoDongBienMacDinh);
        c.Parameters.AddWithValue("@HeSoChiemCho", m.HeSoChiemCho);
        c.Parameters.AddWithValue("@MoTa", string.IsNullOrWhiteSpace(m.MoTa) ? DBNull.Value : m.MoTa.Trim());
    }

    public Task<List<LoaiPhuongTienModel>> GetLoaiPhuongTiensAsync() => ListSpAsync("LoaiPhuongTien_DS", ReadLpt);
    public Task<LoaiPhuongTienModel?> GetLoaiPhuongTienAsync(string id) => OneSpAsync("LoaiPhuongTien_CT", "@MaLoaiPT", id, ReadLpt);
    public Task CreateLoaiPhuongTienAsync(LoaiPhuongTienModel m) => ExecSpAsync("LoaiPhuongTien_Them", c => BindLpt(c, m));
    public Task UpdateLoaiPhuongTienAsync(LoaiPhuongTienModel m) => ExecSpAsync("LoaiPhuongTien_Sua", c => BindLpt(c, m));
    public Task DeleteLoaiPhuongTienAsync(string id) => ExecSpAsync("LoaiPhuongTien_Xoa", c => c.Parameters.AddWithValue("@MaLoaiPT", id));

    // --- KhuVucBaiXe ---
    private static KhuVucBaiXeModel ReadKv(IDataRecord rd) => new()
    {
        MaKhuVuc = StrReq(rd, "MaKhuVuc"),
        TenKhuVuc = StrReq(rd, "TenKhuVuc"),
        SucChuaQuyDoi = (short)Int(rd, "SucChuaQuyDoi"),
        GioiHanXeDienPCCC = (short)Int(rd, "GioiHanXeDienPCCC"),
        SoChoDangChiem = (short)Int(rd, "SoChoDangChiem"),
        SoXeDienDangDo = (short)Int(rd, "SoXeDienDangDo"),
        TrangThaiKhuVuc = Byte(rd, "TrangThaiKhuVuc")
    };

    private static void BindKv(SqlCommand c, KhuVucBaiXeModel m)
    {
        c.Parameters.AddWithValue("@MaKhuVuc", m.MaKhuVuc.Trim());
        c.Parameters.AddWithValue("@TenKhuVuc", m.TenKhuVuc.Trim());
        c.Parameters.AddWithValue("@SucChuaQuyDoi", m.SucChuaQuyDoi);
        c.Parameters.AddWithValue("@GioiHanXeDienPCCC", m.GioiHanXeDienPCCC);
        c.Parameters.AddWithValue("@TrangThaiKhuVuc", m.TrangThaiKhuVuc);
    }

    public Task<List<KhuVucBaiXeModel>> GetKhuVucBaiXesAsync() => ListSpAsync("KhuVucBaiXe_DS", ReadKv);
    public Task<KhuVucBaiXeModel?> GetKhuVucBaiXeAsync(string id) => OneSpAsync("KhuVucBaiXe_CT", "@MaKhuVuc", id, ReadKv);
    public Task CreateKhuVucBaiXeAsync(KhuVucBaiXeModel m) => ExecSpAsync("KhuVucBaiXe_Them", c => BindKv(c, m));
    public Task UpdateKhuVucBaiXeAsync(KhuVucBaiXeModel m) => ExecSpAsync("KhuVucBaiXe_Sua", c => BindKv(c, m));
    public Task DeleteKhuVucBaiXeAsync(string id) => ExecSpAsync("KhuVucBaiXe_Xoa", c => c.Parameters.AddWithValue("@MaKhuVuc", id));

    // --- CongKiemSoat ---
    private static CongKiemSoatModel ReadCong(IDataRecord rd) => new()
    {
        MaCong = StrReq(rd, "MaCong"),
        TenCong = StrReq(rd, "TenCong"),
        HuongLan = Byte(rd, "HuongLan"),
        DiaChiLuonCamera = StrReq(rd, "DiaChiLuonCamera"),
        TrangThaiHoatDong = Byte(rd, "TrangThaiHoatDong"),
        MaKhuVuc = StrReq(rd, "MaKhuVuc"),
        TenKhuVuc = Str(rd, "TenKhuVuc")
    };

    private static void BindCong(SqlCommand c, CongKiemSoatModel m)
    {
        c.Parameters.AddWithValue("@MaCong", m.MaCong.Trim());
        c.Parameters.AddWithValue("@TenCong", m.TenCong.Trim());
        c.Parameters.AddWithValue("@HuongLan", m.HuongLan);
        c.Parameters.AddWithValue("@DiaChiLuonCamera", m.DiaChiLuonCamera.Trim());
        c.Parameters.AddWithValue("@TrangThaiHoatDong", m.TrangThaiHoatDong);
        c.Parameters.AddWithValue("@MaKhuVuc", m.MaKhuVuc.Trim());
    }

    public Task<List<CongKiemSoatModel>> GetCongKiemSoatsAsync() => ListSpAsync("CongKiemSoat_DS", ReadCong);
    public Task<CongKiemSoatModel?> GetCongKiemSoatAsync(string id) => OneSpAsync("CongKiemSoat_CT", "@MaCong", id, ReadCong);
    public Task CreateCongKiemSoatAsync(CongKiemSoatModel m) => ExecSpAsync("CongKiemSoat_Them", c => BindCong(c, m));
    public Task UpdateCongKiemSoatAsync(CongKiemSoatModel m) => ExecSpAsync("CongKiemSoat_Sua", c => BindCong(c, m));
    public Task DeleteCongKiemSoatAsync(string id) => ExecSpAsync("CongKiemSoat_Xoa", c => c.Parameters.AddWithValue("@MaCong", id));

    // --- NhanVien ---
    private static void BindNv(SqlCommand c, NhanVienModel m)
    {
        c.Parameters.AddWithValue("@MaNV", m.MaNV.Trim());
        c.Parameters.AddWithValue("@HoTen", m.HoTen.Trim());
        c.Parameters.AddWithValue("@DienThoai", m.DienThoai.Trim());
        c.Parameters.AddWithValue("@Email", string.IsNullOrWhiteSpace(m.Email) ? DBNull.Value : m.Email.Trim());
        c.Parameters.AddWithValue("@TenDangNhap", m.TenDangNhap.Trim());
        c.Parameters.AddWithValue("@MatKhauBam", m.MatKhauBam);
        c.Parameters.AddWithValue("@VaiTro", m.VaiTro);
        c.Parameters.AddWithValue("@TrangThaiLamViec", m.TrangThaiLamViec);
    }

    public Task<List<NhanVienModel>> GetNhanViensAsync() => ListSpAsync("NhanVien_DS", ReadNv);
    public Task<NhanVienModel?> GetNhanVienAsync(string id) => OneSpAsync("NhanVien_CT", "@MaNV", id, ReadNv);

    public Task CreateNhanVienAsync(NhanVienModel m)
    {
        m.MatKhauBam = Sha256Hex(m.MatKhauMoi ?? string.Empty);
        return ExecSpAsync("NhanVien_Them", c => BindNv(c, m));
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
        await ExecSpAsync("NhanVien_Sua", c => BindNv(c, m));
    }

    public Task DeleteNhanVienAsync(string id) => ExecSpAsync("NhanVien_Xoa", c => c.Parameters.AddWithValue("@MaNV", id));
}
