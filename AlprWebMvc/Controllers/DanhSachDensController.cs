using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class DanhSachDensController : Controller
{
    private readonly AlprSqlRepository _repo;

    public DanhSachDensController(AlprSqlRepository repo) => _repo = repo;

    private async Task FillListsAsync(DanhSachDenModel? m = null)
    {
        var staff = (await _repo.GetStaffAsync()).Select(s => new { s.MaNV, Ten = $"{s.MaNV} - {s.HoTen}" });
        ViewBag.MaNVTao = new SelectList(staff, "MaNV", "Ten", m?.MaNVTao);
        ViewBag.MucDo = new SelectList(DanhSachDenModel.MucDoItems(), "Value", "Text", m?.MucDoCanhBao.ToString());
    }

    public async Task<IActionResult> Index()
    {
        try { return View(await _repo.GetDanhSachDensAsync()); }
        catch (SqlException ex) { ViewBag.Error = ex.Message; return View(new List<DanhSachDenModel>()); }
    }

    [HttpGet]
    public async Task<IActionResult> Create()
    {
        var m = new DanhSachDenModel();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(DanhSachDenModel m)
    {
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.CreateDanhSachDenAsync(m);
                TempData["Success"] = "Đã thêm biển số vào danh sách đen: " + m.BienSoCanhBao.ToUpperInvariant();
                return RedirectToAction(nameof(Index));
            }
            catch (SqlException ex) { ViewBag.Error = ex.Message; }
        }
        await FillListsAsync(m);
        return View(m);
    }

    [HttpGet]
    public async Task<IActionResult> Edit(int id)
    {
        var m = await _repo.GetDanhSachDenAsync(id);
        if (m is null) return NotFound();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(int id, DanhSachDenModel m)
    {
        m.MaDSDen = id;
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.UpdateDanhSachDenAsync(m);
                TempData["Success"] = "Đã cập nhật mục danh sách đen #" + id;
                return RedirectToAction(nameof(Index));
            }
            catch (SqlException ex) { ViewBag.Error = ex.Message; }
        }
        await FillListsAsync(m);
        return View(m);
    }

    [HttpGet]
    public async Task<IActionResult> Delete(int id)
    {
        var m = await _repo.GetDanhSachDenAsync(id);
        return m is null ? NotFound() : View(m);
    }

    [HttpPost, ActionName("Delete"), ValidateAntiForgeryToken]
    public async Task<IActionResult> DeleteConfirmed(int id)
    {
        try
        {
            await _repo.DeleteDanhSachDenAsync(id);
            TempData["Success"] = "Đã xóa mục danh sách đen #" + id;
            return RedirectToAction(nameof(Index));
        }
        catch (SqlException ex)
        {
            ViewBag.Error = ex.Message;
            var m = await _repo.GetDanhSachDenAsync(id);
            return m is null ? NotFound() : View(m);
        }
    }
}