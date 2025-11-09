#!/bin/bash
# Stock Recommendation Backtest Example
# 回测2024年9月1日的选股策略

echo "========================================"
echo "Stock Recommendation Backtest"
echo "========================================"
echo ""
echo "This script will:"
echo "1. Score stocks using data ONLY up to 2024-09-01"
echo "2. Track their performance for 30 days after"
echo "3. Generate comprehensive analysis report"
echo ""
echo "Note: Replace strategy name with your actual strategy"
echo "========================================"
echo ""

# 请根据实际情况修改以下参数
# STRATEGY_NAME: 你的战法名称，例如 "均线多头", "MACD金叉", "突破前高" 等
# DATE: 回测日期 (YYYY-MM-DD格式)
# DAYS: 持仓天数
# LIMIT: 最多分析股票数量

STRATEGY_NAME="均线多头"
DATE="2024-09-01"
DAYS=30
LIMIT=20
OUTPUT_FILE="backtest_results_${DATE}.json"

echo "Configuration:"
echo "  Strategy: ${STRATEGY_NAME}"
echo "  Date: ${DATE}"
echo "  Holding Period: ${DAYS} days"
echo "  Max Stocks: ${LIMIT}"
echo "  Output File: ${OUTPUT_FILE}"
echo ""

# 确认执行
read -p "Continue? (y/n): " CONFIRM
if [[ ! "$CONFIRM" =~ ^[Yy]$ ]]; then
    echo "Cancelled."
    exit 0
fi

echo ""
echo "Starting backtest..."
echo ""

# 执行回测
python -m src.cli.main backtest "${STRATEGY_NAME}" ${DATE} --days ${DAYS} --limit ${LIMIT} --output "${OUTPUT_FILE}"

# 检查结果
if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] Backtest failed!"
    echo ""
    echo "Possible reasons:"
    echo "1. Database connection failed - check .env configuration"
    echo "2. No data for the specified date/strategy"
    echo "3. API keys not configured"
    echo "4. Missing dependencies"
    echo ""
    echo "Please check the error message above."
    exit 1
fi

echo ""
echo "========================================"
echo "Backtest completed successfully!"
echo "========================================"
echo ""
echo "Results saved to: ${OUTPUT_FILE}"
echo ""
echo "Next steps:"
echo "1. Review the analysis report above"
echo "2. Check the JSON file for detailed results"
echo "3. Adjust model parameters if needed"
echo "4. Run backtest for other dates/strategies"
echo ""
