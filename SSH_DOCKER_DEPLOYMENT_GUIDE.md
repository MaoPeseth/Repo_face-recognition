# SSH + Docker Deployment Guide

# Deploy Face Recognition System to Google Cloud VM

## Overview

This guide walks you through deploying the Face Recognition system to a Google Cloud Platform (GCP) virtual machine using:

- **GitHub** for code management
- **SSH** for remote access
- **Docker + Docker Compose** for containerization

---

## Prerequisites

### Local Machine

- Git installed
- Docker & Docker Compose installed
- SSH client (built-in on Linux/macOS, PuTTY on Windows)
- SSH key pair generated
- Access to GitHub repository

### Remote VM (GCP)

- Ubuntu 20.04 LTS or 22.04 LTS
- External IP address
- SSH access configured
- Minimum specs: e2-medium (2 vCPU, 4GB RAM)

---

## Phase 1: GitHub Setup

### Step 1.1: Initialize GitHub Repository

```bash
cd ~/Face_recogniton/website

# Initialize git if not already done
git init

# Add remote
git remote add origin https://github.com/yourusername/face-recognition.git

# Or use SSH (if SSH key added to GitHub):
git remote add origin git@github.com:yourusername/face-recognition.git
```

### Step 1.2: Create .gitignore

Already created in repository. Verify it excludes:

```
.env
.env.local
ssl/
certificates/
secrets/
__pycache__/
*.log
```

### Step 1.3: Add and Commit

```bash
# Add all files
git add .

# Commit
git commit -m "Initial commit: Face Recognition System for Cloud Deployment"

# Create initial branch
git branch -M main

# Push to GitHub
git push -u origin main
```

### Step 1.4: Verify on GitHub

Visit: `https://github.com/yourusername/face-recognition`

- Verify all files are present
- Check that `.env` files are NOT committed
- Check that `ssl/` directory is NOT committed

---

## Phase 2: GCP VM Setup

### Step 2.1: Create Compute Engine VM

```bash
# Set variables
export PROJECT_ID="your-gcp-project"
export VM_NAME="face-recognition"
export ZONE="us-central1-a"  # or your preferred zone
export IMAGE_FAMILY="ubuntu-2204-lts"
export MACHINE_TYPE="e2-medium"

# Create VM
gcloud compute instances create $VM_NAME \
  --project=$PROJECT_ID \
  --zone=$ZONE \
  --machine-type=$MACHINE_TYPE \
  --image-family=$IMAGE_FAMILY \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=50GB \
  --metadata-from-file startup-script=startup-script.sh

# Get external IP
gcloud compute instances describe $VM_NAME \
  --project=$PROJECT_ID \
  --zone=$ZONE \
  --format='get(networkInterfaces[0].accessConfigs[0].natIP)'
```

### Step 2.2: Configure Firewall Rules

```bash
# Allow HTTP
gcloud compute firewall-rules create allow-http \
  --allow=tcp:80 \
  --project=$PROJECT_ID

# Allow HTTPS
gcloud compute firewall-rules create allow-https \
  --allow=tcp:443 \
  --project=$PROJECT_ID

# Allow SSH (from your IP only)
gcloud compute firewall-rules create allow-ssh-from-ip \
  --allow=tcp:22 \
  --source-ranges=YOUR_IP/32 \
  --project=$PROJECT_ID

# Allow internal traffic (PostgreSQL, Redis)
gcloud compute firewall-rules create allow-internal \
  --allow=tcp:5432,tcp:6379 \
  --source-ranges=10.0.0.0/8 \
  --project=$PROJECT_ID
```

### Step 2.3: Reserve Static External IP (Optional)

```bash
# Reserve static IP
gcloud compute addresses create $VM_NAME-ip \
  --project=$PROJECT_ID \
  --region=us-central1

# Attach to VM
gcloud compute instances add-access-config $VM_NAME \
  --address=$VM_NAME-ip \
  --zone=$ZONE \
  --project=$PROJECT_ID
```

### Step 2.4: SSH Key Setup

```bash
# Generate SSH key locally (if not done)
ssh-keygen -t rsa -b 4096 -f ~/.ssh/gcp_vm_key -N ""

# Add public key to GCP VM
gcloud compute instances add-metadata $VM_NAME \
  --metadata-from-file=ssh-keys=gcp_vm_key.pub \
  --zone=$ZONE \
  --project=$PROJECT_ID

# Test SSH connection
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP
```

---

## Phase 3: VM Software Installation

### Option A: Automatic Installation (Recommended)

Create `startup-script.sh` on VM:

```bash
#!/bin/bash
set -e

echo "Starting VM setup..."

# Update system
sudo apt-get update
sudo apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m) -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install Git
sudo apt-get install -y git

# Install other utilities
sudo apt-get install -y curl wget vim htop

# Create app directory
sudo mkdir -p /opt/face-recognition
sudo chown $USER:$USER /opt/face-recognition

echo "VM setup complete!"
```

