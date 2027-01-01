# Retail Sales Analysis

An end-to-end analysis of retail order data (2014–2017) using Python: data quality assessment, cleaning, business analysis, independent validation and visualization.

📄 [Full project documentation](Retail_Sales_Analysis_Project_Documentation.pdf)

## Objectives

- Measure business performance and how it changes over time
- Compare profitability across products, categories and sub-categories
- Analyse regions, states and customer segments
- Identify what drives losses, especially discounting

## Key results

| Sales | Profit | Profit margin | Orders | Quantity |
|---:|---:|---:|---:|---:|
| $2,296,919 | $286,409 | 12.47% | 5,009 | 37,871 |

- Sales grew about 52% and profit about 89% from 2014 to 2017, but profit growth (14.2%) trailed sales growth (20.4%) in 2017.
- Every discount band above 20% has a negative margin.
- 89 high-sales products consistently lose money, about $52.1K combined.
- Texas, Ohio, Pennsylvania, Illinois and Oregon lost money in every year.
- Q4 had the highest sales and profit in every year.

## Dataset

The raw file has 9,994 order lines and 21 columns covering orders, customers, locations, products, sales, quantity, discount and profit.

## Data cleaning

| Issue | Treatment |
|---|---|
| File is not valid UTF-8 | Read with `cp1252` |
| Dates stored as text | Converted to datetime |
| 438 postal codes missing a leading zero | Restored to five digits |
| Irregular spaces in product names | Cleaned into a new column |
| Product IDs linked to several names | Grouped by Product ID and cleaned name together |
| Row IDs 3406 and 3407 identical apart from ID | Flagged, then 3407 excluded from business analysis |
| Extreme sales and profit values | Flagged and retained |

## Validation

AI assistance (Claude) was used to speed up development. I independently recalculated the results with pandas, then investigated discrepancies and standardised the definitions in four areas: high-sales loss-making products, high-quantity products, loss-making cities and heavily discounted weak products.

## Visualizations

### Business performance
![KPI cards and yearly sales and profit trends](outputs/1_business_performance.png)

### Sub-category profit
![Profit by sub-category](outputs/2_subcategory_profit.png)

### Product sales vs profit
![Scatter plot of product sales against profit](outputs/3_product_sales_vs_profit.png)

### Regional profitability
![State profit map and regional sales and profit](outputs/4_regional_profitability.png)

### Discounts and profitability
![Profit margin by discount band and category](outputs/5_discount_profitability.png)

### Customer segments
![Sales, profit, margin and order value by segment](outputs/6_customer_segments.png)

### Monthly and quarterly trends
![Monthly and quarterly sales and profit](outputs/7_monthly_quarterly_trends.png)

### Sales vs profit growth
![Yearly sales growth compared with profit growth](outputs/8_sales_vs_profit_growth.png)

## Project structure

```text
Retail-Sales-Analysis/
├── analytics/
│   ├── analytics.py            # validation and cleaning
│   └── business_analysis.py    # business questions
├── data/
│   ├── superstore_raw.csv
│   └── superstore_clean.csv
├── outputs/ 
│   ├── 1_business_performance.png
│   ├── 2_subcategory_profit.png
│   ├── 3_product_sales_vs_profit.png
│   ├── 4_regional_profitability.png
│   ├── 5_discount_profitability.png
│   ├──cap 6_customer_segments.png
│   ├── 7_monthly_quarterly_trends.png
│   └── 8_sales_vs_profit_growth.png                  
├── validation/
│   ├── csv_validation.ipynb
│   └── business_validation.ipynb
├── Retail_Sales_Analysis_Project_Documentation.pdf
└── README.md
```

## Limitations

- Discount results show association, not cause.
- The data does not explain why discounts were given or how profit was calculated.
- Product identity is uncertain where IDs and names conflict.
- Results depend on analytical thresholds, such as the 75th percentile for high sales.

## Tools

Python, pandas, NumPy, Matplotlib, Jupyter, Claude

## Author

Shreya Deshpande
