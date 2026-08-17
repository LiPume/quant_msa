# Source of truth and legacy conflicts

The legacy materials contain multiple versions. Codex must NOT merge them blindly.

Priority for reconstructing what actually ran in the competition:

1. `references/legacy/legacy_final_strategy.py` — final code used for the stage test.
2. `references/legacy/五种股票池完整版.ipynb` — code/results used to build the five frozen style pools.
3. `references/legacy/0921实测报告.docx` — stage-test result description.
4. `references/legacy/核心逻辑表述.docx` — explanatory notes, lower priority when conflicting with code.
5. `references/legacy/证券投资竞赛团队赛报告.docx` / `证券投资思路.pdf` — earlier research ideas and report wording.

Known inconsistencies that must be treated explicitly:

- Final strategy used **weekly** rebalance, although some old comments/text say monthly.
- Final online strategy used fixed style-pool lists and then regime routing + MSA.
- Final market-state code used volatility + volume + RSI; the random-forest market-sentiment model belongs to an earlier exploration, not the final stage-test code.
- Final selection target is Top 30, not "20–30".
- Stage-test report lists 19.05% strategy return and 11.02% benchmark return. Their arithmetic difference is ~8.03 percentage points; old prose also contains 7.81, so do not silently reuse that number.
- Legacy code's market-score components were not put on rigorously comparable scales despite explanatory text mentioning normalization.
- Legacy code labels `abs(sentiment) <= 0.5` as a transition regime; because sentiment is integer {-2,-1,0,1,2}, that condition is effectively `sentiment == 0`, not a true transition test.
- Legacy `order_value` logic is not a mathematically exact equal-weight rebalance. New code should model target weights explicitly and let the execution adapter translate them.
- Early fixed-pool backtests reaching years before the 2025 pool-formation date may suffer look-ahead/survivorship bias; do not use them as clean out-of-sample evidence.

When changing a legacy rule, preserve both:

- `legacy_mode`: reproduces the historical implementation as closely as possible.
- `corrected_mode`: fixes the issue and documents why.

Never rewrite history by claiming corrected_mode is what produced the old 19.05% stage-test result.
