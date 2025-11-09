# 多模型集成分析指南

## 概述

本系统现已支持多个大语言模型的集成分析，包括：
- **OpenAI GPT-4**: 最先进的通用大模型
- **DeepSeek**: 高性价比，优秀的中文支持
- **Qwen (通义千问)**: 阿里巴巴开发，专长金融分析

系统通过多维度分析为股票打分：
1. **LLM分析**: 多个大模型对股票基本面和技术面的综合评估
2. **特征打分**: 基于技术指标和因子特征的量化打分
3. **图形相似度**: 与完美案例的形态相似度对比

## 快速开始

### 1. 配置API密钥

复制环境变量模板并配置你的API密钥:

```bash
cp .env.example .env
```

编辑`.env`文件，填入你的API密钥:

```bash
# LLM Provider API Keys
OPENAI_API_KEY=sk-your-openai-api-key-here
DEEPSEEK_API_KEY=your-deepseek-api-key-here
QWEN_API_KEY=your-qwen-api-key-here

# MySQL Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_DATABASE=stock_data
DB_USERNAME=your_username
DB_PASSWORD=your_password
```

### 2. 配置LLM模型

复制配置文件模板:

```bash
cp data/config/llm_config.example.yaml data/config/llm_config.yaml
```

根据需要调整`llm_config.yaml`:

```yaml
llm_providers:
  openai:
    provider: openai
    model: gpt-4-turbo
    temperature: 0.7
    max_tokens: 2000
    timeout_seconds: 30
    enabled: true

  deepseek:
    provider: deepseek
    model: deepseek-chat
    temperature: 0.7
    max_tokens: 2000
    timeout_seconds: 30
    enabled: true

  qwen:
    provider: qwen
    model: qwen-plus
    temperature: 0.7
    max_tokens: 2000
    timeout_seconds: 30
    enabled: true

ensemble:
  weights:
    llm_models: 0.4          # LLM模型权重
    ml_features: 0.4         # 特征打分权重
    pattern_similarity: 0.2  # 图形相似度权重
```

## 使用方法

### 分析单只股票

对单只股票进行全面的多模型分析:

```bash
# 基本分析
stock-scorer ensemble-analyze 000001

# 指定战法策略
stock-scorer ensemble-analyze 000001 --strategy "均线多头"

# 与完美案例对比
stock-scorer ensemble-analyze 000001 --perfect-ticker 000002 --perfect-date 2024-01-15

# 输出JSON格式
stock-scorer ensemble-analyze 000001 --output json
```

### 批量分析战法结果

对某个战法筛选出的股票进行批量分析和排序:

```bash
# 分析前10只
stock-scorer ensemble-batch "均线多头" --limit 10

# 分析前20只并输出JSON
stock-scorer ensemble-batch "均线多头" --limit 20 --output json
```

## 分析结果说明

### 综合评分 (Ensemble Score)

系统会给出0-100分的综合评分，由以下部分加权组成:

| 组件 | 权重 | 说明 |
|------|------|------|
| LLM模型评分 | 40% | 所有启用的LLM模型的平均分 |
| 特征打分 | 40% | 基于技术指标和因子特征的量化评分 |
| 图形相似度 | 20% | 与完美案例的形态相似度(可选) |

### 评分等级

- **75-100分**: 强烈推荐 - 多维度分析结果优异
- **60-74分**: 推荐 - 综合表现良好
- **50-59分**: 中性 - 可持续观察
- **40-49分**: 谨慎 - 存在一定风险
- **0-39分**: 不推荐 - 综合表现较弱

### 模型一致性 (Model Agreement)

系统会计算不同LLM模型之间的评分一致性:

- **高度一致** (标准差 < 5): 各模型评分高度一致，结果可靠性高
- **中等一致** (标准差 < 15): 各模型评分存在一定分歧，建议综合参考
- **一致性低** (标准差 ≥ 15): 各模型评分分歧较大，建议谨慎决策

## 输出示例

### 表格格式输出

```
Analysis Results for 000001
┏━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━┓
┃ Metric             ┃ Value          ┃
┡━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━┩
│ Ensemble Score     │ 78.50/100      │
│ Confidence         │ 85.00%         │
│ Recommendation     │ 强烈推荐        │
└────────────────────┴────────────────┘

LLM Model Scores
┏━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Model    ┃ Score  ┃ Reasoning                ┃
┡━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ openai   │ 80/100 │ 技术面走势良好，成交量...│
│ deepseek │ 77/100 │ 均线形态理想，MACD金叉... │
│ qwen     │ 79/100 │ 多项指标向好，短期看涨... │
└──────────┴────────┴─────────────────────────┘

ML Feature Score: 76.00/100
Interpretation: 推荐 - 技术面整体向好

Model Agreement: high
Interpretation: 各模型评分高度一致，结果可靠性高
```

### JSON格式输出

```json
{
  "ticker": "000001",
  "analysis_date": "2024-01-20",
  "ensemble_score": {
    "overall_score": 78.50,
    "confidence": 85.00,
    "component_scores": {
      "llm_average": 78.67,
      "ml_score": 76.00,
      "similarity_score": null
    }
  },
  "llm_results": {
    "openai": {"score": 80, "reasoning": "..."},
    "deepseek": {"score": 77, "reasoning": "..."},
    "qwen": {"score": 79, "reasoning": "..."}
  },
  "recommendation": "强烈推荐 - 多维度分析结果优异",
  "model_agreement": {
    "agreement_level": "high",
    "std_dev": 1.25,
    "interpretation": "各模型评分高度一致，结果可靠性高"
  }
}
```

## 技术架构

### 数据流程

