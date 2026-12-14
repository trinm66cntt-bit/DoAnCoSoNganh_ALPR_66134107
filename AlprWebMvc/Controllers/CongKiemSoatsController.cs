using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class CongKiemSoatsController : Controller
{
    private readonly AlprSqlRepository _repo;

    public CongKiemSoatsController(AlprSqlRepository repo) => _repo = repo;

    private static string Vi(SqlException ex) => ex.Number switch
    {
        547 => "Vi phạm ràng buộc (CHECK/khóa ngoại): dữ liệu không hợp lệ hoặc bản ghi đang được tham chiếu ở bảng khác. " + ex.Message,
        2627 or 2601 => "Trùng dữ liệu duy nhất (khóa chính hoặc cột UNIQUE đã tồn tại). " + ex.Message,
        _ => ex.Message
    };

    private async Task FillListsAsync(CongKiemSoatModel m)
    {
        var kv = (await _repo.GetKhuVucBaiXesAsync()).Select(k => new { k.MaKhuVuc, Ten = $"{k.MaKhuVuc} - {k.TenKhuVuc}" });
        ViewBag.KhuVuc = new SelectList(kv, "MaKhuVuc", "Ten", m.MaKhuVuc);
        ViewBag.Huong = new SelectList(CongKiemSoatModel.HuongItems(), "Value", "Text", m.HuongLan.ToString());
        ViewBag.TrangThai = new SelectList(CongKiemSoatModel.TrangThaiItems(), "Value", "Text", m.TrangThaiHoatDong.ToString());
    }

    public async Task<IActionResult> Index()
    {
        try { return View(await _repo.GetCongKiemSoatsAsync()); }
        catch (SqlException ex) { ViewBag.Error = Vi(ex); return View(new List<CongKiemSoatModel>()); }
    }

    [HttpGet]
    public async Task<IActionResult> Create()
    {
        var m = new CongKiemSoatModel();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(CongKiemSoatModel m)
    {
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.CreateCongKiemSoatAsync(m);
                TempData["Success"] = "Đã thêm cổng kiểm soát: " + m.MaCong;
                return RedirectToAction(nameof(Index));
            }
            catch (SqlException ex) { ViewBag.Error = Vi(ex); }
        }
        await FillListsAsync(m);
        return View(m);
    }

    [HttpGet]
    public async Task<IActionResult> Edit(string id)
    {
        var m = await _repo.GetCongKiemSoatAsync(id);
        if (m is null) return NotFound();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(string id, CongKiemSoatModel m)
    {
        m.MaCong = id;
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.UpdateCongKiemSoatAsync(m);
                TempData["Success"] = "Đã cập nhật cổng kiểm soát: " + id;
                return RedirectToAction(nameof(Index));
            }
            catch (SqlException ex) { ViewBag.Error = Vi(ex); }
            catch (InvalidOperationException ex) { ViewBag.Error = ex.Message; }
        }
        await FillListsAsync(m);
        return View(m);
    }

    [HttpGet]
    public async Task<IActionResult> Delete(string id)
    {
        var m = await _repo.GetCongKiemSoatAsync(id);
        return m is null ? NotFound() : View(m);
    }

    [HttpPost, ActionName("Delete"), ValidateAntiForgeryToken]
    public async Task<IActionResult> DeleteConfirmed(string id)
    {
        try
        {
            await _repo.DeleteCongKiemSoatAsync(id);
            TempData["Success"] = "Đã xóa cổng kiểm soát: " + id;
            return RedirectToAction(nameof(Index));
        }
        catch (SqlException ex)
        {
            ViewBag.Error = Vi(ex);
            var m = await _repo.GetCongKiemSoatAsync(id);
            return m is null ? NotFound() : View(m);
        }
    }
}