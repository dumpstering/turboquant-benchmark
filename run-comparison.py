#!/usr/bin/env python3
"""
Model comparison runner: evaluates all models on the same prompts.
Run locally: python3 run-comparison.py

Outputs: comparison-results.jsonl with per-model per-prompt timing and output.
"""
import json
import time
import urllib.request
import urllib.error
import os
import sys

LLAMA_PORT = 8080
LLAMA_URL = f"http://127.0.0.1:{LLAMA_PORT}/completion"

MODELS_LOCAL = [
    {
        "id": "gemma-4-E4B-it",
        "name": "Gemma 4 E4B",
        "type": "local",
        "model_file": "gemma-4-E4B-it-Q4_K_M.gguf",
        "temp": 1.0,
        "top_p": 0.95,
        "top_k": 64,
        "max_tokens": 512,
    },
    {
        "id": "deepseek-r1-7b",
        "name": "DeepSeek R1 Distill 7B",
        "type": "local",
        "model_file": "DeepSeek-R1-Distill-Qwen-7B-Q4_K_M.gguf",
        "temp": 0.6,
        "top_p": 0.9,
        "top_k": 20,
        "max_tokens": 512,
    },
    {
        "id": "qwen2.5-coder-7b",
        "name": "Qwen2.5 Coder 7B",
        "type": "local",
        "model_file": "Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf",
        "temp": 0.7,
        "top_p": 0.8,
        "top_k": 20,
        "max_tokens": 512,
    },
]

PROMPTS = [
    {
        "id": "market_pulse",
        "prompt": "Summarize today's market data in 3 bullets: S&P +1.2%, Nasdaq +0.8%, Gold $4716/oz, BTC $69730, Oil $109.80. Flag any notable moves (greater than 2% or hitting new levels).",
        "max_tokens": 256,
    },
    {
        "id": "memory_consolidation",
        "prompt": "Two agents logged their activity today. Agent A completed a benchmark run (59 results, 4 models, Gemma fastest at 22.9 tok/s). Agent B found 6 pending vault embeddings and cleared them. Merge these into one coherent memory entry. Include: what was done, any cross-agent insights, and 1-2 open threads.",
        "max_tokens": 512,
    },
    {
        "id": "security_monitor",
        "prompt": "A security log was scanned. 3 new inbound connections on port 8081 (whitelisted), 1 failed SSH attempt on port 22 from 203.0.113.42, disk usage at 68%. Write a 2-sentence incident summary and a recommended action.",
        "max_tokens": 256,
    },
    {
        "id": "fact_promotion",
        "prompt": "A fact was extracted: 'The TurboQuant benchmark ran successfully on Mac Mini M4 16GB with Gemma-4-E4B-it achieving 22.9 tok/s throughput across 10 prompts at ctx=2048.' Evaluate this fact: is it accurate? Does it belong in long-term memory? If yes, write a one-line canonical version. If no, explain why.",
        "max_tokens": 256,
    },
    {
        "id": "entity_extraction",
        "prompt": "A session transcript excerpt: 'Taylor mentioned he likes Maker's Mark bourbon, prefers watches around 40-42mm with scratch-resistant crystals, and is planning a Trans-America Trail motorcycle trip. He works at Baylor Genetics in Houston.' Extract entities into JSON with fields: person, preferences (array), interests (array), location, occupation.",
        "max_tokens": 384,
    },
    {
        "id": "vault_reindex",
        "prompt": "You ran qmd update vault and it returned: 'Scanned 12,847 files. 0 pending embeddings. Index up to date.' Report the result in one sentence.",
        "max_tokens": 128,
    },
    {
        "id": "usage_snapshot",
        "prompt": "Usage data: MiniMax M2.7 used 2.1M tokens today, Haiku 800K, Sonnet 400K. Total estimated cost: $4.23. Write a one-paragraph summary suitable for a daily log.",
        "max_tokens": 256,
    },
]


def call_local(prompt, model_id, max_tokens, temp, top_p, top_k, ctx=2048):
    """Call llama-server locally. Returns (text, elapsed_ms, tokens_out) or raises."""
    model_path = os.path.expanduser(f"~/models/{model_id}")
    if not os.path.exists(model_path):
        # Try model dir
        for f in os.listdir(os.path.expanduser("~/models")):
            if model_id.replace("-", "_").lower() in f.lower().replace("-", "_"):
                model_path = os.path.expanduser(f"~/models/{f}")
                break

    payload = {
        "prompt": prompt,
        "n_predict": max_tokens,
        "temperature": temp,
        "top_p": top_p,
        "top_k": top_k,
        "cache_prompt": False,
    }

    req = urllib.request.Request(
        LLAMA_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read())
    except Exception as e:
        raise RuntimeError(f"API error: {e}")

    elapsed_ms = int((time.time() - start) * 1000)
    text = data.get("content", "").strip()
    tokens_out = data.get("tokens_predicted", 0) or len(text.split())
    return text, elapsed_ms, tokens_out


