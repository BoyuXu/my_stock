# 回测系统使用指南

## 概述

回测系统提供了严格的时间控制，确保评分时**绝不使用未来数据**（防止特征穿越），然后追踪股票在未来一段时间的实际表现。

### 核心特性

✅ **严格的时间控制** - 评分时只使用评分日期及之前的数据
✅ **未来表现追踪** - 记录股票在评分后的实际涨跌
✅ **模型有效性验证** - 分析模型评分与实际收益的相关性
✅ **完整的性能指标** - 胜率、平均收益、最大回撤等
✅ **详细的结果报告** - 表现最好/最差的股票分析

## 快速开始

### 基本用法

```bash
# 回测2024年9月1日的"均线多头"战法
stock-scorer backtest "均线多头" 2024-09-01 --days 30 --limit 20
```

### 参数说明

| 参数 | 必需 | 说明 | 默认值 |
|------|------|------|--------|
| strategy | ✓ | 战法名称 | - |
| scoring_date | ✓ | 评分日期(YYYY-MM-DD) | - |
| --days, -d | | 持仓天数 | 30 |
| --limit, -l | | 最多分析股票数 | 20 |
| --output, -o | | 输出JSON文件路径 | None |

## 工作流程

### 第一步: 获取选股结果

系统从数据库的`stock_selection_results`表中获取指定日期和战法的选股结果：

```sql
SELECT ticker
FROM stock_selection_results
WHERE strategy_name = '均线多头'
  AND date = '2024-09-01'
ORDER BY rank_in_strategy
LIMIT 20
```

### 第二步: 评分（严格时间控制）

对每只股票进行评分，**关键**：只使用2024-09-01及之前的数据

```python
# ✓ 正确：只使用历史数据
stock_data = get_stock_data(ticker, end_date='2024-09-01', days=30)
features = get_features(ticker, date='2024-09-01')

# ✗ 错误：使用了未来数据（特征穿越）
stock_data = get_stock_data(ticker, end_date='2024-10-01', days=30)  # 错误！
```

系统会调用多模型集成分析：
- LLM模型评分（OpenAI/DeepSeek/Qwen）
- ML特征打分
- 图形相似度分析（可选）

### 第三步: 计算实际表现

追踪股票在评分**之后**的表现：

```
评分日期: 2024-09-01
入场日期: 2024-09-02 (评分后第一个交易日)
出场日期: 2024-10-02 (30天后)

计算指标:
- 入场价格: 2024-09-02的收盘价
- 出场价格: 2024-10-02的收盘价
- 收益率 = (出场价 - 入场价) / 入场价 × 100%
- 期间最高价/最低价
- 最大涨幅/最大回撤
```

### 第四步: 生成分析报告

系统生成综合分析报告，包括：
- 整体表现统计
- 模型有效性分析
- 表现最好/最差的股票
- 关键洞察和建议

## 输出示例

### 控制台输出

```
╭─────────────────── Backtest Configuration ────────────────────╮
│ Backtesting Strategy Selection                                │
│                                                                │
│ Strategy: 均线多头                                             │
│ Scoring Date: 2024-09-01                                      │
│ Holding Period: 30 days                                       │
│ Max Stocks: 20                                                │
╰────────────────────────────────────────────────────────────────╯

Initializing services...

✓ OpenAI provider initialized
✓ DeepSeek provider initialized
✓ Qwen provider initialized

⠋ Running backtest for 均线多头...

────────────────── Backtest Overview ──────────────────
Strategy          均线多头
Scoring Date      2024-09-01
Holding Period    30 days
Stocks Analyzed   20

────────────────── Overall Performance ──────────────────
Average Return    8.45%
Median Return     7.20%
Std Deviation     12.30%
Max Return        35.60%
Min Return        -15.20%
Win Rate          70.0% (14/20)

────────────────── Model Effectiveness ──────────────────
Score-Return Correlation         0.456
High Score Avg Return (≥75)      12.30%
High Score Win Rate              85.0%
High Agreement Avg Return        10.20%
High Agreement Win Rate          75.0%

────────────────── Top 5 Performers ──────────────────
Ticker  Score   Return    Recommendation
000001  85.2    35.60%    强烈推荐 - 多维度分析结果优异
000002  78.5    28.30%    强烈推荐 - 多维度分析结果优异
000003  72.1    18.90%    推荐 - 综合表现良好
000004  68.9    15.40%    推荐 - 综合表现良好
000005  81.3    12.80%    强烈推荐 - 多维度分析结果优异

────────────────── Bottom 5 Performers ──────────────────
Ticker  Score   Return    Recommendation
000016  45.2    -15.20%   谨慎 - 存在一定风险
000017  52.8    -8.50%    中性 - 可持续观察
000018  61.3    -5.20%    推荐 - 综合表现良好
000019  48.7    -2.10%    谨慎 - 存在一定风险
000020  69.5    0.80%     推荐 - 综合表现良好

Key Insights:
  ✓ Strong positive correlation between model scores and returns
  ✓ Good win rate: 70.0%
  ✓ Strong average return: 8.45%
```

