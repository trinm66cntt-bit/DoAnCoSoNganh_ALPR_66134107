using AlprWebMvc.Data;
using AlprWebMvc.Models;
using AlprWebMvc.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,Guard,SecuritySupervisor")]
public class GateMonitorController : Controller
{
    private readonly AlprSqlRepository _repo;
    private readonly AlprAiClient _ai;
    private readonly IWebHostEnvironment _env;

    public GateMonitorController(AlprSqlRepository repo, AlprAiClient ai, IWebHostEnvironment env)
    {
        _repo = repo;
        _ai = ai;
        _env = env;
    }

    private string CurrentMaNv() =>
        User.FindFirst(System.Security.Claims.ClaimTypes.NameIdentifier)?.Value ?? "NV02";

    private async Task<GateMonitorPageViewModel> BuildBaseViewModelAsync()
    {
        var gates = await _repo.GetGatesAsync();
        var active = await _repo.GetActiveParkingPlatesAsync();
        var logs = await _repo.SearchLogsAsync();
        var aiOnline = await _ai.CheckHealthAsync();
        return new GateMonitorPageViewModel
        {
            AiOnline = aiOnline,
            Gates = gates,
            ActiveVehicleCount = active.Count,
            RecentLogs = logs.Take(8).ToList()
        };
    }

