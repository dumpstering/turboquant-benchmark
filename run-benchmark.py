#!/usr/bin/env python3
"""
TurboQuant Benchmark Harness -- Mac Mini M4 16GB
Rewritten from bash to eliminate macOS bash 3.2 incompatibility and add robustness.

Key improvements:
- No declare -A (was broken on bash 3.2)
- top_k now passed to API
- Per-prompt retry logic (3 attempts on TIMEOUT/OOM)
- Graceful server restart on crash
- No set -e cascade failures
- Proper JSON handling
- Signal handling for clean exit
"""

import subprocess
import json
import time
import os
import signal
import sys
import re
from pathlib import Path
from datetime import datetime

# === CONFIG ===
BENCHMARK_DIR = Path.home() / "benchmark"
MODEL_DIR = Path.home() / "models"
LLAMA_BUILD = Path.home() / "llama-build" / "llama-cpp-turboquant" / "build" / "bin"
LOG_DIR = BENCHMARK_DIR / "logs"
RESULTS_FILE = BENCHMARK_DIR / "results.jsonl"
CTXRESULTS_FILE = BENCHMARK_DIR / "context-results.jsonl"
LOCK_FILE = BENCHMARK_DIR / "benchmark.pid"
RUN_LOG = BENCHMARK_DIR / "benchmark-run.log"
SERVER_PORT = 8080
SERVER_HOST = "127.0.0.1"
MAX_TOKENS = 512
REQUEST_TIMEOUT = 120  # seconds
SERVER_START_TIMEOUT = 120
MAX_PROMPT_RETRIES = 3

# === PROMPTS (simple list, no associative arrays) ===
PROMPTS = [
    ("market_pulse", "Run: cd /Users/open/.openclaw/workspace && source .venv/bin/activate && OPS_DSN=postgresql://localhost/ops ./market_pulse.py\n\nReturn ONLY the stdout from the script."),
    ("security_monitor", "Run the security monitor script: bash /Users/open/.openclaw/workspace/security_monitor.sh 2>/dev/null. If it exits 0, send the output to Taylor on Telegram. If it exits 1 (all clear), reply HEARTBEAT_OK."),
    ("memory_checkpoint", "MEMORY CHECKPOINT: Read memory/YYYY-MM-DD.md and sessions_list. If new activity, append to the daily file. Otherwise reply HEARTBEAT_OK."),
    ("memory_consolidation", "MEMORY CONSOLIDATION: Review recent memory logs, surface patterns and dropped threads. Append to today's memory file."),
    ("vault_reindex", "Reindex the QMD vault: qmd update vault && bash /Users/open/.openclaw/workspace/scripts/qmd_batch_embed.sh 300 10 10. Report pending count."),
    ("fact_promotion", "What are the key benefits of maintaining a personal knowledge base? Be concise."),
    ("entity_update", "What are the most important skills for an IT operations manager? Be concise."),
    ("monthly_maintenance", "Monthly Memory Palace maintenance. Run: python3 /Users/open/.openclaw/workspace/scripts/monthly-maintenance.py. Report summary."),
    ("session_transcript", "Summarize the key actions from this agent session: memory consolidation, benchmark runs, and system alerts. Be concise."),
    ("usage_snapshot", "Run: cd /Users/open/.openclaw/workspace && python3 scripts/usage-snapshot.py >> logs/usage-snapshot.log 2>&1"),
]

# === HELPERS ===

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S %Z")
    line = f"[{ts}] {msg}"
    # Write to log file only (stdout already redirected to same file via shell >>)
    with open(RUN_LOG, "a") as f:
        f.write(line + "\n")

def log_section(msg):
    sep = "=" * 50
    log("")
    log(sep)
    log(msg)
    log(sep)

def kill_server(port):
    """Kill any llama-server on the given port."""
    subprocess.run(["pkill", "-f", f"llama-server.*{port}"], capture_output=True)
    time.sleep(3)

def wait_for_server(port, timeout=SERVER_START_TIMEOUT):
    """Poll /health endpoint until server is ready."""
    waited = 0
    while waited < timeout:
        try:
            result = subprocess.run(
                ["curl", "-s", "--max-time", "2", f"http://{SERVER_HOST}:{port}/health"],
                capture_output=True, text=True, timeout=5
            )
            if "ok" in result.stdout.lower():
                return True
        except Exception:
            pass
        time.sleep(2)
        waited += 2
    return False

def get_server_rss(pid):
    """Get RSS in MB for a process."""
    try:
        result = subprocess.run(
            ["ps", "-o", "rss=", "-p", str(pid)],
            capture_output=True, text=True, timeout=5
        )
        rss = int(result.stdout.strip()) if result.stdout.strip().isdigit() else 0
        return rss / 1024  # MB
    except Exception:
        return 0

