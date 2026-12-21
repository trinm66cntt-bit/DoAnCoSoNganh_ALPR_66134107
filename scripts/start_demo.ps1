$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = $OutputEncoding
$env:PYTHONIOENCODING = 'utf-8'
$env:PYTHONUTF8 = '1'

# Tat QuickEdit Mode (Fail-Open) de tranh bam chuot nham lam treo server khi demo
try {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class AlprConsoleGuard {
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr GetStdHandle(int nStdHandle);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetConsoleMode(IntPtr hConsoleHandle, out uint lpMode);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetConsoleMode(IntPtr hConsoleHandle, uint dwMode);
    public static void DisableQuickEdit() {
        IntPtr h = GetStdHandle(-10);
        if (GetConsoleMode(h, out uint mode)) {
            mode = (mode & ~0x0040u) | 0x0080u;
            SetConsoleMode(h, mode);
        }
    }
}
"@ -ErrorAction Stop
    [AlprConsoleGuard]::DisableQuickEdit()
} catch {}

$root = Split-Path -Parent $PSScriptRoot
$venvPy = Join-Path $root '.venv\Scripts\python.exe'
$csproj = Join-Path $root 'AlprWebMvc\AlprWebMvc.csproj'
$aiOutLog = Join-Path $env:TEMP 'alpr_ai_8000.out.log'
$aiErrLog = Join-Path $env:TEMP 'alpr_ai_8000.err.log'
Set-Location -LiteralPath $root

if (-not (Test-Path -LiteralPath $venvPy)) {
    Write-Host "[LOI] Khong tim thay Python 3.11 venv tai: $venvPy" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path -LiteralPath $csproj)) {
    Write-Host "[LOI] Khong tim thay du an Web tai: $csproj" -ForegroundColor Red
    exit 1
}

# Don tien trinh cu chiem cong 8000/5000 truoc khi khoi chay
Get-NetTCPConnection -LocalPort 8000,5000 -State Listen -ErrorAction SilentlyContinue |
    Select-Object -ExpandProperty OwningProcess -Unique | ForEach-Object {
        Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue
    }

$aiProc = $null
try {
    Write-Host '1. Khoi dong Python AI Service nen tai http://127.0.0.1:8000 ...' -ForegroundColor Cyan
    $aiProc = Start-Process -FilePath $venvPy `
        -ArgumentList '-m','uvicorn','alpr_ai_service.app.main:app','--host','127.0.0.1','--port','8000' `
        -WorkingDirectory $root -WindowStyle Hidden `
        -RedirectStandardOutput $aiOutLog -RedirectStandardError $aiErrLog -PassThru

    $ready = $false
    for ($i = 1; $i -le 25; $i++) {
        if ($aiProc.HasExited) {
            Write-Host "[LOI] Python AI dung som (ExitCode=$($aiProc.ExitCode)). Log loi:" -ForegroundColor Red
            if (Test-Path -LiteralPath $aiErrLog) { Get-Content -LiteralPath $aiErrLog -Tail 15 }
            exit 1
        }
        try {
            $resp = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 2 -ErrorAction Stop
            if ($resp) { $ready = $true; break }
        } catch {
            Start-Sleep -Seconds 1
        }
    }

    if ($ready) {
        Write-Host "   -> Python AI (:8000) ONLINE! (Log: $aiErrLog)" -ForegroundColor Green
    } else {
        Write-Host '   -> Canh bao: Python AI khoi dong cham hon 25s, van tiep tuc mo Web (:5000)...' -ForegroundColor Yellow
    }

    Write-Host '2. Khoi dong ASP.NET Core MVC tai http://127.0.0.1:5000 ...' -ForegroundColor Green
    Write-Host 'Mo trinh duyet: http://127.0.0.1:5000/Account/Login (Nhan Ctrl+C de dung ca 2 dich vu)' -ForegroundColor Yellow
    dotnet run --project $csproj --urls http://127.0.0.1:5000
}
finally {
    if ($aiProc -and -not $aiProc.HasExited) {
        Write-Host 'Dang dong tien trinh Python AI (:8000)...' -ForegroundColor DarkYellow
        Stop-Process -Id $aiProc.Id -Force -ErrorAction SilentlyContinue
    }
}
