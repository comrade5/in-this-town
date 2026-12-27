# .\film.ps1 -Shots s1,s2 [-Samples 10] [-Scale 0.5]   drafts: sheet-<id>.jpg, 8 moments      -Frames s2:40,s7:10  single full frames (still-*.jpg)
# .\film.ps1 -Video [-Samples 32]                        whole film: rosies-cloud-claude.mp4
param([string[]]$Shots = @(), [string[]]$Frames = @(), [switch]$Video, [int]$Samples = 0, [double]$Scale = 0, [int]$TimeoutSec = 580)
$ErrorActionPreference = 'Stop'; $d = Split-Path -Parent $MyInvocation.MyCommand.Path; $u = New-Object Text.UTF8Encoding $false
$timing = @([IO.File]::ReadAllText("$(Split-Path -Parent $d)\nells-cloud\timing.json") | ConvertFrom-Json | ForEach-Object { $_ })
$Shots = @($Shots | ForEach-Object { $_ -split ',' }); $Frames = @($Frames | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
if (-not $Samples) { $Samples = $(if ($Video) { 32 } elseif ($Frames) { 32 } else { 10 }) }; if (-not $Scale) { $Scale = $(if ($Video -or $Frames) { 1 } else { 0.5 }) }
$pick = @($timing | Where-Object { $id = $_.id; $Video -or $Shots -contains $id -or $Shots -contains 'all' -or @($Frames | Where-Object { $_ -like "${id}:*" }).Count })
if ($Shots -contains 'cast') { $pick = @([pscustomobject]@{ id = 'cast'; frames = 8; lines = @() }) }
$models = @(Get-ChildItem "$d\models" -Recurse -Filter *.glb | ForEach-Object { $_.FullName.Substring("$d\models\".Length).Replace('\', '/') -replace '\.glb$', '' })
$job = @{ video = [bool]$Video; samples = $Samples; scale = $Scale; stills = $Frames; models = $models; scenes = @($pick | ForEach-Object { @{ id = $_.id; frames = $_.frames; lines = @($_.lines) } }) } | ConvertTo-Json -Depth 8 -Compress
$map = '{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"}}'
$sha = [Convert]::ToBase64String([Security.Cryptography.SHA256]::Create().ComputeHash($u.GetBytes($map)))
$html = "<!DOCTYPE html><html><head><meta charset=`"utf-8`"><meta http-equiv=`"Content-Security-Policy`" content=`"default-src 'none'; script-src 'self' https://cdn.jsdelivr.net 'sha256-$sha'; connect-src 'self'; img-src blob: data:`"><script type=`"importmap`">$map</script></head><body><script type=`"module`" src=`"/film.js`"></script></body></html>"
$text = @{ '/' = @('text/html', $u.GetBytes($html)); '/job.json' = @('application/json', $u.GetBytes($job)) }
$disk = @{ '/film.js' = "$d\film.js"; '/lib.js' = "$d\lib.js"; '/shots.js' = "$d\shots.js"; '/mix.wav' = "$(Split-Path -Parent $d)\nells-cloud\mix.wav" }; foreach ($m in $models) { $disk["/models/$m.glb"] = "$d\models\$($m.Replace('/', '\')).glb" }
$l = New-Object Net.Sockets.TcpListener ([Net.IPAddress]::Loopback), 0; $l.Start(); $port = $l.LocalEndpoint.Port; $l.Stop()
$srv = New-Object Net.HttpListener; $srv.Prefixes.Add("http://localhost:$port/"); $srv.Start()
$edge = Start-Process "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe" -PassThru -ArgumentList '--headless=new', "--user-data-dir=`"$(Join-Path $env:TEMP "film-edge-$port")`"", '--no-first-run', '--mute-audio', '--disable-extensions', '--ignore-gpu-blocklist', '--force_high_performance_gpu', "http://localhost:$port/"
$sw = [Diagnostics.Stopwatch]::StartNew(); $done = $false; $log = ''
try {
  while (-not $done) {
    $t = $srv.GetContextAsync(); while (-not $t.Wait(300)) { if ($sw.Elapsed.TotalSeconds -gt $TimeoutSec) { throw 'Timed out waiting for the render' } }
    $c = $t.Result; $path = [Uri]::UnescapeDataString($c.Request.Url.AbsolutePath); $n = $c.Request.QueryString['name']
    if ($text.ContainsKey($path)) { $c.Response.ContentType = $text[$path][0]; $b = $text[$path][1]; $c.Response.OutputStream.Write($b, 0, $b.Length) }
    elseif ($disk.ContainsKey($path)) { $c.Response.ContentType = $(if ($path -like '*.js') { 'text/javascript' } else { 'application/octet-stream' }); $b = [IO.File]::ReadAllBytes($disk[$path]); $c.Response.OutputStream.Write($b, 0, $b.Length) }
    elseif ($path -eq '/save' -and $n -match '^(sheet-\w+\.jpg|still-\w+\.jpg|rosies-cloud-claude\.mp4)$') { $fs = [IO.File]::Create("$d\$n"); $c.Request.InputStream.CopyTo($fs); $fs.Close() }
    elseif ($path -eq '/log') { $rd = New-Object IO.StreamReader $c.Request.InputStream, $u; $s = $rd.ReadToEnd(); $log += "$s`n"; Add-Content "$d\film.log" "$([DateTime]::UtcNow.ToString('s'))Z $s" -Encoding UTF8 }
    elseif ($path -eq '/done') { $done = $true } else { $c.Response.StatusCode = 404 }
    try { $c.Response.Close() } catch {}
  }
} finally { $srv.Stop(); if (-not $edge.HasExited) { taskkill /PID $edge.Id /T /F | Out-Null } }
$log; "total $([int]$sw.Elapsed.TotalSeconds)s"
