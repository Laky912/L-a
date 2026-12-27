# FreshWomen S3 - Detector persistente
# Solo busca posibles carpetas/archivos de guardado. No modifica nada.
$ErrorActionPreference = "Continue"
$desktop = [Environment]::GetFolderPath("Desktop")
if ([string]::IsNullOrWhiteSpace($desktop)) { $desktop = $env:USERPROFILE }
$log = Join-Path $desktop "FreshWomen-Error.log"
$report = Join-Path $desktop "FreshWomen-Archivos.txt"
try { Start-Transcript -Path $log -Append -Force | Out-Null } catch {}
try {
    Clear-Host
    Write-Host "FRESHWOMEN S3 - DETECTOR" -ForegroundColor Magenta
    Write-Host "Buscando ubicaciones habituales de RenPy..." -ForegroundColor Cyan
    $roots = @(
        (Join-Path $env:APPDATA "RenPy"),
        (Join-Path $env:LOCALAPPDATA "RenPy"),
        (Join-Path $env:USERPROFILE "Documents"),
        (Join-Path $env:USERPROFILE "Saved Games")
    ) | Where-Object { $_ -and (Test-Path -LiteralPath $_) }
    $found = New-Object System.Collections.Generic.List[string]
    foreach ($root in $roots) {
        Write-Host ""
        Write-Host "Revisando: $root" -ForegroundColor DarkCyan
        try {
            Get-ChildItem -LiteralPath $root -Directory -Force -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -match "(?i)freshwomen|renpy" } |
                ForEach-Object { $found.Add($_.FullName) }
            Get-ChildItem -LiteralPath $root -File -Force -ErrorAction SilentlyContinue |
                Where-Object { $_.Extension -eq ".save" -or $_.Name -match "(?i)freshwomen" } |
                ForEach-Object { $found.Add($_.FullName) }
        } catch { Write-Host "Aviso: $($_.Exception.Message)" -ForegroundColor Yellow }
    }
    $found = @($found | Sort-Object -Unique)
    if ($found.Count -gt 0) {
        Write-Host ""
        Write-Host "POSIBLES UBICACIONES ENCONTRADAS:" -ForegroundColor Green
        foreach ($item in $found) { Write-Host $item -ForegroundColor Yellow }
        $found | Out-File -LiteralPath $report -Encoding UTF8
        Write-Host "Informe guardado en: $report" -ForegroundColor Green
    } else { Write-Host "No se encontraron coincidencias en las ubicaciones revisadas." -ForegroundColor Yellow }
} catch {
    Write-Host "ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
    try { ($_ | Out-String) | Add-Content -LiteralPath $log } catch {}
}
try { Stop-Transcript | Out-Null } catch {}
Write-Host ""
Write-Host "Registro: $log" -ForegroundColor Cyan
Write-Host "La ventana seguira abierta. Pulsa ENTER para salir." -ForegroundColor Green
Read-Host