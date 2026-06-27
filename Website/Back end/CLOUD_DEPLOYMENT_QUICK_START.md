# Cloud Deployment Quick Reference

## Files Created for Google Cloud Deployment

All files are located in `Face_recognition/Back end/`:

### 1. **requirements-cloud.txt** ✅

- Removes InsightFace, YOLO, OpenCV (edge-only libraries)
- Adds Google Cloud logging & secret manager libraries
- Use for Cloud Run/App Engine deployment

### 2. **Dockerfile.cloud** ✅

- Production-ready Docker image for Cloud Run
- Runs Gunicorn (4 workers) on port 8080
- Minimal base image (Python 3.10-slim)
- Non-root user for security

### 3. **app.yaml** ✅

- Google App Engine configuration (alternative to Cloud Run)
- Auto-scaling settings (1-10 instances)
- Cheaper option for consistent traffic

### 4. **cloud-run-service.yaml** ✅

- Kubernetes-style Cloud Run service definition
- Includes Cloud SQL Proxy sidecar
- Environment variables from Secret Manager
- Health checks (liveness & readiness probes)

### 5. **deploy.sh** ✅

- Bash script to automate entire deployment
- For Linux/macOS users
- Handles APIs, Service Account, Secrets, Docker, Cloud Run

### 6. **deploy.bat** ✅

- Windows batch script version
- Same functionality as deploy.sh
- For Windows PowerShell users

### 7. **.env.cloud.example** ✅

- Template for cloud environment variables
- Shows all configurable settings
- Use with Secret Manager in production

### 8. **GOOGLE_CLOUD_DEPLOYMENT.md** ✅

- Complete step-by-step deployment guide
- 14 detailed steps with commands
- Troubleshooting section
- Cost breakdown

---

## Quick Start (Fastest Path)

### Option A: Automated Deployment (Recommended)

```bash
# Linux/macOS
cd Face_recognition/Back\ end/
bash deploy.sh my-gcp-project us-central1

# Windows (PowerShell)
cd Face_recognition/Back end
.\deploy.bat my-gcp-project us-central1
```

**What it does:**

- ✅ Enables Google Cloud APIs
- ✅ Creates Service Account with proper IAM roles
- ✅ Generates Flask SECRET_KEY in Secret Manager
- ✅ Builds Docker image
- ✅ Pushes to Google Container Registry
- ✅ Deploys to Cloud Run (with 512MB, 1 CPU)

**Remaining manual steps:**

1. Create Cloud SQL PostgreSQL instance
2. Create Cloud Memorystore Redis instance
3. Add database credentials to Secret Manager
4. Run database migrations
5. Update Edge App config with Cloud Run URL

---

### Option B: Manual Step-by-Step

Follow `GOOGLE_CLOUD_DEPLOYMENT.md` sections in order:

1. Step 1-2: Set up GCP project
2. Step 3-4: Create Cloud SQL
3. Step 5-6: Create Redis
4. Step 7: Deploy to Cloud Run
5. Step 8+: Testing & monitoring

---

## Environment Variables for Cloud

Create secrets in Google Cloud Secret Manager:

```bash
# Core secrets
gcloud secrets create flask-secret-key --data-file=<(openssl rand -hex 32)
gcloud secrets create db-user --data-file=<(echo -n "flaskuser")
gcloud secrets create db-password --data-file=<(echo -n "YOUR_PASSWORD")

# Cloud SQL instance name
gcloud secrets create cloudsql-connection-name --data-file=<(echo -n "PROJECT_ID:REGION:INSTANCE_NAME")

# Redis host
gcloud secrets create redis-host --data-file=<(gcloud redis instances describe INSTANCE --region=REGION --format="value(host)")
```

---

## Database Setup (After Cloud Run Deployment)

```bash
# Create Cloud SQL instance
gcloud sql instances create face-recognition-db \
  --database-version=POSTGRES_15 \
  --tier=db-f1-micro \
  --region=us-central1

# Create database and user
gcloud sql databases create face_recognition --instance=face-recognition-db
gcloud sql users create flaskuser --instance=face-recognition-db --password

# Run migrations (option 1: local with proxy)
cloud_sql_proxy -instances=PROJECT_ID:REGION:face-recognition-db=tcp:5432 &
python -m flask db upgrade
kill %1

# Run migrations (option 2: Cloud Run job)
gcloud run jobs create migration \
  --image=gcr.io/PROJECT_ID/face-recognition-api:latest \
  --command=flask --args="db,upgrade"
gcloud run jobs execute migration
```

