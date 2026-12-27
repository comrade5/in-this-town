# .\sculta.ps1 -Models people\rosie,town\bench [-View quad|front|back|left|right|top|iso] [-Size 1100]
# Evaluates models\<name>.sculta with Sculta (WASM, inside headless Edge), writes models\<name>.glb and models\<name>.png, prints Sculta's report.
param([string[]]$Models = @(), [string]$View = 'quad', [int]$Size = 1100, [switch]$Spec, [int]$TimeoutSec = 120)
$ErrorActionPreference = 'Stop'; $d = Split-Path -Parent $MyInvocation.MyCommand.Path; $pkg = "$(Split-Path -Parent $d)\sculta\package"; $u = New-Object Text.UTF8Encoding $false
$Models = @($Models | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim().Replace('\', '/') -replace '\.sculta$', '' } | Where-Object { $_ })
foreach ($m in $Models) { if ($m -notmatch '^[\w\-/]+$') { throw "bad model name $m" }; if (-not (Test-Path "$d\models\$m.sculta")) { throw "missing models\$m.sculta" } }
$job = @{ view = $View; size = $Size; spec = [bool]$Spec; models = @($Models | ForEach-Object { @{ name = $_; code = [IO.File]::ReadAllText("$d\models\$_.sculta") } }) } | ConvertTo-Json -Depth 5 -Compress
$js = @'
import { loadSculta } from '/edge.mjs';
const save = (n, b) => fetch('/save?name=' + encodeURIComponent(n), { method: 'POST', body: b }); const log = [];
try {
  const job = await (await fetch('/job.json')).json(), eng = await loadSculta(fetch('/sculta.wasm'));
  if (job.spec) { let s = eng.spec({ dialect: 'pipe' }); for (const t of ['patterns', 'deform', 'curves', 'scene', 'remesh', 'limits']) try { s += `\n\n===== topic ${t} =====\n` + eng.specTopic(t); } catch (e) { s += `\n(${t}: ${e})`; } await save('spec.txt', s); }
  for (const m of job.models) {
    const s = eng.createSession();
    try {
      const o = s.eval(m.code, { strict: true }); const p = Object.entries(o.parts || {});
      log.push(`## ${m.name}: ok, ${p.length} parts, ${p.reduce((n, [, q]) => n + (q.tris || 0), 0)} triangles`);
      if (o.warnings && o.warnings.length) log.push('warnings: ' + o.warnings.slice(0, 6).join(' | '));
      let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const [, q] of p) if (q.bbox_min) for (let i = 0; i < 3; i++) { lo[i] = Math.min(lo[i], q.bbox_min[i]); hi[i] = Math.max(hi[i], q.bbox_max[i]); }
      log.push('bounds min ' + lo.map(v => v.toFixed(3)) + ' max ' + hi.map(v => v.toFixed(3)));
      await save(m.name + '.glb', s.exportSceneBytes('glb'));
      await save(m.name + '.png', s.exportViewPngBytes({ scene: true, size: job.size, view: job.view }));
    } catch (e) { log.push(`## ${m.name}: ERROR ${String(e && e.message || e).slice(0, 1800)}`); }
    finally { s.free(); }
  }
} catch (e) { log.push('ERROR ' + (e && e.stack || e)); }
await save('log.txt', log.join('\n')); await fetch('/done', { method: 'POST' });
'@
$html = '<!DOCTYPE html><html><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src ''none''; script-src ''self'' ''wasm-unsafe-eval''; connect-src ''self''"></head><body><script type="module" src="/run.js"></script></body></html>'
$files = @{ '/' = @('text/html', $u.GetBytes($html)); '/run.js' = @('text/javascript', $u.GetBytes($js)); '/job.json' = @('application/json', $u.GetBytes($job)); '/edge.mjs' = @('text/javascript', [IO.File]::ReadAllBytes("$pkg\lib\edge.mjs")); '/sculta.wasm' = @('application/wasm', [IO.File]::ReadAllBytes("$pkg\wasm\sculta.wasm")) }
$allow = @{ 'log.txt' = $null; 'spec.txt' = "$d\sculta-spec.txt" }; foreach ($m in $Models) { $allow["$m.glb"] = "$d\models\$m.glb"; $allow["$m.png"] = "$d\models\$m.png" }
$l = New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Loopback), 0; $l.Start(); $port = $l.LocalEndpoint.Port; $l.Stop()
$srv = New-Object Net.HttpListener; $srv.Prefixes.Add("http://localhost:$port/"); $srv.Start(); $prof = Join-Path $env:TEMP "sculta-edge-$port"
$edge = Start-Process "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe" -PassThru -ArgumentList '--headless=new', "--user-data-dir=`"$prof`"", '--no-first-run', '--disable-extensions', "http://localhost:$port/"
$sw = [Diagnostics.Stopwatch]::StartNew(); $done = $false; $text = ''
try {
  while (-not $done) {
    $t = $srv.GetContextAsync(); while (-not $t.Wait(300)) { if ($sw.Elapsed.TotalSeconds -gt $TimeoutSec) { throw 'Sculta timed out' } }
    $c = $t.Result; $path = $c.Request.Url.AbsolutePath
    if ($c.Request.HttpMethod -eq 'GET' -and $files.ContainsKey($path)) { $c.Response.ContentType = $files[$path][0]; $b = $files[$path][1]; $c.Response.OutputStream.Write($b, 0, $b.Length) }
    elseif ($path -eq '/save' -and $allow.ContainsKey($c.Request.QueryString['name'])) {
      $ms = New-Object IO.MemoryStream; $c.Request.InputStream.CopyTo($ms); $to = $allow[$c.Request.QueryString['name']]; if ($to) { [IO.File]::WriteAllBytes($to, $ms.ToArray()) } else { $text = $u.GetString($ms.ToArray()) }
    } elseif ($path -eq '/done') { $done = $true } else { $c.Response.StatusCode = 404 }
    try { $c.Response.Close() } catch {}
  }
} finally { $srv.Stop(); if (-not $edge.HasExited) { taskkill /PID $edge.Id /T /F | Out-Null } }
$text; "($([Math]::Round($sw.Elapsed.TotalSeconds, 1))s) previews: models\<name>.png"
