# Implementation notes

## 当前可运行产物

命令：

```bash
conda run -n quant python -m quant_msa.cli generate-targets
```

输出：`targets/latest_targets.csv`。

2026-08-17 本地验证时，数据最新共同日期为 2026-08-14；300/300 个当前沪深300成分取得历史行情，最终生成 30 只唯一股票。当前状态为 -1，属于防御路由；最新状态与前一状态不同，因此 MSA 使用 transition 权重。

## 已实现

- `data/akshare_provider.py`：中证成分快照、Sina 前复权历史、交易日感知 CSV 缓存、重试与覆盖率门槛。远端复权刷新使用单线程，规避 macOS 下 `mini-racer` 的线程安全问题。
- `factors/legacy_pools.py`：通过 AST 解析遗留固定排名，不执行 SuperMind 代码。
- `factors/styles.py`：质量/价值/红利纯函数、当前动量、当前低波动代理与 hybrid style pools。
- `regime/core.py`：past-only 特征、滚动标准化、五状态分类。
- `msa/core.py`：超额收益、SI、EAI、STAI、横截面标准化和动态权重。
- `portfolio/routing.py`：状态路由、精确配额与稳定去重。
- `pipeline.py` / `cli.py`：完整 Top30 生成和 CSV 契约。

## 遗留行为与 corrected 区分

- 遗留固定排名仍从最终代码原样解析，来源可审计。
- corrected 默认重算当前动量和当前低波动；质量/价值/红利 fallback 在每行 `style_sources` 明确标记。
- corrected 市场状态修正了尺度不一致；转换期修正为真实状态变化。
- corrected MSA 明确 warm-up、缺失、数值下限和完成窗口。
- 研究层完全不调用 `order_value`、`order_target` 或任何券商 API。

## 数据失败与替代

AKShare 的 Eastmoney 历史端点在当前网络代理下返回 `ProxyError`；已切换到验证可用的新浪历史端点。中证指数成分接口正常。缓存目录被 Git 忽略，网络调用只发生在 provider，不分散到因子循环。

## 仍未解决的假设/限制

1. 免费中证成分接口只提供最新带日期快照，不支持任意历史 point-in-time 成分；因此当前 provider 拒绝更早 `as_of`。
2. 质量、价值、红利尚无同时满足字段完整和发布日期过滤的免费数据路径，当前是 2025 排名与最新成分的交集。
3. 低波动原 Notebook 没有公式；60 日总波动率是 corrected 代理，不等同于报告描述的 HSIGMA。
4. 当前任务只验证选股，不提供历史绩效、交易成本回测或模拟账户执行。
5. 2025 阶段实测指标不能用于证明 corrected 输出的收益能力。

## 验证记录

```text
conda run -n quant ruff check src tests
All checks passed!

conda run -n quant pytest -q
10 passed
```

二次运行生成命令后，`targets/latest_targets.csv` 的 SHA-256 均为：

```text
a459acfb1a29550cfd03b9d4d2822a26ce215b542d531ad3e1e1752fd93ffcd5
```

CSV 验收：30 行、30 个唯一股票、统一 `as_of_date=2026-08-14`、无空 MSA、目标权重合计约 0.98。
