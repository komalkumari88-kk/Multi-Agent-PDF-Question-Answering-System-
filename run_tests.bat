@echo off
setlocal
cd /d "%~dp0"

if exist "venv\Scripts\python.exe" (
    set "PY=venv\Scripts\python.exe"
) else (
    echo [WARN] venv not found - using system python. Run setup.bat for a full environment.
    set "PY=python"
)

echo ============================================================
echo  Running test_agents.py
echo  (Live agent-card tests are skipped unless run.bat is running)
echo ============================================================
"%PY%" test_agents.py %*
set RC=%ERRORLEVEL%

echo.
if "%RC%"=="0" (echo [PASS] All tests passed.) else (echo [FAIL] Some tests failed - exit code %RC%.)
pause
exit /b %RC%
