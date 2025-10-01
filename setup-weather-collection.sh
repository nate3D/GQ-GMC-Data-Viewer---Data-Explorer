#!/bin/bash
# Setup script for weather data collection
# This script installs dependencies and sets up the weather data collector

echo "Setting up Weather Data Collector for GMC-800 Radiation Analysis..."

# Check if Python 3 is available
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed. Please install Python 3.8 or later."
    exit 1
fi

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "Error: pip3 is not installed. Please install pip3."
    exit 1
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Check if .env file exists and has API key
if [ ! -f .env ]; then
    echo "Error: .env file not found. Please create one with your OpenWeatherMap API key."
    echo "Example .env content:"
    echo "OPENWEATHER_API_KEY=your_api_key_here"
    echo "POSTGRES_HOST=localhost"
    echo "POSTGRES_PORT=5432"
    echo "POSTGRES_DB=gmc_radiation"
    echo "POSTGRES_USER=gmc_user"
    echo "POSTGRES_PASSWORD=gmc_secure_password_2025"
    exit 1
fi

# Check if API key is set
if ! grep -q "OPENWEATHER_API_KEY=" .env; then
    echo "Warning: OPENWEATHER_API_KEY not found in .env file."
    echo "Please add your OpenWeatherMap API key to the .env file."
fi

echo "Setup complete!"
echo ""
echo "Usage examples:"
echo "  # Collect current weather data once:"
echo "  python3 scripts/weather_data_collector.py"
echo ""
echo "  # Run continuous collection every hour:"
echo "  python3 scripts/weather_data_collector.py --continuous"
echo ""
echo "  # Collect data for specific location:"
echo "  python3 scripts/weather_data_collector.py --lat 40.7128 --lon -74.0060"
echo ""
echo "  # Collect only current weather (no forecast):"
echo "  python3 scripts/weather_data_collector.py --current-only"