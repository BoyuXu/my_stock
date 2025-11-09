#!/bin/bash
# 回测"少妇战法"并生成Top 10推荐
# 此脚本将执行完整的回测分析并输出详细的推荐理由

echo "========================================"
echo "少妇战法 - Top 10 智能推荐分析"
echo "========================================"
echo ""
echo "本次分析将："
echo "1. 对"少妇战法"选出的股票进行多模型AI评分"
echo "2. 追踪这些股票后30天的实际表现"
echo "3. 生成Top 10推荐股票及详细理由"
echo "4. 验证模型预测的准确性"
echo "========================================"
echo ""

STRATEGY_NAME="少妇战法"
DATE="2024-09-01"
DAYS=30
LIMIT=20
OUTPUT_FILE="shaofuzhanfa_top10_recommendations.json"

echo "配置信息:"
echo "  战法名称: ${STRATEGY_NAME}"
echo "  评分日期: ${DATE} (使用此日期及之前的数据)"
echo "  追踪周期: ${DAYS} 天 (验证后续表现)"
echo "  分析数量: 最多 ${LIMIT} 只股票"
echo "  结果文件: ${OUTPUT_FILE}"
echo ""

echo "重要说明:"
echo "• 评分时严格使用${DATE}及之前的数据(防止未来穿越)"
echo "• 收益率基于${DATE}之后30天的真实股价计算"
echo "• 多个AI模型(OpenAI/DeepSeek/Qwen)协同分析"
echo "• 结合技术指标和基本面进行综合评分"
echo ""

read -p "确认开始分析? (y/n): " CONFIRM
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo "已取消。"
    exit 0
fi

echo ""
echo "========================================"
echo "开始分析..."
echo "========================================"
echo ""

# 执行Top 10回测推荐
python -m src.cli.main backtest-top10 "${STRATEGY_NAME}" ${DATE} --days ${DAYS} --limit ${LIMIT} --output "${OUTPUT_FILE}"

if [ $? -ne 0 ]; then
    echo ""
    echo "========================================"
    echo "[错误] 分析失败！"
    echo "========================================"
    echo ""
    echo "可能的原因："
    echo "1. 数据库中没有\"${STRATEGY_NAME}\"在${DATE}的数据"
    echo "   解决: 运行 check_strategy_data.sql 检查数据"
    echo ""
    echo "2. 数据库连接失败"
    echo "   解决: 检查.env中的数据库配置"
    echo ""
    echo "3. API密钥未配置"
    echo "   解决: 在.env中配置至少一个LLM API密钥"
    echo ""
    echo "4. 缺少依赖包"
    echo "   解决: pip install pandas numpy"
    echo ""
    exit 1
fi

echo ""
echo "========================================"
echo "✓ 分析完成！"
echo "========================================"
echo ""
echo "结果已保存到: ${OUTPUT_FILE}"
echo ""
echo "请查看上方的Top 10推荐列表，包含："
echo "• 每只股票的综合评分"
echo "• AI模型的一致性分析"
echo "• 详细的推荐理由"
echo "• 后续30天的实际表现验证"
echo ""
echo "下一步建议："
echo "1. 仔细阅读每只股票的推荐理由"
echo "2. 关注模型一致性高的股票"
echo "3. 参考实际收益率验证模型准确性"
echo "4. 结合自身风险偏好做出决策"
echo ""
echo "⚠ 重要提示："
echo "• 本分析仅供参考，不构成投资建议"
echo "• 历史表现不代表未来收益"
echo "• 投资有风险，决策需谨慎"
echo "========================================"
echo ""
