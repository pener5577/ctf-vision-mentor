param([string]$InstallDir = 'D:\Program Files\PuzzleSolver_Pro_v2.1.8')

$dataDir = Join-Path $InstallDir 'Byxs20-Data'
$python = Join-Path $dataDir 'runtime\python.exe'
$entry = Join-Path $dataDir 'main.py'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or -not (Test-Path -LiteralPath $entry -PathType Leaf)) {
    throw 'PuzzleSolver-Pro runtime or main.py is missing. Specify the installed folder with -InstallDir.'
}

Push-Location -LiteralPath $dataDir
try {
    & $python 'main.py'
    if ($LASTEXITCODE -ne 0) { throw "PuzzleSolver-Pro exited with code $LASTEXITCODE" }
} finally {
    Pop-Location
}