### Option B: Manual Installation

```bash
# SSH into VM
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP

# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose
sudo curl -L https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m) -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Install Git
sudo apt-get install -y git

# Create app directory
sudo mkdir -p /opt/face-recognition
sudo chown ubuntu:ubuntu /opt/face-recognition

# Test Docker
docker run hello-world

# Exit and reconnect
exit
```

---

## Phase 4: Application Deployment

### Step 4.1: Automated Deployment (One Command)

**On your local machine:**

```bash
# Make script executable
chmod +x deploy-ssh.sh

# Run deployment
bash deploy-ssh.sh ubuntu VM_IP https://github.com/yourusername/face-recognition.git
```

Or on Windows:

```batch
deploy-ssh.bat ubuntu VM_IP https://github.com/yourusername/face-recognition.git
```

The script will:

1. ✅ Clone/update repository
2. ✅ Build Docker image
3. ✅ Start containers
4. ✅ Run migrations
5. ✅ Verify health

### Step 4.2: Manual Deployment (If needed)

```bash
# SSH into VM
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP

# Clone repository
git clone https://github.com/yourusername/face-recognition.git /opt/face-recognition
cd /opt/face-recognition

# Create .env file
cat > .env << EOF
FLASK_ENV=production
SECRET_KEY=$(openssl rand -hex 32)
DB_USER=flaskuser
DB_PASSWORD=$(openssl rand -base64 32)
DB_NAME=face_recognition
REDIS_PORT=6379
BACKEND_PORT=8080
SIMILARITY_THRESHOLD=0.40
LATE_GRACE_MINUTES=15
EOF

# Build Docker image
docker build -f Face_recognition/Back\ end/Dockerfile.cloud \
  -t face-recognition-api:latest \
  Face_recognition/Back\ end/

# Start containers
docker-compose -f docker-compose.prod.yml up -d

# Wait for services
sleep 10

# Check status
docker-compose -f docker-compose.prod.yml ps

# Run migrations
docker-compose -f docker-compose.prod.yml exec -T backend flask db upgrade

# Health check
curl http://localhost:8080/api/health
```

---

## Phase 5: SSL Certificate Setup

### Option A: Let's Encrypt (Free, Automatic Renewal)

```bash
# SSH into VM
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP

# Install Certbot
sudo apt-get install -y certbot python3-certbot-nginx

# Get certificate (replace with your domain)
sudo certbot certonly --standalone \
  -d yourdomain.com \
  -d www.yourdomain.com \
  --email your@email.com \
  --agree-tos

# Copy certificates to app directory
sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem /opt/face-recognition/ssl/cert.pem
sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem /opt/face-recognition/ssl/key.pem
sudo chown ubuntu:ubuntu /opt/face-recognition/ssl/*

# Restart Nginx
docker-compose -f docker-compose.prod.yml restart nginx
```

### Option B: Self-Signed Certificate (Testing)

```bash
# SSH into VM
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP

# Generate self-signed cert (valid for 365 days)
openssl req -x509 -newkey rsa:4096 -nodes -out /opt/face-recognition/ssl/cert.pem -keyout /opt/face-recognition/ssl/key.pem -days 365 \
  -subj "/C=KH/ST=Phnom Penh/L=Phnom Penh/O=RUPP/CN=localhost"

# Update nginx.conf to use certificates
docker-compose -f docker-compose.prod.yml restart nginx
```

---

## Phase 6: Post-Deployment Verification

### Step 6.1: Check Container Status

```bash
# SSH into VM
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP

# View running containers
docker-compose -f docker-compose.prod.yml ps

# Expected output:
# NAME                           STATUS
# face_recognition_db_prod       Up 2 minutes (healthy)
# face_recognition_cache_prod    Up 2 minutes (healthy)
# face_recognition_api_prod      Up 2 minutes (healthy)
# face_recognition_nginx_prod    Up 2 minutes (healthy)
```

### Step 6.2: Test API Endpoints

```bash
# From local machine
VM_IP="YOUR_VM_IP"

# Health check
curl http://$VM_IP:8080/api/health

# Expected: 200 OK

# Embedding status
curl http://$VM_IP:8080/api/embeddings/status

# Expected: { "success": true, "registered_count": 0, "redis_count": 0 }
```

### Step 6.3: View Logs

```bash
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP << 'EOF'
  cd /opt/face-recognition

  # View all logs
  docker-compose -f docker-compose.prod.yml logs

  # Follow logs (real-time)
  docker-compose -f docker-compose.prod.yml logs -f

  # View specific service logs
  docker-compose -f docker-compose.prod.yml logs backend
  docker-compose -f docker-compose.prod.yml logs postgres
  docker-compose -f docker-compose.prod.yml logs redis
EOF
```

### Step 6.4: Test Database Connection

