# Recommendation

**End free night delivery now, close nights in Gurugram and Hyderabad, and run Bengaluru and Mumbai as an 8-week trial with a stop rule.**

![Store cost](chart1_waterfall.png)
![Break-even](chart2_breakeven.png)
![Free delivery](chart3_novelty.png)

## Expected impact (night margin per 8 weeks)

| Option | Result | Better than today by | Label |
|---|---|---|---|
| Today | -Rs 10.11 lakh | - | Proven |
| End free delivery only | -Rs 7.23 lakh | Rs 2.88 lakh | Likely |
| Recommended plan | -Rs 1.73 lakh | Rs 8.38 lakh | Likely |
| Close all nights | Rs 0 | Rs 10.11 lakh | Likely |

Closing all nights gives the best short-term number. The trial costs about Rs 1.73 lakh per 8 weeks to learn whether
night demand grows enough in the two strongest cities.

The table above deducts refunds. On the cost sheet definition (no refunds) the figures are: today -Rs 6.32 lakh, end free delivery -Rs 3.68 lakh, recommended plan +Rs 0.69 lakh, close all Rs 0.

## Assumptions
- Store night cost of Rs 2,300 is fully saved when a store closes at night.
- Users who lose free delivery behave like those who always paid.
- No one-time closing cost, and no night orders move to daytime.

## Cost and risk
- Night users in closed cities (3,143) may order less by day or leave. Their day margin was Rs 8.92 lakh in 8 weeks;
  about 62% of it would have to disappear to cancel the closure gain.
- Removing free delivery may annoy the users who had it.
- Bengaluru needs 13% more night orders per store and Mumbai 24%. Fee-paying demand has been roughly flat, so the trial may fail.

## How to measure it
- Weekly: night orders per store-night (target about 48 in Bengaluru, 46 in Mumbai) and night margin per order.
- Halo check: day orders of night users in closed cities against those in kept cities, before and after.
- Guardrails: on-time %, refund rate, share of users still ordering.
- Stop rule: after 8 weeks, close any city still below its break-even orders.
