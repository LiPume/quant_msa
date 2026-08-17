# SuperMind free simulation setup

## Goal
Use local Python/Codex for research and target generation, while using SuperMind's free simulation environment only as the execution endpoint.

## Confirmed free path
- Install the free SuperMind experience/simulation client on **Windows**.
- Log in with a Tonghuashun account and create/use a simulation account.
- Keep the SuperMind client open and the simulation account logged in.
- Open the SuperMind research environment (JupyterLab/Python 3.8 is preferable when offered).
- Upload `supermind/smoke_test_trade_api.py` and run it after replacing the placeholder simulation account id.
- A successful connection should print `portfolio`, `positions`, `orders`, and `tradelogs`.

## Local-compute -> cloud-simulation bridge
Safest free workflow:

1. Local project computes `targets/latest_targets.csv` before rebalance.
2. Upload `latest_targets.csv` to the SuperMind research environment.
3. Upload/run `supermind/read_targets_preview.py`.
4. Compare target weights with current holdings.
5. Only after preview is correct, implement/enable a simulation-only order executor.

This avoids trying to run the expensive factor calculations inside the 2GB SuperMind environment.

## Important limitation
The free experience version officially supports simulation accounts. Paid local interface/SDK capability is a separate product. Do not assume normal local Python can directly import and use the cloud `TradeAPI` for free.

An older SuperMind community tutorial also documented `upload_file`/`download_file` as a local-cloud file bridge. Treat that as optional: verify that your installed client actually exposes those functions before depending on them. If unavailable, manual upload through JupyterLab is the free fallback.

## Safety
- Keep `simulation_trading_enabled=false` until preview output is correct.
- Never commit account ids or credentials.
- Never reuse a simulation executor for live money by merely changing an account id.
