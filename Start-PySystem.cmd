@echo off
setlocal
cd /d "%~dp0"
title PySystem - Local Monitor
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
echo Creating the project environment...
py -3.13 -m venv .venv
if not errorlevel 1 goto install
py -3.12 -m venv .venv
if not errorlevel 1 goto install
python -m venv .venv
if errorlevel 1 goto failed
goto install

:check
"%PY%" -c "import psutil, rich, plotly, streamlit" >nul 2>&1
if not errorlevel 1 goto menu

:install
echo Installing packages from requirements.txt. Internet access is needed.
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed

:menu
echo.
echo   PySystem  /  Local monitor
echo   1. System overview
echo   2. Live terminal dashboard
echo   3. Web dashboard
echo   4. Save JSON and CSV reports
echo   5. Run automated tests
echo   6. Exit
choice /c 123456 /n /m "Select 1-6: "
if errorlevel 6 exit /b 0
if errorlevel 5 goto test
if errorlevel 4 goto report
if errorlevel 3 goto web
if errorlevel 2 goto terminal
"%PY%" main.py overview
goto menu

:terminal
echo Press Ctrl+C to stop.
"%PY%" main.py dashboard
goto menu

:web
echo When the server is ready, open http://127.0.0.1:8501
echo Press Ctrl+C to stop.
"%PY%" main.py web
goto menu

:report
"%PY%" main.py report
goto menu

:test
"%PY%" -m unittest discover -v
goto menu

:failed
echo Setup failed. Check Python 3.13, internet access and folder permissions.
echo See README.md for manual setup and troubleshooting.
pause
exit /b 1
