#!/bin/bash
# Monitor download progress

while true; do
    clear
    echo "🔵 Bluetooth Spec Download Monitor"
    echo "===================================="
    echo ""
    python3 scripts/show_progress.py
    echo ""
    echo "Latest download activity:"
    tail -5 download.log 2>/dev/null || echo "  (no log file yet)"
    echo ""
    echo "Press Ctrl+C to stop monitoring"
    echo "(Download continues in background)"
    sleep 5
done
