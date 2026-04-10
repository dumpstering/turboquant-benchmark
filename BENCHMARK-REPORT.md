# TurboQuant Benchmark Report
Generated: 2026-04-09 21:19 

## Executive Summary
- **Hardware:** Mac Mini M4 (16GB unified memory, ~12GB usable after macOS)
- **Software:** llama.cpp TurboQuant fork (feature/turboquant-kv-cache)
- **Quantization:** --cache-type-k q8_0 --cache-type-v turbo3 -ngl 99 -fa on
- **Models tested:** 4
- **Total benchmark results:** 59 model-prompt pairs

## Section 1: Model Loading Results

| Model | Size | Status | Successes | Failures |
|-------|------|--------|-----------|----------|
| DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 4.3 | LOADED | 25 | 1 |
| Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 4.3 | LOADED | 13 | 0 |
| gemma-4-E4B-it-Q4_K_M.gguf | 4.6 | LOADED | 10 | 0 |
| qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 3.7 | LOADED | 10 | 0 |

## Section 2: Performance Summary Table

| Rank | Model | Size (GB) | Avg tok/s | Avg Response (ms) | Max Context | Success Rate |
|------|-------|-----------|-----------|-------------------|-------------|-------------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 4.6 | 22.9 | 18977ms | 0 | 10/10 |
| 2 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 4.3 | 20.2 | 23459ms | 0 | 25/26 |
| 3 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 3.7 | 20.0 | 10918ms | 0 | 10/10 |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 4.3 | 18.6 | 8023ms | 0 | 13/13 |

## Section 3: Per-Cron-Job Rankings

### entity_update (entity_update)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 22.4 | 22839ms | 512 | ? |
| 2 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.1 | 25460ms | 512 | ? |
| 3 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 18.6 | 1939ms | 36 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 17.9 | 1229ms | 22 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 22.4 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### fact_promotion (fact_promotion)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.4 | 25039ms | 512 | ? |
| 2 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 19.6 | 8744ms | 171 | ? |
| 3 | gemma-4-E4B-it-Q4_K_M.gguf | 19.4 | 26432ms | 512 | ? |
| 4 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 18.7 | 1711ms | 32 | ? |

**Best:** DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf at 20.4 tok/s
**Worst:** qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf (error)

### market_pulse (market_pulse)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 21.9 | 7944ms | 174 | ? |
| 2 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.1 | 12614ms | 254 | ? |
| 3 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 19.9 | 25711ms | 512 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 17.4 | 2583ms | 45 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 21.9 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### memory_checkpoint (memory_checkpoint)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 23.7 | 19699ms | 466 | ? |
| 2 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.1 | 25442ms | 512 | ? |
| 3 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.0 | 4860ms | 97 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 11.4 | 525ms | 6 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 23.7 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### memory_consolidation (memory_consolidation)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 23.1 | 22165ms | 512 | ? |
| 2 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.8 | 21472ms | 446 | ? |
| 3 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.4 | 25128ms | 512 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 19.3 | 2436ms | 47 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 23.1 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### monthly_maintenance (monthly_maintenance)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 24.2 | 16624ms | 403 | ? |
| 2 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.7 | 13661ms | 283 | ? |
| 3 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.4 | 11189ms | 228 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 19.7 | 18833ms | 371 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 24.2 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### security_monitor (security_monitor)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 23.3 | 21951ms | 512 | ? |
| 2 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.4 | 25099ms | 512 | ? |
| 3 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.3 | 25276ms | 512 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 20.1 | 21778ms | 437 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 23.3 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### session_transcript (session_transcript)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 24.1 | 8338ms | 201 | ? |
| 2 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.5 | 20389ms | 417 | ? |
| 3 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.1 | 2634ms | 53 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 19.7 | 3506ms | 69 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 24.1 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)

### usage_snapshot (usage_snapshot)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 23.8 | 21501ms | 512 | ? |
| 2 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 20.7 | 12123ms | 251 | ? |
| 3 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.1 | 25479ms | 512 | ? |
| 4 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 19.9 | 11892ms | 237 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 23.8 tok/s
**Worst:** qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf (error)

