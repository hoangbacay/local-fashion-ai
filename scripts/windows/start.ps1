# Run the local desktop, or its tests, from the separately approved project venv.
[CmdletBinding()]
param([switch]$TestSuite)

$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'The launcher is intended for Windows.'
}

$RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
if ($RepoRoot.StartsWith('\\')) {
    throw 'Use a local project directory.'
}
$drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($RepoRoot))
if ($drive.DriveType -ne [IO.DriveType]::Fixed) {
    throw 'Use a fixed local drive.'
}
function Assert-LocalItem([string]$Path, [bool]$Directory) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -ne $Directory -or
        ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'The approved project environment must use regular local paths.'
    }
}
foreach ($ancestor in @($RepoRoot, $PSScriptRoot, (Join-Path $RepoRoot 'scripts'))) {
    $directory = [IO.DirectoryInfo]::new($ancestor)
    while ($null -ne $directory) {
        Assert-LocalItem $directory.FullName $true
        $directory = $directory.Parent
    }
}
$Venv = Join-Path $RepoRoot '.venv'
$Scripts = Join-Path $Venv 'Scripts'
$Python = Join-Path $Scripts 'python.exe'
Assert-LocalItem (Join-Path $RepoRoot 'src') $true
Assert-LocalItem $Venv $true
Assert-LocalItem $Scripts $true
Assert-LocalItem $Python $false
Assert-LocalItem (Join-Path $Venv 'pyvenv.cfg') $false
$Marker = Join-Path $Venv 'lfa-install-complete'
Assert-LocalItem $Marker $false
if ((Get-Item -LiteralPath $Marker).Length -ne 13 -or
    [IO.File]::ReadAllText($Marker) -cne 'Pillow=13.0.0') {
    throw 'The approved offline setup has not completed.'
}

$Code = @'
import importlib.metadata
import platform
import runpy
import struct
import sys
import sysconfig
import tempfile
import unittest
from pathlib import Path

root = Path(sys.argv[1])
venv = root / '.venv'
if (
    Path(sys.prefix).resolve() != venv.resolve()
    or sys.version_info[:2] != (3, 14)
    or platform.machine().upper() not in {'AMD64', 'X86_64'}
    or struct.calcsize('P') != 8
    or sysconfig.get_config_var('Py_GIL_DISABLED') not in (None, 0, '0')
    or not getattr(sys, '_is_gil_enabled', lambda: False)()
):
    raise SystemExit('The approved CPython 3.14 x64 GIL venv is required.')
try:
    version = importlib.metadata.version('Pillow')
except importlib.metadata.PackageNotFoundError:
    raise SystemExit('The approved Pillow installation is required.') from None
if version != '13.0.0':
    raise SystemExit('Unexpected Pillow version.')
sys.path.insert(0, str(root / 'src'))
if sys.argv[2] == 'test':
    with tempfile.TemporaryDirectory(dir=venv, prefix='lfa-tests-') as temporary:
        tempfile.tempdir = temporary
        suite = unittest.TestSuite()
        for name in ('unit', 'imaging'):
            suite.addTests(unittest.TestLoader().discover(str(root / 'tests' / name)))
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        raise SystemExit(0 if result.wasSuccessful() and result.testsRun else 1)
runpy.run_module('local_fashion_ai.desktop', run_name='__main__')
'@

$Mode = 'desktop'
if ($TestSuite) { $Mode = 'test' }
Push-Location -LiteralPath $RepoRoot
try {
    & $Python -I -B -c $Code $RepoRoot $Mode
    $ExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $ExitCode
