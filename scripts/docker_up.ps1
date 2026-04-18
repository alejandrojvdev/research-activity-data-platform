param(
    [switch]$NoBuild,
    [switch]$NoDetach,
    [switch]$ForceMirror
)

$ErrorActionPreference = "Stop"

# Imagenes base por defecto y mirror alternativo en caso de problemas con Docker Hub.
$primaryImages = @{
    POSTGRES_IMAGE   = "docker.io/library/postgres:16"
    PYTHON_BASE_IMAGE = "docker.io/library/python:3.13-slim"
    NODE_BASE_IMAGE   = "docker.io/library/node:22-alpine"
    NGINX_BASE_IMAGE  = "docker.io/library/nginx:1.27-alpine"
}

$mirrorImages = @{
    POSTGRES_IMAGE   = "mirror.gcr.io/library/postgres:16"
    PYTHON_BASE_IMAGE = "mirror.gcr.io/library/python:3.13-slim"
    NODE_BASE_IMAGE   = "mirror.gcr.io/library/node:22-alpine"
    NGINX_BASE_IMAGE  = "mirror.gcr.io/library/nginx:1.27-alpine"
}

function Get-ComposeUpArguments {
    # Traduce los switches del script a argumentos de docker compose up.
    $arguments = @("up")

    if (-not $NoBuild) {
        $arguments += "--build"
    }

    if (-not $NoDetach) {
        $arguments += "-d"
    }

    return $arguments
}

function Test-RegistryResolutionFailure {
    param(
        [Parameter(Mandatory = $true)]
        [string]$OutputText
    )

    $patterns = @(
        "failed to copy",
        "failed to resolve source metadata",
        "docker.io",
        "registry-1.docker.io",
        "docker-images-prod",
        "cloudflarestorage",
        "cloudfront",
        "no such host",
        "i/o timeout",
        "connectex",
        "tls handshake timeout"
    )

    foreach ($pattern in $patterns) {
        if ($OutputText -match [regex]::Escape($pattern)) {
            return $true
        }
    }

    return $false
}

function Invoke-DockerComposeAttempt {
    param(
        [Parameter(Mandatory = $true)]
        [hashtable]$Images,
        [Parameter(Mandatory = $true)]
        [string]$Label,
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    $keys = @("POSTGRES_IMAGE", "PYTHON_BASE_IMAGE", "NODE_BASE_IMAGE", "NGINX_BASE_IMAGE")
    $previousValues = @{}

    foreach ($key in $keys) {
        $previousValues[$key] = [Environment]::GetEnvironmentVariable($key, "Process")
        [Environment]::SetEnvironmentVariable($key, $Images[$key], "Process")
    }

    try {
        Write-Host "Intentando levantar Docker Compose con $Label..." -ForegroundColor Cyan

        foreach ($key in $keys) {
            Write-Host "  $key=$($Images[$key])" -ForegroundColor DarkGray
        }

        $stdoutFile = [System.IO.Path]::GetTempFileName()
        $stderrFile = [System.IO.Path]::GetTempFileName()
        $processArguments = @("compose") + $Arguments

        try {
            $process = Start-Process `
                -FilePath "docker" `
                -ArgumentList $processArguments `
                -Wait `
                -NoNewWindow `
                -PassThru `
                -RedirectStandardOutput $stdoutFile `
                -RedirectStandardError $stderrFile

            $outputLines = @()

            if (Test-Path $stdoutFile) {
                $outputLines += @(Get-Content $stdoutFile)
            }

            if (Test-Path $stderrFile) {
                $outputLines += @(Get-Content $stderrFile)
            }
        } finally {
            Remove-Item $stdoutFile -ErrorAction SilentlyContinue
            Remove-Item $stderrFile -ErrorAction SilentlyContinue
        }

        foreach ($line in $outputLines) {
            Write-Host $line
        }

        return @{
            ExitCode = $process.ExitCode
            OutputText = ($outputLines -join "`n")
        }
    } finally {
        foreach ($key in $keys) {
            if ($null -eq $previousValues[$key]) {
                Remove-Item "Env:$key" -ErrorAction SilentlyContinue
            } else {
                [Environment]::SetEnvironmentVariable($key, $previousValues[$key], "Process")
            }
        }
    }
}

try {
    $arguments = Get-ComposeUpArguments

    if ($ForceMirror) {
        # Ruta explicita para forzar el mirror sin probar docker.io primero.
        $mirrorAttempt = Invoke-DockerComposeAttempt -Images $mirrorImages -Label "mirror.gcr.io" -Arguments $arguments

        if ($mirrorAttempt.ExitCode -ne 0) {
            throw "docker compose $($arguments -join ' ') ha fallado usando mirror.gcr.io."
        }

        Write-Host "Despliegue completado usando mirror.gcr.io." -ForegroundColor Green
        exit 0
    }

    $primaryAttempt = Invoke-DockerComposeAttempt -Images $primaryImages -Label "docker.io" -Arguments $arguments

    if ($primaryAttempt.ExitCode -eq 0) {
        Write-Host "Despliegue completado usando docker.io." -ForegroundColor Green
        exit 0
    }

    if (-not (Test-RegistryResolutionFailure -OutputText $primaryAttempt.OutputText)) {
        throw "docker compose $($arguments -join ' ') ha fallado usando docker.io y el error no parece de conectividad con el registry."
    }

    Write-Warning "docker.io ha fallado por un problema de resolucion o conectividad del registry."
    Write-Warning "Se reintentara automaticamente con mirror.gcr.io."

    $mirrorAttempt = Invoke-DockerComposeAttempt -Images $mirrorImages -Label "mirror.gcr.io" -Arguments $arguments

    if ($mirrorAttempt.ExitCode -ne 0) {
        throw "docker compose $($arguments -join ' ') ha fallado tambien usando mirror.gcr.io."
    }

    Write-Host "Despliegue completado usando mirror.gcr.io tras fallar docker.io." -ForegroundColor Green
    exit 0
} catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
