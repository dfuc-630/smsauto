@echo off
REM SMSAuto Backend - Local Development Setup Script for Windows

echo ==========================================
echo SMSAuto Backend - Setup Script
echo ==========================================

REM Check Python installation
echo.
echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.8+
    exit /b 1
)

REM Create virtual environment
echo.
echo Creating virtual environment...
if exist "venv" (
    echo Virtual environment already exists
) else (
    python -m venv venv
    echo Virtual environment created
)

REM Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo.
echo Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

REM Run migrations
echo.
echo Running migrations...
python manage.py migrate

REM Create superuser
echo.
echo Creating superuser...
echo.
echo You will now be prompted to create an admin account.
python manage.py createsuperuser

REM Run check
echo.
echo Verifying setup...
python check_setup.py

echo.
echo ==========================================
echo Setup complete!
echo ==========================================
echo.
echo To start the development server, run:
echo   python manage.py runserver
echo.
echo Then visit: http://localhost:8000/admin/
echo ==========================================
echo.
pause
