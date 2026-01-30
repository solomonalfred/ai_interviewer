param(
  [ValidateSet("ru-small-0.22","ru-big-0.42")]
  [string]$Model = "ru-small-0.22",
  [string]$ModelsDir = ".\models",
  [string]$EnvPath = ".\.env",
  [switch]$WriteEnv
)

$models = @{
  "ru-small-0.22" = @{ name="vosk-model-small-ru-0.22"; url="https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip" };
  "ru-big-0.42"   = @{ name="vosk-model-ru-0.42";       url="https://alphacephei.com/vosk/models/vosk-model-ru-0.42.zip" };
}

$cfg = $models[$Model]
$name = $cfg.name
$url = $cfg.url

$ModelsDir = (Resolve-Path $ModelsDir).Path
$cache = Join-Path $ModelsDir ".cache"
New-Item -ItemType Directory -Force -Path $cache | Out-Null

$archive = Join-Path $cache ($name + ".zip")
$target = Join-Path $ModelsDir $name

Write-Host "Model: $name"
Write-Host "URL: $url"
Write-Host "ModelsDir: $ModelsDir"

if (Test-Path (Join-Path $target "am")) {
  Write-Host "Already extracted: $target"
} else {
  Write-Host "Downloading..."
  Invoke-WebRequest -Uri $url -OutFile $archive

  Write-Host "Extracting..."
  Expand-Archive -Path $archive -DestinationPath $ModelsDir -Force
}

# Find root (am/conf)
$root = $null
$am = Get-ChildItem -Path $ModelsDir -Recurse -Directory -Filter "am" -ErrorAction SilentlyContinue | Select-Object -First 1
if ($am) {
  $cand = $am.Parent.FullName
  if (Test-Path (Join-Path $cand "conf")) { $root = $cand }
}

if (-not $root) {
  Write-Error "Cannot find model root (am/conf) in $ModelsDir"
  exit 1
}

Write-Host "Model root: $root"

if ($WriteEnv) {
  if (Test-Path $EnvPath) { $lines = Get-Content $EnvPath } else { $lines = @() }

  $out = @()
  $replaced = $false
  foreach ($ln in $lines) {
    if ($ln -match "^\s*VOSK_MODEL_PATH\s*=") {
      $out += "VOSK_MODEL_PATH=$root"
      $replaced = $true
    } else {
      $out += $ln
    }
  }
  if (-not $replaced) { $out += "VOSK_MODEL_PATH=$root" }
  Set-Content -Path $EnvPath -Value $out -Encoding UTF8
  Write-Host "Updated $EnvPath: VOSK_MODEL_PATH=$root"
}

Write-Host ""
Write-Host "Next:"
Write-Host "  pip install -r requirements-voice.txt"
Write-Host "  `$env:PYTHONPATH=`".\sdk;.\cli`"; python -m ai_interview_cli.main --name `"Иван`" --position `"Backend`" --voice"
