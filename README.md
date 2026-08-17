# quant_msa

Regime-aware Smart Beta + MSA research system, rebuilt from a 2025 competition prototype.

![strategy overview](docs/strategy_overview.png)

## What this repository is for

The project separates:

- **Offline / slow features**: quality, value, dividend, momentum, low-volatility factor research and style pools.
- **Online / fast context**: market regime, MSA reranking, target portfolio generation.
- **Execution**: a thin broker/simulation adapter. Research logic must never depend directly on a broker API.

## Start here

1. Read `AGENTS.md`.
2. Read `SPEC.md`.
3. Read `docs/SOURCE_OF_TRUTH.md`.
4. Let Codex do milestone **M0** in `docs/CODEX_TASKS.md` before changing code.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate          # macOS/Linux
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e '.[dev,data]'
pytest
```

## Git

If this folder is copied into the repository you already created:

```bash
git add .
git commit -m "bootstrap quant_msa Codex spec and legacy references"
git branch -M main
git push -u origin main
```

Your remote is expected to be:

```bash
git remote add origin git@github.com:LiPume/quant_msa.git
```

If `origin` already exists, do not add it again; run `git remote -v` instead.

## Simulation

See `docs/SUPERMIND_SIMULATION.md` and the files under `supermind/`.

## Legacy materials

The original code, notebook and reports are preserved under `references/legacy/` so Codex can trace the actual implementation instead of inventing a new history.
