@echo off
echo ================================
echo   V-Fit AI Production Build
echo ================================
echo.

REM Build React frontend
echo [1/2] Building React frontend...
cd /d d:\跨克\virtual-tryon-agent\frontend-react
call npx vite build
if %ERRORLEVEL% neq 0 (
    echo Build failed!
    pause
    exit /b 1
)

echo.
echo [2/2] Build complete!
echo Output: d:\跨克\virtual-tryon-agent\frontend-react\dist\
echo.
echo To deploy with Nginx:
echo   1. Copy deploy\nginx.conf to Nginx conf directory
echo   2. Start FastAPI: .venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
echo   3. Start Nginx
echo   4. Visit http://localhost
echo.
pause
