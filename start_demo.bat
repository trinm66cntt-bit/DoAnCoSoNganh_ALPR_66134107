@echo off
title ALPR Gate System Launcher
cd /d "%~dp0"
echo [ALPR] Starting Python AI (:8000) and ASP.NET Core MVC (:5000)...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start_demo.ps1"
if errorlevel 1 (
    echo.
    echo [ALPR] Startup exited with error code %errorlevel%.
    pause
)
