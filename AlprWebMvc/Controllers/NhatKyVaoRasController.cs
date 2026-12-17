using System.Globalization;
using System.Text;
using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,Guard,SecuritySupervisor")]
public class NhatKyVaoRasController : Controller
{
    private readonly AlprSqlRepository _repo;

    public NhatKyVaoRasController(AlprSqlRepository repo)
    {
        _repo = repo;
    }

    [HttpGet]
    public async Task<IActionResult> Index(
        string? tuKhoaBienSo,
        DateTime? tuThoiGian,
        DateTime? denThoiGian,
        byte? huongVaoRa,
        byte? loaiNhienLieu,
        byte? coCanhBao,
        string? maKhuVuc,
        bool batTimMoLevenshtein = false,
        byte nguongKhoangCach = 2)
    {
        var vm = new LogSearchPageViewModel
        {
            TuKhoaBienSo = tuKhoaBienSo,
            TuThoiGian = tuThoiGian,
            DenThoiGian = denThoiGian,
            HuongVaoRa = huongVaoRa,
            LoaiNhienLieu = loaiNhienLieu,
            CoCanhBao = coCanhBao,
            MaKhuVuc = maKhuVuc,
            BatTimMoLevenshtein = batTimMoLevenshtein,
            NguongKhoangCach = nguongKhoangCach,
            Areas = await _repo.GetAreasAsync(),
            Logs = await _repo.SearchLogsAsync(
                tuKhoaBienSo, huongVaoRa, loaiNhienLieu, coCanhBao, maKhuVuc,
                batTimMoLevenshtein, nguongKhoangCach, tuThoiGian, denThoiGian)
        };
        return View(vm);
    }

    [HttpGet]
    [Authorize(Roles = "Admin,SecuritySupervisor")]
    public async Task<IActionResult> ExportCsv(
        string? tuKhoaBienSo,
        DateTime? tuThoiGian,
        DateTime? denThoiGian,
        byte? huongVaoRa,
        byte? loaiNhienLieu,
        byte? coCanhBao,
        string? maKhuVuc,
        bool batTimMoLevenshtein = false,
        byte nguongKhoangCach = 2)
    {
        var logs = await _repo.SearchLogsAsync(
            tuKhoaBienSo, huongVaoRa, loaiNhienLieu, coCanhBao, maKhuVuc,
            batTimMoLevenshtein, nguongKhoangCach, tuThoiGian, denThoiGian);

        var sb = new StringBuilder();
        sb.AppendLine("Mã nhật ký,Thời gian qua cổng,Cổng kiểm soát,Khu vực,Hướng,OCR gốc,Sau FSM,Biển số chính thức,Khoảng cách Levenshtein,Độ tin cậy (%),Độ trễ (ms),Loại phương tiện,Nhiên liệu,Màu xe,Nhân viên trực,Đã sửa tay,Mã cảnh báo");
        foreach (var r in logs)
        {
            sb.Append(r.MaNhatKy).Append(',')
              .Append(EscapeCsv(r.ThoiGianQuaCong.ToString("dd/MM/yyyy HH:mm:ss"))).Append(',')
              .Append(EscapeCsv(r.TenCong)).Append(',')
              .Append(EscapeCsv(r.TenKhuVuc)).Append(',')
              .Append(EscapeCsv(r.TenHuong)).Append(',')
              .Append(EscapeCsv(r.BienSoOCRGoc)).Append(',')
              .Append(EscapeCsv(r.BienSoHauXuLy)).Append(',')
              .Append(EscapeCsv(r.BienSoChinhThuc)).Append(',')
              .Append(r.KhoangCachLevenshtein?.ToString() ?? string.Empty).Append(',')
              .Append(r.DoTinCayOCR.ToString(CultureInfo.InvariantCulture)).Append(',')
              .Append(r.DoTreXuLyMs).Append(',')
              .Append(EscapeCsv(r.TenLoaiPT)).Append(',')
              .Append(EscapeCsv(r.NhienLieu)).Append(',')
              .Append(EscapeCsv(r.MauXeNhanDien)).Append(',')
              .Append(EscapeCsv(r.NhanVienTruc)).Append(',')
              .Append(r.DaSuaTay ? "Có" : "Không").Append(',')
              .Append(r.CoCanhBao)
              .AppendLine();
        }

        var preamble = Encoding.UTF8.GetPreamble();
        var body = Encoding.UTF8.GetBytes(sb.ToString());
        var bytes = new byte[preamble.Length + body.Length];
        Buffer.BlockCopy(preamble, 0, bytes, 0, preamble.Length);
        Buffer.BlockCopy(body, 0, bytes, preamble.Length, body.Length);

        return File(bytes, "text/csv; charset=utf-8", $"NhatKyVaoRa_{DateTime.Now:yyyyMMdd_HHmm}.csv");
    }

    private static string EscapeCsv(string? value)
    {
        if (string.IsNullOrEmpty(value))
        {
            return string.Empty;
        }
        if (value.Contains(',') || value.Contains('"') || value.Contains('\r') || value.Contains('\n'))
        {
            return $"\"{value.Replace("\"", "\"\"")}\"";
        }
        return value;
    }

    [HttpGet]
    [Authorize(Roles = "Admin,SecuritySupervisor")]
    public async Task<IActionResult> AuditLog()
    {
        var rows = await _repo.GetAuditLogsAsync();
        return View(rows);
    }

    [HttpGet]
    public async Task<IActionResult> DetailsJson(long id)
    {
        var detail = await _repo.GetLogDetailWithAuditAsync(id);
        if (detail == null)
        {
            return NotFound();
        }
        return Json(detail);
    }
}