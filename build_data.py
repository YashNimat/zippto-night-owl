"""Make the small files the dashboard reads. Run clean.py first."""
import json
import pandas as pd

o = pd.read_csv("orders_clean.csv", parse_dates=["ist"])
raw = pd.read_csv("orders.csv")
rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
exp = pd.read_csv("experiment_assignment.csv")

d = o[["city", "store_id", "gmv", "discount", "delivery_fee", "refund"]].copy()
d["date"] = o.ist.dt.normalize()
d["hour"] = o.ist.dt.hour
d["week"] = (d.date - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
d["customer"] = pd.factorize(o.customer_id)[0]
d["group"] = o.customer_id.map(exp.set_index("customer_id").experiment_group)
d["on_time"] = o.delivered_minutes <= o.promised_minutes
# Margin: same rules as economics.py
size = d[d.hour < 4].groupby(["store_id", "date"]).gmv.transform("size")
d["margin"] = (.22 * (d.gmv - d.discount) + d.delivery_fee - d.refund
               - rider.reindex(d.hour).values - 7 - (2300 / size).reindex(d.index).fillna(0))
d.to_parquet("dashboard_orders.parquet", index=False)

users = exp.merge(pd.read_csv("customers.csv")[["customer_id", "city"]])
users.groupby(["city", "experiment_group"]).size().rename("users").reset_index().to_json(
    "dashboard_users.json", orient="records")

quality = [
    ["UTC timestamps", int(raw.created_at.str.endswith("Z").sum()), "Converted to IST"],
    ["Non-standard city names", int((~raw.city.isin(d.city.unique())).sum()), "Mapped to 4 cities"],
    ["Duplicate rows", int(raw.duplicated(["order_id", "status"]).sum()), "Kept one"],
    ["Test order rows", int(raw.is_test.sum()), "Removed"],
    ["Refund rows (negative)", int((raw.status == "REFUNDED").sum()), "Attached to the parent order"],
    ["Cancelled rows", int((raw.status == "CANCELLED").sum()), "Excluded"],
]
one = raw.drop_duplicates(["order_id", "status"])
before = raw[raw.status == "DELIVERED"].city.value_counts()
after = o.city.value_counts()
names = sorted(after.index)
json.dump({"raw_rows": len(raw), "clean_orders": len(d), "issues": quality,
           "cities": [[c, int(before.get(c, 0)), int(after[c])] for c in names]},
          open("dashboard_quality.json", "w"))
print("orders", len(d), "| files written")
