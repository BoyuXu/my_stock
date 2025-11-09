# 技术分析功能使用指南

## 功能概述

技术分析模块为股票评分系统添加了完整的技术面分析能力，包括：

1. ✅ **自动生成K线图** - 专业的蜡烛图，包含MA5/MA20/MA60均线和成交量
2. ✅ **计算技术指标** - RSI、MACD、移动平均线、量能分析
3. ✅ **LLM视觉分析** - Claude/GPT-4V "看图"识别形态、趋势和信号
4. ✅ **综合评分** - 基本面 + 技术面加权评分

---

## 快速开始

### 基本使用（不含技术分析）

```bash
# 传统方式：只基于投资知识+基本面
.venv/bin/python -m src.cli.main score AAPL
```

### 启用技术分析

```bash
# 方式1：基本面70% + 技术面30%（默认权重）
.venv/bin/python -m src.cli.main score AAPL --technical

# 方式2：自定义权重，技术面占40%
.venv/bin/python -m src.cli.main score AAPL --technical --tech-weight 0.4

# 方式3：纯技术分析（100%技术面）
.venv/bin/python -m src.cli.main score AAPL --technical --tech-weight 1.0

# 方式4：结合RAG + 技术分析
.venv/bin/python -m src.cli.main score AAPL --rag --technical
```

---

## 命令参数说明

### 技术分析相关参数

| 参数 | 短参数 | 说明 | 默认值 |
|------|--------|------|--------|
| `--technical` | `-t` | 启用技术分析 | False (不启用) |
| `--tech-weight` | - | 技术面权重 (0.0-1.0) | 0.3 (30%) |

### 其他参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--days` / `-d` | 历史数据天数 | 30 |
| `--models` / `-m` | 使用的模型 | 全部可用模型 |
| `--output` / `-o` | 输出格式 | table |
| `--rag` | 启用RAG | False |

---

## 输出示例

### 不含技术分析（传统方式）

```
📊 Scoring AAPL...

Stock Scoring Results
┌────────┬─────────┬───────────┐
│ Model  │ Score   │ Time (ms) │
├────────┼─────────┼───────────┤
│ gpt    │ 78/100  │ 3450      │
└────────┴─────────┴───────────┘

Best Score: 78/100 (gpt)

Reasoning:
苹果公司基本面优秀，ROE 25%，营收稳定增长...
```

### 含技术分析

```
📊 Scoring AAPL...

Stock Scoring Results
┌────────┬─────────┬───────────┐
│ Model  │ Score   │ Time (ms) │
├────────┼─────────┼───────────┤
│ gpt    │ 81/100  │ 5230      │
└────────┴─────────┴───────────┘

Best Score: 81/100 (gpt)

Reasoning:
苹果公司基本面优秀，ROE 25%，营收稳定增长...

--- 技术面分析 (权重30%) ---
**趋势判断**: 上升趋势，总体向好
**价格位置**: 当前价¥185.50, MA20(¥180.20)之上, MA60(¥175.30)之上
**RSI指标**: 58.5 (正常区间)
**成交量**: 正常 (近期/平均=1.05)
**均线信号**: MA5上穿MA20，金叉信号

**图表分析**: K线图显示明显的上升通道，价格沿MA20稳步上行。
近期出现缩量回调至MA20附近，这是典型的回踩支撑位机会...

**技术评分**: 75/100

Strengths:
  ✓ 品牌价值高，生态系统完善
  ✓ 财务健康，现金流充沛
  ✓ 创新能力强，新产品周期

Concerns:
  ⚠ 估值偏高，P/E 28倍
  ⚠ 中国市场竞争加剧

Technical Analysis:
  Fundamental Score: 78/100
  Technical Score: 75/100
  Combined Score: 81/100

📊 K-line Chart: data/charts/AAPL_chart.png

Buy Signals:
  ▲ 均线金叉，短期趋势转强
  ▲ 站上MA20且缩量回调，可能是买入机会

Sell Signals:
  无明显信号
```

