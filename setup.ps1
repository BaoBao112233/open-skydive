# Cài Jarvis One vào .venv của thư mục này. Chạy lại bao nhiêu lần cũng được.
param([switch]$Dev, [switch]$App)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Invoke-Checked([string]$Exe, [string[]]$Arguments) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe thất bại (mã $LASTEXITCODE)" }
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$uv = Get-Command uv -ErrorAction SilentlyContinue
if (-not (Test-Path $python)) {
    if ($uv) { Invoke-Checked $uv.Source @('venv', '--python', '3.12', '.venv') }
    else { Invoke-Checked 'py' @('-3.12', '-m', 'venv', '.venv') }
}
$brain = if ($Dev) { './brain[dev]' } else { './brain' }
$packages = @('-e', $brain, '-e', './hub', 'pillow')
if ($Dev) { $packages += @('pytest', 'pytest-xdist', 'ruff') }
if ($uv) { Invoke-Checked $uv.Source (@('pip', 'install', '--python', $python) + $packages) }
else { Invoke-Checked $python (@('-m', 'pip', 'install') + $packages) }
Invoke-Checked $python @('-m', 'jarvis_hub', 'providers')
if ($App) {
    # Cần Node.js và Rust (rustup). Lần đầu mất vài phút.
    Push-Location 'app\desktop'
    try {
        Invoke-Checked 'npm.cmd' @('ci')
        Invoke-Checked 'npx.cmd' @('tauri', 'build', '--no-bundle')
    } finally { Pop-Location }
}
Write-Host 'Xong. Mở start.cmd để chạy.'
