@echo off
REM Setup script for Fraud Detection Platform (Windows)
REM Google AI Agents Capstone Project

echo ========================================================================
echo   Real-Time Fraud Detection Platform - Setup
echo   Google AI Agents Capstone Project
echo ========================================================================
echo.

REM Check Python
echo Checking Python version...
python --version
if errorlevel 1 (
    echo Python is not installed. Please install Python 3.9 or higher.
    exit /b 1
)

REM Create virtual environment
echo.
echo Creating virtual environment...
if not exist venv (
    python -m venv venv
    echo    Virtual environment created
) else (
    echo    Virtual environment already exists
)

REM Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1
echo    pip upgraded

REM Install dependencies
echo.
echo Installing dependencies...
pip install -r requirements.txt
echo    Dependencies installed

REM Create .env file
echo.
echo Setting up environment variables...
if not exist .env (
    copy .env.example .env
    echo    Created .env file from template
    echo    Please edit .env and add your GOOGLE_API_KEY
) else (
    echo    .env file already exists
)

REM Generate test data
echo.
echo Generating test data...
python data\generate_test_data.py
echo    Test data generated

REM Quick validation
echo.
echo Running quick validation test...
python -c "from main import FraudDetectionOrchestrator; print('Import successful')"

echo.
echo ========================================================================
echo   Setup Complete!
echo ========================================================================
echo.
echo Next steps:
echo   1. Edit .env file and add your GOOGLE_API_KEY (optional)
echo   2. Run the demo: python run_demo.py
echo   3. Run tests: python tests\test_fraud_scenarios.py
echo.
echo To activate the virtual environment in future sessions:
echo   venv\Scripts\activate.bat
echo.
echo ========================================================================

pause
