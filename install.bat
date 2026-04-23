@echo off
setlocal

cd /d "%~dp0"

echo ==================================================
echo AWS Waste Finder - Install
echo ==================================================
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python was not found on this system.
    echo Please install Python 3.14+ and make sure it is available in PATH.
    echo.
    pause
    exit /b 1
)

echo Using project folder:
echo %CD%
echo.

if exist ".venv\Scripts\python.exe" (
    echo Virtual environment already exists at .venv
) else (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        echo.
        pause
        exit /b 1
    )
)

echo.
echo Upgrading pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 (
    echo ERROR: Failed to upgrade pip.
    echo.
    pause
    exit /b 1
)

echo.
echo Installing dependencies from requirements.txt...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    echo.
    pause
    exit /b 1
)

echo.
echo Install complete.
echo You can now run the tool using run.bat
echo.
pause
exit /b 0