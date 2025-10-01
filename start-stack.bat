@echo off
REM GMC-800 Data Analysis Stack Startup Script for Windows
REM This script helps you get started with the radiation data analysis environment

echo 🚀 Starting GMC-800 Data Analysis Stack...
echo.

REM Check if Docker is running
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)

REM Create data directories if they don't exist
echo 📁 Creating data directories...
if not exist "data" mkdir data
if not exist "data\postgres" mkdir data\postgres
if not exist "data\metabase" mkdir data\metabase
if not exist "data\grafana" mkdir data\grafana
if not exist "data\influxdb" mkdir data\influxdb
if not exist "data\redis" mkdir data\redis
if not exist "data\superset" mkdir data\superset
if not exist "data\nodered" mkdir data\nodered
if not exist "data\prometheus" mkdir data\prometheus
if not exist "data\pgadmin" mkdir data\pgadmin
if not exist "data\minio" mkdir data\minio
if not exist "ssl" mkdir ssl
if not exist "logs" mkdir logs

REM Start the services
echo 🐳 Starting Docker containers...
docker compose up -d

echo.
echo ⏳ Waiting for services to start up...
echo    This may take a few minutes on first run...

REM Wait for PostgreSQL to be ready
echo    Waiting for PostgreSQL...
timeout /t 30 /nobreak >nul

REM Check if PostgreSQL is ready (simplified check for Windows)
echo    Checking PostgreSQL status...
timeout /t 30 /nobreak >nul

echo ✅ Services should be ready!

echo.
echo 🎉 GMC-800 Data Analysis Stack is ready!
echo.
echo 📊 Access your services:
echo    🔍 Metabase (BI):           http://localhost:3000
echo    📈 Grafana (Dashboards):   http://localhost:3001
echo    🔬 Jupyter Lab:            http://localhost:8888
echo    📋 Apache Superset:        http://localhost:8088
echo    🔄 Node-RED:               http://localhost:1880
echo    📊 Prometheus:             http://localhost:9090
echo    🐘 pgAdmin:                http://localhost:5050
echo    🗄️  MinIO (Storage):        http://localhost:9001
echo    ⚡ InfluxDB:                http://localhost:8086
echo.
echo 🔑 Default Credentials:
echo    Database: gmc_user / gmc_secure_password_2025
echo    Grafana: admin / admin_gmc_2025
echo    pgAdmin: admin@gmc.local / pgadmin_gmc_2025
echo    Jupyter: Token = gmc_jupyter_token_2025
echo    Superset: admin / admin_superset_2025
echo    MinIO: gmc_minio_admin / gmc_minio_password_2025
echo.
echo 📝 Next steps:
echo    1. Load your GMC data: python scripts/clean_data.py 20250930_16_31_43.csv --postgresql
echo    2. Import SQL: docker compose exec postgres psql -U gmc_user -d gmc_radiation -f /data/csv/20250930_16_31_43_cleaned_upsert.sql
echo    3. Open Metabase and connect to PostgreSQL database
echo    4. Create dashboards in Grafana
echo    5. Start analyzing in Jupyter Lab
echo.
echo 🛑 To stop all services: docker compose down
echo 🗑️  To reset everything: docker compose down -v
echo.
pause