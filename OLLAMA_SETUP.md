# 🦙 Ollama 安装和配置指南

## 什么是 Ollama？

Ollama 是一个开源工具，可以在本地运行大型语言模型（LLM）。

**优势**:
- ✅ 完全免费，无API费用
- ✅ 数据隐私，不上传到外部服务
- ✅ 快速响应，无网络延迟
- ✅ 支持多种模型（Llama, Qwen, DeepSeek等）

---

## 🚀 安装步骤

### Windows

1. **下载安装包**
   - 访问: https://ollama.com/download
   - 下载 `OllamaSetup.exe`
   - 运行安装程序

2. **验证安装**
   ```cmd
   ollama --version
   ```

### macOS

1. **使用 Homebrew 安装**
   ```bash
   brew install ollama
   ```

   或者直接下载安装包:
   - 访问: https://ollama.com/download
   - 下载 `.dmg` 文件
   - 拖拽到 Applications

2. **验证安装**
   ```bash
   ollama --version
   ```

### Linux

```bash
# 一键安装
curl -fsSL https://ollama.com/install.sh | sh

# 验证安装
ollama --version
```

---

## 📦 下载模型

### 推荐模型（中文分析）

#### Qwen 2.5（推荐 ⭐）
```bash
# 标准版本（~15GB）
ollama pull qwen2.5

# 或者指定参数规模
ollama pull qwen2.5:7b     # 7B参数（较快）
ollama pull qwen2.5:14b    # 14B参数（平衡）
ollama pull qwen2.5:32b    # 32B参数（更强）
```

**特点**:
- 阿里巴巴出品
- 中文能力优秀
- 适合金融分析

#### Llama 3.1
```bash
ollama pull llama3.1       # 默认8B
ollama pull llama3.1:70b   # 70B版本（需强大GPU）
```

**特点**:
- Meta出品
- 通用能力强
- 英文优秀

#### DeepSeek R1
```bash
ollama pull deepseek-r1    # 最新推理模型
```

**特点**:
- 强大的推理能力
- 适合复杂分析
- 模型较大

### 查看已安装模型
```bash
ollama list
```

输出示例:
```
NAME              ID           SIZE      MODIFIED
qwen2.5:latest    a123b456     14 GB     2 days ago
llama3.1:latest   c789d012     8 GB      5 days ago
```

---

## 🔧 启动服务

### 启动 Ollama 服务器

**Windows（自动启动）**:
安装后会自动在后台运行，无需手动启动。

**macOS/Linux**:
```bash
# 前台运行
ollama serve

# 或者后台运行
nohup ollama serve > ollama.log 2>&1 &
```

### 验证服务
```bash
# 测试API
curl http://localhost:11434/api/tags

# 应该返回已安装模型列表（JSON格式）
```

---

## 🧪 测试模型

### 命令行测试
```bash
# 启动交互式对话
ollama run qwen2.5

# 示例对话
>>> 分析茅台股票的投资价值
```

退出: 输入 `/bye` 或按 `Ctrl+D`

### API测试
```bash
# 使用curl测试
curl http://localhost:11434/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen2.5",
    "messages": [
      {"role": "user", "content": "你好"}
    ]
  }'
```

---

## ⚙️ 配置项目

### 1. 更新配置文件

编辑 `data/config/llm_config.yaml`:

```yaml
local_model:
  provider: ollama
  base_url: http://localhost:11434/v1
  model: qwen2.5:latest  # 使用你下载的模型
  temperature: 0.7
  max_tokens: 2000
  timeout_seconds: 60
  enabled: true
```

### 2. 测试连接

```bash
# 运行测试脚本
python test_connection.py
```

应该看到:
```
✓ 本地模型已就绪
```

---

## 🎯 使用混合模式

### 运行示例
```bash
# Windows
run_hybrid_example.bat

# Linux/Mac
chmod +x run_hybrid_example.sh
./run_hybrid_example.sh

# 或直接命令
stock-scorer hybrid-backtest "少妇战法" 2024-09-01 --days 30 --limit 20
```

