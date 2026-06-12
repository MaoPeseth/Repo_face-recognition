# Google Cloud Deployment Guide

# Face Recognition Backend (Flask API + PostgreSQL + Redis)

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **gcloud CLI** installed and authenticated
3. **Docker** installed locally
4. **Project ID**: Note your GCP project ID

```bash
gcloud config get-value project
# or set it:
gcloud config set project PROJECT_ID
```

---

## Step 1: Enable Required APIs

```bash
gcloud services enable \
  cloud-run.googleapis.com \
  artifactregistry.googleapis.com \
  sql-component.googleapis.com \
  sqladmin.googleapis.com \
  redis.googleapis.com \
  compute.googleapis.com \
  containerregistry.googleapis.com \
  cloudkms.googleapis.com \
  secretmanager.googleapis.com \
  logging.googleapis.com \
  monitoring.googleapis.com
```

---

## Step 2: Set Environment Variables

```bash
export PROJECT_ID=$(gcloud config get-value project)
export REGION="us-central1"  # or your preferred region (asia-southeast1 for Singapore)
export APP_NAME="face-recognition-api"
export INSTANCE_NAME="face-recognition-db"
export REDIS_NAME="face-recognition-cache"
```

---

## Step 3: Create Cloud SQL PostgreSQL Instance

```bash
# Create PostgreSQL 15 instance
gcloud sql instances create $INSTANCE_NAME \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=$REGION \
  --storage-type=PD_SSD \
  --storage-capacity=10GB \
  --backup-start-time=03:00 \
  --enable-bin-log

# Wait for instance to be ready (1-2 minutes)
gcloud sql instances describe $INSTANCE_NAME --region=$REGION

# Get the private IP (for Cloud Run connection)
gcloud sql instances describe $INSTANCE_NAME \
  --region=$REGION \
  --format="value(ipAddresses[0].ipAddress)"
```

### Create Database and User

```bash
# Create database
gcloud sql databases create face_recognition \
  --instance=$INSTANCE_NAME \
  --region=$REGION

# Create database user
gcloud sql users create flaskuser \
  --instance=$INSTANCE_NAME \
  --password

# Test connection from local machine
# Set INSTANCE_IP=<ip from above>
gcloud sql connect $INSTANCE_NAME \
  --user=flaskuser \
  --database=face_recognition
```

---

## Step 4: Create Cloud Memorystore (Redis)

```bash
# Create Redis 7 instance
gcloud redis instances create $REDIS_NAME \
  --size=1 \
  --region=$REGION \
  --redis-version=7.0 \
  --display-name="Face Recognition Vector Cache"

# Get Redis host and port
gcloud redis instances describe $REDIS_NAME \
  --region=$REGION \
  --format="value(host,port)"
```

---

## Step 5: Create Secrets in Secret Manager

```bash
# Flask SECRET_KEY (generate a strong random string)
openssl rand -hex 32 > /tmp/flask-secret.txt
gcloud secrets create flask-secret-key \
  --data-file=/tmp/flask-secret.txt

# Database credentials
echo -n "flaskuser" | gcloud secrets create db-user --data-file=-
echo -n "YOUR_PASSWORD_HERE" | gcloud secrets create db-password --data-file=-

# Cloud SQL Instance connection name
echo -n "$PROJECT_ID:$REGION:$INSTANCE_NAME" | gcloud secrets create cloudsql-connection-name --data-file=-

# Redis credentials (if using password)
gcloud redis instances describe $REDIS_NAME --region=$REGION --format="value(host)" > /tmp/redis-host.txt
gcloud secrets create redis-host --data-file=/tmp/redis-host.txt
```

---

## Step 6: Create Service Account

```bash
# Create service account
gcloud iam service-accounts create face-recognition-api \
  --display-name="Face Recognition API Service Account"

# Grant Cloud SQL Client role
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:face-recognition-api@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/cloudsql.client

# Grant Secret Manager access
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:face-recognition-api@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor

# Grant Cloud Logging
gcloud projects add-iam-policy-binding $PROJECT_ID \
  --member=serviceAccount:face-recognition-api@$PROJECT_ID.iam.gserviceaccount.com \
  --role=roles/logging.logWriter
```

---

## Step 7: Build and Push Docker Image

```bash
# Configure Docker to authenticate with Google Container Registry
gcloud auth configure-docker

# Build Docker image
cd Face_recognition/Back\ end/
docker build -f Dockerfile.cloud -t gcr.io/$PROJECT_ID/$APP_NAME:latest .

# Push to Google Container Registry
docker push gcr.io/$PROJECT_ID/$APP_NAME:latest

# Verify
gcloud container images list --repository=gcr.io/$PROJECT_ID
```

---

## Step 8: Create .env File for Local Testing

Create `.env` in `Face_recognition/Back end/`:

```env
# Production Mode
FLASK_ENV=production
SECRET_KEY=your-secret-from-secret-manager

# Database (from Cloud SQL)
DB_HOST=your-cloudsql-private-ip
DB_PORT=5432
DB_NAME=face_recognition
DB_USER=flaskuser
DB_PASSWORD=your-password

# Redis (from Cloud Memorystore)
REDIS_HOST=your-redis-ip
REDIS_PORT=6379

# Settings
SIMILARITY_THRESHOLD=0.40
LATE_GRACE_MINUTES=15

# Security
SESSION_COOKIE_SECURE=true
SESSION_COOKIE_SAMESITE=Strict
```

---

## Step 9: Run Database Migrations

### Option A: Local Migration (with Cloud SQL Proxy)

