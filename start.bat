@echo off
echo ============================================
echo   PatchManager Pro - Local Dev Startup
echo ============================================

:: --- Backend ---
echo.
echo [1/3] Setting up Python virtual environment...
cd backend
if not exist venv (
    python -m venv venv
)
call venv\Scripts\activate.bat
echo [2/3] Installing backend dependencies...
pip install -r requirements-local.txt --quiet
echo [3/3] Starting backend on http://localhost:8000 ...
start "PatchManager Backend" cmd /k "venv\Scripts\activate && uvicorn app.main:app --reload --port 8000"
cd ..

:: --- Frontend ---
echo.
echo [4/4] Installing and starting frontend on http://localhost:3000 ...
cd frontend
if not exist node_modules (
    npm install
)
start "PatchManager Frontend" cmd /k "npm run dev"
cd ..

echo.
echo ============================================
echo   App running!
echo   Backend API : http://localhost:8000
echo   API Docs    : http://localhost:8000/api/docs
echo   Frontend    : http://localhost:3000
echo   Login       : admin@example.com / Admin@123
echo ============================================
pause
