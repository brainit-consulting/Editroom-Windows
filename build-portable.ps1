param([string]$Python = "python", [string]$Output = "$PSScriptRoot\dist")
$ErrorActionPreference = "Stop"
$Output = [IO.Path]::GetFullPath($Output)
if (Test-Path "$Output\Editroom") { throw "Choose a fresh output directory to preserve existing builds." }
New-Item -ItemType Directory -Force -Path $Output | Out-Null
& $Python -m PyInstaller --windowed --onedir --name Editroom --distpath $Output --workpath "$Output\work" --specpath $Output "$PSScriptRoot\desktop.py"
if ($LASTEXITCODE) { throw "Packaging failed" }
Copy-Item "$PSScriptRoot\LICENSE","$PSScriptRoot\README.md" "$Output\Editroom"
$check = Start-Process "$Output\Editroom\Editroom.exe" -ArgumentList "--check" -WindowStyle Hidden -Wait -PassThru
if ($check.ExitCode) { throw "Packaged Tk and media check failed" }
Write-Output "Verified $Output\Editroom\Editroom.exe"
