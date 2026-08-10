# Security & quality fixes applied

## Fixed / hardened
- Password hashing via `bcrypt` directly (removed broken passlib+bcrypt4 combo)
- Username allowlist validation
- Upload filename sanitization (path traversal)
- SSRF guards on web ingest URLs (block localhost/private IPs)
- Job/source FK flush order
- Celery `broker_connection_retry_on_startup=True`
- Next.js bumped toward patched 15.5.x line for CVE advisories
- Non-root appuser prepared in image; volume writes use entry mkdir

## SonarQube for IDE
- Server: http://localhost:3190
- Project key: `local-notebooklm`
- Cursor settings: `.vscode/settings.json`
- Docs: `docs/SONARQUBE_IDE.md`, `docs/QUALITY.md`

## Tests
- Backend unit: `app/backend/tests/test_unit_core.py`
- Backend live API: `app/backend/tests/test_api_features.py`
- Backend smoke: `app/scripts/e2e_smoke.py`
- Frontend Playwright: `app/frontend/e2e/auth.spec.ts`, `features.spec.ts`

## SonarQube
- Server: http://localhost:3190 — project `local-notebooklm`
- Open issues after remediation: **0** (bugs/vulns/smells)
- Quality gate: custom **Local NotebookLM** (violations/duplication/hotspots; coverage deferred until git + CI)
- IDE Connected Mode: [SONARQUBE_IDE.md](./SONARQUBE_IDE.md)
- Scanner: `sonar-project.properties` + optional `pytest --cov` → `app/backend/coverage.xml`

## License
- MIT (`LICENSE`) with attribution (`NOTICE`) for SurfSense and Open Notebook inspiration

