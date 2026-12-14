using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class KhuVucBaiXesController : Controller
{
    private readonly AlprSqlRepository _repo;

    public KhuVucBaiXesController(AlprSqlRepository repo) => _repo = repo;

    private static string Vi(SqlException ex) => ex.Number switch
    {
        547 => "Vi phạm ràng buộc (CHECK/khóa ngoại): dữ liệu không hợp lệ hoặc bản ghi đang được tham chiếu ở bảng khác. " + ex.Message,
        2627 or 2601 => "Trùng dữ liệu duy nhất (khóa chính hoặc cột UNIQUE đã tồn tại). " + ex.Message,
        _ => ex.Message
    };

    private Task FillListsAsync(KhuVucBaiXeModel m)
    {
        ViewBag.TrangThai = new SelectList(KhuVucBaiXeModel.TrangThaiItems(), "Value", "Text", m.TrangThaiKhuVuc.ToString());
        return Task.CompletedTask;
    }

    public async Task<IActionResult> Index()
    {
        try { return View(await _repo.GetKhuVucBaiXesAsync()); }
        catch (SqlException ex) { ViewBag.Error = Vi(ex); return View(new List<KhuVucBaiXeModel>()); }
    }

    [HttpGet]
    public async Task<IActionResult> Create()
    {
        var m = new KhuVucBaiXeModel();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(KhuVucBaiXeModel m)
    {
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.CreateKhuVucBaiXeAsync(m);
                TempData["Success"] = "Đã thêm khu vực bãi xe: " + m.MaKhuVuc;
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
        var m = await _repo.GetKhuVucBaiXeAsync(id);
        if (m is null) return NotFound();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(string id, KhuVucBaiXeModel m)
    {
        m.MaKhuVuc = id;
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.UpdateKhuVucBaiXeAsync(m);
                TempData["Success"] = "Đã cập nhật khu vực bãi xe: " + id;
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
        var m = await _repo.GetKhuVucBaiXeAsync(id);
        return m is null ? NotFound() : View(m);
    }

    [HttpPost, ActionName("Delete"), ValidateAntiForgeryToken]
    public async Task<IActionResult> DeleteConfirmed(string id)
    {
        try
        {
            await _repo.DeleteKhuVucBaiXeAsync(id);
            TempData["Success"] = "Đã xóa khu vực bãi xe: " + id;
            return RedirectToAction(nameof(Index));
        }
        catch (SqlException ex)
        {
            ViewBag.Error = Vi(ex);
            var m = await _repo.GetKhuVucBaiXeAsync(id);
            return m is null ? NotFound() : View(m);
        }
    }
}