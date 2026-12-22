"""Margin by hour band, city and store. Run clean.py first."""
import pandas as pd
o = pd.read_csv("orders_clean.csv", parse_dates=["ist"])
s = o[o.since_launch].copy()
rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
s["rider"] = rider.reindex(s.ist.dt.hour).values
s["before_store"] = .22 * (s.gmv - s.discount) + s.delivery_fee - s.refund - s.rider - 7
# Store cost: Rs 2,300 per store-night, spread over that store-night's night orders.
size = s[s.is_night].groupby([s.store_id, s.ist.dt.date])["order_id"].transform("size")
s["store"] = (2300 / size).reindex(s.index).fillna(0)
s["margin"] = s.before_store - s.store
s["band"] = pd.cut(s.ist.dt.hour, [-1, 3, 9, 15, 21, 23], labels=["00-04", "04-10", "10-16", "16-22", "22-24"])
s.pivot_table(index="band", columns="city", values="margin", observed=True).round(2).to_csv("margin_band_city.csv")
print(pd.read_csv("margin_band_city.csv").to_string(index=False))
n = s[s.is_night]
print(n.groupby(n.ist.dt.hour)[["before_store", "store", "margin"]].mean().round(2))
print(n.groupby("city")[["before_store", "store", "margin"]].mean().round(2), n.groupby("city").margin.sum().round())
print("total", round(n.margin.sum()), "store-nights in profit", (n.groupby([n.store_id, n.ist.dt.date]).margin.sum() > 0).sum())
