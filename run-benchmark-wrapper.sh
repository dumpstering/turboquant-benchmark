#!/bin/bash
LOG="$HOME/benchmark/benchmark-run.log"
PIDFILE="$HOME/benchmark/benchmark.pid"
MAX_RESTARTS=10
restart_count=0

while [ $restart_count -lt $MAX_RESTARTS ]; do
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] WRAPPER: Starting benchmark (attempt $((restart_count+1))/$MAX_RESTARTS)" >> "$LOG"
    cd "$HOME/benchmark" || exit 1
    python3 run-benchmark.py >> benchmark-run.log 2>&1
    exit_code=$?
    echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] WRAPPER: Benchmark exited with code $exit_code" >> "$LOG"
    if [ $exit_code -eq 0 ]; then
        echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] WRAPPER: Benchmark completed successfully" >> "$LOG"
        break
    fi
    restart_count=$((restart_count + 1))
    sleep 5
done
