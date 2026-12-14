using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.Mvc.Rendering;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class PhuongTienDangKysController : Controller
{
    private readonly AlprSqlRepository _repo;

    public PhuongTienDangKysController(AlprSqlRepository repo) => _repo = repo;

    private async Task FillListsAsync(PhuongTienDangKyModel? m = null)
    {
        var types = await _repo.GetVehicleTypesAsync();
        ViewBag.MaLoaiPT = new SelectList(types, "MaLoaiPT", "TenLoaiPT", m?.MaLoaiPT);
        ViewBag.DinhDangBien = new SelectList(PhuongTienDangKyModel.DinhDangBienItems(), "Value", "Text", m?.DinhDangBien.ToString());
        ViewBag.LoaiNhienLieu = new SelectList(PhuongTienDangKyModel.NhienLieuItems(), "Value", "Text", m?.LoaiNhienLieu.ToString());
        ViewBag.TrangThaiDangKy = new SelectList(PhuongTienDangKyModel.TrangThaiItems(), "Value", "Text", m?.TrangThaiDangKy.ToString());
    }

    public async Task<IActionResult> Index()
    {
        try { return View(await _repo.GetPhuongTienDangKysAsync()); }
        catch (SqlException ex) { ViewBag.Error = ex.Message; return View(new List<PhuongTienDangKyModel>()); }
    }

    [HttpGet]
    public async Task<IActionResult> Create()
    {
        var m = new PhuongTienDangKyModel();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Create(PhuongTienDangKyModel m)
    {
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.CreatePhuongTienDangKyAsync(m);
                TempData["Success"] = "Đã thêm xe đăng ký " + m.BienSoDangKy.ToUpperInvariant();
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
        var m = await _repo.GetPhuongTienDangKyAsync(id);
        if (m is null) return NotFound();
        await FillListsAsync(m);
        return View(m);
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Edit(int id, PhuongTienDangKyModel m)
    {
        m.MaPT = id;
        if (ModelState.IsValid)
        {
            try
            {
                await _repo.UpdatePhuongTienDangKyAsync(m);
                TempData["Success"] = "Đã cập nhật xe đăng ký #" + id;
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
        var m = await _repo.GetPhuongTienDangKyAsync(id);
        return m is null ? NotFound() : View(m);
    }

    [HttpPost, ActionName("Delete"), ValidateAntiForgeryToken]
    public async Task<IActionResult> DeleteConfirmed(int id)
    {
        try
        {
            await _repo.DeletePhuongTienDangKyAsync(id);
            TempData["Success"] = "Đã xóa xe đăng ký #" + id;
            return RedirectToAction(nameof(Index));
        }
        catch (SqlException ex)
        {
            ViewBag.Error = ex.Message;
            var m = await _repo.GetPhuongTienDangKyAsync(id);
            return m is null ? NotFound() : View(m);
        }
    }
}