def call_cloud(prompt, model_alias, max_tokens):
    """Call cloud model via claude code CLI. Returns (text, elapsed_ms, tokens_out)."""
    import subprocess

    model_map = {
        "minimax-m2.7": "minimax-portal/MiniMax-M2.7",
        "haiku": "anthropic/claude-haiku-4-5-20251001",
        "sonnet": "anthropic/claude-sonnet-4-5-20250929",
        "opus": "anthropic/claude-opus-4-6",
    }

    model = model_map.get(model_alias, model_alias)
    cmd = [
        "claude",
        "-p",
        "--dangerously-skip-permissions",
        "--model",
        model,
        f"Answer this concisely. Do not add preamble. Max {max_tokens} tokens.\n\n{prompt}",
    ]

    start = time.time()
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            input=str(prompt),
        )
        elapsed_ms = int((time.time() - start) * 1000)
        text = result.stdout.strip() if result.stdout else result.stderr.strip()
        tokens_out = len(text.split())
        return text, elapsed_ms, tokens_out
    except Exception as e:
        raise RuntimeError(f"Cloud call error ({model_alias}): {e}")


def run_comparison():
    """Run all prompts on all models. Returns list of result dicts."""
    results = []

    # Start llama-server for local models (one model at a time)
    for model_cfg in MODELS_LOCAL:
        print(f"\n--- Testing {model_cfg['name']} ---")
        model_file = model_cfg["model_file"]
        model_path = os.path.expanduser(f"~/models/{model_file}")

        # Check if server already running with correct model
        server_pid = None
        try:
            import urllib.request
            req = urllib.request.Request(
                f"http://127.0.0.1:{LLAMA_PORT}/props",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                pass
            server_pid = True  # server up
        except:
            server_pid = None

        if not server_pid:
            print(f"  Starting llama-server with {model_file}...")
            import subprocess

            llama_bin = os.path.expanduser(
                "~/llama-build/llama-cpp-turboquant/build/bin/llama-server"
            )
            svc = subprocess.Popen(
                [
                    llama_bin,
                    "-m",
                    model_path,
                    "-ngl",
                    "32",
                    "--no-mmap",
                    "-c",
                    "2048",
                    "-fa",
                    "on",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(LLAMA_PORT),
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(8)  # wait for model to load
            print(f"  Server up, PID={svc.pid}")
        else:
            print(f"  Server already running")

        for p in PROMPTS:
            print(f"  Running: {p['id']}...", end="", flush=True)
            try:
                text, elapsed, tokens = call_local(
                    p["prompt"],
                    model_cfg["model_file"],
                    p["max_tokens"],
                    model_cfg["temp"],
                    model_cfg["top_p"],
                    model_cfg["top_k"],
                )
                print(f" {tokens}t in {elapsed}ms")
                results.append(
                    {
                        "model_id": model_cfg["id"],
                        "model_name": model_cfg["name"],
                        "model_type": "local",
                        "prompt_id": p["id"],
                        "text": text,
                        "tokens_out": tokens,
                        "elapsed_ms": elapsed,
                        "status": "success",
                    }
                )
            except Exception as e:
                print(f" ERROR: {e}")
                results.append(
                    {
                        "model_id": model_cfg["id"],
                        "model_name": model_cfg["name"],
                        "model_type": "local",
                        "prompt_id": p["id"],
                        "text": "",
                        "tokens_out": 0,
                        "elapsed_ms": 0,
                        "status": f"error: {e}",
                    }
                )

        # Kill server after each model
        import subprocess

        subprocess.run(["pkill", "-f", f"llama-server.*{LLAMA_PORT}"], capture_output=True)
        time.sleep(2)

    # Cloud models (via claude -p)
    cloud_models = [
        ("minimax-m2.7", "MiniMax M2.7", "cloud"),
        ("haiku", "Claude Haiku 4.5", "cloud"),
        ("sonnet", "Claude Sonnet 4.5", "cloud"),
        ("opus", "Claude Opus 4.6", "cloud"),
    ]

    for model_id, model_name, model_type in cloud_models:
        print(f"\n--- Testing {model_name} ---")
        for p in PROMPTS:
            print(f"  Running: {p['id']}...", end="", flush=True)
            try:
                text, elapsed, tokens = call_cloud(p["prompt"], model_id, p["max_tokens"])
                print(f" {tokens}t in {elapsed}ms")
                results.append(
                    {
                        "model_id": model_id,
                        "model_name": model_name,
                        "model_type": model_type,
                        "prompt_id": p["id"],
                        "text": text,
                        "tokens_out": tokens,
                        "elapsed_ms": elapsed,
                        "status": "success",
                    }
                )
            except Exception as e:
                print(f" ERROR: {e}")
                results.append(
                    {
                        "model_id": model_id,
                        "model_name": model_name,
                        "model_type": model_type,
                        "prompt_id": p["id"],
                        "text": "",
                        "tokens_out": 0,
                        "elapsed_ms": 0,
                        "status": f"error: {e}",
                    }
                )

    return results


if __name__ == "__main__":
    outfile = os.path.expanduser("~/benchmark/comparison-results.jsonl")
    print(f"Running model comparison...")
    print(f"Output: {outfile}")
    results = run_comparison()

    with open(outfile, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")

    print(f"\nDone. {len(results)} results written to {outfile}")

    # Print summary
    print("\n=== SUMMARY ===")
    for model_id in sorted(set(r["model_id"] for r in results)):
        model_results = [r for r in results if r["model_id"] == model_id]
        successful = [r for r in model_results if r["status"] == "success"]
        if successful:
            avg_tps = sum(r["tokens_out"] / (r["elapsed_ms"] / 1000) for r in successful) / len(
                successful
            )
            avg_ms = sum(r["elapsed_ms"] for r in successful) / len(successful)
            print(f"{model_id:20s}: {len(successful)}/{len(model_results)} OK | {avg_tps:5.1f} tok/s | {avg_ms:6.0f}ms avg")
