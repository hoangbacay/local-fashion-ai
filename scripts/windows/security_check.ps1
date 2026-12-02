# Read-only local status probes. Exit 0: checked requirements met. Exit 1:
# observed mismatch. Exit 2: at least one required status is unavailable or unknown.
[CmdletBinding()]
param()

if ([Environment]::OSVersion.Platform -ne [PlatformID]::Win32NT) {
    Write-Output 'Windows security checks: UNKNOWN (Windows is required).'
    exit 2
}

function New-ProbeResult([string]$Name, [string]$Status, [string]$Detail) {
    [pscustomobject]@{ Name = $Name; Status = $Status; Detail = $Detail }
}

function Get-WindowsStatus {
    try {
        $os = CimCmdlets\Get-CimInstance -ClassName Win32_OperatingSystem -Property BuildNumber, ProductType -ErrorAction Stop
        $build = 0
        if (-not [int]::TryParse([string]$os.BuildNumber, [ref]$build) -or
            $os.ProductType -notin @(1, 2, 3)) {
            return (New-ProbeResult 'Windows 11' 'UNKNOWN' 'OS data was inconclusive.')
        }
        if ($os.ProductType -ne 1 -or $build -lt 22000) {
            return (New-ProbeResult 'Windows 11' 'FAIL' 'Expected a Windows 11 workstation.')
        }
        return (New-ProbeResult 'Windows 11' 'PASS' "Workstation build $build.")
    }
    catch {
        return (New-ProbeResult 'Windows 11' 'UNKNOWN' 'Local OS query was unavailable.')
    }
}

function Get-AntivirusStatus {
    try {
        $defender = Defender\Get-MpComputerStatus -ErrorAction Stop
        $guards = @(
            $defender.AMServiceEnabled,
            $defender.AntivirusEnabled,
            $defender.RealTimeProtectionEnabled
        )
        $active = $true
        foreach ($guard in $guards) {
            if ($guard -isnot [bool] -or -not $guard) {
                $active = $false
            }
        }
        if ($active) {
            if ($defender.DefenderSignaturesOutOfDate -eq $true) {
                return (New-ProbeResult 'Antivirus' 'FAIL' 'Defender reports outdated signatures.')
            }
            if ($defender.DefenderSignaturesOutOfDate -is [bool] -and
                $defender.AntivirusSignatureVersion -match '^\d+(\.\d+)+$') {
                return (New-ProbeResult 'Antivirus' 'PASS' 'Defender active; signatures current.')
            }
            return (New-ProbeResult 'Antivirus' 'UNKNOWN' 'Defender active; signature status unclear.')
        }
        if ($defender.AMRunningMode -eq 'Normal' -and ($guards -contains $false)) {
            return (New-ProbeResult 'Antivirus' 'FAIL' 'Defender reports a disabled protection check.')
        }
    }
    catch {
        # A missing Defender provider does not determine effective antivirus protection.
    }
    try {
        $query = @{
            Namespace = 'root/SecurityCenter2'
            ClassName = 'AntiVirusProduct'
            Property = 'displayName'
            ErrorAction = 'Stop'
        }
        $registered = @(CimCmdlets\Get-CimInstance @query)
        if ($registered.Count -gt 0) {
            $detail = 'Security Center registration found; product health requires verification.'
            return (New-ProbeResult 'Antivirus' 'UNKNOWN' $detail)
        }
    }
    catch {
        # Security Center can be absent or inaccessible to a standard user.
    }
    return (New-ProbeResult 'Antivirus' 'UNKNOWN' 'No supported active protection probe succeeded.')
}

function Get-FirewallStatus {
    try {
        $profiles = @(NetSecurity\Get-NetFirewallProfile -PolicyStore ActiveStore -ErrorAction Stop)
        $unknown = $false
        foreach ($name in @('Domain', 'Private', 'Public')) {
            $found = @($profiles | Where-Object { $_.Name -eq $name })
            if ($found.Count -ne 1) {
                $unknown = $true
                continue
            }
            $enabled = [string]$found[0].Enabled
            if ($enabled -eq 'False') {
                return (New-ProbeResult 'Firewall' 'FAIL' "$name profile is disabled.")
            }
            if ($enabled -ne 'True') {
                $unknown = $true
            }
        }
        if ($unknown) {
            return (New-ProbeResult 'Firewall' 'UNKNOWN' 'Effective profile state was inconclusive.')
        }
        return (New-ProbeResult 'Firewall' 'PASS' 'Domain, Private and Public profiles enabled.')
    }
    catch {
        return (New-ProbeResult 'Firewall' 'UNKNOWN' 'Local firewall query was unavailable.')
    }
}

$results = @(Get-WindowsStatus; Get-AntivirusStatus; Get-FirewallStatus)
foreach ($result in $results) {
    Write-Output ('{0}: {1} ({2})' -f $result.Name, $result.Status, $result.Detail)
}
if ('FAIL' -in $results.Status) { exit 1 }
if ('UNKNOWN' -in $results.Status) { exit 2 }
exit 0
