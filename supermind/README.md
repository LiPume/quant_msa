# SuperMind simulation bridge

This folder is deliberately small. The free path is:

1. Compute targets locally.
2. Export `targets/latest_targets.csv`.
3. Upload the target file + the small SuperMind executor to the SuperMind research environment.
4. Connect to the logged-in **simulation** account with `TradeAPI`.
5. Preview first; only then enable simulated order submission.

Do **not** store an account id, password, cookie, token, private key, or broker credential in Git.
