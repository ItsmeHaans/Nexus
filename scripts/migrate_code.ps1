# migrate_code.ps1
# Creates code_apps table in database.db without touching other tables
# Run from project root: .\scripts\migrate_code.ps1

$DBPath = Join-Path $PSScriptRoot "..\database.db"
$DBPath = [System.IO.Path]::GetFullPath($DBPath)

Write-Host "[migrate] connecting to: $DBPath" -ForegroundColor Cyan

Add-Type -AssemblyName System.Data.SQLite -ErrorAction SilentlyContinue

# Use sqlite3.exe if available, otherwise fallback to Python
$sqlite3 = Get-Command sqlite3 -ErrorAction SilentlyContinue
$python  = Get-Command python  -ErrorAction SilentlyContinue

$sql = @"
CREATE TABLE IF NOT EXISTS code_apps (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    lane          TEXT    NOT NULL,
    icon_path     TEXT,
    launch_type   TEXT    NOT NULL DEFAULT 'web',
    launch_target TEXT    NOT NULL,
    position      INTEGER NOT NULL DEFAULT 0,
    created_at    DATETIME DEFAULT (datetime('now'))
);
SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;
"@

if ($sqlite3) {
    Write-Host "[migrate] using sqlite3.exe" -ForegroundColor Green
    $result = $sql | & sqlite3 $DBPath
    Write-Host "[migrate] tables in db:" -ForegroundColor Cyan
    $result | ForEach-Object { Write-Host "  - $_" }

} elseif ($python) {
    Write-Host "[migrate] using Python fallback" -ForegroundColor Yellow
    $pyScript = @"
import sqlite3, os
con = sqlite3.connect(r'$DBPath')
cur = con.cursor()
cur.executescript('''$sql''')
con.commit()
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
print('\n'.join(r[0] for r in cur.fetchall()))
con.close()
"@
    $result = $pyScript | & python -
    Write-Host "[migrate] tables in db:" -ForegroundColor Cyan
    $result -split "`n" | ForEach-Object { Write-Host "  - $_" }

} else {
    Write-Host "[migrate] ERROR: neither sqlite3.exe nor python found in PATH" -ForegroundColor Red
    Write-Host "Install sqlite3: https://www.sqlite.org/download.html" -ForegroundColor Yellow
    exit 1
}

Write-Host "[migrate] done - code_apps ready, nothing else touched." -ForegroundColor Green