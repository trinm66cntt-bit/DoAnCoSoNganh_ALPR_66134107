using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class LoaiPhuongTiensController : Controller
{
    private readonly AlprSqlRepository _repo;

    public LoaiPhuongTiensController(AlprSqlRepository repo) => _repo = repo;

    private static string Vi(SqlException ex) => ex.Number switch
    {
        547 => "Vi phạm ràng buộc (CHECK/khóa ngoại): dữ liệu không hợp lệ hoặc bản ghi đang được tham chiếu ở bảng khác. " + ex.Message,
        2627 or 2601 => "Trùng dữ liệu duy nhất (khóa chính hoặc cột UNIQUE đã tồn tại). " + ex.Message,
        _ => ex.Message
    };

    private Task FillListsAsync(LoaiPhuongTienModel m)
    {
        ViewBag.SoDong = new SelectList(LoaiPhuongTienModel.SoDongItems(), "Value", "Text", m.SoDongBienMacDinh.ToString());
        return Task.CompletedTask;
    }

    public async Task<IActionResult> Index()
    {
        try { return View(await _repo.GetLoaiPhuongTiensAsync()); }
        catch (SqlException ex) { ViewBag.Error = Vi(ex); return View(new List<LoaiPhuongTienModel>()); }
    }

    [HttpGet]
    public async Task<IActionResult> Create()
    {
        var m = new LoaiPhuongTienModel();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(LoaiPhuongTienModel m)
    {
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.CreateLoaiPhuongTienAsync(m);
                TempData["Success"] = "Đã thêm loại phương tiện: " + m.MaLoaiPT;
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
        var m = await _repo.GetLoaiPhuongTienAsync(id);
        if (m is null) return NotFound();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(string id, LoaiPhuongTienModel m)
    {
        m.MaLoaiPT = id;
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.UpdateLoaiPhuongTienAsync(m);
                TempData["Success"] = "Đã cập nhật loại phương tiện: " + id;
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
        var m = await _repo.GetLoaiPhuongTienAsync(id);
        return m is null ? NotFound() : View(m);
    }

    [HttpPost, ActionName("Delete"), ValidateAntiForgeryToken]
    public async Task<IActionResult> DeleteConfirmed(string id)
    {
        try
        {
            await _repo.DeleteLoaiPhuongTienAsync(id);
            TempData["Success"] = "Đã xóa loại phương tiện: " + id;
            return RedirectToAction(nameof(Index));
        }
        catch (SqlException ex)
        {
            ViewBag.Error = Vi(ex);
            var m = await _repo.GetLoaiPhuongTienAsync(id);
            return m is null ? NotFound() : View(m);
        }
    }
}