# RAG 使用指南

## 什么是 RAG？

**RAG (Retrieval-Augmented Generation)** = 检索增强生成

简单来说：
- 传统方式：把所有知识文档都塞给 LLM（成本高、有限制）
- RAG 方式：只检索最相关的内容给 LLM（省钱、无限制）

## 快速开始

### 1. 安装依赖（首次使用）

```bash
# 安装 RAG 相关包
uv sync

# 或者手动安装
pip install langchain langchain-community langchain-openai chromadb sentence-transformers
```

### 2. 添加知识文档（会自动向量化）

```bash
# 方式1: 不启用 RAG（默认）
.venv/bin/python -m src.cli.main docs-add my_knowledge.pdf

# 方式2: 启用 RAG（推荐）
# 需要先配置 RAG，然后重建索引（见下文）
```

### 3. 初始化/重建 RAG 索引

```bash
# 使用免费的 HuggingFace 模型（推荐，无需 API 密钥）
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface

# 或使用 OpenAI embedding（更好但收费，需要 API 密钥）
.venv/bin/python -m src.cli.main rag-rebuild --embedding openai
```

### 4. 查看 RAG 状态

```bash
.venv/bin/python -m src.cli.main rag-status
```

输出示例：
```
🔍 RAG Vector Store Status

📊 Statistics:
   Total chunks: 156
   Unique documents: 8
   Embedding type: huggingface

📚 Categories:
┌──────────────┬────────┐
│ Category     │ Chunks │
├──────────────┼────────┤
│ fundamental  │ 89     │
│ technical    │ 45     │
│ general      │ 22     │
└──────────────┴────────┘

✅ RAG system is operational
```

### 5. 测试检索（可选）

```bash
# 搜索相关知识
.venv/bin/python -m src.cli.main rag-search "如何评估成长型股票" --top-k 3

# 按类别过滤
.venv/bin/python -m src.cli.main rag-search "技术指标" --category technical
```

### 6. 使用 RAG 评分股票

```bash
# 使用 RAG（只检索相关内容）
.venv/bin/python -m src.cli.main score AAPL --rag

# 对比不使用 RAG（传统方式）
.venv/bin/python -m src.cli.main score AAPL

# 使用 RAG + 本地模型（完全免费！）
.venv/bin/python -m src.cli.main score AAPL --rag --models ollama
```

---

## 详细说明

### Embedding 类型选择

#### HuggingFace（推荐） ✅
```bash
--embedding huggingface
```

**优点：**
- ✅ 完全免费
- ✅ 本地运行，无需 API
- ✅ 支持中英文
- ✅ 隐私保护

**缺点：**
- ❌ 首次使用会下载模型（~500MB）
- ❌ 速度较慢（每个文档 2-5 秒）
- ❌ 准确度略低于 OpenAI

**使用场景：** 预算有限、重视隐私、文档较少（<50个）

#### OpenAI（更好但收费）
```bash
--embedding openai
```

**优点：**
- ✅ 检索准确度最高
- ✅ 速度快
- ✅ 无需下载模型

**缺点：**
- ❌ 需要 API 密钥
- ❌ 有成本（约 $0.0001/1K tokens）
- ❌ 数据上传到云端

**成本估算：**
```
10 个文档（各 5000 字）= 50,000 字
向量化成本：$0.0001 × 50 = $0.005（仅需一次）
后续查询：免费（只用 GPT API）
```

**使用场景：** 追求最佳效果、文档很多（>100个）、已有 OpenAI 订阅

---

## 完整工作流程

### 场景1: 新用户第一次使用

```bash
# 1. 安装依赖
uv sync

# 2. 添加知识文档
.venv/bin/python -m src.cli.main docs-add 投资理念.pdf --category fundamental
.venv/bin/python -m src.cli.main docs-add 技术分析.docx --category technical
.venv/bin/python -m src.cli.main docs-add 行业研究.txt --category sectors

# 3. 查看文档
.venv/bin/python -m src.cli.main docs-list

# 4. 构建 RAG 索引（使用免费的 HuggingFace）
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface

# 5. 测试检索
.venv/bin/python -m src.cli.main rag-search "高成长股票的特征"

# 6. 评分股票（使用 RAG）
.venv/bin/python -m src.cli.main score TSLA --rag
```

### 场景2: 添加新文档后

```bash
# 1. 添加新文档
.venv/bin/python -m src.cli.main docs-add new_research.pdf

# 2. 重建索引（包含新文档）
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface --force

# 3. 开始使用
.venv/bin/python -m src.cli.main score NVDA --rag
```

### 场景3: 对比 RAG vs 传统方式

```bash
# 不使用 RAG（所有文档都注入）
.venv/bin/python -m src.cli.main score AAPL

# 使用 RAG（只检索相关部分）
.venv/bin/python -m src.cli.main score AAPL --rag
```

