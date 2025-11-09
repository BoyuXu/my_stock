# 回测示例说明

## 快速开始

### 方法1: 使用提供的脚本

#### Windows:
```bash
# 编辑 run_backtest_example.bat 修改战法名称和日期
# 双击运行或在命令行中执行：
run_backtest_example.bat
```

#### Linux/Mac:
```bash
# 给脚本执行权限
chmod +x run_backtest_example.sh

# 编辑脚本修改战法名称和日期
# 运行
./run_backtest_example.sh
```

### 方法2: 直接命令行

```bash
# 基本命令
stock-scorer backtest "均线多头" 2024-09-01

# 完整参数
stock-scorer backtest "均线多头" 2024-09-01 \
    --days 30 \
    --limit 20 \
    --output backtest_results.json
```

## 准备工作

### 1. 确认数据库中有数据

首先检查你的数据库中是否有相关数据：

```sql
-- 查看有哪些战法
SELECT DISTINCT strategy_name
FROM stock_selection_results
ORDER BY strategy_name;

-- 查看某个战法的数据日期范围
SELECT MIN(date) as earliest, MAX(date) as latest, COUNT(*) as total_records
FROM stock_selection_results
WHERE strategy_name = '你的战法名称';

-- 查看2024-09-01这天有哪些战法
SELECT strategy_name, COUNT(*) as stock_count
FROM stock_selection_results
WHERE date = '2024-09-01'
GROUP BY strategy_name;

-- 查看某个战法在2024-09-01选出了哪些股票
SELECT ticker, selection_score, rank_in_strategy
FROM stock_selection_results
WHERE strategy_name = '均线多头'
  AND date = '2024-09-01'
ORDER BY rank_in_strategy
LIMIT 20;
```

### 2. 确认API密钥配置

确保`.env`文件中至少配置了一个LLM API密钥：

```bash
# 至少配置以下之一
OPENAI_API_KEY=your-key
DEEPSEEK_API_KEY=your-key
QWEN_API_KEY=your-key

# 数据库配置
DB_HOST=localhost
DB_PORT=3306
DB_DATABASE=stock_data
DB_USERNAME=your_username
DB_PASSWORD=your_password
```

### 3. 确认数据表结构

确保数据库中存在以下表：

- `stock_selection_results` - 战法选股结果
- `stock_basic_d` - 股票日线数据
- `stock_factor_feature` - 股票因子特征（可选）

## 修改示例脚本

打开 `run_backtest_example.bat` (Windows) 或 `run_backtest_example.sh` (Linux/Mac)，修改以下参数：

```bash
# 修改为你的战法名称（从数据库查询得到）
STRATEGY_NAME="你的战法名称"

# 修改为你想回测的日期
# 注意：
# 1. 这个日期必须在数据库中有数据
# 2. 这个日期距离现在至少30天（以便计算30天收益）
DATE="2024-09-01"

# 持仓天数（可选修改）
DAYS=30

# 最多分析多少只股票（可选修改）
LIMIT=20
```

## 执行回测

### 示例1: 回测单个日期

```bash
# 回测2024年9月1日的"均线多头"战法
stock-scorer backtest "均线多头" 2024-09-01 --days 30 --limit 20
```

### 示例2: 保存详细结果

```bash
# 保存到JSON文件
stock-scorer backtest "均线多头" 2024-09-01 \
    --days 30 \
    --limit 20 \
    --output backtest_20240901.json
```

### 示例3: 不同持仓期对比

```bash
# 7天持仓
stock-scorer backtest "均线多头" 2024-09-01 --days 7 --output results_7d.json

# 15天持仓
stock-scorer backtest "均线多头" 2024-09-01 --days 15 --output results_15d.json

# 30天持仓
stock-scorer backtest "均线多头" 2024-09-01 --days 30 --output results_30d.json
```

### 示例4: 批量回测多个日期

创建一个批量脚本：

```bash
# batch_backtest.sh
#!/bin/bash

STRATEGY="均线多头"
DATES=("2024-07-01" "2024-08-01" "2024-09-01")

for date in "${DATES[@]}"; do
    echo "Backtesting $date..."
    stock-scorer backtest "$STRATEGY" $date \
        --days 30 \
        --limit 20 \
        --output "results_${date}.json"

    echo "Completed: $date"
    echo "---"
done

echo "All backtests completed!"
```

