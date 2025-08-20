#!/bin/bash
# Setup GitHub Webhook for Auto-Deploy
# Konfiguruje webhook endpoint na serwerze

set -e

echo "🔗 Setting up GitHub Webhook for Auto-Deploy"
echo "============================================="

# Configuration
WEBHOOK_PORT=9000
WEBHOOK_SECRET="fakturnik_deploy_webhook_2025"
NGINX_CONFIG="/etc/nginx/sites-available/faktury-webhook"

# 1. Install webhook if not present
if ! command -v webhook &> /dev/null; then
    echo "📦 Installing webhook..."
    apt update
    apt install -y webhook
    echo "✅ Webhook installed"
fi

# 2. Create webhook configuration
echo "⚙️ Creating webhook configuration..."

cat > /etc/webhook.conf << EOF
[
  {
    "id": "fakturnik-deploy",
    "execute-command": "/opt/faktury-app/scripts/github-auto-deploy.sh",
    "command-working-directory": "/opt/faktury-app",
    "response-message": "Deploying Fakturnik from GitHub...",
    "trigger-rule": {
      "and": [
        {
          "match": {
            "type": "payload-hash-sha256",
            "secret": "$WEBHOOK_SECRET",
            "parameter": {
              "source": "header",
              "name": "X-Hub-Signature-256"
            }
          }
        },
        {
          "match": {
            "type": "value",
            "value": "refs/heads/main",
            "parameter": {
              "source": "payload",
              "name": "ref"
            }
          }
        }
      ]
    }
  }
]
EOF

echo "✅ Webhook configuration created"

# 3. Create systemd service for webhook
echo "🔧 Creating systemd service..."

cat > /etc/systemd/system/github-webhook.service << EOF
[Unit]
Description=GitHub Webhook for Fakturnik Auto-Deploy
After=network.target

[Service]
Type=simple
User=root
ExecStart=/usr/bin/webhook -hooks /etc/webhook.conf -verbose -port $WEBHOOK_PORT
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# 4. Configure nginx proxy for webhook
echo "🌐 Configuring nginx proxy..."

cat > "$NGINX_CONFIG" << EOF
server {
    listen 80;
    server_name webhook.fakturnik.artyz.pl;
    
    location /webhook {
        proxy_pass http://localhost:$WEBHOOK_PORT;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

# Enable nginx config
ln -sf "$NGINX_CONFIG" /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx

# 5. Start and enable services
echo "🚀 Starting services..."
systemctl daemon-reload
systemctl enable github-webhook
systemctl start github-webhook

# 6. Test webhook service
echo "🔍 Testing webhook service..."
sleep 2
if systemctl is-active --quiet github-webhook; then
    echo "✅ GitHub webhook service is running"
    echo "📡 Webhook URL: http://webhook.fakturnik.artyz.pl/hooks/fakturnik-deploy"
    echo "🔐 Webhook Secret: $WEBHOOK_SECRET"
else
    echo "❌ Failed to start webhook service"
    systemctl status github-webhook
    exit 1
fi

# 7. Show GitHub webhook configuration instructions
echo ""
echo "📋 GITHUB WEBHOOK CONFIGURATION"
echo "================================"
echo "Go to: https://github.com/phuArtyz/fakturnik-v146/settings/hooks"
echo "Click: Add webhook"
echo ""
echo "Payload URL: http://webhook.fakturnik.artyz.pl/hooks/fakturnik-deploy"
echo "Content type: application/json"
echo "Secret: $WEBHOOK_SECRET"
echo "Events: Just the push event"
echo "Active: ✓"
echo ""
echo "🎉 Setup complete! Push to main branch will trigger auto-deploy."