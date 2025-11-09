# 多模型集成分析 - 快速开始

## 5分钟上手指南

### 第一步: 配置API密钥

创建`.env`文件:
```bash
cp .env.example .env
```

编辑`.env`，填入至少一个API密钥:
```bash
OPENAI_API_KEY=sk-your-key-here
DEEPSEEK_API_KEY=your-key-here
QWEN_API_KEY=your-key-here

DB_HOST=localhost
DB_DATABASE=stock_data
DB_USERNAME=your_username
DB_PASSWORD=your_password
```

### 第二步: 配置模型

```bash
cp data/config/llm_config.example.yaml data/config/llm_config.yaml
```

### 第三步: 分析股票

```bash
# 分析单只股票
stock-scorer ensemble-analyze 000001

# 批量分析战法结果
stock-scorer ensemble-batch "均线多头" --limit 10
```

## 常用命令

### 1. 基础分析
```bash
# 最简单的分析
stock-scorer ensemble-analyze 000001
```

### 2. 指定战法
```bash
# 分析特定战法下的股票
stock-scorer ensemble-analyze 000001 --strategy "均线多头"
```

### 3. 完美案例对比
```bash
# 与历史完美案例对比
stock-scorer ensemble-analyze 000001 \
  --perfect-ticker 000002 \
  --perfect-date 2024-01-15
```

### 4. JSON输出
```bash
# 输出JSON格式，便于程序处理
stock-scorer ensemble-analyze 000001 --output json > result.json
```

### 5. 批量分析
```bash
# 分析战法前20只股票
stock-scorer ensemble-batch "均线多头" --limit 20

# JSON格式批量输出
stock-scorer ensemble-batch "均线多头" --limit 20 --output json
```

## API密钥获取

### OpenAI
1. 访问: https://platform.openai.com/api-keys
2. 创建新的API密钥
3. 费用: $0.01-0.06 per 1K tokens

### DeepSeek (推荐)
1. 访问: https://platform.deepseek.com
2. 注册并获取API密钥
3. 费用: ¥0.001 per 1K tokens (极低成本)

### Qwen (通义千问)
1. 访问: https://dashscope.aliyun.com
2. 开通DashScope服务
3. 获取API-KEY
4. 费用: 按调用量计费

## 示例输出

```
Analyzing stock: 000001

✓ OpenAI provider initialized
✓ DeepSeek provider initialized
✓ Qwen provider initialized

Analysis Results for 000001
┏━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Metric           ┃ Value      ┃
┡━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ Ensemble Score   │ 78.50/100  │
│ Confidence       │ 85.00%     │
│ Recommendation   │ 强烈推荐    │
└──────────────────┴────────────┘

LLM Model Scores
┏━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━━━━┓
┃ Model   ┃ Score  ┃ Reasoning         ┃
┡━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━━━━┩
│ openai  │ 80/100 │ 技术面走势良好... │
│ deepseek│ 77/100 │ 均线形态理想...   │
│ qwen    │ 79/100 │ 多项指标向好...   │
└─────────┴────────┴──────────────────┘

ML Feature Score: 76.00/100
Interpretation: 推荐 - 技术面整体向好

Model Agreement: high
各模型评分高度一致，结果可靠性高
```

## 理解评分

### 综合评分 (0-100)
- **75-100**: 强烈推荐 ⭐⭐⭐⭐⭐
- **60-74**: 推荐 ⭐⭐⭐⭐
- **50-59**: 中性 ⭐⭐⭐
- **40-49**: 谨慎 ⭐⭐
- **0-39**: 不推荐 ⭐

### 模型一致性
- **高度一致**: 所有模型结论基本相同 ✓
- **中等一致**: 模型间存在一定分歧 ~
- **一致性低**: 模型结论差异较大 ✗

### 置信度
- **80-100%**: 数据充分，分析可靠
- **60-79%**: 数据较充分，可参考
- **<60%**: 数据不足，谨慎参考

## 故障排查

### 问题1: 找不到命令
```
stock-scorer: command not found
```
**解决**:
```bash
pip install -e .
# 或者
python -m src.cli.main ensemble-analyze 000001
```

### 问题2: API密钥错误
```
Error: OpenAI API key is required
```
**解决**: 检查`.env`文件中的API密钥配置

### 问题3: 数据库连接失败
```
Error: Failed to connect to MySQL
```
**解决**:
- 确认MySQL服务运行中
- 检查`.env`中的数据库配置
- 验证用户名密码正确

### 问题4: 表不存在
```
Error: Table 'stock_selection_results' doesn't exist
```
**解决**: 确保数据库中存在所需表结构，参考`ENSEMBLE_GUIDE.md`中的表结构

## 性能提示

### 提升速度
1. 只启用必要的模型
2. 减少分析的股票数量
3. 使用并发分析

### 降低成本
1. 优先使用DeepSeek (成本仅为OpenAI的1/50)
2. 调整max_tokens参数
3. 使用更小的模型

### 提高准确性
1. 启用所有三个模型
2. 提供完美案例对比
3. 确保数据质量

## 下一步

- 📖 阅读完整文档: [ENSEMBLE_GUIDE.md](ENSEMBLE_GUIDE.md)
- 🔧 了解实现细节: [IMPLEMENTATION_SUMMARY.md](IMPLEMENTATION_SUMMARY.md)
- 💡 查看更多示例: 运行 `stock-scorer --help`

## 获取帮助

```bash
# 查看所有命令
stock-scorer --help

# 查看特定命令帮助
stock-scorer ensemble-analyze --help
stock-scorer ensemble-batch --help
```

---

**开始使用多模型集成分析，让AI助力你的投资决策！** 🚀
