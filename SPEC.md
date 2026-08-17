# quant_msa — implementation specification

## 0. Purpose

Rebuild the 2025 competition strategy into a clean, local, testable research system while preserving the historical implementation for auditability.

The conceptual pipeline is:

`CSI300 universe -> five Smart Beta style pools -> market regime routing -> ~50 candidates -> MSA reranking -> Top30 -> target weights -> simulation adapter`

The project should support two modes:

- `legacy_mode`: reproduce the historical competition logic as faithfully as practical.
- `corrected_mode`: fix known issues and run clean walk-forward research.

The corrected mode is the main research target. Historical stage-test numbers belong only to the legacy record.

---

## 1. Historical implementation to preserve

### 1.1 Universe
Primary universe: CSI300 / 沪深300 components.

### 1.2 Five style pools
The competition workflow constructed five ranked pools, typically Top50 each:

1. **Quality** — financial profitability/quality filters and ranking.
2. **Value** — valuation dimensions such as PB/PE/PS/PCF.
3. **Dividend** — positive TTM dividend yield, descending rank.
4. **Momentum** — approximately 20-trading-day price momentum, descending rank.
5. **Low volatility** — low-risk/low-idiosyncratic-volatility style; recover exact legacy definition from the notebook/report when possible.

In the final stage test these pools were frozen before the roughly two-month forward test and embedded into the final code.

### 1.3 Why pools were frozen in the competition
This is an intentional competition engineering trade-off, not a claim of theoretical optimality:

- The forward-test window was only about two months.
- Quality/value/dividend and related slow features were not expected to change dramatically at intraday frequency.
- The SuperMind experience environment was constrained (~2GB RAM).
- Recomputing some pools through remote data calls was slow.
- Freezing the expensive candidate-generation layer reduced runtime and left online computation for faster-changing regime/MSA logic.

Corrected research mode should NOT permanently freeze all pools. Use configurable refresh rates, with momentum refreshing more frequently than slow fundamental styles.

### 1.4 Online market regime
Legacy final code used CSI300-based:

- 20-day volatility
- 5-day vs 20-day volume behavior
- 14-day RSI

and mapped a weighted score to five integer states:

`-2, -1, 0, 1, 2`

Interpretation: extreme bearish -> bearish -> neutral -> bullish -> extreme bullish.

### 1.5 Regime-to-style routing
First-round candidate target is 50 before deduplication:

- bearish (`sentiment < 0`): low-volatility 30%, dividend 40%, value 30%
- neutral (`sentiment == 0`): quality 50%, low-volatility 30%, value 20%
- bullish (`sentiment > 0`): momentum 45%, quality 55%

Deduplicate after concatenation, so actual candidate count may be below 50.

### 1.6 Excess return
Use benchmark-relative daily excess return:

`excess_return_i,t = stock_return_i,t - benchmark_return_t`

### 1.7 SI
Goal: cross-regime stability.

Legacy intent:
- group historical excess returns by regime
- compute mean excess return for each observed regime
- calculate dispersion across regime means
- higher stability -> higher SI, implemented approximately as inverse standard deviation

Corrected mode must cap/regularize division by extremely small standard deviations.

### 1.8 EAI
Goal: current-environment adaptability.

For the current regime, average the stock's historical excess returns on past dates belonging to the same regime, using only dates strictly available before `as_of`.

### 1.9 STAI
Goal: transition adaptability.

For historical regime transitions completed before `as_of`, evaluate the stock's excess return over the next N trading days (legacy N=5) and aggregate across past transitions.

Critical: the current/future N-day outcome must never be used to score the stock at the transition date itself. Only completed historical transitions can train/estimate the score.

### 1.10 MSA fusion
Normalize SI/EAI/STAI onto comparable scales, then compute:

`MSA = w_si * SI + w_eai * EAI + w_stai * STAI`

Legacy intended weights:

- transition: SI 0.2, EAI 0.3, STAI 0.5
- stable extreme: SI 0.2, EAI 0.6, STAI 0.2
- default: SI 0.4, EAI 0.3, STAI 0.3

Legacy transition detection was flawed; corrected mode must use actual regime changes.

### 1.11 Final portfolio
- Rank first-stage candidates by MSA descending.
- Select Top30.
- Research layer emits target weights, not broker calls.
- Default corrected target is near-equal weight with a small configurable cash buffer.

---

## 2. Corrected research design

### 2.1 Data layer
Required interfaces:

- point-in-time universe membership
- adjusted OHLCV
- benchmark OHLCV
- fundamentals with publish/availability dates
- trading calendar

Local cache required. Factor loops must not issue one remote API call per stock if a bulk fetch is possible.

Provider implementations may include a free provider such as AKShare for development, but provider-specific quirks must remain isolated under `data/`.

