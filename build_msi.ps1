# build_msi.ps1 - CryptX MSI Builder
# Downloads WiX 3.14 toolset (no installation needed), builds the MSI, then cleans up.
# Run from FinalApp\ directory.
# Output: installer\CryptX-1.0.0-Setup.msi

$ErrorActionPreference = "Stop"
$ROOT       = Split-Path -Parent $MyInvocation.MyCommand.Definition
$DIST_DIR   = Join-Path $ROOT "dist\CryptX"
$INST_DIR   = Join-Path $ROOT "installer"
$TOOLS_DIR  = Join-Path $ROOT "installer\wix_tools"
$OUT_MSI    = Join-Path $INST_DIR "CryptX-1.0.0-Setup.msi"

Write-Host ""
Write-Host "  ============================================" -ForegroundColor Cyan
Write-Host "   CryptX MSI Builder" -ForegroundColor Cyan
Write-Host "  ============================================" -ForegroundColor Cyan
Write-Host ""

# ── Validate dist folder exists ───────────────────────────────────────────────
if (-not (Test-Path "$DIST_DIR\CryptX.exe")) {
    Write-Error "dist\CryptX\CryptX.exe not found. Run build_windows.bat first."
    exit 1
}

# Copy ICO to _internal\assets so WiX can find it for Add/Remove Programs
$icoSrc = Join-Path $ROOT "app\assets\icon.ico"
$icoDst = Join-Path $DIST_DIR "_internal\assets\icon.ico"
if ((Test-Path $icoSrc) -and -not (Test-Path $icoDst)) {
    Copy-Item $icoSrc $icoDst -Force
}

# ── Step 1: Download WiX 3.14.1 ──────────────────────────────────────────────
$wixNupkg = Join-Path $ROOT "installer\wix314.zip"
$HEAT  = Join-Path $TOOLS_DIR "tools\heat.exe"
$CANDLE= Join-Path $TOOLS_DIR "tools\candle.exe"
$LIGHT = Join-Path $TOOLS_DIR "tools\light.exe"

if (-not (Test-Path $HEAT)) {
    Write-Host "[1/5] Downloading WiX 3.14 toolset..." -ForegroundColor Yellow

    $wixUrl = "https://www.nuget.org/api/v2/package/WiX/3.14.1"
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $wixUrl -OutFile $wixNupkg -UseBasicParsing
    } catch {
        Write-Error "Failed to download WiX: $_`nCheck your internet connection."
        exit 1
    }

    Write-Host "[1/5] Extracting WiX toolset..." -ForegroundColor Yellow
    if (Test-Path $TOOLS_DIR) { Remove-Item $TOOLS_DIR -Recurse -Force }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [IO.Compression.ZipFile]::ExtractToDirectory($wixNupkg, $TOOLS_DIR)
    Remove-Item $wixNupkg -Force
    Write-Host "[1/5] WiX toolset ready." -ForegroundColor Green
} else {
    Write-Host "[1/5] WiX toolset already present." -ForegroundColor Green
}

# ── Step 2: Harvest _internal directory with heat.exe ────────────────────────
Write-Host "[2/5] Harvesting _internal directory with heat.exe..." -ForegroundColor Yellow
$harvestWxs = Join-Path $INST_DIR "internal_files.wxs"

& $HEAT dir "$DIST_DIR\_internal" `
    -cg CryptXInternalFiles `
    -dr InternalDir `
    -ke `
    -scom `
    -sreg `
    -sfrag `
    -srd `
    -gg `
    -g1 `
    -var "var.InternalDir" `
    -out $harvestWxs `
    -nologo

if ($LASTEXITCODE -ne 0) { Write-Error "heat.exe failed."; exit 1 }
Write-Host "[2/5] Harvest complete." -ForegroundColor Green

# ── Step 3: Compile with candle.exe ──────────────────────────────────────────
Write-Host "[3/5] Compiling WiX source files..." -ForegroundColor Yellow
$objDir = Join-Path $INST_DIR "obj"
New-Item -ItemType Directory -Path $objDir -Force | Out-Null

& $CANDLE `
    -nologo `
    -arch x64 `
    "-dSourceDir=$DIST_DIR" `
    "-dInternalDir=$DIST_DIR\_internal" `
    "-dInstallerDir=$INST_DIR" `
    -ext WixUIExtension `
    -out "$objDir\" `
    "$INST_DIR\CryptX.wxs" `
    $harvestWxs

if ($LASTEXITCODE -ne 0) { Write-Error "candle.exe failed."; exit 1 }
Write-Host "[3/5] Compilation complete." -ForegroundColor Green

# ── Step 4: Link with light.exe ───────────────────────────────────────────────
Write-Host "[4/5] Linking and building MSI (this takes ~1 minute)..." -ForegroundColor Yellow

& $LIGHT `
    -nologo `
    -ext WixUIExtension `
    -cultures:en-us `
    -out $OUT_MSI `
    "$objDir\CryptX.wixobj" `
    "$objDir\internal_files.wixobj"

if ($LASTEXITCODE -ne 0) { Write-Error "light.exe failed."; exit 1 }
Write-Host "[4/5] MSI built successfully." -ForegroundColor Green

# ── Step 5: Report ────────────────────────────────────────────────────────────
$msiSize = [math]::Round((Get-Item $OUT_MSI).Length / 1MB, 1)
Write-Host ""
Write-Host "[5/5] Done!" -ForegroundColor Green
Write-Host ""
Write-Host "  MSI Location : $OUT_MSI" -ForegroundColor White
Write-Host "  MSI Size     : $msiSize MB" -ForegroundColor White
Write-Host ""
Write-Host "  The installer will:" -ForegroundColor Gray
Write-Host "    - Install CryptX to C:\Program Files\CryptX\" -ForegroundColor Gray
Write-Host "    - Add a Desktop shortcut" -ForegroundColor Gray
Write-Host "    - Add a Start Menu entry" -ForegroundColor Gray
Write-Host "    - Register in Add/Remove Programs" -ForegroundColor Gray
Write-Host "    - Provide a clean uninstaller" -ForegroundColor Gray
Write-Host ""
