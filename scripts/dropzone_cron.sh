#!/bin/bash
# Dropzone monitoring cron script
# Add to crontab: */15 * * * * /opt/faktury-app/scripts/dropzone_cron.sh

cd /opt/faktury-app
source venv/bin/activate

# Run dropzone monitor
python3 scripts/dropzone_monitor.py >> logs/dropzone_cron.log 2>&1

# Log the run
echo "$(date): Dropzone monitor completed" >> logs/dropzone_cron.log