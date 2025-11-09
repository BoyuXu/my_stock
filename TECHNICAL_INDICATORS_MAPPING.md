# 技术指标映射说明

## Z哥战法指标体系

本系统支持的技术指标基于Z哥交易体系，与标准技术指标有所不同。

### 核心趋势线指标

#### 白线（知行短期趋势线）

**公式**：
```
白线 = EMA(EMA(CLOSE, 10), 10)
```

**说明**：
- 对收盘价先计算10日EMA
- 再对第一次EMA结果计算10日EMA（双重指数平滑）
- 比单一EMA更平滑，减少噪音
- 用于判断短期趋势方向

**交易含义**：
- 价格站上白线：短期趋势向好
- 价格沿白线攀升：健康上涨趋势
- 回踩白线不破：买入机会（"上车"）
- 跌破白线：短期趋势转弱，考虑止损

#### 黄线（知行多空线）

**公式**：
```
黄线 = (MA(CLOSE,14) + MA(CLOSE,28) + MA(CLOSE,57) + MA(CLOSE,114)) / 4
```

其中：
- MA1 = 14日简单移动平均
- MA2 = 28日简单移动平均
- MA3 = 57日简单移动平均
- MA4 = 114日简单移动平均

**说明**：
- 四条不同周期MA的平均值
- 代表中长期主力成本
- 又称"大哥线"

**交易含义**：
- 价格站上黄线：中长期趋势向好，主力在场
- 黄线走平或向上：趋势健康
- 跌破黄线：趋势走坏，观望或离场
- 60日线下的票，等黄线走平再操作（右侧交易）

#### BBI（多空指标）

**公式**：
```
BBI = (MA(CLOSE,3) + MA(CLOSE,6) + MA(CLOSE,12) + MA(CLOSE,24)) / 4
```

**说明**：
- 短周期MA的平均值
- 用于判断短期支撑/阻力
- 止损位参考

**交易含义**：
- 跌破BBI线：重要止损信号
- BBI向上：短期动能强
- BBI_UP = COUNT(BBI > REF(BBI,1), 10) > 5：近10天有5天以上BBI上涨

---

## 战法买卖点指标

### B1 买点（最佳买点）

**选股条件**：
```
KDJ.J < 13
AND 振幅 <= 7
AND 涨幅 <= 3
AND NOT(ETF)
AND 流通市值 > 10亿
```

其中：
- **KDJ.J < 13**：超卖区域
  - RSV = (CLOSE - LLV(LOW,9)) / (HHV(HIGH,9) - LLV(LOW,9)) * 100
  - K = SMA(RSV, 9, 1)
  - D = SMA(K, 3, 1)
  - J = 3*K - 2*D

- **振幅 <= 7%**：(HIGH - LOW) / REF(CLOSE,1) * 100
- **涨幅 <= 3%**：ABS((CLOSE - REF(CLOSE,1)) / REF(CLOSE,1)) * 100

**核心逻辑**：
- 股价回调至超卖区
- 振幅和涨幅都不大（缩量企稳）
- 符合"少妇战法"图形完美的标准

### B2 买点（次级买点）

**触发条件**：
```
B1出现后N日内（N=10）
AND 当天涨幅 > 4%
AND 成交量 > 前一日成交量
AND KDJ.J <= 55
```

**核心逻辑**：
- 必须先有B1信号
- 在B1后10个交易日内
- 突破放量，涨幅≥4%
- J值仍不高（<55），留有空间

---

## 与标准指标的对比

| Z哥指标 | 标准指标对应 | 主要区别 |
|---------|-------------|---------|
| 白线 | EMA(20)类似 | 双重EMA平滑，更平滑 |
| 黄线 | MA(60)类似 | 4条MA平均，更稳定 |
| BBI | 自定义 | 短周期MA平均 |
| B1/B2 | 无直接对应 | 战法特有买点系统 |

**重要提示**：
- ❌ 白线 ≠ MA(20)
- ❌ 黄线 ≠ MA(60)
- ✅ 白线 = EMA(EMA(CLOSE,10),10)
- ✅ 黄线 = (MA(14)+MA(28)+MA(57)+MA(114))/4

---

## 实现建议

### 计算白线（Python示例）

```python
import pandas as pd

def calculate_white_line(df: pd.DataFrame) -> pd.Series:
    """
    计算白线（知行短期趋势线）

    公式：EMA(EMA(CLOSE,10),10)
    """
    # 第一次EMA
    ema1 = df['close'].ewm(span=10, adjust=False).mean()

    # 第二次EMA
    white_line = ema1.ewm(span=10, adjust=False).mean()

    return white_line
```

