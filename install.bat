@echo off
title NikiPanel - Installer
color 0B

echo ============================================
echo   NikiPanel - Install dan Setup
echo ============================================
echo.

:: ── Cek Node.js ──
where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js tidak ditemukan!
    echo Download di: https://nodejs.org
    pause & exit /b 1
)
echo [OK] Node.js ditemukan

:: ── Cek Python ──
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python tidak ditemukan!
    echo Download di: https://python.org
    pause & exit /b 1
)
echo [OK] Python ditemukan
echo.

:: ── Setup .env dari .env.example ──
if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [OK] .env dibuat dari .env.example
    ) else (
        echo [ERROR] .env.example tidak ditemukan!
        pause & exit /b 1
    )
) else (
    echo [SKIP] .env sudah ada
)
echo.

:: ── npm install ──
echo [1/4] Install Node dependencies...
call npm install
if %errorlevel% neq 0 (
    echo [ERROR] npm install gagal!
    pause & exit /b 1
)
echo [OK] npm install selesai
echo.

:: ── Setup Python venv ──
echo [2/4] Membuat virtual environment Python...
if not exist ".venv" (
    python -m venv .venv
    echo [OK] .venv dibuat
) else (
    echo [SKIP] .venv sudah ada
)
echo.

:: ── pip install ──
echo [3/4] Install Python dependencies...
call .venv\Scripts\pip install -r backend\requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] pip install gagal!
    pause & exit /b 1
)
echo [OK] pip install selesai
echo.

:: ── Build backend.exe ──
echo [4/4] Build backend.exe dengan PyInstaller...
if exist "dist\backend.exe" (
    echo [SKIP] dist/backend.exe sudah ada
) else (
    call .venv\Scripts\pip install pyinstaller >nul 2>&1
    call .venv\Scripts\pyinstaller backend.spec --distpath dist
    if %errorlevel% neq 0 (
        echo [ERROR] PyInstaller build gagal!
        pause & exit /b 1
    )
    echo [OK] dist/backend.exe berhasil dibuat
)
echo.

echo ============================================
echo   Install selesai! Jalankan start.bat
echo ============================================
pause