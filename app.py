"""Zippto Night Owl dashboard. Run: streamlit run app.py"""
import json
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
BANDS = {"00-04 (night)": range(0, 4), "04-10": range(4, 10), "10-16": range(10, 16),
         "16-22": range(16, 22), "22-24": range(22, 24)}
GROUPS = {"control": "Pays the fee", "free_delivery": "Free delivery"}


@st.cache_data
def load():
    d = pd.read_parquet("dashboard_orders.parquet")
    return d, pd.read_json("dashboard_users.json"), json.load(open("dashboard_quality.json"))


def metrics(d):
    per_customer = d.customer.value_counts()
    return {"Orders": f"{len(d):,}", "GMV": f"₹{d.gmv.sum() / 1e7:,.2f} cr",
            "Avg order value": f"₹{d.gmv.mean():,.2f}", "Margin per order": f"{'−' if d.margin.mean() < 0 else ''}₹{abs(d.margin.mean()):,.2f}",
            "Repeat rate": f"{100 * (per_customer >= 2).mean():.2f}%",
            "On time": f"{100 * d.on_time.mean():.2f}%"}


def table(d, by):
    g = d.groupby(by)
    t = g.agg(orders=("gmv", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"),
              margin_per_order=("margin", "mean"), total_margin=("margin", "sum"), on_time=("on_time", "mean"))
    n = d.groupby([by, "customer"]).size()
    t["repeat_rate"] = (n >= 2).groupby(level=0).mean() * 100
    t["on_time"] *= 100
    return t.round(2).reset_index()


def rupees(x):
    return f"{'−' if x < -0.5 else ''}₹{abs(x) / 1e5:,.2f} lakh"


def simulate(orders, users, store_cost, rider_cost, commission, move_share, closed, fee_policy, deduct_refunds=True):
    """Night margin over the 8 weeks since launch, under the chosen assumptions."""
    launch = orders[orders.week >= 9]
    night = launch[launch.hour < 4]
    day = launch[launch.hour >= 4]
    day_margin = (day.margin + (0 if deduct_refunds else day.refund)).mean()
    size = users.groupby(["city", "experiment_group"]).users.sum()
    rows = []
    for city, all_orders in night.groupby("city"):
        d, scale = all_orders, 1.0
        if fee_policy == "End free delivery":
            # Use the users who paid the fee, scaled up to everyone in the city.
            d = all_orders[all_orders.group == "control"]
            scale = size[city].sum() / size[city]["control"]
        n = len(d) * scale
        before_store = scale * (commission * (d.gmv - d.discount) + d.delivery_fee - deduct_refunds * d.refund
                                - rider_cost - 7).sum()
        stores = all_orders.store_id.nunique()
        per_order = before_store / n
        is_closed = city in closed
        rows.append({
            "City": city,
            "Night": "Closed" if is_closed else "Open",
            "Orders per store-night": round(n / (stores * 56), 1),
            "Needed to break even": round(store_cost / per_order, 1) if per_order > 0 else None,
            "Night margin": 0.0 if is_closed else before_store - store_cost * stores * 56,
            "Recovered by day": move_share * n * day_margin if is_closed else 0.0,
        })
    return pd.DataFrame(rows)


orders, users, quality = load()
st.title("Zippto Night Owl: are late-night orders making money?")

with st.sidebar:
    st.header("Filters")
    cities = st.multiselect("City", sorted(orders.city.unique()), default=sorted(orders.city.unique()))
    bands = st.multiselect("Hour band (IST)", list(BANDS), default=["00-04 (night)"])
    weeks = st.slider("Week (week 9 = launch, 28 Sep)", 1, 16, (9, 16))
    groups = st.multiselect("Experiment group", list(GROUPS), default=list(GROUPS), format_func=GROUPS.get)

hours = [h for b in bands for h in BANDS[b]]
view = orders[orders.city.isin(cities) & orders.hour.isin(hours)
              & orders.week.between(*weeks) & orders.group.isin(groups)]
if view.empty:
    st.warning("No orders match these filters. Select at least one option in each filter.")
    st.stop()

overview, drill, experiment, whatif, forecast, data, findings = st.tabs(
    ["Overview", "Drill-down", "Experiment", "What if?", "Forecast", "Data quality", "Findings"])

with overview:
    for column, (name, value) in zip(st.columns(6), metrics(view).items()):
        column.metric(name, value)
    st.caption("Margin is after discounts, refunds, rider, packaging and night store cost. "
               "On the cost sheet definition, without refunds, the night margin since launch is −₹21.52. "
               "Repeat rate: share of customers in this selection with 2 or more orders.")
    weekly = table(view, "week")
    for column, (field, title) in zip(st.columns(2), [("orders", "Orders by week"),
                                                      ("margin_per_order", "Margin per order by week (₹)")]):
        column.plotly_chart(px.line(weekly, x="week", y=field, title=title, markers=True))
    st.plotly_chart(px.bar(table(view, "city"), x="city", y="margin_per_order", title="Margin per order by city (₹)"))

with drill:
    city = st.selectbox("1. City", ["All cities"] + sorted(view.city.unique()))
    if city == "All cities":
        level, part = "city", view
    else:
        store = st.selectbox("2. Store", ["All stores"] + sorted(view[view.city == city].store_id.unique()))
        part = view[view.city == city]
        if store == "All stores":
            level = "store_id"
        else:
            level, part = st.radio("3. Break down by", ["date", "hour"], horizontal=True), part[part.store_id == store]
    st.dataframe(table(part, level), hide_index=True)

with experiment:
    st.write("Night orders per assigned user, free delivery against control. Uses the city and week "
             "filters; the other filters do not apply.")
    first = max(weeks[0], 9)
    if weeks[1] < 9:
        st.info("The experiment started in week 9. Move the week filter to see it.")
    else:
        night = orders[(orders.hour < 4) & orders.week.between(first, weeks[1]) & orders.city.isin(cities)]
        count = night.groupby("customer").size()
        group = night.groupby("customer").group.first()
        size = users[users.city.isin(cities)].groupby("experiment_group").users.sum()
        stats = {}
        for g in GROUPS:
            x = count[group == g]
            mean = x.sum() / size[g]
            stats[g] = (mean, ((x ** 2).sum() / size[g] - mean ** 2) / size[g])
        diff = stats["free_delivery"][0] - stats["control"][0]
        half = 1.96 * np.sqrt(stats["free_delivery"][1] + stats["control"][1])
        a, b, c = st.columns(3)
        a.metric("Control", f"{stats['control'][0]:.4f}")
        b.metric("Free delivery", f"{stats['free_delivery'][0]:.4f}")
        c.metric("Lift", f"{100 * diff / stats['control'][0]:.2f}%")
        st.write(f"Difference: {diff:.4f} orders per user (95% CI {diff - half:.4f} to {diff + half:.4f})")
        per_week = night.groupby(["week", "group"]).size().rename("orders").reset_index()
        per_week["per_user"] = per_week.orders / per_week.group.map(size)
        per_week["group"] = per_week.group.map(GROUPS)
        st.plotly_chart(px.line(per_week, x="week", y="per_user", color="group", markers=True,
                                title="Night orders per user by week"))

with whatif:
    st.write("Test the decision: change an assumption and see whether the answer changes. "
             "Covers night orders in the 8 weeks since launch. The sidebar filters do not apply.")
    left, right = st.columns(2)
    closed = left.multiselect("Close night delivery in", sorted(orders.city.unique()),
                              default=["Gurugram", "Hyderabad"])
    fee_policy = left.radio("Delivery fee", ["End free delivery", "Keep the experiment as it ran"])
    move = left.slider("Closed-city night orders that move to daytime (%)", 0, 100, 0, 5)
    store_cost = right.slider("Store cost per night (₹)", 0, 4000, 2300, 50)
    rider_cost = right.slider("Night rider cost per order (₹)", 30, 80, 58)
    commission = right.slider("Commission on GMV after discount (%)", 15.0, 35.0, 22.0, 0.5)

    deduct = left.checkbox("Deduct refunds (off = cost sheet definition)", value=True)
    assumptions = (store_cost, rider_cost, commission / 100)
    plan = simulate(orders, users, *assumptions, move / 100, closed, fee_policy, deduct)
    today = simulate(orders, users, *assumptions, 0, [], "Keep the experiment as it ran", deduct)
    result = plan["Night margin"].sum() + plan["Recovered by day"].sum()
    a, b, c = st.columns(3)
    a.metric("Your plan", rupees(result))
    b.metric("Change nothing", rupees(today["Night margin"].sum()))
    c.metric("Close all nights", rupees((move / 100) * simulate(
        orders, users, *assumptions, 1, list(plan.City), fee_policy, deduct)["Recovered by day"].sum()))

    shown = plan.copy()
    for column in ["Night margin", "Recovered by day"]:
        shown[column] = shown[column].map(rupees)
    st.dataframe(shown, hide_index=True)

    losing = plan[(plan.Night == "Open") & (plan["Night margin"] < 0)].City.tolist()
    if losing:
        st.error("Still losing money at night: " + ", ".join(losing))
    elif (plan.Night == "Open").any():
        st.success("Every open city makes money at night under these assumptions.")
    st.caption("Estimates, not forecasts. Closing a store at night is assumed to save its full store cost. "
               "Ending free delivery assumes everyone behaves like the users who paid the fee. "
               "Demand does not react to the other sliders. This table uses all 8 weeks; the break-even chart "
               "in Findings uses the last 4, so the figures differ slightly.")

with forecast:
    st.write("Night orders per store per night for the next 4 weeks after the data ends, "
             "if every user pays the delivery fee. The sidebar filters do not apply.")
    f = pd.read_json("dashboard_forecast.json")
    chosen = st.selectbox("City", sorted(f.city.unique()), key="forecast_city")
    f = f[f.city == chosen]
    needed = f.needed.iloc[0]
    expected = f[f.series == "forecast"].value.mean()
    a, b, c = st.columns(3)
    a.metric("Forecast per store-night", f"{expected:.1f}")
    b.metric("Needed to break even", f"{needed:.1f}")
    c.metric("Growth required", f"{100 * (needed / expected - 1):.0f}%")
    chart = px.line(f, x="date", y="value", color="series",
                    labels={"value": "orders per store-night", "series": ""})
    chart.add_hline(y=needed, line_dash="dash", annotation_text="break-even")
    st.plotly_chart(chart)
    st.caption("Average of the last 28 days, which beat a weekday and a trend model when trained on "
               "weeks 1-4 and tested on weeks 5-8 (9.4% error per city per day). The low and high lines "
               "are an 80% range for a single day. December festivals are not in the data.")

with data:
    st.write(f"Raw rows: {quality['raw_rows']:,}. Clean delivered orders: {quality['clean_orders']:,}.")
    st.dataframe(pd.DataFrame(quality["issues"], columns=["Issue", "Raw rows affected", "Fix"]), hide_index=True)
    st.write("Delivered rows per city. 'Before' counts only rows that already used the standard spelling.")
    st.dataframe(pd.DataFrame(quality["cities"], columns=["City", "Before cleaning", "After cleaning"]),
                 hide_index=True)

with findings:
    st.subheader("End free night delivery, close Gurugram and Hyderabad at night, "
                 "and trial Bengaluru and Mumbai for 8 weeks")
    st.caption("These charts cover the 8 weeks since launch and do not change with the filters.")
    for image in ["chart1_waterfall.png", "chart2_breakeven.png", "chart3_novelty.png"]:
        st.image(image)
