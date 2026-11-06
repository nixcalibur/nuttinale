<#
.SYNOPSIS
    Convenience launcher for LoL Pro Intelligence Decoupled Application.

.DESCRIPTION
    Default: Builds frontend and runs unified FastAPI server on port 8000 (serving SPA + API).
    -Dev: Launches Vite dev server with Hot Module Replacement on port 5173 + FastAPI on 8000.

.EXAMPLE
    .\run_app.ps1
    .\run_app.ps1 -Dev
#>
param(
    [switch]$Dev
)

$ErrorActionPreference = "Stop"

if ($Dev) {
    Write-Host "Launching in Development Mode (Vite HMR :5173 + FastAPI :8000)..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd frontend; npm run dev"
    Start-Process powershell -ArgumentList "-NoExit", "-Command", ".\.venv\Scripts\uvicorn.exe api.main:app --host 127.0.0.1 --port 8000 --reload"
} else {
    Write-Host "Building optimized frontend bundle..." -ForegroundColor Cyan
    Push-Location frontend
    npm run build
    Pop-Location

    Write-Host "Starting unified server at http://127.0.0.1:8000 ..." -ForegroundColor Green
    Write-Host "Access the application at http://localhost:8000" -ForegroundColor Cyan
    & .\.venv\Scripts\uvicorn.exe api.main:app --host 127.0.0.1 --port 8000
}
