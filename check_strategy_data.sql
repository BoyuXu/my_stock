-- 检查"少妇战法"的数据可用性
-- 在MySQL中运行此脚本

-- 1. 检查战法是否存在
SELECT '=== 检查战法是否存在 ===' as info;
SELECT COUNT(*) as total_records,
       MIN(date) as earliest_date,
       MAX(date) as latest_date
FROM stock_selection_results
WHERE strategy_name = '少妇战法';

-- 2. 检查2024-09-01是否有数据
SELECT '=== 检查2024-09-01的数据 ===' as info;
SELECT COUNT(*) as stock_count,
       MIN(rank_in_strategy) as min_rank,
       MAX(rank_in_strategy) as max_rank
FROM stock_selection_results
WHERE strategy_name = '少妇战法'
  AND date = '2024-09-01';

-- 3. 列出2024-09-01选出的股票（前20只）
SELECT '=== 2024-09-01选出的股票（前20只）===' as info;
SELECT ticker,
       selection_score,
       rank_in_strategy
FROM stock_selection_results
WHERE strategy_name = '少妇战法'
  AND date = '2024-09-01'
ORDER BY rank_in_strategy
LIMIT 20;

-- 4. 检查是否有后续30天的价格数据
SELECT '=== 检查是否有后续30天数据 ===' as info;
SELECT ticker,
       COUNT(*) as days_with_data,
       MIN(date) as first_date,
       MAX(date) as last_date
FROM stock_basic_d
WHERE ticker IN (
    SELECT ticker
    FROM stock_selection_results
    WHERE strategy_name = '少妇战法'
      AND date = '2024-09-01'
    LIMIT 5  -- 只检查前5只作为样本
)
  AND date BETWEEN '2024-09-01' AND '2024-10-01'
GROUP BY ticker;

-- 5. 查看"少妇战法"的所有可用日期
SELECT '=== 少妇战法的所有可用日期（最近10个）===' as info;
SELECT date,
       COUNT(*) as stock_count
FROM stock_selection_results
WHERE strategy_name = '少妇战法'
GROUP BY date
ORDER BY date DESC
LIMIT 10;
