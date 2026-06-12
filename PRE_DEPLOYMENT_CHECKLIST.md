# Pre-Deployment Checklist

Complete this checklist before deploying to production on Google Cloud.

## GitHub Setup

- [ ] Repository created and initialized
- [ ] All code committed to main branch
- [ ] `.gitignore` includes sensitive files (.env, ssl/, etc.)
- [ ] README.md updated with deployment instructions
- [ ] Tags/releases set up for version tracking
- [ ] Branch protection rules configured (if team project)

## Local Development

- [ ] All tests passing locally
- [ ] docker-compose.prod.yml tested locally
- [ ] Dockerfile.cloud builds successfully
- [ ] nginx.conf syntax validated
- [ ] .env.example files created and documented

## Google Cloud Platform (GCP)

### Project & Billing

- [ ] GCP project created
- [ ] Billing account linked
- [ ] Payment method verified
- [ ] Project ID noted: `__________________`

### Compute Resources

- [ ] VM instance created (Compute Engine)
- [ ] OS: Ubuntu 20.04 LTS or 22.04 LTS
- [ ] Machine type: e2-medium or higher
- [ ] Zone selected: `__________________`
- [ ] Firewall rules created:
  - [ ] Allow HTTP (port 80)
  - [ ] Allow HTTPS (port 443)
  - [ ] Allow SSH (port 22) - from your IP only
  - [ ] Allow internal (ports 5432, 6379)

### Networking

- [ ] External static IP assigned to VM
- [ ] VM IP address noted: `__________________`
- [ ] DNS records updated (if using custom domain)
- [ ] Security group/firewall configured

## Local Machine Preparation

### SSH Setup

- [ ] SSH key pair generated: `ssh-keygen -t rsa -b 4096`
- [ ] SSH key added to GCP VM authorized_keys
- [ ] SSH connection tested: `ssh -i ~/.ssh/id_rsa ubuntu@VM_IP`
- [ ] SSH key path noted: `__________________`

### Git Configuration

- [ ] Git installed locally
- [ ] GitHub credentials configured (SSH or HTTPS)
- [ ] SSH key added to GitHub (if using SSH)
- [ ] Test push/pull working

### Docker Setup (Local)

- [ ] Docker installed and running
- [ ] Docker Compose installed
- [ ] Docker daemon accessible without sudo (on Linux)
- [ ] Test: `docker run hello-world` ✅

### Tools

- [ ] curl/wget available for health checks
- [ ] openssl available (for certificate generation)
- [ ] jq or similar JSON parser (optional)

## Remote VM Preparation

### OS Setup

- [ ] VM booted and accessible via SSH
- [ ] System updated: `sudo apt-get update && sudo apt-get upgrade`
- [ ] Firewall configured (ufw or cloud firewall)

### Docker Setup (Remote)

- [ ] Docker installed: `curl -fsSL https://get.docker.com -o get-docker.sh && sudo sh get-docker.sh`
- [ ] Docker Compose installed: `sudo curl -L https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m) -o /usr/local/bin/docker-compose && sudo chmod +x /usr/local/bin/docker-compose`
- [ ] Current user added to docker group: `sudo usermod -aG docker $USER`
- [ ] Docker daemon running: `sudo systemctl status docker`

### Git Setup (Remote)

- [ ] Git installed: `sudo apt-get install git`
- [ ] Directory created: `sudo mkdir -p /opt/face-recognition`
- [ ] Permissions set: `sudo chown $USER:$USER /opt/face-recognition`

### SSL Certificates

