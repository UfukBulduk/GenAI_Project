param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern("^\d+\.\d+\.\d+$")]
    [string]$Version
)

$ErrorActionPreference = "Stop"
$repositoryRoot = Split-Path -Parent $PSScriptRoot
$imageName = "ufukb1903/earthquake_observation_center"

Push-Location $repositoryRoot
try {
    docker buildx inspect --bootstrap
    if ($LASTEXITCODE -ne 0) {
        throw "Docker Buildx is unavailable. Start Docker Desktop and try again."
    }

    docker buildx build `
        --platform linux/amd64,linux/arm64 `
        --tag "${imageName}:$Version" `
        --tag "${imageName}:latest" `
        --push `
        .
    if ($LASTEXITCODE -ne 0) {
        throw "Build or push failed. Check your Docker Hub login and repository access."
    }

    Write-Host "Published: ${imageName}:$Version and ${imageName}:latest"
}
finally {
    Pop-Location
}
