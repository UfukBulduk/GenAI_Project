$ErrorActionPreference = "Stop"

$composeFile = Join-Path $PSScriptRoot "compose.yaml"
docker compose -f $composeFile down
if ($LASTEXITCODE -ne 0) {
    throw "Could not stop the app. Check that Docker Desktop is running."
}