---

## 常见问题

### Q1: RAG 和传统方式有什么区别？

**传统方式：**
```
你的 10 个文档（50,000 字）
  → 全部塞给 LLM
  → 10,000+ tokens
  → $0.10 每次评分
  → 可能超出 token 限制
```

**RAG 方式：**
```
你的 10 个文档（50,000 字）
  → 向量化存储（仅一次）
  → 评分时检索最相关的 5 段
  → 只用 2,000 tokens
  → $0.02 每次评分
  → 节省 80% 成本！
```

### Q2: 什么时候应该使用 RAG？

✅ **建议使用 RAG：**
- 知识文档 > 5 个
- 总字数 > 30,000 字
- 每天评分 > 10 次
- 追求成本优化

❌ **可以不用 RAG：**
- 文档 < 3 个
- 总字数 < 10,000 字
- 偶尔使用
- 首次尝试系统

### Q3: 如何验证 RAG 是否工作？

```bash
# 1. 查看状态
.venv/bin/python -m src.cli.main rag-status

# 2. 测试搜索
.venv/bin/python -m src.cli.main rag-search "你的投资原则关键词"

# 3. 评分时查看日志
.venv/bin/python -m src.cli.main score AAPL --rag --log-level DEBUG
# 查找 "RAG: Retrieved X relevant chunks" 的日志
```

### Q4: 能否同时使用本地模型 + RAG？

可以！这是最省钱的方案：

```bash
# 完全免费的组合
.venv/bin/python -m src.cli.main score AAPL --rag --models ollama --embedding huggingface

成本：$0
隐私：100% 本地
速度：较慢但可接受
```

### Q5: 向量数据库存在哪里？

```
data/vector_db/
├── chroma.sqlite3      # 向量数据库
└── ...                # 其他索引文件
```

删除这个目录可以清空所有向量数据，然后重新运行 `rag-rebuild`。

### Q6: 更新文档后需要重建索引吗？

**不需要！** 删除文档时会自动从向量库删除。

但是如果你：
- 修改了文档内容
- 想切换 embedding 类型
- 向量库损坏

则需要重建：
```bash
.venv/bin/python -m src.cli.main rag-rebuild --force
```

---

## 高级用法

### 自定义检索参数

编辑 `src/scoring/prompt_builder.py`：

```python
# 调整检索数量
relevant_chunks = self.vector_store.search_relevant(
    query=query,
    k=10,  # 增加到 10 个片段
    score_threshold=0.3  # 降低阈值，获取更多结果
)
```

### 使用不同的 Embedding 模型

编辑 `src/data_access/vector_store.py`：

```python
# 换成其他多语言模型
self.embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    # 或其他模型：https://huggingface.co/models?library=sentence-transformers
)
```

---

## 性能优化建议

### 1. 文档组织
- 按主题分类（fundamental, technical, sectors等）
- 每个文档聚焦单一主题
- 避免重复内容

### 2. 检索优化
- 使用更具体的查询
- 提高 `k` 值如果结果不够
- 降低 `score_threshold` 如果检索不到内容

### 3. 成本优化
```
最省钱：Ollama + HuggingFace = $0
平衡：  GPT-4 + HuggingFace = 低成本
最好：  GPT-4 + OpenAI Embedding = 中等成本
```

---

## 故障排除

### 错误: "Failed to initialize RAG"

**原因1:** 依赖未安装
```bash
uv sync
```

**原因2:** HuggingFace 模型下载失败
```bash
# 手动下载
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"
```

### 错误: "No relevant knowledge chunks found"

**原因1:** 向量库为空
```bash
.venv/bin/python -m src.cli.main rag-status
.venv/bin/python -m src.cli.main rag-rebuild
```

**原因2:** 查询和文档相关性太低
```bash
# 测试搜索
.venv/bin/python -m src.cli.main rag-search "你的文档中的关键词"
```

### RAG 检索结果不相关

**解决方案：**
1. 降低 `score_threshold`（在代码中）
2. 增加 `k` 值（检索更多片段）
3. 改进文档质量（更清晰的结构）
4. 使用 OpenAI embedding（更准确）

---

## 总结

RAG 让你可以：
- ✅ 拥有无限大的知识库
- ✅ 大幅降低 API 成本
- ✅ 提高检索准确度
- ✅ 灵活切换 embedding 模型

**推荐配置：**
- **新手**：传统方式（简单）
- **有经验**：HuggingFace Embedding + GPT-4（平衡）
- **极客**：HuggingFace Embedding + Ollama（完全免费）

开始使用：
```bash
uv sync
.venv/bin/python -m src.cli.main docs-add your_knowledge.pdf
.venv/bin/python -m src.cli.main rag-rebuild --embedding huggingface
.venv/bin/python -m src.cli.main score AAPL --rag
```

祝评分愉快！📈
