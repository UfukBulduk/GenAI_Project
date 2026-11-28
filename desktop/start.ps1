$ErrorActionPreference = "Stop"

$composeFile = Join-Path $PSScriptRoot "compose.yaml"
$url = "http://localhost:3000"

docker compose -f $composeFile pull
if ($LASTEXITCODE -ne 0) {
    throw "Docker image pull failed. Check that Docker Desktop is running and internet is available."
}

docker compose -f $composeFile up -d --wait
if ($LASTEXITCODE -ne 0) {
    throw "App startup failed. Check that port 3000 is available and Docker Desktop is running."
}

Start-Process $url
Write-Host "Earthquake Observation Center is open: $url"
Write-Host "For a phone on the same Wi-Fi, open http://<PC-IPv4>:3000."
