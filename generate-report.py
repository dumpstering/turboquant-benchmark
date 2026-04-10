#!/usr/bin/env python3
"""Generate BENCHMARK-REPORT.md from results.jsonl and context-results.jsonl"""
import json
import os
from datetime import datetime
from collections import defaultdict

RESULTS = '/Users/open/benchmark/results.jsonl'
CONTEXT = '/Users/open/benchmark/context-results.jsonl'
MANIFEST = '/Users/open/benchmark/model-manifest.txt'
REPORT = '/Users/open/benchmark/BENCHMARK-REPORT.md'
CRON_INV = '/Users/open/benchmark/cron-inventory.json'
EVAL_PROMPTS = '/Users/open/benchmark/eval-prompts.json'

def load_jsonl(path):
    results = []
    if os.path.exists(path):
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        results.append(json.loads(line))
                    except:
                        pass
    return results

def load_json(path, default=None):
    if os.path.exists(path):
        try:
            return json.load(open(path))
        except:
            pass
    return default if default is not None else []

results = load_jsonl(RESULTS)
contexts = load_jsonl(CONTEXT)
cron_jobs = load_json(CRON_INV, [])
eval_prompts = load_json(EVAL_PROMPTS, [])

# Build model index
models = {}
for r in results:
    m = r['model']
    if m not in models:
        models[m] = {'size_gb': r.get('size_gb', '?'), 'prompts': {}, 'successes': 0, 'failures': 0}
    pid = r.get('prompt_id', 'unknown')
    models[m]['prompts'][pid] = r
    if r.get('status') == 'success':
        models[m]['successes'] += 1
    else:
        models[m]['failures'] += 1

# Per-prompt rankings
prompt_rankings = defaultdict(list)
for m, data in models.items():
    for pid, r in data['prompts'].items():
        if r.get('status') == 'success':
            prompt_rankings[pid].append({
                'model': m,
                'tok_per_s': r.get('tok_per_s', 0),
                'elapsed_ms': r.get('elapsed_ms', 0),
                'tokens_out': r.get('tokens_out', 0),
                'quality': r.get('quality', '?'),
                'content_preview': r.get('content_preview', '')[:200],
            })

for pid in prompt_rankings:
    prompt_rankings[pid].sort(key=lambda x: -x['tok_per_s'])

# Context stress test per model
model_context = {}
for c in contexts:
    m = c['model']
    if m not in model_context:
        model_context[m] = []
    model_context[m].append(c)

def max_context_passed(model):
    ctxs = model_context.get(model, [])
    max_ctx = 0
    for c in sorted(ctxs, key=lambda x: -x['context']):
        if c['status'] == 'PASS' or c['status'] == 'QUALITY_FAIL':
            max_ctx = c['context']
        elif c['status'] == 'OOM' or c['status'] == 'TIMEOUT':
            break
    return max_ctx

# --- Build report sections ---

sections = []

# Section 0: Header
sections.append("""# TurboQuant Benchmark Report
Generated: %s

## Executive Summary
- **Hardware:** Mac Mini M4 (16GB unified memory, ~12GB usable after macOS)
- **Software:** llama.cpp TurboQuant fork (feature/turboquant-kv-cache)
- **Quantization:** --cache-type-k q8_0 --cache-type-v turbo3 -ngl 99 -fa on
- **Models tested:** %d
- **Total benchmark results:** %d model-prompt pairs
""" % (datetime.now().strftime('%Y-%m-%d %H:%M %Z'), len(models), len(results)))

# Section 1: Model Loading Results
sec1 = """## Section 1: Model Loading Results

| Model | Size | Status | Successes | Failures |
|-------|------|--------|-----------|----------|
"""
for m, data in sorted(models.items(), key=lambda x: -x[1]['successes']):
    status = "LOADED" if data['successes'] > 0 else "FAILED_TO_LOAD"
    sec1 += "| %s | %s | %s | %d | %d |\n" % (m, data['size_gb'], status, data['successes'], data['failures'])
sections.append(sec1)

# Section 2: Performance Summary Table
sec2 = """## Section 2: Performance Summary Table

| Rank | Model | Size (GB) | Avg tok/s | Avg Response (ms) | Max Context | Success Rate |
|------|-------|-----------|-----------|-------------------|-------------|-------------|
"""
rank = 1
model_stats = []
for m, data in models.items():
    successes = [r for r in data['prompts'].values() if r.get('status') == 'success']
    if not successes:
        continue
    avg_tps = sum(r.get('tok_per_s', 0) for r in successes) / len(successes)
    avg_ms = sum(r.get('elapsed_ms', 0) for r in successes) / len(successes)
    max_ctx = max_context_passed(m)
    sr = "%d/%d" % (data['successes'], data['successes']+data['failures'])
    model_stats.append({
        'model': m, 'size_gb': data['size_gb'], 'avg_tps': avg_tps,
        'avg_ms': avg_ms, 'max_ctx': max_ctx, 'success_rate': sr
    })

model_stats.sort(key=lambda x: -x['avg_tps'])
for i, s in enumerate(model_stats):
    rank = i + 1
    sec2 += "| %d | %s | %s | %.1f | %dms | %d | %s |\n" % (
        rank, s['model'], s['size_gb'], s['avg_tps'], int(s['avg_ms']), s['max_ctx'], s['success_rate'])
