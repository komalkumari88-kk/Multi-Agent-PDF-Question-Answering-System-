@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo  Multi-Agent PDF QA (A2A) - Setup
echo ============================================

rem --- Pick a Python interpreter (prefer 3.12, fall back to python on PATH) ---
set "PYEXE="
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined PYEXE (
    where python >nul 2>&1 && set "PYEXE=python"
)
if not defined PYEXE (
    echo ERROR: Python not found. Install Python 3.12 from https://www.python.org/downloads/
    pause
    exit /b 1
)
echo Using Python: %PYEXE%
"%PYEXE%" --version

if not exist "venv\Scripts\python.exe" (
    echo [1/4] Creating virtual environment...
    "%PYEXE%" -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
) else (
    echo [1/4] Virtual environment already exists.
)

echo [2/4] Installing dependencies from requirements.txt...
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        echo [3/4] Creating .env from .env.example...
        copy /Y ".env.example" ".env" >nul
        echo       Created .env. Edit .env to set LLM_PROVIDER ^(local, groq, or xai^) and API keys.
    ) else (
        echo [3/4] WARNING: .env.example not found; please create .env manually.
    )
) else (
    echo [3/4] .env already exists.
)

if not exist "data" mkdir "data"
if not exist "shared\extracted_text" mkdir "shared\extracted_text"
if not exist "shared\retrieved_context" mkdir "shared\retrieved_context"

echo [4/4] Verifying key imports...
venv\Scripts\python.exe -c "import a2a, uvicorn, httpx, pypdf, streamlit, dotenv, openai; print('      Core packages OK')"
if errorlevel 1 (
    echo WARNING: Some packages failed to import. Re-run setup.bat or check the errors above.
)

echo.
echo Setup complete!
echo Next steps:
echo   1. Review .env ^(default LLM_PROVIDER=local works without an API key^)
echo   2. run.bat        - start all 4 agents and the Streamlit UI
echo   3. run_tests.bat  - run unit tests and agent health checks
echo   4. stop.bat       - stop all agents and the UI
pause
