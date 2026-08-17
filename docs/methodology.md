# Methodology

## 模式与日期边界

默认输出标记为 `mode=corrected`。所有行情计算显式接收 `as_of`，并在进入因子前过滤 `date <= as_of`。EAI、SI 和 STAI 的历史结果严格使用 `date < as_of`。

当前流水线的风格输入为 `hybrid_current`：动量与低波动实时重算；质量、价值、红利使用显式 legacy fallback。该 fallback 只用于当前/最新目标生成，不能回填到 2025 池形成日前做历史证据。

## 五风格

### 质量

corrected 公式：

```text
gross_margin = (revenue - cost) / revenue
net_margin   = net_profit / revenue
roe          = net_profit / equity
```

保留旧筛选门槛和“高毛利率更好”的方向。当前真实输出尚未使用该重算函数，因为免费数据路径缺少可靠的 publish date（发布日期）约束。

### 价值

PB、PE、PS、PCF 分别横截面标准化；低估值更好，因此 corrected 总分取各估值 Z-score 和的相反数。零/负估值在计算前剔除。

### 红利

仅保留正 TTM 股息率，股息率越高越好。

### 动量

```text
momentum_20 = close_t / close_(t-20 trading days) - 1
```

要求当前股票在 `as_of` 有收盘价，且至少有 21 个有效交易日。

### 低波动

```text
low_vol_score = -std(daily_return over trailing 60 trading days)
```

这是 corrected 的透明代理。原 Notebook 没有保存低波动生成公式，因此不声称精确复现 HSIGMA。

## 市场状态

原始特征仍为：20 日收益率波动率、5/20 日成交量比、14 日 RSI。每项先在截至当行的 252 日滚动窗口中计算 Z-score（至少 60 个历史观测），方向统一为“分数越高越 risk-on（偏进攻）”：

```text
composite = -0.4 * vol_z + 0.3 * volume_z + 0.3 * rsi_z
```

五状态阈值使用严格早于当前行的 expanding quantiles（10%、30%、70%、90%）；历史不足时使用固定 Z-score 阈值。追加未来数据不会改变已生成的历史状态。

## MSA

日超额收益：

```text
excess_i,t = stock_return_i,t - CSI300_return_t
```

- SI：按历史状态计算平均超额收益，再取这些均值标准差的倒数；至少两个状态、每状态至少五个观测，分母下限为 `1e-6`。
- EAI：当前状态对应的历史日平均超额收益；至少五个观测。
- STAI：每次真实状态改变后，严格从下一交易日开始的五日平均超额收益；只使用在 `as_of` 前已经完整结束的窗口，至少两个历史转换。

SI/EAI/STAI 分别做横截面 percentile normalization（百分位标准化）。常数列记为 0.5，缺失保持缺失。

权重：

| 状态 | SI | EAI | STAI |
|---|---:|---:|---:|
| 当前状态与前一状态不同 | 0.2 | 0.3 | 0.5 |
| 极端状态且连续五日稳定 | 0.2 | 0.6 | 0.2 |
| 其他 | 0.4 | 0.3 | 0.3 |

若某只股票缺少子因子，只在该股票可用的子因子间重归一化；三项均不可用则不进入最终排名。

## 候选与目标

- 防御：低波动 30%、红利 40%、价值 30%。
- 中性：质量 50%、低波动 30%、价值 20%。
- 进攻：动量 45%、质量 55%。

按排名截取后稳定去重。最终按 `msa_score` 降序、`symbol` 升序打破同分，取 Top30。默认现金缓冲 2%，目标权重合计 0.98。