```
┌─────────────────┐
│ MySQL 数据库     │
│ - stock_selection_results  │
│ - stock_basic_d            │
│ - stock_factor_feature     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────┐
│   MultiModelEnsemble        │
│                             │
│  ┌─────────────────────┐   │
│  │ LLM分析 (并行)       │   │
│  │ - OpenAI            │   │
│  │ - DeepSeek          │   │
│  │ - Qwen              │   │
│  └─────────────────────┘   │
│                             │
│  ┌─────────────────────┐   │
│  │ ML特征打分           │   │
│  │ - 技术指标          │   │
│  │ - 量价特征          │   │
│  └─────────────────────┘   │
│                             │
│  ┌─────────────────────┐   │
│  │ 图形相似度分析       │   │
│  │ - 价格模式          │   │
│  │ - 趋势方向          │   │
│  └─────────────────────┘   │
│                             │
└────────┬────────────────────┘
         │
         ▼
┌─────────────────┐
│   加权综合评分   │
└─────────────────┘
```

### 核心模块

#### 1. LLM Providers (`src/llm_providers/`)
- `openai_provider.py`: OpenAI GPT集成
- `deepseek_provider.py`: DeepSeek集成
- `qwen_provider.py`: Qwen(通义千问)集成

#### 2. 数据访问层 (`src/data_access/`)
- `strategy_data.py`: 战法选股结果、基础数据、因子特征访问

#### 3. 分析模块
- `src/similarity/`: 图形相似度分析
- `src/ml_scoring/`: 基于特征的ML打分
- `src/ensemble/`: 多模型集成

## 数据库表结构要求

### stock_selection_results
```sql
CREATE TABLE stock_selection_results (
    id BIGINT PRIMARY KEY,
    date DATE NOT NULL,
    ticker VARCHAR(10) NOT NULL,
    strategy_name VARCHAR(50) NOT NULL,
    selection_score DECIMAL(10,4),
    rank_in_strategy INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_date_strategy (date, strategy_name)
);
```

### stock_basic_d
```sql
CREATE TABLE stock_basic_d (
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    open DECIMAL(10,2),
    high DECIMAL(10,2),
    low DECIMAL(10,2),
    close DECIMAL(10,2),
    volume BIGINT,
    turnover DECIMAL(15,2),
    amplitude DECIMAL(6,3),
    change_pct DECIMAL(6,3),
    change_amount DECIMAL(10,2),
    turnover_rate DECIMAL(6,3),
    PRIMARY KEY (ticker, date)
);
```

### stock_factor_feature
```sql
CREATE TABLE stock_factor_feature (
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    momentum_5d DECIMAL(10,4),
    momentum_10d DECIMAL(10,4),
    momentum_20d DECIMAL(10,4),
    volatility_20d DECIMAL(10,4),
    rsi DECIMAL(10,4),
    macd DECIMAL(10,4),
    volume_ratio DECIMAL(10,4),
    turnover_rate DECIMAL(6,3),
    -- 更多因子特征...
    PRIMARY KEY (ticker, date)
);
```

## 最佳实践

### 1. 选择合适的LLM组合

- **成本优先**: 使用DeepSeek + Qwen
- **质量优先**: 使用OpenAI + DeepSeek + Qwen
- **速度优先**: 只使用DeepSeek

### 2. 调整集成权重

根据实际情况调整`llm_config.yaml`中的权重:

```yaml
ensemble:
  weights:
    llm_models: 0.5      # 更依赖LLM判断
    ml_features: 0.3     # 减少量化指标权重
    pattern_similarity: 0.2
```

### 3. 完美案例的选择

选择完美案例时应注意:
- 选择同类型、同规模的股票
- 选择在相似市场环境下的案例
- 确保完美案例有足够的历史数据

## 故障排查

### 1. API密钥错误

```
Error: OpenAI API key is required
```

**解决方案**: 检查`.env`文件中的API密钥配置

### 2. 数据库连接失败

```
Error: Failed to connect to MySQL
```

**解决方案**:
- 检查MySQL服务是否运行
- 验证`.env`中的数据库配置
- 确认数据库用户权限

### 3. 表不存在

```
Error: Table 'stock_selection_results' doesn't exist
```

**解决方案**: 确保数据库中存在所需的表结构

## 性能优化

### 并行处理

系统自动并行调用多个LLM，显著提升分析速度:
- 串行处理: ~60秒 (3个模型 × 20秒)
- 并行处理: ~20秒 (最慢的模型响应时间)

### 批量分析

使用`ensemble-batch`命令时，系统会并行分析多只股票，建议:
- 单次分析不超过20只股票
- 根据API速率限制调整并发数

## 扩展开发

### 添加新的LLM Provider

1. 创建新的provider类:

```python
# src/llm_providers/new_provider.py
from src.llm_providers.base import LLMProvider

class NewProvider(LLMProvider):
    async def score_stock(self, prompt: str, temperature: float = 0.7) -> str:
        # 实现API调用
        pass
```

2. 在配置文件中添加:

```yaml
llm_providers:
  new_model:
    provider: new_provider
    model: model-name
    enabled: true
```

### 自定义特征权重

修改`src/ml_scoring/feature_scorer.py`中的权重:

```python
def _initialize_feature_weights(self) -> dict[str, float]:
    return {
        "momentum_20d": 0.15,  # 增加动量权重
        "rsi": 0.10,           # 增加RSI权重
        # ...
    }
```

## 相关文档

- [快速开始指南](QUICKSTART_RAG.md)
- [技术分析指南](TECHNICAL_ANALYSIS_GUIDE.md)
- [RAG实现指南](RAG_IMPLEMENTATION.md)
- [知识导入指南](KNOWLEDGE_IMPORT_GUIDE.md)

## 支持与反馈

如有问题或建议，请联系开发团队或提交Issue。
