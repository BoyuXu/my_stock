# 知识文档模板使用指南

这个目录包含了三个示例知识文档模板，帮助您快速开始构建自己的投资知识库。

## 📚 模板列表

### 1. `investment_principles_template.md` - 投资原则模板

**用途**：定义您的核心投资理念和选股标准

**包含内容**：
- 核心投资理念（价值投资、长期持有等）
- 财务指标要求（ROE、负债率、增长率等）
- 行业偏好
- 风险控制和仓位管理
- 买入卖出原则

**适合**：作为您的投资"宪法"，LLM评分时的最高指导原则

### 2. `technical_analysis_template.md` - 技术分析模板

**用途**：定义技术分析的判断标准和交易策略

**包含内容**：
- 趋势判断（均线系统）
- 动量指标（RSI、MACD）
- 成交量分析
- K线形态识别
- 支撑与阻力
- 综合买卖信号

**适合**：如果您使用技术分析辅助判断买卖时机

### 3. `sector_analysis_template.md` - 行业分析模板

**用途**：记录各行业的投资逻辑和选股标准

**包含内容**：
- 主要行业分析（科技、消费、医疗、金融、新能源等）
- 行业生命周期
- 关键指标
- 细分领域优选
- 行业轮动策略

**适合**：自上而下选股，或评估某只股票是否属于优质赛道

## 🚀 如何使用

### 方法1：直接上传模板（快速开始）

如果您认同模板中的投资理念，可以直接使用：

```bash
# 上传投资原则
.venv/bin/python -m src.cli.main docs-add \
    data/knowledge_docs/examples/investment_principles_template.md \
    --category principles

# 上传技术分析
.venv/bin/python -m src.cli.main docs-add \
    data/knowledge_docs/examples/technical_analysis_template.md \
    --category technical

# 上传行业分析
.venv/bin/python -m src.cli.main docs-add \
    data/knowledge_docs/examples/sector_analysis_template.md \
    --category sectors
```

### 方法2：自定义后上传（推荐）

1. **复制模板到您的工作目录**

```bash
cp data/knowledge_docs/examples/investment_principles_template.md ~/Documents/my_investment_principles.md
cp data/knowledge_docs/examples/technical_analysis_template.md ~/Documents/my_technical_analysis.md
cp data/knowledge_docs/examples/sector_analysis_template.md ~/Documents/my_sector_analysis.md
```

2. **根据您的投资理念修改**

用任何文本编辑器打开文件，修改内容：
- 调整财务指标阈值（如ROE > 20%而不是15%）
- 添加您独特的选股标准
- 删除不适用的部分
- 添加您的成功/失败案例

3. **上传自定义文档**

```bash
.venv/bin/python -m src.cli.main docs-add ~/Documents/my_investment_principles.md --category principles
.venv/bin/python -m src.cli.main docs-add ~/Documents/my_technical_analysis.md --category technical
.venv/bin/python -m src.cli.main docs-add ~/Documents/my_sector_analysis.md --category sectors
```

### 方法3：混合使用

您也可以：
- 使用投资原则模板 + 自己的行业分析
- 只使用基本面模板，不用技术分析
- 添加额外的自定义文档（风险管理、仓位管理等）

## 📝 自定义建议

### 投资原则文档

**必须包含的内容**：
- ✅ 您的风险偏好（激进/稳健/保守）
- ✅ 核心选股标准（至少5条）
- ✅ 明确的财务指标阈值
- ✅ 止损和卖出原则

**可选内容**：
- 📌 成功投资案例分析
- 📌 失败教训总结
- 📌 特定市场环境下的策略调整

### 技术分析文档

**建议**：
- 如果不使用技术分析，可以不上传此文档
- 如果使用，明确您最看重的2-3个指标
- 避免指标过多导致信号冲突

### 行业分析文档

**建议**：
- 只保留您熟悉的行业
- 添加最新的行业动态
- 定期更新（每季度或半年）

## 🔄 文档更新流程

### 当需要更新投资原则时

1. **修改本地文件**

编辑 `~/Documents/my_investment_principles.md`

2. **重新上传**

