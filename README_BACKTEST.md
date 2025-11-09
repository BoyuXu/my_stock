# 股票推荐系统 - 回测功能完整指南

## 🎯 回测系统已就绪！

我已经为你的stock_recommendation项目添加了完整的回测功能，可以严格防止特征穿越，验证模型和战法的有效性。

## ✨ 核心功能

### 1. 严格的时间控制
- ✅ **零穿越保证**: 评分时绝不使用未来数据
- ✅ **时间点验证**: 系统自动验证评分日期 < 出场日期
- ✅ **数据隔离**: 完全分离历史数据（用于评分）和未来数据（用于验证）

### 2. 多模型集成评分
- 🤖 **OpenAI GPT-4**: 通用大模型
- 🤖 **DeepSeek**: 高性价比中文模型
- 🤖 **Qwen**: 阿里通义千问（金融专长）
- 📊 **ML特征打分**: 基于技术指标的量化评分
- 📈 **图形相似度**: 与完美案例的形态对比

### 3. 全面的性能追踪
- 📊 入场/出场价格记录
- 💰 绝对收益和百分比收益
- 📈 期间最高价和最大涨幅
- 📉 期间最低价和最大回撤
- 🎯 胜率和平均收益统计

### 4. 模型有效性验证
- 🔗 评分-收益相关性分析
- ⭐ 高分股票表现统计
- 🤝 模型一致性效果分析
- 📊 Top/Bottom股票对比

## 🚀 快速开始

### 第一步: 准备数据

确保你的MySQL数据库中有以下数据：

```sql
-- 1. 查看你有哪些战法
SELECT DISTINCT strategy_name
FROM stock_selection_results
ORDER BY strategy_name;

-- 2. 查看2024-09-01有哪些战法数据
SELECT strategy_name, COUNT(*) as stock_count
FROM stock_selection_results
WHERE date = '2024-09-01'
GROUP BY strategy_name;
```

### 第二步: 配置API密钥

确保`.env`文件中至少配置了一个LLM API密钥：

```bash
# 至少配置以下之一（推荐DeepSeek，性价比最高）
DEEPSEEK_API_KEY=your-deepseek-api-key
OPENAI_API_KEY=your-openai-api-key
QWEN_API_KEY=your-qwen-api-key

# 数据库配置
DB_HOST=localhost
DB_DATABASE=stock_data
DB_USERNAME=your_username
DB_PASSWORD=your_password
```

### 第三步: 执行回测

#### 方式1: 使用脚本（推荐新手）

**Windows:**
```bash
# 1. 编辑 run_backtest_example.bat
# 2. 修改 STRATEGY_NAME 为你的战法名称
# 3. 修改 DATE 为回测日期
# 4. 双击运行或执行：
run_backtest_example.bat
```

**Linux/Mac:**
```bash
# 1. 给脚本执行权限
chmod +x run_backtest_example.sh

# 2. 编辑脚本修改战法和日期
# 3. 运行
./run_backtest_example.sh
```

#### 方式2: 直接命令（推荐熟悉CLI的用户）

```bash
# 基本用法
stock-scorer backtest "均线多头" 2024-09-01

# 完整参数
stock-scorer backtest "均线多头" 2024-09-01 \
    --days 30 \
    --limit 20 \
    --output backtest_results.json
```

## 📊 示例输出

```
╭─────────────── Backtest Configuration ───────────────╮
│ Strategy: 均线多头                                    │
│ Scoring Date: 2024-09-01                            │
│ Holding Period: 30 days                             │
│ Max Stocks: 20                                       │
╰──────────────────────────────────────────────────────╯

Initializing services...
✓ DeepSeek provider initialized
✓ Qwen provider initialized

⠋ Running backtest...

────────────── Backtest Overview ──────────────
Strategy          均线多头
Scoring Date      2024-09-01
Holding Period    30 days
Stocks Analyzed   20

────────────── Overall Performance ──────────────
Average Return    8.45%
Median Return     7.20%
Std Deviation     12.30%
Max Return        35.60%
Min Return        -15.20%
Win Rate          70.0% (14/20)

────────────── Model Effectiveness ──────────────
Score-Return Correlation         0.456
High Score Avg Return (≥75)      12.30%
High Score Win Rate              85.0%

────────────── Top 5 Performers ──────────────
Ticker  Score   Return    Recommendation
000001  85.2    35.60%    强烈推荐
000002  78.5    28.30%    强烈推荐
000003  72.1    18.90%    推荐

Key Insights:
  ✓ Strong positive correlation (0.456)
  ✓ Good win rate: 70.0%
  ✓ Strong average return: 8.45%
```

