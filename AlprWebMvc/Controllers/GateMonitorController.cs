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
            vm.ErrorMessage = "Vui lòng chọn tệp ảnh (.jpg, .png) hoặc video (.mp4, .avi, .mov) để kiểm thử.";
            return View("Index", vm);
        }

        try
        {
            var activePlates = await _repo.GetActiveParkingPlatesAsync();
            var now = DateTime.Now;
            var relDir = $"/uploads/plates/{now:yyyy}/{now:MM}/{now:dd}";
            var absDir = Path.Combine(_env.WebRootPath, "uploads", "plates", now.ToString("yyyy"), now.ToString("MM"), now.ToString("dd"));
            Directory.CreateDirectory(absDir);

            var safeFileName = plateImage.FileName ?? "upload.dat";
            var safeContentType = plateImage.ContentType ?? "application/octet-stream";
            var ext = Path.GetExtension(safeFileName).ToLowerInvariant();
            var isVideo = ext is ".mp4" or ".avi" or ".mov"
                          || safeContentType.StartsWith("video/", StringComparison.OrdinalIgnoreCase);

            if (isVideo)
            {
                await using var vStream = plateImage.OpenReadStream();
                var vidRes = await _ai.RecognizeVideoAsync(
                    vStream,
                    safeFileName,
                    safeContentType,
                    maCong,
                    huongVaoRa,
                    enablePreprocess,
                    enableFsm,
                    activePlates);

                vm.IsVideoUpload = true;
                vm.VideoTotalFrames = vidRes.TotalVideoFrames;
                vm.VideoSampledFrames = vidRes.SampledFrames;
                vm.VideoDetectedFrames = vidRes.DetectedFrames;
                vm.VideoDeduplicatedTurns = vidRes.DeduplicatedCount;
                vm.VideoLatencyMs = vidRes.LatencyMs;
                vm.AiOnline = true;

                if (vidRes.Events.Count == 0)
                {
                    if (!string.IsNullOrEmpty(vidRes.BestAnnotatedImageBase64))
                    {
                        var stampEmpty = $"{now:HHmmss}_{Guid.NewGuid().ToString("N")[..6]}";
                        await System.IO.File.WriteAllBytesAsync(
                            Path.Combine(absDir, $"{stampEmpty}_full.jpg"),
                            Convert.FromBase64String(vidRes.BestAnnotatedImageBase64));
                        vm.SavedFullImageUrl = $"{relDir}/{stampEmpty}_full.jpg";
                    }
                    vm.ErrorMessage = $"Đã lấy mẫu {vidRes.SampledFrames}/{vidRes.TotalVideoFrames} khung hình (~3 FPS) nhưng chưa phát hiện biển số rõ nét.";
                    return View("Index", vm);
                }

                foreach (var ev in vidRes.Events)
                {
                    var evStamp = $"{now:HHmmss}_{Guid.NewGuid().ToString("N")[..6]}";
                    var evFullUrl = $"{relDir}/{evStamp}_full.jpg";
                    string? evCropUrl = null;

                    var fullB64 = !string.IsNullOrEmpty(ev.AnnotatedImageBase64)
                        ? ev.AnnotatedImageBase64
                        : vidRes.BestAnnotatedImageBase64;
                    if (!string.IsNullOrEmpty(fullB64))
                    {
                        await System.IO.File.WriteAllBytesAsync(
                            Path.Combine(absDir, $"{evStamp}_full.jpg"),
                            Convert.FromBase64String(fullB64));
                    }

                    if (!string.IsNullOrEmpty(ev.CropImageBase64))
                    {
                        evCropUrl = $"{relDir}/{evStamp}_plate.jpg";
                        await System.IO.File.WriteAllBytesAsync(
                            Path.Combine(absDir, $"{evStamp}_plate.jpg"),
                            Convert.FromBase64String(ev.CropImageBase64));
                    }

                    var evPlate = ev.Detected && !string.IsNullOrWhiteSpace(ev.FinalPlate)
                        ? ev.FinalPlate
                        : $"NOPLATE-{Guid.NewGuid().ToString("N")[..6].ToUpperInvariant()}";
                    var regEvFuel = await _repo.GetActiveRegisteredFuelTypeAsync(evPlate);
                    var evFuel = regEvFuel ?? (loaiNhienLieu == 2 ? (byte)2 : ev.FuelType);
                    vm.SelectedLoaiNhienLieu = evFuel;

                    var evDbRes = await _repo.RecordAndMatchGateEventAsync(
                        maCong: maCong,
                        huongVaoRa: huongVaoRa,
                        bienSoOcrGoc: string.IsNullOrWhiteSpace(ev.RawOcr) ? null : ev.RawOcr,
                        bienSoHauXuLy: string.IsNullOrWhiteSpace(ev.PostProcessedPlate) ? evPlate : ev.PostProcessedPlate,
                        bienSoChinhThuc: evPlate,
                        doTinCayOcr: ev.Confidence,
                        dieuKienAnh: ev.ImageCondition,
                        doTreXuLyMs: (short)Math.Clamp(ev.LatencyMs, 0, short.MaxValue),
                        maLoaiPt: ev.VehicleTypeCode,
                        loaiNhienLieu: evFuel,
                        mauXeNhanDien: ev.DominantColor,
                        duongDanAnhToanCanh: evFullUrl,
                        duongDanAnhBienSo: evCropUrl,
                        maNvTruc: maNvTruc);

                    vm.VideoTurnResults.Add((ev, evDbRes));
                    vm.LastAiResult = ev;
                    vm.LastDbResult = evDbRes;
                    vm.SavedFullImageUrl = evFullUrl;
                    vm.SavedCropImageUrl = evCropUrl;
                }

                vm.ActiveVehicleCount = (await _repo.GetActiveParkingPlatesAsync()).Count;
                vm.RecentLogs = (await _repo.SearchLogsAsync()).Take(8).ToList();
                vm.StatusMessage = $"Xử lý video kết thúc: Lấy mẫu {vidRes.SampledFrames}/{vidRes.TotalVideoFrames} khung (~3 FPS), gộp trùng Cooldown còn {vidRes.DeduplicatedCount} lượt xe và lưu vào DB_NhanDienBienSo (sp_GhiNhanVaDoiSanhVaoRa).";
                return View("Index", vm);
            }

            await using var stream = plateImage.OpenReadStream();
            var aiRes = await _ai.RecognizeAsync(
                stream,
                safeFileName,
                safeContentType,
                maCong,
                huongVaoRa,
                enablePreprocess,
                enableFsm,
                activePlates);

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

            var officialPlate = aiRes.Detected && !string.IsNullOrWhiteSpace(aiRes.FinalPlate)
                ? aiRes.FinalPlate
                : $"NOPLATE-{Guid.NewGuid().ToString("N")[..6].ToUpperInvariant()}";
            var regFuel = await _repo.GetActiveRegisteredFuelTypeAsync(officialPlate);
            var effectiveFuel = regFuel ?? (loaiNhienLieu == 2 ? (byte)2 : aiRes.FuelType);
            vm.SelectedLoaiNhienLieu = effectiveFuel;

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
            vm.StatusMessage = $"Đã ghi lượt #{dbRes.MaNhatKyMoi} vào DB_NhanDienBienSo (sp_GhiNhanVaDoiSanhVaoRa).";
        }
        catch (SqlException sqlEx)
        {
            vm.ErrorMessage = $"Lỗi SQL Server / Trigger: {sqlEx.Message}";
        }
        catch (Exception ex)
        {
            vm.ErrorMessage = $"Không thể xử lý tệp tải lên: {ex.Message}";
        }

        return View("Index", vm);
    }

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> QuickManualEdit(
        long maNhatKy,
        string bienSoMoi,
        string lyDoSua = "Bùn mờ / OCR nhầm ký tự",
        byte thoiGianThaoTacGiay = 2,
        string maNvSua = "NV02")
    {
        if (maNhatKy <= 0 || string.IsNullOrWhiteSpace(bienSoMoi) || bienSoMoi.Trim().Length < 5)
        {
            TempData["ErrorMessage"] = "Biển số sửa tay phải có ít nhất 5 ký tự.";
            return RedirectToAction(nameof(Index));
        }

        try
        {
            await _repo.ManualEditPlateAsync(maNhatKy, bienSoMoi, lyDoSua, thoiGianThaoTacGiay, CurrentMaNv());
            TempData["StatusMessage"] = $"Đã lưu sửa tay lượt #{maNhatKy} -> {bienSoMoi.Trim().ToUpperInvariant()} và ghi vết Audit Log (LichSuSuaBienSo).";
        }
        catch (SqlException sqlEx)
        {
            TempData["ErrorMessage"] = $"SQL Trigger / Constraint: {sqlEx.Message}";
        }

        return RedirectToAction(nameof(Index));
    }
}