## 解读结果

### 1. 查看控制台输出

回测完成后，控制台会显示：

✅ **整体表现**
- 平均收益率
- 胜率
- 最大/最小收益

✅ **模型有效性**
- 评分与收益的相关性
- 高分股票的表现

✅ **最佳/最差股票**
- Top 5 表现最好的股票
- Bottom 5 表现最差的股票

### 2. 分析JSON结果

如果保存了JSON文件，可以用Python进一步分析：

```python
import json
import pandas as pd

# 读取结果
with open('backtest_results.json', 'r', encoding='utf-8') as f:
    results = json.load(f)

# 转换为DataFrame
df = pd.DataFrame(results['all_results'])

# 分析
print(f"平均收益: {df['pct_return'].mean():.2f}%")
print(f"胜率: {len(df[df['pct_return'] > 0]) / len(df) * 100:.1f}%")

# 按评分分组
high_score = df[df['ensemble_score'] >= 75]
low_score = df[df['ensemble_score'] < 60]

print(f"\n高分股票(≥75)平均收益: {high_score['pct_return'].mean():.2f}%")
print(f"低分股票(<60)平均收益: {low_score['pct_return'].mean():.2f}%")

# 相关性分析
correlation = df['ensemble_score'].corr(df['pct_return'])
print(f"\n评分-收益相关性: {correlation:.3f}")
```

## 常见问题排查

### 问题1: "No stocks found for strategy"

**原因**: 数据库中没有该日期/战法的数据

**解决**:
```sql
-- 查看可用的战法和日期
SELECT DISTINCT strategy_name, date
FROM stock_selection_results
WHERE date >= '2024-01-01'
ORDER BY date DESC, strategy_name;
```

### 问题2: "Failed to connect to MySQL"

**原因**: 数据库连接配置错误

**解决**:
1. 检查`.env`文件中的数据库配置
2. 确认MySQL服务正在运行
3. 测试连接：`mysql -h localhost -u username -p`

### 问题3: API调用失败

**原因**: API密钥未配置或无效

**解决**:
1. 检查`.env`中的API密钥
2. 确认API密钥有效且有余额
3. 至少配置一个可用的LLM provider

### 问题4: 某些股票缺少数据

**原因**: 股票在持仓期停牌或数据缺失

**处理**: 系统会自动跳过这些股票，在日志中会有警告信息

## 结果示例

以下是一个成功回测的示例输出：

```
Backtest Overview
Strategy          均线多头
Scoring Date      2024-09-01
Holding Period    30 days
Stocks Analyzed   20

Overall Performance
Average Return    8.45%      ← 平均收益率
Median Return     7.20%      ← 中位数收益率
Win Rate          70.0%      ← 胜率(14/20)

Model Effectiveness
Score-Return Correlation     0.456    ← 相关性(正相关，模型有效)
High Score Avg Return (≥75)  12.30%   ← 高分股票平均收益
High Score Win Rate          85.0%    ← 高分股票胜率

Key Insights:
✓ Strong positive correlation between model scores and returns
✓ Good win rate: 70.0%
✓ Strong average return: 8.45%
```

**这个结果说明**:
- ✅ 模型有效（正相关0.456）
- ✅ 战法选股质量好（胜率70%，平均收益8.45%）
- ✅ 高分股票表现更好（12.30% vs 8.45%）

## 下一步行动

根据回测结果：

### 如果结果好（相关性>0.3，胜率>60%）
1. ✅ 继续使用该模型和战法
2. 📊 在不同市场环境下多做几次回测验证
3. 🎯 考虑实盘小仓位测试

### 如果结果一般（相关性0.1-0.3，胜率50-60%）
1. 🔧 调整模型权重配置
2. 🎲 尝试不同的LLM组合
3. 📈 增加更多技术特征

### 如果结果差（相关性<0.1或负相关，胜率<50%）
1. ⚠️ 检查数据质量
2. 🔄 重新审视模型设计
3. 📚 研究失败案例，找出问题

---

**开始你的第一次回测吧！** 🚀

记住：回测只是验证，不能保证未来收益。请谨慎投资！
