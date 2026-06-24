# Sales Analysis — Example nb2md Output

> This file was generated from `sales_analysis.ipynb` (142 KB) → `sales_analysis.md` (9 KB, 94% smaller).

---

## 1. Setup

**Cell 1:**
```python
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

pd.set_option("display.max_columns", 20)
```

## 2. Load Data

**Cell 2:**
```python
df = pd.read_csv("sales_data.csv", parse_dates=["date"])
print(f"Loaded {len(df):,} rows × {df.shape[1]} columns")
df.head()
```

**Output:**
```
Loaded 48,523 rows × 12 columns
```

```
   order_id        date  product_id  qty  unit_price  revenue region
0      1001  2024-01-03        P042    2       29.99    59.98     NA
1      1002  2024-01-03        P017    1      149.00   149.00     EU
2      1003  2024-01-04        P042    4       29.99   119.96     NA
3      1004  2024-01-04        P091    1       89.00    89.00   APAC
4      1005  2024-01-05        P017    3      149.00   447.00     NA
```

## 3. Descriptive Stats

**Cell 3:**
```python
df[["qty", "unit_price", "revenue"]].describe().round(2)
```

**Output:**
```
          qty  unit_price    revenue
count  48523.0     48523.0    48523.0
mean       2.1        67.4      141.5
std        1.4        55.2      189.3
min        1.0         4.9        4.9
25%        1.0        19.9       29.9
50%        2.0        49.0       89.0
75%        3.0        99.0      199.0
max       10.0       499.0     4990.0
```

## 4. Revenue by Region

**Cell 4:**
```python
region_rev = (
    df.groupby("region")["revenue"]
    .agg(["sum", "mean", "count"])
    .rename(columns={"sum": "total", "mean": "avg_order", "count": "orders"})
    .sort_values("total", ascending=False)
)
print(region_rev)
```

**Output:**
```
        total  avg_order  orders
region
NA    2847391     143.21   19882
EU    2103847     139.87   15041
APAC  1492033     137.64   10842
LATAM  412903     140.78    2934
```

## 5. Plot Monthly Revenue

**Cell 5:**
```python
monthly = df.resample("ME", on="date")["revenue"].sum()
monthly.plot(figsize=(10, 4), title="Monthly Revenue 2024")
plt.ylabel("Revenue ($)")
plt.tight_layout()
plt.show()
```

**Output:**
*[plot/image — not shown]*

## 6. Top 10 Products

**Cell 6:**
```python
top10 = (
    df.groupby("product_id")["revenue"]
    .sum()
    .nlargest(10)
    .reset_index()
)
top10
```

**Output:**
```
  product_id    revenue
0       P017  892341.00
1       P042  741203.00
2       P091  623847.00
3       P055  489201.00
4       P033  412847.00
5       P078  389201.00
6       P011  341847.00
7       P063  298201.00
8       P029  254847.00
9       P047  211201.00
```

## 7. Conclusions

- **North America** leads in total revenue ($2.8M) and order volume.
- **P017** is the highest-grossing product at $892K.
- Average order value is consistent across regions (~$140).
- Revenue peaked in Q4 — typical seasonal pattern.
