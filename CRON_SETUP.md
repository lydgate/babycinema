# Baby-Friendly Film Calendar - Cron Setup Guide

## Overview
This guide explains how to set up the baby-friendly film calendar script to run automatically on a schedule using cron.

## Files Created
- `deploy_baby_friendly.sh` - Deployment script that runs the Python script and deploys to Surge.sh
- `baby_friendly_deploy.log` - Log file created by the deployment script

## Prerequisites

### 1. Install Required Dependencies
```bash
# Install Python dependencies
pip3 install requests beautifulsoup4 playwright

# Install Playwright browsers
playwright install chromium

# Install Surge.sh (if not already installed)
npm install -g surge
```

### 2. Set Up Surge.sh Authentication
```bash
# Login to Surge.sh (only needed once)
surge login
```

## Cron Job Setup

### Option 1: Daily Updates (Recommended)
Run the script once per day to keep the calendar updated:

```bash
# Edit crontab
crontab -e

# Add this line to run daily at 9 AM
0 9 * * * cd /home/bkam/Dropbox/git/lff && ./deploy_baby_friendly.sh
```

### Option 2: Multiple Times Per Day
For more frequent updates:

```bash
# Run every 6 hours
0 */6 * * * cd /home/bkam/Dropbox/git/lff && ./deploy_baby_friendly.sh

# Run every 4 hours
0 */4 * * * cd /home/bkam/Dropbox/git/lff && ./deploy_baby_friendly.sh
```

### Option 3: Weekday Only
Only run on weekdays (Monday-Friday):

```bash
# Run at 9 AM on weekdays only
0 9 * * 1-5 cd /home/bkam/Dropbox/git/lff && ./deploy_baby_friendly.sh
```

## Cron Syntax Explanation
```
┌───────────── minute (0 - 59)
│ ┌───────────── hour (0 - 23)
│ │ ┌───────────── day of month (1 - 31)
│ │ │ ┌───────────── month (1 - 12)
│ │ │ │ ┌───────────── day of week (0 - 6) (Sunday=0)
│ │ │ │ │
* * * * * command
```

## Monitoring and Logs

### Check Logs
```bash
# View deployment logs
tail -f baby_friendly_deploy.log

# View recent log entries
tail -20 baby_friendly_deploy.log
```

### Check Cron Job Status
```bash
# List current cron jobs
crontab -l

# Check cron service status
sudo systemctl status cron
```

### Manual Testing
```bash
# Test the deployment script manually
./deploy_baby_friendly.sh

# Check the log file
cat baby_friendly_deploy.log
```

## Troubleshooting

### Common Issues

1. **Permission Denied**
   ```bash
   chmod +x deploy_baby_friendly.sh
   chmod +x baby_friendly.py
   ```

2. **Python Path Issues**
   ```bash
   # Use full path in crontab
   0 9 * * * cd /home/bkam/Dropbox/git/lff && /usr/bin/python3 baby_friendly.py
   ```

3. **Surge.sh Authentication**
   ```bash
   # Re-authenticate if needed
   surge logout
   surge login
   ```

4. **Playwright Issues**
   ```bash
   # Reinstall Playwright browsers
   playwright install chromium
   ```

### Debug Mode
To enable debug mode (saves page content to files):

```bash
# Edit baby_friendly.py and change:
debug_mode = True  # Set to True for debugging
```

## Deployment URL
Once set up, the calendar will be available at:
**https://baby-friendly-films.surge.sh**

## Security Considerations

1. **Log Rotation**: Consider setting up log rotation to prevent log files from growing too large
2. **Error Notifications**: Set up email notifications for cron job failures
3. **Backup**: Keep backups of the script and configuration

## Email Notifications (Optional)
To receive email notifications when the cron job fails:

```bash
# Add to crontab
0 9 * * * cd /home/bkam/Dropbox/git/lff && ./deploy_baby_friendly.sh 2>&1 | mail -s "Baby-Friendly Calendar Update" your-email@example.com
```

## Performance Considerations

- The script takes ~45 seconds to run (with parallelization)
- Surge.sh deployment is typically very fast
- Consider running during off-peak hours to avoid conflicts
- Monitor log file size and implement rotation if needed
