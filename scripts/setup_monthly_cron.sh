#!/bin/bash
# 🗓️ Setup Cron Job for Monthly Balance Generation
# Fakturnik v1.45 - Runs on 20th of each month at 9:00 AM

echo "🔧 Setting up monthly balance generation cron job..."

# Get the absolute path to the project directory
PROJECT_DIR="/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"
SCRIPT_PATH="$PROJECT_DIR/scripts/generate_monthly_balances.py"

# Create logs directory if it doesn't exist
mkdir -p "$PROJECT_DIR/logs"

# Create cron job entry
CRON_ENTRY="0 9 20 * * /usr/bin/python3 $SCRIPT_PATH >> $PROJECT_DIR/logs/monthly_balances_cron.log 2>&1"

echo "📅 Cron job entry:"
echo "$CRON_ENTRY"

# Add to crontab (check if already exists first)
if crontab -l 2>/dev/null | grep -q "generate_monthly_balances.py"; then
    echo "⚠️  Monthly balance cron job already exists"
    echo "Current crontab entries for monthly balances:"
    crontab -l | grep "generate_monthly_balances.py"
else
    # Add the cron job
    (crontab -l 2>/dev/null; echo "$CRON_ENTRY") | crontab -
    echo "✅ Monthly balance cron job added successfully"
fi

echo ""
echo "📋 Current crontab:"
crontab -l

echo ""
echo "🎯 Monthly balance generation will run:"
echo "   - Day: 20th of each month"
echo "   - Time: 9:00 AM"
echo "   - Script: $SCRIPT_PATH"
echo "   - Log: $PROJECT_DIR/logs/monthly_balances_cron.log"
echo ""
echo "To manually test the script, run:"
echo "   python3 $SCRIPT_PATH"
echo ""
echo "To remove the cron job later:"
echo "   crontab -e  # then delete the line with generate_monthly_balances.py"