"""4-week night demand forecast by city. Run clean.py first."""
import pandas as pd
import numpy as np

o = pd.read_csv("orders_clean.csv", parse_dates=["ist"])
e = pd.read_csv("experiment_assignment.csv").merge(
    pd.read_csv("customers.csv")[["customer_id", "city"]])
n = o[o.since_launch & o.is_night].merge(e[["customer_id", "experiment_group"]])
n["date"] = n.ist.dt.normalize()
STORES, COST = 4, 2300

# Demand if everyone pays the fee: control users' orders, scaled up to all users in the city.
size = e.groupby(["city", "experiment_group"]).size().unstack()
scale = (size.sum(axis=1) / size["control"])
fee = n[n.experiment_group == "control"].groupby(["date", "city"]).size().unstack() * scale
mixed = n.groupby(["date", "city"]).size().unstack()

def flat(train, days):      # average of the last 28 days
    return pd.DataFrame([train.tail(28).mean()] * len(days), index=days)

def weekday(train, days):   # average for the same weekday
    m = train.groupby(train.index.dayofweek).mean()
    return m.loc[days.dayofweek].set_axis(days)

def trend(train, days):     # straight line through the training days
    x = np.arange(len(train))
    future = np.arange(len(train), len(train) + len(days))
    return pd.DataFrame({c: np.polyval(np.polyfit(x, train[c], 1), future) for c in train}, index=days)

MODELS = {"flat": flat, "weekday": weekday, "trend": trend}

print("BACKTEST: train on weeks 1-4, predict weeks 5-8 (error % of orders)")
scores = {}
for label, data in (("fee-paying demand", fee), ("demand as it ran", mixed)):
    train, test = data.iloc[:28], data.iloc[28:]
    for name, model in MODELS.items():
        err = 100 * (model(train, test.index) - test).abs().values.sum() / test.values.sum()
        scores[label, name] = err
        print(f"  {label:18s} {name:8s} {err:5.1f}")

best = min(MODELS, key=lambda m: scores["fee-paying demand", m])
print("chosen model:", best)

days = pd.date_range(fee.index.max() + pd.Timedelta(days=1), periods=28)
forecast = MODELS[best](fee, days)
# 80% range from how far actual days fell from the model
fitted = MODELS[best](fee, fee.index)
resid = fee - fitted
low, high = (forecast + resid.quantile(.1)), (forecast + resid.quantile(.9))

# Break-even orders per store-night, from fee-paying orders in the last 4 weeks
rider = 58
last = n[(n.experiment_group == "control") & (n.date > fee.index.max() - pd.Timedelta(days=28))]
margin = .22 * (last.gmv - last.discount) + last.delivery_fee - last.refund - rider - 7
needed = COST / margin.groupby(last.city).mean()

print(f"\nFORECAST {days[0]:%d %b} to {days[-1]:%d %b}")
for c in forecast:
    print(f"  {c:10s} total {forecast[c].sum():6.0f}  per store-night {forecast[c].mean()/STORES:5.1f} "
          f"(80% of days {low[c].mean()/STORES:.1f}-{high[c].mean()/STORES:.1f})  needed {needed[c]:.1f}  "
          f"top of range reaches it: {high[c].mean()/STORES >= needed[c]}")
print("  all cities", round(forecast.values.sum()))

# Save for the dashboard and draw the chart (orders per store per night)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = []
for c in fee:
    for name, frame in (("actual", fee), ("forecast", forecast), ("low", low), ("high", high)):
        rows += [{"city": c, "date": d.strftime("%Y-%m-%d"), "series": name,
                  "value": round(v / STORES, 1), "needed": round(needed[c], 1)}
                 for d, v in frame[c].items()]
pd.DataFrame(rows).to_json("dashboard_forecast.json", orient="records")

fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharex=True, sharey=True)
for ax, c in zip(axes.flat, fee):
    ax.plot(fee.index, fee[c] / STORES, color="#4f81bd", label="actual")
    ax.plot(days, forecast[c] / STORES, color="#e07b00", label="forecast")
    ax.fill_between(days, low[c] / STORES, high[c] / STORES, color="#e07b00", alpha=.2, label="80% range")
    ax.axhline(needed[c], color="#c0504d", ls="--", label="break-even")
    ax.set_title(c); ax.set_ylim(0, 60)
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
axes[0, 0].legend(ncol=2, fontsize=8, loc="lower left")
fig.suptitle("Night orders per store are not forecast to reach break-even (after refunds)")
fig.autofmt_xdate(); fig.tight_layout(); fig.savefig("chart4_forecast.png", dpi=150)
