"""Phase 6: three charts and the recommendation's numbers. Run clean.py first."""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

o = pd.read_csv("orders_clean.csv", parse_dates=["ist"])
e = pd.read_csv("experiment_assignment.csv")
users = e.merge(pd.read_csv("customers.csv")[["customer_id", "city"]])
rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
o["rider"] = rider.reindex(o.ist.dt.hour).values
o["cm0"] = .22 * (o.gmv - o.discount) + o.delivery_fee - o.refund - o.rider - 7
o["week"] = (o.ist.dt.normalize() - pd.Timestamp("2026-09-28")).dt.days // 7 + 1
s = o[o.since_launch]; n = s[s.is_night]; k = len(n); STORE = 16 * 56 * 2300
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

def save(fig, name):
    fig.tight_layout(); fig.savefig(name, dpi=150); plt.close(fig)

# 1. Waterfall of one night order
steps = [("22% of GMV\nafter discount", .22 * (n.gmv - n.discount).mean()), ("Delivery fee", n.delivery_fee.mean()),
         ("Rider", -n.rider.mean()), ("Packaging", -7), ("Refunds", -n.refund.mean()), ("Store night\ncost", -STORE / k)]
fig, ax = plt.subplots(figsize=(9, 5)); level = 0
for i, (label, v) in enumerate(steps):
    ax.bar(i, v, bottom=level, color="#2a7f62" if v > 0 else "#c0504d")
    ax.text(i, max(level, level + v) + 2, f"{v:+.0f}", ha="center"); level += v
ax.bar(len(steps), level, color="#444444"); ax.text(len(steps), 3, f"{level:.0f}", ha="center")
ax.axhline(0, color="black", lw=.8)
ax.set_xticks(range(len(steps) + 1), [x[0] for x in steps] + ["Margin per\nnight order"], fontsize=9)
ax.set_ylim(-45, 132); ax.set_ylabel("Rs per night order"); ax.set_title("Store cost turns each night order into a loss")
save(fig, "chart1_waterfall.png")

# 2. Actual vs break-even orders per store-night (fee-paying users, last 4 weeks)
c = n[n.week >= 5].merge(e, on="customer_id"); c = c[c.experiment_group == "control"]
rows = []
for city, q in c.groupby("city"):
    u = users[users.city == city]; scale = len(u) / (u.experiment_group == "control").sum()
    rows.append((city, len(q) * scale / 112, 2300 / q.cm0.mean()))
t = pd.DataFrame(rows, columns=["city", "actual", "needed"]).sort_values("actual", ascending=False)
ax = t.plot.bar(x="city", y=["actual", "needed"], figsize=(9, 5), color=["#4f81bd", "#bbbbbb"], rot=0)
for bars in ax.containers: ax.bar_label(bars, fmt="%.0f")
ax.set_xlabel(""); ax.set_ylabel("Night orders per store per night")
ax.set_ylim(0, 60); ax.legend(loc="upper right", ncol=2, frameon=False); ax.set_title("No city has enough night orders to break even, even with the fee (after refunds)")
save(ax.figure, "chart2_breakeven.png")

# 3. Weekly night orders per assigned user
w = n.merge(e, on="customer_id").groupby(["week", "experiment_group"]).size().unstack() / e.experiment_group.value_counts()
fig, ax = plt.subplots(figsize=(9, 5))
ax.plot(w.index, w.control, marker="o", label="Pays the fee"); ax.plot(w.index, w.free_delivery, marker="o", label="Free delivery")
ax.set_ylim(0); ax.set_xlabel("Week since launch"); ax.set_ylabel("Night orders per user"); ax.legend()
ax.set_title("Free delivery's extra orders were gone by week 8")
save(fig, "chart3_novelty.png")

# Recommendation numbers, per 8 weeks
actual = n.cm0.sum() - STORE
m = n.merge(e, on="customer_id"); ctl = m[m.experiment_group == "control"]
city_cm = {}
for city in sorted(users.city.unique()):
    u = users[users.city == city]; scale = len(u) / (u.experiment_group == "control").sum()
    city_cm[city] = ctl[ctl.city == city].cm0.sum() * scale - 4 * 56 * 2300
fee_only = sum(city_cm.values())
closed = ["Gurugram", "Hyderabad"]
plan = sum(v for c_, v in city_cm.items() if c_ not in closed)
print("today", round(actual))
print("end free delivery", round(fee_only), "gain", round(fee_only - actual))
print({c_: round(v) for c_, v in city_cm.items()})
print("plus close 2 cities", round(plan), "gain vs today", round(plan - actual))
print("close all nights: 0, gain vs today", round(-actual))
# Risk: night users in closed cities stop ordering altogether
ids = set(m[m.city.isin(closed)].customer_id)
day_cm = s[~s.is_night & s.customer_id.isin(ids)].cm0.sum()
gain = -sum(city_cm[c_] for c_ in closed)
print("night users in closed cities", len(ids), "their day margin", round(day_cm),
      "share who must leave to cancel the closure gain %", round(100 * gain / day_cm, 1))
