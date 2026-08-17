# Suggested Codex task sequence

Do not ask Codex to "rewrite everything" in one prompt. Use these milestones.

## M0 — repository audit
- Read `AGENTS.md`, `SPEC.md`, `docs/SOURCE_OF_TRUTH.md`.
- Inspect all files under `references/legacy/`.
- Produce `docs/legacy_audit.md` mapping old functions/variables to the new architecture.
- Make no strategy changes yet.

## M1 — deterministic data model
- Implement provider interfaces and a local cache.
- Make all functions accept `as_of` explicitly.
- Add point-in-time safety checks.
- Tests for date alignment and no future data.

## M2 — five style factors
- Implement quality, value, dividend, momentum, low-volatility modules.
- Support `legacy_mode` and `corrected_mode` where definitions differ.
- Add tests for factor direction and ranking.

## M3 — market regime
- Reproduce the legacy score in `legacy_mode`.
- Add corrected rolling normalization + true transition detection in `corrected_mode`.
- Plot regime distribution and verify all states are reachable.

## M4 — MSA
- Implement SI, EAI, STAI exactly from the intended definitions.
- Add warm-up requirements and missing-factor handling.
- Prevent future returns from leaking into an as-of score.

## M5 — portfolio/backtest
- Candidate generation -> regime routing -> MSA rerank -> Top30 -> target weights.
- Event-driven or date-driven walk-forward backtest.
- Costs/slippage/turnover.
- Ablations: Smart Beta only, +Regime, +MSA.

## M6 — simulation bridge
- Local output: `targets/latest_targets.csv` and a human-readable rebalance preview.
- SuperMind adapter stays thin.
- Dry-run by default.
- No live-money trading code until simulation is stable and user explicitly opts in.
