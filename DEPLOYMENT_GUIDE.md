# DealSense AI - Deployment Guide

This comprehensive guide covers all aspects of deploying DealSense AI in various environments, from development to enterprise production deployments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Setup](#environment-setup)
3. [Development Deployment](#development-deployment)
4. [Staging Deployment](#staging-deployment)
5. [Production Deployment](#production-deployment)
6. [Docker Deployment](#docker-deployment)
7. [Cloud Deployment](#cloud-deployment)
8. [Security Configuration](#security-configuration)
9. [Monitoring & Logging](#monitoring--logging)
10. [Backup & Recovery](#backup--recovery)
11. [Troubleshooting](#troubleshooting)

## Prerequisites

### System Requirements

#### Minimum Requirements
- **CPU**: 2 cores, 2.4 GHz
- **RAM**: 4 GB
- **Storage**: 20 GB available space
- **Network**: Stable internet connection

#### Recommended Requirements
- **CPU**: 4+ cores, 3.0+ GHz
- **RAM**: 8+ GB
- **Storage**: 50+ GB SSD
- **Network**: High-speed internet with low latency

### Software Dependencies

#### Required Software
- **Python 3.11+** with pip
- **Node.js 18+** with npm/pnpm
- **Git** for version control
- **PostgreSQL 14+** (production) or SQLite (development)

#### Optional Software
- **Docker 20+** and Docker Compose
- **Nginx** for reverse proxy
- **Redis** for caching
- **Certbot** for SSL certificates

### Network Requirements

#### Ports
- **5000**: Backend API server
- **5173**: Frontend development server
- **3000**: Frontend production server
- **5432**: PostgreSQL database
- **6379**: Redis cache (optional)
- **80/443**: HTTP/HTTPS web traffic

#### Firewall Configuration
```bash
# Allow required ports
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw allow 5000  # API (internal)
sudo ufw enable
```

## Environment Setup

### 1. System Preparation

#### Ubuntu/Debian
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3.11 python3.11-venv python3-pip nodejs npm git postgresql postgresql-contrib nginx

# Install Docker (optional)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

#### CentOS/RHEL
```bash
# Update system packages
sudo yum update -y

# Install EPEL repository
sudo yum install -y epel-release

# Install required packages
sudo yum install -y python311 python3-pip nodejs npm git postgresql-server postgresql-contrib nginx

# Initialize PostgreSQL
sudo postgresql-setup initdb
sudo systemctl enable postgresql
sudo systemctl start postgresql
```

### 2. User Setup

```bash
# Create application user
sudo useradd -m -s /bin/bash dealsense
sudo usermod -aG sudo dealsense

# Switch to application user
sudo su - dealsense

# Create application directory
mkdir -p ~/apps/dealsense
cd ~/apps/dealsense
```

### 3. Database Setup

#### PostgreSQL Configuration

```bash
# Switch to postgres user
sudo -u postgres psql

-- Create database and user
CREATE DATABASE dealsense;
CREATE USER dealsense_user WITH PASSWORD 'secure_password_here';
GRANT ALL PRIVILEGES ON DATABASE dealsense TO dealsense_user;
ALTER USER dealsense_user CREATEDB;
\q
```

#### Database Security
```bash
# Edit PostgreSQL configuration
sudo nano /etc/postgresql/14/main/postgresql.conf

# Update settings:
listen_addresses = 'localhost'
port = 5432
max_connections = 100

# Edit access control
sudo nano /etc/postgresql/14/main/pg_hba.conf

# Add line for application access:
local   dealsense   dealsense_user   md5

# Restart PostgreSQL
sudo systemctl restart postgresql
```

## Development Deployment

### 1. Code Deployment

```bash
# Clone repository
git clone https://github.com/joyamegashie/DealSenseAI.git
cd DealSenseAI

# Set up backend
cd backend/dealsense_api
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set up frontend
cd ../../frontend/dealsense-dashboard
npm install
```

### 2. Environment Configuration

#### Backend Environment (.env)
```bash
# Create backend environment file
cd backend/dealsense_api
cat > .env << EOF
# Application Configuration
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")

# Database Configuration
DATABASE_URL=sqlite:///dealsense_dev.db

# Security Configuration
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
CSRF_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# API Configuration
API_RATE_LIMIT=1000
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# Logging
LOG_LEVEL=DEBUG
AUDIT_LOG_FILE=logs/audit.log
EOF
```

#### Frontend Environment (.env)
```bash
# Create frontend environment file
cd frontend/dealsense-dashboard
cat > .env << EOF
VITE_API_BASE_URL=http://localhost:5000/api
VITE_APP_NAME=DealSense AI (Dev)
VITE_ENABLE_ANALYTICS=false
VITE_DEBUG=true
EOF
```

### 3. Database Initialization

```bash
# Initialize database
cd backend/dealsense_api
source venv/bin/activate
python src/main.py --init-db

# Create admin user (optional)
python src/main.py --create-admin
```

### 4. Start Development Servers

```bash
# Terminal 1: Backend
cd backend/dealsense_api
source venv/bin/activate
python src/main.py

# Terminal 2: Frontend
cd frontend/dealsense-dashboard
npm run dev
```

## Staging Deployment

### 1. Environment Setup

```bash
# Create staging environment
cd ~/apps/dealsense
git clone https://github.com/joyamegashie/DealSenseAI.git staging
cd staging
```

### 2. Database Configuration

```bash
# Create staging database
sudo -u postgres createdb dealsense_staging
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE dealsense_staging TO dealsense_user;"
```

### 3. Environment Configuration

#### Backend Staging Environment
```bash
cd backend/dealsense_api
cat > .env << EOF
# Application Configuration
FLASK_ENV=staging
FLASK_DEBUG=False
SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")

# Database Configuration
DATABASE_URL=postgresql://dealsense_user:secure_password_here@localhost:5432/dealsense_staging

# Security Configuration
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
CSRF_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# API Configuration
API_RATE_LIMIT=500
CORS_ORIGINS=https://staging.dealsense.ai

# Logging
LOG_LEVEL=INFO
AUDIT_LOG_FILE=/var/log/dealsense/audit.log
EOF
```

### 4. Service Configuration

#### Systemd Service for Backend
```bash
sudo tee /etc/systemd/system/dealsense-api-staging.service << EOF
[Unit]
Description=DealSense AI API (Staging)
After=network.target postgresql.service

[Service]
Type=simple
User=dealsense
WorkingDirectory=/home/dealsense/apps/dealsense/staging/backend/dealsense_api
Environment=PATH=/home/dealsense/apps/dealsense/staging/backend/dealsense_api/venv/bin
ExecStart=/home/dealsense/apps/dealsense/staging/backend/dealsense_api/venv/bin/gunicorn --bind 127.0.0.1:5001 --workers 2 src.main:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl enable dealsense-api-staging
sudo systemctl start dealsense-api-staging
```

#### Nginx Configuration
```bash
sudo tee /etc/nginx/sites-available/dealsense-staging << EOF
server {
    listen 80;
    server_name staging.dealsense.ai;
    
    # Redirect HTTP to HTTPS
    return 301 https://\$server_name\$request_uri;
}

server {
    listen 443 ssl http2;
    server_name staging.dealsense.ai;
    
    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/staging.dealsense.ai/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/staging.dealsense.ai/privkey.pem;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    
    # Frontend static files
    location / {
        root /home/dealsense/apps/dealsense/staging/frontend/dealsense-dashboard/dist;
        try_files \$uri \$uri/ /index.html;
        
        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
    
    # API proxy
    location /api/ {
        proxy_pass http://127.0.0.1:5001/api/;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # Timeouts
        proxy_connect_timeout 30s;
        proxy_send_timeout 30s;
        proxy_read_timeout 30s;
    }
}
EOF

# Enable site
sudo ln -s /etc/nginx/sites-available/dealsense-staging /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Production Deployment

### 1. Infrastructure Setup

#### Server Specifications
- **CPU**: 8+ cores
- **RAM**: 16+ GB
- **Storage**: 100+ GB SSD
- **Network**: High-speed connection with redundancy

#### Load Balancer Configuration (Optional)
```bash
# Install HAProxy
sudo apt install -y haproxy

# Configure load balancer
sudo tee /etc/haproxy/haproxy.cfg << EOF
global
    daemon
    maxconn 4096

defaults
    mode http
    timeout connect 5000ms
    timeout client 50000ms
    timeout server 50000ms

frontend dealsense_frontend
    bind *:80
    bind *:443 ssl crt /etc/ssl/certs/dealsense.pem
    redirect scheme https if !{ ssl_fc }
    default_backend dealsense_backend

backend dealsense_backend
    balance roundrobin
    server web1 127.0.0.1:5000 check
    server web2 127.0.0.1:5001 check
EOF
```

### 2. Database Configuration

#### PostgreSQL High Availability
```bash
# Configure PostgreSQL for production
sudo nano /etc/postgresql/14/main/postgresql.conf

# Production settings:
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
```

#### Database Backup Configuration
```bash
# Create backup script
sudo tee /usr/local/bin/backup-dealsense.sh << EOF
#!/bin/bash
BACKUP_DIR="/var/backups/dealsense"
DATE=\$(date +%Y%m%d_%H%M%S)
DB_NAME="dealsense"

# Create backup directory
mkdir -p \$BACKUP_DIR

# Create database backup
pg_dump -U dealsense_user -h localhost \$DB_NAME | gzip > \$BACKUP_DIR/dealsense_\$DATE.sql.gz

# Keep only last 30 days of backups
find \$BACKUP_DIR -name "dealsense_*.sql.gz" -mtime +30 -delete

echo "Backup completed: dealsense_\$DATE.sql.gz"
EOF

# Make executable and schedule
sudo chmod +x /usr/local/bin/backup-dealsense.sh
sudo crontab -e
# Add line: 0 2 * * * /usr/local/bin/backup-dealsense.sh
```

### 3. Application Deployment

#### Production Environment Configuration
```bash
cd backend/dealsense_api
cat > .env << EOF
# Application Configuration
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")

# Database Configuration
DATABASE_URL=postgresql://dealsense_user:$(openssl rand -base64 32)@localhost:5432/dealsense

# Security Configuration
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
CSRF_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
ENCRYPTION_KEY=$(python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

# API Configuration
API_RATE_LIMIT=100
CORS_ORIGINS=https://dealsense.ai,https://www.dealsense.ai

# External Services
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1

# Logging
LOG_LEVEL=WARNING
AUDIT_LOG_FILE=/var/log/dealsense/audit.log
ERROR_LOG_FILE=/var/log/dealsense/error.log

# Monitoring
SENTRY_DSN=your_sentry_dsn_here
ENABLE_METRICS=true
EOF
```

#### Production Service Configuration
```bash
sudo tee /etc/systemd/system/dealsense-api.service << EOF
[Unit]
Description=DealSense AI API
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=dealsense
Group=dealsense
WorkingDirectory=/home/dealsense/apps/dealsense/backend/dealsense_api
Environment=PATH=/home/dealsense/apps/dealsense/backend/dealsense_api/venv/bin
ExecStart=/home/dealsense/apps/dealsense/backend/dealsense_api/venv/bin/gunicorn --bind 127.0.0.1:5000 --workers 4 --worker-class gevent --worker-connections 1000 --max-requests 1000 --max-requests-jitter 100 --timeout 30 --keep-alive 5 src.main:app
ExecReload=/bin/kill -s HUP \$MAINPID
Restart=always
RestartSec=3
KillMode=mixed
TimeoutStopSec=5

# Security
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/var/log/dealsense /tmp

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl enable dealsense-api
sudo systemctl start dealsense-api
```

### 4. Frontend Build and Deployment

```bash
# Build frontend for production
cd frontend/dealsense-dashboard

# Create production environment
cat > .env.production << EOF
VITE_API_BASE_URL=https://api.dealsense.ai
VITE_APP_NAME=DealSense AI
VITE_ENABLE_ANALYTICS=true
VITE_SENTRY_DSN=your_frontend_sentry_dsn
EOF

# Build application
npm run build

# Deploy to web server
sudo mkdir -p /var/www/dealsense
sudo cp -r dist/* /var/www/dealsense/
sudo chown -R www-data:www-data /var/www/dealsense
```

### 5. SSL Certificate Setup

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Obtain SSL certificate
sudo certbot --nginx -d dealsense.ai -d www.dealsense.ai -d api.dealsense.ai

# Set up automatic renewal
sudo crontab -e
# Add line: 0 12 * * * /usr/bin/certbot renew --quiet
```

## Docker Deployment

### 1. Docker Compose Configuration

```yaml
# docker-compose.yml
version: '3.8'

services:
  database:
    image: postgres:14
    environment:
      POSTGRES_DB: dealsense
      POSTGRES_USER: dealsense_user
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    ports:
      - "5432:5432"
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    restart: unless-stopped

  api:
    build:
      context: ./backend/dealsense_api
      dockerfile: Dockerfile
    environment:
      - DATABASE_URL=postgresql://dealsense_user:secure_password@database:5432/dealsense
      - REDIS_URL=redis://redis:6379/0
    ports:
      - "5000:5000"
    depends_on:
      - database
      - redis
    volumes:
      - ./logs:/app/logs
    restart: unless-stopped

  frontend:
    build:
      context: ./frontend/dealsense-dashboard
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    environment:
      - VITE_API_BASE_URL=http://api:5000/api
    depends_on:
      - api
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - api
      - frontend
    restart: unless-stopped

volumes:
  postgres_data:
```

### 2. Docker Build Files

#### Backend Dockerfile
```dockerfile
# backend/dealsense_api/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create logs directory
RUN mkdir -p logs

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Start application
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "src.main:app"]
```

#### Frontend Dockerfile
```dockerfile
# frontend/dealsense-dashboard/Dockerfile
FROM node:18-alpine AS builder

WORKDIR /app

# Copy package files
COPY package*.json ./
RUN npm ci --only=production

# Copy source code and build
COPY . .
RUN npm run build

# Production stage
FROM nginx:alpine

# Copy built application
COPY --from=builder /app/dist /usr/share/nginx/html

# Copy nginx configuration
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port
EXPOSE 3000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:3000 || exit 1

# Start nginx
CMD ["nginx", "-g", "daemon off;"]
```

### 3. Docker Deployment Commands

```bash
# Build and start services
docker-compose up -d

# View logs
docker-compose logs -f api

# Scale services
docker-compose up -d --scale api=3

# Update services
docker-compose pull
docker-compose up -d

# Backup database
docker-compose exec database pg_dump -U dealsense_user dealsense > backup.sql

# Restore database
docker-compose exec -T database psql -U dealsense_user dealsense < backup.sql
```

## Cloud Deployment

### AWS Deployment

#### EC2 Instance Setup
```bash
# Launch EC2 instance (t3.large or larger)
# Configure security groups:
# - SSH (22) from your IP
# - HTTP (80) from anywhere
# - HTTPS (443) from anywhere
# - Custom TCP (5000) from VPC only

# Connect to instance
ssh -i your-key.pem ubuntu@your-instance-ip

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Deploy application
git clone https://github.com/joyamegashie/DealSenseAI.git
cd DealSenseAI
docker-compose up -d
```

#### RDS Database Setup
```bash
# Create RDS PostgreSQL instance
aws rds create-db-instance \
    --db-instance-identifier dealsense-prod \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username dealsense_user \
    --master-user-password your_secure_password \
    --allocated-storage 20 \
    --vpc-security-group-ids sg-your-security-group

# Update environment variables
DATABASE_URL=postgresql://dealsense_user:password@your-rds-endpoint:5432/dealsense
```

#### ElastiCache Redis Setup
```bash
# Create Redis cluster
aws elasticache create-cache-cluster \
    --cache-cluster-id dealsense-redis \
    --cache-node-type cache.t3.micro \
    --engine redis \
    --num-cache-nodes 1

# Update environment variables
REDIS_URL=redis://your-redis-endpoint:6379/0
```

### Google Cloud Platform

#### Compute Engine Setup
```bash
# Create VM instance
gcloud compute instances create dealsense-prod \
    --image-family ubuntu-2004-lts \
    --image-project ubuntu-os-cloud \
    --machine-type e2-standard-2 \
    --boot-disk-size 50GB \
    --tags http-server,https-server

# Configure firewall
gcloud compute firewall-rules create allow-dealsense \
    --allow tcp:80,tcp:443,tcp:5000 \
    --source-ranges 0.0.0.0/0 \
    --target-tags http-server,https-server
```

#### Cloud SQL Setup
```bash
# Create Cloud SQL instance
gcloud sql instances create dealsense-db \
    --database-version POSTGRES_14 \
    --tier db-f1-micro \
    --region us-central1

# Create database and user
gcloud sql databases create dealsense --instance dealsense-db
gcloud sql users create dealsense_user --instance dealsense-db --password your_password
```

### Azure Deployment

#### Container Instances
```bash
# Create resource group
az group create --name dealsense-rg --location eastus

# Create container group
az container create \
    --resource-group dealsense-rg \
    --name dealsense-app \
    --image your-registry/dealsense:latest \
    --dns-name-label dealsense \
    --ports 80 443 \
    --cpu 2 \
    --memory 4
```

## Security Configuration

### 1. SSL/TLS Configuration

#### Nginx SSL Configuration
```nginx
# /etc/nginx/sites-available/dealsense
server {
    listen 443 ssl http2;
    server_name dealsense.ai www.dealsense.ai;
    
    # SSL Configuration
    ssl_certificate /etc/letsencrypt/live/dealsense.ai/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/dealsense.ai/privkey.pem;
    
    # SSL Security
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Frame-Options DENY always;
    add_header X-Content-Type-Options nosniff always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; connect-src 'self'; frame-ancestors 'none';" always;
    
    # Application configuration
    location / {
        root /var/www/dealsense;
        try_files $uri $uri/ /index.html;
        
        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
    
    location /api/ {
        proxy_pass http://127.0.0.1:5000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Security
        proxy_hide_header X-Powered-By;
        proxy_hide_header Server;
        
        # Timeouts
        proxy_connect_timeout 30s;
        proxy_send_timeout 30s;
        proxy_read_timeout 30s;
        
        # Rate limiting
        limit_req zone=api burst=20 nodelay;
    }
}

# Rate limiting configuration
http {
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
}
```

### 2. Firewall Configuration

#### UFW (Ubuntu Firewall)
```bash
# Reset firewall
sudo ufw --force reset

# Default policies
sudo ufw default deny incoming
sudo ufw default allow outgoing

# Allow SSH (change port if needed)
sudo ufw allow 22/tcp

# Allow HTTP/HTTPS
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Allow database (only from localhost)
sudo ufw allow from 127.0.0.1 to any port 5432

# Enable firewall
sudo ufw enable

# Check status
sudo ufw status verbose
```

### 3. Application Security

#### Environment Variables Security
```bash
# Secure environment file permissions
chmod 600 .env
chown dealsense:dealsense .env

# Use secrets management in production
# AWS Secrets Manager example:
aws secretsmanager create-secret \
    --name dealsense/prod/database \
    --description "DealSense production database credentials" \
    --secret-string '{"username":"dealsense_user","password":"secure_password"}'
```

## Monitoring & Logging

### 1. Application Monitoring

#### Prometheus Configuration
```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'dealsense-api'
    static_configs:
      - targets: ['localhost:5000']
    metrics_path: /metrics
    scrape_interval: 30s

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']

  - job_name: 'postgres-exporter'
    static_configs:
      - targets: ['localhost:9187']
```

#### Grafana Dashboard
```json
{
  "dashboard": {
    "title": "DealSense AI Monitoring",
    "panels": [
      {
        "title": "API Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(flask_http_request_duration_seconds_sum[5m]) / rate(flask_http_request_duration_seconds_count[5m])"
          }
        ]
      },
      {
        "title": "Database Connections",
        "type": "graph",
        "targets": [
          {
            "expr": "pg_stat_database_numbackends"
          }
        ]
      }
    ]
  }
}
```

### 2. Log Management

#### Centralized Logging with ELK Stack
```yaml
# docker-compose.logging.yml
version: '3.8'

services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.5.0
    environment:
      - discovery.type=single-node
      - xpack.security.enabled=false
    ports:
      - "9200:9200"
    volumes:
      - elasticsearch_data:/usr/share/elasticsearch/data

  logstash:
    image: docker.elastic.co/logstash/logstash:8.5.0
    ports:
      - "5044:5044"
    volumes:
      - ./logstash/pipeline:/usr/share/logstash/pipeline
    depends_on:
      - elasticsearch

  kibana:
    image: docker.elastic.co/kibana/kibana:8.5.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    depends_on:
      - elasticsearch

volumes:
  elasticsearch_data:
```

#### Log Rotation Configuration
```bash
# /etc/logrotate.d/dealsense
/var/log/dealsense/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 dealsense dealsense
    postrotate
        systemctl reload dealsense-api
    endscript
}
```

### 3. Health Checks

#### Application Health Check
```python
# src/routes/health.py
@app.route('/health')
def health_check():
    """Comprehensive health check endpoint."""
    health_status = {
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'version': '1.0.0',
        'checks': {}
    }
    
    # Database check
    try:
        db.session.execute('SELECT 1')
        health_status['checks']['database'] = 'healthy'
    except Exception as e:
        health_status['checks']['database'] = f'unhealthy: {str(e)}'
        health_status['status'] = 'unhealthy'
    
    # Redis check (if configured)
    try:
        redis_client.ping()
        health_status['checks']['redis'] = 'healthy'
    except Exception as e:
        health_status['checks']['redis'] = f'unhealthy: {str(e)}'
    
    return jsonify(health_status), 200 if health_status['status'] == 'healthy' else 503
```

## Backup & Recovery

### 1. Database Backup

#### Automated Backup Script
```bash
#!/bin/bash
# /usr/local/bin/backup-dealsense-full.sh

set -e

# Configuration
BACKUP_DIR="/var/backups/dealsense"
S3_BUCKET="dealsense-backups"
DB_NAME="dealsense"
DB_USER="dealsense_user"
RETENTION_DAYS=30

# Create backup directory
mkdir -p $BACKUP_DIR

# Generate backup filename
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="dealsense_full_$DATE.sql.gz"
BACKUP_PATH="$BACKUP_DIR/$BACKUP_FILE"

# Create database backup
echo "Creating database backup..."
pg_dump -U $DB_USER -h localhost $DB_NAME | gzip > $BACKUP_PATH

# Upload to S3 (if configured)
if command -v aws &> /dev/null; then
    echo "Uploading backup to S3..."
    aws s3 cp $BACKUP_PATH s3://$S3_BUCKET/database/
fi

# Create application backup
echo "Creating application backup..."
APP_BACKUP="dealsense_app_$DATE.tar.gz"
tar -czf "$BACKUP_DIR/$APP_BACKUP" \
    --exclude='venv' \
    --exclude='node_modules' \
    --exclude='*.log' \
    --exclude='.git' \
    /home/dealsense/apps/dealsense

# Upload application backup to S3
if command -v aws &> /dev/null; then
    aws s3 cp "$BACKUP_DIR/$APP_BACKUP" s3://$S3_BUCKET/application/
fi

# Clean up old backups
find $BACKUP_DIR -name "dealsense_*.gz" -mtime +$RETENTION_DAYS -delete

echo "Backup completed successfully: $BACKUP_FILE"
```

### 2. Disaster Recovery

#### Recovery Procedure
```bash
#!/bin/bash
# /usr/local/bin/restore-dealsense.sh

set -e

if [ $# -ne 1 ]; then
    echo "Usage: $0 <backup_date>"
    echo "Example: $0 20231215_140000"
    exit 1
fi

BACKUP_DATE=$1
BACKUP_DIR="/var/backups/dealsense"
DB_NAME="dealsense"
DB_USER="dealsense_user"

# Stop services
echo "Stopping services..."
sudo systemctl stop dealsense-api
sudo systemctl stop nginx

# Restore database
echo "Restoring database..."
BACKUP_FILE="$BACKUP_DIR/dealsense_full_$BACKUP_DATE.sql.gz"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "Backup file not found: $BACKUP_FILE"
    exit 1
fi

# Drop and recreate database
sudo -u postgres dropdb $DB_NAME
sudo -u postgres createdb $DB_NAME
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;"

# Restore from backup
zcat $BACKUP_FILE | sudo -u postgres psql $DB_NAME

# Restore application files
echo "Restoring application files..."
APP_BACKUP="$BACKUP_DIR/dealsense_app_$BACKUP_DATE.tar.gz"

if [ -f "$APP_BACKUP" ]; then
    tar -xzf $APP_BACKUP -C /
fi

# Start services
echo "Starting services..."
sudo systemctl start dealsense-api
sudo systemctl start nginx

echo "Recovery completed successfully!"
```

## Troubleshooting

### Common Issues

#### 1. Application Won't Start

**Symptoms**: Service fails to start, connection refused errors

**Diagnosis**:
```bash
# Check service status
sudo systemctl status dealsense-api

# Check logs
sudo journalctl -u dealsense-api -f

# Check application logs
tail -f /var/log/dealsense/error.log

# Check port availability
sudo netstat -tlnp | grep :5000
```

**Solutions**:
```bash
# Check environment variables
sudo -u dealsense cat /home/dealsense/apps/dealsense/backend/dealsense_api/.env

# Test database connection
sudo -u dealsense psql -U dealsense_user -h localhost dealsense -c "SELECT 1;"

# Check file permissions
ls -la /home/dealsense/apps/dealsense/

# Restart services
sudo systemctl restart dealsense-api
```

#### 2. Database Connection Issues

**Symptoms**: Database connection errors, timeout errors

**Diagnosis**:
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check database logs
sudo tail -f /var/log/postgresql/postgresql-14-main.log

# Test connection
psql -U dealsense_user -h localhost -d dealsense -c "SELECT version();"
```

**Solutions**:
```bash
# Restart PostgreSQL
sudo systemctl restart postgresql

# Check pg_hba.conf
sudo nano /etc/postgresql/14/main/pg_hba.conf

# Check postgresql.conf
sudo nano /etc/postgresql/14/main/postgresql.conf

# Reset user password
sudo -u postgres psql -c "ALTER USER dealsense_user PASSWORD 'new_password';"
```

#### 3. High Memory Usage

**Symptoms**: Out of memory errors, slow performance

**Diagnosis**:
```bash
# Check memory usage
free -h
htop

# Check application memory usage
ps aux | grep dealsense

# Check database memory usage
sudo -u postgres psql -c "SELECT * FROM pg_stat_activity;"
```

**Solutions**:
```bash
# Optimize PostgreSQL memory settings
sudo nano /etc/postgresql/14/main/postgresql.conf
# Adjust shared_buffers, work_mem, etc.

# Restart services
sudo systemctl restart postgresql
sudo systemctl restart dealsense-api

# Add swap if needed
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

#### 4. SSL Certificate Issues

**Symptoms**: SSL errors, certificate warnings

**Diagnosis**:
```bash
# Check certificate status
sudo certbot certificates

# Test SSL configuration
openssl s_client -connect dealsense.ai:443 -servername dealsense.ai

# Check nginx configuration
sudo nginx -t
```

**Solutions**:
```bash
# Renew certificates
sudo certbot renew

# Fix nginx configuration
sudo nano /etc/nginx/sites-available/dealsense

# Restart nginx
sudo systemctl restart nginx
```

### Performance Optimization

#### 1. Database Optimization

```sql
-- Create indexes for frequently queried columns
CREATE INDEX CONCURRENTLY idx_companies_industry ON companies(industry);
CREATE INDEX CONCURRENTLY idx_companies_score ON companies(overall_score DESC);
CREATE INDEX CONCURRENTLY idx_companies_created ON companies(created_at);

-- Analyze tables
ANALYZE companies;
ANALYZE company_signals;
ANALYZE investment_memos;
```

#### 2. Application Optimization

```bash
# Increase worker processes
sudo nano /etc/systemd/system/dealsense-api.service
# Change --workers to match CPU cores

# Enable gzip compression in nginx
sudo nano /etc/nginx/sites-available/dealsense
# Add gzip configuration

# Restart services
sudo systemctl daemon-reload
sudo systemctl restart dealsense-api
sudo systemctl restart nginx
```

### Monitoring Commands

```bash
# Monitor system resources
htop
iostat -x 1
sar -u 1

# Monitor application
curl -s http://localhost:5000/health | jq
sudo journalctl -u dealsense-api -f

# Monitor database
sudo -u postgres psql -c "SELECT * FROM pg_stat_activity WHERE state = 'active';"

# Monitor nginx
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

This comprehensive deployment guide covers all aspects of deploying DealSense AI from development to enterprise production environments. Follow the appropriate sections based on your deployment requirements and infrastructure setup.

