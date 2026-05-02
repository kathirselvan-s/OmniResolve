#!/usr/bin/env pwsh
# OmniResolve v2 — Quick Start Script (uses uv)
# Run this from the project root: .\start.ps1
#
# Prerequisites:
#   - PostgreSQL running with DB 'omniresolve' created
#   - Redis running on localhost:6379
#   - Ollama running on localhost:11434 (optional for core app)
#   - Node.js 18+ installed
#
# DB setup (first time only):
#   createdb -U postgres omniresolve
#   uv run alembic --config backend/alembic.ini upgrade head

$Root = $PSScriptRoot
$UvBin = "uv"

Write-Host "OmniResolve AI v2 — Starting services..." -ForegroundColor Cyan
Write-Host "(Make sure PostgreSQL, Redis are running before proceeding)" -ForegroundColor Yellow

# ── Backend (FastAPI via uv run uvicorn) ─────────────────────────────────────
Write-Host "`n[Backend] Starting FastAPI on http://localhost:8000" -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\backend'; $UvBin run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
)

# ── Frontend (Vite dev server) ────────────────────────────────────────────────
Write-Host "[Frontend] Starting Vite on http://localhost:5173" -ForegroundColor Green
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$Root\frontend'; npm run dev"
)

# ── Summary ───────────────────────────────────────────────────────────────────
Write-Host "`nServices started!" -ForegroundColor Cyan
Write-Host "  Agent Dashboard  : http://localhost:5173"
Write-Host "  Public Portal    : http://localhost:5173/submit-complaint"
Write-Host "  API Docs         : http://localhost:8000/docs"
Write-Host "  Health Check     : http://localhost:8000/health"
Write-Host "`nTip: Run Celery worker in a separate terminal:" -ForegroundColor DarkGray
Write-Host "  cd backend && uv run celery -A app.tasks.celery_app worker --loglevel=info" -ForegroundColor DarkGray
Write-Host "  cd backend && uv run celery -A app.tasks.celery_app beat --loglevel=info" -ForegroundColor DarkGray
