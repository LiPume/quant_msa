# Legacy audit

## 证据优先级

1. `references/legacy/legacy_final_strategy.py`
2. `references/legacy/五种股票池完整版.ipynb`
3. `references/legacy/0921实测报告.docx`
4. 其他说明与早期报告

`legacy_final_strategy.py` 与 `代码(1)_原始最终实测代码.txt` 已核对为逐字一致。最终在线代码优先于早期报告中的随机森林、月调仓和其他被放弃方案。

## 旧变量与新模块映射

| 遗留对象 | 历史含义 | 当前实现 |
|---|---|---|
| `zhiliang` | 固定质量 Top50 | `factors/legacy_pools.py` 安全解析；当前作为 slow-factor fallback |
| `dongliang` | 固定 20 日动量 Top50 | 遗留排名保留；corrected 默认由 `momentum_scores` 用当前行情重算 |
| `hongli` | 固定正 TTM 股息率 Top50 | 当前作为 slow-factor fallback |
| `jiazhi` | PB/PE/PS/PCF 标准化后低估值 Top50 | 当前作为 slow-factor fallback |
| `dibodong` | 固定低波动 Top50 | 遗留名单保留；corrected 默认使用透明 60 日波动率代理重算 |
| `calc_market_sentiment` | 20 日波动率、5/20 日成交量、14 日 RSI 直接加权 | `regime/core.py` 先 past-only 标准化再加权和分类 |
| `stocks_si` | 不同状态平均超额收益的逆标准差 | `msa/core.py::compute_si`，增加样本门槛和 epsilon |
| `stocks_eai` | 当前状态下历史平均超额收益 | `compute_eai`，严格使用 `as_of` 前历史 |
| `stocks_stai` | 状态改变后 5 日平均超额收益 | `compute_stai`，只纳入 `as_of` 前完整结束的窗口 |
| `trade` 第一轮 | 状态决定风格比例，集合去重 | `portfolio/routing.py`，稳定去重并保留来源 |
| `trade` MSA | min-max 后动态加权 Top30 | robust percentile + 缺失权重重归一化 + 确定性 Top30 |
| `order_value` | 用可用现金近似等分 | 研究层只输出显式 `target_weight`，不下单 |

## 五风格证据

- 质量：Notebook 使用利润、收入、成本、权益均大于 1 亿元，净利率 >10%、旧毛利率 >30%、ROE >10%，按旧毛利率降序。旧毛利率分母为成本。
- 动量：2025-07-18 截止，21 个收盘价计算 20 个交易日涨幅，降序 Top50。
- 红利：正 TTM 股息率降序 Top50。
- 价值：PB/PE/PS/PCF 合法范围过滤、分别 Z-score、求和后升序 Top50。
- 低波动：最终 Notebook 只有固定名单，没有生成公式。较低优先级的 `核心逻辑表述.docx` 描述了 HSIGMA/残差波动率，但不足以证明最终名单的精确生成过程。

## 明确冲突

- 最终代码为 `run_weekly`；部分说明仍写月调仓。
- 最终代码固定五个 50 只列表；`0921实测报告.docx` 一处写每池 30 只。
- 最终代码取 Top30；报告正文出现“20—30”。
- 19.05% 与 11.02% 的算术差约 8.03 个百分点；旧报告另写 7.81。
- `abs(sentiment) <= 0.5` 对离散状态等价于中性，不是状态转换。
- 早期用 2025 固定池回测到 2021 存在明显成分/存续偏差，不能当作干净的样本外证据。

## 保留范围

遗留文件未修改、未删除。当前代码保留遗留排名的可审计解析路径，但默认目标使用 corrected 市场状态、MSA 和目标权重。历史 19.05% 不归因于 corrected 实现。
