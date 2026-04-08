@echo off
setlocal enabledelayedexpansion
title AI Paste
echo === AI Paste Startup ===
echo.

:: ── Download cloudflared ──────────────────────────────────────────────────────
if not exist cloudflared.exe (
    echo Downloading cloudflared...
    powershell -Command "Invoke-WebRequest -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile 'cloudflared.exe'"
    if not exist cloudflared.exe (
        echo ERROR: Failed to download cloudflared.
        pause & exit /b 1
    )
    echo Done.
)

:: ── Load or create config ─────────────────────────────────────────────────────
if not exist aipaste.conf goto :first_time

for /f "usebackq tokens=1,* delims==" %%a in ("aipaste.conf") do (
    if "%%a"=="DOMAIN" set DOMAIN=%%b
    if "%%a"=="TUNNEL_NAME" set TUNNEL_NAME=%%b
)
echo Domain: !DOMAIN!
set /p CHANGE=Change domain? (y/n): 
if /i "!CHANGE!"=="y" goto :change_domain
goto :auth

:change_domain
set /p DOMAIN=New domain: 
if exist "%USERPROFILE%\.cloudflared\config.yml" del "%USERPROFILE%\.cloudflared\config.yml"
goto :save_config

:first_time
set /p DOMAIN=Enter your domain (e.g. example.com): 
set TUNNEL_NAME=ai-paste

:save_config
echo DOMAIN=!DOMAIN!> aipaste.conf
echo TUNNEL_NAME=!TUNNEL_NAME!>> aipaste.conf
echo Domain saved.

:auth
:: ── Cloudflare login ──────────────────────────────────────────────────────────
if not exist "%USERPROFILE%\.cloudflared\cert.pem" (
    echo.
    echo Logging in to Cloudflare...
    echo A browser window will open - sign in and click Authorize.
    echo.
    cloudflared.exe tunnel login
    if errorlevel 1 (
        echo ERROR: Login failed.
        pause & exit /b 1
    )
    echo Login successful!
)

:: ── Create tunnel if needed ───────────────────────────────────────────────────
cloudflared.exe tunnel info !TUNNEL_NAME! >nul 2>&1
if errorlevel 1 (
    echo Creating tunnel...
    cloudflared.exe tunnel create !TUNNEL_NAME!
    if errorlevel 1 (
        echo ERROR: Failed to create tunnel.
        pause & exit /b 1
    )
    echo Routing !DOMAIN! to tunnel...
    cloudflared.exe tunnel route dns !TUNNEL_NAME! !DOMAIN!
    if errorlevel 1 (
        echo ERROR: Failed to route DNS. Make sure !DOMAIN! is added to your Cloudflare account.
        pause & exit /b 1
    )
    echo Tunnel ready!
)

:: ── Generate config.yml if missing ───────────────────────────────────────────
if not exist "%USERPROFILE%\.cloudflared\config.yml" (
    echo Generating cloudflared config...
    for /f "delims=" %%f in ('dir /b "%USERPROFILE%\.cloudflared\*.json" 2^>nul') do set CREDS=%%f
    (
        echo tunnel: !TUNNEL_NAME!
        echo credentials-file: %USERPROFILE%\.cloudflared\!CREDS!
        echo.
        echo ingress:
        echo   - hostname: !DOMAIN!
        echo     service: http://localhost:8000
        echo   - service: http_status:404
    ) > "%USERPROFILE%\.cloudflared\config.yml"
    echo Config created.
)

:: ── Start backend ─────────────────────────────────────────────────────────────
echo.
echo Starting backend...
start "AI Paste Backend" cmd /k "cd /d "%~dp0backend" && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 3 /nobreak >nul

:: ── Start tunnel ──────────────────────────────────────────────────────────────
echo Starting Cloudflare Tunnel ^(!DOMAIN!^)...
echo.
cloudflared.exe tunnel run !TUNNEL_NAME!

pause
