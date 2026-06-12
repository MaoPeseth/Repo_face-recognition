#!/bin/bash
# GCP VM Startup Script
# Automatically install Docker, Docker Compose, and Git when VM starts
#
# Usage: Upload as metadata startup script in GCP Compute Engine

set -e

echo "╔════════════════════════════════════════════════════════════╗"
echo "║ Face Recognition - GCP VM Startup Script                  ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# ══════════════════════════════════════════════════════════════
# UPDATE SYSTEM
# ══════════════════════════════════════════════════════════════

echo "[1/6] Updating system packages..."
apt-get update
apt-get upgrade -y
echo "✅ System updated"
echo ""

# ══════════════════════════════════════════════════════════════
# INSTALL DOCKER
# ══════════════════════════════════════════════════════════════

echo "[2/6] Installing Docker..."

# Install Docker dependencies
apt-get install -y \
    ca-certificates \
    curl \
    gnupg \
    lsb-release

# Add Docker's official GPG key
mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Add Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Add current user to docker group
usermod -aG docker $(stat -c '%U' /home/*)

# Start Docker
systemctl enable docker
systemctl start docker

echo "✅ Docker installed"
echo ""

# ══════════════════════════════════════════════════════════════
# INSTALL DOCKER COMPOSE
# ══════════════════════════════════════════════════════════════

echo "[3/6] Installing Docker Compose (standalone)..."

curl -L https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m) -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

echo "✅ Docker Compose installed"
echo ""

# ══════════════════════════════════════════════════════════════
# INSTALL GIT
# ══════════════════════════════════════════════════════════════

echo "[4/6] Installing Git..."

apt-get install -y git

echo "✅ Git installed"
echo ""

# ══════════════════════════════════════════════════════════════
# INSTALL UTILITIES
# ══════════════════════════════════════════════════════════════

echo "[5/6] Installing utilities..."

apt-get install -y \
    curl \
    wget \
    vim \
    htop \
    net-tools \
    jq

echo "✅ Utilities installed"
echo ""

# ══════════════════════════════════════════════════════════════
# CREATE APP DIRECTORY
# ══════════════════════════════════════════════════════════════

echo "[6/6] Creating app directory..."

mkdir -p /opt/face-recognition
mkdir -p /opt/face-recognition/ssl

# Get the default user (ubuntu)
DEFAULT_USER=$(stat -c '%U' /home/*)
chown -R $DEFAULT_USER:$DEFAULT_USER /opt/face-recognition

echo "✅ App directory created"
echo ""

# ══════════════════════════════════════════════════════════════
# VERIFY INSTALLATION
# ══════════════════════════════════════════════════════════════

echo "╔════════════════════════════════════════════════════════════╗"
echo "║ Installation Complete - Verifying...                       ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

echo "Docker version:"
docker --version
echo ""

echo "Docker Compose version:"
docker-compose --version
echo ""

echo "Git version:"
git --version
echo ""

echo "System resources:"
echo "CPU cores: $(nproc)"
echo "Memory: $(free -h | grep Mem | awk '{print $2}')"
echo "Disk: $(df -h / | tail -1 | awk '{print $2}')"
echo ""

# ══════════════════════════════════════════════════════════════
# TEST DOCKER
# ══════════════════════════════════════════════════════════════

echo "Testing Docker..."
docker run --rm hello-world > /dev/null 2>&1 && echo "✅ Docker is working" || echo "❌ Docker test failed"
echo ""

# ══════════════════════════════════════════════════════════════
# FINAL INSTRUCTIONS
# ══════════════════════════════════════════════════════════════

echo "╔════════════════════════════════════════════════════════════╗"
echo "║ 🎉 VM is ready for deployment!                            ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "Next steps:"
echo ""
echo "1. SSH into the VM:"
echo "   ssh ubuntu@<VM_IP>"
echo ""
echo "2. Clone the repository:"
echo "   cd /opt/face-recognition"
echo "   git clone https://github.com/yourusername/face-recognition.git ."
echo ""
echo "3. Create .env file:"
echo "   cp .env.production .env"
echo "   # Edit .env with your settings"
echo ""
echo "4. Start services:"
echo "   docker-compose -f docker-compose.prod.yml up -d"
echo ""
echo "5. Verify deployment:"
echo "   docker-compose -f docker-compose.prod.yml ps"
echo "   curl http://localhost:8080/api/health"
echo ""
