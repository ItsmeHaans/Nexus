# stop.ps1 — Matikan NikiPanel + semua port yang dipakai
# Jalankan: .\stop.ps1

Write-Host "Menghentikan NikiPanel..." -ForegroundColor Cyan

# Kill Electron
$electron = Get-Process -Name "electron" -ErrorAction SilentlyContinue
if ($electron) {
    $electron | Stop-Process -Force
    Write-Host "[OK] Electron dihentikan" -ForegroundColor Green
} else {
    Write-Host "[--] Electron tidak jalan" -ForegroundColor Gray
}

# Kill Python / uvicorn
$python = Get-Process -Name "python" -ErrorAction SilentlyContinue
if ($python) {
    $python | Stop-Process -Force
    Write-Host "[OK] Python/uvicorn dihentikan" -ForegroundColor Green
} else {
    Write-Host "[--] Python tidak jalan" -ForegroundColor Gray
}

# Pastikan port 8765-8774 bebas
$ports = 8765..8774
foreach ($port in $ports) {
    $conn = netstat -ano 2>$null | Select-String ":$port "
    if ($conn) {
        $pid = ($conn -split '\s+')[-1]
        if ($pid -match '^\d+$' -and $pid -ne '0') {
            taskkill /F /PID $pid 2>$null | Out-Null
            Write-Host "[OK] Port $port dibebaskan (PID $pid)" -ForegroundColor Green
        }
    }
}

Write-Host ""
Write-Host "Selesai. Semua proses NikiPanel dihentikan." -ForegroundColor Cyan