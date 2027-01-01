"""Superstore business analysis. Reads Superstore_cleaned.csv and never writes to it."""
import numpy as np
import pandas as pd

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", 60)


def title(text):
    print(f"\n===== {text} =====")


def summarise(data, by):
    """Sales, profit, quantity, orders and margin (total profit / total sales)."""
    out = data.groupby(by, observed=True).agg(
        sales=("Sales", "sum"), profit=("Profit", "sum"),
        quantity=("Quantity", "sum"), orders=("Order ID", "nunique"))
    out["margin_%"] = 100 * out["profit"] / out["sales"]
    return out.round(2)


df = pd.read_csv("Superstore_cleaned.csv", dtype={"Postal Code": str},
                 parse_dates=["Order Date", "Ship Date"])
rows = len(df)
df = df[df["Row ID"] != 3407].copy()      # dropped in memory only
assert len(df) == rows - 1
df["Year"] = df["Order Date"].dt.year
df["Month"] = df["Order Date"].dt.month
df["Quarter"] = df["Order Date"].dt.quarter

# ---------- 1. Business performance ----------
title("Q1 KPIs")
sales, profit = df["Sales"].sum(), df["Profit"].sum()
print(f"Rows {len(df)} | Sales {sales:,.2f} | Profit {profit:,.2f} | "
      f"Margin {100 * profit / sales:.2f}% | Quantity {df['Quantity'].sum():,} | "
      f"Orders {df['Order ID'].nunique():,}")

title("Q2-Q3 Yearly trend")
yearly = summarise(df, "Year")
yearly["sales_growth_%"] = yearly["sales"].pct_change() * 100
yearly["profit_growth_%"] = yearly["profit"].pct_change() * 100
print(yearly.round(2))

title("Monthly trend (year-month)")
monthly = summarise(df, df["Order Date"].dt.to_period("M"))
print(monthly.to_string())

# ---------- 2. Product performance ----------
title("Q4 Category")
print(summarise(df, "Category").sort_values("sales", ascending=False))
title("Q5 Sub-category by margin")
print(summarise(df, "Sub-Category").sort_values("margin_%", ascending=False))

products = summarise(df, "Product Key")
products["lines"] = df.groupby("Product Key").size()
products["loss_line_share"] = df.assign(l=df["Profit"] < 0).groupby("Product Key")["l"].mean()

title("Q6 High sales, consistent losses")
# top 25% by sales, 3+ order lines, overall loss, at least half of lines losing
q6 = products[(products["sales"] >= products["sales"].quantile(0.75)) & (products["lines"] >= 3)
              & (products["profit"] < 0) & (products["loss_line_share"] >= 0.5)]
print("Matching products:", len(q6), "| combined profit:", round(q6["profit"].sum(), 2))
print(q6.sort_values("profit").head(10)[["sales", "profit", "lines", "loss_line_share"]])

title("Q7 Top profit contributors")
top = products.nlargest(10, "profit")
print(top[["sales", "profit", "lines", "margin_%"]])
print("Top 10 share of net profit %:", round(100 * top["profit"].sum() / profit, 2))

title("Q8 High quantity, weak revenue or profit")
busy = products[products["quantity"] >= products["quantity"].quantile(0.90)]
weak_profit = busy[busy["margin_%"] < 5]
low_revenue = busy[busy["sales"] < products["sales"].median()]
print("Top-10% quantity products:", len(busy), "| margin below 5%:", len(weak_profit),
      "| sales below median product:", len(low_revenue))
print(weak_profit.sort_values("quantity", ascending=False).head(8)[["quantity", "sales", "profit"]])
print(low_revenue.sort_values("quantity", ascending=False).head(5)[["quantity", "sales", "profit"]])

# ---------- 3. Market performance ----------
title("Q9 Region")
region = summarise(df, "Region")
region["sales_share_%"] = 100 * region["sales"] / sales
region["profit_share_%"] = 100 * region["profit"] / profit
print(region.sort_values("sales", ascending=False).round(2))

