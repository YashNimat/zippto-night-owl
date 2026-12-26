# AI-use log

Tool: Claude (AI assistant).

| Task | What AI did | How it was checked |
|---|---|---|
| Cleaning | Found issues and wrote clean.py | Counts repeated with a separate SQL query |
| 12 questions | Wrote the queries | Compared SQL with pandas |
| Experiment and economics | Wrote the tests | Randomisation checks, confidence intervals, challenge.py |
| Dashboard | Wrote app.py and the simulator | Headline numbers tested against the 12 answers |
| Report | Drafted it | Figures taken from a fresh run of the scripts |

## Where AI was wrong
1. The first refund join matched none of the 10,005 refunds, because refund IDs end in "-R". Removing the suffix fixed it.
2. It said the free-delivery lift had "faded completely". That rested on week 8 alone (95% interval -7.5% to +7.4%), so the wording was changed.
3. The recommendation first counted only night margin for ending free delivery (Rs 2.88 lakh). Including day orders, the experiment implies about Rs 1.85 lakh. The report shows both.

4. It advised deducting refunds in the headline margin, but the cost sheet defines net revenue without them. Q6 and Q7 now follow the cost sheet, and both views are shown.

## Where the decision was human
- Deduct refunds in full.
- Recommend an 8-week trial instead of closing all nights.
