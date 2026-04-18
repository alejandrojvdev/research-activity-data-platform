param(
    [switch]$LoadSample = $true,
    [string]$SampleFile = "/app/data/raw/data.xlsx",
    [switch]$ForceBuild
)

$ErrorActionPreference = "Stop"

# Script de reseteo pensado para demos reproducibles.
function Test-LocalComposeImage {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ImageName
    )

    docker image inspect $ImageName *> $null
    return $LASTEXITCODE -eq 0
}

function Invoke-DockerCompose {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    & docker compose @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "docker compose $($Arguments -join ' ') ha fallado."
    }
}

function Invoke-RobustDockerUp {
    $scriptPath = Join-Path $PSScriptRoot "docker_up.ps1"

    & $scriptPath

    if ($LASTEXITCODE -ne 0) {
        throw "scripts/docker_up.ps1 ha fallado."
    }
}

Write-Host "Parando y eliminando servicios y volumenes..." -ForegroundColor Cyan
Invoke-DockerCompose -Arguments @("down", "-v")

if ($ForceBuild) {
    Write-Host "Reconstruyendo y levantando el despliegue completo..." -ForegroundColor Cyan
    Invoke-RobustDockerUp
} else {
    Write-Host "Intentando reconstruir el despliegue..." -ForegroundColor Cyan
    try {
        Invoke-RobustDockerUp
    } catch {
        $hasApiImage = Test-LocalComposeImage "uc3m-research-api:latest"
        $hasFrontendImage = Test-LocalComposeImage "uc3m-research-frontend:latest"

        if (-not ($hasApiImage -and $hasFrontendImage)) {
            throw
        }

        Write-Warning "La reconstruccion ha fallado, normalmente por conectividad con Docker Hub."
        Write-Warning "Se reutilizaran las imagenes locales uc3m-research-api:latest y uc3m-research-frontend:latest."
        Invoke-DockerCompose -Arguments @("up", "-d")
    }
}

Write-Host "Esperando a que la API este disponible..." -ForegroundColor Cyan
$maxAttempts = 30
for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8000/health -TimeoutSec 3
        if ($response.StatusCode -eq 200) {
            break
        }
    } catch {
        Start-Sleep -Seconds 2
    }

    if ($attempt -eq $maxAttempts) {
        throw "La API no ha quedado disponible tras reiniciar el despliegue."
    }
}

if ($LoadSample) {
    # Recarga el Excel de muestra para dejar el dashboard con datos.
    Write-Host "Cargando datos de ejemplo desde $SampleFile ..." -ForegroundColor Cyan
    & docker compose exec api python /app/scripts/etl_run.py --file $SampleFile
    if ($LASTEXITCODE -ne 0) {
        throw "La carga de datos de ejemplo ha fallado."
    }
}

Write-Host "Despliegue reinicializado correctamente." -ForegroundColor Green
Write-Host "Frontend: http://localhost:8080" -ForegroundColor Green
Write-Host "API: http://localhost:8000/health" -ForegroundColor Green
