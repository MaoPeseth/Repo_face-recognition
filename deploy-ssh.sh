#!/bin/bash
# SSH Deployment Script for Face Recognition System
# Deploys the application from GitHub to GCP VM via SSH and Docker Compose
#
# Usage: bash deploy-ssh.sh [REMOTE_USER] [REMOTE_HOST] [GITHUB_REPO_URL]
# Example: bash deploy-ssh.sh ubuntu 34.123.45.67 https://github.com/yourusername/face-recognition.git

set -e

# ══════════════════════════════════════════════════════════════
# CONFIGURATION
# ══════════════════════════════════════════════════════════════

REMOTE_USER="${1:-ubuntu}"
REMOTE_HOST="${2:-34.123.45.67}"
GITHUB_REPO="${3:-https://github.com/yourusername/face-recognition.git}"
APP_DIR="/opt/face-recognition"
SSH_KEY="${SSH_KEY:-~/.ssh/id_rsa}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  Face Recognition System - SSH Deployment                   ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# ══════════════════════════════════════════════════════════════
# VALIDATION
# ══════════════════════════════════════════════════════════════

if [ -z "$REMOTE_HOST" ]; then
    echo -e "${RED}❌ Error: REMOTE_HOST not specified${NC}"
    echo "Usage: bash deploy-ssh.sh [REMOTE_USER] [REMOTE_HOST] [GITHUB_REPO_URL]"
    exit 1
fi

if [ ! -f "$SSH_KEY" ]; then
    echo -e "${RED}❌ Error: SSH key not found at $SSH_KEY${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 Configuration:${NC}"
echo "   Remote User: $REMOTE_USER"
echo "   Remote Host: $REMOTE_HOST"
echo "   GitHub Repo: $GITHUB_REPO"
echo "   App Directory: $APP_DIR"
echo "   SSH Key: $SSH_KEY"
echo ""

# ══════════════════════════════════════════════════════════════
# STEP 1: Check SSH Connection
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🔐 Step 1: Checking SSH connection...${NC}"
if ssh -i "$SSH_KEY" -o ConnectTimeout=5 "$REMOTE_USER@$REMOTE_HOST" "echo 'SSH connection OK'" &>/dev/null; then
    echo -e "${GREEN}✅ SSH connection successful${NC}"
else
    echo -e "${RED}❌ SSH connection failed${NC}"
    exit 1
fi
echo ""

# ══════════════════════════════════════════════════════════════
# STEP 2: Check Remote Prerequisites
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🔍 Step 2: Checking remote prerequisites...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << 'REMOTE_CHECK'
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker not found. Install with: curl -fsSL https://get.docker.com -o get-docker.sh && sudo sh get-docker.sh"
        exit 1
    fi
    echo "✅ Docker installed"

    if ! command -v docker-compose &> /dev/null; then
        echo "❌ Docker Compose not found. Install with: sudo curl -L https://github.com/docker/compose/releases/latest/download/docker-compose-\$(uname -s)-\$(uname -m) -o /usr/local/bin/docker-compose && sudo chmod +x /usr/local/bin/docker-compose"
        exit 1
    fi
    echo "✅ Docker Compose installed"

    if ! command -v git &> /dev/null; then
        echo "❌ Git not found. Install with: sudo apt-get install -y git"
        exit 1
    fi
    echo "✅ Git installed"
REMOTE_CHECK

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 3: Clone or Update Repository
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}📥 Step 3: Cloning/updating repository...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_REPO
    set -e
    
    if [ -d "$APP_DIR" ]; then
        echo "Repository exists. Pulling latest changes..."
        cd $APP_DIR
        git pull origin main
    else
        echo "Cloning repository..."
        sudo mkdir -p $APP_DIR
        sudo chown $REMOTE_USER:$REMOTE_USER $APP_DIR
        git clone "$GITHUB_REPO" $APP_DIR
        cd $APP_DIR
    fi
    
    echo "✅ Repository ready"
REMOTE_REPO

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 4: Create/Update .env file
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🔑 Step 4: Creating .env file...${NC}"

if ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" "test -f $APP_DIR/.env.production" 2>/dev/null; then
    echo "Using existing .env.production file"
    ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" "cp $APP_DIR/.env.production $APP_DIR/.env"
else
    echo -e "${RED}⚠️  No .env.production found. Creating template...${NC}"
    ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << 'REMOTE_ENV'
cat > /opt/face-recognition/.env << 'EOF'
# Flask Configuration
FLASK_ENV=production
SECRET_KEY=CHANGE_THIS_TO_A_RANDOM_STRING_openssl_rand_hex_32

# Database
DB_USER=flaskuser
DB_PASSWORD=CHANGE_THIS_PASSWORD
DB_NAME=face_recognition

# Redis
REDIS_PORT=6379

# Backend Port
BACKEND_PORT=8080

# Face Recognition
SIMILARITY_THRESHOLD=0.40
LATE_GRACE_MINUTES=15
EOF
    echo "✅ Template .env created. Please update with your credentials!"
