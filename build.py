"""Writes dashboard data (store cost allocated per store-week) and result tables."""
import pandas as pd
from pipeline import db, q, answers, Q, checks
db.execute("""create table alloc as with c as (select store_id, week, sum(cost) c from store_nights group by all),
 n as (select store_id, week, count(*) n from f where period='night' and since_launch group by all)
 select store_id, week, c/n per_order from c join n using(store_id,week)""")
db.execute("""create table dash as select ist::date date, m.week, city, store_id store, hr as "hour",
 case when hr<4 then '00-04 Night' when hr<11 then '04-11 Morning' when hr<17 then '11-17 Afternoon'
      when hr<22 then '17-22 Evening' else '22-24 Late' end hour_band,
 grp experiment_group, substr(customer_id,2)::int customer, gmv, refund,
 round(var_margin - coalesce(case when hr<4 then a.per_order end,0),2) margin,
 (delivered_minutes<=promised_minutes)::int on_time
 from m left join alloc a using(store_id,week)""")
db.execute("copy dash to 'data/dashboard.csv.gz' (header, compression gzip)")
band = q("select city, hour_band, count(*) orders, round(avg(gmv),1) aov, round(avg(margin),1) margin_per_order from dash where date>='2026-09-28' group by all order by all")
band.to_csv('outputs/unit_economics_city_hourband.csv', index=False)
with open('outputs/answers.md','w') as fh:
    fh.write('# The 12 answers\nTables `f`, `m`, `std`, `dedup`, `store_nights` are built in `pipeline.py`.\n')
    for k,sql in Q.items():
        fh.write(f"\n## Q{k}\n```sql\n{sql}\n```\n{answers[k].to_markdown(index=False)}\n")
