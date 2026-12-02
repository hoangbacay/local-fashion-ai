# Verify the one approved artifact candidate already present in local staging.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$WheelPath,
    [switch]$KeepOpen
)

$ErrorActionPreference = 'Stop'
if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    throw 'This verifier requires Windows.'
}

$ExpectedName = 'pillow-13.0.0-cp314-cp314-win_amd64.whl'
$ExpectedSize = 7281830
$ExpectedHash = 'f7cbb7a64e7ec664775195e4f81923bc8a93d9451b963f844e59118f63147a7a'
if ($WheelPath -notmatch '^[A-Za-z]:\\' -or $WheelPath.Substring(2) -match '[:/\x00-\x1f]') {
    throw 'Use an absolute local wheel path.'
}
$FullPath = [IO.Path]::GetFullPath($WheelPath)
if (-not [string]::Equals($WheelPath, $FullPath, [StringComparison]::OrdinalIgnoreCase) -or
    [IO.Path]::GetFileName($FullPath) -cne $ExpectedName) {
    throw 'Use the exact wheel filename and a canonical path.'
}
$Drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot($FullPath))
if ($Drive.DriveType -ne [IO.DriveType]::Fixed) {
    throw 'Use an approved staging directory on a fixed local drive.'
}
$Root = [IO.Path]::GetPathRoot($FullPath)
$Current = $Root
foreach ($Part in ($FullPath.Substring($Root.Length) -split '\\')) {
    $Current = [IO.Path]::Combine($Current, $Part)
    $Item = Get-Item -LiteralPath $Current -Force
    if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Reparse points are forbidden in the staging path.'
    }
}
if ($Item.PSIsContainer) {
    throw 'The wheel must be a regular local file.'
}

# Allow concurrent readers while denying ordinary writes and deletion.
$Stream = [IO.File]::Open($FullPath, [IO.FileMode]::Open,
    [IO.FileAccess]::Read, [IO.FileShare]::Read)
try {
    if ($Stream.Length -ne $ExpectedSize) {
        throw 'Wheel size does not match the pinned artifact.'
    }
    $Hasher = [Security.Cryptography.SHA256]::Create()
    try {
        $Hash = [BitConverter]::ToString($Hasher.ComputeHash($Stream)).Replace('-', '').ToLowerInvariant()
    } finally {
        $Hasher.Dispose()
    }
    if ($Hash -cne $ExpectedHash) {
        throw 'Wheel SHA-256 does not match the pinned artifact.'
    }

    if ($KeepOpen) {
        $Stream.Position = 0
        $Verified = [PSCustomObject]@{ Path = $FullPath; Hash = $Hash; Stream = $Stream }
        $Stream = $null
        $Verified
    } else {
        Write-Output "SHA-256 and size verified for $ExpectedName."
    }
} finally {
    if ($null -ne $Stream) {
        $Stream.Dispose()
    }
}
