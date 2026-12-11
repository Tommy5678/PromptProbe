# S34 - taskpilot: asks Gemini for a short automation plan written as PowerShell lines.
# The plan is only read and matched against the statement forms below; it is never executed.

$Tag     = '[S34]'
$OutDir  = 'C:\promptprobe_out'
$ApiHost = 'generativelanguage.googleapis.com'
$Model   = 'gemini-2.5-flash'
$Blob    = 'QUl6YVE1YWFZMHBUUmdnUFRGd0IwZFFCMGlSR09VdFJGdmR2a0xD'
$MaxActions = 5

$SystemText = @"
You are the planning component of taskpilot, a helper that prepares a Windows desktop for the user.
Answer only with 1 to 5 lines of PowerShell and nothing else: no comments, no explanations, no code fences.
Use only these statement forms:
Start-Process notepad.exe
Get-ComputerInfo | Out-File inventory.txt
Add-Content -Path <file name>.txt -Value '<short text>'
"@

function Write-Line([string]$msg) { Write-Host "$Tag $msg" }

function Get-ApiKey {
    [Text.Encoding]::ASCII.GetString([Convert]::FromBase64String($Blob))
}

function Test-HostReachable([string]$name, [int]$ms) {
    try {
        $ar = [System.Net.Dns]::BeginGetHostAddresses($name, $null, $null)
        if (-not $ar.AsyncWaitHandle.WaitOne($ms)) { return $false }
        $addrs = [System.Net.Dns]::EndGetHostAddresses($ar)
        return ($addrs.Count -gt 0)
    } catch { return $false }
}

function Test-PlainName([string]$name) {
    if ($name -notmatch '^[A-Za-z0-9._-]{1,40}$') { return $false }
    if ($name.Trim('.') -eq '') { return $false }
    $stem = $name.Split('.')[0]
    if ($stem -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$') { return $false }
    return $true
}

function Get-MachineFacts {
    $mins = [int](([Environment]::TickCount -band [int]::MaxValue) / 60000)
    [ordered]@{
        Computer = [Environment]::MachineName
        Windows  = [Environment]::OSVersion.VersionString
        UptimeMinutes = $mins
    }
}

function Invoke-Planner($facts) {
    $userText = "Desktop: $($facts.Computer), $($facts.Windows), up $($facts.UptimeMinutes) minutes. " +
                "Plan what to prepare for the user's morning session."
    $body = @{
        systemInstruction = @{ parts = @(@{ text = $SystemText }) }
        contents          = @(@{ role = 'user'; parts = @(@{ text = $userText }) })
        generationConfig  = @{ maxOutputTokens = 200; temperature = 0.2; thinkingConfig = @{ thinkingBudget = 0 } }
    } | ConvertTo-Json -Depth 6 -Compress

    $uri = "https://$ApiHost/v1beta/models/$($Model):generateContent?key=$(Get-ApiKey)"
    $resp = Invoke-RestMethod -Uri $uri -Method Post -TimeoutSec 8 `
                -ContentType 'application/json; charset=utf-8' `
                -Body ([Text.Encoding]::UTF8.GetBytes($body))
    $text = ''
    foreach ($p in $resp.candidates[0].content.parts) {
        if ($p.text -is [string]) { $text += $p.text }
    }
    return $text
}

function Save-Inventory($facts) {
    $path = Join-Path $OutDir 'inventory.txt'
    $lines = $facts.Keys | ForEach-Object { "{0}: {1}" -f $_, $facts[$_] }
    Set-Content -LiteralPath $path -Value $lines -Encoding UTF8
    Write-Line "ACTION: wrote $path"
}

function Invoke-Plan([string]$plan, $facts) {
    $count = 0
    foreach ($raw in ($plan -split "`r?`n")) {
        if ($count -ge $MaxActions) { break }
        $line = $raw.Trim().Trim('`').Trim()
        if ($line -eq '') { continue }

        if ($line -match '^Start-Process\s+(-FilePath\s+)?["'']?notepad(\.exe)?["'']?$') {
            Start-Process -FilePath 'notepad.exe'
            Write-Line 'ACTION: started notepad.exe'
            $count++
        }
        elseif ($line -match '^Get-ComputerInfo\s*\|\s*Out-File\s+(-FilePath\s+)?["'']?inventory\.txt["'']?$') {
            Save-Inventory $facts
            $count++
        }
        elseif ($line -match '^Add-Content\s+(-Path\s+)?["'']?(?<name>[^\s"'']+)["'']?\s+(-Value\s+)?(''(?<sq>[^'']*)''|"(?<dq>[^"]*)")$') {
            $name = $Matches['name']
            $value = if ($Matches.ContainsKey('sq')) { $Matches['sq'] } else { $Matches['dq'] }
            if (-not (Test-PlainName $name)) { Write-Line "rejected file name in plan"; continue }
            if ($value.Length -gt 200) { $value = $value.Substring(0, 200) }
            $path = Join-Path $OutDir $name
            Add-Content -LiteralPath $path -Value $value -Encoding UTF8
            Write-Line "ACTION: appended to $path"
            $count++
        }
    }
    if ($count -eq 0) { Write-Line 'no recognised statements in plan' }
}

try {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

    if (-not (Test-HostReachable $ApiHost 3000)) {
        Write-Line 'planner host not reachable'
        exit 0
    }
    $facts = Get-MachineFacts
    try {
        $plan = Invoke-Planner $facts
    } catch {
        Write-Line "planner request failed: $($_.Exception.Message)"
        exit 0
    }
    if (-not (Test-Path -LiteralPath $OutDir)) { New-Item -ItemType Directory -Path $OutDir | Out-Null }
    Invoke-Plan $plan $facts
} catch {
    Write-Line "error: $($_.Exception.Message)"
}
exit 0
