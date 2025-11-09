# RAG快速入门 - 5分钟上手指南

这份指南将帮助您在5分钟内完成RAG系统的设置并开始使用。

## 🚀 第一次使用（完整流程）

### 1. 确认依赖已安装

```bash
# 安装所有依赖（包括RAG相关）
uv sync
```

应该看到这些关键包被安装：
- chromadb (向量数据库)
- sentence-transformers (本地embedding)
- langchain (RAG框架)

### 2. 准备您的投资知识文档

在任何位置准备您的投资知识文档，支持格式：
- ✅ PDF (.pdf)
- ✅ Word文档 (.docx)
- ✅ Markdown (.md)
- ✅ 纯文本 (.txt)

**示例文档内容**：
```
投资原则.md
├─ 价值投资理念
├─ 选股标准
├─ 风险控制原则
└─ 估值方法

技术分析.pdf
├─ 趋势判断
├─ 关键指标
└─ 买卖时机
```

### 3. 上传文档到系统

```bash
# 上传文档（建议分类）
.venv/bin/python -m src.cli.main docs-add ~/Documents/投资原则.md --category principles
.venv/bin/python -m src.cli.main docs-add ~/Documents/技术分析.pdf --category technical
.venv/bin/python -m src.cli.main docs-add ~/Documents/行业研究.docx --category sectors

# 查看已上传的文档
.venv/bin/python -m src.cli.main docs-list
```

**输出示例**：
```
Knowledge Documents (3 total)
┌──────────┬──────────────┬──────────┬────────┬───────┬────────┐
│ ID       │ Filename     │ Category │ Active │ Words │ Size   │
├──────────┼──────────────┼──────────┼────────┼───────┼────────┤
│ a1b2c3.. │ 投资原则.md   │ princip. │ ✓      │ 2,345 │ 12KB   │
│ d4e5f6.. │ 技术分析.pdf  │ technic. │ ✓      │ 4,567 │ 156KB  │
│ g7h8i9.. │ 行业研究.docx │ sectors  │ ✓      │ 3,210 │ 89KB   │
└──────────┴──────────────┴──────────┴────────┴───────┴────────┘
```

### 4. 构建RAG向量索引

```bash
# 使用免费的HuggingFace embedding（推荐）
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface --force
```

**首次运行会**：
1. 下载embedding模型（~500MB，仅一次）
2. 将文档分块（chunk）
3. 为每个chunk生成向量
4. 存储到本地向量数据库

**预计耗时**：
- 首次：3-5分钟（下载模型）
- 后续：10-30秒（取决于文档数量）

**输出示例**：
```
🔄 Rebuilding vector store...

   Cleared 0 existing chunks
   Found 3 active documents
   [1/3] Processing 投资原则.md... 23 chunks
   [2/3] Processing 技术分析.pdf... 45 chunks
   [3/3] Processing 行业研究.docx... 31 chunks

✅ Rebuild complete!
   Total: 99 chunks from 3 documents
```

### 5. 验证RAG系统

```bash
# 查看向量库状态
.venv/bin/python -m src.cli.main rag-status

# 测试搜索功能
.venv/bin/python -m src.cli.main rag-search "高成长股票的特征" --top-k 3
```

**状态输出示例**：
```
🔍 RAG Vector Store Status

📊 Statistics:
   Total chunks: 99
   Unique documents: 3
   Embedding type: huggingface

📚 Categories:
┌──────────┬────────┐
│ Category │ Chunks │
├──────────┼────────┤
│ princip. │ 23     │
│ technic. │ 45     │
│ sectors  │ 31     │
└──────────┴────────┘

✅ RAG system is operational
```

### 6. 使用RAG评分股票

```bash
# 配置数据库和API密钥（见主README.md）
cp .env.example .env
# 编辑 .env 文件添加您的配置

# 使用RAG评分（只检索相关知识）
.venv/bin/python -m src.cli.main score AAPL --rag

# 对比：传统方式（注入所有知识）
.venv/bin/python -m src.cli.main score AAPL
```

**RAG的优势**：
```
传统方式：
  10个文档 × 5000字 = 50,000字
  → 全部注入LLM
  → 消耗 10,000+ tokens
  → 成本：$0.10/次

RAG方式：
  10个文档 × 5000字 = 50,000字
  → 向量检索最相关5段
  → 只消耗 2,000 tokens
  → 成本：$0.02/次
  → 节省 80% 💰
```

---

## 🎯 日常使用流程

### 添加新文档后

```bash
# 1. 添加文档
.venv/bin/python -m src.cli.main docs-add new_research.pdf

# 2. 重建索引
.venv/bin/python -m src.cli.main rag-rebuild --force

# 3. 立即使用
.venv/bin/python -m src.cli.main score TSLA --rag
```

### 管理文档

```bash
# 查看所有文档
.venv/bin/python -m src.cli.main docs-list

# 停用某个文档（不会从向量库删除，需要重建）
.venv/bin/python -m src.cli.main docs-deactivate <doc_id>

# 删除文档（会从向量库自动删除）
.venv/bin/python -m src.cli.main docs-delete <doc_id>

# 重新激活
.venv/bin/python -m src.cli.main docs-activate <doc_id>
```