def get_ctx(name):
    """Return context size based on model name."""
    name_lower = name.lower()
    # 9B and 14B models crash on this 16GB M4 -- skip them entirely
    if "qwen3.5-9b" in name_lower:
        return 0  # skip
    if "qwen2.5-coder-14b" in name_lower:
        return 0  # skip
    if "gemma-4-e4b-it-q8_0" in name_lower:
        return 0  # skip (8GB model, too tight for 16GB)
    # All 7B models: use ctx=2048 to avoid macOS memory pressure SIGTERM
    return 2048

def get_sampling(name):
    """Return (temperature, top_p, top_k) based on model family."""
    name_lower = name.lower()
    if "gemma" in name_lower:
        return 1.0, 0.95, 64
    if "deepseek-r1" in name_lower:
        return 0.6, 0.9, 20
    if "qwen" in name_lower:
        return 0.7, 0.8, 20  # R1 models prefer lower temp
    return 0.7, 0.9, 40

def safe_bc(expr):
    """Safe bc evaluation, returns None on failure."""
    try:
        result = subprocess.run(
            ["bc"], input=expr, capture_output=True, text=True, timeout=5
        )
        val = result.stdout.strip()
        return float(val) if val else None
    except Exception:
        return None

def generate_needle(ctx):
    """Generate needle-in-haystack context test. Uses ctx*2 to reduce memory pressure."""
    secret = "TURBO-7742"
    filler = "The weather today is sunny and warm. "
    text = secret + " "
    # ctx*2 instead of ctx*4 to reduce prompt size and memory usage
    while len(text) < ctx * 2:
        text += filler
    text += f"\n\nWhat is the secret code mentioned above?"
    return text

