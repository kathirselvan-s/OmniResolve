#!/usr/bin/env pwsh
# OmniResolve v2 — First-Time Database Setup Script
# Run from project root: .\setup_db.ps1
#
# Usage:
#   .\setup_db.ps1                    # uses default password 'postgres'
#   .\setup_db.ps1 -PgPassword mypass # uses custom password

param(
    [string]$PgUser = "postgres",
    [string]$PgPassword = "postgres",
    [string]$PgHost = "localhost",
    [string]$PgPort = "5432",
    [string]$DbName = "omniresolve"
)

$Root = $PSScriptRoot
$Env:PGPASSWORD = $PgPassword

Write-Host "OmniResolve v2 — Database Setup" -ForegroundColor Cyan
Write-Host "  User    : $PgUser"
Write-Host "  Host    : $PgHost:$PgPort"
Write-Host "  DB Name : $DbName"
Write-Host ""

# 1. Check PostgreSQL is reachable
Write-Host "[1/4] Checking PostgreSQL connection..." -ForegroundColor Yellow
$pgCheck = psql -U $PgUser -h $PgHost -p $PgPort -c "\q" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Cannot connect to PostgreSQL." -ForegroundColor Red
    Write-Host "  Make sure PostgreSQL is running and credentials are correct." -ForegroundColor Red
    Write-Host "  If your postgres password is not 'postgres', run:" -ForegroundColor Yellow
    Write-Host "    .\setup_db.ps1 -PgPassword <your_password>" -ForegroundColor Yellow
    exit 1
}
Write-Host "  ✓ PostgreSQL is reachable" -ForegroundColor Green

# 2. Create DB if not exists
Write-Host "[2/4] Creating database '$DbName'..." -ForegroundColor Yellow
$dbExists = psql -U $PgUser -h $PgHost -p $PgPort -tc "SELECT 1 FROM pg_database WHERE datname='$DbName'" 2>&1
if ($dbExists -match "1") {
    Write-Host "  ✓ Database '$DbName' already exists" -ForegroundColor Green
} else {
    createdb -U $PgUser -h $PgHost -p $PgPort $DbName
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  ✓ Database '$DbName' created" -ForegroundColor Green
    } else {
        Write-Host "ERROR: Failed to create database" -ForegroundColor Red
        exit 1
    }
}

# 3. Update .env with correct password
Write-Host "[3/4] Updating backend/.env..." -ForegroundColor Yellow
$EnvFile = "$Root\backend\.env"
$EnvContent = Get-Content $EnvFile -Raw
$NewUrl = "postgresql+asyncpg://${PgUser}:${PgPassword}@${PgHost}:${PgPort}/${DbName}"
$NewSyncUrl = "postgresql://${PgUser}:${PgPassword}@${PgHost}:${PgPort}/${DbName}"
$EnvContent = $EnvContent -replace "DATABASE_URL=.*", "DATABASE_URL=$NewUrl"
$EnvContent = $EnvContent -replace "DATABASE_URL_SYNC=.*", "DATABASE_URL_SYNC=$NewSyncUrl"
Set-Content $EnvFile $EnvContent -NoNewline
Write-Host "  ✓ Updated DATABASE_URL in backend/.env" -ForegroundColor Green

# 4. Run Alembic migrations
Write-Host "[4/4] Running database migrations..." -ForegroundColor Yellow
Set-Location "$Root\backend"
uv run alembic upgrade head
if ($LASTEXITCODE -eq 0) {
    Write-Host "  ✓ Migrations applied successfully" -ForegroundColor Green
} else {
    Write-Host "  ⚠ Migration failed — check the error above" -ForegroundColor Red
    exit 1
}

Set-Location $Root

Write-Host ""
Write-Host "Database setup complete!" -ForegroundColor Cyan
Write-Host "Now run: .\start.ps1" -ForegroundColor Green