---

## 工作原理

### 技术分析流程

```
1. 从数据库获取股票数据（30-60天）
   ↓
2. 计算技术指标
   - MA5, MA20, MA60 移动平均线
   - RSI(14) 相对强弱指标
   - MACD (DIF, DEA, Histogram)
   - 成交量分析
   ↓
3. 生成K线图
   - 专业蜡烛图 (中国红绿配色)
   - 叠加均线系统
   - 成交量柱状图
   - 保存为PNG图片
   ↓
4. LLM视觉分析 (可选)
   - GPT-4 Vision 或 Claude "看图"
   - 识别趋势、形态、支撑阻力
   - 提取买卖信号
   - 给出技术面评分
   ↓
5. 规则评分
   - 基于量化指标计算分数
   - 趋势方向 (±20分)
   - RSI水平 (±15分)
   - 量价关系 (±10分)
   - 均线信号 (±10分)
   ↓
6. 综合评分
   - 基本面评分 × (1 - technical_weight)
   - 技术面评分 × technical_weight
   - 合并reasoning和信号
```

### 评分公式

```
最终分数 = 基本面分数 × (1 - W) + 技术面分数 × W

其中 W = technical_weight (默认 0.3)

例如：
基本面 = 78分
技术面 = 75分
权重 = 0.3

最终 = 78 × 0.7 + 75 × 0.3
     = 54.6 + 22.5
     = 77.1 ≈ 77分
```

---

## 技术指标说明

### 移动平均线 (MA)

- **MA5**: 5日均线，短期趋势
- **MA20**: 20日均线，"白线/持股线"
- **MA60**: 60日均线，"黄线/大哥线"

**作用**：
- 价格 > MA20 > MA60：多头排列，上升趋势
- 价格 < MA20 < MA60：空头排列，下降趋势
- 金叉/死叉信号

### RSI - 相对强弱指标

**范围**：0-100

**解读**：
- RSI > 70：超买区域，可能回调
- RSI < 30：超卖区域，可能反弹
- 40-60：正常区间

### MACD

**组成**：
- DIF (快线)：12日EMA - 26日EMA
- DEA (慢线)：DIF的9日EMA
- Histogram：DIF - DEA

**信号**：
- DIF上穿DEA：金叉，买入信号
- DIF下穿DEA：死叉，卖出信号
- Histogram > 0：多头市场
- Histogram < 0：空头市场

### 成交量分析

**状态判断**：
- 放量：近期成交量 > 平均 × 1.2
- 缩量：近期成交量 < 平均 × 0.8
- 正常：介于两者之间

**量价关系**：
- 上涨 + 放量：健康上涨
- 上涨 + 缩量：上涨乏力
- 下跌 + 放量：恐慌性抛售
- 下跌 + 缩量：惜售，可能见底

---

## 使用场景

### 场景1：纯基本面投资者

**配置**：不启用技术分析

```bash
.venv/bin/python -m src.cli.main score AAPL
```

**适合**：
- 长期价值投资
- 关注公司基本面
- 不在意短期波动

### 场景2：基本面为主，参考技术面

**配置**：启用技术分析，低权重（20-30%）

```bash
.venv/bin/python -m src.cli.main score AAPL --technical --tech-weight 0.2
```

**适合**：
- 基本面选股，技术面择时
- 寻找好公司的好价格
- 避免追高

### 场景3：基本面+技术面均衡

**配置**：中等权重（40-50%）

```bash
.venv/bin/python -m src.cli.main score AAPL --technical --tech-weight 0.5
```

**适合**：
- 中短期交易
- 重视趋势和形态
- 希望综合判断

### 场景4：纯技术分析

**配置**：高权重（80-100%）

```bash
.venv/bin/python -m src.cli.main score AAPL --technical --tech-weight 1.0
```

**适合**：
- 短线交易
- 趋势跟随策略
- 纯技术派

---

## 高级用法

### 批量评分 + 技术分析

