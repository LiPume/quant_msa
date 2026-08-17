# quant_msa

`quant_msa` 将 2025 年竞赛版 Smart Beta + Market Sentiment Adaptability（MSA）策略重构为本地、可测试、无下单功能的选股流水线。

当前流水线执行：沪深300候选范围 → 五风格池 → 市场状态路由 → 约 50 个第一轮候选 → SI/EAI/STAI → MSA 排序 → Top30 → 目标权重 CSV。

![strategy overview](docs/strategy_overview.png)

## 环境安装

所有 Python 命令必须在已有 Conda 环境 `quant` 中运行。当前验证版本为 Python 3.12。

```bash
conda run -n quant python -m pip install -e '.[dev,data]'
```

不要向 `base` 或系统 Python 安装本项目依赖。

## 生成最新目标股票

从仓库根目录执行：

```bash
conda run -n quant python -m quant_msa.cli generate-targets
```

输出：

```text
targets/latest_targets.csv
```

文件至少包含 `symbol`、`rank`、`msa_score`、`regime`、`si`、`eai`、`stai`、`style_sources`、`as_of_date` 和 `target_weight`。默认保留 2% 现金缓冲，30 只股票的目标权重合计约 0.98。

首次执行会下载并缓存行情到 `data_cache/akshare/`。后续相同输入会复用缓存；需要刷新时运行：

```bash
conda run -n quant python -m quant_msa.cli generate-targets --refresh-data
```

可用 `--as-of YYYY-MM-DD` 指定日期，但当前免费成分接口只提供带日期的最新沪深300快照；程序会拒绝把该快照伪装成更早的 point-in-time（时点一致）成分。

## 当前真实数据路径

- 沪深300成分：AKShare 的中证指数成分接口。
- 沪深300和个股历史：AKShare 的新浪日线接口；个股使用前复权价格。
- 动量：当前成分股截至 `as_of_date` 的 20 个交易日收益。
- 低波动：当前成分股截至 `as_of_date` 的 60 日收益率标准差，低者优先。这是透明的 corrected-mode 代理，不冒充缺失的原 Notebook 公式。
- 质量、价值、红利：现阶段使用 2025 遗留排名与当前沪深300成分的交集。原因是当前免费数据路径不能同时可靠提供所需字段与发布日期；CSV 的 `style_sources` 会逐股标记 fallback。
- 市场状态、SI、EAI、STAI：均由当前真实历史行情重新计算。

## 已修正的遗留问题

- corrected 质量毛利率采用 `(revenue - cost) / revenue`，不再使用旧代码的成本分母。
- 波动率、成交量和 RSI 先用过去滚动窗口标准化，再合成市场状态；未来数据不会改变历史状态。
- 转换期由 `current_regime != previous_regime` 判断，不再把 `sentiment == 0` 误称为转换。
- STAI 只使用在 `as_of_date` 前已经完整结束的历史转换后窗口。
- SI 对零/近零标准差设数值下限；MSA 子因子缺失时只在可用因子之间重归一化权重。
- 风格池合并稳定去重，最终目标显式输出 target weights，不包含券商订单。

## 验证

```bash
conda run -n quant ruff check src tests
conda run -n quant pytest -q
```

当前验证结果：Ruff 通过，10 个测试通过。测试覆盖未来数据隔离、RSI 边界、风格方向、重复候选、SI 数值稳定、EAI 缺失、真实转换 STAI、MSA 权重重归一化、Top30 唯一性、日期一致性和缓存输入下的确定性。

## 边界

- 2025-08-01 至 2025-09-19 的约 19.05% 是遗留竞赛实测记录，不是 corrected 流水线的历史业绩。
- 当前版本只生成目标股票与目标权重，不做回测、模拟账户下单或实盘交易。
- `targets/latest_targets.csv` 和 `data_cache/` 默认被 Git 忽略；前者是可重现生成物，后者可能较大。
- 当前质量/价值/红利 fallback 是最主要的数据限制；替换它们前必须接入带可验证发布日期的 point-in-time 基本面数据。

更详细的公式、遗留映射和取舍见 [methodology](docs/methodology.md)、[legacy audit](docs/legacy_audit.md) 与 [implementation notes](docs/implementation_notes.md)。
