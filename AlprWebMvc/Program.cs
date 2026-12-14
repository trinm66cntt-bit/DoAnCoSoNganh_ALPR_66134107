using AlprWebMvc.Data;
using AlprWebMvc.Services;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllersWithViews();
builder.Services.AddScoped<AlprSqlRepository>();
builder.Services.AddHttpClient<AlprAiClient>(client =>
{
    var baseUrl = builder.Configuration["AlprAiService:BaseUrl"] ?? "http://127.0.0.1:8000";
    client.BaseAddress = new Uri(baseUrl);
    client.Timeout = TimeSpan.FromSeconds(120); // benchmark 15 anh can >= 60s;
});

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseExceptionHandler("/Home/Error");
}

app.UseStaticFiles();
app.UseRouting();
app.UseAuthorization();

app.MapControllerRoute(
    name: "default",
    pattern: "{controller=GateMonitor}/{action=Index}/{id?}");

app.Run();