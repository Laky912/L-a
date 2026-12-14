# L-a | Analizador completo de Windows
$ErrorActionPreference = "SilentlyContinue"
$ProgressPreference = "SilentlyContinue"
function Encabezado {
    Clear-Host
    Write-Host " L-a / ANALIZADOR DE WINDOWS" -ForegroundColor Magenta
    Write-Host " Analisis de almacenamiento, aplicaciones y juegos"
    Write-Host "--------------------------------------------------"
}
function Pausa { Read-Host "Pulsa ENTER para volver al menu" | Out-Null }
function Tamano-Carpeta([string]$Ruta) {
    [long]$total = 0
    if (!(Test-Path -LiteralPath $Ruta -PathType Container)) { return $total }
    $cola = New-Object 'System.Collections.Generic.Stack[string]'
    $cola.Push($Ruta)
    while ($cola.Count -gt 0) {
        $actual = $cola.Pop()
        try {
            foreach ($f in [IO.Directory]::EnumerateFiles($actual)) { try { $total += (New-Object IO.FileInfo($f)).Length } catch {} }
            foreach ($d in [IO.Directory]::EnumerateDirectories($actual)) {
                try {
                    $di = New-Object IO.DirectoryInfo($d)
                    if (($di.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) { $cola.Push($d) }
                } catch {}
            }
        } catch {}
    }
    return $total
}
function Analisis-Completo {
    Encabezado
    Write-Host "Analisis de solo lectura. No se borrara nada." -ForegroundColor Green
    Write-Host "Puede tardar varios minutos. Se omitiran rutas sin permisos."
    $carpetas = New-Object 'System.Collections.Generic.List[object]'
    foreach ($disk in (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3")) {
        $root = $disk.DeviceID + "\"
        Write-Host ("Analizando " + $root) -ForegroundColor Cyan
        foreach ($dir in (Get-ChildItem -LiteralPath $root -Directory -Force)) {
            if (($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { continue }
            Write-Host ("  " + $dir.FullName) -ForegroundColor DarkGray
            $bytes = Tamano-Carpeta $dir.FullName
            $carpetas.Add([pscustomobject]@{GB=[math]::Round($bytes/1GB,2); Ruta=$dir.FullName})
        }
    }
    Write-Host ""
    Write-Host "LAS CARPETAS QUE MAS ESPACIO OCUPAN" -ForegroundColor Magenta
    $carpetas | Sort-Object GB -Descending | Select-Object -First 30 | Format-Table -AutoSize -Wrap

    Write-Host ""
    Write-Host "APLICACIONES INSTALADAS (tamano estimado si Windows lo informa)" -ForegroundColor Magenta
    $keys = @("HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*","HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*","HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*")
    $apps = @(Get-ItemProperty $keys | Where-Object {$_.DisplayName} | Sort-Object DisplayName -Unique | ForEach-Object {
        $mb = $null
        if ($_.EstimatedSize -gt 0) { $mb = [math]::Round($_.EstimatedSize/1MB,0) }
        [pscustomobject]@{Aplicacion=$_.DisplayName; MB=$mb; Editor=$_.Publisher}
    })
    $apps | Sort-Object MB -Descending | Select-Object -First 60 | Format-Table -AutoSize -Wrap

    Write-Host ""
    Write-Host "JUEGOS DE STEAM DETECTADOS" -ForegroundColor Magenta
    $libs = New-Object 'System.Collections.Generic.List[string]'
    $bases = @("$env:ProgramFiles(x86)\Steam","$env:ProgramFiles\Steam","$env:LOCALAPPDATA\Steam")
    foreach ($base in $bases) {
        $vdf = Join-Path $base "steamapps\libraryfolders.vdf"
        if (Test-Path -LiteralPath $vdf) {
            $libs.Add((Join-Path $base "steamapps"))
            $raw = Get-Content -LiteralPath $vdf -Raw
            foreach ($m in [regex]::Matches($raw, '"path"\s+"([^"]+)"')) {
                $steamapps = Join-Path ($m.Groups[1].Value.Replace('\\','\')) "steamapps"
                if (Test-Path -LiteralPath $steamapps) { $libs.Add($steamapps) }
            }
        }
    }
    foreach ($lib in ($libs | Select-Object -Unique)) {
        Get-ChildItem -LiteralPath $lib -Filter "appmanifest_*.acf" -File | ForEach-Object {
            $raw = Get-Content -LiteralPath $_.FullName -Raw
            $name = [regex]::Match($raw, '"name"\s+"([^"]+)"').Groups[1].Value
            $folder = [regex]::Match($raw, '"installdir"\s+"([^"]+)"').Groups[1].Value
            if ($folder) {
                $path = Join-Path (Join-Path $lib "common") $folder
                if (Test-Path -LiteralPath $path) {
                    $size = Tamano-Carpeta $path
                    [pscustomobject]@{Juego=$name; GB=[math]::Round($size/1GB,2); Ruta=$path}
                }
            }
        } | Sort-Object GB -Descending | Format-Table -AutoSize -Wrap
    }
    $desktop = [Environment]::GetFolderPath("Desktop")
    $carpetas | Sort-Object GB -Descending | Export-Csv -NoTypeInformation -Encoding UTF8 -Path (Join-Path $desktop "L-a_carpetas.csv")
    $apps | Sort-Object MB -Descending | Export-Csv -NoTypeInformation -Encoding UTF8 -Path (Join-Path $desktop "L-a_aplicaciones.csv")
    Write-Host ""
    Write-Host "Informes guardados en el Escritorio: L-a_carpetas.csv y L-a_aplicaciones.csv" -ForegroundColor Green
    Write-Host "No se ha eliminado ningun archivo."
    Pausa
}
function Buscar-ArchivosGrandes([long]$Minimo=500MB) {
    $resultados = New-Object 'System.Collections.Generic.List[object]'
    foreach ($disk in (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3")) {
        Write-Host ("Buscando archivos de 500 MB o mas en " + $disk.DeviceID) -ForegroundColor Cyan
        $cola = New-Object 'System.Collections.Generic.Stack[string]'
        $cola.Push($disk.DeviceID + "\")
        while ($cola.Count -gt 0) {
            $actual = $cola.Pop()
            try {
                foreach ($f in [IO.Directory]::EnumerateFiles($actual)) {
                    try {
                        $fi = New-Object IO.FileInfo($f)
                        if ($fi.Length -ge $Minimo) { $resultados.Add([pscustomobject]@{GB=[math]::Round($fi.Length/1GB,2); Ruta=$fi.FullName}) }
                    } catch {}
                }
                foreach ($d in [IO.Directory]::EnumerateDirectories($actual)) {
                    try {
                        $di = New-Object IO.DirectoryInfo($d)
                        if (($di.Attributes -band [IO.FileAttributes]::ReparsePoint) -eq 0) { $cola.Push($d) }
                    } catch {}
                }
            } catch {}
        }
    }
    $resultados | Sort-Object GB -Descending
}
function Discos {
    Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" | Select-Object DeviceID,@{N="Total_GB";E={[math]::Round($_.Size/1GB,2)}},@{N="Libre_GB";E={[math]::Round($_.FreeSpace/1GB,2)}},@{N="Usado_GB";E={[math]::Round(($_.Size-$_.FreeSpace)/1GB,2)}}
}
function Limpiar-Temporales {
    $antes=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'").FreeSpace
    foreach ($p in @($env:TEMP,"$env:WINDIR\Temp")) {
        if (Test-Path -LiteralPath $p) { Get-ChildItem -LiteralPath $p -Force | Remove-Item -Recurse -Force }
    }
    Clear-RecycleBin -Force
    $despues=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='$env:SystemDrive'").FreeSpace
    [math]::Round([math]::Max(0,($despues-$antes)/1GB),2)
}
function Hydra {
    $apps=Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*","HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*","HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*" | Where-Object {$_.DisplayName -match "Hydra Launcher"}
    if ($apps) { foreach ($app in $apps) { Write-Host $app.DisplayName; if ($app.UninstallString) { Start-Process "cmd.exe" -ArgumentList "/c",$app.UninstallString } } } else { Write-Host "Hydra Launcher no aparece en aplicaciones instaladas." }
    foreach ($p in @("$env:LOCALAPPDATA\Programs\Hydra","$env:LOCALAPPDATA\Hydra","$env:APPDATA\Hydra","$env:PROGRAMFILES\Hydra Launcher")) {
        if (Test-Path -LiteralPath $p) { Write-Host $p; if ((Read-Host "Para borrar esta carpeta escribe BORRAR") -ceq "BORRAR") { Remove-Item -LiteralPath $p -Recurse -Force } }
    }
}
while ($true) {
    Encabezado
    Write-Host "1. Analizar discos"
    Write-Host "2. Limpiar temporales y Papelera"
    Write-Host "3. Buscar archivos grandes (500 MB o mas)"
    Write-Host "4. Desinstalar Hydra Launcher y revisar restos"
    Write-Host "5. Abrir recuperacion oficial de Windows"
    Write-Host "6. ANALISIS COMPLETO de carpetas, aplicaciones y juegos"
    Write-Host "0. Salir"
    $op=Read-Host "Elige una opcion"
    switch ($op) {
        "1" { Encabezado; Discos | Format-Table -AutoSize; Pausa }
        "2" { Encabezado; Write-Host "Se limpiaran temporales y Papelera. No se tocaran tus carpetas personales."; if ((Read-Host "Escribe LIMPIAR para confirmar") -ceq "LIMPIAR") { $gb=Limpiar-Temporales; Write-Host ("Espacio recuperado: "+$gb+" GB") -ForegroundColor Green }; Pausa }
        "3" { Encabezado; $files=Buscar-ArchivosGrandes; $out=Join-Path ([Environment]::GetFolderPath("Desktop")) "L-a_archivos_grandes.csv"; $files | Export-Csv -NoTypeInformation -Encoding UTF8 -Path $out; $files | Select-Object -First 80 | Format-Table -AutoSize -Wrap; Write-Host ("Informe: "+$out); Write-Host "No se ha borrado nada."; Pausa }
        "4" { Encabezado; Hydra; Pausa }
        "5" { Encabezado; Write-Host "Restablecer Windows puede borrar archivos y aplicaciones. Haz copia de seguridad."; if ((Read-Host "Escribe RESTABLECER para abrir Configuracion") -ceq "RESTABLECER") { Start-Process "ms-settings:recovery" }; Pausa }
        "6" { Analisis-Completo }
        "0" { break }
        default { Write-Host "Opcion no valida"; Start-Sleep 1 }
    }
}