using AlprWebMvc.Data;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace AlprWebMvc.Controllers;

[Authorize(Roles = "Admin,SecuritySupervisor")]
public class DashboardController : Controller
{
    private readonly AlprSqlRepository _repo;

    public DashboardController(AlprSqlRepository repo) => _repo = repo;

    public async Task<IActionResult> Index(DateTime? ngay, int nguongQuaTaiGio = 120)
    {
        if (nguongQuaTaiGio < 1) nguongQuaTaiGio = 120;
        try
        {
            var vm = await _repo.GetDashboardAsync(ngay, nguongQuaTaiGio, 24);
            return View(vm);
        }
        catch (Exception ex)
        {
            return View(new Models.DashboardPageViewModel
            {
                Ngay = ngay ?? DateTime.Today,
                NguongQuaTaiGio = nguongQuaTaiGio,
                ErrorMessage = ex.Message
            });
        }
    }
}