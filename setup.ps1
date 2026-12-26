# Racing Controller Setup
# Installs Python, pip packages, creates companion.py, creates desktop shortcut

$ErrorActionPreference = "Stop"
$projectDir = "$env:USERPROFILE\Documents\racing_controller"

Write-Host "=== Racing Controller Setup ===" -ForegroundColor Cyan

# ── 1. Ensure project folder exists ──────────────────────────────
New-Item -ItemType Directory -Force -Path $projectDir | Out-Null
Write-Host "[1/5] Project folder: $projectDir" -ForegroundColor Green

# ── 2. Install Python if missing ─────────────────────────────────
Write-Host "[2/5] Checking Python..." -ForegroundColor Yellow
$pythonCmd = $null
foreach ($candidate in @("python", "python3", "py")) {
    try {
        $ver = & $candidate --version 2>&1
        if ($ver -match "Python 3") { $pythonCmd = $candidate; break }
    } catch {}
}

if (-not $pythonCmd) {
    Write-Host "  Python not found. Installing via winget..." -ForegroundColor Yellow
    try {
        winget install --id Python.Python.3.11 --silent --accept-package-agreements --accept-source-agreements
        $env:PATH += ";$env:LOCALAPPDATA\Programs\Python\Python311;$env:LOCALAPPDATA\Programs\Python\Python311\Scripts"
        $pythonCmd = "python"
        Write-Host "  Python installed." -ForegroundColor Green
    } catch {
        Write-Host "  winget failed. Downloading Python installer..." -ForegroundColor Yellow
        $installer = "$env:TEMP\python_installer.exe"
        Invoke-WebRequest "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe" -OutFile $installer
        Start-Process $installer -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1" -Wait
        $env:PATH += ";$env:LOCALAPPDATA\Programs\Python\Python311;$env:LOCALAPPDATA\Programs\Python\Python311\Scripts"
        $pythonCmd = "python"
        Write-Host "  Python installed." -ForegroundColor Green
    }
} else {
    $ver = & $pythonCmd --version 2>&1
    Write-Host "  Found: $ver" -ForegroundColor Green
}

# ── 3. Install pip libraries ──────────────────────────────────────
Write-Host "[3/5] Installing pyserial and keyboard..." -ForegroundColor Yellow
& $pythonCmd -m pip install --quiet --upgrade pyserial keyboard
Write-Host "  Libraries installed." -ForegroundColor Green

# ── 4. Install Pillow for icon support ────────────────────────────
Write-Host "[4/5] Installing Pillow..." -ForegroundColor Yellow
& $pythonCmd -m pip install --quiet --upgrade Pillow
Write-Host "  Pillow installed." -ForegroundColor Green

# ── 5. Create launcher .bat + desktop shortcut ────────────────────
Write-Host "[5/5] Creating desktop shortcut..." -ForegroundColor Yellow

# Batch file that runs Python as admin and keeps window open on error
$launcherPath = "$projectDir\start_controller.bat"
$batContent = "@echo off`r`ntitle Racing Controller`r`npython `"$projectDir\companion.py`"`r`nif %ERRORLEVEL% neq 0 pause"
$batContent | Out-File -FilePath $launcherPath -Encoding ASCII -Force

# Create .lnk shortcut on desktop with "Run as administrator" flag
$desktopPath = [Environment]::GetFolderPath("Desktop")
$shortcutPath = "$desktopPath\Racing Controller.lnk"

$wsh = New-Object -ComObject WScript.Shell
$shortcut = $wsh.CreateShortcut($shortcutPath)
$shortcut.TargetPath  = $launcherPath
$shortcut.Description = "Start Racing Controller serial bridge"
$shortcut.IconLocation = "$projectDir\logo.ico,0"
$shortcut.Save()

# Set "Run as administrator" flag on the .lnk (byte 21, bit 5)
$bytes = [System.IO.File]::ReadAllBytes($shortcutPath)
$bytes[21] = $bytes[21] -bor 0x20
[System.IO.File]::WriteAllBytes($shortcutPath, $bytes)

Write-Host "  Shortcut created: 'Racing Controller'" -ForegroundColor Green

# Create Config GUI shortcut
$guiShortcutPath = "$desktopPath\Controller Config.lnk"
$guiShortcut = $wsh.CreateShortcut($guiShortcutPath)
$guiShortcut.TargetPath  = "python"
$guiShortcut.Arguments   = "`"$projectDir\controller_gui.py`""
$guiShortcut.Description = "Racing Controller Config GUI"
$guiShortcut.IconLocation = "$projectDir\logo.ico,0"
$guiShortcut.Save()

Write-Host "  Shortcut created: 'Controller Config'" -ForegroundColor Green

Write-Host ""
Write-Host "=== Setup complete! ===" -ForegroundColor Cyan
Write-Host "Double-click 'Racing Controller' on your desktop to start." -ForegroundColor White
Write-Host "Click Yes on the admin prompt - the keyboard library needs it." -ForegroundColor White
Write-Host ""
Write-Host "Plug in your ESP32 first, then launch the shortcut." -ForegroundColor Yellow
Read-Host "Press Enter to close"
