@echo off

echo ==========================================
echo          CLAWSWEEP STARTING
echo ==========================================

call D:\conda\Scripts\activate.bat clawsweep

cd /d D:\clawsweep

set "PYTHON=D:\conda\envs\clawsweep\python.exe"
set "PYTHONW=D:\conda\envs\clawsweep\pythonw.exe"

set "PATH=C:\Windows\System32\WindowsPowerShell\v1.0;%PATH%"

echo.
echo Python:
"%PYTHON%" --version

echo.
echo Starting FastAPI...

start "ClawSweep API" cmd /k ""%PYTHON%" -m uvicorn api_server:app --host 0.0.0.0 --port 8000"

timeout /t 5 /nobreak >nul

echo.
echo Starting ClawSweep GUI...

start "ClawSweep GUI" "%PYTHONW%" gui_app.py

echo.
echo ==========================================
echo          CLAWSWEEP STARTED
echo ==========================================

exit