```bash
# 先删除旧版本（获取doc_id）
.venv/bin/python -m src.cli.main docs-list

# 删除旧文档
.venv/bin/python -m src.cli.main docs-delete <old_doc_id> --force

# 上传新版本
.venv/bin/python -m src.cli.main docs-add ~/Documents/my_investment_principles.md --category principles
```

3. **重建RAG索引**

```bash
.venv/bin/python -m src.cli.main rag-rebuild --force
```

## 💡 最佳实践

### 文档组织

**推荐结构**：
```
您的投资知识库/
├── 核心原则/
│   └── investment_principles.md        [必需]
├── 选股方法/
│   ├── fundamental_analysis.md         [推荐]
│   ├── technical_analysis.md           [可选]
│   └── valuation_methods.md            [推荐]
├── 行业研究/
│   ├── technology_sector.md
│   ├── consumer_sector.md
│   └── healthcare_sector.md
├── 风险管理/
│   └── risk_management.md              [推荐]
└── 案例学习/
    ├── success_cases.md                [可选但有帮助]
    └── failure_lessons.md              [可选但有帮助]
```

### 文档质量

**好的文档特征**：
- ✅ 具体量化的标准（"ROE > 15%"而不是"ROE要高"）
- ✅ 清晰的逻辑结构
- ✅ 真实案例支撑
- ✅ 定期更新

**避免**：
- ❌ 过于模糊的表述（"好公司"、"合理估值"）
- ❌ 互相矛盾的原则
- ❌ 过时的信息
- ❌ 纯理论，没有实践指导

### 文档数量

**建议**：
- **最少**：1个核心投资原则文档（~3000字）
- **适中**：3-5个文档，分别覆盖原则、基本面、行业（~15000字）
- **丰富**：8-10个文档，包括案例分析、风险管理等（~30000字）
- **最多**：不建议超过20个文档（除非使用RAG）

### RAG使用建议

**文档数 < 5个**：
- 可以不用RAG，直接注入
- 命令：`stock-scorer score AAPL`

**文档数 5-10个**：
- 建议使用RAG
- 命令：`stock-scorer score AAPL --rag`

**文档数 > 10个**：
- 必须使用RAG
- 否则会超出LLM token限制

## 🎯 快速入门示例

### 完整的5分钟设置

```bash
# 1. 复制并修改模板
cp data/knowledge_docs/examples/investment_principles_template.md ~/my_principles.md
# 用编辑器打开 ~/my_principles.md，修改为您的投资原则

# 2. 上传文档
.venv/bin/python -m src.cli.main docs-add ~/my_principles.md --category principles

# 3. 查看文档
.venv/bin/python -m src.cli.main docs-list

# 4. 构建RAG索引
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface --force

# 5. 测试评分
.venv/bin/python -m src.cli.main score AAPL --rag
```

## ❓ 常见问题

### Q1: 我可以用中文写文档吗？

**A**: 完全可以！系统支持中文、英文以及中英混合。

### Q2: 文档格式有什么要求？

**A**: 支持 `.md`, `.txt`, `.pdf`, `.docx`。推荐用Markdown（.md）因为格式清晰。

### Q3: 模板中的内容我不全部认同怎么办？

**A**: 请自由修改！这些只是示例，最重要的是体现**您自己**的投资理念。

### Q4: 可以上传其他类型的文档吗？

**A**: 可以！比如：
- 个人投资日记
- 行业研报总结
- 财经书籍摘录
- 投资大师语录

只要是对评估股票有帮助的知识都可以。

### Q5: 文档需要多详细？

**A**: 建议：
- 有具体的量化指标（数字）
- 有清晰的判断标准
- 3000-5000字为宜（单个文档）

太简单可能指导性不足，太复杂LLM也难以准确理解。

## 📚 更多资源

- **完整文档**：[../../../README.md](../../../README.md)
- **RAG详细指南**：[../../../RAG_GUIDE.md](../../../RAG_GUIDE.md)
- **快速开始**：[../../../QUICKSTART_RAG.md](../../../QUICKSTART_RAG.md)

---

**祝您构建出最适合自己的投资知识库！** 📈