```bash
# Install Cloud SQL Proxy
# https://cloud.google.com/sql/docs/postgres/sql-proxy

# Start Cloud SQL Proxy
cloud_sql_proxy -instances=$PROJECT_ID:$REGION:$INSTANCE_NAME=tcp:5432 &

# Run migrations
cd Face_recognition/Back\ end/
python -m pip install -r requirements-cloud.txt
python -m flask db upgrade

# Stop proxy
kill %1
```

### Option B: From Cloud Run (one-time job)

```bash
# Create a temporary Cloud Run job for migrations
gcloud run jobs create $APP_NAME-migration \
  --image=gcr.io/$PROJECT_ID/$APP_NAME:latest \
  --command=flask \
  --args="db,upgrade" \
  --region=$REGION \
  --service-account=face-recognition-api@$PROJECT_ID.iam.gserviceaccount.com \
  --set-cloudsql-instances=$PROJECT_ID:$REGION:$INSTANCE_NAME

# Execute the migration job
gcloud run jobs execute $APP_NAME-migration --region=$REGION
```

---

## Step 10: Deploy to Cloud Run

```bash
gcloud run deploy $APP_NAME \
  --image=gcr.io/$PROJECT_ID/$APP_NAME:latest \
  --region=$REGION \
  --platform=managed \
  --service-account=face-recognition-api@$PROJECT_ID.iam.gserviceaccount.com \
  --add-cloudsql-instances=$PROJECT_ID:$REGION:$INSTANCE_NAME \
  --memory=512Mi \
  --cpu=1 \
  --timeout=120 \
  --max-instances=10 \
  --min-instances=1 \
  --allow-unauthenticated \
  --set-env-vars=FLASK_ENV=production \
  --set-secrets=DB_PASSWORD=db-password:latest,FLASK_SECRET_KEY=flask-secret-key:latest,REDIS_HOST=redis-host:latest

# Get the service URL
gcloud run services describe $APP_NAME \
  --region=$REGION \
  --format="value(status.url)"
```

---

## Step 11: Configure HTTPS and Domain

```bash
# Use Google Cloud Load Balancer for SSL/custom domain
# Or use Cloud Run's managed HTTPS (automatically enabled)

# If using custom domain:
gcloud run services update-traffic $APP_NAME \
  --to-revisions=LATEST=100 \
  --region=$REGION

# Setup custom domain in Cloud Run console
# https://console.cloud.google.com/run
```

---

## Step 12: Update Edge App Configuration

Update `Edge_desk/config.py`:

```python
FLASK_BASE_URL = "https://face-recognition-api-xxxxx.a.run.app"  # Your Cloud Run URL
```

---

## Step 13: Monitoring and Logs

```bash
# View logs
gcloud run logs read $APP_NAME --region=$REGION --limit=50

# Real-time logs
gcloud run logs read $APP_NAME --region=$REGION --follow

# View metrics
# https://console.cloud.google.com/run/detail/$REGION/$APP_NAME/metrics
```

---

## Step 14: Test the Deployment

```bash
# Test health endpoint
curl https://face-recognition-api-xxxxx.a.run.app/api/health

# Test embedding status
curl https://face-recognition-api-xxxxx.a.run.app/api/embeddings/status

# Test login (from dashboard)
# Open https://face-recognition-api-xxxxx.a.run.app in browser
```

---

## Rollback Procedure

```bash
# View previous revisions
gcloud run revisions list --service=$APP_NAME --region=$REGION

# Rollback to previous version
gcloud run services update-traffic $APP_NAME \
  --to-revisions=PREVIOUS=100 \
  --region=$REGION
```

---

## Cost Optimization

| Component               | Cost                    | Notes                               |
| ----------------------- | ----------------------- | ----------------------------------- |
| Cloud SQL (db-f1-micro) | ~$9/month               | Free tier: 1 instance × 30 days     |
| Cloud Memorystore (1GB) | ~$8/month               | Basic tier                          |
| Cloud Run               | ~$0.40/million requests | Always-free tier: 2M requests/month |
| **Total**               | **~$15-20/month**       | Very affordable for school system   |

---

## Troubleshooting

### Database Connection Error

```bash
# Check Cloud SQL instance status
gcloud sql instances describe $INSTANCE_NAME --region=$REGION

# Verify network connectivity
gcloud compute ssh <instance-name> --zone=$REGION-a -- \
  gcloud sql connect $INSTANCE_NAME --user=flaskuser
```

### Redis Connection Error

```bash
# Check Redis instance
gcloud redis instances describe $REDIS_NAME --region=$REGION

# Test connectivity (from Cloud Run)
gcloud run revisions describe <revision-id> --service=$APP_NAME --region=$REGION
```

### Container Fails to Start

```bash
# Check logs
gcloud run logs read $APP_NAME --region=$REGION --limit=100

# Build and push image again
docker build -f Dockerfile.cloud -t gcr.io/$PROJECT_ID/$APP_NAME:latest .
docker push gcr.io/$PROJECT_ID/$APP_NAME:latest
gcloud run deploy $APP_NAME --image=gcr.io/$PROJECT_ID/$APP_NAME:latest --region=$REGION
```

---

## Next Steps

1. ✅ Deploy backend to Cloud Run
2. ⏭️ Update Frontend to use cloud API URL
3. ⏭️ Configure SSL certificate
4. ⏭️ Set up monitoring alerts
5. ⏭️ Create backup schedule for PostgreSQL
6. ⏭️ Update Edge App to sync from cloud
