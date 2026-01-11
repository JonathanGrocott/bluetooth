# Google Cloud Run Deployment Guide

## Prerequisites

1. **Google Cloud Account** with billing enabled
2. **gcloud CLI** installed and configured
3. **Docker** installed locally
4. **OpenAI API Key**

## Initial Setup

### 1. Install Google Cloud CLI

```bash
# macOS
brew install --cask google-cloud-sdk

# Or download from: https://cloud.google.com/sdk/docs/install
```

### 2. Authenticate and Configure

```bash
# Login to Google Cloud
gcloud auth login

# Set your project (replace with your project ID)
gcloud config set project YOUR-PROJECT-ID

# Configure Docker to use gcloud credentials
gcloud auth configure-docker
```

### 3. Enable Required APIs

```bash
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
```

## Build and Deploy

### Option 1: Using the Deployment Script (Recommended)

```bash
# Set environment variables
export GOOGLE_CLOUD_PROJECT="your-project-id"
export REGION="us-central1"
export OPENAI_API_KEY="your-openai-api-key"

# Run deployment script
./deploy-cloud-run.sh
```

### Option 2: Manual Deployment

```bash
# 1. Build Docker image
docker build -t gcr.io/YOUR-PROJECT-ID/bluetooth-rag .

# 2. Push to Google Container Registry
docker push gcr.io/YOUR-PROJECT-ID/bluetooth-rag

# 3. Deploy to Cloud Run
gcloud run deploy bluetooth-rag \
  --image gcr.io/YOUR-PROJECT-ID/bluetooth-rag \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --set-env-vars "OPENAI_API_KEY=your-key-here"
```

## Using Secret Manager (Recommended for API Keys)

Instead of passing the API key directly, use Google Secret Manager:

```bash
# 1. Enable Secret Manager API
gcloud services enable secretmanager.googleapis.com

# 2. Create secret
echo -n "your-openai-api-key" | gcloud secrets create openai-api-key --data-file=-

# 3. Grant Cloud Run access to the secret
gcloud secrets add-iam-policy-binding openai-api-key \
  --member="serviceAccount:YOUR-PROJECT-NUMBER-compute@developer.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

# 4. Deploy with secret reference
gcloud run deploy bluetooth-rag \
  --image gcr.io/YOUR-PROJECT-ID/bluetooth-rag \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --timeout 300 \
  --set-secrets="OPENAI_API_KEY=openai-api-key:latest"
```

## Configuration

### Resource Limits

The default configuration uses:
- **CPU**: 2 vCPUs
- **Memory**: 2 GB
- **Timeout**: 300 seconds (5 minutes)
- **Max Instances**: 10
- **Min Instances**: 0 (scales to zero)

Adjust in `deploy-cloud-run.sh` or deployment command as needed.

### Environment Variables

Required:
- `OPENAI_API_KEY` - Your OpenAI API key

Optional:
- `PORT` - Automatically set by Cloud Run (8080)

## Testing Locally with Docker

Before deploying, test the container locally:

```bash
# Build the image
docker build -t bluetooth-rag-local .

# Run locally
docker run -p 8080:8080 \
  -e OPENAI_API_KEY="your-key-here" \
  bluetooth-rag-local

# Open browser to http://localhost:8080
```

## Continuous Deployment (Optional)

### Using Cloud Build

Create `cloudbuild.yaml`:

```yaml
steps:
  # Build the container image
  - name: 'gcr.io/cloud-builders/docker'
    args: ['build', '-t', 'gcr.io/$PROJECT_ID/bluetooth-rag', '.']
  
  # Push to Container Registry
  - name: 'gcr.io/cloud-builders/docker'
    args: ['push', 'gcr.io/$PROJECT_ID/bluetooth-rag']
  
  # Deploy to Cloud Run
  - name: 'gcr.io/google.com/cloudsdktool/cloud-sdk'
    entrypoint: gcloud
    args:
      - 'run'
      - 'deploy'
      - 'bluetooth-rag'
      - '--image'
      - 'gcr.io/$PROJECT_ID/bluetooth-rag'
      - '--region'
      - 'us-central1'
      - '--platform'
      - 'managed'
      - '--allow-unauthenticated'

images:
  - 'gcr.io/$PROJECT_ID/bluetooth-rag'
```

Connect to GitHub for automatic deployments on push.

## Monitoring and Logs

### View Logs

```bash
# Recent logs
gcloud run logs read bluetooth-rag --limit 50

# Tail logs in real-time
gcloud run logs tail bluetooth-rag
```

### View in Console

https://console.cloud.google.com/run

## Cost Estimation

Cloud Run pricing (as of 2026):
- **CPU**: $0.00002400/vCPU-second
- **Memory**: $0.00000250/GB-second
- **Requests**: $0.40/million requests
- **Free tier**: 2 million requests/month

Example monthly cost for moderate usage:
- 10,000 requests/month
- 2s average request time
- 2 vCPU, 2GB memory
- **Estimated**: ~$5-10/month

## Troubleshooting

### Container won't start

```bash
# Check logs
gcloud run logs read bluetooth-rag --limit 100

# Test locally with Docker first
docker run -p 8080:8080 -e OPENAI_API_KEY="test" bluetooth-rag-local
```

### Out of memory

Increase memory in deployment:
```bash
--memory 4Gi
```

### Timeout errors

Increase timeout:
```bash
--timeout 600  # 10 minutes max
```

### ChromaDB data not persisting

Cloud Run is stateless. ChromaDB is included in the container image (from `data/chroma/`).
To update the index, rebuild and redeploy the container.

## Updating the Deployment

When you make changes:

```bash
# Rebuild and redeploy
./deploy-cloud-run.sh

# Or manually
docker build -t gcr.io/YOUR-PROJECT-ID/bluetooth-rag .
docker push gcr.io/YOUR-PROJECT-ID/bluetooth-rag
gcloud run deploy bluetooth-rag --image gcr.io/YOUR-PROJECT-ID/bluetooth-rag
```

## Custom Domain (Optional)

```bash
# Map custom domain
gcloud run domain-mappings create \
  --service bluetooth-rag \
  --domain your-domain.com \
  --region us-central1
```

Follow DNS instructions provided.

## Security

### Authentication

To require authentication:

```bash
# Remove --allow-unauthenticated flag
gcloud run deploy bluetooth-rag \
  --image gcr.io/YOUR-PROJECT-ID/bluetooth-rag \
  --no-allow-unauthenticated

# Access with:
curl -H "Authorization: Bearer $(gcloud auth print-identity-token)" \
  https://your-service-url.run.app
```

### Rate Limiting

Consider adding rate limiting in the FastAPI app or using Cloud Armor for DDoS protection.
