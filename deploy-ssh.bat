@REM SSH Deployment Script for Face Recognition System (Windows)
@REM Deploys the application from GitHub to GCP VM via SSH and Docker Compose
@REM
@REM Usage: deploy-ssh.bat REMOTE_USER REMOTE_HOST GITHUB_REPO_URL
@REM Example: deploy-ssh.bat ubuntu 34.123.45.67 https://github.com/yourusername/face-recognition.git

@echo off
setlocal enabledelayedexpansion

REM ══════════════════════════════════════════════════════════════
REM CONFIGURATION
REM ══════════════════════════════════════════════════════════════

if "%1"=="" (
    set REMOTE_USER=ubuntu
) else (
    set REMOTE_USER=%1
)

if "%2"=="" (
    echo.
    echo ERROR: REMOTE_HOST not specified
    echo Usage: deploy-ssh.bat REMOTE_USER REMOTE_HOST GITHUB_REPO_URL
    echo.
    exit /b 1
) else (
    set REMOTE_HOST=%2
)

if "%3"=="" (
    set GITHUB_REPO=https://github.com/yourusername/face-recognition.git
) else (
    set GITHUB_REPO=%3
)

set APP_DIR=/opt/face-recognition
set SSH_KEY=%USERPROFILE%\.ssh\id_rsa

cls
echo.
echo ================================================================
echo   Face Recognition System - SSH Deployment (Windows)
echo ================================================================
echo.
echo Configuration:
echo    Remote User: %REMOTE_USER%
echo    Remote Host: %REMOTE_HOST%
echo    GitHub Repo: %GITHUB_REPO%
echo    App Directory: %APP_DIR%
echo    SSH Key: %SSH_KEY%
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 1: Check SSH Connection
REM ══════════════════════════════════════════════════════════════

echo [1/10] Checking SSH connection...
ssh -i "%SSH_KEY%" -o ConnectTimeout=5 %REMOTE_USER%@%REMOTE_HOST% "echo 'SSH connection OK'" >nul 2>&1
if !errorlevel! neq 0 (
    echo ERROR: SSH connection failed
    exit /b 1
)
echo OK: SSH connection successful
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 2: Check Remote Prerequisites
REM ══════════════════════════════════════════════════════════════

echo [2/10] Checking remote prerequisites...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% "command -v docker && echo OK: Docker installed || (echo ERROR: Docker not found && exit 1)" >nul 2>&1
if !errorlevel! neq 0 (
    echo ERROR: Docker not installed on remote host
    exit /b 1
)

ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% "command -v docker-compose && echo OK: Docker Compose installed || (echo ERROR: Docker Compose not found && exit 1)" >nul 2>&1
if !errorlevel! neq 0 (
    echo ERROR: Docker Compose not installed on remote host
    exit /b 1
)

ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% "command -v git && echo OK: Git installed || (echo ERROR: Git not found && exit 1)" >nul 2>&1
if !errorlevel! neq 0 (
    echo ERROR: Git not installed on remote host
    exit /b 1
)
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 3: Clone or Update Repository
REM ══════════════════════════════════════════════════════════════

echo [3/10] Cloning/updating repository...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "if [ -d %APP_DIR% ]; then cd %APP_DIR% && git pull origin main; else sudo mkdir -p %APP_DIR% && sudo chown %REMOTE_USER%:%REMOTE_USER% %APP_DIR% && git clone %GITHUB_REPO% %APP_DIR%; fi && echo OK: Repository ready"

if !errorlevel! neq 0 (
    echo ERROR: Repository update failed
    exit /b 1
)
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 4: Create/Update .env file
REM ══════════════════════════════════════════════════════════════

echo [4/10] Creating .env file...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "if [ -f %APP_DIR%/.env.production ]; then cp %APP_DIR%/.env.production %APP_DIR%/.env; else echo 'FLASK_ENV=production' > %APP_DIR%/.env && echo 'SECRET_KEY=CHANGE_THIS' >> %APP_DIR%/.env; fi && echo OK: .env ready"

if !errorlevel! neq 0 (
    echo WARNING: .env creation had issues, but continuing...
)
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 5: Build Docker Image
REM ══════════════════════════════════════════════════════════════

echo [5/10] Building Docker image...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "cd %APP_DIR% && docker build -f Face_recognition/Back\ end/Dockerfile.cloud -t face-recognition-api:latest Face_recognition/Back\ end/ && echo OK: Docker image built"

if !errorlevel! neq 0 (
    echo ERROR: Docker build failed
    exit /b 1
)
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 6: Stop Existing Containers
REM ══════════════════════════════════════════════════════════════

echo [6/10] Stopping existing containers...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml down || true && echo OK: Old containers stopped"
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 7: Start New Containers
REM ══════════════════════════════════════════════════════════════

echo [7/10] Starting containers with Docker Compose...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml up -d && sleep 3 && docker-compose -f docker-compose.prod.yml ps && echo OK: Containers started"

if !errorlevel! neq 0 (
    echo ERROR: Docker Compose startup failed
    exit /b 1
)
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 8: Run Database Migrations
REM ══════════════════════════════════════════════════════════════

echo [8/10] Running database migrations...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml exec -T backend flask db upgrade && echo OK: Database migrations complete"

if !errorlevel! neq 0 (
    echo WARNING: Database migration may have failed, but continuing...
)
echo.

REM ══════════════════════════════════════════════════════════════
REM STEP 9: Health Checks
REM ══════════════════════════════════════════════════════════════

echo [9/10] Performing health checks...
ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml exec -T postgres pg_isready && echo OK: PostgreSQL healthy"

ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% ^
    "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml exec -T redis redis-cli ping && echo OK: Redis healthy"
echo.

REM ══════════════════════════════════════════════════════════════
REM FINAL STATUS
REM ══════════════════════════════════════════════════════════════

echo [10/10] Getting service information...
for /f "tokens=*" %%i in ('ssh -i "%SSH_KEY%" %REMOTE_USER%@%REMOTE_HOST% "hostname -I | awk '{print $1}'"') do set REMOTE_IP=%%i

echo.
echo ================================================================
echo  SUCCESS! Deployment Complete
echo ================================================================
echo.
echo Service Information:
echo    Remote Host IP: %REMOTE_IP%
echo    API URL: http://%REMOTE_HOST%:8080
echo    Nginx: http://%REMOTE_HOST%
echo.
echo Next Steps:
echo.
echo 1. Configure SSL certificates:
echo    scp -i %SSH_KEY% C:\path\to\cert.pem %REMOTE_USER%@%REMOTE_HOST%:%APP_DIR%/ssl/
echo    scp -i %SSH_KEY% C:\path\to\key.pem %REMOTE_USER%@%REMOTE_HOST%:%APP_DIR%/ssl/
echo.
echo 2. Update Edge App config:
echo    Edit Edge_desk\config.py
echo    FLASK_BASE_URL = 'http://%REMOTE_HOST%:8080'
echo.
echo 3. View logs:
echo    ssh -i %SSH_KEY% %REMOTE_USER%@%REMOTE_HOST% "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml logs -f"
echo.
echo 4. Stop containers:
echo    ssh -i %SSH_KEY% %REMOTE_USER%@%REMOTE_HOST% "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml down"
echo.
echo 5. Restart containers:
echo    ssh -i %SSH_KEY% %REMOTE_USER%@%REMOTE_HOST% "cd %APP_DIR% && docker-compose -f docker-compose.prod.yml restart"
echo.

endlocal