### JSON输出

```bash
# 保存详细结果到JSON文件
stock-scorer backtest "均线多头" 2024-09-01 --output backtest_results.json
```

```json
{
  "backtest_info": {
    "strategy_name": "均线多头",
    "scoring_date": "2024-09-01",
    "holding_period_days": 30,
    "total_stocks_analyzed": 20
  },
  "overall_performance": {
    "avg_return_pct": 8.45,
    "median_return_pct": 7.20,
    "std_dev_pct": 12.30,
    "max_return_pct": 35.60,
    "min_return_pct": -15.20,
    "winning_stocks": 14,
    "losing_stocks": 6,
    "win_rate_pct": 70.0
  },
  "model_effectiveness": {
    "score_return_correlation": 0.456,
    "high_score_avg_return": 12.30,
    "high_score_win_rate": 85.0,
    "high_agreement_avg_return": 10.20,
    "high_agreement_win_rate": 75.0
  },
  "top_performers": [...],
  "worst_performers": [...],
  "all_results": [
    {
      "ticker": "000001",
      "ensemble_score": 85.2,
      "confidence": 88.5,
      "recommendation": "强烈推荐 - 多维度分析结果优异",
      "model_agreement": "high",
      "entry_date": "2024-09-02",
      "entry_price": 15.20,
      "exit_date": "2024-10-02",
      "exit_price": 20.61,
      "absolute_return": 5.41,
      "pct_return": 35.60,
      "max_price": 21.05,
      "min_price": 14.80,
      "max_gain_pct": 38.49,
      "max_drawdown_pct": -2.63
    },
    ...
  ]
}
```

## 关键指标说明

### 整体表现指标

| 指标 | 说明 |
|------|------|
| **平均收益率** | 所有股票的平均收益率 |
| **中位数收益率** | 中位数，更能反映典型表现 |
| **标准差** | 收益率的波动程度 |
| **最大收益率** | 表现最好的股票收益率 |
| **最小收益率** | 表现最差的股票收益率 |
| **胜率** | 收益为正的股票占比 |

### 模型有效性指标

| 指标 | 说明 | 良好标准 |
|------|------|---------|
| **评分-收益相关性** | 模型评分与实际收益的相关系数 | > 0.3 |
| **高分股票平均收益** | 评分≥75的股票平均收益 | 高于整体平均 |
| **高分股票胜率** | 评分≥75的股票胜率 | > 70% |
| **高一致性平均收益** | 模型高度一致的股票平均收益 | 高于整体平均 |
| **高一致性胜率** | 模型高度一致的股票胜率 | > 70% |

### 单股表现指标

| 指标 | 说明 |
|------|------|
| **入场价格** | 评分后第一个交易日收盘价 |
| **出场价格** | 持仓期结束时的收盘价 |
| **绝对收益** | 出场价 - 入场价 |
| **收益率** | (出场价 - 入场价) / 入场价 × 100% |
| **最大涨幅** | 持仓期内的最高收益率 |
| **最大回撤** | 持仓期内的最大亏损率 |

## 时间控制详解

### 防止特征穿越的关键点

#### ✅ 正确做法

```python
# 评分日期: 2024-09-01
scoring_date = date(2024, 9, 1)

# 只使用9月1日及之前的数据
stock_data = get_stock_data(ticker, end_date=scoring_date, days=30)
features = get_factor_features(ticker, date=scoring_date)
basic_data = get_basic_data(ticker, date=scoring_date)

# 计算技术指标时也只用历史数据
ma_20 = calculate_ma(stock_data[:20])  # 最近20天的数据
```

#### ❌ 错误做法

```python
# 错误1: 使用未来数据评分
stock_data = get_stock_data(ticker, end_date=date(2024, 10, 1))  # 用了10月的数据！

# 错误2: 使用最新数据而不是指定日期的数据
features = get_factor_features(ticker)  # 默认用最新数据！

# 错误3: 看了结果再打分
if future_return > 0:  # 绝对不可以！
    score = 100
```

### 时间线示例

```
2024-08-01              2024-09-01         2024-09-02         2024-10-02
    |                       |                  |                  |
    |<--- 可用于评分的数据 -->|                  |                  |
    |                       |                  |                  |
    |                   评分时刻           入场时刻           出场时刻
    |                   (打分)           (买入)            (卖出)
    |                       |                  |                  |
    |                       |                  |<-- 追踪表现 -->   |
    |                       |                  |                  |
    |                       X 不能用这之后的数据  |                  |
                                               |                  |
                                          计算实际收益
```

