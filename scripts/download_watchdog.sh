#!/bin/bash
# Watchdog script - monitors and restarts download if it stops

LOG_FILE="download_watchdog.log"
DOWNLOAD_LOG="download.log"
TARGET_PDFS=162

echo "🔵 Download Watchdog Started" | tee -a "$LOG_FILE"
echo "Target: $TARGET_PDFS PDFs" | tee -a "$LOG_FILE"
echo "====================================" | tee -a "$LOG_FILE"

while true; do
    # Check current PDF count
    PDF_COUNT=$(ls -1 data/pdfs/*.pdf 2>/dev/null | wc -l | tr -d ' ')
    
    # Check if we're done
    if [ "$PDF_COUNT" -ge "$TARGET_PDFS" ]; then
        echo "" | tee -a "$LOG_FILE"
        echo "✅ Download complete! $PDF_COUNT PDFs downloaded" | tee -a "$LOG_FILE"
        break
    fi
    
    # Check if download process is running
    if ! pgrep -f "download_specs.py" > /dev/null; then
        TIMESTAMP=$(date "+%Y-%m-%d %H:%M:%S")
        echo "" | tee -a "$LOG_FILE"
        echo "[$TIMESTAMP] ⚠️  Download stopped at $PDF_COUNT/$TARGET_PDFS PDFs" | tee -a "$LOG_FILE"
        echo "[$TIMESTAMP] 🔄 Restarting download..." | tee -a "$LOG_FILE"
        
        # Restart download
        python3 scripts/download_specs.py > "$DOWNLOAD_LOG" 2>&1 &
        NEW_PID=$!
        echo "[$TIMESTAMP] ✓ Restarted (PID: $NEW_PID)" | tee -a "$LOG_FILE"
        
        # Give it time to start
        sleep 5
    fi
    
    # Update progress every 30 seconds
    if [ $((SECONDS % 30)) -eq 0 ]; then
        TIMESTAMP=$(date "+%Y-%m-%d %H:%M:%S")
        echo "[$TIMESTAMP] Progress: $PDF_COUNT/$TARGET_PDFS PDFs" | tee -a "$LOG_FILE"
    fi
    
    # Check every 10 seconds
    sleep 10
done

echo "" | tee -a "$LOG_FILE"
echo "====================================" | tee -a "$LOG_FILE"
echo "Download watchdog finished" | tee -a "$LOG_FILE"
echo "" | tee -a "$LOG_FILE"
echo "Next steps:" | tee -a "$LOG_FILE"
echo "  1. Process PDFs: python3 scripts/process_pdfs.py" | tee -a "$LOG_FILE"
echo "  2. Load ChromaDB: python3 scripts/load_vectorstore.py" | tee -a "$LOG_FILE"
