"""Generate a realistic, deliberately messy sales CSV for testing the ETL pipeline.

Usage:
    python scripts/generate_sales_data.py --rows 20000 --out data/raw/sales_20k.csv
"""
import argparse
import random
from datetime import date, timedelta

import pandas as pd

PRODUCTS = {
    "Electronics": [("Laptop", 450, 1500), ("Smartphone", 200, 1100), ("Monitor", 120, 450),
                    ("Headphones", 25, 250), ("Tablet", 150, 800)],
    "Accessories": [("Mouse", 8, 60), ("Keyboard", 15, 120), ("USB Cable", 3, 20),
                    ("Webcam", 20, 120), ("Charger", 8, 50)],
    "Furniture": [("Office Chair", 60, 400), ("Desk", 90, 600), ("Bookshelf", 40, 250),
                  ("Lamp", 10, 90)],
    "Stationery": [("Notebook", 1, 8), ("Pen Pack", 2, 15), ("Stapler", 3, 20), ("Marker Set", 4, 25)],
}
REGIONS = ["North", "South", "East", "West", "Central"]


def generate(rows: int, seed: int = 42) -> pd.DataFrame:
    rnd = random.Random(seed)
    start = date(2024, 1, 1)
    data = []
    for i in range(1, rows + 1):
        category = rnd.choice(list(PRODUCTS))
        product, lo, hi = rnd.choice(PRODUCTS[category])
        data.append({
            "order_id": 100000 + i,
            "order_date": (start + timedelta(days=rnd.randint(0, 729))).isoformat(),
            "customer_id": f"C{rnd.randint(1, 3000):04d}",
            "product": product,
            "category": category,
            "quantity": rnd.randint(1, 10),
            "unit_price": round(rnd.uniform(lo, hi), 2),
            "region": rnd.choice(REGIONS),
        })
    df = pd.DataFrame(data).astype(object)

    # Inject realistic dirt (about 8% of rows in total)
    n = len(df)
    idx = list(range(n))
    rnd.shuffle(idx)
    k = int(n * 0.01)
    bad_date, neg_qty, no_price, messy_text = idx[:k], idx[k:2*k], idx[2*k:3*k], idx[3*k:6*k]
    for i in bad_date:
        df.at[i, "order_date"] = rnd.choice(["not-a-date", "2024-13-45", "", "N/A"])
    for i in neg_qty:
        df.at[i, "quantity"] = rnd.choice([-1, -2, 0])
    for i in no_price:
        df.at[i, "unit_price"] = None
    for i in messy_text:
        df.at[i, "product"] = f"  {df.at[i, 'product']} "
        df.at[i, "region"] = str(df.at[i, "region"]).lower()
    dupes = df.sample(int(n * 0.02), random_state=seed)   # exact duplicate rows
    df = pd.concat([df, dupes], ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)
    return df


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--rows", type=int, default=20000)
    p.add_argument("--out", default="data/raw/sales_20k.csv")
    a = p.parse_args()
    out = generate(a.rows)
    out.to_csv(a.out, index=False)
    print(f"Wrote {len(out)} rows to {a.out}")
