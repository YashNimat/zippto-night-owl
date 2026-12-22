"""Run queries.sql on the cleaned data. Run clean.py first."""
import sqlite3
import pandas as pd

con = sqlite3.connect(":memory:")
for name, path in {"orders": "orders_clean.csv", "raw_orders": "orders.csv", "stores": "stores.csv",
                   "rider": "cost_rider_by_hour.csv", "assignment": "experiment_assignment.csv"}.items():
    pd.read_csv(path, low_memory=False).to_sql(name, con, index=False)
con.execute("CREATE INDEX i ON orders(customer_id)")
for block in open("queries.sql").read().split(";"):
    if block.strip():
        print(block.strip().splitlines()[0])
        for row in con.execute(block):
            print("   ", row)
