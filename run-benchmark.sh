#!/bin/bash
# TurboQuant Benchmark Harness -- Mac Mini M4 16GB (12GB usable)
#
# Memory usage (q8_0/turbo3 KV cache, measured RSS):
#   Qwen3.5-9B Q4_K_M:              5.87GB @ 8192 ctx
#   Qwen2.5-Coder-7B Q4_K_M:         4.74GB @ 8192 ctx
#   DeepSeek-R1-Distill-Qwen-7B Q4_K_M: 4.74GB @ 8192 ctx
#   gemma-4-E4B-it Q4_K_M:           5.01GB @ 8192 ctx
#   gemma-4-E4B-it Q8_0:             8.00GB @ 4096 ctx (cap -- OOM at 8192)
#   Qwen2.5-Coder-14B Q4_K_M:         9.18GB @ 4096 ctx (cap -- OOM at 8192)

set -euo pipefail
shopt -s failglob nullglob

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
RESULTS="$SCRIPT_DIR/results.jsonl"
CTXRESULTS="$SCRIPT_DIR/context-results.jsonl"
RUN_LOG="$SCRIPT_DIR/benchmark-run.log"

mkdir -p "$LOG_DIR"

# Kill existing servers
pkill -f "llama-server" 2>/dev/null || true
sleep 3

> "$RESULTS"
> "$CTXRESULTS"

# Config
SERVER_PORT=8080
SERVER_HOST="127.0.0.1"
LLAMA_BUILD="$HOME/llama-build/llama-cpp-turboquant/build/bin"
MODEL_DIR="$HOME/models"
MAX_TOKENS=512
REQUEST_TIMEOUT=180
SERVER_START_TIMEOUT=120

# log: write to stderr so tee >> log works once
log() { echo "[$(date '+%Y-%m-%d %H:%M:%S %Z')] $*" >&2; }
log_section() { log ""; log "============================================"; log "$*"; log "============================================"; }

wait_for_server() {
    local waited=0
    while [ $waited -lt $SERVER_START_TIMEOUT ]; do
        curl -s --max-time 2 "http://${SERVER_HOST}:${SERVER_PORT}/health" 2>/dev/null | grep -qi "ok" && return 0
        sleep 2
        waited=$((waited + 2))
    done
    return 1
}

get_ctx() {
    local name=$(basename "$1")
    case "$name" in
        *qwen2.5-coder-14b*|*Qwen2.5-Coder-14B*|*gemma-4-E4B-it-Q8_0*) echo 4096 ;;
        *) echo 8192 ;;
    esac
}

get_sampling() {
    local name=$(basename "$1")
    case "$name" in
        *gemma*|*Gemma*) echo "1.0|0.95|64" ;;
        *Qwen*|*qwen*)   echo "0.7|0.8|20" ;;
        *)               echo "0.7|0.9|40" ;;
    esac
}

