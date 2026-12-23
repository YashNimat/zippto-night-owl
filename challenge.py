"""Phase 5: try to break the conclusion. Run clean.py first."""
import numpy as np, pandas as pd

o = pd.read_csv("orders_clean.csv", parse_dates=["ist"])
e = pd.read_csv("experiment_assignment.csv")
cust = pd.read_csv("customers.csv")[["customer_id", "city"]]
rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
o["cm0"] = .22 * (o.gmv - o.discount) + o.delivery_fee - o.refund - rider.reindex(o.ist.dt.hour).values - 7
o["week"] = (o.ist.dt.normalize() - pd.Timestamp("2026-09-28")).dt.days // 7 + 1
s = o[o.since_launch]; n = s[s.is_night]; STORE = 16 * 56 * 2300
loss = n.cm0.sum() - STORE

print("1. DOUBLE COUNTING: each order once, refunds and store cost reconcile")
print("duplicate ids", o.order_id.duplicated().sum(), "| night loss", round(loss), "| store cost", STORE)

print("\n2. SIMPSON'S PARADOX: does any city reverse the overall result?")
x = e.merge(cust).merge(n.groupby("customer_id").agg(k=("cm0", "size"), cm=("cm0", "sum")),
                        left_on="customer_id", right_index=True, how="left").fillna(0)
t = x.groupby(["city", "experiment_group"])[["k", "cm"]].mean()
print(t.round(3))
print("night minus day margin before store cost, by city")
m = s.groupby(["city", "is_night"]).cm0.mean().unstack(); print((m[True] - m[False]).round(2))

print("\n3. PARTIAL PERIODS / RAMP-UP: margin and volume by week")
w = n.groupby("week").agg(orders=("cm0", "size"), cm0=("cm0", "mean"))
w["margin_per_order"] = w.cm0 - 16 * 7 * 2300 / w.orders
print(w.round(2))
g = n.merge(e, on="customer_id").groupby(["week", "experiment_group"]).size().unstack() / e.experiment_group.value_counts()
print("night orders per user by week"); print(g.round(4))

print("\n4. HALO: do night users order MORE by day after launch than others?")
day = o[~o.is_night]
d = e[["customer_id"]].copy()
for name, part in (("pre", day[~day.since_launch]), ("post", day[day.since_launch])):
    d[name] = part.groupby("customer_id").size().reindex(d.customer_id, fill_value=0).values
d["change"] = d.post - d.pre
night_user = d.customer_id.isin(n.customer_id)
a, b = d.change[night_user], d.change[~night_user]
diff = a.mean() - b.mean(); se = np.sqrt(a.var() / len(a) + b.var() / len(b))
print(f"difference {diff:.3f} day orders per user, 95% CI [{diff-1.96*se:.3f}, {diff+1.96*se:.3f}]")
day_cm = s[~s.is_night].cm0.mean()
print("extra day orders per night user needed to pay for the loss:", round(-loss / night_user.sum() / day_cm, 2))

print("\n5. HOW WRONG WOULD AN ASSUMPTION HAVE TO BE TO BREAK EVEN?")
k = len(n)
print("store cost per store-night:", round(n.cm0.sum() / 896), "instead of 2300")
print("orders per store-night:", round(2300 / n.cm0.mean(), 1), "instead of", round(k / 896, 1))
print("commission %:", round(100 * (.22 + -loss / (n.gmv - n.discount).sum()), 1), "instead of 22")
print("extra fee per order, if demand did not fall:", round(-loss / k, 2))

print("\n6. IF NIGHTS CLOSE: some night orders may move to day")
for share in (0, .25, .5):
    gain = -loss + share * k * day_cm
    print(f"{int(share*100)}% move to day: 8-week gain Rs {gain:,.0f}")

print("\n7. BEST CASE FOR KEEPING NIGHTS: fee-paying (control) users, by city, last 4 weeks")
c = n[n.week >= 5].merge(e, on="customer_id")
c = c[c.experiment_group == "control"]
users = e.merge(cust)
for city, q in c.groupby("city"):
    scale = (users.city == city).sum() / ((users.city == city) & (users.experiment_group == "control")).sum()
    per_night = len(q) * scale / (4 * 28)
    print(f"{city:10s} orders/store-night {per_night:5.1f}  needed {2300 / q.cm0.mean():5.1f}")
