#!/bin/bash

# GMC-800 Data Analysis Stack Startup Script
# This script helps you get started with the radiation data analysis environment

echo "🚀 Starting GMC-800 Data Analysis Stack..."
echo ""

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Create data directories if they don't exist
echo "📁 Creating data directories..."
mkdir -p data/{postgres,metabase,grafana,influxdb,redis,superset,nodered,prometheus,pgadmin,minio}
mkdir -p config/{nginx,grafana,prometheus,pgadmin,influxdb,superset}
mkdir -p ssl
mkdir -p logs

# Start the services
echo "🐳 Starting Docker containers..."
docker compose up -d

echo ""
echo "⏳ Waiting for services to start up..."
echo "   This may take a few minutes on first run..."

# Wait for PostgreSQL to be ready
echo "   Waiting for PostgreSQL..."
sleep 30

# Check if PostgreSQL is ready
until docker compose exec -T postgres pg_isready -U gmc_user -d gmc_radiation >/dev/null 2>&1; do
    echo "   PostgreSQL is still starting..."
    sleep 10
done

echo "✅ PostgreSQL is ready!"

# Wait a bit more for other services
sleep 30

echo ""
echo "🎉 GMC-800 Data Analysis Stack is ready!"
echo ""
echo "📊 Access your services:"
echo "   🔍 Metabase (BI):           http://localhost:3000"
echo "   📈 Grafana (Dashboards):   http://localhost:3001"
echo "   🔬 Jupyter Lab:            http://localhost:8888"
echo "   📋 Apache Superset:        http://localhost:8088"
echo "   🔄 Node-RED:               http://localhost:1880"
echo "   📊 Prometheus:             http://localhost:9090"
echo "   🐘 pgAdmin:                http://localhost:5050"
echo "   🗄️  MinIO (Storage):        http://localhost:9001"
echo "   ⚡ InfluxDB:                http://localhost:8086"
echo ""
echo "🔑 Default Credentials:"
echo "   Database: gmc_user / gmc_secure_password_2025"
echo "   Grafana: admin / admin_gmc_2025"
echo "   pgAdmin: admin@gmc.local / pgadmin_gmc_2025"
echo "   Jupyter: Token = gmc_jupyter_token_2025"
echo "   Superset: admin / admin_superset_2025"
echo "   MinIO: gmc_minio_admin / gmc_minio_password_2025"
echo ""
echo "📝 Next steps:"
echo "   1. Load your GMC data: python scripts/clean_data.py 20250930_16_31_43.csv --postgresql"
echo "   2. Import the SQL file: docker compose exec postgres psql -U gmc_user -d gmc_radiation -f /data/csv/20250930_16_31_43_cleaned_upsert.sql"
echo "   3. Open Metabase and connect to PostgreSQL database"
echo "   4. Create dashboards in Grafana"
echo "   5. Start analyzing in Jupyter Lab"
echo ""
echo "🛑 To stop all services: docker compose down"
echo "🗑️  To reset everything: docker compose down -v"