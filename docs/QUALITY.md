# Quality & testing

## Backend tests

```powershell
cd app\backend
.\.venv\Scripts\Activate.ps1   # or create venv + pip install -r requirements-dev.txt
pytest tests -q
```

- `tests/test_unit_core.py` — password/MFA crypto, chunking, RRF, SSRF, schemas (no Docker)
- `tests/test_api_features.py` — live API on `:3101` (skips if API down): MFA gate, workspace/file quotas, upload/jobs/chat/podcast, SSRF, logout
- `app/scripts/e2e_smoke.py` — standalone smoke script

## Frontend Playwright

```powershell
cd app\frontend
npm install
# Uses system Chrome channel (see playwright.config.ts)
$env:PLAYWRIGHT_BASE_URL = "http://localhost:3100"
$env:NEXT_PUBLIC_API_URL = "http://localhost:3101"
npx playwright test
```

- `e2e/auth.spec.ts` — login/register/MFA UI
- `e2e/features.spec.ts` — quotas, upload, SSRF via API request fixture

## SonarQube

See [SONARQUBE_IDE.md](./SONARQUBE_IDE.md) and [QUALITY_FIXES.md](./QUALITY_FIXES.md).

```powershell
docker compose -f tools/sonarqube/docker-compose.yml up -d
# then Connected Mode in IDE + optional sonar-scanner-cli
```
