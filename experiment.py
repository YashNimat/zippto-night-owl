"""Free delivery vs control. Run clean.py first."""
import numpy as np, pandas as pd
from scipy import stats

o = pd.read_csv("orders_clean.csv", parse_dates=["ist"])
e = pd.read_csv("experiment_assignment.csv")
rider = pd.read_csv("cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
# Store cost is fixed whatever the fee, so it is left out of the group comparison.
o["cm"] = .22 * (o.gmv - o.discount) + o.delivery_fee - o.refund - rider.reindex(o.ist.dt.hour).values - 7
o["week"] = (o.ist.dt.normalize() - pd.Timestamp("2026-09-28")).dt.days // 7 + 1

def per_user(d):
    g = d.groupby("customer_id").agg(n=("gmv", "size"), gmv=("gmv", "sum"), cm=("cm", "sum"))
    return e[["customer_id", "experiment_group"]].join(g, on="customer_id").fillna(0)

post, pre = o[o.since_launch], o[~o.since_launch]
night, day = per_user(post[post.is_night]), per_user(post[~post.is_night])
both, before = per_user(post), per_user(pre)
t = night.experiment_group == "free_delivery"

def compare(name, x):
    a, b = x[t], x[~t]
    d = a.mean() - b.mean()
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    p = 2 * stats.norm.sf(abs(d / se))
    print(f"{name:28s} control {b.mean():9.4f} free {a.mean():9.4f} diff {d:8.4f} "
          f"95% CI [{d - 1.96*se:8.4f}, {d + 1.96*se:8.4f}] lift {100*d/b.mean():6.2f}% p={p:.3g}")
    return d, se

def ratio(name, frame, col):  # per-order metric; users are the unit (delta method)
    r, v = [], []
    for m in (~t, t):
        y, n = frame[col][m], frame.n[m]
        k = y.sum() / n.sum(); r.append(k)
        v.append((y - k * n).var() / (len(y) * n.mean() ** 2))
    d, se = r[1] - r[0], np.sqrt(sum(v))
    print(f"{name:28s} control {r[0]:9.2f} free {r[1]:9.2f} diff {d:8.2f} "
          f"95% CI [{d-1.96*se:8.2f}, {d+1.96*se:8.2f}] p={2*stats.norm.sf(abs(d/se)):.3g}")

print("-- randomisation")
print("split p =", round(stats.binomtest(int(t.sum()), len(t)).pvalue, 3))
compare("pre-launch orders/user", before.n)
compare("pre-launch GMV/user", before.gmv)
c = pd.read_csv("customers.csv").merge(e)
print("city balance p =", round(stats.chi2_contingency(pd.crosstab(c.city, c.experiment_group))[1], 3))
print("-- effects since launch")
compare("conversion (any night order)", (night.n > 0).astype(float))
compare("night orders/user", night.n)
ratio("night AOV", night, "gmv")
ratio("night margin/order", night, "cm")
compare("night margin/user", night.cm)
compare("day orders/user", day.n)
compare("total margin/user", both.cm)
print("-- without the heaviest 1% of users")
keep = night.n <= night.n.quantile(.99)
a, b = night.n[keep & t].mean(), night.n[keep & ~t].mean(); print("lift", round(100 * (a / b - 1), 2))
print("-- weekly lift in night orders/user")
lifts = []
for w, g in post[post.is_night].groupby("week"):
    u = per_user(g); a, b = u.n[t], u.n[~t]
    se = np.sqrt(a.var()/len(a) + b.var()/len(b)); d = a.mean() - b.mean()
    lifts.append(100*d/b.mean())
    print(w, f"lift {lifts[-1]:.1f}% [{100*(d-1.96*se)/b.mean():.1f}, {100*(d+1.96*se)/b.mean():.1f}]")
r = stats.linregress(range(1, 9), lifts); print("trend pts/week", round(r.slope, 2), "p", round(r.pvalue, 3))
print("-- if everyone had one policy (8 weeks, night, after store cost)")
for name, m in (("control for all", ~t), ("free for all", t)):
    print(name, "orders", round(night.n[m].mean()*len(e)), "margin", round(night.cm[m].mean()*len(e) - 16*56*2300))