### 2.2 Factor layer
Each factor module should expose something like:

```python
def compute_<factor>(provider, universe, as_of, config) -> pd.DataFrame:
    # columns: symbol, raw_score, score, rank, metadata...
```

Requirements:
- deterministic
- explicit direction (higher score always means better after normalization)
- winsorization/robust treatment where appropriate
- cross-sectional normalization only using the current as-of universe
- no future fundamentals

### 2.3 Style refresh schedule
Default corrected schedule:

- quality: quarterly
- value: monthly
- dividend: monthly
- momentum: weekly
- low volatility: monthly

All configurable.

### 2.4 Regime corrected mode
Start with a transparent baseline, not ML.

Recommended corrected baseline:

1. compute 20-day volatility, 5/20-day volume ratio/change, 14-day RSI
2. convert each component to a rolling z-score or rolling percentile using only history up to `as_of`
3. orient signs so higher combined score = more risk-on/bullish
4. combine with 0.4/0.3/0.3 initially
5. map to five states using expanding/rolling historical quantiles

The implementation must output diagnostic components and make the state distribution inspectable.

### 2.5 True transition detection
A transition exists when the current discrete state differs from the previous valid state. Optionally add persistence/hysteresis later, but baseline must be explicit and testable.

### 2.6 Warm-up
No MSA score should pretend to be reliable without enough history.

Define configurable minima, e.g.:
- regime history >= 252 trading days for normalized regime model
- EAI same-regime observations >= configurable minimum
- SI observed regime count >= 2 or 3
- STAI completed transitions >= configurable minimum

If insufficient:
- return a missing/low-confidence marker
- apply a documented fallback
- never silently manufacture strong scores

### 2.7 Backtest
Implement a strict walk-forward engine or adapter with:

- point-in-time universe
- point-in-time fundamentals
- scheduled pool refresh
- scheduled weekly rebalance
- transaction costs
- slippage
- turnover
- board-lot handling in execution simulation

Mandatory ablations:

A. Smart Beta candidate/portfolio baseline
B. A + regime routing
C. B + MSA reranking

Optional:
D. corrected vs legacy regime
E. individual SI/EAI/STAI contribution

Metrics:
- cumulative/annualized return
- benchmark return
- excess return
- annualized volatility
- Sharpe
- max drawdown
- turnover
- transaction costs
- hit rate if defined clearly

Never call an in-sample fixed-pool backtest "out-of-sample".

---

## 3. Output contracts

### 3.1 Factor output
Columns at minimum:

`symbol, as_of, raw_score, score, rank`

### 3.2 Regime output
At minimum:

`as_of, vol_raw, volume_raw, rsi_raw, vol_norm, volume_norm, rsi_norm, composite_score, state`

### 3.3 MSA output
At minimum:

`symbol, as_of, si, eai, stai, si_norm, eai_norm, stai_norm, msa_score, confidence`

### 3.4 Target portfolio
CSV:

`symbol,target_weight,score,reason`

Output path:

`targets/latest_targets.csv`

Target weights must sum to <= 1.0 and normally to `1 - cash_buffer`.

---

## 4. Simulation/execution contract

### 4.1 Local research
The local project ends at a target portfolio and a rebalance preview.

### 4.2 SuperMind simulation
A thin script under `supermind/`:

- connects to a logged-in simulation account
- reads the target file
- fetches account/positions
- calculates proposed orders
- prints preview
- submits orders only behind an explicit simulation flag

Do not import SuperMind dependencies inside core research modules.

### 4.3 Execution details Codex must handle before enabling simulation orders
- A-share board lot rounding
- existing holdings
- sell-before-buy sequencing where necessary
- available cash
- suspension / no valid price
- upper/lower price-limit states where detectable
- order rejection logging
- idempotency: rerunning should not blindly duplicate the same intended orders
- dry-run / preview

---

## 5. Historical results kept only as reference
The legacy stage-test report records approximately:

- date window: 2025-08-01 to 2025-09-19
- strategy cumulative return: ~19.05%
- CSI300 benchmark: ~11.02%
- max drawdown: ~6.92%

These are historical reference numbers, not acceptance targets for the corrected implementation.

Do not tune corrected-mode parameters until these old numbers are reproduced.

---

## 6. Acceptance criteria for the first serious version

The repository is ready for simulation when all are true:

1. `pytest` passes.
2. M0–M5 in `docs/CODEX_TASKS.md` are complete.
3. No-lookahead tests exist for regime/MSA/fundamentals.
4. A clean walk-forward report exists.
5. `targets/latest_targets.csv` can be generated deterministically from an `as_of` date.
6. A dry-run rebalance preview clearly explains every intended order.
7. SuperMind smoke test connects to a **simulation** account.
8. Simulation order submission remains disabled by default.
