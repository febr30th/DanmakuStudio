[CmdletBinding()]
param(
    [string]$Python = "",
    [string]$Venv = ".venv-build",
    [switch]$SkipInstall,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
. (Join-Path $ProjectRoot "scripts\_common.ps1")

$BuildVenv = Resolve-ProjectPath -ProjectRoot $ProjectRoot -Path $Venv
$BuildPython = Get-VenvPythonPath -VenvPath $BuildVenv
$SpecFile = Join-Path $ProjectRoot "DanmakuStudio.spec"
$OutputDir = Join-Path $ProjectRoot "dist\DanmakuStudio"
$OutputExe = Join-Path $OutputDir "DanmakuStudio.exe"

Set-Location $ProjectRoot

if (-not (Test-Path -LiteralPath $SpecFile)) {
    throw "PyInstaller spec was not found: $SpecFile"
}

if ($SkipInstall) {
    Sync-LockedEnvironment -ProjectRoot $ProjectRoot -VenvPath $BuildVenv -CheckOnly
}
else {
    $Python = Resolve-PythonCommand -Python $Python
    Assert-SupportedPython -Python $Python
    Sync-LockedEnvironment -ProjectRoot $ProjectRoot -VenvPath $BuildVenv -Python $Python
}

Write-Host "Checking build imports..."
Invoke-CheckedCommand -FilePath $BuildPython -ArgumentList @(
    "-c",
    "import sys; print('Build interpreter:', sys.executable); print('Base Python:', sys.base_prefix)"
)
try {
    Invoke-CheckedCommand -FilePath $BuildPython -ArgumentList @(
        "-c",
        "import PyInstaller, danmakustudio; print('Build import check passed')"
    )
}
catch {
    throw (
        "Build imports failed in $BuildVenv. " +
        "Check the Base Python path printed above. If it points to an incompatible " +
        "Anaconda/Conda installation, rerun build_exe.ps1 without -SkipInstall and " +
        "without -Python to auto-select python.org Python, or pass -Python with " +
        "the full path to a compatible python.org python.exe. " +
        "The normal build synchronizes the environment with that interpreter. " +
        "Original error: $_"
    )
}

if ($CheckOnly) {
    Write-Host "Build environment is ready: $BuildPython"
    return
}

Write-Host "Testing the locked build environment..."
& (Join-Path $ProjectRoot "test.ps1") -Venv $BuildVenv -NoSetup

Write-Host "Building DanmakuStudio..."
Invoke-CheckedCommand -FilePath $BuildPython -ArgumentList @(
    "-m", "PyInstaller", "--noconfirm", "--clean", $SpecFile
)

$ConfigSource = Join-Path $ProjectRoot "danmakustudio.yaml"
if (Test-Path -LiteralPath $ConfigSource) {
    New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
    Copy-Item -LiteralPath $ConfigSource -Destination $OutputDir -Force
}

if (-not (Test-Path -LiteralPath $OutputExe)) {
    throw "Build finished, but executable was not found: $OutputExe"
}

Write-Host "Checking packaged EXE startup..."
$SmokeReport = Join-Path $OutputDir ("startup-check-{0}.txt" -f [guid]::NewGuid().ToString("N"))
$SmokeProcess = Start-Process -FilePath $OutputExe -ArgumentList @(
    "--smoke-test", ('"{0}"' -f $SmokeReport)
) -WorkingDirectory $OutputDir -WindowStyle Hidden -PassThru
if (-not $SmokeProcess.WaitForExit(30000)) {
    $SmokeProcess.Kill()
    throw "Packaged EXE startup check timed out."
}
if (-not (Test-Path -LiteralPath $SmokeReport)) {
    throw "Packaged EXE failed before producing a startup report (exit $($SmokeProcess.ExitCode))."
}
$SmokeResult = Get-Content -LiteralPath $SmokeReport -Raw
if ($SmokeProcess.ExitCode -ne 0 -or $SmokeResult.Trim() -ne "OK") {
    throw "Packaged EXE startup check failed: $SmokeResult"
}
Remove-Item -LiteralPath $SmokeReport
Write-Host "Packaged EXE startup check passed."

Write-Host ""
Write-Host "Done: $OutputExe"
Write-Host "Run it by double-clicking the exe, or from PowerShell:"
Write-Host "  $OutputExe"
