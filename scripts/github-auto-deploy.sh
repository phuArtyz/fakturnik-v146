#!/bin/bash
# GitHub Auto-Deploy Script for Fakturnik
# Automatyczny deploy po push do GitHub

set -e

echo "🚀 GitHub Auto-Deploy for Fakturnik v1.46+"
echo "================================================"

# Configuration
REPO_URL="https://github.com/phuArtyz/fakturnik-v146.git"
DEPLOY_DIR="/opt/faktury-app"
BACKUP_DIR="/opt/faktury-app-backups"
LOG_FILE="/opt/faktury-app/deploy.log"

# Create backup directory if not exists
mkdir -p "$BACKUP_DIR"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log "🔄 Starting GitHub deploy process..."

# 1. Create backup
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
BACKUP_PATH="$BACKUP_DIR/backup-$TIMESTAMP.tar.gz"
log "📦 Creating backup: $BACKUP_PATH"

cd "$DEPLOY_DIR"
tar --exclude='data/' --exclude='*.db' --exclude='*.json' --exclude='__pycache__' \
    -czf "$BACKUP_PATH" .

log "✅ Backup created successfully"

# 2. Stop Flask application
log "⏹️ Stopping Flask application..."
pkill -f "python3 app.py" || true
sleep 3

# 3. Pull latest changes from GitHub
log "📥 Pulling latest changes from GitHub..."
if [ ! -d ".git" ]; then
    # First time - clone repository
    log "🔄 Cloning repository for first time..."
    cd /opt
    rm -rf faktury-app-temp
    git clone "$REPO_URL" faktury-app-temp
    
    # Copy non-code files from old deployment
    cp faktury-app/data/* faktury-app-temp/data/ 2>/dev/null || true
    cp faktury-app/*.json faktury-app-temp/ 2>/dev/null || true
    cp faktury-app/.env faktury-app-temp/ 2>/dev/null || true
    cp faktury-app/google-credentials.json faktury-app-temp/ 2>/dev/null || true
    
    # Replace old with new
    mv faktury-app faktury-app-old
    mv faktury-app-temp faktury-app
    cd "$DEPLOY_DIR"
else
    # Regular pull
    git fetch origin main
    git reset --hard origin/main
fi

log "✅ Code updated from GitHub"

# 4. Install/update dependencies if requirements.txt changed
if [ -f "requirements.txt" ]; then
    log "📦 Installing Python dependencies..."
    python3 -m pip install -r requirements.txt --quiet
    log "✅ Dependencies updated"
fi

# 5. Set correct permissions
log "🔐 Setting file permissions..."
chmod +x scripts/*.sh 2>/dev/null || true
chmod +x *.py

# 6. Start Flask application
log "🚀 Starting Flask application..."
cd "$DEPLOY_DIR"
nohup python3 app.py > production.log 2>&1 &
sleep 5

# 7. Verify deployment
log "🔍 Verifying deployment..."
if ps aux | grep -q "[p]ython3 app.py"; then
    if curl -f -s http://localhost:5032/ > /dev/null; then
        log "✅ Deploy successful - application is running"
        
        # Clean up old backups (keep only 10 most recent)
        cd "$BACKUP_DIR"
        ls -t backup-*.tar.gz | tail -n +11 | xargs rm -f 2>/dev/null || true
        log "🧹 Cleaned up old backups"
        
        # Send success notification (if configured)
        log "📧 Deploy completed successfully at $(date)"
        
    else
        log "❌ Application not responding on port 5032"
        exit 1
    fi
else
    log "❌ Application process not found"
    exit 1
fi

log "🎉 GitHub Auto-Deploy completed successfully!"
echo "================================================"