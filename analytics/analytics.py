"""Superstore cleaning. Reads Superstore.csv and writes new files; the source is never changed."""
import hashlib
from pathlib import Path
import pandas as pd

SOURCE = Path("Superstore.csv")
CLEANED = Path("Superstore_cleaned.csv")
PRODUCT_ISSUES = Path("product_conflicts.csv")
# States whose ZIP codes legitimately begin with 0
ZERO_STATES = {"Connecticut", "Maine", "Massachusetts", "New Hampshire",
               "New Jersey", "Rhode Island", "Vermont"}


def title(text):
    print(f"\n===== {text} =====")


def iqr_flag(s):
    q1, q3 = s.quantile([0.25, 0.75])
    spread = q3 - q1
    return (s < q1 - 1.5 * spread) | (s > q3 + 1.5 * spread)


def main():
    before = hashlib.md5(SOURCE.read_bytes()).hexdigest()

    # 1 & 3. Encoding; postal codes read as text
    df = pd.read_csv(SOURCE, encoding="cp1252", dtype={"Postal Code": str})
    rows = len(df)

    # 2. Dates (an unexpected format raises an error instead of being silently lost)
    for col in ["Order Date", "Ship Date"]:
        df[col] = pd.to_datetime(df[col], format="%m/%d/%Y")
    assert (df["Ship Date"] >= df["Order Date"]).all()

    # 3. Restore leading zeros only where the state supports it
    short = df["Postal Code"].str.len() == 4
    fix = short & df["State"].isin(ZERO_STATES)
    df.loc[fix, "Postal Code"] = df.loc[fix, "Postal Code"].str.zfill(5)
    title("Postal codes")
    print("Restored:", fix.sum(), "| short codes left unexplained:", (short & ~fix).sum())

    # Whitespace in product names (kept in a new column; original name retained)
    df["Product Name Clean"] = (df["Product Name"].str.replace("\xa0", " ")
                                .str.split().str.join(" "))

    # 4. Possible duplicate: inspect and flag, never drop
    title("Rows 3406 and 3407")
    pair = df[df["Row ID"].isin([3406, 3407])]
    differs = [c for c in df.columns if pair[c].nunique() > 1]
    print("Columns that differ:", differs)
    print("All lines in that order:")
    order_id = pair["Order ID"].iloc[0]
    print(df.loc[df["Order ID"] == order_id,
                 ["Row ID", "Product ID", "Quantity", "Sales", "Discount", "Profit"]]
          .to_string(index=False))
    compare = df.columns.drop("Row ID").tolist()
    df["Possible Duplicate"] = df.duplicated(compare, keep=False)

    # 5. Product ID / name conflicts
    title("Product ID and name conflicts")
    names_per_id = df.groupby("Product ID")["Product Name Clean"].nunique()
    ids_per_name = df.groupby("Product Name Clean")["Product ID"].nunique()
    bad_ids = names_per_id[names_per_id > 1].index
    bad_names = ids_per_name[ids_per_name > 1].index
    print("IDs with several names:", len(bad_ids), "| names with several IDs:", len(bad_names))

    # Price before discount; assumes Sales is the amount after discount
    df["_unit"] = df["Sales"] / df["Quantity"] / (1 - df["Discount"])
    conflicts = df[df["Product ID"].isin(bad_ids) | df["Product Name Clean"].isin(bad_names)]
    summary = (conflicts.groupby(["Product ID", "Product Name Clean", "Sub-Category"])
               .agg(rows=("Row ID", "size"), first_order=("Order Date", "min"),
                    last_order=("Order Date", "max"), min_unit=("_unit", "min"),
                    max_unit=("_unit", "max"))
               .reset_index())
    summary.round({"min_unit": 2, "max_unit": 2}).to_csv(PRODUCT_ISSUES, index=False)

    shared = summary[summary["Product ID"].isin(bad_ids)]
    by_id = shared.groupby("Product ID")
    overlap = sum(g["first_order"].max() <= g["last_order"].min() for _, g in by_id)
    same_price = sum(g["min_unit"].max() / g["min_unit"].min() <= 1.01 for _, g in by_id)
    print("Conflicting IDs whose names were sold in overlapping periods:", overlap)
    print("Conflicting IDs whose names share one unit price:", same_price)
    print("Examples:")
    print(shared.head(6)[["Product ID", "Product Name Clean", "min_unit"]]
          .round(2).to_string(index=False))

    # Key for product-level grouping: ID and cleaned name together
    df["Product Key"] = df["Product ID"] + " | " + df["Product Name Clean"]
    spread = df.groupby("Product Key")["_unit"].agg(["min", "max"])
    print("Product keys:", len(spread), "| with unit price varying over 1%:",
          (spread["max"] / spread["min"] > 1.01).sum())

    # 6. Outliers and losses: flag and retain
    for col in ["Sales", "Profit"]:
        df[f"{col} Outlier"] = iqr_flag(df[col])
    df["Loss"] = df["Profit"] < 0
    title("Outliers and losses (all retained)")
    print(df[["Sales Outlier", "Profit Outlier", "Loss"]].sum().to_string())
    print("Largest sales:")
    print(df.nlargest(5, "Sales")[["Row ID", "Quantity", "Sales", "Discount", "Profit"]]
          .to_string(index=False))

    df = df.drop(columns="_unit")
    assert len(df) == rows
    df.to_csv(CLEANED, index=False, encoding="utf-8", date_format="%Y-%m-%d")
    assert hashlib.md5(SOURCE.read_bytes()).hexdigest() == before
    title("Done")
    print(f"{len(df)} rows written to {CLEANED}; source unchanged.")


if __name__ == "__main__":
    main()
