<#
.SYNOPSIS
    Runs the mothership shots mission unattended and reports what the RPT says.

.DESCRIPTION
    Starts "hemtt launch default mothershipshots", waits for the game to quit (and stops it at the deadline),
    then prints the mission's log lines and the new pictures.

    Refuses to start while another Arma or a local Ollama model is running.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools\mothershipshots.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File tools\mothershipshots.ps1 -Binarize
#>
param (
    [int]$MaxMinutes = 15,
    [switch]$Binarize       # binarized models, as in a release build
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

if (Get-Process arma3_x64 -ErrorAction SilentlyContinue) { Write-Host "REFUSED: Arma is already running"; exit 2 }
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    if (@(ollama ps | Select-Object -Skip 1 | Where-Object { $_.Trim() }).Count -gt 0) { Write-Host "REFUSED: an Ollama model is loaded"; exit 2 }
}

$start = Get-Date
$deadline = $start.AddMinutes($MaxMinutes)
$launch = @("launch", "default", "mothershipshots")
if ($Binarize) { $launch += "--binarize" }
Start-Process hemtt -ArgumentList $launch -WorkingDirectory $repoRoot -NoNewWindow | Out-Null

# wait on the game, not on hemtt: hemtt sometimes returns while the game still runs
$game = $null
while (-not $game -and (Get-Date) -lt $start.AddMinutes(5)) {
    Start-Sleep -Seconds 3
    # our own game: the one whose command line names this mission, not just any Arma
    $own = Get-CimInstance Win32_Process -Filter "Name = 'arma3_x64.exe'" |
        Where-Object { $_.CommandLine -like "*mothershipshots*" } | Select-Object -First 1
    if ($own) { $game = Get-Process -Id $own.ProcessId -ErrorAction SilentlyContinue }
}
if (-not $game) { Write-Host "ERROR: the game did not start within 5 minutes"; exit 1 }
Write-Host "game started, PID $($game.Id)"

$timedOut = $false
while (-not $game.HasExited) {
    if ((Get-Date) -ge $deadline) {
        $timedOut = $true
        Stop-Process -Id $game.Id -Force
        break
    }
    Start-Sleep -Seconds 5
}
$minutes = [math]::Round(((Get-Date) - $start).TotalMinutes, 1)
if ($timedOut) { Write-Host "TIMEOUT: stopped the game after $minutes min" } else { Write-Host "game quit after $minutes min" }

# the RPT of this run
$rpt = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Arma 3") -Filter "arma3_x64_*.rpt" |
    Where-Object { $_.LastWriteTime -ge $start } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $rpt) { Write-Host "ERROR: no RPT of this run found"; exit 1 }
Write-Host "RPT: $($rpt.FullName)"
$lines = Get-Content $rpt.FullName
$lines | Where-Object { $_ -like "*``[cvo_mothership``]*" } | ForEach-Object { Write-Host $_ }
Write-Host "--- lines that name the addon, or known model problems"
$lines | Where-Object { $_ -match "mothership|Subskeleton|Warnings in|Cannot load texture|Error in expression" -and $_ -notlike "*``[cvo_mothership``]*" } |
    Select-Object -First 40 | ForEach-Object { Write-Host $_ }

# the pictures of this run
Write-Host "--- pictures"
Get-ChildItem (Join-Path ([Environment]::GetFolderPath("MyDocuments")) "Arma 3*") -Directory | ForEach-Object {
    Get-ChildItem $_.FullName -Recurse -Filter "*.png" -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -like "*cvo_mothership*" -and $_.LastWriteTime -ge $start }
} | ForEach-Object { Write-Host $_.FullName }

if ($timedOut -or -not ($lines | Where-Object { $_ -like "*mothershipshots``] done|true*" })) { Write-Host "RESULT: INCOMPLETE"; exit 1 }
Write-Host "RESULT: DONE"