## 📁 项目结构

```
stock_recommendation/
├── src/
│   ├── backtest/               ← 新增：回测模块
│   │   ├── __init__.py
│   │   └── backtest_engine.py  ← 核心回测引擎
│   │
│   ├── ensemble/               ← 新增：多模型集成
│   │   └── multi_model_ensemble.py
│   │
│   ├── similarity/             ← 新增：相似度分析
│   │   └── pattern_similarity.py
│   │
│   ├── ml_scoring/             ← 新增：ML打分
│   │   └── feature_scorer.py
│   │
│   ├── llm_providers/
│   │   ├── openai_provider.py
│   │   ├── deepseek_provider.py  ← 新增
│   │   └── qwen_provider.py      ← 新增
│   │
│   ├── cli/
│   │   ├── backtest_cmd.py     ← 新增：回测命令
│   │   ├── ensemble_cmd.py     ← 新增：集成分析命令
│   │   └── main.py             ← 更新
│   │
│   └── data_access/
│       └── strategy_data.py    ← 新增：战法数据访问
│
├── run_backtest_example.bat    ← 新增：Windows脚本
├── run_backtest_example.sh     ← 新增：Linux/Mac脚本
├── BACKTEST_GUIDE.md           ← 新增：回测详细指南
├── BACKTEST_EXAMPLE.md         ← 新增：示例说明
├── ENSEMBLE_GUIDE.md           ← 新增：集成分析指南
└── README_BACKTEST.md          ← 本文档
```

## 🎓 使用场景

### 场景1: 验证战法有效性

```bash
# 回测某个战法在特定日期的表现
stock-scorer backtest "MACD金叉" 2024-09-01 --days 30
```

**分析重点**:
- 平均收益率是否为正
- 胜率是否超过50%
- 收益波动是否可接受

### 场景2: 评估模型质量

```bash
# 回测并保存详细结果
stock-scorer backtest "均线多头" 2024-09-01 \
    --output model_validation.json
```

**分析重点**:
- 评分-收益相关性
- 高分股票是否表现更好
- 模型一致性是否提升准确率

### 场景3: 优化持仓期

```bash
# 对比不同持仓期
stock-scorer backtest "突破前高" 2024-09-01 --days 7
stock-scorer backtest "突破前高" 2024-09-01 --days 15
stock-scorer backtest "突破前高" 2024-09-01 --days 30
```

**分析重点**:
- 哪个持仓期收益最高
- 短期vs长期的胜率差异
- 波动性变化

### 场景4: 批量历史验证

```bash
# 批量回测多个日期
for date in 2024-07-01 2024-08-01 2024-09-01; do
    stock-scorer backtest "均线多头" $date \
        --output "results_${date}.json"
done
```

**分析重点**:
- 模型在不同市场环境下的稳定性
- 战法的持续有效性
- 最佳/最差时期分析

## 📊 如何解读结果

### 优秀指标
- ✅ 评分-收益相关性 > 0.3
- ✅ 胜率 > 60%
- ✅ 平均收益 > 5%（30天）
- ✅ 高分股票平均收益 > 整体平均

### 需要改进
- ⚠️ 相关性 < 0.1（模型无效）
- ⚠️ 胜率 < 50%（不如随机）
- ⚠️ 负相关（模型可能反向）
- ⚠️ 高分股票表现更差

## 🛡️ 防穿越保证

系统通过以下机制确保零穿越：

1. **时间验证**
```python
# 评分日期必须早于今天
if scoring_date >= date.today():
    raise ValueError("Cannot score future dates")
```

