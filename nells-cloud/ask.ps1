# One DeepSeek call. Attaches text files and images to a prompt and saves the code block (or raw JSON) it returns.
param([string]$Out, [string]$Files, [string]$Images = '', [switch]$Json, [string]$Model = 'deepseek-flash')
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path; $u = New-Object Text.UTF8Encoding $false
$key = ((Get-Content "$(Split-Path -Parent $here)\.env" | Where-Object { $_ -match '^\s*DEEPSEEK_API_KEY\s*=' } | Select-Object -First 1) -split '=', 2)[1].Trim().Trim('"', "'")
$text = ($Files -split ';' | ForEach-Object { "===== $(Split-Path -Leaf $_) =====`n" + [IO.File]::ReadAllText($_) }) -join "`n`n"
$content = @(@{ type = 'text'; text = $text })
if ($Images) { $Images -split ';' | ForEach-Object { $mt = if ($_ -like '*.png') { 'png' } else { 'jpeg' }; $content += @{ type = 'image_url'; image_url = @{ url = "data:image/$mt;base64," + [Convert]::ToBase64String([IO.File]::ReadAllBytes($_)) } } } }
$req = @{ model = $Model; max_tokens = 250000; stream = $false; messages = @(@{ role = 'system'; content = 'You are a senior Blender technical artist and character animator who writes Python for Blender 5.2. You return complete, working code.' }, @{ role = 'user'; content = $content }) }
if ($Json) { $req.response_format = @{ type = 'json_object' } }
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Add-Type -AssemblyName System.Net.Http
$http = New-Object Net.Http.HttpClient; $http.Timeout = [TimeSpan]::FromMinutes(45)
$http.DefaultRequestHeaders.Authorization = New-Object Net.Http.Headers.AuthenticationHeaderValue 'Bearer', $key
$sw = [Diagnostics.Stopwatch]::StartNew()
$res = $http.PostAsync('https://api.deepseek.com/chat/completions', (New-Object Net.Http.StringContent ($req | ConvertTo-Json -Depth 10 -Compress), $u, 'application/json')).Result
$raw = $u.GetString($res.Content.ReadAsByteArrayAsync().Result).Trim()
if (-not $res.IsSuccessStatusCode) { throw "HTTP $([int]$res.StatusCode): $raw" }
$j = $raw | ConvertFrom-Json; $c = $j.choices[0].message.content
"$(Split-Path -Leaf $Out): finish $($j.choices[0].finish_reason), in $($j.usage.prompt_tokens), out $($j.usage.completion_tokens), $([int]$sw.Elapsed.TotalSeconds)s"
if (-not $Json) {
  $m = [regex]::Matches($c, '(?s)```(?:python|py)?\s*\n(.*?)\n```') | Sort-Object Length -Descending | Select-Object -First 1
  if (-not $m) { throw "No code block returned for $Out" }; $c = $m.Groups[1].Value
}
[IO.File]::WriteAllText($Out, $c, $u)
