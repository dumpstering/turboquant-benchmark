# TurboQuant Benchmark Log
Started: 2026-04-05 15:57 CDT
Host: Mac Mini M4 16GB (Darwin 25.3.0 arm64)

---

## PHASE 1: ENVIRONMENT SETUP

### 1a. Prerequisites
- Homebrew: ✅ 5.1.1
- CMake: ✅ installed
- HF Hub: ✅ OK (token cached)
- hf_transfer: ✅ installed
- Model dir: ✅ ~/models exists

### 1b. Llama.cpp Fork (TurboQuant)
- Path: ~/llama-build/llama-cpp-turboquant
- Build: bc05a68 (only 1 commit total, very behind upstream)
- llama-cli: ✅ works (AppleClang 17.0.0)
- llama-server: ✅ works
- GPU: MTL0 (Apple M4), unified memory, 12713 MB recommended max working set
- **Gemma 4 tokenizer fix: ❌ NOT in fork** (no gemma/tokenizer commits found)
  → Will SKIP gemma-3-4b-it (REMOVED)
  → Will TEST gemma-4-E4B (E4B quant may include its own tokenizer)

### 1c. Cron Inventory
- Found 16 cron jobs (all operational, no custom model payloads)
- Saved to ~/benchmark/cron-inventory.json
- No eval-prompts.json needed (cron jobs exist)

---

## PHASE 2: MODEL DOWNLOADS

### Disk at start: ~95GB free

### Models downloaded:
| Model | Size | Path |
|-------|------|------|
| Qwen3.5-9B-Q4_K_M | 5.3GB | Qwen3.5-9B-Q4_K_M.gguf |
| Qwen2.5-Coder-7B-Instruct-Q4_K_M | 4.4GB | Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf |
| Qwen2.5-7B-Instruct-Q4_K_M (split) | 4.4GB | qwen2.5-7b-instruct-q4_k_m-*.gguf |
| DeepSeek-R1-Distill-Qwen-7B-Q4_K_M | 4.4GB | DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf |
| Qwen2.5-Coder-14B-Instruct-Q4_K_M (split) | 8.4GB | qwen2.5-coder-14b-instruct-q4_k_m-*.gguf |
| gemma-4-E4B-it-Q4_K_M | 4.6GB | gemma-4-E4B-it-Q4_K_M.gguf |
| gemma-4-E4B-it-Q8_0 | 7.6GB | gemma-4-E4B-it-Q8_0.gguf |

### Skipped:
- Llama-3.3-70B: single 40GB+ file, too large for 16GB Mac Mini
- Qwen2.5-14B-Coder-GGUF: 404 not found on HF repos
- TheBloke/Mistral-7B-Instruct-v0.3: 404 (v0.2 available but old)
- gemma-3-4b-it: REMOVED (fork lacks tokenizer fix)

### Disk at end: ~54GB free

---

## PHASE 3: BENCHMARKING
