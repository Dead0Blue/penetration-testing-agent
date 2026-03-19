# Penetration Testing AI Agent - Docker Deployment
# 
# This Dockerfile creates a containerized environment for running the pentest AI agent.
# It includes all necessary dependencies including nmap for network scanning.

FROM python:3.11-slim

# Install system dependencies including nmap
RUN apt-get update && apt-get install -y \
    nmap \
    git \
    gcc \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt requirements-dev.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Install the package in editable mode
RUN pip install -e .

# Create directories for reports and sessions
RUN mkdir -p /app/reports /app/sessions

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Default command - shows help
CMD ["python", "main.py", "--help"]
