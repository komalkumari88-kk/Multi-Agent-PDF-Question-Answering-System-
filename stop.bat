@echo off
setlocal
echo ============================================================
echo  Stopping agents and Streamlit (ports 10001-10004, 9888)
echo ============================================================
for %%P in (10001 10002 10003 10004 9888) do (
    for /f "tokens=5" %%I in ('netstat -ano ^| findstr ":%%P " ^| findstr LISTENING') do (
        echo Stopping PID %%I on port %%P
        taskkill /PID %%I /F >nul 2>&1
    )
)
echo Done.
pause
