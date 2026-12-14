using AlprWebMvc.Data;
using Microsoft.AspNetCore.Mvc;

namespace AlprWebMvc.Controllers;

public class ThongKeController : Controller
{
    private readonly AlprSqlRepository _repo;

    public ThongKeController(AlprSqlRepository repo)
    {
        _repo = repo;
    }

    [HttpGet]
    public async Task<IActionResult> Index()
    {
        var vm = await _repo.GetThongKeAsync();
        return View(vm);
    }
}