title("Q10 States: high sales, low profit")
state = summarise(df, "State")
print(state.nlargest(15, "sales"))

title("Q11 Consistent losses")
for level in ["Region", "State", "City"]:
    keys = [level] if level != "City" else ["State", "City"]
    per_year = df.groupby(keys + ["Year"])["Profit"].sum().unstack()
    always = per_year[(per_year < 0).sum(axis=1) == df["Year"].nunique()]
    print(f"{level}: loss in every year -> {len(always)}")
    if len(always):
        print(always.assign(total=always.sum(axis=1)).sort_values("total").head(12).round(2))

title("Q12 Category by region")
cr = summarise(df, ["Category", "Region"])
print(cr)
print(cr["margin_%"].unstack())

title("Q17-Q19 Segments")
seg = summarise(df, "Segment")
seg["avg_order_value"] = seg["sales"] / seg["orders"]
seg["profit_per_order"] = seg["profit"] / seg["orders"]
seg["sales_share_%"] = 100 * seg["sales"] / sales
seg["profit_share_%"] = 100 * seg["profit"] / profit
print(seg.round(2).T)

# ---------- 4. Profitability drivers ----------
title("Q13 Discount")
df["Band"] = pd.cut(df["Discount"], [-0.01, 0, 0.1, 0.2, 0.3, 0.5, 0.8],
                    labels=["0", "1-10%", "11-20%", "21-30%", "31-50%", "51-80%"])
band = summarise(df, "Band")
band["lines"] = df.groupby("Band", observed=True).size()
band["loss_line_%"] = 100 * df.assign(l=df["Profit"] < 0).groupby("Band", observed=True)["l"].mean()
band["avg_qty"] = df.groupby("Band", observed=True)["Quantity"].mean()
print(band.round(2))
print("Correlation discount vs profit:", round(df["Discount"].corr(df["Profit"]), 3))

title("Q14 Category losses by discount band")
print(summarise(df[df["Discount"] > 0.2], ["Category"]))
print(df.pivot_table(index="Category", columns="Band", values="Profit",
                     aggfunc="sum", observed=False).round(0))
print(df[df["Discount"] > 0.2].groupby("Sub-Category")["Profit"].sum().sort_values().head(6))

title("Q15 Heavy discounts on weak products")
# "already weak" = margin under 5% on lines discounted 20% or less
base = summarise(df[df["Discount"] <= 0.2], "Product Key")
heavy = df[df["Discount"] >= 0.3].groupby("Product Key").agg(
    heavy_lines=("Row ID", "size"), heavy_discount=("Discount", "mean"),
    heavy_profit=("Profit", "sum"))
q15 = base[base["margin_%"] < 5].join(heavy, how="inner")
print("Matching products:", len(q15), "| profit on their heavy-discount lines:",
      round(q15["heavy_profit"].sum(), 2))
print(q15.sort_values("heavy_profit").head(10)[["margin_%", "heavy_lines",
                                                "heavy_discount", "heavy_profit"]].round(2))

title("Q16 Discount vs quantity")
print("Pearson:", round(df["Discount"].corr(df["Quantity"]), 4))
print("Spearman:", round(df["Discount"].rank().corr(df["Quantity"].rank()), 4))
print("Mean quantity, discounted vs not:")
print(df.groupby(np.where(df["Discount"] > 0, "discounted", "none"))["Quantity"].mean().round(3))

# ---------- 5. Time ----------
for label, col in [("Month", "Month"), ("Quarter", "Quarter")]:
    title(f"Q20 {label} of year (all years)")
    print(summarise(df, col))
title("Q20 Consistency across years")
for col in ["Month", "Quarter"]:
    for value in ["Sales", "Profit"]:
        t = df.groupby(["Year", col])[value].sum().unstack()
        print(f"{value} by {col}: highest", t.idxmax(axis=1).to_dict(),
              "| lowest", t.idxmin(axis=1).to_dict())