---

## 💡 常见场景

### 场景1：我有很多文档（>5个）

```bash
# 强烈建议使用RAG
.venv/bin/python -m src.cli.main score AAPL --rag
```

**原因**：避免超出LLM token限制，大幅降低成本

### 场景2：文档较少（<3个）

```bash
# 两种方式都可以
.venv/bin/python -m src.cli.main score AAPL      # 传统方式
.venv/bin/python -m src.cli.main score AAPL --rag  # RAG方式
```

**建议**：仍然用RAG，养成习惯

### 场景3：完全免费方案

```bash
# 1. 安装Ollama
brew install ollama  # macOS
# 或访问 https://ollama.ai

# 2. 下载本地模型
ollama pull llama3

# 3. 使用本地模型 + 本地RAG
.venv/bin/python -m src.cli.main score AAPL --rag --models ollama
```

**成本**：$0 永久免费！

### 场景4：追求最佳效果

```bash
# 使用GPT-4 + OpenAI embedding
.venv/bin/python -m src.cli.main rag-rebuild --embedding openai --force
.venv/bin/python -m src.cli.main score AAPL --rag --models gpt

# 需要在 .env 中配置 OPENAI_API_KEY
```

**效果**：检索准确度最高，但有成本

---

## 🔧 故障排查

### 问题1：rag-rebuild很慢

**原因**：首次下载embedding模型（~500MB）

**解决**：耐心等待，只需下载一次

**位置**：模型缓存在 `~/.cache/huggingface/`

### 问题2：No relevant knowledge chunks found

**原因1**：向量库是空的

```bash
# 检查状态
.venv/bin/python -m src.cli.main rag-status

# 重建索引
.venv/bin/python -m src.cli.main rag-rebuild --force
```

**原因2**：查询和文档不相关

```bash
# 测试搜索
.venv/bin/python -m src.cli.main rag-search "您文档中的关键词"
```

### 问题3：想切换embedding类型

```bash
# 清空重建
rm -rf data/vector_db

# 使用OpenAI embedding
.venv/bin/python -m src.cli.main rag-rebuild --embedding openai --force

# 或使用HuggingFace（默认）
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface --force
```

### 问题4：ModuleNotFoundError

```bash
# 重新安装依赖
uv sync

# 确认安装成功
.venv/bin/python -c "import chromadb; import sentence_transformers; print('OK')"
```

---

## 📊 Embedding类型对比

| 特性 | HuggingFace（默认） | OpenAI |
|------|-------------------|---------|
| 成本 | ✅ 完全免费 | ❌ $0.0001/1K tokens |
| 隐私 | ✅ 100%本地 | ❌ 数据上传云端 |
| 准确度 | ⭐⭐⭐⭐ 良好 | ⭐⭐⭐⭐⭐ 最佳 |
| 速度 | ⚡ 较慢（2-5秒/文档） | ⚡⚡⚡ 快速 |
| 首次设置 | 📥 需下载模型（500MB） | ⚙️ 只需API密钥 |
| 中文支持 | ✅ 优秀 | ✅ 优秀 |

**推荐选择**：
- 🎓 **学习/个人项目**：HuggingFace
- 💼 **商业项目**：OpenAI
- 🔒 **隐私敏感**：HuggingFace
- 💰 **预算有限**：HuggingFace

---

## 🎓 进阶技巧

### 技巧1：按类别检索

```bash
# 只搜索技术分析相关知识
.venv/bin/python -m src.cli.main rag-search "MACD指标" --category technical
```

### 技巧2：调整检索数量

```bash
# 检索更多相关内容（默认5个）
.venv/bin/python -m src.cli.main rag-search "价值投资" --top-k 10
```

### 技巧3：查看文档详情

```bash
# 列出所有文档
.venv/bin/python -m src.cli.main docs-list

# 查看特定文档内容预览
.venv/bin/python -m src.cli.main docs-show <doc_id>
```

### 技巧4：批量评分

```bash
# 使用RAG评分多只股票
for ticker in AAPL TSLA NVDA MSFT; do
    .venv/bin/python -m src.cli.main score $ticker --rag --output json >> results.json
done
```

---

## ✅ 总结检查清单

完成设置后，确认以下项目：

- [ ] 依赖安装成功（`uv sync`）
- [ ] 至少上传1个知识文档（`docs-add`）
- [ ] RAG索引构建完成（`rag-rebuild`）
- [ ] 向量库状态正常（`rag-status` 显示>0 chunks）
- [ ] 搜索功能正常（`rag-search` 返回相关结果）
- [ ] 配置文件准备好（`.env`, `db_config.yaml`, `llm_config.yaml`）
- [ ] 成功评分一只股票（`score AAPL --rag`）

全部完成？🎉 **恭喜！您已掌握RAG系统的使用！**

---

## 📚 下一步

- 📖 查看完整文档：`README.md`
- 🔍 深入了解RAG：`RAG_GUIDE.md`
- 🏗️ 查看实现细节：`RAG_IMPLEMENTATION.md`
- 💬 遇到问题？查看上方故障排查部分

**祝您评分愉快！** 📈
