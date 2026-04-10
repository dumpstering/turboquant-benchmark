
## Benchmark Completion (2026-04-06)

TurboQuant benchmark completed after multiple restarts. Key findings:

**Models tested:** 4 (ctx=2048, context tests skipped)
- DeepSeek-R1-Distill-Qwen-7B: 19.5 tok/s, 25s/prompt
- Qwen2.5-Coder-7B-Instruct: 18.1 tok/s, 8.3s/prompt  
- gemma-4-E4B-it: 22.9 tok/s, 19s/prompt (FASTEST)
- qwen2.5-7b-instruct (split): 20.0 tok/s, 10.9s/prompt

**Skipped:** Qwen3.5-9B, qwen2.5-coder-14b, gemma-Q8_0 (all OOM on 16GB M4)

**Benchmark script fixes applied:**
- Python 3.14 tokenizer bug: triple-quoted strings with <digit><letter> patterns cause SyntaxError
- Fix: replace patterns like "+8GB" with word equivalents ("EightGB")
- Alternative fix: use parenthesized strings report += ("""..."""") instead of report += """..."""
- Context tests: skipped (memory safety mode) to avoid macOS memory pressure SIGTERM
- ctx=2048 instead of 4096 to reduce memory pressure
- ngl=32 + --no-mmap for memory savings
- Watchdog wrapper script for auto-restart on crash

**generate-report.py bug:** Python 3.14 specific triple-quote tokenizer issue.
The script has unfixable syntax errors on Python 3.14 due to tokenizer bug
where patterns like "+8GB" or "8GB" at line start inside triple-quoted strings
are mis-parsed as expressions. Workaround: generate report manually or use Python 3.13.
