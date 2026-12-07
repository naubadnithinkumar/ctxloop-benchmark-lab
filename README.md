# Ctxloop Benchmark Lab
Requires Node >=22.13, Python >=3.9, authenticated Codex CLI for live runs. Install pinned npm dependencies with npm install (commit the generated lockfile before using npm ci). Local binaries take priority automatically.

    npm install
    npm run benchmark:e2e
    npm run benchmark:live -- --runs 1 --modes native
    npm run benchmark:report

Codex uses its configured default model unless --model or BENCH_MODEL is supplied. Set an explicit model for reproducibility. Pricing is optional; set all three BENCH_INPUT_USD_M, BENCH_CACHED_USD_M, BENCH_OUTPUT_USD_M for estimated inference costs. Each run has an experiment ID; report defaults to the latest experiment, or use python3 report.py --experiment ID. Adapter failures stop the experiment and are not coding quality failures.

See E2E.md for scope and isolation limitations. This is a one-task pilot, not a complete market benchmark. No measured savings are claimed.
