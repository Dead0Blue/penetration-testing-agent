# VPS Deployment Guide for Penetration Testing AI Agent

This guide covers deploying the Pentest AI Agent to a VPS (Virtual Private Server) using Docker.

## Prerequisites

- VPS with Ubuntu 20.04/22.04 or Debian 11/12
- At least 2GB RAM (4GB recommended for larger scans)
- Docker and Docker Compose installed
- OpenAI API key

## Free VPS Options

### Recommended: Oracle Cloud Free Tier (Always Free)

**The best truly free option** for running this penetration testing tool.

**What you get (Always Free):**
- 4 ARM Ampere A1 Compute VMs (24GB RAM total, 4 OCPUs)
- OR 2 AMD-based VMs (1GB RAM each)
- 200GB block storage
- Full root access
- No credit card required after signup
- **Never expires** - truly always free

**Sign up:** https://www.oracle.com/cloud/free/

**Setup steps:**

1. Create Oracle Cloud account (requires credit card for verification, but won't be charged)

2. Launch an instance:
   - Go to Compute → Instances → Create Instance
   - Select "VM.Standard.A1.Flex" (ARM) for best free tier
   - Shape: 1 OCPU, 6GB RAM (within free tier limits)
   - Image: Ubuntu 22.04
   - Add SSH key (generate new or upload yours)

3. Configure networking:
   - Go to Networking → Virtual Cloud Networks
   - Add Ingress Rule for SSH (port 22) from your IP
   - Optional: Add Ingress Rules for ports 80/443 if testing web servers

4. Connect and deploy:
   ```bash
   ssh ubuntu@<instance-public-ip>
   
   # Run setup script
   curl -fsSL https://raw.githubusercontent.com/yourusername/pentest-ai/main/setup.sh | bash
   ```

**Oracle Cloud specific notes:**
- Instances may be reclaimed if idle for 7 days (just restart them)
- ARM instances perform better for the price (free!)
- Block storage is persistent

---

### Alternative Free Options

| Provider | What You Get | Limitations | Sign Up |
|----------|--------------|---------------|---------|
| **Google Cloud** | $300 credit for 90 days | Expires after 90 days | [Free Trial](https://cloud.google.com/free) |
| **AWS Free Tier** | 750 hrs/month for 12 months | Expires after 12 months | [Free Tier](https://aws.amazon.com/free/) |
| **Azure Free** | $200 credit for 30 days + 12 mo select services | Credit expires quickly | [Free Account](https://azure.microsoft.com/free/) |
| **GitHub Codespaces** | 120 core-hours/month | Not suitable for nmap scanning | [Codespaces](https://github.com/features/codespaces) |

**Warning:** Most "free tiers" are actually trials that expire. Oracle Cloud is the only major provider offering truly perpetual free VMs.

---

## Quick Start

### 1. Set up your VPS

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. Clone and configure

```bash
# Clone repository
git clone <your-repo-url>
cd penetration-testing-ai-agent

# Create environment file
cp .env.example .env
nano .env  # Edit with your API keys

# Create directories
mkdir -p reports sessions engagements
```

### 3. Configure environment variables

Edit `.env` file:

```env
# Required: OpenAI API Key
OPENAI_API_KEY=sk-your-api-key-here

# Optional: Model selection (default: gpt-4.1-mini)
OPENAI_MODEL=gpt-4.1-mini

# Optional: Custom OpenAI-compatible API endpoint
# OPENAI_BASE_URL=https://api.openai.com/v1
```

### 4. Build and run

```bash
# Build the Docker image
docker-compose build

# Run a scan
docker-compose run --rm pentest-ai python main.py --target example.com --notes "Test scan"

# Or run with custom engagement config
docker-compose run --rm pentest-ai python main.py --config engagements/webapp-test.yaml
```

## Running as a Service

### Option 1: Using Docker Compose (Recommended)

```bash
# Start container in background
docker-compose up -d

# Execute scans
docker-compose exec pentest-ai python main.py --target example.com

# View logs
docker-compose logs -f pentest-ai

# Stop service
docker-compose down
```

### Option 2: Using Systemd

Create `/etc/systemd/system/pentest-ai.service`:

```ini
[Unit]
Description=Penetration Testing AI Agent
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=no
WorkingDirectory=/opt/pentest-ai
Environment=OPENAI_API_KEY=your-api-key
ExecStart=/usr/local/bin/docker-compose -f /opt/pentest-ai/docker-compose.yml run --rm pentest-ai python main.py --config /opt/pentest-ai/engagements/default.yaml
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and run:

```bash
sudo systemctl daemon-reload
sudo systemctl enable pentest-ai
sudo systemctl start pentest-ai
```

## Directory Structure

```
/opt/pentest-ai/
├── docker-compose.yml
├── Dockerfile
├── main.py
├── pentest_ai/
├── requirements.txt
├── reports/          # Scan reports (mounted volume)
├── sessions/         # Session history (mounted volume)
└── engagements/      # Engagement configs (mounted volume)
```

## Security Considerations

1. **API Key Security**: Never commit `.env` file. Use Docker secrets or environment variables.

2. **Network Isolation**: The container uses `network_mode: host` for full network access. On some VPS providers, you may need to adjust security groups.

3. **Rate Limiting**: Be respectful of target systems. Use the delay options:
   ```bash
   docker-compose run --rm pentest-ai python main.py \
     --target example.com \
     --http-delay-ms 500 \
     --dir-delay-ms 200
   ```

4. **Log Management**: Logs are stored in Docker volumes. Set up log rotation:
   ```bash
   sudo logrotate -f /etc/logrotate.d/docker-container
   ```

## Common Operations

### Run scan with specific profile

```bash
docker-compose run --rm pentest-ai python main.py \
  --target example.com \
  --profile webapp-deep \
  --notes "Web application security assessment"
```

### Multi-target scan

```bash
docker-compose run --rm pentest-ai python main.py \
  --targets-file engagements/targets.txt \
  --output-dir reports/
```

### View reports

```bash
# List reports
ls -la reports/

# View a report
cat reports/example.com.md

# Download reports (from local machine)
scp user@vps-ip:/opt/pentest-ai/reports/*.md ./local-reports/
```

### Update the application

```bash
# Pull latest code
git pull origin main

# Rebuild container
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## Troubleshooting

### Container won't start

```bash
# Check logs
docker-compose logs pentest-ai

# Verify environment variables
docker-compose config
```

### Nmap not working

Nmap requires special permissions. The Dockerfile installs nmap, but some scans may need additional capabilities:

```yaml
# Add to docker-compose.yml
services:
  pentest-ai:
    cap_add:
      - NET_RAW
      - NET_ADMIN
```

### Out of memory

Increase memory limits in `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      memory: 4G
```

## Cloud Provider Specific Notes

### AWS EC2
- Open ports 22 (SSH) in security group
- Consider using EBS volumes for persistent storage

### DigitalOcean Droplet
- Enable private networking if scanning internal targets
- Use Floating IP for consistent access

### Linode
- Enable Backups for important scan data
- Use Object Storage for large report archives

### Hetzner
- Very cost-effective for long-running scans
- Consider using their firewall for additional protection

## Support

For issues specific to this deployment setup, check:
1. Docker logs: `docker-compose logs`
2. Application logs in `sessions/` directory
3. System logs: `journalctl -u pentest-ai`
