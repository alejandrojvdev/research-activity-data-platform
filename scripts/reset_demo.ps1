param(
    [switch]$LoadSample = $true,
    [string]$SampleFile = "/app/data/raw/data.xlsx"
)

$ErrorActionPreference = "Stop"

Write-Host "Parando y eliminando servicios y volumenes..." -ForegroundColor Cyan
docker compose down -v

Write-Host "Reconstruyendo y levantando el despliegue completo..." -ForegroundColor Cyan
docker compose up --build -d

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
    Write-Host "Cargando datos de ejemplo desde $SampleFile ..." -ForegroundColor Cyan
    docker compose exec api python /app/scripts/etl_run.py --file $SampleFile
}

Write-Host "Despliegue reinicializado correctamente." -ForegroundColor Green
Write-Host "Frontend: http://localhost:8080" -ForegroundColor Green
Write-Host "API: http://localhost:8000/health" -ForegroundColor Green
