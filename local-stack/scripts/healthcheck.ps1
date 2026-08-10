# Healthcheck for local-stack services (host ports 3100–3199)
$ErrorActionPreference = "Continue"
$failed = 0

function Check-Url($name, $url) {
  try {
    $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10
    if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 500) {
      Write-Host "[OK] $name ($url) -> $($r.StatusCode)"
    } else {
      Write-Host "[FAIL] $name ($url) -> $($r.StatusCode)"
      $script:failed++
    }
  } catch {
    Write-Host "[FAIL] $name ($url) -> $($_.Exception.Message)"
    $script:failed++
  }
}

try {
  $tcp = Test-NetConnection -ComputerName 127.0.0.1 -Port 3103 -WarningAction SilentlyContinue
  if ($tcp.TcpTestSucceeded) { Write-Host "[OK] redis TCP :3103" } else { Write-Host "[FAIL] redis TCP :3103"; $failed++ }
} catch { Write-Host "[FAIL] redis TCP"; $failed++ }

Check-Url "llm /health" "http://127.0.0.1:3104/health"
Check-Url "llm /v1/models" "http://127.0.0.1:3104/v1/models"
Check-Url "embeddings /health" "http://127.0.0.1:3105/health"
Check-Url "embeddings /v1/models" "http://127.0.0.1:3105/v1/models"
Check-Url "speaches" "http://127.0.0.1:3106/v1/models"
Check-Url "searxng" "http://127.0.0.1:3107"
Check-Url "crawl4ai" "http://127.0.0.1:3108/health"

if ($failed -gt 0) {
  Write-Host "`n$failed check(s) failed. Start stack: docker compose -f local-stack/docker-compose.yml up -d"
  exit 1
}
Write-Host "`nAll checks passed."
exit 0