    [HttpGet]
    public async Task<IActionResult> Index()
    {
        var vm = await BuildBaseViewModelAsync();
        vm.StatusMessage = TempData["StatusMessage"] as string;
        vm.ErrorMessage = TempData["ErrorMessage"] as string;
        return View(vm);
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> RecognizeUpload(
        IFormFile? plateImage,
        string maCong = "CONG01",
        byte huongVaoRa = 1,
        byte loaiNhienLieu = 1,
        string maNvTruc = "NV02",
        bool enablePreprocess = true,
        bool enableFsm = true)
    {
        var vm = await BuildBaseViewModelAsync();
        vm.SelectedMaCong = maCong;
        vm.SelectedHuongVaoRa = huongVaoRa;
        vm.SelectedLoaiNhienLieu = loaiNhienLieu;
        maNvTruc = CurrentMaNv();
        vm.SelectedMaNVTruc = maNvTruc;
        vm.EnablePreprocess = enablePreprocess;
        vm.EnableFsm = enableFsm;

        if (plateImage == null || plateImage.Length == 0)
        {
            vm.ErrorMessage = "Vui long chon tep anh bien so (.jpg, .png) de kiem thu.";
            return View("Index", vm);
        }

        try
        {
            var activePlates = await _repo.GetActiveParkingPlatesAsync();
            await using var stream = plateImage.OpenReadStream();
            var aiRes = await _ai.RecognizeAsync(
                stream,
                plateImage.FileName,
                plateImage.ContentType,
                maCong,
                huongVaoRa,
                enablePreprocess,
                enableFsm,
                activePlates);

            // Save JPEG snapshots under wwwroot/uploads/plates/YYYY/MM/DD/ (no BLOB in SQL Server)
            var now = DateTime.Now;
            var relDir = $"/uploads/plates/{now:yyyy}/{now:MM}/{now:dd}";
            var absDir = Path.Combine(_env.WebRootPath, "uploads", "plates", now.ToString("yyyy"), now.ToString("MM"), now.ToString("dd"));
            Directory.CreateDirectory(absDir);

            var stamp = $"{now:HHmmss}_{Guid.NewGuid().ToString("N")[..6]}";
            var fullUrl = $"{relDir}/{stamp}_full.jpg";
            string? cropUrl = null;

            if (!string.IsNullOrEmpty(aiRes.AnnotatedImageBase64))
            {
                await System.IO.File.WriteAllBytesAsync(
                    Path.Combine(absDir, $"{stamp}_full.jpg"),
                    Convert.FromBase64String(aiRes.AnnotatedImageBase64));
            }
            else
            {
                await using var fs = System.IO.File.Create(Path.Combine(absDir, $"{stamp}_full.jpg"));
                await plateImage.CopyToAsync(fs);
            }

            if (!string.IsNullOrEmpty(aiRes.CropImageBase64))
            {
                cropUrl = $"{relDir}/{stamp}_plate.jpg";
                await System.IO.File.WriteAllBytesAsync(
                    Path.Combine(absDir, $"{stamp}_plate.jpg"),
                    Convert.FromBase64String(aiRes.CropImageBase64));
            }

            var effectiveFuel = loaiNhienLieu == 2 ? (byte)2 : aiRes.FuelType;
            var officialPlate = aiRes.Detected && !string.IsNullOrWhiteSpace(aiRes.FinalPlate)
                ? aiRes.FinalPlate
                : "NOPLATE-CHECK";

            var dbRes = await _repo.RecordAndMatchGateEventAsync(
                maCong: maCong,
                huongVaoRa: huongVaoRa,
                bienSoOcrGoc: string.IsNullOrWhiteSpace(aiRes.RawOcr) ? null : aiRes.RawOcr,
                bienSoHauXuLy: string.IsNullOrWhiteSpace(aiRes.PostProcessedPlate) ? officialPlate : aiRes.PostProcessedPlate,
                bienSoChinhThuc: officialPlate,
                doTinCayOcr: aiRes.Confidence,
                dieuKienAnh: aiRes.ImageCondition,
                doTreXuLyMs: (short)Math.Clamp(aiRes.LatencyMs, 0, short.MaxValue),
                maLoaiPt: aiRes.VehicleTypeCode,
                loaiNhienLieu: effectiveFuel,
                mauXeNhanDien: aiRes.DominantColor,
                duongDanAnhToanCanh: fullUrl,
                duongDanAnhBienSo: cropUrl,
                maNvTruc: maNvTruc);

            vm.LastAiResult = aiRes;
            vm.LastDbResult = dbRes;
            vm.SavedFullImageUrl = fullUrl;
            vm.SavedCropImageUrl = cropUrl;
            vm.AiOnline = true;
            vm.ActiveVehicleCount = (await _repo.GetActiveParkingPlatesAsync()).Count;
            vm.RecentLogs = (await _repo.SearchLogsAsync()).Take(8).ToList();
            vm.StatusMessage = $"Da ghi luot #{dbRes.MaNhatKyMoi} vao DB_NhanDienBienSo (sp_GhiNhanVaDoiSanhVaoRa).";
        }
        catch (SqlException sqlEx)
        {
            vm.ErrorMessage = $"Loi SQL Server / Trigger: {sqlEx.Message}";
        }
        catch (Exception ex)
        {
            vm.ErrorMessage = $"Khong the xu ly anh: {ex.Message}";
        }

        return View("Index", vm);
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> QuickManualEdit(
        long maNhatKy,
        string bienSoMoi,
        string lyDoSua = "Bun mo / OCR nham ky tu",
        byte thoiGianThaoTacGiay = 2,
        string maNvSua = "NV02")
    {
        if (maNhatKy <= 0 || string.IsNullOrWhiteSpace(bienSoMoi) || bienSoMoi.Trim().Length < 5)
        {
            TempData["ErrorMessage"] = "Bien so sua tay phai co it nhat 5 ky tu.";
            return RedirectToAction(nameof(Index));
        }

        try
        {
            await _repo.ManualEditPlateAsync(maNhatKy, bienSoMoi, lyDoSua, thoiGianThaoTacGiay, CurrentMaNv());
            TempData["StatusMessage"] = $"Da luu sua tay luot #{maNhatKy} -> {bienSoMoi.Trim().ToUpperInvariant()} & ghi vet Audit Log (LichSuSuaBienSo).";
        }
        catch (SqlException sqlEx)
        {
            TempData["ErrorMessage"] = $"SQL Trigger / Constraint: {sqlEx.Message}";
        }

        return RedirectToAction(nameof(Index));
    }
}