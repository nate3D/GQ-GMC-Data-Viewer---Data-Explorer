@echo off
REM Setup script for weather data collection on Windows
REM This script installs dependencies and sets up the weather data collector

echo Setting up Weather Data Collector for GMC-800 Radiation Analysis...

REM Check if Python 3 is available
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH. Please install Python 3.8 or later.
    pause
    exit /b 1
)

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo Error: pip is not installed. Please install pip.
    pause
    exit /b 1
)

REM Install Python dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Check if .env file exists
if not exist .env (
    echo Error: .env file not found. Please create one with your OpenWeatherMap API key.
    echo Example .env content:
    echo OPENWEATHER_API_KEY=your_api_key_here
    echo POSTGRES_HOST=localhost
    echo POSTGRES_PORT=5432
    echo POSTGRES_DB=gmc_radiation
    echo POSTGRES_USER=gmc_user
    echo POSTGRES_PASSWORD=gmc_secure_password_2025
    pause
    exit /b 1
)

REM Check if API key is set
findstr "OPENWEATHER_API_KEY=" .env >nul
if errorlevel 1 (
    echo Warning: OPENWEATHER_API_KEY not found in .env file.
    echo Please add your OpenWeatherMap API key to the .env file.
)

echo Setup complete!
echo.
echo Usage examples:
echo   # Collect current weather data once:
echo   python scripts\weather_data_collector.py
echo.
echo   # Run continuous collection every hour:
echo   python scripts\weather_data_collector.py --continuous
echo.
echo   # Collect data for specific location:
echo   python scripts\weather_data_collector.py --lat 40.7128 --lon -74.0060
echo.
echo   # Collect only current weather (no forecast):
echo   python scripts\weather_data_collector.py --current-only
echo.
pause