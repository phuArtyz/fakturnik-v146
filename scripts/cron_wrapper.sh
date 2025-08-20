#!/bin/bash
# Cron wrapper script for Fakturnik auto_dropzone
# This wrapper helps with macOS permission issues

# Change to the correct directory
cd "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean" || exit 1

# Set environment variables that might be missing in cron
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin"
export PYTHONPATH="/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean"

# Execute the Python script with full path
exec /usr/bin/python3 "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean/scripts/auto_dropzone.py"