#!/bin/bash
# 回测"少妇战法"示例脚本
# 请先运行 check_strategy_data.sql 确认数据存在

echo "========================================"
echo "回测"少妇战法""
echo "========================================"
echo ""
echo "重要提醒："
echo "1. 请先在MySQL中运行 check_strategy_data.sql 检查数据"
echo "2. 确认数据库中有"少妇战法"在2024-09-01的数据"
echo "3. 确认有后续30天的价格数据（至少到2024-10-01）"
echo "========================================"
echo ""

STRATEGY_NAME="少妇战法"
DATE="2024-09-01"
DAYS=30
LIMIT=20
OUTPUT_FILE="backtest_shaofuzhanfa_20240901.json"

echo "配置信息:"
echo "  战法: ${STRATEGY_NAME}"
echo "  评分日期: ${DATE}"
echo "  持仓天数: ${DAYS} 天"
echo "  最多股票: ${LIMIT} 只"
echo "  输出文件: ${OUTPUT_FILE}"
echo ""

read -p "确认已检查数据并继续? (y/n): " CONFIRM
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo "已取消。请先运行 check_strategy_data.sql 检查数据。"
    exit 0
fi

echo ""
echo "开始回测..."
echo ""

# 执行回测
python -m src.cli.main backtest "${STRATEGY_NAME}" ${DATE} --days ${DAYS} --limit ${LIMIT} --output "${OUTPUT_FILE}"

if [ $? -ne 0 ]; then
    echo ""
    echo "========================================"
    echo "[错误] 回测失败！"
    echo "========================================"
    echo ""
    echo "可能的原因："
    echo "1. 数据库中没有"少妇战法"在2024-09-01的数据"
    echo "2. 数据库连接失败"
    echo "3. API密钥未配置"
    echo "4. 缺少后续30天的价格数据"
    echo ""
    echo "建议："
    echo "1. 在MySQL中运行 check_strategy_data.sql 检查数据"
    echo "2. 查看上面的错误信息"
    echo "3. 检查 .env 文件配置"
    echo ""
    exit 1
fi

echo ""
echo "========================================"
echo "回测完成！"
echo "========================================"
echo ""
echo "结果已保存到: ${OUTPUT_FILE}"
echo ""
echo "分析建议："
echo "1. 查看上面的性能指标"
echo "2. 检查评分-收益相关性"
echo "3. 分析高分股票的表现"
echo "4. 查看JSON文件获取详细数据"
echo ""
