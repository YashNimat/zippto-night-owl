# Zippto Night Owl: are late-night orders making or losing money?

Zippto, a 10-minute grocery app, started midnight-to-4 AM delivery in 4 cities on 28 September 2026 and waived the delivery fee for a random half of users. This project asks whether night delivery should continue.

**Answer:** night orders lost **Rs 10.11 lakh** in 8 weeks (**-Rs 34.44 per order**), while day orders earned +Rs 86.76 per order.

These figures also deduct refunds. On the cost sheet definition (no refund deduction) night is **-Rs 21.52** and day **+Rs 97.17** per order, a Rs 6.32 lakh night loss. Then the recommended plan is **+Rs 0.69 lakh** instead of -Rs 1.73 lakh, and Bengaluru breaks even while Mumbai is level.

| Link | What you get |
|---|---|
| [Live dashboard](https://zippto-night-owl-grzgoantj7aegaxj8qy87u.streamlit.app/) | Filters, drill-down, experiment, break-even simulator |
| [Report (PDF)](report.pdf) | CFO memo, 12 answers with queries, analysis |

## Recommendation
1. End free night delivery now.
2. Close night delivery in Gurugram and Hyderabad.
3. Trial Bengaluru and Mumbai for 8 more weeks, and close any city still below break-even.

| Option | Night margin per 8 weeks |
|---|---|
| Change nothing | -Rs 10.11 lakh |
| End free delivery only | -Rs 7.23 lakh |
| Recommended plan | -Rs 1.73 lakh |
| Close all nights | Rs 0 |

Closing everything gives the best short-term number. The trial is a judgment call to test whether the two strongest cities can grow. The options other than "change nothing" are estimates.

## Key findings
- **Store cost is the main problem.** A night order earns Rs 35.79 before store cost, but its share of store cost is Rs 70.23.
- **Volume is too low.** Stores averaged 32.7 night orders a night; about 64 were needed.
- **Free delivery raised orders but cut margin.** Night orders per user rose 14.85%, while night margin per user before store cost fell Rs 13.64 (95% CI 11.90 to 15.38).
- **The boost did not last.** The weekly lift fell from 36.6% in week 1 to about zero in week 8.
- **No city breaks even after refunds**, even among users who paid the fee. Gurugram and Hyderabad are furthest away.

![Where the money goes](chart1_waterfall.png)
![Break-even by city](chart2_breakeven.png)
![Free delivery over time](chart3_novelty.png)

## 4-week forecast
If every user pays the fee, no city is forecast to reach break-even on an average night between 23 November and 20 December. A 28-day average had 9.4% error per city per day in a backtest, lower than weekday or trend models. December festivals are not in the data.

![Forecast by city](chart4_forecast.png)

## The data
About 340,000 raw order rows over 16 weeks (3 August to 22 November 2026), with customers, stores, riders, experiment assignment and a cost sheet. The raw files are not stored here. [Download the dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip).

### Cleaning
| Issue | Raw rows | Fix |
|---|---|---|
| Timestamps in UTC | 102,224 | Add 5h30m |
| Non-standard city spellings | 102,359 | Map to 4 cities |
| Duplicate order_id and status | 3,702 | Keep one |
| Test orders | 917 | Remove |
| Refunds as negative rows | 10,128 | Attach to the parent order |
| Cancelled orders | 8,793 | Exclude |

Result: **316,981 delivered orders**. Fixing the time zone alone moves the night share since launch from 13.73% to 16.89%. See [cleaning_log.md](cleaning_log.md).

## How margin is calculated
`22% x (GMV - discount) + delivery fee - refunds - rider cost - Rs 7 packaging - night store cost`

- Rider cost depends on the hour (Rs 58 at night).
- A night store costs Rs 2,300 per night, shared across that night's orders.

## Run it yourself
You need Python and Git. Clone the repository, then unzip the dataset's CSV files into the same folder.

```bash
git clone https://github.com/YashNimat/zippto-night-owl.git
cd zippto-night-owl
python -m pip install -r requirements.txt
python clean.py            # run first: writes orders_clean.csv
python run_queries.py      # the 12 answers in SQL
python experiment.py       # free delivery against control
python economics.py        # margin by hour, city and store
python challenge.py        # tests that try to break the conclusion
python charts.py           # charts and recommendation figures
python build_data.py       # data files for the dashboard
python forecast.py         # 4-week night demand forecast
python -m streamlit run app.py
```

## Dashboard guide
| Tab | What it shows |
|---|---|
| Overview | Orders, GMV, AOV, margin per order, repeat rate, on-time % |
| Drill-down | City, then store, then date or hour |
| Experiment | Free delivery against control, by week |
| What if? | Change costs, commission and closed cities to test the decision |
| Forecast | Next 4 weeks of night demand against break-even, by city |
| Data quality | Issues found and rows affected |
| Findings | The three charts and the recommendation |

## Project files
| File | Purpose |
|---|---|
| clean.py, cleaning_log.md | Cleaning code and log |
| queries.sql, run_queries.py, answers.md | The 12 business questions |
| experiment.py | Experiment readout |
| economics.py | Unit economics |
| challenge.py | Stress tests of the conclusion |
| forecast.py | 4-week night demand forecast and backtest |
| charts.py, recommendation.md | Charts and decision |
| app.py, build_data.py | Streamlit dashboard |
| dashboard_* | Small processed files the dashboard reads |
| ai_log.md | How AI was used and checked |

## Limitations
- The experiment tests the delivery fee only. Nobody was denied night access, so its effect on loyalty is not proven.
- Eight weeks is a short period.
- The plan assumes closing a store at night saves its full night cost.
- On-time % is not like for like: the promise is 15 minutes at night and 10 by day.
- Counting day orders too, ending free delivery may gain about Rs 1.85 lakh rather than Rs 2.88 lakh.

## Tools
Python (pandas, NumPy, SciPy, matplotlib), SQLite, Streamlit and Plotly. An AI assistant (Claude) wrote most of the code and drafts; see [ai_log.md](ai_log.md).

**Author:** Yash