---

## Redis Setup

```bash
# Create Cloud Memorystore instance
gcloud redis instances create face-recognition-cache \
  --size=1 \
  --region=us-central1

# Get connection details
gcloud redis instances describe face-recognition-cache \
  --region=us-central1 \
  --format="value(host,port)"
```

---

## Testing After Deployment

```bash
# Get Cloud Run service URL
SERVICE_URL=$(gcloud run services describe face-recognition-api \
  --region=us-central1 \
  --format="value(status.url)")

# Test health endpoint
curl $SERVICE_URL/api/health

# Test embedding status
curl $SERVICE_URL/api/embeddings/status

# View logs
gcloud run logs read face-recognition-api --limit=50

# Real-time logs
gcloud run logs read face-recognition-api --follow
```

---

## Update Edge App Configuration

Edit `Edge_desk/config.py`:

```python
# Change from localhost to Cloud Run URL
FLASK_BASE_URL = "https://face-recognition-api-xxxxx.a.run.app"
API_KEY = "your-api-key-if-configured"  # optional
```

Redeploy Edge app, embeddings will sync from cloud.

---

## Cost Estimate (Monthly)

| Service                 | Cost        | Notes                  |
| ----------------------- | ----------- | ---------------------- |
| Cloud SQL (f1-micro)    | ~$7         | Free tier available    |
| Cloud Memorystore (1GB) | ~$8         | Basic tier             |
| Cloud Run               | ~$0.40      | 2M free requests/month |
| Storage                 | <$1         | Minimal                |
| **Total**               | **~$15-20** | Very affordable!       |

---

## Troubleshooting

### Docker build fails

```bash
# Check if in correct directory
pwd  # Should be Face_recognition/Back end/

# Verify Dockerfile.cloud exists
ls -la Dockerfile.cloud

# Rebuild with verbose output
docker build -f Dockerfile.cloud -t gcr.io/PROJECT/face-recognition-api . --progress=plain
```

### Cloud Run deployment fails

```bash
# Check service account roles
gcloud projects get-iam-policy PROJECT_ID --flatten="bindings[].members" --format="table(bindings.role)" --filter="bindings.members:*@iam.gserviceaccount.com"

# Check Cloud Run logs
gcloud run logs read face-recognition-api --limit=100

# Redeploy with more verbose output
gcloud run deploy face-recognition-api \
  --image=gcr.io/PROJECT/face-recognition-api \
  --region=us-central1 \
  --debug
```

### Database connection error

```bash
# Check Cloud SQL instance is running
gcloud sql instances describe face-recognition-db --region=us-central1

# Test local connection (requires proxy)
cloud_sql_proxy -instances=PROJECT:REGION:INSTANCE &
psql -h 127.0.0.1 -U flaskuser -d face_recognition
```

### Redis connection error

```bash
# Check Redis instance
gcloud redis instances describe face-recognition-cache --region=us-central1

# Check network connectivity
gcloud compute networks list
gcloud compute firewall-rules list
```

---

## Next Phase: Production Hardening

After deployment is working:

1. ✅ Set up **Cloud Armor** for DDoS protection
2. ✅ Configure **Cloud CDN** for frontend caching
3. ✅ Set up **Cloud Monitoring** alerts
4. ✅ Enable **VPC Service Controls** for security
5. ✅ Configure **Cloud SQL backup schedule**
6. ✅ Set up **Cloud Load Balancer** for custom domain
7. ✅ Enable **Binary Authorization** for image signing

---

## Support

For issues or questions:

- Google Cloud Documentation: https://cloud.google.com/docs
- Cloud Run Quickstart: https://cloud.google.com/run/docs/quickstarts/build-and-deploy
- Cloud SQL Documentation: https://cloud.google.com/sql/docs
- Cloud Memorystore Redis: https://cloud.google.com/memorystore/docs/redis

---

**Status:** ✅ Ready for deployment!

Next step: Run `deploy.sh` or `deploy.bat` to start deployment.
