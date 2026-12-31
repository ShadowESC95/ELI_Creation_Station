# Adapted from ELI_Legal: install.ps1 @ 3b05ccd88f. Edited for ELI Creation Station; scripts/sync_reused.py --check says when the original changes.
# Install ELI Creation Station from this source tree, for the current user, on Windows.
# It needs Python 3.11 or newer. Use this when you do not have the packaged setup program.
#
#   powershell -ExecutionPolicy Bypass -File install.ps1              install or upgrade
#   powershell -ExecutionPolicy Bypass -File install.ps1 -NoModels    leave out llama.cpp, which runs GGUF model files in process
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Uninstall   remove the program; data is kept
param([string]$Prefix = "$env:LOCALAPPDATA\Programs\ELI Creation Station (source)", [switch]$NoGui, [switch]$NoModels, [switch]$Uninstall)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Data = "$env:LOCALAPPDATA\ELI Creation Station"
$Mark = Join-Path $Prefix ".eli-creation-program-folder"
$Shortcut = Join-Path ([Environment]::GetFolderPath("Programs")) "ELI Creation Station.lnk"

if ($Uninstall) {
    if (Test-Path $Prefix) {
        if (-not (Test-Path $Mark)) { throw "$Prefix was not created by this installer; not touching it" }
        Remove-Item -Recurse -Force $Prefix
    }
    if (Test-Path $Shortcut) { Remove-Item -Force $Shortcut }
    Write-Host "ELI Creation Station has been removed. Your data was NOT removed: $Data"
    exit 0
}

$Py = if ($env:PYTHON) { $env:PYTHON } else { "python" }
& $Py -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if ($LASTEXITCODE -ne 0) { throw "Python 3.11 or newer is needed. Install it from python.org, or set PYTHON to its path." }
if ((Test-Path $Prefix) -and -not (Test-Path $Mark)) { throw "$Prefix exists and was not created by this installer; choose another -Prefix" }
New-Item -ItemType Directory -Force -Path $Prefix, $Data | Out-Null
New-Item -ItemType File -Force -Path $Mark | Out-Null
Write-Host "Creating a private Python environment in $Prefix ..."
& $Py -m venv (Join-Path $Prefix "venv")
$VenvPy = Join-Path $Prefix "venv\Scripts\python.exe"
& $VenvPy -m pip install --quiet --upgrade pip
$Extras = if ($NoGui) { "packs" } else { "all" }
Write-Host "Installing ELI Creation Station and what it needs ..."
$Sdk = & $VenvPy (Join-Path $Root "scripts\fetch_eli_sdk.py") --address
& $VenvPy -m pip install --quiet -c (Join-Path $Root "requirements.lock.txt") $Sdk "$Root[$Extras,packs]"
if ($LASTEXITCODE -ne 0) { throw "installation failed" }

# llama.cpp runs GGUF model files in process: the engine ELI Creation Station is built and tested with, which
# runs on this processor and on any maker's graphics card. It is compiled here only on a kind of
# computer there is no ready-made one for. The program is complete without it (a model server works).
if (-not $NoModels) {
    $Fetch = Join-Path $Root "scripts\fetch_gpu_pack.py"
    Write-Host "Adding llama.cpp to run GGUF model files ..."
    & $VenvPy $Fetch --install
    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Host "llama.cpp could not be added, so GGUF model files will not run in process yet."
        Write-Host "  To try again:  & `"$VenvPy`" `"$Fetch`" --install"
        Write-Host "  A model server on this machine works as it is."
        Write-Host ""
    }
}

$Cli = Join-Path $Prefix "eli-creation.cmd"
"@echo off`r`nrem ELI Creation Station launcher (created by install.ps1)`r`nif not defined ELI_CREATION_HOME set `"ELI_CREATION_HOME=$Data`"`r`n`"$VenvPy`" -m eli_creation.cli %*" | Out-File -Encoding ascii $Cli
if (-not $NoGui) {
    $Pyw = Join-Path $Prefix "venv\Scripts\pythonw.exe"
    $Gui = Join-Path $Prefix "eli-creation-gui.cmd"
    "@echo off`r`nrem ELI Creation Station launcher (created by install.ps1)`r`nif not defined ELI_CREATION_HOME set `"ELI_CREATION_HOME=$Data`"`r`nstart `"`" `"$Pyw`" -m eli_creation.gui.app %*" | Out-File -Encoding ascii $Gui
    $Link = (New-Object -ComObject WScript.Shell).CreateShortcut($Shortcut)
    $Link.TargetPath = $Gui
    $Link.WorkingDirectory = $Prefix
    $Link.WindowStyle = 7
    $Link.Save()
}
& $Cli --version
Write-Host ""
Write-Host "Installed in $Prefix. Your data will be kept in: $Data"
Write-Host "  Command line : `"$Cli`" --help"
if (-not $NoGui) { Write-Host "  Desktop      : Start menu, 'ELI Creation Station'" }