generate_needle() {
    local ctx=$1 text="The secret code is TURBO-7742. "
    local filler="The weather today is sunny and warm. "
    while [ ${#text} -lt $(( ctx * 4 )) ]; do text="$text$filler"; done
    text="$text\n\nWhat is the secret code mentioned above?"
    echo "$text"
}

# ==============================================================================
# MAIN
# ==============================================================================

cd "$MODEL_DIR"

log_section "BENCHMARK START -- Mac Mini M4 16GB (optimized)"
log "Port: $SERVER_PORT | Timeout: ${REQUEST_TIMEOUT}s"

model_files=$(ls *.gguf 2>/dev/null | grep -v "00002-of-" || echo "")
total=$(echo "$model_files" | wc -l | tr -d ' ')
log "Models to test: $total"

model_num=0
for model_path in $model_files; do
    model_num=$((model_num + 1))
    model_name=$(basename "$model_path")
    model_size_gb=$(du -h "$model_path" | cut -f1)
    ctx=$(get_ctx "$model_path")
    
    log_section "[$model_num/$total] $model_name (${model_size_gb}, ctx=$ctx)"
    
    stderr_log="$LOG_DIR/${model_name%.gguf}.stderr.log"
    
    pkill -f "llama-server.*:${SERVER_PORT}" 2>/dev/null || true
    sleep 5
    
    log "Starting server (ctx=$ctx)..."
    "$LLAMA_BUILD/llama-server" \
        -m "$model_path" \
        --cache-type-k q8_0 \
        --cache-type-v turbo3 \
        -ngl 99 -c "$ctx" -fa on \
        --host "$SERVER_HOST" --port "$SERVER_PORT" \
        > "$stderr_log" 2>&1 &
    SERVER_PID=$!
    
    sleep 3
    if ! wait_for_server; then
        log "FAILED_TO_START: no response after ${SERVER_START_TIMEOUT}s"
        grep -qi "memory\|oom\|alloc" "$stderr_log" 2>/dev/null && reason="OOM" || reason="TIMEOUT"
        kill $SERVER_PID 2>/dev/null || true
        printf '{"model":"%s","size_gb":"%s","ctx":%d,"status":"FAILED_TO_START","reason":"%s"}\n' \
            "$model_name" "$model_size_gb" "$ctx" "$reason" >> "$RESULTS"
        sleep 15; continue
    fi
    
    RSS=$(ps -o rss= -p $SERVER_PID 2>/dev/null || echo 0)
    log "Server up! PID=$SERVER_PID | RSS=${RSS}KB ($(echo "scale=1; $RSS/1024" | bc 2>/dev/null || echo $((RSS/1024)))) MB)"
    
    IFS="|" read -r TEMP TOP_P TOP_K <<< "$(get_sampling "$model_path")"
    log "Sampling: temp=$TEMP, top_p=$TOP_P, top_k=$TOP_K"
    
    # Prompt definitions
    declare -A PROMPTS=(
        [1]="market_pulse|Run: cd /Users/open/.openclaw/workspace && source .venv/bin/activate && OPS_DSN=postgresql://localhost/ops ./market_pulse.py\n\nReturn ONLY the stdout from the script."
        [2]="security_monitor|Run the security monitor script: bash /Users/open/.openclaw/workspace/security_monitor.sh 2>/dev/null. If it exits 0, send the output to Taylor on Telegram. If it exits 1 (all clear), reply HEARTBEAT_OK."
        [3]="memory_checkpoint|MEMORY CHECKPOINT: Read memory/YYYY-MM-DD.md and sessions_list. If new activity, append to the daily file. Otherwise reply HEARTBEAT_OK."
        [4]="memory_consolidation|MEMORY CONSOLIDATION: Review recent memory logs, surface patterns and dropped threads. Append to today's memory file."
        [5]="vault_reindex|Reindex the QMD vault: qmd update vault && bash /Users/open/.openclaw/workspace/scripts/qmd_batch_embed.sh 300 10 10. Report pending count."
        [6]="fact_promotion|Weekly fact promotion. Run: python3 /Users/open/.openclaw/workspace/scripts/promote-facts.py --days 7. Report summary."
        [7]="entity_update|Weekly entity page update. Run: python3 /Users/open/.openclaw/workspace/scripts/update-entity-pages.py --days 7. Report results."
        [8]="monthly_maintenance|Monthly Memory Palace maintenance. Run: python3 /Users/open/.openclaw/workspace/scripts/monthly-maintenance.py. Report summary."
        [9]="session_transcript|TRANSCRIPT PROCESSOR: Review new session transcripts from other agents. Extract knowledge and report findings."
        [10]="usage_snapshot|Run: cd /Users/open/.openclaw/workspace && python3 scripts/usage-snapshot.py >> logs/usage-snapshot.log 2>&1"
    )
    
    for i in $(seq 1 10); do
        IFS="|" read -r pid_name ptext <<< "${PROMPTS[$i]}"
        log "  [$i/10] $pid_name..."
        
        start_ms=$(python3 -c "import time; print(int(time.time() * 1000))")
        
        # Unique temp file per prompt ($$ is static within the script run)
        resp="/tmp/llama_bench_${$}_${i}.json"
        curl -s --max-time $REQUEST_TIMEOUT \
            -X POST "http://${SERVER_HOST}:${SERVER_PORT}/v1/chat/completions" \
            -H "Content-Type: application/json" \
            -d "{\"model\":\"local\",\"messages\":[{\"role\":\"user\",\"content\":\"$ptext\"}],\"max_tokens\":$MAX_TOKENS,\"temperature\":$TEMP,\"top_p\":$TOP_P}" \
            > "$resp" 2>/dev/null
        end_ms=$(python3 -c "import time; print(int(time.time() * 1000))")
        elapsed=$((end_ms - start_ms))
        
        if [ -s "$resp" ] && python3 -c "import json; d=json.load(open('$resp')); d.get('choices')" 2>/dev/null; then
            tokens=$(python3 -c "import json; d=json.load(open('$resp')); print(d.get('usage',{}).get('completion_tokens',0))" 2>/dev/null || echo 0)
            tps=$(python3 -c "import json; d=json.load(open('$resp')); t=d.get('usage',{}).get('completion_tokens',0); print(round(t/(${elapsed}/1000),1) if t and ${elapsed}>0 else 0)" 2>/dev/null || echo 0)
            preview=$(python3 -c "import json; d=json.load(open('$resp')); c=d['choices'][0]['message']['content'][:200] if d.get('choices') else ''; print(c.replace('\"','\\\"').replace('\n',' '))" 2>/dev/null || echo "")
            log "    -> ${tokens}t @ ${tps}t/s, ${elapsed}ms"
            python3 -c "
import json
d=json.load(open('$resp'))
c=d['choices'][0]['message']['content'][:200] if d.get('choices') else ''
obj={'model':'$model_name','size_gb':'$model_size_gb','ctx':$ctx,'prompt_id':'$pid_name','status':'success','elapsed_ms':$elapsed,'tokens_out':$tokens,'tok_per_s':$tps,'content_preview':c}
with open('$RESULTS','a') as f: f.write(json.dumps(obj)+'\n')
" 2>/dev/null
        else
            [ $elapsed -ge $(( REQUEST_TIMEOUT * 1000 )) ] && status="TIMEOUT" || status="ERROR"
            log "    -> $status after ${elapsed}ms"
            python3 -c "
import json
obj={'model':'$model_name','size_gb':'$model_size_gb','ctx':$ctx,'prompt_id':'$pid_name','status':'$status','elapsed_ms':$elapsed}
with open('$RESULTS','a') as f: f.write(json.dumps(obj)+'\n')
" 2>/dev/null
        fi
        rm -f "$resp"
    done
    
    # Context stress test
    log "Context stress test..."
    for test_ctx in 2048 4096 8192; do
        [ $test_ctx -gt $ctx ] && log "  SKIP ctx=$test_ctx (capped at $ctx)" && continue
        
        log "  ctx=$test_ctx..."
        kill $SERVER_PID 2>/dev/null || true
        sleep 5
        
        "$LLAMA_BUILD/llama-server" \
            -m "$model_path" --cache-type-k q8_0 --cache-type-v turbo3 \
            -ngl 99 -c "$test_ctx" -fa on \
            --host "$SERVER_HOST" --port "$SERVER_PORT" \
            >> "$stderr_log" 2>&1 &
        SERVER_PID=$!
        
        sleep 3
        if ! wait_for_server; then
            log "    -> OOM at ctx=$test_ctx"
            printf '{"model":"%s","ctx":%d,"status":"OOM"}\n' "$model_name" "$test_ctx" >> "$CTXRESULTS"
            break
        fi
        
        needle=$(generate_needle $test_ctx)
        resp="/tmp/needle_${$}_${test_ctx}.json"
        curl -s --max-time 60 \
            -X POST "http://${SERVER_HOST}:${SERVER_PORT}/v1/chat/completions" \
            -H "Content-Type: application/json" \
            -d "{\"model\":\"local\",\"messages\":[{\"role\":\"user\",\"content\":$(echo "$needle" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))' )}],\"max_tokens\":50,\"temperature\":0.1}" \
            > "$resp" 2>/dev/null
        
        if [ -s "$resp" ] && python3 -c "import json; d=json.load(open('$resp')); d.get('choices')" 2>/dev/null; then
            content=$(python3 -c "import json; d=json.load(open('$resp')); print(d['choices'][0]['message']['content'] if d.get('choices') else '')" 2>/dev/null || echo "")
            echo "$content" | grep -q "TURBO-7742" && st="PASS" || st="QUALITY_FAIL"
            log "    -> $st"
        else
            log "    -> TIMEOUT/ERROR"
            st="TIMEOUT"
        fi
        printf '{"model":"%s","ctx":%d,"status":"%s"}\n' "$model_name" "$test_ctx" "$st" >> "$CTXRESULTS"
        rm -f "$resp"
    done
    
    kill $SERVER_PID 2>/dev/null || true
    sleep 10
done

log_section "BENCHMARK COMPLETE"
log "Results: $(wc -l < $RESULTS 2>/dev/null || echo 0) lines"
log "Context: $(wc -l < $CTXRESULTS 2>/dev/null || echo 0) lines"
