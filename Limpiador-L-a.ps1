# L-a | Windows 11 Cleaner
# Run as administrator. Review each option before confirming.
$ErrorActionPreference = "SilentlyContinue"
$ProgressPreference = "SilentlyContinue"

function Header {
    Clear-Host
    Write-Host "  L-a  /  WINDOWS CLEANER" -ForegroundColor Magenta
    Write-Host "  Analyze, clean and recover disk space safely." -ForegroundColor Gray
    Write-Host "--------------------------------------------------" -ForegroundColor DarkGray
}
function PauseMenu { Read-Host "Press ENTER to return to the menu" | Out-Null }

function Get-Disks {
    Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" |
      Select-Object DeviceID,
        @{N="TotalGB";E={[math]::Round($_.Size/1GB,2)}},
        @{N="FreeGB";E={[math]::Round($_.FreeSpace/1GB,2)}},
        @{N="UsedGB";E={[math]::Round(($_.Size-$_.FreeSpace)/1GB,2)}}
}

function Find-LargeFiles {
    param([long]$MinimumBytes = 1GB)
    $found = [System.Collections.Generic.List[object]]::new()
    foreach ($drive in (Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3")) {
        Write-Host "Scanning $($drive.DeviceID) ..." -ForegroundColor Cyan
        Get-ChildItem -LiteralPath ($drive.DeviceID + "\") -File -Force -Recurse -ErrorAction SilentlyContinue |
          Where-Object { $_.Length -ge $MinimumBytes } |
          ForEach-Object { $found.Add([pscustomobject]@{GB=[math]::Round($_.Length/1GB,2);Path=$_.FullName}) }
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
            Write-Host "Uninstaller: $($app.DisplayName)" -ForegroundColor Yellow
            if ($app.UninstallString) {
                Write-Host "Opening the official uninstaller."
                Start-Process "cmd.exe" -ArgumentList "/c", $app.UninstallString
            }
        }
    } else { Write-Host "Hydra Launcher was not found in the installed apps list." }
    $paths = @("$env:LOCALAPPDATA\Programs\Hydra", "$env:LOCALAPPDATA\Hydra", "$env:APPDATA\Hydra", "$env:PROGRAMFILES\Hydra Launcher")
    foreach ($p in $paths) {
        if (Test-Path -LiteralPath $p) {
            Write-Host "Possible leftover folder: $p" -ForegroundColor Yellow
            if ((Read-Host "Delete it? Type DELETE") -ceq "DELETE") {
                Remove-Item -LiteralPath $p -Recurse -Force
                Write-Host "Deleted." -ForegroundColor Green
            }
        }
    }
}

while ($true) {
    Header
    Write-Host "1. Analyze disks and free space"
    Write-Host "2. Clean temporary files and Recycle Bin"
    Write-Host "3. Find large files (>= 1 GB), without deleting them"
    Write-Host "4. Uninstall Hydra Launcher and check leftovers"
    Write-Host "5. Open official Windows reset settings"
    Write-Host "0. Exit"
    $option = Read-Host "Choose an option"

    switch ($option) {
      "1" {
        Header
        Get-Disks | Format-Table -AutoSize
        PauseMenu
      }
      "2" {
        Header
        Write-Host "This removes temporary files and Recycle Bin contents only."
        Write-Host "It does not intentionally touch Documents, Desktop or Downloads."
        if ((Read-Host "Type CLEAN to confirm") -ceq "CLEAN") {
          $gb = Clean-Temp
          Write-Host "Cleanup finished. Approximate space recovered: $gb GB" -ForegroundColor Green
        } else { Write-Host "Cancelled." }
        PauseMenu
      }
      "3" {
        Header
        $items = Find-LargeFiles
        $desktop = [Environment]::GetFolderPath("Desktop")
        $report = Join-Path $desktop "L-a_large_files.csv"
        $items | Export-Csv -NoTypeInformation -Encoding UTF8 -Path $report
        $items | Select-Object -First 40 | Format-Table -Wrap -AutoSize
        Write-Host "Full report: $report" -ForegroundColor Green
        Write-Host "No files were deleted."
        PauseMenu
      }
      "4" {
        Header
        Remove-Hydra
        PauseMenu
      }
      "5" {
        Header
        Write-Host "WARNING: Resetting Windows can remove apps and personal files." -ForegroundColor Red
        Write-Host "Back up important files first. Windows will open Recovery settings."
        if ((Read-Host "Type RESET to open Settings") -ceq "RESET") {
          Start-Process "ms-settings:recovery"
        }
        PauseMenu
      }
      "0" { break }
      default {
        Write-Host "Invalid option."
        Start-Sleep -Seconds 1
      }
    }
}
