using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin")]
public class NhanViensController : Controller
{
    private readonly AlprSqlRepository _repo;

    public NhanViensController(AlprSqlRepository repo) => _repo = repo;

    private static string Vi(SqlException ex) => ex.Number switch
    {
        547 => "Vi phạm ràng buộc (CHECK/khóa ngoại): dữ liệu không hợp lệ hoặc bản ghi đang được tham chiếu ở bảng khác. " + ex.Message,
        2627 or 2601 => "Trùng dữ liệu duy nhất (khóa chính hoặc cột UNIQUE đã tồn tại). " + ex.Message,
        _ => ex.Message
    };

    private Task FillListsAsync(NhanVienModel m)
    {
        ViewBag.VaiTro = new SelectList(NhanVienModel.VaiTroItems(), "Value", "Text", m.VaiTro.ToString());
        return Task.CompletedTask;
    }

    public async Task<IActionResult> Index()
    {
        try { return View(await _repo.GetNhanViensAsync()); }
        catch (SqlException ex) { ViewBag.Error = Vi(ex); return View(new List<NhanVienModel>()); }
    }

    [HttpGet]
    public async Task<IActionResult> Create()
    {
        var m = new NhanVienModel();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(NhanVienModel m)
    {
        if (string.IsNullOrEmpty(m.MatKhauMoi)) ModelState.AddModelError(nameof(m.MatKhauMoi), "Nhập mật khẩu cho nhân viên mới");
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.CreateNhanVienAsync(m);
                TempData["Success"] = "Đã thêm nhân viên: " + m.MaNV;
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
        var m = await _repo.GetNhanVienAsync(id);
        if (m is null) return NotFound();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(string id, NhanVienModel m)
    {
        m.MaNV = id;
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.UpdateNhanVienAsync(m);
                TempData["Success"] = "Đã cập nhật nhân viên: " + id;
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
        var m = await _repo.GetNhanVienAsync(id);
        return m is null ? NotFound() : View(m);
    }

    [HttpPost, ActionName("Delete"), ValidateAntiForgeryToken]
    public async Task<IActionResult> DeleteConfirmed(string id)
    {
        try
        {
            await _repo.DeleteNhanVienAsync(id);
            TempData["Success"] = "Đã xóa nhân viên: " + id;
            return RedirectToAction(nameof(Index));
        }
        catch (SqlException ex)
        {
            ViewBag.Error = Vi(ex);
            var m = await _repo.GetNhanVienAsync(id);
            return m is null ? NotFound() : View(m);
        }
    }
}