## 高级用法

### 批量回测多个日期

```bash
# 创建批量回测脚本
# backtest_multiple.sh

for date in 2024-07-01 2024-08-01 2024-09-01; do
    echo "Backtesting $date..."
    stock-scorer backtest "均线多头" $date \
        --days 30 \
        --limit 20 \
        --output "results_$date.json"
done
```

### 对比不同持仓期

```bash
# 对比不同持仓期的表现
stock-scorer backtest "均线多头" 2024-09-01 --days 7 --output results_7d.json
stock-scorer backtest "均线多头" 2024-09-01 --days 15 --output results_15d.json
stock-scorer backtest "均线多头" 2024-09-01 --days 30 --output results_30d.json
```

### Python脚本调用

```python
import asyncio
from datetime import date
from src.cli.backtest_cmd import BacktestCommand

async def main():
    cmd = BacktestCommand()
    await cmd.run_backtest(
        strategy="均线多头",
        scoring_date="2024-09-01",
        holding_days=30,
        limit=20,
        output_file="backtest_results.json"
    )

asyncio.run(main())
```

## 结果分析建议

### 1. 评估模型质量

**相关性分析**:
- 相关性 > 0.5: 模型非常有效 ⭐⭐⭐⭐⭐
- 相关性 0.3-0.5: 模型较为有效 ⭐⭐⭐⭐
- 相关性 0.1-0.3: 模型略有效果 ⭐⭐⭐
- 相关性 < 0.1: 模型效果不明显 ⭐⭐
- 相关性 < 0: 模型可能需要重新设计 ⭐

**高分股票表现**:
- 如果高分股票(≥75)的平均收益显著高于整体，说明模型识别优质股票的能力强
- 如果高分股票胜率高，说明模型稳定性好

### 2. 评估战法有效性

**胜率分析**:
- 胜率 > 70%: 战法效果优秀
- 胜率 60-70%: 战法效果良好
- 胜率 50-60%: 战法效果一般
- 胜率 < 50%: 需要优化战法

**收益分析**:
- 平均收益 > 10%: 非常优秀（30天）
- 平均收益 5-10%: 优秀
- 平均收益 0-5%: 一般
- 平均收益 < 0: 需要改进

### 3. 风险评估

**波动性**:
- 标准差越大，收益波动越大，风险越高
- 最大回撤反映最坏情况下的损失

**一致性**:
- 模型高度一致的股票通常更可靠
- 如果高一致性股票表现更好，说明多模型集成有价值

## 常见问题

### Q1: 为什么有些股票没有30天完整数据？

**A**: 可能原因：
- 股票在期间停牌
- 评分日期距离现在不到30天
- 数据库数据缺失

系统会自动使用最近可用的数据，并在报告中说明实际持仓天数。

### Q2: 如何确保没有特征穿越？

**A**: 系统通过以下方式确保：
1. 所有数据查询都明确指定`target_date`参数
2. StockDataService的`get_stock_data`方法使用`end_date`限制
3. StrategyDataService的所有方法都基于指定日期
4. BacktestEngine严格验证日期顺序

### Q3: 评分需要多长时间？

**A**: 取决于：
- LLM provider数量（1-3个）
- 分析的股票数量
- API响应速度

典型情况：
- 单只股票：20-30秒（3个LLM并发）
- 20只股票：约10-15分钟

### Q4: 如何解读相关性？

**A**: 相关性衡量模型评分与实际收益的关系：
- 正相关：评分越高，收益越好 ✓
- 负相关：评分越高，收益越差 ✗（需要检查模型）
- 无相关：评分与收益无关（模型无效）

## 最佳实践

### 1. 选择合适的回测日期

- ✅ 选择有充足历史数据的日期（至少3个月前）
- ✅ 选择典型的市场环境（非极端行情）
- ❌ 避免选择过于接近当前的日期

### 2. 设置合理的持仓期

- 短线：7-15天
- 中线：20-40天
- 长线：60天以上

### 3. 控制回测规模

- 首次测试：10-20只股票
- 详细分析：30-50只股票
- 避免一次分析过多股票（API限制）

### 4. 保存结果以供后续分析

```bash
# 始终保存JSON结果
stock-scorer backtest "均线多头" 2024-09-01 \
    --output "results/backtest_20240901.json"
```

### 5. 定期回测验证模型

建议每月进行回测，跟踪模型表现趋势。

## 下一步

- 📊 使用Python/Pandas分析JSON结果
- 📈 可视化收益分布和相关性
- 🔄 调整模型权重和参数
- 📝 记录最佳实践和发现

---

**开始使用回测系统，验证你的投资策略！** 🚀
