#!/usr/bin/env python3
"""Comprehensive verification of weather data collection."""

import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def verify_all_weather_data():
    """Verify all types of weather data in the database."""
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            database=os.getenv("POSTGRES_DB", "gmc_radiation"),
            user=os.getenv("POSTGRES_USER", "gmc_user"),
            password=os.getenv("POSTGRES_PASSWORD", "gmc_secure_password_2025"),
        )

        cur = conn.cursor()

        # Check all data types
        print("=== WEATHER DATA VERIFICATION ===\n")

        cur.execute(
            "SELECT data_type, COUNT(*) FROM weather_data GROUP BY data_type ORDER BY data_type"
        )
        print("📊 Data type summary:")
        for row in cur.fetchall():
            print(f"   {row[0]}: {row[1]} records")

        # Check current weather
        cur.execute(
            """
            SELECT timestamp, temperature, humidity, pressure, wind_speed, wind_gust, 
                   weather_description, visibility, uv_index 
            FROM weather_data 
            WHERE data_type = 'current' 
            ORDER BY timestamp DESC 
            LIMIT 3
        """
        )
        print("\n🌤️  Latest current weather:")
        for row in cur.fetchall():
            wind_info = f", wind_gust: {row[5]} m/s" if row[5] else ""
            vis_info = f", visibility: {row[7]}m" if row[7] else ""
            uv_info = f", UV: {row[8]}" if row[8] else ""
            print(
                f"   {row[0]}: {row[1]}°C, {row[2]}% humidity, {row[3]} hPa, wind: {row[4]} m/s{wind_info}, {row[6]}{vis_info}{uv_info}"
            )

        # Check historical weather
        cur.execute(
            """
            SELECT timestamp, temperature, humidity, pressure, wind_speed, wind_gust,
                   weather_description, visibility
            FROM weather_data 
            WHERE data_type = 'historical' 
            ORDER BY timestamp DESC 
            LIMIT 3
        """
        )
        print("\n📅 Historical weather data:")
        for row in cur.fetchall():
            wind_info = f", wind_gust: {row[5]} m/s" if row[5] else ""
            vis_info = f", visibility: {row[7]}m" if row[7] else ""
            print(
                f"   {row[0]}: {row[1]}°C, {row[2]}% humidity, {row[3]} hPa, wind: {row[4]} m/s{wind_info}, {row[6]}{vis_info}"
            )

        # Check forecast ranges
        cur.execute(
            """
            SELECT data_type, COUNT(*), MIN(forecast_time), MAX(forecast_time)
            FROM weather_data 
            WHERE data_type IN ('hourly', 'daily')
            GROUP BY data_type
        """
        )
        print("\n🔮 Forecast data ranges:")
        for row in cur.fetchall():
            print(f"   {row[0]}: {row[1]} records, from {row[2]} to {row[3]}")

        # Check for any missing critical fields
        cur.execute(
            """
            SELECT data_type,
                   COUNT(CASE WHEN temperature IS NULL THEN 1 END) as missing_temp,
                   COUNT(CASE WHEN humidity IS NULL THEN 1 END) as missing_humidity,
                   COUNT(CASE WHEN pressure IS NULL THEN 1 END) as missing_pressure,
                   COUNT(CASE WHEN wind_speed IS NULL THEN 1 END) as missing_wind
            FROM weather_data
            GROUP BY data_type
        """
        )
        print("\n🔍 Missing critical fields check:")
        for row in cur.fetchall():
            if row[1] > 0 or row[2] > 0 or row[3] > 0 or row[4] > 0:
                print(
                    f"   ⚠️  {row[0]}: temp:{row[1]}, humidity:{row[2]}, pressure:{row[3]}, wind:{row[4]} missing"
                )
            else:
                print(f"   ✅ {row[0]}: All critical fields present")

        # Check optional fields presence
        cur.execute(
            """
            SELECT data_type,
                   COUNT(CASE WHEN wind_gust IS NOT NULL THEN 1 END) as has_wind_gust,
                   COUNT(CASE WHEN visibility IS NOT NULL THEN 1 END) as has_visibility,
                   COUNT(CASE WHEN uv_index IS NOT NULL THEN 1 END) as has_uv_index,
                   COUNT(*) as total
            FROM weather_data
            GROUP BY data_type
        """
        )
        print("\n📋 Optional fields presence:")
        for row in cur.fetchall():
            print(
                f"   {row[0]}: wind_gust:{row[1]}/{row[4]}, visibility:{row[2]}/{row[4]}, uv_index:{row[3]}/{row[4]}"
            )

        conn.close()
        print("\n✅ Weather data verification completed successfully!")

    except Exception as e:
        print(f"❌ Error during verification: {e}")


if __name__ == "__main__":
    verify_all_weather_data()
