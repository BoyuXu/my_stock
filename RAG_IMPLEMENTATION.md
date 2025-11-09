# RAG 系统实现方案

## 为什么 RAG？

当你的知识文档很多时（>50 个文件），每次都把所有文档注入 prompt 会：
1. 超出 token 限制
2. 浪费成本（很多内容不相关）
3. 响应变慢

RAG 解决方案：**只检索最相关的内容**

---

## 快速实现（4-6 小时）

### 步骤 1: 安装依赖（5 分钟）

```bash
# 添加到 pyproject.toml
uv add langchain
uv add langchain-community
uv add chromadb
uv add sentence-transformers  # 本地 embedding
# 或
uv add langchain-openai  # 云端 embedding（更好但要付费）
```

### 步骤 2: 创建向量数据库（1 小时）

```python
# src/data_access/vector_store.py
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings  # 或 HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from pathlib import Path

class KnowledgeVectorStore:
    def __init__(self, persist_dir="data/vector_db"):
        self.embeddings = OpenAIEmbeddings()  # 或本地模型
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        self.vectorstore = Chroma(
            persist_directory=persist_dir,
            embedding_function=self.embeddings
        )

    def add_document(self, doc_content: str, doc_id: str):
        """添加文档到向量数据库"""
        chunks = self.text_splitter.split_text(doc_content)
        metadatas = [{"doc_id": doc_id, "chunk_id": i}
                     for i in range(len(chunks))]
        self.vectorstore.add_texts(chunks, metadatas=metadatas)

    def search_relevant(self, query: str, k=5):
        """搜索最相关的知识片段"""
        return self.vectorstore.similarity_search(query, k=k)
```

### 步骤 3: 修改 Prompt Builder（2 小时）

```python
# 修改 src/scoring/prompt_builder.py
class PromptBuilder:
    def __init__(self, use_rag=False):
        self.use_rag = use_rag
        if use_rag:
            from src.data_access.vector_store import KnowledgeVectorStore
            self.vector_store = KnowledgeVectorStore()

    def build_scoring_prompt(self, ticker, knowledge_docs, stock_data, ...):
        if self.use_rag:
            # 使用 RAG：只检索相关内容
            query = f"评估 {ticker} 股票的投资价值"
            relevant_chunks = self.vector_store.search_relevant(query, k=5)
            knowledge_text = "\n".join([chunk.page_content for chunk in relevant_chunks])
        else:
            # 原有方式：注入所有文档
            knowledge_text = "\n".join([doc.content for doc in knowledge_docs])

        # 其余代码保持不变
        return self._build_prompt(ticker, knowledge_text, stock_data)
```

### 步骤 4: CLI 支持（30 分钟）

```python
# 添加 RAG 选项
@app.command("score")
def score_command(
    ticker: str,
    use_rag: bool = typer.Option(False, "--rag", help="Use RAG for knowledge retrieval"),
    ...
):
    prompt_builder = PromptBuilder(use_rag=use_rag)
    # ...
```

### 步骤 5: 测试（30 分钟）

```bash
# 不使用 RAG（原有方式）
python -m src.cli.main score AAPL

# 使用 RAG
python -m src.cli.main score AAPL --rag
```

---

## 成本对比

### 不使用 RAG（当前）：
```
知识文档: 10,000 tokens
股票数据: 1,000 tokens
输出: 500 tokens
总计: 11,500 tokens = $0.12
```

### 使用 RAG：
```
相关知识片段: 2,000 tokens  ← 只用最相关的 20%
股票数据: 1,000 tokens
输出: 500 tokens
总计: 3,500 tokens = $0.035

节省: 70% 成本！
```

---

## 何时使用 RAG？

✅ **建议使用 RAG 如果：**
- 知识文档 >10 个文件
- 总字数 >50,000 字
- 每天评分 >50 次
- 追求成本优化

❌ **暂时不需要 RAG 如果：**
- 文档 <5 个
- 总字数 <20,000 字
- 偶尔使用
- 优先考虑实现速度

---

## 实现难度

- **简单版**（LangChain）: 4-6 小时
- **自己实现**（学习用）: 1-2 天
- **生产级**（优化、监控）: 1 周

**我可以现在就帮你实现！**
