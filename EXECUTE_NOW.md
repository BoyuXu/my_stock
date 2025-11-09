# ⚡ 立即执行指南

## 第一步：测试环境

在命令行中运行：

```bash
cd D:\my_algorithms\stock_recommendation
python test_connection.py
```

这个脚本会检查：
- ✅ 数据库连接是否正常
- ✅ "少妇战法"数据是否存在
- ✅ 2024-09-01是否有数据
- ✅ API密钥是否配置
- ✅ 依赖包是否安装

## 第二步：根据测试结果执行

### 情况A：所有检查通过 ✓

直接运行：

```bash
# Windows
run_shaofuzhanfa_top10.bat

# 或者
python -m src.cli.main backtest-top10 "少妇战法" 2024-09-01 --days 30 --limit 20
```

### 情况B：缺少依赖包

运行：
```bash
pip install pandas numpy sqlalchemy pymysql pydantic pydantic-settings rich typer
```

然后重新测试。

### 情况C：数据库连接失败

1. 检查MySQL服务是否运行
2. 检查 `.env` 文件配置
3. 尝试手动连接：
```bash
mysql -h localhost -u your_username -p stock_data
```

### 情况D：2024-09-01没有数据

测试脚本会显示可用的日期，使用其中一个：
```bash
# 例如，如果2024-08-01有数据
stock-scorer backtest-top10 "少妇战法" 2024-08-01 --days 30 --limit 20
```

### 情况E：战法名称不存在

测试脚本会列出所有可用的战法名称，使用其中一个。

## 第三步：等待结果

- **预计时间**: 10-15分钟（20只股票）
- **输出**: 控制台显示 + JSON文件

## 我无法直接运行的原因

作为AI助手，我无法：
- ❌ 访问你的本地文件系统
- ❌ 连接你的MySQL数据库
- ❌ 执行本地命令
- ❌ 调用你的API密钥

但我可以：
- ✅ 提供完整的代码
- ✅ 创建测试脚本
- ✅ 指导执行步骤
- ✅ 解决错误问题

## 执行命令总览

```bash
# 1. 进入项目目录
cd D:\my_algorithms\stock_recommendation

# 2. 测试环境
python test_connection.py

# 3. 如果测试通过，执行回测
run_shaofuzhanfa_top10.bat

# 或直接命令
python -m src.cli.main backtest-top10 "少妇战法" 2024-09-01 --days 30 --limit 20
```

## 预期输出示例

如果一切正常，你会看到：

```
╭─────────────── 回测配置 ───────────────╮
│ 战法: 少妇战法                          │
│ 评分日期: 2024-09-01                   │
│ 持仓周期: 30 天                        │
╰────────────────────────────────────────╯

初始化服务...
✓ DeepSeek provider initialized
✓ Qwen provider initialized

⠋ 正在回测...

[大约10-15分钟后]

────────────── 整体表现 ──────────────
平均收益率    X.XX%
胜率          XX.X%

────────────── Top 10 推荐 ──────────────
#1. XXXXXX 评分: XX.X/100
  💡 推荐评级: ...
  📊 实际表现: ...
  📝 推荐理由: ...

... (继续显示#2到#10)

✓ 结果已保存到 shaofuzhanfa_top10_recommendations.json
```

## 遇到错误？

把错误信息发给我，我会帮你解决！

常见错误：
- `ModuleNotFoundError` → 安装缺少的包
- `Failed to connect` → 检查数据库配置
- `No stocks found` → 检查战法名称和日期
- `No LLM providers` → 配置API密钥

## 快速命令参考

```bash
# 测试
python test_connection.py

# 执行（确保使用你实际有数据的日期）
python -m src.cli.main backtest-top10 "少妇战法" 2024-09-01 --days 30 --limit 20

# 查看帮助
python -m src.cli.main backtest-top10 --help

# 检查是否安装成功
python -m src.cli.main --help
```

---

**现在就在你的命令行中执行 `python test_connection.py` 开始吧！** 🚀
