$ErrorActionPreference = 'Stop'
& (Join-Path $PSScriptRoot 'start.ps1') -TestSuite
exit $LASTEXITCODE
