# Review pictures of the shared modules, in parallel.
param([string[]]$Groups = @('people', 'place', 'weather'))
$d = Split-Path -Parent $MyInvocation.MyCommand.Path; $r = Split-Path -Parent $d
$jobs = foreach ($g in $Groups) { Start-Job -ArgumentList $r, $d, $g { param($r, $d, $g)
  $l = & "$r\blender\blender-5.2.6-windows-x64\blender.exe" -b --factory-startup --offline-mode -P "$d\run.py" -- assets $g 2>$null | Out-String
  $m = [regex]::Match($l, "(?s)(ERROR $g.*|DONE $g[^\r\n]*)"); if ($m.Success) { $m.Value.Trim() } else { "no result $g " + $l.Substring([Math]::Max(0, $l.Length - 800)) }
  if (Test-Path "$d\frames\asset-$g") { & "$r\voice\env\Scripts\python.exe" "$d\sheet.py" "asset-$g" 6 330 } } }
$jobs | Wait-Job | Receive-Job
