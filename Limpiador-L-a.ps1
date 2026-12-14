# L-a | Limpiador de Windows 11
# Ejecutar como administrador. Revisar cada opcion antes de confirmar.
$ErrorActionPreference = "SilentlyContinue"
$ProgressPreference = "SilentlyContinue"

function Mostrar-Encabezado {
    Clear-Host
    Write-Host "  L-a  /  LIMPIADOR DE WINDOWS" -ForegroundColor Magenta
    Write-Host "  Analiza, limpia y recupera espacio del disco." -ForegroundColor Gray
    Write-Host "--------------------------------------------------" -ForegroundColor DarkGray
}
function Pausar { Read-Host "Pulsa ENTER para volver al menu" | Out-Null }

function Obtener-Discos {
    Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" |
      Select-Object DeviceID,
        @{N="Total_GB";E={[math]::Round($_.Size/1GB,2)}},
        @{N="Libre_GB";E={[math]::Round($_.FreeSpace/1GB,2)}},
        @{N="Usado_GB";E={[math]::Round(($_.Size-$_.FreeSpace)/1GB,2)}}
}

function Buscar-ArchivosGrandes {
    param([long]$TamanoMinimo = 1GB)
    $encontrados = New-Object 'System.Collections.Generic.List[object]'
    foreach ($disco in (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3")) {
        Write-Host "Analizando $($disco.DeviceID) ..." -ForegroundColor Cyan
        Get-ChildItem -LiteralPath ($disco.DeviceID + "\") -File -Force -Recurse -ErrorAction SilentlyContinue |
          Where-Object { $_.Length -ge $TamanoMinimo } |
          ForEach-Object { $encontrados.Add([pscustomobject]@{Tamano_GB=[math]::Round($_.Length/1GB,2);Ruta=$_.FullName}) }
    }
    $encontrados | Sort-Object Tamano_GB -Descending
}

function Limpiar-Temporales {
    $carpetas = @($env:TEMP, "$env:WINDIR\Temp")
    $antes = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'").FreeSpace
    foreach ($carpeta in $carpetas) {
        if (Test-Path -LiteralPath $carpeta) {
            Get-ChildItem -LiteralPath $carpeta -Force -ErrorAction SilentlyContinue |
              Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
    Clear-RecycleBin -Force -ErrorAction SilentlyContinue
    $despues = (Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'").FreeSpace
    [math]::Round([math]::Max(0,($despues-$antes)/1GB),2)
}

function Desinstalar-Hydra {
    $aplicaciones = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*", "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*" |
      Where-Object { $_.DisplayName -match "Hydra Launcher" }
    if ($aplicaciones) {
        foreach ($aplicacion in $aplicaciones) {
            Write-Host "Desinstalador encontrado: $($aplicacion.DisplayName)" -ForegroundColor Yellow
            if ($aplicacion.UninstallString) {
                Write-Host "Abriendo el desinstalador registrado."
                Start-Process "cmd.exe" -ArgumentList "/c", $aplicacion.UninstallString
            }
        }
    } else { Write-Host "Hydra Launcher no aparece en la lista de aplicaciones instaladas." }
    $rutas = @("$env:LOCALAPPDATA\Programs\Hydra", "$env:LOCALAPPDATA\Hydra", "$env:APPDATA\Hydra", "$env:PROGRAMFILES\Hydra Launcher")
    foreach ($ruta in $rutas) {
        if (Test-Path -LiteralPath $ruta) {
            Write-Host "Carpeta residual posible: $ruta" -ForegroundColor Yellow
            if ((Read-Host "Quieres borrarla? Escribe BORRAR") -ceq "BORRAR") {
                Remove-Item -LiteralPath $ruta -Recurse -Force
                Write-Host "Carpeta eliminada." -ForegroundColor Green
            }
        }
    }
}

while ($true) {
    Mostrar-Encabezado
    Write-Host "1. Analizar discos y espacio libre"
    Write-Host "2. Limpiar archivos temporales y Papelera"
    Write-Host "3. Buscar archivos grandes (1 GB o mas), sin borrarlos"
    Write-Host "4. Desinstalar Hydra Launcher y revisar restos"
    Write-Host "5. Abrir las opciones oficiales de recuperacion de Windows"
    Write-Host "0. Salir"
    $opcion = Read-Host "Elige una opcion"

    switch ($opcion) {
      "1" {
        Mostrar-Encabezado
        Obtener-Discos | Format-Table -AutoSize
        Pausar
      }
      "2" {
        Mostrar-Encabezado
        Write-Host "Esto elimina archivos temporales y el contenido de la Papelera."
        Write-Host "No elimina intencionadamente archivos de Documentos, Escritorio o Descargas."
        if ((Read-Host "Escribe LIMPIAR para confirmar") -ceq "LIMPIAR") {
          $gb = Limpiar-Temporales
          Write-Host "Limpieza terminada. Espacio recuperado aproximado: $gb GB" -ForegroundColor Green
        } else { Write-Host "Operacion cancelada." }
        Pausar
      }
      "3" {
        Mostrar-Encabezado
        $elementos = Buscar-ArchivosGrandes
        $escritorio = [Environment]::GetFolderPath("Desktop")
        $informe = Join-Path $escritorio "L-a_archivos_grandes.csv"
        $elementos | Export-Csv -NoTypeInformation -Encoding UTF8 -Path $informe
        $elementos | Select-Object -First 40 | Format-Table -Wrap -AutoSize
        Write-Host "Informe completo guardado en: $informe" -ForegroundColor Green
        Write-Host "No se ha borrado ningun archivo."
        Pausar
      }
      "4" {
        Mostrar-Encabezado
        Desinstalar-Hydra
        Pausar
      }
      "5" {
        Mostrar-Encabezado
        Write-Host "ATENCION: Restablecer Windows puede borrar aplicaciones y archivos personales." -ForegroundColor Red
        Write-Host "Haz una copia de seguridad antes. Se abriran las opciones de recuperacion."
        if ((Read-Host "Escribe RESTABLECER para abrir Configuracion") -ceq "RESTABLECER") {
          Start-Process "ms-settings:recovery"
        }
        Pausar
      }
      "0" { break }
      default {
        Write-Host "Opcion no valida."
        Start-Sleep -Seconds 1
      }
    }
}