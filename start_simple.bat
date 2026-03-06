@echo off
echo ==========================================
echo Starting Backend and Frontend Services
echo ==========================================
echo.

:: Start Backend
echo [1/2] Starting FastAPI Backend...
cd /d "%~dp0backend"
start "Backend Service" cmd /k "call conda activate wuhan_road_assistant && python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
timeout /t 3 /nobreak >nul
echo [OK] Backend started at http://localhost:8000

:: Start Frontend
echo [2/2] Starting React Frontend...
cd /d "%~dp0frontend"
start "Frontend Service" cmd /k "npm run dev"
timeout /t 3 /nobreak >nul
echo [OK] Frontend started at http://localhost:5173

echo.
echo ==========================================
echo Services Started Successfully!
echo ==========================================
echo.
echo Access URLs:
echo   - Frontend: http://localhost:5173
echo   - Backend:  http://localhost:8000
echo   - API Docs: http://localhost:8000/api/docs
echo.
echo Press any key to close this window (services will continue running)
pause >nul
