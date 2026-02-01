@echo off
echo ============================================
echo   LuckyBet Casino - Windows Quick Start
echo ============================================
echo.

REM Check Docker
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Docker not found!
    echo Please install Docker Desktop from:
    echo https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

echo [OK] Docker found
echo.

REM Check .env file
if not exist .env (
    echo [ERROR] .env file not found!
    echo Please create .env file first.
    pause
    exit /b 1
)

echo [OK] .env file found
echo.

echo Starting LuckyBet Casino...
echo.

REM Start services
docker-compose up -d --build

echo.
echo ============================================
echo   LuckyBet Casino is starting...
echo ============================================
echo.
echo Services:
echo   Frontend:  http://localhost:3000
echo   Backend:   http://localhost:8000
echo   API Docs:  http://localhost:8000/docs
echo.
echo View logs: docker-compose logs -f
echo Stop:      docker-compose down
echo.
echo Waiting for services to start...
timeout /t 10 /nobreak >nul

echo.
echo Done! Opening browser...
start http://localhost:3000

pause