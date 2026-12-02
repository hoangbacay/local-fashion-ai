# Run after approval of the local interpreter, wheel and installation.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$PythonExe,
    [Parameter(Mandatory = $true)][string]$WheelPath
)

$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'This setup script requires Windows.'
}

function Assert-RegularLocalPath([string]$Path, [bool]$Directory) {
    if ($Path -notmatch '^[A-Za-z]:\\' -or $Path.Substring(2) -match '[:/\x00-\x1f]' -or
        -not [string]::Equals($Path, [IO.Path]::GetFullPath($Path),
            [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Use an absolute canonical local path.'
    }
    $Drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($Path))
    if ($Drive.DriveType -ne [IO.DriveType]::Fixed) {
        throw 'Use a fixed local drive.'
    }
    $Root = [IO.Path]::GetPathRoot($Path)
    $Current = $Root
    foreach ($Part in ($Path.Substring($Root.Length) -split '\\')) {
        $Current = [IO.Path]::Combine($Current, $Part)
        $Item = Get-Item -LiteralPath $Current -Force
        if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Reparse points are forbidden in the setup path.'
        }
    }
    if ($Item.PSIsContainer -ne $Directory) {
        throw 'Use regular files and directories for setup.'
    }
}

Assert-RegularLocalPath $PSScriptRoot $true
$RepoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
Assert-RegularLocalPath (Join-Path $RepoRoot 'pyproject.toml') $false
Assert-RegularLocalPath (Join-Path $RepoRoot 'src\local_fashion_ai') $true
$Verifier = Join-Path $PSScriptRoot 'verify_download.ps1'
Assert-RegularLocalPath $Verifier $false
Assert-RegularLocalPath $PythonExe $false
if ([IO.Path]::GetFileName($PythonExe) -ine 'python.exe') {
    throw 'Use the approved standalone python.exe.'
}

$Venv = Join-Path $RepoRoot '.venv'
$VenvPython = Join-Path $Venv 'Scripts\python.exe'
$Verified = $null
$PreviousEnvironment = @{}
Push-Location -LiteralPath $RepoRoot
try {
    if (Test-Path -LiteralPath $Venv) {
        throw 'The project .venv already exists. Inspect it before attempting setup again.'
    }
    $Verified = & $Verifier -WheelPath $WheelPath -KeepOpen

    $CheckPython = @'
import sys
import sysconfig

valid = (
    sys.platform == 'win32'
    and sys.implementation.name == 'cpython'
    and sys.version_info[:2] == (3, 14)
    and sysconfig.get_platform() == 'win-amd64'
    and not sysconfig.get_config_var('Py_GIL_DISABLED')
    and sys.prefix == sys.base_prefix
)
raise SystemExit(0 if valid else 1)
'@
    & $PythonExe -I -S -B -c $CheckPython *> $null
    if ($LASTEXITCODE -ne 0) {
        throw 'The approved standalone CPython 3.14 x64 GIL interpreter is required.'
    }

    # The current location was selected by literal path. Without Force this must be new.
    New-Item -ItemType Directory -Path '.' -Name '.venv' -ErrorAction Stop | Out-Null
    Assert-RegularLocalPath $Venv $true
    if ([IO.Directory]::GetFileSystemEntries($Venv).Length -ne 0) {
        throw 'The project .venv became populated during setup.'
    }
    $InstallTemp = Join-Path $Venv 'install-temp'
    New-Item -ItemType Directory -Path '.venv' -Name 'install-temp' -ErrorAction Stop | Out-Null
    Assert-RegularLocalPath $InstallTemp $true
    $ScopedEnvironment = @{ TEMP = $InstallTemp; TMP = $InstallTemp; PIP_CONFIG_FILE = 'nul' }
    foreach ($Name in $ScopedEnvironment.Keys) {
        $PreviousEnvironment[$Name] = [Environment]::GetEnvironmentVariable($Name, 'Process')
        [Environment]::SetEnvironmentVariable($Name, $ScopedEnvironment[$Name], 'Process')
    }

    & $PythonExe -I -S -B -m venv --copies --without-pip $Venv
    if ($LASTEXITCODE -ne 0) {
        throw 'Project venv creation failed.'
    }
    Assert-RegularLocalPath $VenvPython $false
    Assert-RegularLocalPath (Join-Path $Venv 'pyvenv.cfg') $false
    # Bootstrap only pip bundled with the already approved CPython installation.
    & $VenvPython -I -S -B -m ensurepip --default-pip
    if ($LASTEXITCODE -ne 0) {
        throw 'Bundled pip bootstrap failed.'
    }

    $Parts = $Verified.Path.Substring(3).Split('\') |
        ForEach-Object { [Uri]::EscapeDataString($_) }
    $WheelUri = 'file:///' + $Verified.Path.Substring(0, 2) + '/' + ($Parts -join '/')
    $LockFile = Join-Path $InstallTemp 'approved-wheel.txt'
    [IO.File]::WriteAllText($LockFile, "Pillow @ $WheelUri --hash=sha256:$($Verified.Hash)`n",
        [Text.Encoding]::ASCII)

    # The verifier's read-only handle prevents ordinary modification during pip.
    Assert-RegularLocalPath $Verified.Path $false
    & $VenvPython -I -B -m pip --isolated --disable-pip-version-check --no-input install `
        --no-index --no-deps --require-hashes --only-binary=:all: --no-cache-dir --no-compile `
        -r $LockFile
    if ($LASTEXITCODE -ne 0) {
        throw 'Offline Pillow installation failed.'
    }

    $CheckInstalled = @'
import sys
from importlib.metadata import Distribution
from pathlib import Path

venv = Path(sys.argv[1])
site = venv / 'Lib' / 'site-packages'
packages = list(Distribution.discover(name='Pillow', path=[str(site)]))
valid = (
    Path(sys.prefix).resolve() == venv.resolve()
    and len(packages) == 1
    and packages[0].version == '13.0.0'
)
raise SystemExit(0 if valid else 1)
'@
    & $VenvPython -I -S -B -c $CheckInstalled $Venv
    if ($LASTEXITCODE -ne 0) {
        throw 'Installed Pillow metadata did not match the project venv and approved pin.'
    }
    $Marker = Join-Path $Venv 'lfa-install-complete'
    $MarkerStream = [IO.File]::Open($Marker, [IO.FileMode]::CreateNew,
        [IO.FileAccess]::Write, [IO.FileShare]::None)
    try {
        $MarkerBytes = [Text.Encoding]::ASCII.GetBytes('Pillow=13.0.0')
        $MarkerStream.Write($MarkerBytes, 0, $MarkerBytes.Length)
    } finally {
        $MarkerStream.Dispose()
    }
    Write-Output 'Project venv is ready for approved local testing.'
} finally {
    foreach ($Name in $PreviousEnvironment.Keys) {
        [Environment]::SetEnvironmentVariable($Name, $PreviousEnvironment[$Name], 'Process')
    }
    if ($null -ne $Verified) {
        $Verified.Stream.Dispose()
    }
    Pop-Location
}
