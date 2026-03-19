# Vercel Deployment Guide (Web API)

Deploy the Penetration Testing AI Agent as a REST API on Vercel.

**⚠️ Important Limitations:**
- **Timeout:** 10 seconds (Hobby) / 60 seconds (Pro) - not suitable for long scans
- **No subprocess:** nmap, gobuster, ffuf won't work
- **Stateless:** Jobs stored in temporary file (lost on redeploy)
- **Best for:** Quick DNS, port scan, HTTP metadata checks only

For full functionality, use [VPS deployment](DEPLOY.md) instead.

---

## Quick Deploy

### 1. Install Vercel CLI

```bash
npm i -g vercel
```

### 2. Configure Environment Variables

```bash
# Add your OpenAI API key to Vercel
vercel secrets add openai-api-key sk-your-key-here
```

### 3. Deploy

```bash
vercel --prod
```

---

## API Endpoints

### POST /scan

Start a new scan:

```bash
curl -X POST https://your-app.vercel.app/scan \
  -H "Content-Type: application/json" \
  -d '{
    "target": "example.com",
    "enable_dns": true,
    "enable_port_scan": true,
    "enable_http": true,
    "enable_ai_report": false
  }'
```

Response:
```json
{
  "job_id": "a1b2c3d4",
  "status": "pending",
  "message": "Scan started. Use GET /jobs/{job_id} to check status.",
  "target": "example.com",
  "created_at": "2024-01-15T10:30:00"
}
```

### GET /jobs/{job_id}

Check scan status:

```bash
curl https://your-app.vercel.app/jobs/a1b2c3d4
```

Response:
```json
{
  "job_id": "a1b2c3d4",
  "status": "completed",
  "target": "example.com",
  "created_at": "2024-01-15T10:30:00",
  "completed_at": "2024-01-15T10:30:05",
  "results": {
    "dns": { ... },
    "ports": { ... },
    "http": { ... }
  }
}
```

### GET /jobs

List all jobs:

```bash
curl https://your-app.vercel.app/jobs
```

### GET /health

Health check:

```bash
curl https://your-app.vercel.app/health
```

---

## Files for Vercel

- `api.py` - FastAPI application
- `vercel.json` - Vercel configuration
- `requirements-api.txt` - Python dependencies

---

## Alternative: Deploy via GitHub

1. Push code to GitHub
2. Connect repo to Vercel dashboard
3. Add environment variable: `OPENAI_API_KEY`
4. Deploy

---

## Important Notes

1. **Background tasks don't work** on Vercel serverless - scans run synchronously or not at all
2. **Job storage is temporary** - stored in `/tmp/jobs.json` (cleared on cold start)
3. **For production use**, add Redis or database for job persistence
4. **nmap won't work** - subprocess execution blocked in serverless environment
