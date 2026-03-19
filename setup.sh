#!/bin/bash
# Penetration Testing AI Agent - VPS Setup Script
# This script automates the installation on a fresh Ubuntu/Debian VPS

set -e  # Exit on error

echo "=========================================="
echo "Penetration Testing AI Agent - VPS Setup"
echo "=========================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as root
if [[ $EUID -eq 0 ]]; then
   echo -e "${RED}This script should not be run as root for security reasons.${NC}"
   echo "Please run as a regular user with sudo privileges."
   exit 1
fi

# Check if sudo is available
if ! command -v sudo &> /dev/null; then
    echo -e "${RED}sudo is required but not installed.${NC}"
    exit 1
fi

# Function to print status
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Update system
print_status "Updating system packages..."
sudo apt-get update && sudo apt-get upgrade -y

# Install dependencies
print_status "Installing dependencies..."
sudo apt-get install -y \
    git \
    curl \
    wget \
    nano \
    vim \
    htop \
    net-tools \
    nmap \
    ca-certificates \
    gnupg \
    lsb-release

# Install Docker
print_status "Installing Docker..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com -o get-docker.sh
    sudo sh get-docker.sh
    sudo usermod -aG docker $USER
    rm get-docker.sh
    print_status "Docker installed successfully"
else
    print_warning "Docker is already installed"
fi

# Install Docker Compose
print_status "Installing Docker Compose..."
if ! command -v docker-compose &> /dev/null; then
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    print_status "Docker Compose installed successfully"
else
    print_warning "Docker Compose is already installed"
fi

# Create application directory
APP_DIR="/opt/pentest-ai"
print_status "Creating application directory at $APP_DIR..."
sudo mkdir -p $APP_DIR
sudo chown $USER:$USER $APP_DIR

# Clone repository (adjust URL as needed)
print_status "Setting up application files..."
cd $APP_DIR

# In a real scenario, you would clone from git
# git clone https://github.com/yourusername/pentest-ai.git .
# For now, we'll assume files are copied manually or via scp

# Create directory structure
mkdir -p reports sessions engagements

# Set up environment file
print_status "Setting up environment configuration..."
if [[ ! -f .env ]]; then
    if [[ -f .env.example ]]; then
        cp .env.example .env
        print_warning "Please edit .env file and add your OPENAI_API_KEY"
    else
        cat > .env << EOF
# OpenAI Configuration
OPENAI_API_KEY=your-api-key-here
OPENAI_MODEL=gpt-4.1-mini

# Python settings
PYTHONUNBUFFERED=1
PYTHONDONTWRITEBYTECODE=1
EOF
        print_warning ".env file created. Please edit it and add your OPENAI_API_KEY"
    fi
else
    print_warning ".env file already exists"
fi

# Create sample engagement config
if [[ ! -f engagements/default.yaml ]]; then
    print_status "Creating sample engagement configuration..."
    cat > engagements/default.yaml << EOF
profile: light-recon
notes: Default scheduled security scan

targets:
  - example.com

scope:
  allow_private: false
  excluded_hosts: []

rate_limits:
  http_delay_ms: 500
  dir_delay_ms: 200

tools:
  nmap: true
  dir_bruteforce: false
  dir_scanner: builtin
EOF
fi

# Build Docker image
print_status "Building Docker image..."
if [[ -f docker-compose.yml ]]; then
    docker-compose build
else
    print_error "docker-compose.yml not found. Please ensure all application files are in $APP_DIR"
    exit 1
fi

# Set up systemd service (optional)
read -p "Do you want to set up systemd service for scheduled scans? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_status "Setting up systemd service..."
    
    # Copy service file
    if [[ -f pentest-ai.service ]]; then
        sudo cp pentest-ai.service /etc/systemd/system/
        sudo sed -i "s|/opt/pentest-ai|$APP_DIR|g" /etc/systemd/system/pentest-ai.service
        sudo systemctl daemon-reload
        sudo systemctl enable pentest-ai
        print_status "Systemd service installed. Start with: sudo systemctl start pentest-ai"
    else
        print_warning "pentest-ai.service file not found, skipping systemd setup"
    fi
fi

# Create helpful aliases
print_status "Creating command aliases..."
cat >> ~/.bashrc << EOF

# Pentest AI Agent aliases
alias pentest='cd $APP_DIR && docker-compose run --rm pentest-ai python main.py'
alias pentest-scan='cd $APP_DIR && docker-compose run --rm pentest-ai python main.py --target'
alias pentest-reports='cd $APP_DIR && ls -la reports/'
alias pentest-logs='cd $APP_DIR && docker-compose logs'
EOF

# Set correct permissions
print_status "Setting file permissions..."
chmod 600 .env 2>/dev/null || true

# Summary
echo ""
echo "=========================================="
echo -e "${GREEN}Setup Complete!${NC}"
echo "=========================================="
echo ""
echo "Application directory: $APP_DIR"
echo "Reports will be saved to: $APP_DIR/reports/"
echo "Sessions stored in: $APP_DIR/sessions/"
echo ""
echo "Next steps:"
echo "1. Edit the .env file and add your OPENAI_API_KEY:"
echo "   nano $APP_DIR/.env"
echo ""
echo "2. Update the engagement configuration:"
echo "   nano $APP_DIR/engagements/default.yaml"
echo ""
echo "3. Run your first scan:"
echo "   cd $APP_DIR && docker-compose run --rm pentest-ai python main.py --target example.com"
echo ""
echo "4. Or use the alias (after reloading shell):"
echo "   source ~/.bashrc"
echo "   pentest-scan example.com"
echo ""
echo "For more information, see DEPLOY.md"
echo ""

# Remind about API key
if grep -q "your-api-key-here\|sk-your-api-key" .env 2>/dev/null; then
    print_warning "REMEMBER: You need to edit .env and add your real OpenAI API key!"
fi

# Remind about new group membership
if ! groups $USER | grep -q '\bdocker\b'; then
    print_warning "You need to log out and back in for Docker permissions to take effect"
fi

echo "Done!"
