$env:PYTHONIOENCODING = 'utf-8'
$root = 'D:\DoAnCoSoNganh_66134107_NguyenMinhTri\Do_An_Co_So_Nganh'
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
Set-Location -LiteralPath $root

Write-Host '1. Khoi dong Python AI Service tai http://127.0.0.1:8000 ...' -ForegroundColor Cyan
Start-Process -FilePath $venvPy -ArgumentList '-m','uvicorn','alpr_ai_service.app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory $root

Start-Sleep -Seconds 3
Write-Host '2. Khoi dong ASP.NET Core MVC tai http://127.0.0.1:5000 ...' -ForegroundColor Green
Write-Host 'Mo trinh duyet vao: http://127.0.0.1:5000 (Ctrl+C de dung Web)' -ForegroundColor Yellow
dotnet run --project (Join-Path $root 'AlprWebMvc\AlprWebMvc.csproj') --urls http://127.0.0.1:5000