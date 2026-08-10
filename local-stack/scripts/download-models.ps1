# Download GGUF models for local-stack (no API keys)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Models = Join-Path $PSScriptRoot "models"
New-Item -ItemType Directory -Force -Path $Models | Out-Null

$EnvFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $EnvFile)) {
  Copy-Item (Join-Path $PSScriptRoot ".env.example") $EnvFile
  Write-Host "Created local-stack/.env from .env.example"
}

# Load simple KEY=VALUE lines
Get-Content $EnvFile | ForEach-Object {
  if ($_ -match '^\s*#' -or $_ -match '^\s*$') { return }
  $k, $v = $_.Split('=', 2)
  Set-Item -Path "Env:$k" -Value $v.Trim()
}

function Download-IfMissing($url, $destName) {
  $dest = Join-Path $Models $destName
  if (Test-Path $dest) {
    Write-Host "OK exists: $destName"
    return
  }
  Write-Host "Downloading $destName ..."
  Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
  Write-Host "Saved $dest"
}

Download-IfMissing $env:LLM_DOWNLOAD_URL $env:LLM_MODEL_FILE
Download-IfMissing $env:EMBED_DOWNLOAD_URL $env:EMBED_MODEL_FILE

Write-Host ""
Write-Host "Speaches models (after stack is up):"
Write-Host "  docker compose -f local-stack/docker-compose.yml exec speaches uv tool run speaches-cli model download speaches-ai/Kokoro-82M-v1.0-ONNX"
Write-Host "  docker compose -f local-stack/docker-compose.yml exec speaches uv tool run speaches-cli model download Systran/faster-whisper-small"
Write-Host "Done."
