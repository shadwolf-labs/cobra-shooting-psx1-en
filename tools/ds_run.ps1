# Run Cobra: The Shooting (SLPS-00312) in DuckStation following a list of steps, in the background, then keep
# its save file (main + video memory) as reference data. Output is game data: out/ or captures/.
#   powershell -File tools\ds_run.ps1 -Out out\ds\race1 -Steps "wait:8","key:K","wait:2","shot:menu","key:K" [-State file.sav]
# -KeyboardPad: pad 1 on keyboard keys for this run (the shared settings bind it to a game controller).
# -MuteCD: silence the CD's sound (narration, XA) for this run only, to record the sound chip alone.
# -Disc X.cue: run a test disc instead of the original.
# Keys: K=Cross, L=Circle, J=Square, I=Triangle, Return=Start, W/A/S/D=pad.
# -CDSpeed N: CD read and seek N times faster for this run (timing check).
# -NoCard: no memory cards in either slot for this run (as the port until saving exists, A20).
# Steps: at:SECONDS (wait until that many seconds after the start) | wait:SECONDS | key:NAME[+NAME...] (tools\ds_keys.ps1 names; K=Cross, Return=Start, W/A/S/D=pad)
#        shot:NAME (DuckStation screenshot, F12 -> NAME.png; window picture if none appears) | audio (start/stop DuckStation's lossless sound
#        recording, hotkey F9; the WAV files are moved to DIR at the end)
param([Parameter(Mandatory)][string]$Out, [Parameter(Mandatory)][string]$Steps, [string]$State = "", [switch]$MuteCD, [switch]$KeyboardPad, [switch]$NoCard, [string]$Disc = "", [int]$CDSpeed = 0, [string]$Slot = "A")
$ErrorActionPreference = "Stop"
$stepList = @($Steps -split "[,;\s]+" | Where-Object { $_ })   # (powershell -File may turn commas into spaces)
$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$ext = Join-Path $root "work\ds\$Slot"   # our own copies of the shared DuckStation (work/ds/A and B: two runs can go in parallel)
$ds = Join-Path $ext "duckstation-qt-x64-ReleaseLTCG.exe"
$resume = Join-Path $ext "savestates\SLPS-00312_resume.sav"
New-Item -ItemType Directory -Force $Out | Out-Null
$args = @("-batch")
if ($State) { $args += @("-statefile", "`"$((Resolve-Path $State).Path)`"") }
if (-not $Disc) { $Disc = Join-Path $root 'Space Adventure Cobra - The Shooting (Japan).cue' }
$args += @("--", "`"$((Resolve-Path $Disc).Path)`"")
if (Test-Path $resume) { Remove-Item $resume }
$videos = Join-Path $ext "videos"
New-Item -ItemType Directory -Force $videos | Out-Null
$before = @(Get-ChildItem $videos -Filter *.wav | ForEach-Object { $_.FullName })
$ini = Join-Path $ext "settings.ini"
# settings of this run, in our own copy
$body = [System.IO.File]::ReadAllText((Join-Path $ext "base.ini")) -replace "(?s)\r?\n\[CDROM\].*$", ""
$pad = "[Pad1]`r`nType = DigitalController`r`nCross = Keyboard/K`r`nCircle = Keyboard/L`r`nSquare = Keyboard/J`r`nTriangle = Keyboard/I`r`nStart = Keyboard/Return`r`nSelect = Keyboard/Backspace`r`nUp = Keyboard/W`r`nDown = Keyboard/S`r`nLeft = Keyboard/A`r`nRight = Keyboard/D`r`n"
$body = [regex]::Replace($body, "(?s)\[Pad1\].*?(?=\r?\n\[)", $pad)
$body = $body -replace "EnableGDBServer = true", "EnableGDBServer = false"
$extra = "`r`n[CDROM]"
if ($MuteCD) { $extra += "`r`nMuteCDAudio = true" }
if ($CDSpeed) { $extra += "`r`nReadSpeedup = $CDSpeed`r`nSeekSpeedup = $CDSpeed" }
if ($NoCard) { $extra += "`r`n`r`n[MemoryCards]`r`nCard1Type = None`r`nCard2Type = None" }
[System.IO.File]::WriteAllText($ini, $body.TrimEnd() + "`r`n" + $extra + "`r`n")
$p = Start-Process $ds -ArgumentList $args -PassThru
$t0 = Get-Date
try {
    foreach ($s in $stepList) {
        if ($p.HasExited) { throw 'DuckStation closed by itself' }
        $kind, $val = $s -split ":", 2
        switch ($kind) {
            "at"   { $ms = [int]([double]$val * 1000 - ((Get-Date) - $t0).TotalMilliseconds); if ($ms -gt 0) { Start-Sleep -Milliseconds $ms } }
            "wait" { Start-Sleep -Milliseconds ([int]([double]$val * 1000)) }
            "key"  { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "ds_keys.ps1") -ProcessId $p.Id -Keys ($val -split "\+") | Out-Null }
            "audio" { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "ds_keys.ps1") -ProcessId $p.Id -Keys F9 | Out-Null }
            "shot" {   # DuckStation's own screenshot (F12, game resolution; works when the window is minimised)
                $shots = Join-Path $ext "screenshots"
                $had = @(Get-ChildItem $shots -File -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
                & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "ds_keys.ps1") -ProcessId $p.Id -Keys F12 | Out-Null
                $new = $null
                for ($i = 0; $i -lt 20 -and -not $new; $i++) {
                    Start-Sleep -Milliseconds 100
                    $new = Get-ChildItem $shots -File -ErrorAction SilentlyContinue | Where-Object { $had -notcontains $_.FullName } | Select-Object -First 1
                }
                if ($new) { Start-Sleep -Milliseconds 200; Move-Item $new.FullName (Join-Path $Out "$val.png") -Force }
                else { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot "capture_window.ps1") -ProcessId $p.Id -Out (Join-Path $Out "$val.png") | Out-Null }
            }
            default { throw "unknown step $s" }
        }
    }
} finally {
    [void]$p.CloseMainWindow()
    if (-not $p.WaitForExit(30000)) { Stop-Process -Id $p.Id }
}
Get-ChildItem $videos -Filter *.wav | Where-Object { $before -notcontains $_.FullName } | ForEach-Object {
    Move-Item $_.FullName (Join-Path $Out $_.Name) -Force; "sound recording $(Join-Path $Out $_.Name)" }
if (Test-Path $resume) { Copy-Item $resume (Join-Path $Out "final.sav") -Force; "saved $(Join-Path $Out 'final.sav')" }
else { "no save file was written" }
