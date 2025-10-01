# Weather Data Collection for GMC-800 Radiation Analysis

This module collects weather data from OpenWeatherMap API to provide environmental context for radiation measurements. Weather conditions like wind, precipitation, atmospheric pressure, and air quality can significantly affect radiation readings and their interpretation.

## Features

- **Current Weather Data**: Real-time weather conditions
- **Forecast Data**: Up to 48 hours of forecast data
- **UV Index**: Solar radiation measurements
- **Air Quality**: Pollutant concentrations that may affect radiation readings
- **Smart Caching**: Prevents duplicate API calls by checking existing data
- **Rate Limiting**: Respects API rate limits to prevent quota exhaustion
- **PostgreSQL Integration**: Seamlessly stores data in the same database as radiation data
- **Correlation Views**: Pre-built database views for weather-radiation analysis

## Weather Parameters Collected

### Atmospheric Conditions

- Temperature and "feels like" temperature
- Humidity percentage
- Atmospheric pressure (sea level, ground level)
- Visibility in meters
- Cloud coverage percentage

### Wind Data (Critical for Radiation Dispersion)

- Wind speed (m/s)
- Wind direction (degrees)
- Wind gusts (m/s)

### Precipitation (Affects Radiation Environment)

- Rain accumulation (1h and 3h)
- Snow accumulation (1h and 3h)

### Air Quality (Relevant to Environmental Radiation)

- Air Quality Index (AQI)
- Carbon monoxide (CO)
- Nitrogen compounds (NO, NO₂)
- Ozone (O₃)
- Sulfur dioxide (SO₂)
- Particulate matter (PM2.5, PM10)
- Ammonia (NH₃)

### Solar Radiation

- UV Index

## Installation

### Prerequisites

- Python 3.8 or later
- PostgreSQL database (running via Docker stack)
- OpenWeatherMap API key

### Setup Steps

