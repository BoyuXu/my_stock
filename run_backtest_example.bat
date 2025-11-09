@echo off
REM Stock Recommendation Backtest Example
REM 回测2024年9月1日的选股策略

echo ========================================
echo Stock Recommendation Backtest
echo ========================================
echo.
echo This script will:
echo 1. Score stocks using data ONLY up to 2024-09-01
echo 2. Track their performance for 30 days after
echo 3. Generate comprehensive analysis report
echo.
echo Note: Replace strategy name with your actual strategy
echo ========================================
echo.

REM 请根据实际情况修改以下参数
REM STRATEGY_NAME: 你的战法名称，例如 "均线多头", "MACD金叉", "突破前高" 等
REM DATE: 回测日期 (YYYY-MM-DD格式)
REM DAYS: 持仓天数
REM LIMIT: 最多分析股票数量

set STRATEGY_NAME=均线多头
set DATE=2024-09-01
set DAYS=30
set LIMIT=20
set OUTPUT_FILE=backtest_results_%DATE%.json

echo Configuration:
echo   Strategy: %STRATEGY_NAME%
echo   Date: %DATE%
echo   Holding Period: %DAYS% days
echo   Max Stocks: %LIMIT%
echo   Output File: %OUTPUT_FILE%
echo.

REM 确认执行
set /p CONFIRM="Continue? (Y/N): "
if /i not "%CONFIRM%"=="Y" (
    echo Cancelled.
    exit /b
)

echo.
echo Starting backtest...
echo.

REM 执行回测
python -m src.cli.main backtest "%STRATEGY_NAME%" %DATE% --days %DAYS% --limit %LIMIT% --output "%OUTPUT_FILE%"

REM 检查结果
if errorlevel 1 (
    echo.
    echo [ERROR] Backtest failed!
    echo.
    echo Possible reasons:
    echo 1. Database connection failed - check .env configuration
    echo 2. No data for the specified date/strategy
    echo 3. API keys not configured
    echo 4. Missing dependencies
    echo.
    echo Please check the error message above.
    pause
    exit /b 1
)

echo.
echo ========================================
echo Backtest completed successfully!
echo ========================================
echo.
echo Results saved to: %OUTPUT_FILE%
echo.
echo Next steps:
echo 1. Review the analysis report above
echo 2. Check the JSON file for detailed results
echo 3. Adjust model parameters if needed
echo 4. Run backtest for other dates/strategies
echo.

pause
