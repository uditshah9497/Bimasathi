# Deploying Bima Saathi to Google Cloud Run

Cloud Run natively supports WebSockets (`/ws/call`) and serves both the FastAPI backend and the built React SPA (`frontend/dist`) from a single container.

## Recommended Region
Deploy to `asia-south1` (Mumbai) or `asia-south2` (Delhi) for lowest audio RTT to Tier-2 / Tier-3 callers in India.

## 1. Store Gemini API Key in Secret Manager
```bash
gcloud secrets create bima-saathi-gemini-key --replication-policy="automatic"
printf "%s" "YOUR_GEMINI_API_KEY" | gcloud secrets versions add bima-saathi-gemini-key --data-file=-
```

## 2. Build & Push Container
```bash
gcloud builds submit --tag asia-south1-docker.pkg.dev/YOUR_PROJECT/bima-saathi/app:latest
```

## 3. Deploy with WebSocket Support & Min-Instances=1
```bash
gcloud run deploy bima-saathi \
  --image asia-south1-docker.pkg.dev/YOUR_PROJECT/bima-saathi/app:latest \
  --region asia-south1 \
  --platform managed \
  --allow-unauthenticated \
  --min-instances 1 \
  --max-instances 3 \
  --timeout 900 \
  --session-affinity \
  --set-secrets "GEMINI_API_KEY=bima-saathi-gemini-key:latest" \
  --set-env-vars "GEMINI_LIVE_MODEL=gemini-2.5-flash-native-audio-preview-12-2025,GEMINI_TEXT_MODEL=gemini-3.5-flash-lite,GEMINI_EMBED_MODEL=gemini-embedding-001"
```

## Vertex AI Alternative
Instead of `GEMINI_API_KEY`, grant `roles/aiplatform.user` to the Cloud Run service account and set:
`GOOGLE_GENAI_USE_VERTEXAI=true`, `GOOGLE_CLOUD_PROJECT=YOUR_PROJECT`, `GOOGLE_CLOUD_LOCATION=asia-south1`.