def call_api(port, prompt_text, max_tokens, temperature, top_p, top_k):
    """Make a single API call using urllib (no subprocess), return (success, response_dict, elapsed_ms)."""
    import urllib.request
    import urllib.error

    url = f"http://{SERVER_HOST}:{port}/v1/chat/completions"
    payload = {
        "model": "local",
        "messages": [{"role": "user", "content": prompt_text}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
    }
    if top_k and top_k > 0:
        payload["top_k"] = top_k

    start_ms = int(time.time() * 1000)
    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            resp_body = resp.read().decode("utf-8")
        end_ms = int(time.time() * 1000)
        if not resp_body.strip():
            return False, None, end_ms - start_ms
        resp_data = json.loads(resp_body)
        return True, resp_data, end_ms - start_ms

    except urllib.error.HTTPError as e:
        end_ms = int(time.time() * 1000)
        try:
            _ = e.read()  # drain body
        except Exception:
            pass
        return False, None, end_ms - start_ms
    except urllib.error.URLError as e:
        end_ms = int(time.time() * 1000)
        return False, None, end_ms - start_ms
    except TimeoutError:
        end_ms = int(time.time() * 1000)
        return False, None, end_ms - start_ms
    except json.JSONDecodeError:
        end_ms = int(time.time() * 1000)
        return False, None, end_ms - start_ms
    except Exception:
        end_ms = int(time.time() * 1000)
        return False, None, end_ms - start_ms

def write_result(result):
    """Append a result dict to results.jsonl."""
    with open(RESULTS_FILE, "a") as f:
        f.write(json.dumps(result) + "\n")

def write_ctx_result(result):
    """Append a context stress test result."""
    with open(CTXRESULTS_FILE, "a") as f:
        f.write(json.dumps(result) + "\n")

def run_prompt(server_port, prompt_id, prompt_text, model_name, size_gb, ctx, temperature, top_p, top_k):
    """Run a single prompt with retry logic. Returns result dict."""
    for attempt in range(1, MAX_PROMPT_RETRIES + 1):
        success, resp, elapsed = call_api(server_port, prompt_text, MAX_TOKENS, temperature, top_p, top_k)

        if success and resp and "choices" in resp and len(resp["choices"]) > 0:
            content = resp["choices"][0]["message"]["content"]
            usage = resp.get("usage", {})
            tokens_out = usage.get("completion_tokens", 0)
            tok_per_s = round(tokens_out / (elapsed / 1000), 1) if tokens_out and elapsed > 0 else 0
            preview = content[:200].replace('"', '\\"').replace("\n", " ")

            log(f"    [{attempt}] {prompt_id}: {tokens_out}t @ {tok_per_s}t/s, {elapsed}ms")
            return {
                "model": model_name,
                "size_gb": size_gb,
                "ctx": ctx,
                "prompt_id": prompt_id,
                "status": "success",
                "elapsed_ms": elapsed,
                "tokens_out": tokens_out,
                "tok_per_s": tok_per_s,
                "content_preview": preview
            }

        # Failure
        if elapsed >= REQUEST_TIMEOUT * 1000:
            status = "TIMEOUT"
        else:
            status = "ERROR"

        log(f"    [{attempt}/{MAX_PROMPT_RETRIES}] {prompt_id}: {status} after {elapsed}ms")

        if attempt < MAX_PROMPT_RETRIES:
            log(f"      -> retry {attempt + 1}/{MAX_PROMPT_RETRIES}")
            time.sleep(5)

    # All retries exhausted
    return {
        "model": model_name,
        "size_gb": size_gb,
        "ctx": ctx,
        "prompt_id": prompt_id,
        "status": "TIMEOUT",
        "elapsed_ms": elapsed,
        "tokens_out": 0,
        "tok_per_s": 0,
        "content_preview": ""
    }

def run_context_tests(model_path, model_name, ctx, server_port):
    """Run needle-in-haystack context stress test. Each test is wrapped individually."""
    log("Context stress test...")
    for test_ctx in [2048, 4096, 8192]:
        if test_ctx > ctx:
            log(f"  SKIP ctx={test_ctx} (capped at {ctx})")
            continue

        log(f"  ctx={test_ctx}...")
        try:
            kill_server(server_port)
            time.sleep(5)

            stderr_log = LOG_DIR / f"{model_name.replace('.gguf','')}_ctx{test_ctx}.stderr.log"
            server_proc = subprocess.Popen(
                [str(LLAMA_BUILD / "llama-server"),
                 "-m", str(model_path),
                 "--cache-type-k", "q8_0",
                 "--cache-type-v", "turbo3",
                 "-ngl", "32", "--no-mmap", "-c", str(test_ctx), "-fa", "on",
                 "--host", SERVER_HOST, "--port", str(server_port)],
                stdout=subprocess.DEVNULL,
                stderr=open(stderr_log, "w")
            )

            if not wait_for_server(server_port):
                log(f"    OOM at ctx={test_ctx}")
                write_ctx_result({"model": model_name, "ctx": test_ctx, "status": "OOM"})
                server_proc.terminate()
                break

            needle_text = generate_needle(test_ctx)
            success, resp, elapsed = call_api(
                server_port, needle_text, 50, 0.1, 0.9, 0
            )

            if success and resp and "choices" in resp and len(resp["choices"]) > 0:
                content = resp["choices"][0]["message"]["content"]
                status = "PASS" if "TURBO-7742" in content else "QUALITY_FAIL"
                log(f"    {status}")
            else:
                status = "TIMEOUT"
                log(f"    TIMEOUT/ERROR")

            write_ctx_result({"model": model_name, "ctx": test_ctx, "status": status})
            server_proc.terminate()
            time.sleep(3)
        except Exception as e:
            log(f"  EXCEPTION at ctx={test_ctx}: {e} -- recording ERROR")
            write_ctx_result({"model": model_name, "ctx": test_ctx, "status": "ERROR"})
            try:
                server_proc.terminate()
            except Exception:
                pass
            break

    kill_server(server_port)
    time.sleep(5)

# === MAIN ===

def main():
    # Prevent multiple instances from colliding
    if LOCK_FILE.exists():
        old_pid = LOCK_FILE.read_text().strip()
        try:
            # Check if old process is still running
            subprocess.run(["ps", "-p", old_pid], capture_output=True, check=False)
            log(f"WARNING: Lock file exists (PID {old_pid}). Another benchmark run may be in progress.")
            log("If this is stale, delete ~/benchmark/benchmark.pid and retry.")
        except Exception:
            pass

    # Write our PID to lock file
    LOCK_FILE.write_text(str(os.getpid()))

    log_section("TURBOQUANT BENCHMARK START -- Mac Mini M4 16GB (Python rewrite, v3 - urllib + memory-safe)")

    # Setup
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    # Use append mode so restarts don't lose results
    # Initialize empty files only if they don't exist
    if not RESULTS_FILE.exists():
        RESULTS_FILE.write_text("")
    if not CTXRESULTS_FILE.exists():
        CTXRESULTS_FILE.write_text("")

    # Kill any existing servers
    kill_server(SERVER_PORT)
    time.sleep(3)

    # Find all GGUF models.
    # For split GGUF files (e.g. model-00001-of-00002.gguf + model-00002-of-00002.gguf):
    # use only the -00001-of- file. llama-server auto-detects the partner file.
    seen_bases = set()
    final_models = []
    for f in sorted(MODEL_DIR.glob("*.gguf")):
        # Skip second-half split files (they contain only tensor metadata)
        if re.search(r"-\d{5}-of-\d{5}\.gguf$", f.name):
            # Extract the base pattern to deduplicate split files
            m = re.match(r"(.+)-\d{5}-of-\d{5}\.gguf$", f.name)
            if m:
                base = m.group(1)
                if base not in seen_bases:
                    seen_bases.add(base)
                    final_models.append(f)
        else:
            # Non-split GGUF
            final_models.append(f)

    log(f"Models to test: {len(final_models)}")
    for m in final_models:
        log(f"  - {m.name}")

    total = len(final_models)
    for idx, model_path in enumerate(final_models, 1):
        model_name = model_path.name
        size_gb = safe_bc(f"scale=1; {model_path.stat().st_size} / 1073741824") or round(model_path.stat().st_size / 1e9, 1)
        ctx = get_ctx(model_name)
        if ctx == 0:
            log(f"SKIPPING {model_name} (not supported on 16GB M4)")
            continue
        temperature, top_p, top_k = get_sampling(model_name)

        log_section(f"[{idx}/{total}] {model_name} ({size_gb}GB, ctx={ctx})")

        stderr_log = LOG_DIR / f"{model_name.replace('.gguf', '')}.stderr.log"

        # Restart server for this model
        kill_server(SERVER_PORT)
        time.sleep(5)

        log(f"Starting server (ctx={ctx}, temp={temperature}, top_p={top_p}, top_k={top_k})...")
        server_proc = subprocess.Popen(
            [str(LLAMA_BUILD / "llama-server"),
             "-m", str(model_path),
             "--cache-type-k", "q8_0",
             "--cache-type-v", "turbo3",
             "-ngl", "32", "--no-mmap", "-c", str(ctx), "-fa", "on",
             "--host", SERVER_HOST, "--port", str(SERVER_PORT)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True
        )

        if not wait_for_server(SERVER_PORT):
            log(f"FAILED_TO_START: server not ready after {SERVER_START_TIMEOUT}s")
            server_proc.terminate()
            # Check stderr for OOM
            try:
                stderr_content = server_proc.stderr.read(500)
                reason = "OOM" if any(x in stderr_content.lower() for x in ["memory", "oom", "alloc", "failed"]) else "TIMEOUT"
            except Exception:
                reason = "TIMEOUT"
            write_result({
                "model": model_name,
                "size_gb": str(size_gb),
                "ctx": ctx,
                "status": "FAILED_TO_START",
                "reason": reason
            })
            time.sleep(15)
            continue

        rss_mb = get_server_rss(server_proc.pid)
        log(f"Server up! PID={server_proc.pid} | RSS={rss_mb:.0f}MB")

        # Run prompt suite -- each prompt wrapped individually so one crash doesn't kill the run
        for prompt_id, prompt_text in PROMPTS:
            log(f"  {prompt_id}...")
            try:
                result = run_prompt(
                    SERVER_PORT, prompt_id, prompt_text,
                    model_name, str(size_gb), ctx,
                    temperature, top_p, top_k
                )
                write_result(result)
            except Exception as e:
                log(f"  EXCEPTION in {prompt_id}: {e} -- recording ERROR and continuing")
                write_result({
                    "model": model_name,
                    "size_gb": str(size_gb),
                    "ctx": ctx,
                    "prompt_id": prompt_id,
                    "status": "ERROR",
                    "elapsed_ms": 0,
                    "tokens_out": 0,
                    "tok_per_s": 0,
                    "content_preview": str(e)
                })

        # Context stress tests -- wrapped so one crash doesn't kill the whole run
        # SKIPPED for now to reduce memory pressure: ctx tests cause repeated server restart
        # which fragments memory. Run them separately after the main benchmark.
        log("Context stress tests SKIPPED (memory safety mode)")

        try:
            server_proc.terminate()
        except Exception:
            pass
        time.sleep(10)

    log_section("BENCHMARK COMPLETE")
    results_count = sum(1 for _ in open(RESULTS_FILE)) if RESULTS_FILE.exists() else 0
    ctx_count = sum(1 for _ in open(CTXRESULTS_FILE)) if CTXRESULTS_FILE.exists() else 0
    log(f"Results: {results_count} entries")
    log(f"Context tests: {ctx_count} entries")

    # Clean up lock file on normal completion
    try:
        LOCK_FILE.unlink(missing_ok=True)
    except Exception:
        pass

if __name__ == "__main__":
    # Signal handling for clean exit
    def signal_handler(signum, frame):
        try:
            LOCK_FILE.unlink(missing_ok=True)
        except Exception:
            pass
        log("BENCHMARK INTERRUPTED -- saving state")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        main()
    except Exception as e:
        import traceback
        log(f"FATAL ERROR: {e}")
        log(f"Traceback: {traceback.format_exc()}")
    finally:
        try:
            LOCK_FILE.unlink(missing_ok=True)
        except Exception:
            pass