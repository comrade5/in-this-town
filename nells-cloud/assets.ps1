# DeepSeek writes the four shared modules at the same time.
param([string[]]$Names = @('base', 'people', 'place', 'weather'))
$ErrorActionPreference = 'Stop'; $d = Split-Path -Parent $MyInvocation.MyCommand.Path; $root = Split-Path -Parent $d
$jobs = foreach ($n in $Names) {
  if (Test-Path "$d\$n.py") { continue }
  $f = "$d\common.md;$d\$n.md"
  if ($n -in 'base', 'people') { $f += ";$root\directing-standard.md" }
  if ($n -eq 'people') { $f += ";$root\BLUEPRINT.md" }
  Start-Job -ArgumentList "$d\ask.ps1", "$d\$n.py", $f { param($s, $o, $f) try { & $s -Out $o -Files $f } catch { "FAILED $(Split-Path -Leaf $o): $_" } }
}
if ($jobs) { $jobs | Wait-Job | Receive-Job }
