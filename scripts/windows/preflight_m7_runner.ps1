Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or
    $env:RUNNER_OS -cne 'Windows' -or $env:RUNNER_ARCH -cne 'X64' -or
    $env:GITHUB_EVENT_NAME -cne 'workflow_dispatch' -or $env:GITHUB_RUN_ATTEMPT -cne '1') {
    throw 'The first manual attempt on a standard GitHub-hosted Windows x64 runner is required.'
}

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$plan = Get-Content -LiteralPath (Join-Path $root 'security/windows-m7.source-plan.json') -Raw |
    ConvertFrom-Json
$imageVersion = $plan.runner_reference.tag.Split('/')[1]
if ($env:ImageVersion -cne $imageVersion) {
    throw "Runner image requires review. Expected $imageVersion, observed $env:ImageVersion."
}

function Assert-SignedFile([string]$Path, [string]$Publisher) {
    $item = Get-Item -LiteralPath $Path
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Required tool is not a regular local file: $($item.Name)"
    }
    $directory = $item.Directory
    while ($null -ne $directory) {
        $parent = Get-Item -LiteralPath $directory.FullName
        if ($parent.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Tool directory uses a reparse point.'
        }
        $directory = $directory.Parent
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $item.FullName
    if ($signature.Status -ne 'Valid' -or $null -eq $signature.SignerCertificate -or
        $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -cne $Publisher) {
        throw "Unexpected Authenticode identity for $($item.Name)."
    }
    $hash = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    Write-Host "$($item.Name) $($item.VersionInfo.FileVersion) $hash"
}

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
Assert-SignedFile $vswhere 'Microsoft Corporation'
$install = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($install)) {
    throw 'Visual Studio C++ x64 tools were not found.'
}
$toolset = (Get-Content -LiteralPath (Join-Path $install 'VC\Auxiliary\Build\Microsoft.VCToolsVersion.default.txt') -Raw).Trim()
if ($toolset -notmatch '^14\.44\.\d+$') {
    throw "MSVC toolset requires review: $toolset."
}
$tools = Join-Path $install "VC\Tools\MSVC\$toolset\bin\Hostx64\x64"
Assert-SignedFile (Join-Path $tools 'cl.exe') 'Microsoft Corporation'
Assert-SignedFile (Join-Path $tools 'link.exe') 'Microsoft Corporation'
$sdk = $plan.runner_reference.os_sdk.Split(' ')[-1]
$sdkBin = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin\$sdk\x64"
Assert-SignedFile (Join-Path $sdkBin 'rc.exe') 'Microsoft Corporation'

$pythonHome = Join-Path $env:RUNNER_TOOL_CACHE 'Python\3.14.11\x64'
$python = Join-Path $pythonHome 'python.exe'
Assert-SignedFile $python 'Python Software Foundation'
Assert-SignedFile (Join-Path $pythonHome 'python314.dll') 'Python Software Foundation'
& $python -I -S -B -c 'import struct,sys,sysconfig; raise SystemExit(not (sys.version_info[:3] == (3, 14, 11) and struct.calcsize("P") == 8 and sys._is_gil_enabled() and sysconfig.get_platform() == "win-amd64"))'
if ($LASTEXITCODE -ne 0) {
    throw 'The runner Python version or ABI differs from the M7 source plan.'
}
Write-Host "Verified Windows hosted build identity for image $imageVersion."