- [ ] SSL certificates obtained (Let's Encrypt or CA-signed)
- [ ] cert.pem path: `__________________`
- [ ] key.pem path: `__________________`
- [ ] Certificates uploaded to remote: `./ssl/`

## Application Configuration

### Environment Variables

- [ ] .env.production created with all required variables
- [ ] FLASK_ENV=production
- [ ] SECRET_KEY generated: `openssl rand -hex 32`
- [ ] DB_PASSWORD set to strong value
- [ ] REDIS_PORT verified: 6379
- [ ] BACKEND_PORT set: 8080
- [ ] All sensitive values reviewed and secured

### Secrets

- [ ] No secrets stored in code
- [ ] No credentials in GitHub commits
- [ ] .env files ignored by git
- [ ] ssl/ directory ignored by git

### Database

- [ ] PostgreSQL connection string verified
- [ ] Database user created with correct permissions
- [ ] Initial schema created (migrations ready)
- [ ] Database backup location configured

### Redis

- [ ] Redis persistence enabled (AOF)
- [ ] Memory limits set (maxmemory 512MB)
- [ ] Eviction policy set (allkeys-lru)

## Deployment Artifacts

### Docker Images

- [ ] Dockerfile.cloud reviewed
- [ ] requirements-cloud.txt verified (no InsightFace)
- [ ] Base image current: `python:3.10-slim`
- [ ] Image size acceptable

### Docker Compose

- [ ] docker-compose.prod.yml complete
- [ ] All services defined:
  - [ ] PostgreSQL
  - [ ] Redis
  - [ ] Backend (Flask)
  - [ ] Nginx (reverse proxy)
- [ ] Health checks configured
- [ ] Volumes and networks defined
- [ ] Restart policies set

### Nginx Configuration

- [ ] nginx.conf complete and validated
- [ ] SSL/TLS configuration correct
- [ ] Security headers set
- [ ] CORS settings appropriate
- [ ] Upstream backend configured

### Deployment Scripts

- [ ] deploy-ssh.sh created and executable
- [ ] deploy-ssh.bat created (Windows)
- [ ] Scripts tested locally (dry-run if possible)
- [ ] Script permissions: `chmod +x deploy-ssh.sh`

## Security Review

### Application Security

- [ ] DEBUG=False in production
- [ ] SESSION_COOKIE_SECURE=True
- [ ] SESSION_COOKIE_SAMESITE=Strict
- [ ] CORS origins restricted
- [ ] SQL injection protections in place
- [ ] Input validation implemented

### Infrastructure Security

- [ ] SSH key-based auth only (no passwords)
- [ ] Firewall rules restrictive
- [ ] Only necessary ports open
- [ ] DDoS protection considered
- [ ] SSL/TLS enforced (HTTP → HTTPS redirect)
- [ ] Security headers configured

### Credential Management

- [ ] No hardcoded secrets in code
- [ ] Environment variables used for secrets
- [ ] Secrets not in logs
- [ ] Database passwords strong (12+ chars)
- [ ] SECRET_KEY unique and complex

## Testing Checklist

### Pre-Deployment Testing

- [ ] Docker Compose builds successfully
- [ ] Containers start without errors
- [ ] Health endpoints respond
- [ ] Database migrations run successfully
- [ ] Logs are readable and meaningful
- [ ] No hardcoded localhost references

### API Testing

- [ ] GET /api/health returns 200
- [ ] GET /api/embeddings/status works
- [ ] POST /api/attendance/recognize works
- [ ] Error handling appropriate
- [ ] Rate limiting configured

### Database Testing

- [ ] PostgreSQL container healthy
- [ ] Tables created by migrations
- [ ] Connection pooling working
- [ ] Backups can be created

### Cache Testing

- [ ] Redis container healthy
- [ ] HNSW index created
- [ ] Vector search working
- [ ] Cache persistence enabled

### Reverse Proxy Testing

- [ ] Nginx serving content
- [ ] SSL certificates valid
- [ ] API requests proxied correctly
- [ ] Static files served
- [ ] Compression enabled

## Deployment

### Pre-Deployment

- [ ] All checklist items above completed ✅
- [ ] Code committed to GitHub
- [ ] Remote VM ready and tested
- [ ] SSH access verified
- [ ] Backup of current production (if upgrading)

### Deployment Commands

```bash
# On local machine:
bash deploy-ssh.sh ubuntu REMOTE_IP https://github.com/you/repo.git

# Or on Windows:
deploy-ssh.bat ubuntu REMOTE_IP https://github.com/you/repo.git
```

### Post-Deployment

- [ ] SSH into remote and verify: `docker-compose -f docker-compose.prod.yml ps`
- [ ] All containers running
- [ ] Check logs: `docker-compose -f docker-compose.prod.yml logs`
- [ ] Test API endpoint: `curl http://REMOTE_IP:8080/api/health`
- [ ] Test web dashboard: `curl http://REMOTE_IP/`

## Edge Application Updates

- [ ] Update Edge_desk/config.py with cloud server IP/URL
- [ ] Test embedding sync from cloud
- [ ] Test attendance POST to cloud
- [ ] Verify cooldown logic working
- [ ] Test offline fallback

## Monitoring & Maintenance

### Logging

- [ ] Docker logs configured for rotation
- [ ] Log levels appropriate
- [ ] Important events are logged
- [ ] Sensitive data NOT logged

### Monitoring

- [ ] Health checks configured
- [ ] Alert email addresses set
- [ ] Monitoring dashboard created (optional)
- [ ] Log aggregation setup (optional)

### Backups

- [ ] Database backup strategy documented
- [ ] Backup script created
- [ ] Backup retention policy set
- [ ] Test restore procedure

### Maintenance Plan

- [ ] Security update schedule
- [ ] Dependency update plan
- [ ] Rollback procedure documented
- [ ] Incident response plan created

## Sign-Off

- [ ] **Deployed By**: `__________________` Date: `__________________`
- [ ] **Reviewed By**: `__________________` Date: `__________________`
- [ ] **Approved For Production**: YES / NO
- [ ] **Notes**: `________________________________________________`

---

## Quick Start Command

Once all checks pass:

```bash
# Linux/macOS
bash deploy-ssh.sh ubuntu YOUR_VM_IP https://github.com/yourusername/face-recognition.git

# Windows (PowerShell)
.\deploy-ssh.bat ubuntu YOUR_VM_IP https://github.com/yourusername/face-recognition.git
```

## Emergency Contacts

- GCP Support: https://cloud.google.com/support
- Docker Issues: https://forums.docker.com
- PostgreSQL Help: https://www.postgresql.org/support
- Nginx Help: https://nginx.org/en/support.html
