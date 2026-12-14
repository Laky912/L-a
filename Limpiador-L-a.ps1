# L-a | Limpiador de Windows 11
# Ejecuta como administrador. Revisa las opciones antes de confirmar.
$ErrorActionPreference = "SilentlyContinue"
$ProgressPreference = "SilentlyContinue"
function Header {
    Clear-Host
    Write-Host "  L-a  /  LIMPIADOR DE WINDOWS" -ForegroundColor Magenta
    Write-Host "  Analiza, limpia y recupera espacio con control." -ForegroundColor Gray
    Write-Host "--------------------------------------------------" -ForegroundColor DarkGray
}
function PauseMenu { Read-Host "Pulsa ENTER para volver al menú" | Out-Null }
function Get-Disks {
    Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" |
      Select-Object DeviceID,
        @{N="TotalGB";E={[math]::Round($_.Size/1GB,2)}},
        @{N="LibreGB";E={[math]::Round($_.FreeSpace/1GB,2)}},
        @{N="UsadoGB";E={[math]::Round(($_.Size-$_.FreeSpace)/1GB,2)}}
}
function Find-LargeFiles {
    param([long]$MinimumBytes = 1GB)
    $found = [System.Collections.Generic.List[object]]::new()
    foreach ($drive in (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3")) {
        Write-Host "Escaneando $($drive.DeviceID) ..." -ForegroundColor Cyan
        Get-ChildItem -LiteralPath ($drive.DeviceID + "\") -File -Force -Recurse -ErrorAction SilentlyContinue |
          Where-Object { $_.Length -ge $MinimumBytes } |
          ForEach-Object { $found.Add([pscustomobject]@{GB=[math]::Round($_.Length/1GB,2);Ruta=$_.FullName}) }
    }
    $found | Sort-Object GB -Descending
}
function Clean-Temp {
    $targets = @($env:TEMP, "$env:WINDIR\Temp")
    $before = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'").FreeSpace
    foreach ($folder in $targets) {
        if (Test-Path -LiteralPath $folder) {
            Get-ChildItem -LiteralPath $folder -Force -ErrorAction SilentlyContinue |
              Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
    Clear-RecycleBin -Force -ErrorAction SilentlyContinue
    $after = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'").FreeSpace
    [math]::Round([math]::Max(0,($after-$before)/1GB),2)
}
function Remove-Hydra {
    $apps = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*" |
      Where-Object { $_.DisplayName -match "Hydra Launcher" }
    if ($apps) {
        foreach ($app in $apps) {
            Write-Host "Desinstalador: $($app.DisplayName)" -ForegroundColor Yellow
            if ($app.UninstallString) {
                Write-Host "Abriendo el desinstalador oficial."
                Start-Process "cmd.exe" -ArgumentList "/c", $app.UninstallString
            }
        }
    } else { Write-Host "Hydra Launcher no aparece en la lista de aplicaciones." }
    $paths = @("$env:LOCALAPPDATA\Programs\Hydra", "$env:LOCALAPPDATA\Hydra", "$env:APPDATA\Hydra", "$env:PROGRAMFILES\Hydra Launcher")
    foreach ($p in $paths) {
        if (Test-Path -LiteralPath $p) {
            Write-Host "Carpeta residual: $p" -ForegroundColor Yellow
            if ((Read-Host "¿Eliminarla? Escribe BORRAR") -ceq "BORRAR") {
                Remove-Item -LiteralPath $p -Recurse -Force
                Write-Host "Eliminada." -ForegroundColor Green
            }
        }
    }
}
while ($true) {
    Header
    Write-Host "1. Analizar discos y espacio libre"
    Write-Host "2. Limpiar temporales y papelera"
    Write-Host "3. Buscar archivos grandes (>= 1 GB), sin borrarlos"
    Write-Host "4. Desinstalar Hydra Launcher y revisar restos"
    Write-Host "5. Restablecer Windows y quitar todo (herramienta oficial)"
    Write-Host "0. Salir"
    $option = Read-Host "Selecciona"
    switch ($option) {
      "1" { Header; Get-Disks | Format-Table -AutoSize; PauseMenu }
      "2" {
        Header
        Write-Host "Elimina temporales y papelera; no toca Documentos, Escritorio ni Descargas."
        if ((Read-Host "Escribe LIMPIAR para confirmar") -ceq "LIMPIAR") {
          $gb = Clean-Temp
          Write-Host "Limpieza terminada. Recuperación aproximada: $gb GB" -ForegroundColor Green
        } else { Write-Host "Cancelado." }
        PauseMenu
      }
      "3" {
        Header
        $items = Find-LargeFiles
        $report = Join-Path ([Environment]::GetFolderPath("Desktop")) "L-a_archivos_grandes.csv"
        $items | Export-Csv -NoTypeInformation -Encoding UTF8 -Path $report
        $items | Select-Object -First 40 | Format-Table -Wrap -AutoSize
        Write-Host "Informe completo: $report" -ForegroundColor Green
        Write-Host "No se ha borrado ningún archivo."
        PauseMenu
      }
      "4" { Header; Remove-Hydra; PauseMenu }
      "5" {
        Header
        Write-Host "ATENCIÓN: elimina aplicaciones y archivos personales. Haz copia de seguridad." -ForegroundColor Red
        Write-Host "Windows abrirá Recuperación. Selecciona Restablecer este PC > Quitar todo."
        if ((Read-Host "Escribe RESTABLECER para abrir Configuración") -ceq "RESTABLECER") { Start-Process "ms-settings:recovery" }
        PauseMenu
      }
      "0" { break }
      default { Write-Host "Opción no válida."; Start-Sleep 1 }
    }
}