### 计算黄线（Python示例）

```python
def calculate_yellow_line(df: pd.DataFrame) -> pd.Series:
    """
    计算黄线（知行多空线）

    公式：(MA(14)+MA(28)+MA(57)+MA(114))/4
    """
    ma14 = df['close'].rolling(window=14, min_periods=1).mean()
    ma28 = df['close'].rolling(window=28, min_periods=1).mean()
    ma57 = df['close'].rolling(window=57, min_periods=1).mean()
    ma114 = df['close'].rolling(window=114, min_periods=1).mean()

    yellow_line = (ma14 + ma28 + ma57 + ma114) / 4

    return yellow_line
```

### 计算BBI

```python
def calculate_bbi(df: pd.DataFrame) -> pd.Series:
    """
    计算BBI（多空指标）

    公式：(MA(3)+MA(6)+MA(12)+MA(24))/4
    """
    ma3 = df['close'].rolling(window=3, min_periods=1).mean()
    ma6 = df['close'].rolling(window=6, min_periods=1).mean()
    ma12 = df['close'].rolling(window=12, min_periods=1).mean()
    ma24 = df['close'].rolling(window=24, min_periods=1).mean()

    bbi = (ma3 + ma6 + ma12 + ma24) / 4

    return bbi
```

### 判断B1买点

```python
def check_b1_signal(df: pd.DataFrame, index: int) -> bool:
    """
    检查是否符合B1买点条件

    Args:
        df: 包含 close, high, low, volume 的DataFrame
        index: 要检查的日期索引

    Returns:
        True if B1条件满足
    """
    # 计算KDJ
    kdj = calculate_kdj(df, index)

    # 计算振幅
    amplitude = (df.loc[index, 'high'] - df.loc[index, 'low']) / df.loc[index-1, 'close'] * 100

    # 计算涨幅
    change_pct = abs((df.loc[index, 'close'] - df.loc[index-1, 'close']) / df.loc[index-1, 'close'] * 100)

    # 流通市值（需要从数据库获取）
    market_cap = get_market_cap(df.loc[index, 'ticker'])

    # B1条件
    return (
        kdj['J'] < 13
        and amplitude <= 7
        and change_pct <= 3
        and market_cap > 10  # 亿元
    )
```

---

## 数据库表设计建议

如果您要存储这些指标，建议的表结构：

```sql
CREATE TABLE stock_indicators (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,

    -- 价格数据
    open DECIMAL(10,2),
    high DECIMAL(10,2),
    low DECIMAL(10,2),
    close DECIMAL(10,2),
    volume BIGINT,

    -- Z哥指标
    white_line DECIMAL(10,2) COMMENT '知行短期趋势线',
    yellow_line DECIMAL(10,2) COMMENT '知行多空线',
    bbi DECIMAL(10,2) COMMENT '多空指标',

    -- KDJ
    kdj_k DECIMAL(10,2),
    kdj_d DECIMAL(10,2),
    kdj_j DECIMAL(10,2),

    -- 战法信号
    is_b1 BOOLEAN COMMENT 'B1买点信号',
    is_b2 BOOLEAN COMMENT 'B2买点信号',

    -- 辅助指标
    amplitude DECIMAL(10,2) COMMENT '振幅%',
    change_pct DECIMAL(10,2) COMMENT '涨跌幅%',

    UNIQUE KEY uk_ticker_date (ticker, date),
    INDEX idx_ticker (ticker),
    INDEX idx_date (date),
    INDEX idx_b1_signal (is_b1, date),
    INDEX idx_b2_signal (is_b2, date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## 参考资料

- **战法公式定义**: `knowledge_doc/strategy_methology.txt`
- **黑话映射**: `knowledge_doc/黑话映射.docx`
- **B1交易纪律**: `knowledge_doc/strategy/b1交易纪律.docx`

---

## 注意事项

1. **数据周期要求**：
   - 白线需要至少20天数据（双重EMA(10)）
   - 黄线需要至少114天数据（最长周期MA(114)）
   - 建议准备150天以上历史数据

2. **计算顺序**：
   - 先计算基础指标（KDJ, MA）
   - 再计算复合指标（白线、黄线、BBI）
   - 最后判断战法信号（B1, B2）

3. **边界处理**：
   - 数据不足时，部分指标可能为NaN
   - 建议使用 `min_periods=1` 参数处理
   - 或等待足够数据后再开始计算

---

更新时间：2025-11-07