```bash
ssh -i ~/.ssh/gcp_vm_key ubuntu@VM_IP << 'EOF'
  cd /opt/face-recognition

  # Connect to PostgreSQL
  docker-compose -f docker-compose.prod.yml exec postgres psql -U flaskuser -d face_recognition -c "\dt"

  # Should show tables: users, students, attendance, schedules, etc.
EOF
```

---

## Phase 7: Edge Application Update

Update your Edge Desktop App to use the cloud server:

### Edit `Edge_desk/config.py`

```python
# Change from localhost to cloud server IP
FLASK_BASE_URL = "http://VM_IP:8080"

# Or if using domain name:
FLASK_BASE_URL = "https://yourdomain.com"

# Optional API key (if configured on cloud)
API_KEY = None  # or your API key
```

Then restart Edge app to sync embeddings from cloud.

---

## Common Management Commands

### View Logs

```bash
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml logs -f"
```

### Restart Services

```bash
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml restart"
```

### Stop Everything

```bash
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml down"
```

### Start Everything

```bash
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml up -d"
```

### Database Backup

```bash
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml exec -T postgres pg_dump -U flaskuser face_recognition > backup.sql"
```

### Database Restore

```bash
ssh ubuntu@VM_IP "cd /opt/face-recognition && docker-compose -f docker-compose.prod.yml exec -T postgres psql -U flaskuser face_recognition < backup.sql"
```

---

## Troubleshooting

### Container Won't Start

```bash
ssh ubuntu@VM_IP << 'EOF'
  cd /opt/face-recognition

  # Check logs
  docker-compose -f docker-compose.prod.yml logs backend

  # Validate docker-compose file
  docker-compose -f docker-compose.prod.yml config

  # Rebuild image
  docker-compose -f docker-compose.prod.yml build --no-cache
EOF
```

### Database Connection Error

```bash
ssh ubuntu@VM_IP << 'EOF'
  cd /opt/face-recognition

  # Check PostgreSQL is running
  docker-compose -f docker-compose.prod.yml ps postgres

  # Check logs
  docker-compose -f docker-compose.prod.yml logs postgres

  # Manually test connection
  docker-compose -f docker-compose.prod.yml exec postgres psql -U flaskuser -d face_recognition -c "SELECT 1"
EOF
```

### Redis Connection Error

```bash
ssh ubuntu@VM_IP << 'EOF'
  cd /opt/face-recognition

  # Check Redis is running
  docker-compose -f docker-compose.prod.yml ps redis

  # Test Redis
  docker-compose -f docker-compose.prod.yml exec redis redis-cli ping
EOF
```

### Out of Disk Space

```bash
ssh ubuntu@VM_IP << 'EOF'
  # Check disk usage
  df -h

  # Clean up Docker images
  docker image prune -a

  # Clean up volumes
  docker volume prune

  # Clean up old logs
  docker system prune
EOF
```

---

## Monitoring & Maintenance

### Check Resource Usage

```bash
ssh ubuntu@VM_IP << 'EOF'
  docker stats

  # Or
  docker-compose -f /opt/face-recognition/docker-compose.prod.yml stats
EOF
```

### Set Up Automatic Updates

```bash
ssh ubuntu@VM_IP << 'EOF'
  # Install unattended-upgrades
  sudo apt-get install unattended-upgrades

  # Enable automatic updates
  sudo dpkg-reconfigure -plow unattended-upgrades
EOF
```

### Enable Docker Restart Policy

Docker Compose already configured to restart on failure:

```yaml
restart: always # In docker-compose.prod.yml
```

This means containers will auto-restart if they crash.

---

## Security Best Practices

1. ✅ **SSH Keys Only** - No password authentication
2. ✅ **Firewall** - Only open necessary ports
3. ✅ **HTTPS** - SSL certificates configured
4. ✅ **Secrets** - Environment variables, not in code
5. ✅ **Updates** - Regular OS and Docker updates
6. ✅ **Backups** - Database backups configured
7. ✅ **Monitoring** - Logs collected and reviewed

---

## Rollback Procedure

If something goes wrong after deployment:

```bash
ssh ubuntu@VM_IP << 'EOF'
  cd /opt/face-recognition

  # Stop current containers
  docker-compose -f docker-compose.prod.yml down

  # Go back to previous commit
  git log --oneline  # View history
  git checkout <previous-commit-hash>

  # Rebuild and restart
  docker-compose -f docker-compose.prod.yml up -d
EOF
```

---

## Summary

You now have:
✅ Face Recognition system deployed on GCP VM  
✅ Docker Compose managing all services  
✅ Nginx reverse proxy with HTTPS  
✅ PostgreSQL & Redis running  
✅ Automated deployment scripts  
✅ Easy management commands

Next steps:

1. Update Edge App config with cloud URL
2. Test embedding sync
3. Monitor logs for any issues
4. Set up regular backups
5. Consider setting up monitoring/alerts
