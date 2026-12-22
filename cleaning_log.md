# Cleaning log: Zippto orders

Raw: 340,249 rows, 15 columns. Cleaned: 316,981 delivered orders.

| # | Issue | Rows affected | Fix | Effect |
|---|---|---|---|---|
| 1 | UTC timestamps (all `legacy_pos` rows) | 102,224 | Add 5h30m | Night share since launch 13.73% -> 16.89% |
| 2 | City spellings (13 raw forms) | 102,359 | Map to 4 cities | City totals become correct |
| 3 | Duplicate (order_id, status) | 3,702 (3,477 delivered) | Keep one | Delivered 321,328 -> 317,851 |
| 4 | Test orders (C_TEST_QA, GMV 1) | 917 raw, 900 after dedup (870 delivered) | Drop | Delivered 317,851 -> 316,981 |
| 5 | Refunds as negative "-R" rows | 10,005 | Attach to the parent order | Refunds take the order's time, not their own (6 h later) |
| 6 | Cancelled orders | 8,661 | Exclude | Not delivered |

Checked, no fix needed: missing days (none in 112), unknown store/rider/customer ids, city vs store/rider/customer
mismatch, orders before signup, discount above GMV, delivered orders without delivery minutes, store-nights with no orders.

Kept as is: large GMV values (maximum 4,088), delivery times of 4 to 27 minutes.

Assumptions: cancelled orders carry no rider cost; refunds are deducted in full from contribution margin.