1. **Get OpenWeatherMap API Key**
   - Sign up at [OpenWeatherMap](https://openweathermap.org/api)
   - Get a free API key (1000 calls/day free tier)
   - Add the key to your `.env` file

2. **Install Dependencies**

   ```bash
   # On Linux/Mac
   ./setup-weather-collection.sh
   
   # On Windows
   setup-weather-collection.bat
   ```

3. **Manual Installation** (if setup scripts don't work)

   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Basic Usage

```bash
# Collect current weather data once
python scripts/weather_data_collector.py

# Specify location (latitude, longitude)
python scripts/weather_data_collector.py --lat 40.7128 --lon -74.0060

# Collect only current weather (skip forecast, UV, air quality)
python scripts/weather_data_collector.py --current-only

# Run continuous collection every hour
python scripts/weather_data_collector.py --continuous

# Run continuous with custom interval (every 30 minutes)
python scripts/weather_data_collector.py --continuous --interval 1800
```

### Advanced Options

```bash
# Skip specific data types
python scripts/weather_data_collector.py --no-forecast --no-uv --no-air-quality

# Get help with all options
python scripts/weather_data_collector.py --help
```

### Scheduled Collection

For automated data collection, use the provided scheduled scripts:

#### Linux/Mac (using cron)

```bash
# Add to crontab for hourly collection
0 * * * * /path/to/project/scripts/scheduled_weather_collection.sh

# Edit crontab
crontab -e
```

#### Windows (using Task Scheduler)

1. Open Task Scheduler
2. Create Basic Task
3. Set trigger (e.g., hourly)
4. Set action to run: `powershell.exe`
5. Add arguments: `-File "C:\path\to\project\scripts\scheduled_weather_collection.ps1"`

## Database Schema

The weather data is stored in the `weather_data` table with the following structure:

```sql
CREATE TABLE weather_data (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    location_lat DECIMAL(10, 6) NOT NULL,
    location_lon DECIMAL(10, 6) NOT NULL,
    location_name VARCHAR(255),
    
    -- Weather conditions
    temperature DECIMAL(5, 2),
    feels_like DECIMAL(5, 2),
    humidity INTEGER,
    pressure DECIMAL(7, 2),
    
    -- Wind data
    wind_speed DECIMAL(5, 2),
    wind_direction INTEGER,
    wind_gust DECIMAL(5, 2),
    
    -- Precipitation
    rain_1h DECIMAL(6, 2),
    rain_3h DECIMAL(6, 2),
    snow_1h DECIMAL(6, 2),
    snow_3h DECIMAL(6, 2),
    
    -- Air quality
    uv_index DECIMAL(4, 2),
    aqi INTEGER,
    pm2_5 DECIMAL(8, 2),
    pm10 DECIMAL(8, 2),
    
    -- Additional fields...
    UNIQUE(timestamp, location_lat, location_lon)
);
```

## Data Analysis

### Pre-built Correlation View

The system creates a view `weather_radiation_correlation` that joins weather and radiation data within 1-hour windows:

```sql
SELECT * FROM weather_radiation_correlation 
WHERE time_diff_seconds <= 1800  -- Within 30 minutes
ORDER BY time_diff_seconds;
```

### Example Queries

```sql
-- Average radiation levels by weather conditions
SELECT 
    weather_main,
    AVG(usv_h) as avg_radiation,
    COUNT(*) as measurements
FROM weather_radiation_correlation 
GROUP BY weather_main
ORDER BY avg_radiation DESC;

-- Wind effect on radiation readings
SELECT 
    CASE 
        WHEN wind_speed < 2 THEN 'Calm'
        WHEN wind_speed < 5 THEN 'Light'
        WHEN wind_speed < 10 THEN 'Moderate'
        ELSE 'Strong'
    END as wind_category,
    AVG(usv_h) as avg_radiation,
    STDDEV(usv_h) as radiation_stddev
FROM weather_radiation_correlation 
GROUP BY wind_category
ORDER BY avg_radiation DESC;

-- Precipitation impact
SELECT 
    CASE 
        WHEN rain_1h > 0 THEN 'Rainy'
        WHEN humidity > 80 THEN 'Very Humid'
        WHEN humidity > 60 THEN 'Humid'
        ELSE 'Dry'
    END as moisture_condition,
    AVG(usv_h) as avg_radiation
FROM weather_radiation_correlation 
GROUP BY moisture_condition;
```

## API Rate Limits

OpenWeatherMap free tier limits:

- 1,000 calls/day
- 60 calls/minute

The script automatically handles rate limiting with 1-second delays between calls. With all data types enabled, each collection cycle uses ~4 API calls:

1. Current weather
2. 5-day forecast (40 data points)
3. UV index
4. Air quality

This allows for ~250 complete collection cycles per day, or roughly every 5-6 minutes if run continuously.

## Logging

All activities are logged to:

- Console output (real-time)
- `weather_data_collection.log` (when run directly)
- `logs/weather_collection_YYYYMMDD.log` (when run via scheduled scripts)

Log levels:

- INFO: Normal operations
- WARNING: Non-critical issues
- ERROR: Critical failures

## Troubleshooting

### Common Issues

1. **"Unable to import" errors**

   ```bash
   pip install -r requirements.txt
   ```

2. **API key not found**
   - Check `.env` file exists
   - Verify `OPENWEATHER_API_KEY=your_key_here` is set
   - Ensure no spaces around the equals sign

3. **Database connection failed**
   - Ensure Docker stack is running: `docker-compose up -d`
   - Check database credentials in `.env`
   - Verify PostgreSQL is accepting connections

4. **API quota exceeded**
   - Check your OpenWeatherMap account usage
   - Reduce collection frequency
   - Consider upgrading to paid plan for higher limits

5. **Location not found**
   - Verify latitude and longitude values
   - Ensure coordinates are in decimal degrees format
   - Check that coordinates are valid (lat: -90 to 90, lon: -180 to 180)

### Debug Mode

For troubleshooting, you can increase logging verbosity by modifying the script:

```python
# Change logging level in the script
logging.basicConfig(level=logging.DEBUG, ...)
```

## Integration with Analysis Tools

The weather data integrates seamlessly with:

- **Grafana**: Create dashboards showing weather-radiation correlations
- **Jupyter Notebooks**: Use for statistical analysis and visualization
- **Metabase**: Build business intelligence reports
- **Superset**: Create interactive visualizations

Example Grafana dashboard queries:

```sql
-- Weather overlay for radiation time series
SELECT 
    timestamp,
    usv_h,
    temperature,
    humidity,
    wind_speed
FROM weather_radiation_correlation 
WHERE timestamp > NOW() - INTERVAL '24 hours'
ORDER BY timestamp;
```

## Contributing

To extend the weather data collection:

1. **Add new weather parameters**: Modify `_extract_weather_data()` method
2. **Support new APIs**: Create new collector classes
3. **Add data validation**: Implement data quality checks
4. **Enhance correlations**: Add new analysis views

## License

This weather data collection module is part of the GMC-800 radiation analysis stack and follows the same licensing terms as the main project.

## Support

For issues and questions:

1. Check the troubleshooting section above
2. Review log files for error details
3. Verify API key and database configuration
4. Ensure all dependencies are installed correctly