### vault_reindex (vault_reindex)

| Rank | Model | tok/s | Response (ms) | Tokens | Quality |
|------|-------|-------|---------------|--------|---------|
| 1 | gemma-4-E4B-it-Q4_K_M.gguf | 23.0 | 22277ms | 512 | ? |
| 2 | qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf | 20.3 | 13305ms | 270 | ? |
| 3 | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf | 20.1 | 25481ms | 512 | ? |
| 4 | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf | 19.8 | 8480ms | 168 | ? |

**Best:** gemma-4-E4B-it-Q4_K_M.gguf at 23.0 tok/s
**Worst:** Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf (error)


## Section 4: MoE vs Dense Analysis

### Dense models

- **DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf** (4.3): 20.2 tok/s avg, max context 0, 25/26 prompts succeeded
- **Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf** (4.3): 18.6 tok/s avg, max context 0, 13/13 prompts succeeded
- **gemma-4-E4B-it-Q4_K_M.gguf** (4.6): 22.9 tok/s avg, max context 0, 10/10 prompts succeeded
- **qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf** (3.7): 20.0 tok/s avg, max context 0, 10/10 prompts succeeded


## Section 5: TurboQuant Context Impact

TurboQuant KV cache (q8_0/Turbo3 asymmetric) vs FP16 KV cache estimates:

| Model | Size (GB) | TurboQuant Max Context | Est. FP16 Max Context | Context Multiplier |
|-------|-----------|------------------------|------------------------|-------------------|

## Section 6: Final Recommendations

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


## Section 7: OpenClaw Integration Commands

*Draft -- DO NOT EXECUTE*

### Security Monitor (Hourly)
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit ee39ebf7-8625-4268-87ae-218a995afbf1
```
### Session Memory Checkpoint
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 1bcf4270-2683-4e0a-9d27-8203b5884c31
```
### 6hourly-usage-snapshot
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 781ee73b-99a7-4383-bfc8-494fcfb7e4ac
```
### Session Transcript Processor
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 8a61bdf9-9471-4381-bc40-b5394a0c9110
```
### Memory Consolidation (Daily)
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 050c4767-3e40-44a7-85b5-17f00013ef49
```
### QMD Vault Reindex
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 57fb0ed0-d707-4a34-a071-67f36b628522
```
### daily-usage-snapshot
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 002587f5-4191-4d04-908b-b85dd3c07488
```
### Memory Palace Maintenance
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 3cbb2942-2378-46a0-915d-1908db5667f8
```
### Morning Market Pulse
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit d3ccb8ac-e64e-4864-afbb-64ad27b30908
```
### gemini-takeout-fact-export
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 723431e3-7462-4d94-b567-55f58aa69bc2
```
### Weekly Memory Maintenance
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 40ed8f8d-82e9-4fff-9ab0-c67f96bb32f7
```
### Entity Page Updater (Weekly)
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 4a5d57bd-cc28-4931-9eee-64ce2730e6eb
```
### Fact Promotion (Weekly)
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 6c3bb6c9-a506-4d38-8ff6-6c5c467f506d
```
### Memory Palace Monthly
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit fc158d1e-6891-4d75-b2ec-058ecaf5a50b
```
### Monthly Security Audit
```
# Currently: placeholder
# Recommend: placeholder
# Speed: X tok/s
# openclaw cron edit 72ac0c32-102a-4318-81bc-54f0df341e1e
```

## Section 8: Hardware Upgrade Path

### Upgrading to Mac Mini M4 24GB
EightGB extra gives approx. six hundred MB more for KV cache/runtime
Viable additions: Gemma 4 26B-A4B at full context, Qwen3.5-14B-Instruct with larger context

### Upgrading to Mac Mini M4 Pro 48GB
ThirtyTwoGB extra over current 16GB
Viable additions: Llama 3.3 70B Q4_K_M at extended context, Gemma 4 26B-A4B at 128K context, Qwen3.5-14B at 32K+

---

*Report generated from benchmark data. Run `python3 generate-report.py` to regenerate after benchmark completes.*
