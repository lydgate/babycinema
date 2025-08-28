#!/bin/bash

# Set up logging
LOG_FILE="baby_friendly_deploy.log"
echo "$(date): Starting baby-friendly calendar deployment..." >> $LOG_FILE

# Function to check if surge is available and authenticated
check_surge() {
    if ! command -v surge &> /dev/null; then
        echo "$(date): ERROR - Surge.sh is not installed. Install with: npm install -g surge" >> $LOG_FILE
        return 1
    fi
    
    # Check if surge is authenticated by trying to list projects
    if ! surge list &> /dev/null; then
        echo "$(date): WARNING - Surge.sh not authenticated. Run 'surge login' first" >> $LOG_FILE
        return 1
    fi
    
    return 0
}

# Run the baby-friendly script
echo "$(date): Running baby_friendly.py..." >> $LOG_FILE
python3 baby_friendly.py >> $LOG_FILE 2>&1

# Check if the script ran successfully
if [ $? -eq 0 ]; then
    echo "$(date): baby_friendly.py completed successfully" >> $LOG_FILE
    
    # Check if we should deploy to Surge.sh
    if check_surge; then
        # Create temporary directory for deployment
        TMP=$(mktemp -d)
        echo "$(date): Created temp directory: $TMP" >> $LOG_FILE
        
        # Copy the generated HTML file
        cp -v baby_friendly_calendar.html $TMP/index.html >> $LOG_FILE 2>&1
        
        # Change to temp directory
        cd $TMP
        
        # Deploy to Surge.sh
        echo "$(date): Deploying to Surge.sh..." >> $LOG_FILE
        if surge $TMP baby-friendly-films.surge.sh >> $LOG_FILE 2>&1; then
            echo "$(date): Surge.sh deployment successful" >> $LOG_FILE
        else
            echo "$(date): ERROR - Surge.sh deployment failed" >> $LOG_FILE
        fi
        
        # Clean up
        cd - > /dev/null
        rm -rfv $TMP >> $LOG_FILE 2>&1
    else
        echo "$(date): Skipping Surge.sh deployment - not configured" >> $LOG_FILE
        echo "$(date): Calendar available locally at: baby_friendly_calendar.html" >> $LOG_FILE
    fi
    
    echo "$(date): Deployment completed successfully" >> $LOG_FILE
else
    echo "$(date): ERROR - baby_friendly.py failed to run" >> $LOG_FILE
    exit 1
fi
