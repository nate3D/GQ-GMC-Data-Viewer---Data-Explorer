# GMC-800 Data Analysis Stack - Docker Setup

This Docker Compose setup provides a complete data analysis environment for processing and visualizing radiation data from your GQ GMC-800 detector.

## 🏗️ Architecture

The stack includes 12 integrated services for comprehensive radiation data analysis:

### Core Database & Analytics

- **PostgreSQL 16**: Primary database with radiation data schema
- **Metabase**: Business intelligence and visualization platform
- **Grafana**: Real-time dashboards and monitoring
- **Jupyter Lab**: Data science notebooks and analysis

### Advanced Analytics & Storage

- **Apache Superset**: Alternative BI platform with advanced features
- **InfluxDB 2.7**: Time-series database for high-frequency data
- **MinIO**: S3-compatible object storage for backups and large datasets
- **Redis**: Caching and session storage

### Automation & Monitoring

- **Node-RED**: Visual programming for data automation and IoT integration
- **Prometheus**: Metrics collection and monitoring
- **pgAdmin**: PostgreSQL database administration
- **Nginx**: Reverse proxy for unified access

## 🚀 Quick Start

### Prerequisites

- Docker Desktop installed and running
- At least 8GB RAM available for containers
- 10GB free disk space

### Option 1: Windows

```cmd
start-stack.bat
```

### Option 2: Linux/Mac

```bash
chmod +x start-stack.sh
./start-stack.sh
```

### Option 3: Manual

```bash
docker compose up -d
```

## 📊 Service Access

| Service | URL | Purpose |
|---------|-----|---------|
| **Metabase** | <http://localhost:3000> | Primary BI and visualization |
| **Grafana** | <http://localhost:3001> | Real-time dashboards |
| **Jupyter Lab** | <http://localhost:8888> | Data science analysis |
| **Apache Superset** | <http://localhost:8088> | Advanced BI platform |
| **Node-RED** | <http://localhost:1880> | Automation and workflows |
| **Prometheus** | <http://localhost:9090> | Metrics and monitoring |
| **pgAdmin** | <http://localhost:5050> | Database management |
| **MinIO Console** | <http://localhost:9001> | Object storage |
| **InfluxDB** | <http://localhost:8086> | Time-series database |

## 🔑 Default Credentials

| Service | Username | Password |
|---------|----------|----------|
| **PostgreSQL** | `gmc_user` | `gmc_secure_password_2025` |
| **Grafana** | `admin` | `admin_gmc_2025` |
| **pgAdmin** | `admin@gmc.local` | `pgadmin_gmc_2025` |
| **Jupyter** | Token: | `gmc_jupyter_token_2025` |
| **Superset** | `admin` | `admin_superset_2025` |
| **MinIO** | `gmc_minio_admin` | `gmc_minio_password_2025` |
| **InfluxDB** | `gmc_admin` | `gmc_influx_password_2025` |

## 💾 Data Persistence

All data is persisted in the `./data/` directory:

```text
data/
├── postgres/          # PostgreSQL database files
├── metabase/          # Metabase application data
├── grafana/           # Grafana dashboards and settings
├── influxdb/          # InfluxDB time-series data
├── redis/             # Redis cache data
├── jupyter/           # Jupyter notebooks and data
├── superset/          # Superset dashboards
├── nodered/           # Node-RED flows
├── prometheus/        # Prometheus metrics
├── pgadmin/           # pgAdmin settings
└── minio/             # MinIO object storage
```

## 🔄 Loading Your GMC Data

### Step 1: Process Your CSV Data

```bash
python scripts/clean_data.py 20250930_16_31_43.csv --postgresql
```

### Step 2: Import into PostgreSQL

```bash
# Copy the SQL file to the container and execute
docker cp output/20250930_16_31_43_cleaned_upsert.sql gmc-postgres:/tmp/
docker compose exec postgres psql -U gmc_user -d gmc_radiation -f /tmp/20250930_16_31_43_cleaned_upsert.sql
```

### Step 3: Verify Data Import

```bash
docker compose exec postgres psql -U gmc_user -d gmc_radiation -c "SELECT COUNT(*) FROM gmc_radiation_data;"
```

## 📈 Setting Up Dashboards

### Metabase Setup

1. Open <http://localhost:3000>
2. Complete the initial setup wizard
3. Add PostgreSQL data source:
   - Host: `postgres`
   - Port: `5432`
   - Database: `gmc_radiation`
   - Username: `gmc_user`
   - Password: `gmc_secure_password_2025`

### Grafana Setup

