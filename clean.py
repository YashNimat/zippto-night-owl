"""Clean Zippto orders. Run from the folder that holds orders.csv:  python clean.py"""
import numpy as np
import pandas as pd

raw = pd.read_csv("orders.csv", dtype={"promo_code": str})
df = raw.copy()

# 1. Time: rows ending in "Z" are UTC, so add 5h30m. The others are already IST.
is_utc = df["created_at"].str.endswith("Z")
t = pd.to_datetime(df["created_at"].str.replace("T", " ").str.rstrip("Z"))
df["ist"] = t + pd.to_timedelta(np.where(is_utc, 330, 0), unit="m")

# 2. City: trim spaces, lower-case, then map every spelling to one name.
CITY = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
        "mumbai": "Mumbai", "bombay": "Mumbai",
        "gurugram": "Gurugram", "gurgaon": "Gurugram",
        "hyderabad": "Hyderabad", "hyd": "Hyderabad"}
df["city"] = df["city"].str.strip().str.lower().map(CITY)
assert df["city"].notna().all(), "unknown city spelling"

# 3. Duplicates: the same order_id and status appearing twice is one event.
df = df.drop_duplicates(["order_id", "status"])
n_dup = len(raw) - len(df)

# 4. Test orders.
n_test = int(df["is_test"].sum())
df = df[~df["is_test"]]

# 5. Refunds: negative rows with id "<order_id>-R". Attach each to its order, so it
#    takes the ORDER's date and hour (refund rows are stamped 6 hours later).
orders = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"]
amount = -refunds.set_index(refunds["order_id"].str.removesuffix("-R"))["gmv"]
assert amount.index.isin(orders["order_id"]).all(), "refund without a delivered order"
orders["refund"] = orders["order_id"].map(amount).fillna(0)

# 6. Flags used later.
orders["is_night"] = orders["ist"].dt.hour < 4
orders["since_launch"] = orders["ist"] >= "2026-09-28"
orders.to_csv("orders_clean.csv", index=False)

print("raw rows", len(raw), "| duplicates", n_dup, "| test", n_test)
print("delivered", len(orders), "| UTC raw rows", int(is_utc.sum()))
s = orders[orders["since_launch"]]
print("since launch", len(s), "| night", int(s["is_night"].sum()),
      f"| night share {100 * s['is_night'].mean():.2f}%")
