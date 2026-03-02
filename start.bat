@echo off
title NikiPanel
color 0A

echo ============================================
echo   NikiPanel - Starting App
echo ============================================
echo.

:: ── Cek node_modules ──
if not exist "node_modules" (
    echo [ERROR] node_modules tidak ditemukan!
    echo Jalankan install.bat dulu.
    pause & exit /b 1
)

:: ── Cek .venv ──
if not exist ".venv" (
    echo [ERROR] .venv tidak ditemukan!
    echo Jalankan install.bat dulu.
    pause & exit /b 1
)

:: ── Cek backend.exe ──
if not exist "dist\backend.exe" (
    echo [ERROR] dist/backend.exe tidak ditemukan!
    echo Jalankan install.bat dulu.
    pause & exit /b 1
)

:: ── Cek .env ──
if not exist ".env" (
    echo [ERROR] .env tidak ditemukan!
    echo Jalankan install.bat dulu.
    pause & exit /b 1
)

echo [OK] Semua siap
echo.
echo Starting NikiPanel...
echo.

npm start

echo.
echo [INFO] App ditutup.
pause