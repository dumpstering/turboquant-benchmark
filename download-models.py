#!/usr/bin/env python3
"""Download all benchmark models to ~/models/"""
import os
import sys
from datetime import datetime

os.environ['HF_HUB_ENABLE_HF_TRANSFER'] = '1'
from huggingface_hub import hf_hub_download

LOG = '/Users/open/benchmark/benchmark-log.md'

def log(msg):
    ts = datetime.now().strftime('%Y-%m-%d %H:%M %Z')
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG, 'a') as f:
        f.write(line + '\n')

# Check what's already there
existing = {}
if os.path.exists('/Users/open/models'):
    for f in os.listdir('/Users/open/models'):
        if f.endswith('.gguf'):
            size = os.path.getsize(f'/Users/open/models/{f}')
            if size > 100_000_000:  # > 100MB
                existing[f] = size / 1e9
                log(f"EXISTS: {f} ({existing[f]:.2f} GB)")

models = [
    # Tier 1 -- Daily Drivers
    ('unsloth/Qwen3.5-9B-GGUF', 'Qwen3.5-9B-Q4_K_M.gguf'),
    ('unsloth/Qwen2.5-Coder-7B-Instruct-GGUF', 'Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf'),
    ('unsloth/gemma-4-E4B-it-GGUF', 'gemma-4-E4B-it-Q4_K_M.gguf'),
    ('unsloth/gemma-4-E4B-it-GGUF', 'gemma-4-E4B-it-Q8_0.gguf'),
    ('unsloth/Meta-Llama-3.1-8B-Instruct-GGUF', 'Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf'),
    ('unsloth/Mistral-Small-3.1-24B-Instruct-2503-GGUF', 'Mistral-Small-3.1-24B-Instruct-2503-Q4_K_M.gguf'),
    ('unsloth/DeepSeek-R1-Distill-Qwen-8B-GGUF', 'DeepSeek-R1-Distill-Qwen-8B-Q4_K_M.gguf'),
    ('unsloth/Qwen3.5-4B-GGUF', 'Qwen3.5-4B-Q4_K_M.gguf'),
    ('unsloth/gemma-4-E2B-it-GGUF', 'gemma-4-E2B-it-Q8_0.gguf'),
    # Tier 2 -- MoE
    ('unsloth/gemma-4-26B-A4B-it-GGUF', 'gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf'),
    ('unsloth/gemma-4-26B-A4B-it-GGUF', 'gemma-4-26B-A4B-it-UD-Q2_K_XL.gguf'),
    ('unsloth/Qwen3.5-35B-A3B-GGUF', 'Qwen3.5-35B-A3B-UD-Q2_K_XL.gguf'),
    # Tier 3 -- Stretch
    ('unsloth/gemma-3-12b-it-qat-GGUF', 'gemma-3-12b-it-qat-Q4_K_M.gguf'),
    ('unsloth/Qwen2.5-14B-Instruct-GGUF', 'Qwen2.5-14B-Instruct-Q4_K_M.gguf'),
    ('unsloth/Qwen3.5-9B-GGUF', 'Qwen3.5-9B-Q8_0.gguf'),
    # Already have
    ('Qwen/Qwen2.5-7B-Instruct-GGUF', 'qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf'),
    ('Qwen/Qwen2.5-7B-Instruct-GGUF', 'qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf'),
]

log("=== PHASE 2: Downloads ===")
log(f"Disk: {os.popen('df -h / | tail -1').read().strip()}")

total = 0
failed = []
skipped = 0

for repo, fname in models:
    dest = f'/Users/open/models/{fname}'
    if os.path.exists(dest) and os.path.getsize(dest) > 100_000_000:
        log(f"SKIP (exists): {fname}")
        skipped += 1
        continue
    
    log(f"DOWNLOADING {fname} from {repo}...")
    try:
        path = hf_hub_download(
            repo_id=repo,
            filename=fname,
            local_dir='/Users/open/models/',
        )
        size_gb = os.path.getsize(path) / 1e9
        total += size_gb
        log(f"  -> {size_gb:.2f} GB | {path}")
        log(f"  Disk: {os.popen('df -h / | tail -1').read().strip()}")
    except Exception as e:
        err = str(e)[:100]
        log(f"  FAILED: {err}")
        failed.append((repo, fname, err))

log(f"\n=== Done ===")
log(f"Downloaded: {total:.2f} GB")
log(f"Skipped (exists): {skipped}")
log(f"Failed: {len(failed)}")
for r, f, e in failed:
    log(f"  FAILED: {r}/{f} -- {e}")
log(f"Final disk: {os.popen('df -h / | tail -1').read().strip()}")