REMOTE_ENV
fi

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 5: Build Docker Image
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🐳 Step 5: Building Docker image...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_BUILD
    set -e
    cd $APP_DIR
    
    echo "Building backend image..."
    docker build -f Face_recognition/Back\ end/Dockerfile.cloud \
                 -t face-recognition-api:latest \
                 Face_recognition/Back\ end/
    
    echo "✅ Docker image built"
REMOTE_BUILD

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 6: Pull Latest Image from Registry (Optional)
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}📦 Step 6: Preparing docker-compose...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_COMPOSE
    cd $APP_DIR
    
    # Ensure docker-compose.prod.yml is present
    if [ ! -f "docker-compose.prod.yml" ]; then
        echo "❌ docker-compose.prod.yml not found!"
        exit 1
    fi
    
    echo "✅ Docker Compose file ready"
REMOTE_COMPOSE

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 7: Stop Existing Containers (if any)
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}⏹️  Step 7: Stopping existing containers...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_STOP
    cd $APP_DIR
    docker-compose -f docker-compose.prod.yml down || true
    echo "✅ Old containers stopped"
REMOTE_STOP

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 8: Start New Containers
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🚀 Step 8: Starting containers with Docker Compose...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_START
    set -e
    cd $APP_DIR
    
    # Load .env
    export \$(cat .env | grep -v '#' | xargs)
    
    echo "Starting services..."
    docker-compose -f docker-compose.prod.yml up -d
    
    echo "Waiting for services to be ready..."
    sleep 5
    
    # Check services status
    docker-compose -f docker-compose.prod.yml ps
    
    echo "✅ Containers started successfully"
REMOTE_START

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 9: Run Database Migrations
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🗄️  Step 9: Running database migrations...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_MIGRATE
    cd $APP_DIR
    
    echo "Running flask db upgrade..."
    docker-compose -f docker-compose.prod.yml exec -T backend \
        flask db upgrade
    
    echo "✅ Database migrations complete"
REMOTE_MIGRATE

echo ""

# ══════════════════════════════════════════════════════════════
# STEP 10: Health Check
# ══════════════════════════════════════════════════════════════

echo -e "${YELLOW}🏥 Step 10: Performing health checks...${NC}"

ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << REMOTE_HEALTH
    cd $APP_DIR
    
    echo "Checking container health..."
    docker-compose -f docker-compose.prod.yml ps
    
    echo ""
    echo "Waiting for API to be ready..."
    for i in {1..30}; do
        if curl -s http://localhost:8080/api/health > /dev/null 2>&1; then
            echo "✅ API is healthy!"
            break
        fi
        echo "⏳ Waiting... ($i/30)"
        sleep 1
    done
    
    echo ""
    echo "Checking Redis..."
    docker-compose -f docker-compose.prod.yml exec -T redis redis-cli ping
    echo "✅ Redis is healthy!"
    
    echo ""
    echo "Checking PostgreSQL..."
    docker-compose -f docker-compose.prod.yml exec -T postgres \
        pg_isready -U \$DB_USER -d \$DB_NAME
    echo "✅ PostgreSQL is healthy!"
REMOTE_HEALTH

echo ""

# ══════════════════════════════════════════════════════════════
# FINAL STATUS
# ══════════════════════════════════════════════════════════════

echo -e "${BLUE}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║ ✅ Deployment Successful!                                   ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Get service information
REMOTE_INFO=$(ssh -i "$SSH_KEY" "$REMOTE_USER@$REMOTE_HOST" << 'REMOTE_INFO_CMD'
    hostname -I | awk '{print $1}'
REMOTE_INFO_CMD
)

echo -e "${YELLOW}📍 Service Information:${NC}"
echo "   Remote Host IP: $REMOTE_INFO"
echo "   API URL: http://$REMOTE_HOST:8080"
echo "   Nginx: http://$REMOTE_HOST"
echo ""

echo -e "${YELLOW}📝 Next Steps:${NC}"
echo ""
echo "1. Configure SSL certificates:"
echo "   scp -i $SSH_KEY /path/to/cert.pem $REMOTE_USER@$REMOTE_HOST:$APP_DIR/ssl/"
echo "   scp -i $SSH_KEY /path/to/key.pem $REMOTE_USER@$REMOTE_HOST:$APP_DIR/ssl/"
echo ""
echo "2. Update Edge App config:"
echo "   Edit Edge_desk/config.py:"
echo "   FLASK_BASE_URL = 'http://$REMOTE_HOST:8080'"
echo ""
echo "3. View logs:"
echo "   ssh -i $SSH_KEY $REMOTE_USER@$REMOTE_HOST 'cd $APP_DIR && docker-compose -f docker-compose.prod.yml logs -f'"
echo ""
echo "4. Stop containers:"
echo "   ssh -i $SSH_KEY $REMOTE_USER@$REMOTE_HOST 'cd $APP_DIR && docker-compose -f docker-compose.prod.yml down'"
echo ""
echo "5. Restart containers:"
echo "   ssh -i $SSH_KEY $REMOTE_USER@$REMOTE_HOST 'cd $APP_DIR && docker-compose -f docker-compose.prod.yml restart'"
echo ""