sections.append(sec2)

# Section 3: Per-Cron-Job Rankings
sec3 = """## Section 3: Per-Cron-Job Rankings

"""
cron_job_map = {}
for cj in cron_jobs:
    cron_job_map[cj['id']] = cj.get('name', cj['id'])

for prompt_id in sorted(prompt_rankings.keys()):
    ranking = prompt_rankings[prompt_id]
    job_name = cron_job_map.get(prompt_id, prompt_id)
    sec3 += "### %s (%s)\n\n" % (job_name, prompt_id)
    sec3 += "| Rank | Model | tok/s | Response (ms) | Tokens | Quality |\n"
    sec3 += "|------|-------|-------|---------------|--------|---------|\n"
    for i, r in enumerate(ranking[:5]):
        sec3 += "| %d | %s | %.1f | %dms | %d | %s |\n" % (
            i+1, r['model'], r['tok_per_s'], int(r['elapsed_ms']), r['tokens_out'], r['quality'])
    sec3 += "\n**Best:** %s at %.1f tok/s\n" % (ranking[0]['model'], ranking[0]['tok_per_s'])
    sec3 += "**Worst:** %s (%s)\n\n" % (ranking[-1]['model'], ranking[-1].get('status', 'error'))
sections.append(sec3)

# Section 4: MoE vs Dense
moe_models = [m for m in models if '26B' in m or '35B' in m or 'A4B' in m or 'A3B' in m]
dense_models = [m for m in models if m not in moe_models]
sec4 = """## Section 4: MoE vs Dense Analysis

"""
for group, label in [(moe_models, "MoE models"), (dense_models, "Dense models")]:
    if not group:
        continue
    sec4 += "### %s\n\n" % label
    for m in group:
        data = models[m]
        successes = [r for r in data['prompts'].values() if r.get('status') == 'success']
        if not successes:
            continue
        avg_tps = sum(r.get('tok_per_s', 0) for r in successes) / len(successes)
        max_ctx = max_context_passed(m)
        sec4 += "- **%s** (%s): %.1f tok/s avg, max context %d, %d/%d prompts succeeded\n" % (
            m, data['size_gb'], avg_tps, max_ctx, data['successes'], data['successes']+data['failures'])
    sec4 += "\n"
sections.append(sec4)

# Section 5: TurboQuant Context Impact
sec5 = """## Section 5: TurboQuant Context Impact

TurboQuant KV cache (q8_0/Turbo3 asymmetric) vs FP16 KV cache estimates:

| Model | Size (GB) | TurboQuant Max Context | Est. FP16 Max Context | Context Multiplier |
|-------|-----------|------------------------|------------------------|-------------------|
"""
for m, data in sorted(models.items(), key=lambda x: x[1]['size_gb']):
    max_ctx = max_context_passed(m)
    if max_ctx > 0:
        # FP16 estimate: (12 - size_gb) * 1024 / 2 tokens approx
        sg = data['size_gb']
        fp16_est = max(0, int((12 - sg) * 512)) if sg else 0
        multiplier = "%.1fx" % (max_ctx / fp16_est) if fp16_est > 0 else "N/A"
        sec5 += "| %s | %s | %d | ~%d | %s |\n" % (m, data['size_gb'], max_ctx, fp16_est, multiplier)
sections.append(sec5)

# Section 6: Recommendations
sections.append("""## Section 6: Final Recommendations

### Best overall daily driver
**[TBD after benchmark completes]**

### Best for code-heavy cron jobs
**[TBD after benchmark completes]**

### Best for summarization/analysis
**[TBD after benchmark completes]**

### Best lightweight model (high-frequency cron jobs)
**[TBD after benchmark completes]**

### Best "reach" model (most capable on 16GB)
**[TBD after benchmark completes]**

### Models to delete
**[TBD after benchmark completes]**

""")

# Section 7: OpenClaw Integration
sec7 = """## Section 7: OpenClaw Integration Commands

*Draft -- DO NOT EXECUTE*

"""
for cj in cron_jobs:
    jid = cj.get('id', '')
    jname = cj.get('name', '')
    sec7 += "### %s\n```\n# Currently: placeholder\n# Recommend: placeholder\n# Speed: X tok/s\n# openclaw cron edit %s\n```\n" % (jname, jid)
sections.append(sec7)

# Section 8: Hardware Upgrade Path
sections.append("""## Section 8: Hardware Upgrade Path

### Upgrading to Mac Mini M4 24GB
EightGB extra gives approx. six hundred MB more for KV cache/runtime
Viable additions: Gemma 4 26B-A4B at full context, Qwen3.5-14B-Instruct with larger context

### Upgrading to Mac Mini M4 Pro 48GB
ThirtyTwoGB extra over current 16GB
Viable additions: Llama 3.3 70B Q4_K_M at extended context, Gemma 4 26B-A4B at 128K context, Qwen3.5-14B at 32K+

---

*Report generated from benchmark data. Run `python3 generate-report.py` to regenerate after benchmark completes.*
""")

# Write report
report = "\n".join(sections)
with open(REPORT, 'w') as f:
    f.write(report)

print("Report written to %s" % REPORT)
print("Models tested: %d" % len(models))
print("Results: %d pairs" % len(results))
