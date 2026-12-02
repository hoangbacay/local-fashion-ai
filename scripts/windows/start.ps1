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
function Assert-LocalDirectoryTree([string]$Path) {
    if ($Path -notmatch '^[A-Za-z]:\\' -or
        [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path)).DriveType -ne [IO.DriveType]::Fixed) {
        throw 'Use a fixed local drive.'
    }
    $chain = [Collections.Generic.Stack[string]]::new()
    $directory = [IO.DirectoryInfo]::new($Path)
    while ($null -ne $directory) {
        $chain.Push($directory.FullName)
        $directory = $directory.Parent
    }
    while ($chain.Count -gt 0) {
        Assert-LocalItem ($chain.Pop()) $true
    }
}
Assert-LocalDirectoryTree $PSScriptRoot
$Venv = Join-Path $RepoRoot '.venv'
$Scripts = Join-Path $Venv 'Scripts'
$Python = Join-Path $Scripts 'python.exe'
Assert-LocalItem (Join-Path $RepoRoot 'src') $true
Assert-LocalItem $Venv $true
Assert-LocalItem $Scripts $true
Assert-LocalItem $Python $false
$Config = Join-Path $Venv 'pyvenv.cfg'
Assert-LocalItem $Config $false
$HomeLines = @(Get-Content -LiteralPath $Config -Encoding UTF8 | Where-Object { $_ -match '^home\s*=' })
if ($HomeLines.Count -ne 1) {
    throw 'The venv must identify a single approved local interpreter.'
}
$BasePython = ($HomeLines[0] -replace '^home\s*=\s*', '').Trim()
if ($BasePython -notmatch '^[A-Za-z]:\\' -or $BasePython.Substring(2) -match '[:/\x00-\x1f]' -or
    -not [string]::Equals($BasePython, [IO.Path]::GetFullPath($BasePython),
        [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use a canonical local interpreter directory.'
}
Assert-LocalDirectoryTree $BasePython
Assert-LocalItem (Join-Path $BasePython 'python.exe') $false
$Lib = Join-Path $Venv 'Lib'
$Site = Join-Path $Lib 'site-packages'
Assert-LocalItem $Lib $true
Assert-LocalItem $Site $true
Assert-LocalItem (Join-Path $Site 'PIL') $true
Assert-LocalItem (Join-Path $Site 'pillow-13.0.0.dist-info') $true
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
site = venv / 'Lib' / 'site-packages'
packages = list(importlib.metadata.Distribution.discover(name='Pillow', path=[str(site)]))
if len(packages) != 1 or packages[0].version != '13.0.0':
    raise SystemExit('Unexpected Pillow version.')
sys.path.insert(0, str(site))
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
    & $Python -I -S -B -c $Code $RepoRoot $Mode
    $ExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $ExitCode