```bash
# 评分多只股票并生成K线图
for ticker in AAPL TSLA NVDA MSFT; do
    .venv/bin/python -m src.cli.main score $ticker --technical --output json >> results.json
    echo "Completed $ticker"
done
```

### 只生成K线图（不评分）

```python
# Python脚本
from src.technical_analysis import ChartGenerator, IndicatorCalculator
from src.data_access.stock_data import StockDataService

# 获取数据
stock_service = StockDataService(db_config)
stock_data = await stock_service.get_stock_data("AAPL", days=60)

# 计算指标
calculator = IndicatorCalculator()
indicators = calculator.calculate_all_indicators(stock_data)

# 生成图表
generator = ChartGenerator()
chart_path = generator.generate_candlestick_chart("AAPL", stock_data, indicators)
print(f"Chart saved: {chart_path}")
```

### 自定义技术指标阈值

修改 `src/technical_analysis/technical_scorer.py` 中的 `_calculate_rule_based_score` 方法：

```python
# 调整RSI评分
if 35 <= rsi <= 65:  # 改为更宽松的正常区间
    score += 15
```

---

## 文件说明

### 生成的文件

```
data/
├── charts/              # K线图输出目录
│   ├── AAPL_chart.png
│   ├── TSLA_chart.png
│   └── ...
└── vector_db/           # RAG向量数据库（如果启用）
```

### 核心模块

```
src/technical_analysis/
├── __init__.py
├── chart_generator.py        # K线图生成
├── indicator_calculator.py   # 技术指标计算
├── visual_analyzer.py        # LLM视觉分析
└── technical_scorer.py       # 技术评分整合
```

---

## 性能和成本

### 不含技术分析

- **时间**：2-4秒/股票
- **成本**：$0.01-0.03/股票 (仅GPT基本面分析)

### 含技术分析（无视觉）

- **时间**：3-5秒/股票
- **成本**：$0.01-0.03/股票 (技术指标计算免费)

### 含技术分析（含视觉）

- **时间**：5-8秒/股票
- **成本**：$0.03-0.08/股票 (图像分析更贵)

### 优化建议

1. **不需要"看图"时**：可以关闭视觉分析，只用指标计算
   - 修改 `technical_scorer.py` 中 `enable_visual_analysis=False`

2. **批量评分时**：可以重用K线图，不需要每次都生成

3. **使用本地模型**：用Ollama代替GPT降低成本

---

## 常见问题

### Q1: 技术分析需要额外配置吗？

**A**: 不需要，只要安装了依赖（`uv sync`），直接加 `--technical` 即可。

### Q2: 可以只看技术面，不看基本面吗？

**A**: 可以，设置 `--tech-weight 1.0` 即为纯技术分析。

### Q3: K线图在哪里？

**A**: 保存在 `data/charts/` 目录，文件名为 `{TICKER}_chart.png`。

### Q4: 支持哪些股票市场？

**A**: 只要数据库中有数据，任何市场都支持（A股、港股、美股等）。

### Q5: 技术分析准确吗？

**A**: 技术分析提供参考，不能保证准确性。建议结合基本面综合判断。

### Q6: 能否自定义技术指标？

**A**: 可以！修改 `indicator_calculator.py` 添加自己的指标。

### Q7: LLM "看图" vs 指标计算，哪个更准？

**A**:
- **指标计算**：量化、客观、快速
- **LLM看图**：识别复杂形态、综合判断、成本高
- **建议**：两者结合（60% 规则 + 40% LLM）

---

## 下一步

1. ✅ 系统已完全实现，可以直接使用
2. 📝 准备您的投资知识文档
3. 🧪 测试不同权重的效果
4. 📊 批量评分并比较结果
5. 🎨 根据需要调整技术指标和评分规则

---

## 支持

如有问题，请查看：
- **主文档**：`README.md`
- **RAG指南**：`RAG_GUIDE.md`
- **快速开始**：`QUICKSTART_RAG.md`

祝您投资顺利！📈
