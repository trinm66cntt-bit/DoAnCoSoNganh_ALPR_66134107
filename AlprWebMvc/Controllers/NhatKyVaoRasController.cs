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
        byte? huongVaoRa,
        byte? loaiNhienLieu,
        byte? coCanhBao,
        string? maKhuVuc)
    {
        var vm = new LogSearchPageViewModel
        {
            TuKhoaBienSo = tuKhoaBienSo,
            HuongVaoRa = huongVaoRa,
            LoaiNhienLieu = loaiNhienLieu,
            CoCanhBao = coCanhBao,
            MaKhuVuc = maKhuVuc,
            Areas = await _repo.GetAreasAsync(),
            Logs = await _repo.SearchLogsAsync(tuKhoaBienSo, huongVaoRa, loaiNhienLieu, coCanhBao, maKhuVuc)
        };
        return View(vm);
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