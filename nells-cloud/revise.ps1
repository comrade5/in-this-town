# Send notes-<module>.md, the module and its sheet back to DeepSeek. Full rewrite for -Full, JSON edits for -Edit.
param([string[]]$Full = @(), [string[]]$Edit = @())
$ErrorActionPreference = 'Stop'; $d = Split-Path -Parent $MyInvocation.MyCommand.Path; $u = New-Object Text.UTF8Encoding $false
$sheet = @{ base = 'asset-people'; people = 'asset-people'; place = 'asset-place'; weather = 'asset-weather' }
New-Item -ItemType Directory -Force "$d\old" | Out-Null; $stamp = Get-Date -Format HHmmss
$jobs = foreach ($n in $Full + $Edit) {
  Copy-Item "$d\$n.py" "$d\old\$n-$stamp.py"; $img = if ($sheet[$n]) { "$d\sheet-$($sheet[$n]).jpg" } elseif (Test-Path "$d\sheet-draft-$n.jpg") { "$d\sheet-draft-$n.jpg" } else { '' }
  $files = "$d\notes-$n.md;$d\common.md;$d\$n.py"; if ($n -match '^s\d$') { $files += ";$d\brief-$n.md;$d\base.py;$d\people.py;$d\place.py;$d\weather.py" } elseif ($n -eq 'place') { $files += ";$d\place.md;$d\base.py" } elseif ($n -eq 'weather') { $files += ";$d\weather.md;$d\base.py" }
  Start-Job -ArgumentList "$d\ask.ps1", $(if ($n -in $Full) { "$d\$n.py" } else { "$d\edits-$n.json" }), $files, $img, ($n -in $Edit) {
    param($s, $o, $f, $i, $j) try { if ($j) { & $s -Out $o -Files $f -Images $i -Json } else { & $s -Out $o -Files $f -Images $i } } catch { "FAILED $(Split-Path -Leaf $o): $_" } }
}
$jobs | Wait-Job | Receive-Job
foreach ($n in $Edit) {
  if (-not (Test-Path "$d\edits-$n.json")) { continue }
  $code = [IO.File]::ReadAllText("$d\$n.py").Replace("`r`n", "`n"); $ok = 0; $bad = 0
  foreach ($q in ([IO.File]::ReadAllText("$d\edits-$n.json") | ConvertFrom-Json).edits) { $i = $code.IndexOf($q.old, [StringComparison]::Ordinal); if ($i -ge 0) { $code = $code.Remove($i, $q.old.Length).Insert($i, $q.new); $ok++ } else { $bad++ } }
  [IO.File]::WriteAllText("$d\$n.py", $code, $u); Move-Item "$d\edits-$n.json" "$d\old\edits-$n-$stamp.json"; "${n}: $ok edits applied, $bad not found"
}
