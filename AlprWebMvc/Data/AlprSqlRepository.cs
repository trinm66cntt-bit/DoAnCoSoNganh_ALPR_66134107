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
        string? maKhuVuc = null)
    {
        var list = new List<LogRowViewModel>();
        await using var conn = new SqlConnection(_connStr);
        await using var cmd = new SqlCommand("sp_TraCuuNhatKyDaNang", conn)
        {
            CommandType = CommandType.StoredProcedure
        };
        cmd.Parameters.AddWithValue("@TuKhoaBienSo", string.IsNullOrWhiteSpace(tuKhoaBienSo) ? DBNull.Value : tuKhoaBienSo.Trim());
        cmd.Parameters.AddWithValue("@TuNgay", DBNull.Value);
        cmd.Parameters.AddWithValue("@DenNgay", DBNull.Value);
        cmd.Parameters.AddWithValue("@HuongVaoRa", (object?)huongVaoRa ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@LoaiNhienLieu", (object?)loaiNhienLieu ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@CoCanhBao", (object?)coCanhBao ?? DBNull.Value);
        cmd.Parameters.AddWithValue("@MaKhuVuc", string.IsNullOrWhiteSpace(maKhuVuc) ? DBNull.Value : maKhuVuc.Trim());

        await conn.OpenAsync();
        await using var rd = await cmd.ExecuteReaderAsync();
        while (await rd.ReadAsync())
        {
            list.Add(new LogRowViewModel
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
                DuongDanAnhBienSo = rd.IsDBNull(rd.GetOrdinal("DuongDanAnhBienSo")) ? null : rd.GetString(rd.GetOrdinal("DuongDanAnhBienSo"))
            });
        }
        return list;
    }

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
}