using AlprWebMvc.Data;
using AlprWebMvc.Models;
using AlprWebMvc.Services;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class OcrBenchmarkController : Controller
{
    private readonly AlprSqlRepository _repo;
    private readonly AlprAiClient _ai;

    public OcrBenchmarkController(AlprSqlRepository repo, AlprAiClient ai)
    {
        _repo = repo;
        _ai = ai;
    }

    private static List<ConfusionPairRow> Pairs() => new()
    {
        new() { Pair = "0 ↔ O / D / Q", Nguyenhan = "Hình dạng tròn kín tương tự, nhất là khi ảnh mờ hoặc chói", BienPhapKhacPhuc = "FSM TT58: vị trí số/chữ cố định theo định dạng biển (vd. 51F-123.45)" },
        new() { Pair = "8 ↔ B", Nguyenhan = "Hai vòng kín, nét cong giống nhau khi ảnh nhiễu", BienPhapKhacPhuc = "Ép ký tự theo vị trí số/chữ + Levenshtein DP với danh sách xe đang trong bãi" },
        new() { Pair = "V ↔ Y", Nguyenhan = "Nét chéo hội tụ, mất nét dọc khi thiếu sáng", BienPhapKhacPhuc = "Hậu xử lý theo series biển hợp lệ (TT24/2023)" },
        new() { Pair = "5 ↔ S", Nguyenhan = "Đường cong tương tự khi ảnh nghiêng", BienPhapKhacPhuc = "Ràng buộc theo ngữ pháp biển số VN" },
        new() { Pair = "3 ↔ 8", Nguyenhan = "Nét hở bên trái bị nhiễu thành khép kín", BienPhapKhacPhuc = "Gợi ý xấp xỉ Levenshtein (d <= 2) từ xe đang đỗ kết hợp hậu kiểm sửa tay" },
    };

    private async Task<OcrBenchmarkPageViewModel> BuildAsync(bool pre, bool fsm, bool mask, AiBenchmarkResponse? result, string? error)
    {
        var vm = new OcrBenchmarkPageViewModel
        {
            EnablePreprocess = pre,
            EnableFsm = fsm,
            MaskPlates = mask,
            Result = result,
            ErrorMessage = error,
            ConfusionPairs = Pairs(),
            AiOnline = await _ai.CheckHealthAsync()
        };
        try { vm.OcrStats = await _repo.GetOcrStatsAsync(); }
        catch (Exception ex) { vm.ErrorMessage = (vm.ErrorMessage is null ? "" : vm.ErrorMessage + " | ") + "SQL: " + ex.Message; }
        return vm;
    }

    [HttpGet]
    public async Task<IActionResult> Index() => View(await BuildAsync(true, true, true, null, null));

    [HttpPost]
    [ValidateAntiForgeryToken]
    public async Task<IActionResult> RunBatchTest(bool enablePreprocess = false, bool enableFsm = false, bool maskPlates = false)
    {
        AiBenchmarkResponse? res = null;
        string? err = null;
        try { res = await _ai.RunBenchmarkAsync(enablePreprocess, enableFsm, HttpContext.RequestAborted); }
        catch (Exception ex) { err = "Không chạy được benchmark Python AI: " + ex.Message; }
        return View("Index", await BuildAsync(enablePreprocess, enableFsm, maskPlates, res, err));
    }
}