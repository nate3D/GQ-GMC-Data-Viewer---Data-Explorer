#!/usr/bin/env python3
"""
Weather Data Collection Script for GMC-800 Radiation Analysis

This script fetches weather data from OpenWeatherMap One Call API 3.0 and stores it
in PostgreSQL for correlation analysis with radiation measurements. It optimizes API
usage by checking for existing data and only fetching new/missing records.

Features:
- Uses efficient One Call API 3.0 (single call gets all data)
- Fetches current weather, hourly forecasts, daily forecasts, and alerts
- Stores weather parameters relevant to radiation analysis
- Prevents duplicate API calls by checking existing data
- Handles rate limiting and API errors gracefully
- Supports both current weather and historical data collection

Requirements:
- OpenWeatherMap One Call API 3.0 subscription (1000 free calls/day)
- PostgreSQL database for data storage

Author: GMC Data Analysis Team
Date: 2025-09-30
"""

import os
import sys
import logging
import argparse
import json
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple
import time
import requests
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv


# Load environment variables
# Look for .env file in the parent directory (project root)
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
env_file = os.path.join(project_root, ".env")
load_dotenv(env_file)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("weather_data_collection.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


class WeatherDataCollector:
    """Collect and store weather data for radiation analysis using One Call API 3.0."""

    def __init__(self, api_key: str, location: Optional[Dict[str, float]] = None):
        """
        Initialize the weather data collector.

        Args:
            api_key: OpenWeatherMap API key with One Call API 3.0 access
            location: Dict with 'lat' and 'lon' keys for location
        """
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/3.0/onecall"
        self.location = location or {
            "lat": 35.154247700041154,
            "lon": -89.74523033460497,
        }  # Default: Memphis, TN area
        self.db_config = self._get_db_config()
        self.rate_limit_delay = (
            6.0  # Minimum seconds between API calls (10 calls/min max)
        )
        self.last_api_call = 0

    def _get_db_config(self) -> Dict[str, str]:
        """Get database configuration from environment variables."""
        return {
            "host": os.getenv("POSTGRES_HOST", "localhost"),
            "port": os.getenv("POSTGRES_PORT", "5432"),
            "database": os.getenv("POSTGRES_DB", "gmc_radiation"),
            "user": os.getenv("POSTGRES_USER", "gmc_user"),
            "password": os.getenv("POSTGRES_PASSWORD", "gmc_secure_password_2025"),
        }

    def _wait_for_rate_limit(self):
        """Ensure we don't exceed API rate limits."""
        current_time = time.time()
        time_since_last_call = current_time - self.last_api_call
        if time_since_last_call < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - time_since_last_call
            logger.info(f"Rate limiting: waiting {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        self.last_api_call = time.time()

    def _make_api_request(self, params: Dict) -> Optional[Dict]:
        """
        Make an API request to One Call API 3.0 with error handling and rate limiting.

        Args:
            params: Query parameters

        Returns:
            API response data or None if error
        """
        self._wait_for_rate_limit()

        url = self.base_url
        params["appid"] = self.api_key
        params["units"] = "metric"  # Use metric units
        params["lat"] = self.location["lat"]
        params["lon"] = self.location["lon"]

        try:
            logger.info("Making One Call API 3.0 request")
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed: {e}")
            if hasattr(e, "response") and e.response is not None:
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response text: {e.response.text}")
            return None
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse API response: {e}")
            return None

    def _connect_to_db(self) -> Optional[psycopg2.extensions.connection]:
        """Establish database connection."""
        try:
            conn = psycopg2.connect(
                host=self.db_config["host"],
                port=self.db_config["port"],
                database=self.db_config["database"],
                user=self.db_config["user"],
                password=self.db_config["password"],
            )
            return conn
        except psycopg2.Error as e:
            logger.error(f"Database connection failed: {e}")
            return None

    def _ensure_weather_table_exists(self, conn: psycopg2.extensions.connection):
        """Create weather data table if it doesn't exist - updated for One Call API 3.0."""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS weather_data (
            id SERIAL PRIMARY KEY,
            timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
            location_lat DECIMAL(10, 6) NOT NULL,
            location_lon DECIMAL(10, 6) NOT NULL,
            location_name VARCHAR(255),
            timezone VARCHAR(100),
            timezone_offset INTEGER,
            
            -- Current weather conditions
            temperature DECIMAL(5, 2),  -- Celsius
            feels_like DECIMAL(5, 2),   -- Celsius
            humidity INTEGER,           -- Percentage
            pressure DECIMAL(7, 2),     -- hPa
            dew_point DECIMAL(5, 2),    -- Celsius
            
            -- Wind data (important for radiation dispersion)
            wind_speed DECIMAL(5, 2),   -- m/s
            wind_direction INTEGER,     -- degrees
            wind_gust DECIMAL(5, 2),    -- m/s
            
            -- Precipitation (affects radiation measurement environment)
            rain_1h DECIMAL(6, 2),      -- mm
            snow_1h DECIMAL(6, 2),      -- mm
            
            -- Atmospheric conditions
            visibility INTEGER,         -- meters
            cloud_coverage INTEGER,     -- percentage
            weather_main VARCHAR(50),   -- Main weather category
            weather_description TEXT,   -- Detailed description
            weather_icon VARCHAR(10),   -- Weather icon code
            
            -- Solar and UV data (relevant to radiation analysis)
            sunrise TIMESTAMP WITH TIME ZONE,
            sunset TIMESTAMP WITH TIME ZONE,
            uv_index DECIMAL(4, 2),
            
            -- Data type indicators
            data_type VARCHAR(20) DEFAULT 'current',  -- 'current', 'hourly', 'daily'
            forecast_time TIMESTAMP WITH TIME ZONE,   -- For forecast data
            
            -- Daily aggregates (for daily forecast records)
            temp_min DECIMAL(5, 2),     -- Daily minimum temperature
            temp_max DECIMAL(5, 2),     -- Daily maximum temperature
            temp_morn DECIMAL(5, 2),    -- Morning temperature
            temp_day DECIMAL(5, 2),     -- Day temperature
            temp_eve DECIMAL(5, 2),     -- Evening temperature
            temp_night DECIMAL(5, 2),   -- Night temperature
            
            -- Additional daily data
            moon_phase DECIMAL(3, 2),   -- Moon phase (0-1)
            precipitation_prob DECIMAL(3, 2),  -- Probability of precipitation (0-1)
            daily_rain DECIMAL(6, 2),   -- Daily rain total (mm)
            daily_snow DECIMAL(6, 2),   -- Daily snow total (mm)
            
            -- Metadata
            data_source VARCHAR(50) DEFAULT 'onecall_3.0',
            api_call_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            UNIQUE(timestamp, location_lat, location_lon, data_type, forecast_time)
        );
        
        -- Create weather alerts table
        CREATE TABLE IF NOT EXISTS weather_alerts (
            id SERIAL PRIMARY KEY,
            location_lat DECIMAL(10, 6) NOT NULL,
            location_lon DECIMAL(10, 6) NOT NULL,
            sender_name TEXT,
            event VARCHAR(255),
            start_time TIMESTAMP WITH TIME ZONE,
            end_time TIMESTAMP WITH TIME ZONE,
            description TEXT,
            tags TEXT[],
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            UNIQUE(location_lat, location_lon, event, start_time)
        );
        
        -- Create indexes for efficient queries
        CREATE INDEX IF NOT EXISTS idx_weather_timestamp ON weather_data(timestamp);
        CREATE INDEX IF NOT EXISTS idx_weather_location ON weather_data(location_lat, location_lon);
        CREATE INDEX IF NOT EXISTS idx_weather_data_type ON weather_data(data_type);
        CREATE INDEX IF NOT EXISTS idx_weather_forecast_time ON weather_data(forecast_time);
        CREATE INDEX IF NOT EXISTS idx_weather_created_at ON weather_data(created_at);
        CREATE INDEX IF NOT EXISTS idx_weather_wind ON weather_data(wind_speed, wind_direction);
        CREATE INDEX IF NOT EXISTS idx_weather_pressure ON weather_data(pressure);
        CREATE INDEX IF NOT EXISTS idx_weather_uv ON weather_data(uv_index);
        
        CREATE INDEX IF NOT EXISTS idx_alerts_location ON weather_alerts(location_lat, location_lon);
        CREATE INDEX IF NOT EXISTS idx_alerts_time ON weather_alerts(start_time, end_time);
        CREATE INDEX IF NOT EXISTS idx_alerts_event ON weather_alerts(event);
        
        -- Create updated view for weather-radiation correlation analysis
        CREATE OR REPLACE VIEW weather_radiation_correlation AS
        SELECT 
            w.timestamp as weather_time,
            r.timestamp as radiation_time,
            w.data_type,
            w.temperature,
            w.feels_like,
            w.humidity,
            w.pressure,
            w.dew_point,
            w.wind_speed,
            w.wind_direction,
            w.rain_1h,
            w.cloud_coverage,
            w.uv_index,
            w.visibility,
            w.weather_main,
            w.weather_description,
            r.usv_h,
            r.cpm,
            r.measurement_type,
            ABS(EXTRACT(EPOCH FROM (w.timestamp - r.timestamp))) as time_diff_seconds
        FROM weather_data w
        CROSS JOIN gmc_radiation_data r
        WHERE w.data_type = 'current'  -- Only use current weather for correlation
        AND ABS(EXTRACT(EPOCH FROM (w.timestamp - r.timestamp))) <= 3600  -- Within 1 hour
        ORDER BY time_diff_seconds;
        
        -- Create view for hourly weather trends
        CREATE OR REPLACE VIEW hourly_weather_trends AS
        SELECT 
            DATE_TRUNC('hour', timestamp) as hour,
            location_lat,
            location_lon,
            AVG(temperature) as avg_temperature,
            AVG(humidity) as avg_humidity,
            AVG(pressure) as avg_pressure,
            AVG(wind_speed) as avg_wind_speed,
            AVG(uv_index) as avg_uv_index,
            COUNT(*) as measurements
        FROM weather_data 
        WHERE data_type IN ('current', 'hourly')
        GROUP BY DATE_TRUNC('hour', timestamp), location_lat, location_lon
        ORDER BY hour DESC;
        """

        try:
            with conn.cursor() as cursor:
                cursor.execute(create_table_sql)
                conn.commit()
                logger.info("Weather tables and indexes created successfully")
        except psycopg2.Error as e:
            logger.error(f"Failed to create weather tables: {e}")
            conn.rollback()
            raise

    def _check_existing_data(
        self,
        conn: psycopg2.extensions.connection,
        timestamp: datetime,
        data_type: str = "current",
        forecast_time: Optional[datetime] = None,
    ) -> bool:
        """
        Check if weather data already exists for the given timestamp, location, and type.

        Args:
            conn: Database connection
            timestamp: Timestamp to check
            data_type: Type of data ('current', 'hourly', 'daily')
            forecast_time: Forecast timestamp (for forecast data)

        Returns:
            True if data exists, False otherwise
        """
        if forecast_time:
            query = """
            SELECT COUNT(*) FROM weather_data 
            WHERE timestamp = %s 
            AND location_lat = %s 
            AND location_lon = %s
            AND data_type = %s
            AND forecast_time = %s
            """
            params = (
                timestamp,
                self.location["lat"],
                self.location["lon"],
                data_type,
                forecast_time,
            )
        else:
            query = """
            SELECT COUNT(*) FROM weather_data 
            WHERE timestamp = %s 
            AND location_lat = %s 
            AND location_lon = %s
            AND data_type = %s
            """
            params = (timestamp, self.location["lat"], self.location["lon"], data_type)

        try:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                result = cursor.fetchone()
                count = result[0] if result else 0
                return count > 0
        except psycopg2.Error as e:
            logger.error(f"Failed to check existing data: {e}")
            return False

    def _extract_current_weather_data(self, onecall_response: Dict) -> Dict:
        """
        Extract current weather data from One Call API 3.0 response.

        Args:
            onecall_response: Raw One Call API response

        Returns:
            Processed current weather data dictionary
        """
        current = onecall_response.get("current", {})

        data = {
            "timestamp": datetime.fromtimestamp(current["dt"], tz=timezone.utc),
            "location_lat": self.location["lat"],
            "location_lon": self.location["lon"],
            "location_name": f"Lat: {self.location['lat']}, Lon: {self.location['lon']}",
            "timezone": onecall_response.get("timezone"),
            "timezone_offset": onecall_response.get("timezone_offset"),
            "data_type": "current",
            "forecast_time": None,
        }

        # Main weather data
        data.update(
            {
                "temperature": current.get("temp"),
                "feels_like": current.get("feels_like"),
                "humidity": current.get("humidity"),
                "pressure": current.get("pressure"),
                "dew_point": current.get("dew_point"),
            }
        )

        # Wind data
        data.update(
            {
                "wind_speed": current.get("wind_speed"),
                "wind_direction": current.get("wind_deg"),
                "wind_gust": current.get("wind_gust"),  # "(where available)" per docs
            }
        )

        # Precipitation - handle structure properly
        rain = current.get("rain", {})
        snow = current.get("snow", {})
        data.update(
            {
                "rain_1h": rain.get("1h") if rain else None,
                "snow_1h": snow.get("1h") if snow else None,
            }
        )

        # Atmospheric conditions
        data.update(
            {
                "visibility": current.get("visibility"),
                "cloud_coverage": current.get("clouds"),
                "uv_index": current.get("uvi"),
            }
        )

        # Solar data
        if current.get("sunrise"):
            data["sunrise"] = datetime.fromtimestamp(
                current["sunrise"], tz=timezone.utc
            )
        if current.get("sunset"):
            data["sunset"] = datetime.fromtimestamp(current["sunset"], tz=timezone.utc)

        # Weather description
        weather_list = current.get("weather", [])
        if weather_list:
            weather = weather_list[0]
            data.update(
                {
                    "weather_main": weather.get("main"),
                    "weather_description": weather.get("description"),
                    "weather_icon": weather.get("icon"),
                }
            )

        # Add daily temperature fields as None for current weather
        data.update(
            {
                "temp_min": None,
                "temp_max": None,
                "temp_morn": None,
                "temp_day": None,
                "temp_eve": None,
                "temp_night": None,
                "moon_phase": None,
                "precipitation_prob": None,
                "daily_rain": None,
                "daily_snow": None,
            }
        )

        return data

    def _extract_hourly_weather_data(self, onecall_response: Dict) -> List[Dict]:
        """
        Extract hourly forecast data from One Call API 3.0 response.

        Args:
            onecall_response: Raw One Call API response

        Returns:
            List of processed hourly weather data dictionaries
        """
        hourly_list = onecall_response.get("hourly", [])
        hourly_data = []

        for hour_data in hourly_list:
            data = {
                "timestamp": datetime.fromtimestamp(hour_data["dt"], tz=timezone.utc),
                "location_lat": self.location["lat"],
                "location_lon": self.location["lon"],
                "location_name": f"Lat: {self.location['lat']}, Lon: {self.location['lon']}",
                "timezone": onecall_response.get("timezone"),
                "timezone_offset": onecall_response.get("timezone_offset"),
                "data_type": "hourly",
                "forecast_time": datetime.fromtimestamp(
                    hour_data["dt"], tz=timezone.utc
                ),
            }

            # Main weather data
            data.update(
                {
                    "temperature": hour_data.get("temp"),
                    "feels_like": hour_data.get("feels_like"),
                    "humidity": hour_data.get("humidity"),
                    "pressure": hour_data.get("pressure"),
                    "dew_point": hour_data.get("dew_point"),
                }
            )

            # Wind data
            data.update(
                {
                    "wind_speed": hour_data.get("wind_speed"),
                    "wind_direction": hour_data.get("wind_deg"),
                    "wind_gust": hour_data.get(
                        "wind_gust"
                    ),  # "(where available)" per docs
                }
            )

            # Precipitation - handle structure properly
            rain = hour_data.get("rain", {})
            snow = hour_data.get("snow", {})
            data.update(
                {
                    "rain_1h": rain.get("1h") if rain else None,
                    "snow_1h": snow.get("1h") if snow else None,
                    "precipitation_prob": hour_data.get("pop"),
                }
            )

            # Atmospheric conditions
            data.update(
                {
                    "visibility": hour_data.get("visibility"),
                    "cloud_coverage": hour_data.get("clouds"),
                    "uv_index": hour_data.get("uvi"),
                }
            )

            # Weather description
            weather_list = hour_data.get("weather", [])
            if weather_list:
                weather = weather_list[0]
                data.update(
                    {
                        "weather_main": weather.get("main"),
                        "weather_description": weather.get("description"),
                        "weather_icon": weather.get("icon"),
                    }
                )

            # Add fields that don't exist in hourly data as None
            data.update(
                {
                    "sunrise": None,
                    "sunset": None,
                    "temp_min": None,
                    "temp_max": None,
                    "temp_morn": None,
                    "temp_day": None,
                    "temp_eve": None,
                    "temp_night": None,
                    "moon_phase": None,
                    "daily_rain": None,
                    "daily_snow": None,
                }
            )

            hourly_data.append(data)

        return hourly_data

    def _extract_daily_weather_data(self, onecall_response: Dict) -> List[Dict]:
        """
        Extract daily forecast data from One Call API 3.0 response.

        Args:
            onecall_response: Raw One Call API response

        Returns:
            List of processed daily weather data dictionaries
        """
        daily_list = onecall_response.get("daily", [])
        daily_data = []

        for day_data in daily_list:
            data = {
                "timestamp": datetime.fromtimestamp(day_data["dt"], tz=timezone.utc),
                "location_lat": self.location["lat"],
                "location_lon": self.location["lon"],
                "location_name": f"Lat: {self.location['lat']}, Lon: {self.location['lon']}",
                "timezone": onecall_response.get("timezone"),
                "timezone_offset": onecall_response.get("timezone_offset"),
                "data_type": "daily",
                "forecast_time": datetime.fromtimestamp(
                    day_data["dt"], tz=timezone.utc
                ),
            }

            # Temperature data
            temp = day_data.get("temp", {})
            feels_like = day_data.get("feels_like", {})
            data.update(
                {
                    "temperature": temp.get("day"),  # Use day temperature as main temp
                    "feels_like": feels_like.get("day"),
                    "temp_min": temp.get("min"),
                    "temp_max": temp.get("max"),
                    "temp_morn": temp.get("morn"),
                    "temp_day": temp.get("day"),
                    "temp_eve": temp.get("eve"),
                    "temp_night": temp.get("night"),
                }
            )

            # Other weather data
            data.update(
                {
                    "humidity": day_data.get("humidity"),
                    "pressure": day_data.get("pressure"),
                    "dew_point": day_data.get("dew_point"),
                    "wind_speed": day_data.get("wind_speed"),
                    "wind_direction": day_data.get("wind_deg"),
                    "wind_gust": day_data.get(
                        "wind_gust"
                    ),  # "(where available)" per docs
                    "cloud_coverage": day_data.get("clouds"),
                    "uv_index": day_data.get("uvi"),
                    "precipitation_prob": day_data.get("pop"),
                    "daily_rain": day_data.get("rain"),  # "(where available)" per docs
                    "daily_snow": day_data.get("snow"),  # "(where available)" per docs
                    "moon_phase": day_data.get("moon_phase"),
                }
            )

            # Solar data
            if day_data.get("sunrise"):
                data["sunrise"] = datetime.fromtimestamp(
                    day_data["sunrise"], tz=timezone.utc
                )
            if day_data.get("sunset"):
                data["sunset"] = datetime.fromtimestamp(
                    day_data["sunset"], tz=timezone.utc
                )

            # Weather description
            weather_list = day_data.get("weather", [])
            if weather_list:
                weather = weather_list[0]
                data.update(
                    {
                        "weather_main": weather.get("main"),
                        "weather_description": weather.get("description"),
                        "weather_icon": weather.get("icon"),
                    }
                )

            # Add fields that don't exist in daily data or are different
            data.update(
                {
                    "rain_1h": None,  # Daily data doesn't have hourly rain
                    "snow_1h": None,  # Daily data doesn't have hourly snow
                    "visibility": None,  # Daily data doesn't have visibility
                }
            )

            daily_data.append(data)

        return daily_data

    def _extract_weather_alerts(self, onecall_response: Dict) -> List[Dict]:
        """
        Extract weather alerts from One Call API 3.0 response.

        Args:
            onecall_response: Raw One Call API response

        Returns:
            List of processed weather alert dictionaries
        """
        alerts_list = onecall_response.get("alerts", [])
        alerts_data = []

        for alert in alerts_list:
            data = {
                "location_lat": self.location["lat"],
                "location_lon": self.location["lon"],
                "sender_name": alert.get("sender_name"),
                "event": alert.get("event"),
                "start_time": (
                    datetime.fromtimestamp(alert["start"], tz=timezone.utc)
                    if alert.get("start")
                    else None
                ),
                "end_time": (
                    datetime.fromtimestamp(alert["end"], tz=timezone.utc)
                    if alert.get("end")
                    else None
                ),
                "description": alert.get("description"),
                "tags": alert.get("tags", []),
            }
            alerts_data.append(data)

        return alerts_data

    def _store_weather_data(
        self, conn: psycopg2.extensions.connection, weather_data: Dict
    ) -> bool:
        """
        Store weather data in the database using the new schema.

        Args:
            conn: Database connection
            weather_data: Processed weather data

        Returns:
            True if successful, False otherwise
        """
        insert_sql = """
        INSERT INTO weather_data (
            timestamp, location_lat, location_lon, location_name, timezone, timezone_offset,
            temperature, feels_like, humidity, pressure, dew_point,
            wind_speed, wind_direction, wind_gust,
            rain_1h, snow_1h, visibility, cloud_coverage, weather_main, weather_description, weather_icon,
            sunrise, sunset, uv_index, data_type, forecast_time,
            temp_min, temp_max, temp_morn, temp_day, temp_eve, temp_night,
            moon_phase, precipitation_prob, daily_rain, daily_snow
        ) VALUES (
            %(timestamp)s, %(location_lat)s, %(location_lon)s, %(location_name)s, %(timezone)s, %(timezone_offset)s,
            %(temperature)s, %(feels_like)s, %(humidity)s, %(pressure)s, %(dew_point)s,
            %(wind_speed)s, %(wind_direction)s, %(wind_gust)s,
            %(rain_1h)s, %(snow_1h)s, %(visibility)s, %(cloud_coverage)s, %(weather_main)s, %(weather_description)s, %(weather_icon)s,
            %(sunrise)s, %(sunset)s, %(uv_index)s, %(data_type)s, %(forecast_time)s,
            %(temp_min)s, %(temp_max)s, %(temp_morn)s, %(temp_day)s, %(temp_eve)s, %(temp_night)s,
            %(moon_phase)s, %(precipitation_prob)s, %(daily_rain)s, %(daily_snow)s
        ) ON CONFLICT (timestamp, location_lat, location_lon, data_type, forecast_time) DO UPDATE SET
            temperature = EXCLUDED.temperature,
            feels_like = EXCLUDED.feels_like,
            humidity = EXCLUDED.humidity,
            pressure = EXCLUDED.pressure,
            dew_point = EXCLUDED.dew_point,
            wind_speed = EXCLUDED.wind_speed,
            wind_direction = EXCLUDED.wind_direction,
            wind_gust = EXCLUDED.wind_gust,
            rain_1h = EXCLUDED.rain_1h,
            snow_1h = EXCLUDED.snow_1h,
            visibility = EXCLUDED.visibility,
            cloud_coverage = EXCLUDED.cloud_coverage,
            weather_main = EXCLUDED.weather_main,
            weather_description = EXCLUDED.weather_description,
            weather_icon = EXCLUDED.weather_icon,
            sunrise = EXCLUDED.sunrise,
            sunset = EXCLUDED.sunset,
            uv_index = EXCLUDED.uv_index,
            temp_min = EXCLUDED.temp_min,
            temp_max = EXCLUDED.temp_max,
            temp_morn = EXCLUDED.temp_morn,
            temp_day = EXCLUDED.temp_day,
            temp_eve = EXCLUDED.temp_eve,
            temp_night = EXCLUDED.temp_night,
            moon_phase = EXCLUDED.moon_phase,
            precipitation_prob = EXCLUDED.precipitation_prob,
            daily_rain = EXCLUDED.daily_rain,
            daily_snow = EXCLUDED.daily_snow,
            updated_at = CURRENT_TIMESTAMP
        """

        try:
            with conn.cursor() as cursor:
                cursor.execute(insert_sql, weather_data)
                conn.commit()
                logger.info(
                    f"Weather data stored for {weather_data['timestamp']} ({weather_data['data_type']})"
                )
                return True
        except psycopg2.Error as e:
            logger.error(f"Failed to store weather data: {e}")
            conn.rollback()
            return False

    def _store_weather_alerts(
        self, conn: psycopg2.extensions.connection, alerts_data: List[Dict]
    ) -> bool:
        """
        Store weather alerts in the database.

        Args:
            conn: Database connection
            alerts_data: List of processed weather alert data

        Returns:
            True if successful, False otherwise
        """
        if not alerts_data:
            return True

        insert_sql = """
        INSERT INTO weather_alerts (
            location_lat, location_lon, sender_name, event, start_time, end_time, description, tags
        ) VALUES (
            %(location_lat)s, %(location_lon)s, %(sender_name)s, %(event)s, %(start_time)s, %(end_time)s, %(description)s, %(tags)s
        ) ON CONFLICT (location_lat, location_lon, event, start_time) DO UPDATE SET
            sender_name = EXCLUDED.sender_name,
            end_time = EXCLUDED.end_time,
            description = EXCLUDED.description,
            tags = EXCLUDED.tags,
            updated_at = CURRENT_TIMESTAMP
        """

        try:
            with conn.cursor() as cursor:
                for alert in alerts_data:
                    cursor.execute(insert_sql, alert)
                conn.commit()
                logger.info(f"Stored {len(alerts_data)} weather alerts")
                return True
        except psycopg2.Error as e:
            logger.error(f"Failed to store weather alerts: {e}")
            conn.rollback()
            return False

    def collect_current_weather(
        self, include_forecasts: bool = True, include_alerts: bool = True
    ) -> bool:
        """
        Collect current weather data using One Call API 3.0.

        Args:
            include_forecasts: Whether to include hourly and daily forecasts
            include_alerts: Whether to include weather alerts

        Returns:
            True if successful, False otherwise
        """
        # Prepare API parameters
        params = {}

        # Exclude parts we don't want if specified
        exclude_parts = []
        if not include_forecasts:
            exclude_parts.extend(["hourly", "daily"])
        if not include_alerts:
            exclude_parts.append("alerts")
        # Always exclude minutely for now as it's not critical for radiation analysis
        exclude_parts.append("minutely")

        if exclude_parts:
            params["exclude"] = ",".join(exclude_parts)

        # Make the API request
        onecall_response = self._make_api_request(params)
        if not onecall_response:
            return False

        conn = self._connect_to_db()
        if not conn:
            return False

        try:
            self._ensure_weather_table_exists(conn)
            success = True

            # Process current weather data
            if "current" in onecall_response:
                current_data = self._extract_current_weather_data(onecall_response)

                # Check if we already have this data
                if not self._check_existing_data(
                    conn, current_data["timestamp"], "current"
                ):
                    if not self._store_weather_data(conn, current_data):
                        success = False
                else:
                    logger.info(
                        f"Current weather data for {current_data['timestamp']} already exists, skipping"
                    )

            # Process hourly forecast data
            if include_forecasts and "hourly" in onecall_response:
                hourly_data_list = self._extract_hourly_weather_data(onecall_response)
                stored_count = 0

                for hourly_data in hourly_data_list:
                    if not self._check_existing_data(
                        conn,
                        hourly_data["timestamp"],
                        "hourly",
                        hourly_data["forecast_time"],
                    ):
                        if self._store_weather_data(conn, hourly_data):
                            stored_count += 1
                        else:
                            success = False

                logger.info(f"Stored {stored_count} hourly forecast data points")

            # Process daily forecast data
            if include_forecasts and "daily" in onecall_response:
                daily_data_list = self._extract_daily_weather_data(onecall_response)
                stored_count = 0

                for daily_data in daily_data_list:
                    if not self._check_existing_data(
                        conn,
                        daily_data["timestamp"],
                        "daily",
                        daily_data["forecast_time"],
                    ):
                        if self._store_weather_data(conn, daily_data):
                            stored_count += 1
                        else:
                            success = False

                logger.info(f"Stored {stored_count} daily forecast data points")

            # Process weather alerts
            if include_alerts and "alerts" in onecall_response:
                alerts_data = self._extract_weather_alerts(onecall_response)
                if alerts_data:
                    if not self._store_weather_alerts(conn, alerts_data):
                        success = False
                else:
                    logger.info("No weather alerts at this time")

            return success

        finally:
            conn.close()

    def collect_historical_weather(self, target_date: datetime) -> bool:
        """
        Collect historical weather data for a specific date using One Call API 3.0 timemachine.

        Args:
            target_date: Date to collect historical data for

        Returns:
            True if successful, False otherwise
        """
        # Use the timemachine endpoint for historical data
        url = "https://api.openweathermap.org/data/3.0/onecall/timemachine"

        params = {
            "lat": self.location["lat"],
            "lon": self.location["lon"],
            "dt": int(target_date.timestamp()),
            "appid": self.api_key,
            "units": "metric",
        }

        try:
            self._wait_for_rate_limit()
            logger.info(f"Making historical weather API request for {target_date}")
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            historical_response = response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Historical weather API request failed: {e}")
            return False
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse historical weather API response: {e}")
            return False

        conn = self._connect_to_db()
        if not conn:
            return False

        try:
            self._ensure_weather_table_exists(conn)

            # Process historical data (it comes in 'data' array)
            data_list = historical_response.get("data", [])
            if not data_list:
                logger.warning(f"No historical data received for {target_date}")
                return False

            historical_data = data_list[
                0
            ]  # Should be only one entry for the requested time

            # Convert historical data to our format
            weather_data = {
                "timestamp": datetime.fromtimestamp(
                    historical_data["dt"], tz=timezone.utc
                ),
                "location_lat": self.location["lat"],
                "location_lon": self.location["lon"],
                "location_name": f"Lat: {self.location['lat']}, Lon: {self.location['lon']}",
                "timezone": historical_response.get("timezone"),
                "timezone_offset": historical_response.get("timezone_offset"),
                "data_type": "historical",
                "forecast_time": None,
                "temperature": historical_data.get("temp"),
                "feels_like": historical_data.get("feels_like"),
                "humidity": historical_data.get("humidity"),
                "pressure": historical_data.get("pressure"),
                "dew_point": historical_data.get("dew_point"),
                "wind_speed": historical_data.get("wind_speed"),
                "wind_direction": historical_data.get("wind_deg"),
                "visibility": historical_data.get("visibility"),
                "cloud_coverage": historical_data.get("clouds"),
                "uv_index": historical_data.get("uvi"),
            }

            # Add solar data if available
            if historical_data.get("sunrise"):
                weather_data["sunrise"] = datetime.fromtimestamp(
                    historical_data["sunrise"], tz=timezone.utc
                )
            if historical_data.get("sunset"):
                weather_data["sunset"] = datetime.fromtimestamp(
                    historical_data["sunset"], tz=timezone.utc
                )

            # Weather description
            weather_list = historical_data.get("weather", [])
            if weather_list:
                weather = weather_list[0]
                weather_data.update(
                    {
                        "weather_main": weather.get("main"),
                        "weather_description": weather.get("description"),
                        "weather_icon": weather.get("icon"),
                    }
                )

            # Add missing fields that may not exist in historical data as None
            weather_data.update(
                {
                    "wind_gust": historical_data.get(
                        "wind_gust"
                    ),  # May not exist in historical
                    "rain_1h": None,  # Historical doesn't have hourly rain structure
                    "snow_1h": None,  # Historical doesn't have hourly snow structure
                    "temp_min": None,  # Historical doesn't have daily aggregates
                    "temp_max": None,
                    "temp_morn": None,
                    "temp_day": None,
                    "temp_eve": None,
                    "temp_night": None,
                    "moon_phase": None,
                    "precipitation_prob": None,
                    "daily_rain": None,
                    "daily_snow": None,
                }
            )

            # Check if we already have this data
            if not self._check_existing_data(
                conn, weather_data["timestamp"], "historical"
            ):
                success = self._store_weather_data(conn, weather_data)
                if success:
                    logger.info(
                        f"Stored historical weather data for {weather_data['timestamp']}"
                    )
                return success
            else:
                logger.info(
                    f"Historical weather data for {weather_data['timestamp']} already exists, skipping"
                )
                return True

        finally:
            conn.close()

    def run_full_collection(
        self,
        include_forecasts: bool = True,
        include_alerts: bool = True,
    ) -> bool:
        """
        Run a complete weather data collection cycle using One Call API 3.0.

        Args:
            include_forecasts: Whether to collect forecast data (hourly and daily)
            include_alerts: Whether to collect weather alerts

        Returns:
            True if all enabled collections were successful
        """
        logger.info("Starting full weather data collection cycle (One Call API 3.0)")

        return self.collect_current_weather(
            include_forecasts=include_forecasts, include_alerts=include_alerts
        )


def main():
    """Main function to run the weather data collector."""
    parser = argparse.ArgumentParser(
        description="Collect weather data for radiation analysis using One Call API 3.0"
    )
    parser.add_argument(
        "--lat", type=float, help="Latitude for weather data collection"
    )
    parser.add_argument(
        "--lon", type=float, help="Longitude for weather data collection"
    )
    parser.add_argument(
        "--current-only",
        action="store_true",
        help="Collect only current weather data (no forecasts)",
    )
    parser.add_argument(
        "--no-alerts", action="store_true", help="Skip weather alerts collection"
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run continuously with periodic collections",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=3600,
        help="Interval in seconds for continuous mode (default: 3600)",
    )
    parser.add_argument(
        "--historical-date",
        type=str,
        help="Collect historical data for specific date (YYYY-MM-DD format)",
    )
    parser.add_argument(
        "--historical-range",
        type=str,
        nargs=2,
        metavar=("START_DATE", "END_DATE"),
        help="Collect historical data for date range (YYYY-MM-DD YYYY-MM-DD format)",
    )

    args = parser.parse_args()

    # Get API key from environment
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        logger.error("OPENWEATHER_API_KEY environment variable not set")
        logger.error("Please set your One Call API 3.0 key in the .env file")
        sys.exit(1)

    # Set location if provided
    location = None
    if args.lat is not None and args.lon is not None:
        location = {"lat": args.lat, "lon": args.lon}
        logger.info(f"Using location: {args.lat}, {args.lon}")
    else:
        logger.info(
            "Using default location (Memphis, TN area). Use --lat and --lon to specify location."
        )

    # Initialize collector
    collector = WeatherDataCollector(api_key, location)

    try:
        # Handle historical range collection
        if args.historical_range:
            try:
                start_date = datetime.strptime(args.historical_range[0], "%Y-%m-%d")
                end_date = datetime.strptime(args.historical_range[1], "%Y-%m-%d")
                start_date = start_date.replace(tzinfo=timezone.utc)
                end_date = end_date.replace(tzinfo=timezone.utc)

                if start_date > end_date:
                    logger.error("Start date must be before end date")
                    sys.exit(1)

                logger.info(
                    f"Collecting historical weather data from {start_date.date()} to {end_date.date()}"
                )

                current_date = start_date
                success_count = 0
                total_days = (end_date - start_date).days + 1

                while current_date <= end_date:
                    logger.info(
                        f"Collecting data for {current_date.date()} ({success_count + 1}/{total_days})"
                    )
                    success = collector.collect_historical_weather(current_date)
                    if success:
                        success_count += 1
                    else:
                        logger.warning(
                            f"Failed to collect data for {current_date.date()}"
                        )

                    current_date += timedelta(days=1)

                    # Add a small delay between requests to be respectful to the API
                    if current_date <= end_date:
                        time.sleep(1)

                logger.info(
                    f"Historical weather data collection completed: {success_count}/{total_days} days successful"
                )
                sys.exit(0 if success_count > 0 else 1)

            except ValueError:
                logger.error(
                    "Invalid date format. Please use YYYY-MM-DD format for both dates."
                )
                sys.exit(1)

        # Handle historical data collection
        elif args.historical_date:
            try:
                target_date = datetime.strptime(args.historical_date, "%Y-%m-%d")
                target_date = target_date.replace(tzinfo=timezone.utc)
                logger.info(
                    f"Collecting historical weather data for {target_date.date()}"
                )
                success = collector.collect_historical_weather(target_date)
                if success:
                    logger.info(
                        "Historical weather data collection completed successfully"
                    )
                    sys.exit(0)
                else:
                    logger.error("Historical weather data collection failed")
                    sys.exit(1)
            except ValueError:
                logger.error("Invalid date format. Please use YYYY-MM-DD format.")
                sys.exit(1)

        # Handle continuous collection
        if args.continuous:
            logger.info(
                f"Starting continuous collection with {args.interval} second intervals"
            )
            logger.info(
                "Note: One Call API 3.0 is recommended to be called every 10 minutes for optimal data freshness"
            )

            while True:
                success = collector.run_full_collection(
                    include_forecasts=not args.current_only,
                    include_alerts=not args.no_alerts,
                )

                if not success:
                    logger.error("Collection cycle failed, but continuing...")

                logger.info(f"Sleeping for {args.interval} seconds...")
                time.sleep(args.interval)
        else:
            # Single collection run
            success = collector.run_full_collection(
                include_forecasts=not args.current_only,
                include_alerts=not args.no_alerts,
            )

            if success:
                logger.info("Weather data collection completed successfully")
                logger.info(
                    "Data stored in PostgreSQL database for correlation with radiation measurements"
                )
                sys.exit(0)
            else:
                logger.error("Weather data collection failed")
                sys.exit(1)

    except KeyboardInterrupt:
        logger.info("Collection interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
