# End-to-end benchmark
Install Node >=22.13, Python >=3.10, actual ctxloop CLI and Memory Engine CLI from pinned source revisions, and authenticated Codex CLI. Record versions and commit IDs with results. The Memory Engine package is private; install from its source checkout. Ctxloop upstream README still contains legacy names; this harness uses only ctxloop commands. If the installed version does not support build/pack, fail rather than substitute a mock.

Run deterministic integration tests: python3 e2e.py. Results: results/e2e.json. Missing tools are unavailable and exit nonzero. Fixture tests are reviewed by design; receipts are not authenticated by the library.

Run the five-arm live pilot:
    chmod +x adapters/codex.sh
    export BENCH_MODEL=<supported model>
    export BENCH_INPUT_USD_M=<actual uncached rate>
    export BENCH_CACHED_USD_M=<actual cached rate>
    export BENCH_OUTPUT_USD_M=<actual output rate>
    python3 benchmark.py --adapter ./adapters/codex.sh --runs 3
    python3 report.py

Use a dedicated disposable OS/container environment; the CLI workspace sandbox is not a guarantee that hidden tests cannot be read. Do not expose hidden tests, prior outputs or credentials to the agent. The adapter uses real CLI context retrieval and explicit prompt injection, not native MCP tool-use behavior; combined mode composes the two independent outputs, not Ctxloop's internal memory integration. Local indexing/retrieval uses no model inference; CPU/time are separate from dollar estimates. Rates are operator supplied, not billing receipts. The existing runner has one engineering task; broader tasks, model routing, incremental indexing (rather than rebuild), conflict handling, native MCP integration, skill reuse in agent execution, and Claude adapter are follow-up coverage. No measured results have been produced by this commit.
