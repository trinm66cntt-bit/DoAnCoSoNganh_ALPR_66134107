using System.Security.Claims;
using AlprWebMvc.Data;
using AlprWebMvc.Models;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Data.SqlClient;

namespace AlprWebMvc.Controllers;

public class AccountController : Controller
{
    private readonly AlprSqlRepository _repo;

    public AccountController(AlprSqlRepository repo) => _repo = repo;

    private static string RoleName(byte v) => v switch { 1 => "Admin", 2 => "Guard", _ => "SecuritySupervisor" };

    private IActionResult RedirectByRole(string role, string? returnUrl)
    {
        if (!string.IsNullOrEmpty(returnUrl) && Url.IsLocalUrl(returnUrl)) return LocalRedirect(returnUrl);
        return role == "Guard"
            ? RedirectToAction("Index", "GateMonitor")
            : RedirectToAction("Index", "Dashboard");
    }

    [HttpGet, AllowAnonymous]
    public IActionResult Login(string? returnUrl = null)
    {
        if (User.Identity?.IsAuthenticated == true)
            return RedirectByRole(User.FindFirst(ClaimTypes.Role)?.Value ?? "Guard", returnUrl);
        return View(new LoginViewModel { ReturnUrl = returnUrl });
    }

    [HttpPost, AllowAnonymous, ValidateAntiForgeryToken]
    public async Task<IActionResult> Login(LoginViewModel vm)
    {
        if (!ModelState.IsValid) return View(vm);
        try
        {
            var hash = AlprSqlRepository.HashPassword(vm.MatKhau);
            var nv = await _repo.AuthenticateStaffAsync(vm.TenDangNhap, hash);
            if (nv is null)
            {
                ModelState.AddModelError(string.Empty, "Sai tên đăng nhập / mật khẩu hoặc tài khoản đã ngừng làm việc.");
                return View(vm);
            }

            var role = RoleName(nv.VaiTro);
            var claims = new List<Claim>
            {
                new(ClaimTypes.NameIdentifier, nv.MaNV),
                new(ClaimTypes.Name, nv.HoTen),
                new("TenDangNhap", nv.TenDangNhap),
                new(ClaimTypes.Role, role)
            };
            var identity = new ClaimsIdentity(claims, CookieAuthenticationDefaults.AuthenticationScheme);
            await HttpContext.SignInAsync(CookieAuthenticationDefaults.AuthenticationScheme,
                new ClaimsPrincipal(identity),
                new AuthenticationProperties { IsPersistent = false, ExpiresUtc = DateTimeOffset.UtcNow.AddHours(8) });
            return RedirectByRole(role, vm.ReturnUrl);
        }
        catch (SqlException ex)
        {
            ModelState.AddModelError(string.Empty, "Lỗi cơ sở dữ liệu: " + ex.Message);
            return View(vm);
        }
    }

    [HttpPost, ValidateAntiForgeryToken]
    public async Task<IActionResult> Logout()
    {
        await HttpContext.SignOutAsync(CookieAuthenticationDefaults.AuthenticationScheme);
        return RedirectToAction(nameof(Login));
    }

    [HttpGet, AllowAnonymous]
    public IActionResult AccessDenied() => View();
}
