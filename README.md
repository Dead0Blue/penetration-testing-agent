## Deployment

### VPS Deployment (Recommended)

For production use and long-running scans, deploy to a VPS using Docker:

#### 🆓 Free Option: Oracle Cloud (Always Free Tier)

**Best free VPS for this tool** - Truly perpetual free tier:
- 4 ARM VMs with 24GB RAM total OR 2 AMD VMs with 1GB each
- Full root access, never expires
- [Sign up here](https://www.oracle.com/cloud/free/)

```bash
# Quick deploy on Oracle Cloud Free Tier
ssh ubuntu@your-instance-ip
curl -fsSL https://raw.githubusercontent.com/yourusername/pentest-ai/main/setup.sh | bash
```

See [DEPLOY.md](DEPLOY.md) for Oracle Cloud specific setup instructions.

#### Other VPS Options

| Provider | Cost | Best For |
|----------|------|----------|
| **Oracle Cloud** | FREE | Best value, never expires |
| Hetzner | €5/mo | Most affordable paid option |
| DigitalOcean | $12/mo | Easy to use |
| AWS EC2 | $15/mo | Enterprise features |

**Quick start on any VPS:**

```bash
# 1. SSH into your VPS
ssh user@your-vps-ip

# 2. Clone repo and run setup
git clone <repo-url>
cd penetration-testing-ai-agent
chmod +x setup.sh && ./setup.sh

# 3. Add your OpenAI API key
nano .env

# 4. Run scans
docker-compose run --rm pentest-ai python main.py --target example.com
```

### Docker Support

The project includes:
- `Dockerfile` - Containerized environment with nmap
- `docker-compose.yml` - Orchestration with volumes for reports/sessions
- `.env.example` - Environment variable template
- `pentest-ai.service` - Systemd service file

### Files Included for Deployment

- **Dockerfile** - Multi-stage build with Python 3.11 and nmap
- **docker-compose.yml** - Production-ready compose configuration
- **DEPLOY.md** - Complete deployment guide
- **setup.sh** - Automated installation script
- **pentest-ai.service** - Systemd service for scheduled scans
- **.env.example** - Environment configuration template

## Penetration Testing AI Agent

This project is a **command‑line penetration testing assistant** that automates common recon and scanning tasks, then uses an LLM to analyze findings and generate a human‑readable report.

> **Legal disclaimer:** Only use this tool against systems and targets you own or have **explicit written permission** to test. Unauthorized testing is illegal and unethical.

### Features

- **Target‑centric workflow**: Provide one or many hostnames/IPs plus optional scope notes.
- **Automated recon**:
  - DNS lookups (A/AAAA, reverse).
  - Fast TCP port scanning on common ports.
  - HTTP/HTTPS metadata collection.
  - Optional **nmap** integration for deeper TCP+service info (if `nmap` is installed), with parsed port/service data.
  - Lightweight **directory brute forcing** against common paths (built-in), or via external tools.
- **Multi‑target support**: Feed a list of targets and get per‑target reports.
- **AI analysis**: Produces structured reports with Executive Summary, Scope, Methodology, Findings by Category, Recommendations, and Appendix sections.
- **Configurable and extensible**: Add your own tools and customize prompts.

### Quick start

1. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

2. **Set your LLM API key**

   This project uses the `openai` Python client. Export your key as an environment variable:

   ```bash
   # PowerShell
   $env:OPENAI_API_KEY = "sk-..."
   ```

3. **Run the agent (single target)**

   ```bash
   python main.py --target example.com --notes "External web app scope"
   ```

   This produces:

   - `report.md` – AI-written Markdown summary.
   - `report.json` – raw structured findings (DNS, ports, HTTP, nmap, dir brute).

4. **Run the agent (multi‑target)**

   Create a file `targets.txt`:

   ```text
   example.com
   api.example.com
   10.0.0.5
   ```

   Then run:

   ```bash
   python main.py --targets-file targets.txt --notes "External scope"
   ```

   Reports will be written to the `reports/` directory by default:

   - One Markdown file per target (e.g. `reports/example.com.md`).
   - One JSON file per target with the same basename (e.g. `reports/example.com.json`).

Every run is also stored under `sessions/<timestamp>/` with per-target Markdown/JSON plus a `sessions/index.json` that tracks historical runs.

### Optional flags

- `--no-nmap`: Disable `nmap` even if installed.
- `--no-dir-bruteforce`: Disable built‑in directory brute forcing.
- `--dir-wordlist PATH`: Use a custom wordlist file for directory brute forcing (one path per line).
- `--dir-scanner {builtin,gobuster,ffuf}`:
  - `builtin` (default): simple Python HTTP brute forcing.
  - `gobuster`: run `gobuster dir` against `http://<host>` (requires `gobuster` on PATH and `--dir-wordlist`).
  - `ffuf`: run `ffuf` with `http://<host>/FUZZ` (requires `ffuf` on PATH and `--dir-wordlist`).
- `--http-delay-ms N`: delay N ms between HTTP metadata requests.
- `--dir-delay-ms N`: delay N ms between directory brute-force requests.
- `--allow-private`: allow scanning private/loopback ranges (10.0.0.0/8, 127.0.0.1, etc.).
- `--plan-only`: show which tools/targets would be used without running scans.
- `--verbose` / `--quiet`: adjust console verbosity.
- `--version`: print tool version.

### Engagement configs and profiles

You can define an `engagement.yaml` with targets, notes, and tool settings, for example:

```yaml
profile: webapp-deep
notes: External web app engagement

targets:
  - example.com
  - api.example.com

scope:
  allow_private: false
  excluded_hosts: []

rate_limits:
  http_delay_ms: 200
  dir_delay_ms: 200

tools:
  nmap: true
  dir_bruteforce: true
  dir_scanner: builtin
  dir_wordlist: wordlists/webapp-small.txt
```

Then run:

```bash
python main.py --config engagement.yaml
```

Built-in profiles:

- `light-recon`: fast, low-noise recon (no dir brute by default).
- `webapp-deep`: web-focused recon with nmap + dir brute.
- `internal-scan`: internal network focus with nmap and basic web checks.

### High‑level architecture

- **`main.py`**: CLI entrypoint (argument parsing, running the agent, printing report).
- **`pentest_ai/agent.py`**: Orchestrates recon modules, aggregates findings, calls the LLM.
- **`pentest_ai/tools/`**: Self‑contained modules for recon and scanning (DNS, ports, HTTP).
- **`pentest_ai/llm.py`**: Thin wrapper around the OpenAI client.

### Roadmap ideas

- Add integration with `nmap` and HTTP vulnerability scanners.
- Add project/session storage (e.g., SQLite) to track engagements.
- Add multi‑target and multi‑stage workflows.

