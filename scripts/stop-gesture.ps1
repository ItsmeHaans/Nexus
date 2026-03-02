# stop-gesture.ps1
# Matiin gesture_server.py — jalankan dari folder NikiPanel
# Usage: .\scripts\stop-gesture.ps1

Write-Host "Menghentikan gesture server..." -ForegroundColor Yellow

# Cari process Python yang menjalankan gesture_server.py
$procs = Get-WmiObject Win32_Process | Where-Object {
    $_.Name -like "python*" -and $_.CommandLine -like "*gesture_server*"
}

if ($procs) {
    foreach ($proc in $procs) {
        Write-Host "Killing PID $($proc.ProcessId): $($proc.CommandLine)" -ForegroundColor Red
        Stop-Process -Id $proc.ProcessId -Force
    }
    Write-Host "Gesture server dihentikan." -ForegroundColor Green
} else {
    Write-Host "Tidak ada gesture server yang berjalan." -ForegroundColor Cyan
}

# Pastikan port 8766 bebas
$port = 8766
$conn = netstat -ano | findstr ":$port"
if ($conn) {
    Write-Host "`nPort $port masih dipakai:" -ForegroundColor Yellow
    Write-Host $conn
    # Ambil PID dari kolom terakhir
    $pid_port = ($conn -split '\s+')[-1]
    if ($pid_port -match '^\d+$') {
        Write-Host "Force kill PID $pid_port..." -ForegroundColor Red
        Stop-Process -Id $pid_port -Force -ErrorAction SilentlyContinue
        Write-Host "Port $port dibebaskan." -ForegroundColor Green
    }
} else {
    Write-Host "Port $port sudah bebas." -ForegroundColor Green
}