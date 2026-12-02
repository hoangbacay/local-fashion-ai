# Probe an already approved local CPython interpreter.
# Exit 0: checked requirements met. Exit 1: mismatch. Exit 2: probe unavailable.
[CmdletBinding()]
param([string]$PythonPath = '')

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    Write-Output 'Python environment: UNKNOWN (Windows is required for this probe).'
    exit 2
}

if ($PythonPath -notmatch '^[A-Za-z]:[\\/]' -or
    $PythonPath.Substring(2).Contains(':') -or
    $PythonPath -match '(^|[\\/])\.\.([\\/]|$)') {
    Write-Output 'Python executable: FAIL (choose an absolute path to local python.exe).'
    exit 1
}

try {
    $absolute = [IO.Path]::GetFullPath($PythonPath)
    if ([IO.Path]::GetFileName($absolute) -ine 'python.exe') {
        Write-Output 'Python executable: FAIL (expected python.exe).'
        exit 1
    }
    $root = [IO.Path]::GetPathRoot($absolute)
    $drive = [IO.DriveInfo]::new($root)
    if ($drive.DriveType -notin @([IO.DriveType]::Fixed, [IO.DriveType]::Removable, [IO.DriveType]::Ram)) {
        Write-Output 'Python executable: FAIL (a local drive is required).'
        exit 1
    }
    $current = $root
    # Check each segment before descending so reparse points cannot redirect the probe.
    foreach ($part in ($absolute.Substring($root.Length) -split '[\\/]')) {
        $current = [IO.Path]::Combine($current, $part)
        $entry = Get-Item -LiteralPath $current -Force -ErrorAction Stop
        if (($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            Write-Output 'Python executable: FAIL (reparse paths are unsupported).'
            exit 1
        }
    }
    if ($entry.PSIsContainer) {
        Write-Output 'Python executable: FAIL (expected a regular executable file).'
        exit 1
    }
}
catch {
    Write-Output 'Python executable: UNKNOWN (could not verify the supplied file).'
    exit 2
}

# Keep Python source free of double quotes for Windows PowerShell native argument passing.
$probe = @'
import json
import os
import struct
import sys
import sysconfig
from importlib import metadata

for key in ('_PYTHON_HOST_PLATFORM', 'TCL_LIBRARY', 'TK_LIBRARY', 'TCLLIBPATH'):
    os.environ.pop(key, None)

report = {
    'python_version': '.'.join(map(str, sys.version_info[:3])),
    'python_matches': (
        sys.platform == 'win32'
        and sys.implementation.name == 'cpython'
        and sys.version_info[:2] == (3, 14)
        and sys.version_info.releaselevel == 'final'
        and struct.calcsize('P') == 8
        and sysconfig.get_platform() == 'win-amd64'
        and sysconfig.get_config_var('Py_GIL_DISABLED') in (None, 0, '0')
        and getattr(sys, '_is_gil_enabled', lambda: False)()
    ),
    'tcl_status': 'UNKNOWN',
    'tcl_version': '',
    'tk_compiled': '',
    'pillow_status': 'UNKNOWN',
}

if report['python_matches']:
    try:
        import tkinter
    except ImportError:
        report['tcl_status'] = 'FAIL'
    else:
        try:
            report['tcl_version'] = str(tkinter.Tcl().call('info', 'patchlevel'))
            report['tk_compiled'] = str(tkinter.TkVersion)
            report['tcl_status'] = 'PASS'
        except (tkinter.TclError, OSError):
            pass

    try:
        locations = sorted({sysconfig.get_path(name) for name in ('purelib', 'platlib')})
        pillows = list(metadata.Distribution.discover(name='Pillow', path=locations))
        if len(pillows) <= 1:
            report['pillow_status'] = (
                'PASS' if pillows and pillows[0].version == '13.0.0' else 'FAIL'
            )
    except (OSError, ValueError, TypeError):
        pass

print(json.dumps(report))
'@

try {
    # Isolated mode, bytecode writes disabled, and no site scripts or .pth execution.
    $lines = @(& $entry.FullName '-I' '-B' '-S' '-c' $probe 2>$null)
    if ($LASTEXITCODE -ne 0 -or $lines.Count -ne 1) {
        throw 'Probe failed.'
    }
    $report = $lines[0] | ConvertFrom-Json -ErrorAction Stop
    if ($report.python_matches -isnot [bool] -or $report.python_version -notmatch '^\d+\.\d+\.\d+$') {
        throw 'Invalid probe result.'
    }
}
catch {
    Write-Output 'Python environment: UNKNOWN (the interpreter probe did not complete).'
    exit 2
}

if (-not $report.python_matches) {
    Write-Output "CPython 3.14 x64 with GIL: FAIL (reported version $($report.python_version))."
    exit 1
}
Write-Output "CPython 3.14 x64 with GIL: PASS ($($report.python_version))."

$tclStatus = $report.tcl_status
if ($tclStatus -eq 'PASS' -and $report.tcl_version -match '^\d+(\.\d+){1,2}$' -and
    $report.tk_compiled -match '^\d+\.\d+$') {
    Write-Output "Tcl: PASS ($($report.tcl_version)). Tk build version: $($report.tk_compiled)."
}
elseif ($tclStatus -eq 'FAIL') {
    Write-Output 'Tcl/Tk: FAIL (built-in Tkinter could not be imported).'
}
else {
    $tclStatus = 'UNKNOWN'
    Write-Output 'Tcl/Tk: UNKNOWN (Tcl could not be verified without creating a window).'
}

$pillowStatus = $report.pillow_status
switch ($pillowStatus) {
    'PASS' { Write-Output 'Pillow: PASS (13.0.0 installed metadata). Import was not tested.' }
    'FAIL' { Write-Output 'Pillow: FAIL (expected installed metadata for 13.0.0).' }
    default {
        $pillowStatus = 'UNKNOWN'
        Write-Output 'Pillow: UNKNOWN (installed metadata was inconclusive).'
    }
}
Write-Output 'Tk display and image processing: NOT RUN.'
if ('FAIL' -in @($tclStatus, $pillowStatus)) { exit 1 }
if ('UNKNOWN' -in @($tclStatus, $pillowStatus)) { exit 2 }
exit 0