1. Open <http://localhost:3001>
2. Login with admin/admin_gmc_2025
3. PostgreSQL data source is pre-configured
4. Create dashboards using the radiation data

### Jupyter Lab Analysis

1. Open <http://localhost:8888>
2. Use token: `gmc_jupyter_token_2025`
3. Open the `GMC_Data_Analysis.ipynb` notebook
4. Run the cells to analyze your data

## 🔧 Configuration

### Environment Variables

Key environment variables can be modified in `docker-compose.yml`:

- Database credentials
- Service passwords
- Memory allocations
- Port mappings

### Custom Configurations

- **Nginx**: `config/nginx/nginx.conf`
- **Grafana**: `config/grafana/provisioning/`
- **Prometheus**: `config/prometheus/prometheus.yml`
- **pgAdmin**: `config/pgadmin/servers.json`

## 🔍 Advanced Features

### Database Schema

The PostgreSQL database includes:

- Pre-created tables for radiation data
- Indexes for efficient querying
- Views for common analytics
- Functions for channel activity calculations
- Triggers for real-time alerts

### Real-time Monitoring

- Prometheus collects metrics from all services
- Grafana provides real-time dashboards
- PostgreSQL notifications for high radiation alerts

### Data Pipeline

- CSV files automatically mounted for processing
- Node-RED for automation workflows
- InfluxDB for high-frequency time-series data
- MinIO for backup and archival storage

## 🛠️ Maintenance Commands

### View Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f postgres
docker compose logs -f metabase
```

### Restart Services

```bash
# All services
docker compose restart

# Specific service
docker compose restart postgres
```

### Stop Everything

```bash
docker compose down
```

### Reset Everything (⚠️ Deletes all data)

```bash
docker compose down -v
rm -rf data/
```

### Backup Database

```bash
docker compose exec postgres pg_dump -U gmc_user gmc_radiation > backup_$(date +%Y%m%d_%H%M%S).sql
```

### Restore Database

```bash
docker compose exec -T postgres psql -U gmc_user -d gmc_radiation < backup_file.sql
```

## 📊 Sample Queries

### PostgreSQL Queries

```sql
-- Basic radiation statistics
SELECT 
    COUNT(*) as total_measurements,
    AVG(usv_h) as avg_radiation,
    MAX(usv_h) as max_radiation,
    AVG(cpm) as avg_cpm
FROM gmc_radiation_data;

-- Hourly averages
SELECT 
    DATE_TRUNC('hour', timestamp) as hour,
    AVG(usv_h) as avg_usv_h,
    AVG(cpm) as avg_cpm
FROM gmc_radiation_data 
GROUP BY DATE_TRUNC('hour', timestamp)
ORDER BY hour;

-- High radiation events
SELECT * FROM gmc_radiation_data 
WHERE usv_h > 0.2 
ORDER BY timestamp DESC;
```

## 🐛 Troubleshooting

### Common Issues

**PostgreSQL connection refused:**

```bash
# Check if container is running
docker compose ps postgres

# Check logs
docker compose logs postgres
```

**Metabase won't start:**

```bash
# Usually needs more time on first run
docker compose logs metabase

# Restart if needed
docker compose restart metabase
```

**Out of memory errors:**

```bash
# Increase Docker memory allocation in Docker Desktop settings
# Recommended: 8GB+ for full stack
```

**Port conflicts:**

```bash
# Check what's using the ports
netstat -an | grep :3000
lsof -i :3000

# Modify ports in docker-compose.yml if needed
```

### Performance Optimization

**For large datasets:**

- Increase PostgreSQL shared_buffers
- Add more RAM to containers
- Use InfluxDB for high-frequency data
- Enable PostgreSQL query optimization

**For limited resources:**

- Comment out unused services in docker-compose.yml
- Reduce memory allocations
- Use only essential services (PostgreSQL + Metabase)

## 🚨 Security Notes

**For production use:**

- Change all default passwords
- Use environment files for secrets
- Enable SSL/TLS certificates
- Restrict network access
- Regular security updates

**Default setup is for development only** - all passwords and tokens are publicly visible in this configuration.

## 📚 Additional Resources

- [Metabase Documentation](https://www.metabase.com/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Jupyter Lab Documentation](https://jupyterlab.readthedocs.io/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)

## 🤝 Support

For issues with:

- **GMC data processing**: Check `scripts/clean_data.py` documentation
- **Docker setup**: Review this document and check logs
- **Database queries**: Use pgAdmin or Jupyter notebooks
- **Visualizations**: Metabase and Grafana have extensive documentation
