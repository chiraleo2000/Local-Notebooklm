# SonarQube for IDE (Cursor / VS Code)

## Server

```powershell
docker compose -f tools/sonarqube/docker-compose.yml up -d
```

- UI: http://localhost:3190  
- First login: `admin` / `admin` (change password when prompted)  
- Project key: `local-notebooklm`

## SonarQube for IDE (SonarLint) — Connected Mode

1. Install extension **SonarQube for IDE**.
2. Command Palette → **SonarQube: Connect to SonarQube Server**.
3. Server URL: `http://localhost:3190`
4. Create a **user token** in SonarQube → My Account → Security (do not commit tokens).
5. Bind the workspace to project key `local-notebooklm`.

Optional local settings (may live under `.vscode/settings.json` if you track that folder):

```json
{
  "sonarlint.connectedMode.project": {
    "connectionId": "local-sonarqube",
    "projectKey": "local-notebooklm"
  },
  "sonarlint.connectedMode.connections.sonarqube": [
    {
      "connectionId": "local-sonarqube",
      "serverUrl": "http://localhost:3190"
    }
  ]
}
```

## CLI scan (from repo root)

```powershell
# Create token in Sonar UI, then:
$env:SONAR_TOKEN = "<your-token>"
docker run --rm `
  -e SONAR_HOST_URL="http://host.docker.internal:3190" `
  -e SONAR_TOKEN=$env:SONAR_TOKEN `
  -v "${PWD}:/usr/src" `
  sonarsource/sonar-scanner-cli:11
```

Dashboard: http://localhost:3190/dashboard?id=local-notebooklm

Config: `sonar-project.properties` (excludes `.venv`, `case-studies`, `node_modules`, etc.).

Local quality gate **Local NotebookLM** is assigned to this project (violations / duplication / hotspots). Coverage gate is deferred until the repo has git history and CI uploads `coverage.xml`.
