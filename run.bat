@echo off
setlocal

cd /d "%~dp0"

echo ==================================================
echo AWS Waste Finder - Run
echo ==================================================
echo.

set "PYTHON_EXE="

if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=.venv\Scripts\python.exe"
    echo Using virtual environment Python.
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo ERROR: No Python interpreter found.
        echo Run install.bat first, or install Python and add it to PATH.
        echo.
        pause
        exit /b 1
    )
    set "PYTHON_EXE=python"
    echo Virtual environment not found. Using system Python.
)

echo.
echo Running AWS Waste Finder...
"%PYTHON_EXE%" src\main.py
set "APP_EXIT_CODE=%ERRORLEVEL%"

echo.
if "%APP_EXIT_CODE%"=="0" (
    echo AWS Waste Finder finished successfully.
) else (
    echo AWS Waste Finder failed with exit code %APP_EXIT_CODE%.
)

echo.
pause
exit /b %APP_EXIT_CODE%