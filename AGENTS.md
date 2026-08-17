# AGENTS.md — instructions for Codex

You are working on `quant_msa`, a research-quality reconstruction and improvement of a student Smart Beta + Market Sentiment Adaptability (MSA) strategy.

## 1. Read before editing
Read these in order:

1. `SPEC.md`
2. `docs/SOURCE_OF_TRUTH.md`
3. `docs/CODEX_TASKS.md`
4. `references/legacy/legacy_final_strategy.py`
5. `references/legacy/五种股票池完整版.ipynb`
6. `references/legacy/0921实测报告.docx` and other legacy reports as secondary context

If a DOCX/PDF cannot be parsed in your environment, say so and continue using the code/notebook plus `SOURCE_OF_TRUTH.md`; do not guess its contents.

## 2. Preserve history; do not "beautify" facts
There are two distinct goals:

- **legacy reproduction**: reproduce what actually ran in the 2025 stage test.
- **corrected research version**: fix known logic/statistical/engineering issues.

Never claim the corrected version produced the historical 19.05% result.

Implement explicit modes or clearly separated functions when needed.

## 3. Architecture rules
- Broker/vendor APIs belong only under `src/quant_msa/execution/` or `supermind/`.
- Factor/regime/MSA modules must be pure, deterministic functions wherever possible.
- Every research calculation must accept an explicit `as_of` date or a bounded time range.
- Data providers must prevent future data and point-in-time universe leakage.
- Cache slow data locally; do not repeatedly hit data APIs in factor loops.
- Prefer vectorized pandas/numpy operations over per-stock remote queries.
- Output target weights; do not mix selection logic with order submission.

## 4. Data-leakage rules — non-negotiable
- Never use future returns to compute a score available at time `t`.
- STAI can use post-transition returns only to estimate historical transition behavior from transitions completed strictly before `as_of`.
- Fundamentals must be filtered by publication/availability date, not merely report period.
- Historical CSI300 membership must be point-in-time when running walk-forward tests.
- Do not backtest a stock list frozen in 2025 back into 2021 and call it clean evidence.

Every backtest PR should include at least one leakage-oriented test.

## 5. Factor semantics
Implement five style families:

- quality
- value
- dividend
- momentum
- low volatility

Use legacy code/notebook definitions for `legacy_mode`. For `corrected_mode`, document any changed formula in code comments and `docs/methodology.md`.

Known quality issue: the legacy "gross margin" denominator appears to be cost rather than revenue. Corrected gross margin should use `(revenue - cost) / revenue` unless the source data meaning proves otherwise.

## 6. Regime semantics
Legacy online code used:
- 20-day volatility
- short/long volume change
- 14-day RSI
- a manually weighted score mapped to {-2,-1,0,1,2}

Corrected mode should put components on comparable rolling scales and should define transitions using actual state changes, not `sentiment == 0`.

Do not over-engineer with ML until a transparent corrected baseline exists.

## 7. MSA semantics
- SI = cross-regime stability of historical excess-return behavior.
- EAI = historical excess return conditional on the current regime.
- STAI = post-transition adaptation estimated from completed historical transitions.
- Normalize comparable scores before weighted fusion.
- Warm-up/data sufficiency must be explicit.
- If a subfactor is unavailable, behavior must be deterministic and tested.

## 8. Portfolio semantics
- First-stage candidate target: ~50 before deduplication.
- Final target: Top 30.
- New research version should represent the portfolio as target weights.
- Default is approximately equal target weights with a small cash buffer.
- Handle board lots, suspension/limit states, insufficient cash, and existing holdings in execution layer, not selection layer.

## 9. Execution safety
- Default: **no order submission**.
- `simulation_trading_enabled` must be false by default.
- Live-money execution is out of scope until the user explicitly requests it after simulation validation.
- Any method capable of sending an order must require an explicit flag/confirmation.
- Never commit credentials, account ids, cookies, tokens, private keys, or broker passwords.
- All order-producing code needs dry-run output and tests.

## 10. Coding standards
- Python >= 3.10 locally.
- Type hints for public functions.
- Small modules; avoid one huge strategy script.
- Tests for factor direction, regime classification, MSA no-lookahead behavior, portfolio weights, and execution dry-run.
- Prefer explicit dataclasses/dataframes over hidden global state.
- Run `pytest` before completing a milestone.

## 11. How to communicate changes
For every milestone, report:

- files changed
- legacy behavior preserved
- corrected behavior added
- tests run and results
- unresolved ambiguities from source materials
- any result that cannot be verified without external market data

Do not silently pick one interpretation when legacy sources conflict; cite the conflicting filenames and ask/record a decision.