2. **数据隔离**
```python
# 只使用评分日期及之前的数据
stock_data = get_stock_data(ticker, end_date=scoring_date)
features = get_features(ticker, date=scoring_date)
```

3. **未来数据追踪**
```python
# 入场日期 = 评分日期 + 1天
entry_date = scoring_date + timedelta(days=1)

# 只计算入场后的收益
performance = calculate_return(entry_date, exit_date)
```

## 📚 详细文档

| 文档 | 说明 |
|------|------|
| [BACKTEST_GUIDE.md](BACKTEST_GUIDE.md) | 完整的回测系统指南 |
| [BACKTEST_EXAMPLE.md](BACKTEST_EXAMPLE.md) | 快速上手示例 |
| [ENSEMBLE_GUIDE.md](ENSEMBLE_GUIDE.md) | 多模型集成分析指南 |
| [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md) | 技术实现总结 |

## 🔧 故障排查

### 问题：找不到战法数据

```sql
-- 查询可用的战法和日期
SELECT strategy_name, date, COUNT(*) as stocks
FROM stock_selection_results
WHERE date >= '2024-01-01'
GROUP BY strategy_name, date
ORDER BY date DESC;
```

### 问题：数据库连接失败

```bash
# 1. 检查MySQL是否运行
mysql -u your_username -p

# 2. 验证.env配置
cat .env | grep DB_

# 3. 测试连接
python -c "from src.data_access.stock_data import StockDataService; \
from src.models.config import AppConfig; \
service = StockDataService(AppConfig().get_database_config()); \
print('Connected!')"
```

### 问题：API调用失败

```bash
# 检查API密钥
cat .env | grep API_KEY

# 测试API
python -c "from openai import OpenAI; \
client = OpenAI(api_key='your-key'); \
print('API works!')"
```

## 💡 最佳实践

### 1. 选择合适的回测日期
- ✅ 至少3个月前（确保有完整的持仓期数据）
- ✅ 避免极端市场环境（除非专门测试）
- ✅ 有充足历史数据的日期

### 2. 控制分析规模
- 首次测试：10-20只股票
- 详细分析：30-50只股票
- 避免一次过多（API限流）

### 3. 保存结果
```bash
# 始终保存JSON以便后续分析
stock-scorer backtest "战法" 2024-09-01 \
    --output "results/backtest_$(date +%Y%m%d).json"
```

### 4. 定期验证
- 每月回测验证模型表现
- 记录结果趋势
- 及时调整策略

## 🎯 下一步行动

### 立即行动
1. ✅ 检查数据库中的战法和日期
2. ✅ 配置至少一个LLM API密钥
3. ✅ 运行第一次回测
4. ✅ 分析结果并记录

### 深入分析
1. 📊 使用Python分析JSON结果
2. 📈 绘制收益分布图
3. 🔍 研究失败案例
4. 🎯 优化模型参数

### 持续改进
1. 🔄 定期回测验证
2. 📚 积累最佳实践
3. 🚀 逐步优化策略
4. 💼 小仓位实盘验证

## ⚠️ 重要提醒

1. **回测≠未来收益**: 历史表现不代表未来结果
2. **数据质量**: 确保数据准确完整
3. **过拟合风险**: 避免过度优化历史数据
4. **风险控制**: 严格止损，控制仓位
5. **谨慎投资**: 仅供参考，风险自负

## 📞 获取帮助

```bash
# 查看帮助
stock-scorer backtest --help

# 查看所有命令
stock-scorer --help

# 查看集成分析命令
stock-scorer ensemble-analyze --help
stock-scorer ensemble-batch --help
```

---

## 🎉 开始你的回测之旅！

```bash
# 第一次回测（使用你的真实数据）
stock-scorer backtest "你的战法名称" 2024-09-01 --days 30 --limit 20

# 或者运行示例脚本
./run_backtest_example.sh  # Linux/Mac
run_backtest_example.bat   # Windows
```

**祝你投资顺利！记住：回测是工具，风控是关键！** 🚀📈
