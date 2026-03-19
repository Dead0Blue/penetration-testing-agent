"""
FastAPI Web API Wrapper for Penetration Testing AI Agent

This provides a REST API for triggering scans and retrieving results.
Designed for Vercel deployment with timeout limitations in mind.

Limitations on Vercel:
- Hobby: 10s timeout
- Pro: 60s timeout
- Background jobs not supported in serverless
- Subprocess execution (nmap) may be restricted
"""

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pentest_ai.agent import PentestAgent
from pentest_ai.tools.dns_recon import dns_recon
from pentest_ai.tools.http_metadata import fetch_http_metadata
from pentest_ai.tools.port_scan import fast_port_scan

# Initialize FastAPI app
app = FastAPI(
    title="Penetration Testing AI Agent API",
    description="REST API for automated penetration testing reconnaissance",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job store (resets on deploy - use Redis in production)
JOBS: Dict[str, dict] = {}

# Job storage file (for persistence between requests in serverless)
JOBS_FILE = Path("/tmp/jobs.json") if os.getenv("VERCEL") else Path("jobs.json")


# Pydantic models
class ScanRequest(BaseModel):
    target: str = Field(..., description="Hostname or IP to scan", example="example.com")
    notes: str = Field("", description="Optional engagement notes")
    enable_port_scan: bool = Field(True, description="Enable TCP port scanning")
    enable_dns: bool = Field(True, description="Enable DNS reconnaissance")
    enable_http: bool = Field(True, description="Enable HTTP metadata collection")
    enable_ai_report: bool = Field(False, description="Generate AI report (requires OPENAI_API_KEY)")


class ScanResponse(BaseModel):
    job_id: str
    status: str
    message: str
    target: str
    created_at: str


class JobStatus(BaseModel):
    job_id: str
    status: str  # pending, running, completed, failed
    target: str
    created_at: str
    completed_at: Optional[str] = None
    error: Optional[str] = None
    results: Optional[dict] = None


# Helper functions
def _load_jobs():
    """Load jobs from file storage."""
    global JOBS
    if JOBS_FILE.exists():
        try:
            with open(JOBS_FILE, "r") as f:
                JOBS = json.load(f)
        except:
            JOBS = {}
    return JOBS


def _save_jobs():
    """Save jobs to file storage."""
    try:
        with open(JOBS_FILE, "w") as f:
            json.dump(JOBS, f, default=str, indent=2)
    except Exception as e:
        print(f"Error saving jobs: {e}")


def _run_scan_job(job_id: str, request: ScanRequest):
    """Background task to run scan (if supported by platform)."""
    try:
        _load_jobs()
        
        # Update job status
        JOBS[job_id]["status"] = "running"
        JOBS[job_id]["started_at"] = datetime.now().isoformat()
        _save_jobs()
        
        results = {}
        
        # DNS Recon
        if request.enable_dns:
            results["dns"] = dns_recon(request.target)
        
        # Port Scan
        if request.enable_port_scan:
            results["ports"] = fast_port_scan(request.target)
        
        # HTTP Metadata
        if request.enable_http:
            results["http"] = fetch_http_metadata(request.target)
        
        # AI Report (requires OpenAI API key)
        if request.enable_ai_report:
            try:
                agent = PentestAgent(target=request.target, scope_notes=request.notes)
                # Create findings from recon data
                findings = []
                if "dns" in results:
                    from pentest_ai.agent import Finding
                    findings.append(Finding(
                        name="DNS Recon",
                        description="DNS resolution results",
                        category="Recon",
                        severity="info",
                        data=results["dns"]
                    ))
                if "ports" in results:
                    from pentest_ai.agent import Finding
                    findings.append(Finding(
                        name="Port Scan",
                        description="Open ports discovered",
                        category="Network",
                        severity="info",
                        data=results["ports"]
                    ))
                
                if findings:
                    results["ai_report"] = agent.generate_report(findings)
            except Exception as e:
                results["ai_report_error"] = str(e)
        
        # Update job with results
        JOBS[job_id]["status"] = "completed"
        JOBS[job_id]["completed_at"] = datetime.now().isoformat()
        JOBS[job_id]["results"] = results
        _save_jobs()
        
    except Exception as e:
        JOBS[job_id]["status"] = "failed"
        JOBS[job_id]["error"] = str(e)
        JOBS[job_id]["completed_at"] = datetime.now().isoformat()
        _save_jobs()


# API Endpoints
@app.get("/")
async def root():
    """API info and health check."""
    return {
        "name": "Penetration Testing AI Agent API",
        "version": "1.0.0",
        "endpoints": {
            "POST /scan": "Start a new scan",
            "GET /jobs/{job_id}": "Get job status and results",
            "GET /jobs": "List all jobs",
            "GET /docs": "API documentation (Swagger UI)"
        },
        "limitations": {
            "vercel_timeout": "10-60 seconds depending on plan",
            "note": "For full scans with nmap, use VPS deployment instead"
        }
    }


@app.post("/scan", response_model=ScanResponse)
async def start_scan(request: ScanRequest, background_tasks: BackgroundTasks):
    """
    Start a new penetration testing scan.
    
    Returns immediately with a job ID. Use GET /jobs/{job_id} to check status.
    """
    # Load existing jobs
    _load_jobs()
    
    # Create new job
    job_id = str(uuid.uuid4())[:8]
    created_at = datetime.now().isoformat()
    
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "pending",
        "target": request.target,
        "notes": request.notes,
        "created_at": created_at,
        "request": request.dict()
    }
    _save_jobs()
    
    # Start background task (may not work on Vercel serverless)
    # On Vercel, the scan will run synchronously or not at all
    background_tasks.add_task(_run_scan_job, job_id, request)
    
    return ScanResponse(
        job_id=job_id,
        status="pending",
        message="Scan started. Use GET /jobs/{job_id} to check status.",
        target=request.target,
        created_at=created_at
    )


@app.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job(job_id: str):
    """Get job status and results."""
    _load_jobs()
    
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = JOBS[job_id]
    return JobStatus(
        job_id=job_id,
        status=job.get("status", "unknown"),
        target=job.get("target", ""),
        created_at=job.get("created_at", ""),
        completed_at=job.get("completed_at"),
        error=job.get("error"),
        results=job.get("results")
    )


@app.get("/jobs")
async def list_jobs():
    """List all jobs (returns job IDs and basic info only)."""
    _load_jobs()
    
    jobs_list = []
    for job_id, job in JOBS.items():
        jobs_list.append({
            "job_id": job_id,
            "status": job.get("status"),
            "target": job.get("target"),
            "created_at": job.get("created_at")
        })
    
    # Sort by created_at descending
    jobs_list.sort(key=lambda x: x["created_at"], reverse=True)
    
    return {"jobs": jobs_list, "total": len(jobs_list)}


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "jobs_in_memory": len(JOBS)
    }
