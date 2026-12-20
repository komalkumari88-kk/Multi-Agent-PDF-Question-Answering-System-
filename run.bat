@echo off
setlocal
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found. Run setup.bat first.
    pause
    exit /b 1
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo Created .env from .env.example. Edit it if you need another LLM provider.
    )
)

set "BUSY="
for %%P in (10001 10002 10003 10004 9888) do (
    netstat -ano | findstr ":%%P " | findstr LISTENING >nul && (
        echo [ERROR] Port %%P is already in use.
        set "BUSY=1"
    )
)
if defined BUSY (
    echo Run stop.bat to free the ports, then run this script again.
    pause
    exit /b 1
)

echo ============================================
echo   Multi-Agent PDF Question Answering System
echo ============================================
echo.
echo Starting the four agents...
start "PDF Agent (10001)" cmd /k "cd /d "%~dp0" && venv\Scripts\python.exe -m pdf_agent.main"
start "Retrieval Agent (10002)" cmd /k "cd /d "%~dp0" && venv\Scripts\python.exe -m retrieval_agent.main"
start "Answer Agent (10003)" cmd /k "cd /d "%~dp0" && venv\Scripts\python.exe -m answer_agent.main"
start "Coordinator Agent (10004)" cmd /k "cd /d "%~dp0" && venv\Scripts\python.exe -m coordinator.main"

timeout /t 3 /nobreak >nul

echo Starting Streamlit UI...
start "Streamlit UI (9888)" cmd /k "cd /d "%~dp0" && venv\Scripts\python.exe -m streamlit run app.py --server.port 9888 --server.headless true"

timeout /t 5 /nobreak >nul
start "" http://localhost:9888

echo.
echo UI:                http://localhost:9888
echo PDF Agent Card:    http://127.0.0.1:10001/.well-known/agent-card.json
echo Retrieval Card:    http://127.0.0.1:10002/.well-known/agent-card.json
echo Answer Card:       http://127.0.0.1:10003/.well-known/agent-card.json
echo Coordinator Card:  http://127.0.0.1:10004/.well-known/agent-card.json
echo.
echo Run run_tests.bat to check agent health.
echo Run stop.bat to stop all agents and the UI.
pause
