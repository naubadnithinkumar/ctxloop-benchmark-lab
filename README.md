# Ctxloop Benchmark Lab — pilot scaffold
A deterministic JavaScript retail fixture (150 synthetic distractor modules plus pricing), a five-arm runner, hidden acceptance tests, and measured-usage reporting. No simulated savings. This is a one-task pilot, not the full ten-task benchmark.

## Run
Requires Python 3 and Node 20+. `cd retail-app && npm test` verifies the baseline. Install the real published Ctxloop and Memory Engine packages on your machine; verify their current CLI/API and configure your coding agent. This environment could not resolve npm and neither package nor coding-agent CLI was installed, so integration is intentionally an explicit adapter boundary, not an invented API.

Implement an executable adapter (see ADAPTER.md), then run `python benchmark.py --adapter ./agent-adapter --runs 3` and `python report.py`. Results append to results/runs.jsonl; archive it before changing model or experiment settings. Keep hidden tests outside the agent's accessible sandbox. The runner itself does not enforce isolation.

The approved rule is seeded for the memory arms to test retrieval; the capture-from-PR and supersession experiments remain to be implemented. The native arm has no rule; the AGENTS.md arm is the inexpensive equivalent-information baseline. Compare memory vs AGENTS.md to separate information availability from memory infrastructure value. Synthetic distractors are not representative of a production repository. Use real repositories and multiple tasks before making sales claims.
