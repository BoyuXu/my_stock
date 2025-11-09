"""测试数据库连接和数据可用性"""

import sys
from datetime import date

try:
    from src.models.config import AppConfig
    from src.data_access.stock_data import StockDataService
    from src.data_access.strategy_data import StrategyDataService
    from sqlalchemy import text
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    print("\n请先安装依赖:")
    print("  pip install pandas numpy sqlalchemy pymysql pydantic pydantic-settings")
    sys.exit(1)


def test_connection():
    """测试数据库连接"""
    print("=" * 60)
    print("数据库连接和数据可用性测试")
    print("=" * 60)
    print()

    # 1. 加载配置
    print("📋 步骤1: 加载配置...")
    try:
        app_config = AppConfig()
        db_config = app_config.get_database_config()
        print(f"✓ 配置加载成功")
        print(f"  数据库: {db_config.database}")
        print(f"  主机: {db_config.host}")
        print(f"  端口: {db_config.port}")
        print()
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        print("\n请检查 .env 文件是否存在并配置正确")
        return False

    # 2. 测试数据库连接
    print("📋 步骤2: 测试数据库连接...")
    try:
        stock_service = StockDataService(db_config)
        strategy_service = StrategyDataService(stock_service.engine)
        print("✓ 数据库连接成功")
        print()
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        print("\n可能的原因:")
        print("  1. MySQL服务未启动")
        print("  2. 数据库配置错误 (.env)")
        print("  3. 用户名或密码错误")
        print("  4. 数据库不存在")
        return False

    # 3. 检查"少妇战法"数据
    print("📋 步骤3: 检查'少妇战法'数据...")
    try:
        query = text("""
            SELECT date, COUNT(*) as stock_count
            FROM stock_selection_results
            WHERE strategy_name = :strategy_name
            GROUP BY date
            ORDER BY date DESC
            LIMIT 10
        """)

        with strategy_service.engine.connect() as conn:
            result = conn.execute(query, {"strategy_name": "少妇战法"})
            rows = result.fetchall()

            if not rows:
                print("❌ 未找到'少妇战法'的数据")
                print("\n请检查:")
                print("  1. 战法名称是否正确")
                print("  2. 数据是否已导入数据库")

                # 查看所有可用战法
                print("\n查询所有可用战法...")
                query_all = text("""
                    SELECT DISTINCT strategy_name
                    FROM stock_selection_results
                    LIMIT 20
                """)
                with strategy_service.engine.connect() as conn2:
                    all_strategies = conn2.execute(query_all).fetchall()
                    if all_strategies:
                        print("\n可用的战法名称:")
                        for s in all_strategies:
                            print(f"  - {s[0]}")
                    else:
                        print("❌ stock_selection_results 表中没有任何数据")

                return False

            print(f"✓ 找到'少妇战法'的数据")
            print(f"\n最近的10个日期:")
            print("-" * 40)
            for row in rows:
                print(f"  {row[0]}  股票数: {row[1]}")
            print()

            # 检查2024-09-01
            has_20240901 = any(str(row[0]) == "2024-09-01" for row in rows)
            if has_20240901:
                print("✓ 2024-09-01 有数据，可以进行回测")

                # 显示该日期的股票
                query_stocks = text("""
                    SELECT ticker, selection_score, rank_in_strategy
                    FROM stock_selection_results
                    WHERE strategy_name = :strategy_name
                      AND date = :date
                    ORDER BY rank_in_strategy
                    LIMIT 10
                """)
                with strategy_service.engine.connect() as conn3:
                    stocks = conn3.execute(
                        query_stocks,
                        {"strategy_name": "少妇战法", "date": "2024-09-01"}
                    ).fetchall()
                    print(f"\n2024-09-01 选出的前10只股票:")
                    print("-" * 40)
                    for stock in stocks:
                        print(f"  {stock[0]}  评分: {stock[1]}  排名: {stock[2]}")
            else:
                print("⚠ 2024-09-01 没有数据")
                print(f"\n建议使用以下日期之一:")
                for row in rows[:5]:
                    print(f"  - {row[0]}")
            print()

    except Exception as e:
        print(f"❌ 数据查询失败: {e}")
        print("\n可能的原因:")
        print("  1. stock_selection_results 表不存在")
        print("  2. 表结构不匹配")
        return False

    # 4. 检查API密钥
    print("📋 步骤4: 检查API密钥配置...")
    api_keys_configured = []

    if app_config.openai_api_key:
        api_keys_configured.append("OpenAI")
    if app_config.deepseek_api_key:
        api_keys_configured.append("DeepSeek")
    if app_config.qwen_api_key:
        api_keys_configured.append("Qwen")

    if api_keys_configured:
        print(f"✓ 已配置的API密钥: {', '.join(api_keys_configured)}")
        print()
    else:
        print("❌ 未配置任何LLM API密钥")
        print("\n请在 .env 文件中配置至少一个:")
        print("  OPENAI_API_KEY=your-key")
        print("  DEEPSEEK_API_KEY=your-key")
        print("  QWEN_API_KEY=your-key")
        print()
        return False

    # 5. 检查必要的依赖
    print("📋 步骤5: 检查依赖包...")
    required_packages = {
        'pandas': 'pandas',
        'numpy': 'numpy',
        'sqlalchemy': 'sqlalchemy',
        'pydantic': 'pydantic',
        'rich': 'rich',
        'typer': 'typer',
    }

    missing_packages = []
    for package_name, import_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(package_name)

    if missing_packages:
        print(f"❌ 缺少依赖包: {', '.join(missing_packages)}")
        print(f"\n请运行: pip install {' '.join(missing_packages)}")
        print()
        return False
    else:
        print("✓ 所有必需的依赖包已安装")
        print()

    # 最终总结
    print("=" * 60)
    print("✓ 所有检查通过！")
    print("=" * 60)
    print()
    print("你现在可以运行回测命令:")
    print()
    print("  方法1 (使用脚本):")
    print("    run_shaofuzhanfa_top10.bat")
    print()
    print("  方法2 (直接命令):")
    print('    stock-scorer backtest-top10 "少妇战法" 2024-09-01 --days 30 --limit 20')
    print()

    stock_service.close()
    return True


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
