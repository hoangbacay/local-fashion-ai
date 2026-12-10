Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or
    $env:RUNNER_OS -cne 'Windows' -or $env:RUNNER_ARCH -cne 'X64' -or
    $env:GITHUB_EVENT_NAME -cne 'push' -or $env:GITHUB_RUN_ATTEMPT -cne '1' -or
    $env:GITHUB_REF -cne 'refs/heads/m7/windows-build-run-1') {
    throw 'The first authorized attempt on a standard hosted Windows x64 runner is required.'
}
$event = Get-Content -LiteralPath $env:GITHUB_EVENT_PATH -Raw | ConvertFrom-Json
if ($event.before -cne ('0' * 40)) {
    throw 'M7 artifact build may only run on creation of the one-run branch.'
}

$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$plan = Get-Content -LiteralPath (Join-Path $root 'security/windows-m7.source-plan.json') -Raw |
    ConvertFrom-Json
$imageVersion = $plan.runner_reference.image_version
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
$sdkRoot = Join-Path ${env:ProgramFiles(x86)} 'Windows Kits\10'
$vcRoot = Join-Path $install "VC\Tools\MSVC\$toolset"
$includes = @(
    (Join-Path $vcRoot 'include'), (Join-Path $sdkRoot "Include\$sdk\ucrt"),
    (Join-Path $sdkRoot "Include\$sdk\shared"), (Join-Path $sdkRoot "Include\$sdk\um"),
    (Join-Path $sdkRoot "Include\$sdk\winrt")
)
$libraries = @(
    (Join-Path $vcRoot 'lib\x64'), (Join-Path $sdkRoot "Lib\$sdk\ucrt\x64"),
    (Join-Path $sdkRoot "Lib\$sdk\um\x64")
)
foreach ($dir in @($includes + $libraries)) {
    if (-not (Test-Path -LiteralPath $dir -PathType Container)) {
        throw 'The reviewed MSVC and SDK headers and libraries are required.'
    }
}

$pythonHome = Join-Path $env:RUNNER_TOOL_CACHE 'Python\3.14.11\x64'
$python = Join-Path $pythonHome 'python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    $catalog = Get-Content -LiteralPath (Join-Path $root 'security/windows-m7.candidate.json') -Raw |
        ConvertFrom-Json
    $pin = $catalog.reference_interpreter
    $private = Join-Path $env:RUNNER_TEMP ('lfa-m7-python-' + [Guid]::NewGuid().ToString('N'))
    New-Item -Path $private -ItemType Directory | Out-Null
    $installer = Join-Path $private $pin.filename
    Invoke-WebRequest -UseBasicParsing -Uri $pin.url -OutFile $installer
    $size = (Get-Item -LiteralPath $installer).Length
    $hash = (Get-FileHash -LiteralPath $installer -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($size -ne $pin.size -or $hash -cne $pin.sha256) {
        throw 'The CPython installer differs from the reviewed artifact.'
    }
    Assert-SignedFile $installer 'Python Software Foundation'
    $pythonHome = Join-Path $private 'runtime'
    $arguments = @(
        '/quiet', 'InstallAllUsers=0', "TargetDir=`"$pythonHome`"", 'Include_launcher=0',
        'Include_pip=0', 'Include_test=0', 'Include_tcltk=1', 'PrependPath=0'
    )
    $process = Start-Process -FilePath $installer -ArgumentList $arguments -Wait -PassThru
    if ($process.ExitCode -ne 0) {
        throw "The reviewed CPython runner setup failed with exit code $($process.ExitCode)."
    }
    $python = Join-Path $pythonHome 'python.exe'
}
Assert-SignedFile $python 'Python Software Foundation'
Assert-SignedFile (Join-Path $pythonHome 'python314.dll') 'Python Software Foundation'
foreach ($file in @('include\Python.h', 'libs\python314.lib', 'libs\python3.lib')) {
    $content = Get-Item -LiteralPath (Join-Path $pythonHome $file)
    if ($content.PSIsContainer -or ($content.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Unexpected CPython build input: $file."
    }
    $sha = (Get-FileHash -LiteralPath $content.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    Write-Host "$file $sha"
}
& $python -I -S -B -c 'import struct,sys,sysconfig; raise SystemExit(not (sys.version_info[:3] == (3, 14, 11) and struct.calcsize("P") == 8 and sys._is_gil_enabled() and sysconfig.get_platform() == "win-amd64"))'
if ($LASTEXITCODE -ne 0) {
    throw 'The runner Python version or ABI differs from the M7 source plan.'
}
$stage = Join-Path $env:RUNNER_TEMP ('lfa-m7-stage-' + [Guid]::NewGuid().ToString('N'))
@(
    "LFA_M7_PYTHON=$python", "LFA_M7_STAGE=$stage", "LFA_M7_MSVC_BIN=$tools",
    "LFA_M7_SDK_BIN=$sdkBin", "VCToolsInstallDir=$vcRoot", "INCLUDE=$($includes -join ';')",
    "LIB=$($libraries -join ';')"
) | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
Write-Host "Verified Windows hosted build identity for image $imageVersion."
