param([string]$Python = "python", [string]$Output = "$PSScriptRoot\dist")
$ErrorActionPreference = "Stop"
$Output = [IO.Path]::GetFullPath($Output)
if (Test-Path "$Output\ReelChisel") { throw "Choose a fresh output directory to preserve existing builds." }
New-Item -ItemType Directory -Force -Path $Output | Out-Null
& $Python "$PSScriptRoot\version_resource.py" "$Output\version.txt"
if ($LASTEXITCODE) { throw "Version generation failed" }
& $Python -m PyInstaller --collect-all pyaudiowpatch --collect-all tkinterdnd2 --copy-metadata tkinterdnd2 --version-file "$Output\version.txt" --add-data "$PSScriptRoot\word_worker.py;." --add-data "$PSScriptRoot\kokoro_worker.py;." --add-data "$PSScriptRoot\windows_voice.ps1;." --add-data "$PSScriptRoot\VERSION;." --add-data "$PSScriptRoot\guide;guide" --icon "$PSScriptRoot\ReelChisel.ico" --windowed --onedir --name ReelChisel --distpath $Output --workpath "$Output\work" --specpath $Output "$PSScriptRoot\desktop.py"
if ($LASTEXITCODE) { throw "Packaging failed" }
& $Python -m PyInstaller --console --onedir --name ReelChiselAgent --copy-metadata mcp --hidden-import uvicorn.logging --version-file "$Output\version.txt" --distpath "$Output\adapter" --workpath "$Output\work" --specpath $Output "$PSScriptRoot\agent_server.py"
if ($LASTEXITCODE) { throw "MCP packaging failed" }
Copy-Item "$Output\adapter\ReelChiselAgent" "$Output\ReelChisel\agent" -Recurse
Copy-Item "$PSScriptRoot\LICENSE" ,"$PSScriptRoot\README.md" "$Output\ReelChisel"
$check = Start-Process "$Output\ReelChisel\ReelChisel.exe" -ArgumentList "--check" -WindowStyle Hidden -Wait -PassThru
if ($check.ExitCode) { throw "Packaged Tk and media check failed" }
$media = Start-Process "$Output\ReelChisel\ReelChisel.exe" -ArgumentList "--check-media" -WindowStyle Hidden -Wait -PassThru
if ($media.ExitCode) { throw "Packaged media shelf check failed" }
$cutaway = Start-Process "$Output\ReelChisel\ReelChisel.exe" -ArgumentList "--check-broll" -WindowStyle Hidden -Wait -PassThru
if ($cutaway.ExitCode) { throw "Packaged B-roll check failed" }
$guide = Start-Process "$Output\ReelChisel\ReelChisel.exe" -ArgumentList "--check-help" -WindowStyle Hidden -Wait -PassThru
if ($guide.ExitCode) { throw "Packaged offline guide check failed" }
$personal = Start-Process "$Output\ReelChisel\ReelChisel.exe" -ArgumentList "--check-personal-voice" -WindowStyle Hidden -Wait -PassThru
if ($personal.ExitCode) { throw "Packaged personal voice check failed" }
$speech = Start-Process "$Output\ReelChisel\ReelChisel.exe" -ArgumentList "--check-narration" -WindowStyle Hidden -Wait -PassThru
if ($speech.ExitCode) { throw "Packaged narration check failed" }
& $Python "$PSScriptRoot\agent_smoke.py"  "$Output\ReelChisel\agent\ReelChiselAgent.exe"
if ($LASTEXITCODE) { throw "Packaged agent integration check failed" }
Write-Output "Verified $Output\ReelChisel\ReelChisel.exe"
$archive = Join-Path $Output "ReelChisel-Windows.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory("$Output\ReelChisel", $archive, [IO.Compression.CompressionLevel]::Optimal, $true)
$verify = Join-Path $Output "archive-check"
[IO.Compression.ZipFile]::ExtractToDirectory($archive, $verify)
$check = Start-Process "$verify\ReelChisel\ReelChisel.exe" -WorkingDirectory $verify -ArgumentList "--check" -WindowStyle Hidden -Wait -PassThru
if ($check.ExitCode) { throw "Extracted archive failed the packaged media check" }
$hash = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -LiteralPath "$archive.sha256" -Encoding ASCII -Value "$hash  ReelChisel-Windows.zip"
Write-Output "Verified $archive and wrote its SHA-256 checksum."