---

## 🔍 故障排除

### 问题1: 命令未找到
```
'ollama' is not recognized as an internal or external command
```

**解决**:
- Windows: 重新启动命令行窗口
- macOS/Linux: 运行 `source ~/.bashrc` 或重启终端

### 问题2: 连接被拒绝
```
Connection refused at http://localhost:11434
```

**解决**:
```bash
# 启动服务
ollama serve

# 检查进程
# Windows
tasklist | findstr ollama

# macOS/Linux
ps aux | grep ollama
```

### 问题3: 模型下载慢
**解决**:
```bash
# 使用国内镜像（如有）
export OLLAMA_HOST=http://mirror.example.com

# 或者分多次下载
ollama pull qwen2.5:7b  # 先下载小模型测试
```

### 问题4: 内存不足
```
Error: out of memory
```

**解决**:
```bash
# 使用更小的模型
ollama pull qwen2.5:7b  # 代替 qwen2.5:14b

# 或者减少并发
# 在配置中设置
max_workers: 1
```

### 问题5: GPU驱动问题
```
Warning: GPU not detected, using CPU
```

**解决**:
- **有NVIDIA GPU**: 安装 [CUDA Toolkit](https://developer.nvidia.com/cuda-downloads)
- **AMD GPU**: 目前支持有限
- **无GPU**: 使用CPU模式（较慢但可用）

---

## 📊 性能优化

### 硬件建议

| 模型规模 | 最低RAM | 推荐RAM | GPU | 速度 |
|---------|---------|---------|-----|------|
| 7B      | 8 GB    | 16 GB   | 可选 | 快 |
| 14B     | 16 GB   | 32 GB   | 推荐 | 中 |
| 32B+    | 32 GB   | 64 GB   | 必需 | 慢 |

### 推荐配置
- **预算型**: qwen2.5:7b + 16GB RAM + CPU
- **标准型**: qwen2.5:14b + 32GB RAM + RTX 3060
- **高性能**: llama3.1:70b + 64GB RAM + RTX 4090

### 优化设置
```yaml
local_model:
  timeout_seconds: 120  # 增加超时时间（大模型）
  temperature: 0.5      # 降低温度（更确定性）
```

---

## 🆕 更新模型

```bash
# 查看可更新的模型
ollama list

# 拉取最新版本
ollama pull qwen2.5

# 删除旧版本
ollama rm qwen2.5:old-version
```

---

## 📚 更多资源

- **官方文档**: https://ollama.com/docs
- **模型库**: https://ollama.com/library
- **GitHub**: https://github.com/ollama/ollama
- **Discord社区**: https://discord.gg/ollama

---

## 🎓 常用命令速查

```bash
# 安装和管理
ollama pull <model>          # 下载模型
ollama list                  # 列出已安装模型
ollama rm <model>            # 删除模型
ollama serve                 # 启动服务

# 使用模型
ollama run <model>           # 交互式对话
ollama run <model> "<prompt>" # 单次查询

# 查看信息
ollama show <model>          # 查看模型信息
ollama --version             # 查看Ollama版本
```

---

## ✅ 快速开始检查清单

- [ ] Ollama已安装并运行（`ollama --version`）
- [ ] 已下载至少一个模型（`ollama list`）
- [ ] 服务正在运行（`curl http://localhost:11434/api/tags`）
- [ ] 配置文件已更新（`llm_config.yaml`）
- [ ] 测试连接成功（`python test_connection.py`）

**全部完成？恭喜！你现在可以使用混合模式了！** 🎉

---

## 🚀 下一步

阅读 [HYBRID_MODE_GUIDE.md](HYBRID_MODE_GUIDE.md) 了解如何使用混合模式进行股票分析。

```bash
# 运行你的第一次混合模式分析
stock-scorer hybrid-backtest "少妇战法" 2024-09-01 --days 30 --limit 20
```

**祝你使用愉快！** 🦙✨
