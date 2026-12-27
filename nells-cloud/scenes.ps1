# DeepSeek writes (or revises, when notes-<id>.md exists) the shots in parallel; Blender drafts them, 3 at a time; crashes go back, up to 3 times.
param([string[]]$Scenes = @('s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'), [switch]$DraftOnly)
$ErrorActionPreference = 'Stop'; $d = Split-Path -Parent $MyInvocation.MyCommand.Path; $root = Split-Path -Parent $d; $u = New-Object Text.UTF8Encoding $false
$blender = "$root\blender\blender-5.2.6-windows-x64\blender.exe"; $py = "$root\voice\env\Scripts\python.exe"
$asker = { param($s, $o, $f, $i, $j) try { if ($j) { & $s -Out $o -Files $f -Images $i -Json } else { & $s -Out $o -Files $f -Images $i } } catch { "FAILED $(Split-Path -Leaf $o): $_" } }
$mods = "$d\base.py;$d\people.py;$d\place.py;$d\weather.py"
if (-not $DraftOnly) {
  $jobs = foreach ($s in $Scenes) {
    $f = "$d\common.md;$d\scene-common.md;$d\brief-$s.md;$root\directing-standard.md;$mods"; $img = ''
    if (Test-Path "$d\notes-$s.md") { Copy-Item "$d\$s.py" "$d\previous-$s.py" -Force; $f = "$d\notes-$s.md;$f;$d\previous-$s.py"; $img = "$d\sheet-draft-$s.jpg" }
    elseif (Test-Path "$d\$s.py") { continue }
    Start-Job -ArgumentList "$d\ask.ps1", "$d\$s.py", $f, $img, $false $asker
  }
  if ($jobs) { $jobs | Wait-Job | Receive-Job }
}
$drafter = { param($blender, $py, $d, $s)
  if (Test-Path "$d\frames\draft-$s") { Remove-Item "$d\frames\draft-$s\*.jpg" }
  $log = & $blender -b --factory-startup --offline-mode -P "$d\run.py" -- draft $s 2>$null | Out-String
  $m = [regex]::Match($log, "(?s)(ERROR $s.*|DONE $s[^\r\n]*)"); if ($m.Success) { $m.Value.Trim() } else { "ERROR ${s}: Blender stopped without a message. " + $log.Substring([Math]::Max(0, $log.Length - 600)) }
  if ($log -match "DONE $s") { & $py "$d\sheet.py" "draft-$s" 6 330 } }
$left = @($Scenes | Where-Object { Test-Path "$d\$_.py" })
for ($try = 0; $try -le 3 -and $left; $try++) {
  $running = @(); foreach ($s in $left) { while (@($running | Where-Object State -eq 'Running').Count -ge 3) { Start-Sleep -Milliseconds 500 }; $running += Start-Job -ArgumentList $blender, $py, $d, $s $drafter }
  $log = @($running | Wait-Job | Receive-Job); $log | ForEach-Object { "$_".Substring(0, [Math]::Min(700, "$_".Length)) }
  $err = @($log | Where-Object { "$_" -match '^ERROR (\w+): ' }); if (-not $err -or $try -eq 3) { break }
  $jobs = foreach ($e in $err) {
    $id = [regex]::Match($e, '^ERROR (\w+)').Groups[1].Value
    [IO.File]::WriteAllText("$d\repair-$id.md", "The module $id.py fails when it runs in Blender:`n`n$e`n`nThe other attached modules show the API it uses; they must not change. Find the cause in $id.py and any similar mistakes in it. Reply with JSON only: {`"edits`":[{`"old`":`"exact text that occurs exactly once in $id.py`",`"new`":`"replacement`"}]}. Do not change the design.", $u)
    Start-Job -ArgumentList "$d\ask.ps1", "$d\repair-$id.json", "$d\repair-$id.md;$d\common.md;$d\$id.py;$mods", '', $true $asker
  }
  $jobs | Wait-Job | Receive-Job; $left = @()
  foreach ($e in $err) {
    $id = [regex]::Match($e, '^ERROR (\w+)').Groups[1].Value; $left += $id; if (-not (Test-Path "$d\repair-$id.json")) { continue }
    $code = [IO.File]::ReadAllText("$d\$id.py").Replace("`r`n", "`n")
    foreach ($q in ([IO.File]::ReadAllText("$d\repair-$id.json") | ConvertFrom-Json).edits) { $i = $code.IndexOf($q.old, [StringComparison]::Ordinal); if ($i -ge 0) { $code = $code.Remove($i, $q.old.Length).Insert($i, $q.new) } else { "$id edit not found, skipped" } }
    [IO.File]::WriteAllText("$d\$id.py", $code, $u); Remove-Item "$d\repair-$id.json", "$d\repair-$id.md"
  }
}
