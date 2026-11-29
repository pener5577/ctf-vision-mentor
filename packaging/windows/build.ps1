[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][ValidatePattern('^[0-9]+\.[0-9]+\.[0-9]+$')][string]$Version,
    [string]$PythonExe,
    [string]$IsccPath,
    [string]$OutputDir
)
$ErrorActionPreference = 'Stop'
# Relative paths are resolved against the caller's directory, not the spec directory.
$driver = Join-Path $PSScriptRoot 'build.py'
$argv = @($driver, '--version', $Version)
if ($IsccPath) { $argv += @('--iscc', $IsccPath) }
if ($OutputDir) { $argv += @('--output', $OutputDir) }
if ($PythonExe) {
    if (Test-Path -LiteralPath $PythonExe -PathType Leaf) { $PythonExe = (Resolve-Path -LiteralPath $PythonExe).Path }
    & $PythonExe @argv
} else {
    & py -3.14 @argv
}
exit $LASTEXITCODE
