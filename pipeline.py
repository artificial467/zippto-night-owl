"""Zippto Night Owl: cleaning + 12 questions + unit economics. Run: python pipeline.py"""
import duckdb, json, pandas as pd
cost = json.load(open('data/cost_sheet.json'))
db = duckdb.connect()
for t in ['orders','customers','stores','experiment_assignment','cost_rider_by_hour']:
    path = f'data/{t}.csv' if t != 'orders' else 'data/orders.csv*'   # .csv or .csv.gz
    db.execute(f"create table {t} as select * from read_csv('{path}', header=true" +
               (", types={'created_at':'VARCHAR'})" if t=='orders' else ")"))

# 1. IST timestamps (legacy_pos ends in Z = UTC, add 5h30), city spellings, refund id suffix
db.execute("""create table std as select
  regexp_replace(order_id,'-R$','') as order_id, customer_id, store_id, rider_id,
  case lower(trim(city)) when 'bombay' then 'Mumbai' when 'mumbai' then 'Mumbai'
       when 'blr' then 'Bengaluru' when 'bangalore' then 'Bengaluru' when 'bengaluru' then 'Bengaluru'
       when 'gurgaon' then 'Gurugram' when 'gurugram' then 'Gurugram'
       when 'hyd' then 'Hyderabad' when 'hyderabad' then 'Hyderabad' end as city,
  case when created_at like '%Z' then strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + interval 330 minute
       else strptime(created_at,'%Y-%m-%d %H:%M:%S') end as ist,
  status, gmv, discount, delivery_fee, promised_minutes, delivered_minutes, is_test
from orders""")
# 2. one row per order per status (refund rows are kept separately from the sale row)
db.execute("""create table dedup as select * from std
  qualify row_number() over (partition by order_id, status order by ist) = 1""")
# 3. drop test orders
db.execute("create table clean as select * from dedup where not is_test")
# 4. one row per delivered order, refund attached to the ORIGINAL order (its time and city)
db.execute("""create table f as
with r as (select order_id, -sum(gmv) refund from clean where status='REFUNDED' group by 1)
select c.*, coalesce(r.refund,0) refund,
  case when hour(ist) < 4 then 'night' else 'day' end as period,
  ist >= timestamp '2026-09-28' as since_launch, hour(ist) as hr,
  date_trunc('week', ist)::date as week,
  e.experiment_group as grp, k.rider_cost_per_order as rider_cost
from clean c left join r using(order_id)
left join experiment_assignment e using(customer_id)
join cost_rider_by_hour k on k.hour = hour(c.ist)
where c.status='DELIVERED'""")

q = lambda s: db.execute(s).df()
checks = {
 'raw_rows':"select count(*) from orders",
 'utc_rows':"select count(*) from orders where created_at like '%Z'",
 'exact_dup':"select count(*)-(select count(*) from (select distinct * from orders)) from orders",
 'messy_city_rows':"select count(*) from orders where city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')",
 'duplicates_removed':"select (select count(*) from std)-(select count(*) from dedup)",
 'refund_dups':"select count(*)-count(distinct order_id) from std where status='REFUNDED'",
 'dup_time_mismatch':"select count(*) from (select order_id,status from std group by all having count(distinct ist)>1)",
 'test_rows_removed':"select count(*) from dedup where is_test",
 'refund_rows_clean':"select count(*) from clean where status='REFUNDED'",
 'refund_orphans':"select count(*) from clean where status='REFUNDED' and order_id not in (select order_id from f)",
 'cancelled_clean':"select count(*) from clean where status='CANCELLED'",
 'clean_delivered':"select count(*) from f",
 'min_ist':"select min(ist)::varchar from f", 'max_ist':"select max(ist)::varchar from f",
 'night_before_launch':"select count(*) from f where period='night' and not since_launch",
 'night_in_non_night_store':"select count(*) from f join stores s using(store_id) where period='night' and not night_enabled",
}
checks = {k: db.execute(v).fetchone()[0] for k,v in checks.items()}

# store-nights since launch: every night-enabled store x every night, orders or not
db.execute(f"""create table store_nights as
select s.store_id, s.city, d::date as night, date_trunc('week',d)::date as week,
       {cost['night_store_cost_per_store_per_night_inr']} as cost
from stores s, range(timestamp '2026-09-28', (select max(ist)::date from f where period='night') + interval 1 day, interval 1 day) t(d)
where s.night_enabled""")
checks['store_nights'], checks['empty_store_nights'] = db.execute("""select count(*), count(*) filter (where not exists
 (select 1 from f where f.store_id=n.store_id and period='night' and ist::date=n.night)) from store_nights n""").fetchone()

GM, PK = cost['gross_margin_on_goods'], cost['packaging_cost_per_order']
db.execute(f"create view m as select *, {GM}*(gmv-discount)+delivery_fee as net_rev, {GM}*(gmv-discount)+delivery_fee-rider_cost-{PK} as var_margin from f")

Q = {
1:"select count(*) delivered_orders from f",
2:"select city, round(sum(gmv-refund)) net_gmv from f where since_launch group by 1 order by 2 desc",
3:"select round(100*avg((period='night')::int),2) night_share_pct from f where since_launch",
4:"select period, round(avg(gmv),2) aov from f where since_launch group by 1 order by 1",
5:"select period, round(100*avg((delivered_minutes<=promised_minutes)::int),2) on_time_pct from f where since_launch group by 1 order by 1",
6:"""select period, round((sum(var_margin) - case when period='night' then (select sum(cost) from store_nights) else 0 end)/count(*),2) cm_per_order
     from m where since_launch group by period order by 1""",
7:"""with o as (select city, sum(var_margin) v, count(*) n from m where since_launch and period='night' group by 1),
     s as (select city, sum(cost) c from store_nights group by 1)
     select city, round((v-c)/n,2) night_cm_per_order from o join s using(city) order by 2""",
8:"""with c as (select customer_id, count(*) n from f where since_launch and period='night' group by 1)
     select round(100*avg((n>=2)::int),2) night_repeat_pct, count(*) night_customers from c""",
9:"select period, round(100*sum(refund)/sum(gmv),3) refund_rate_pct from f where since_launch group by 1 order by 1",
10:"select (select count(*) from std)-(select count(*) from dedup) duplicate_rows_removed",
11:"select count(*) utc_rows from orders where created_at like '%Z'",
12:"""with u as (select e.experiment_group g, e.customer_id, count(f.order_id) n from experiment_assignment e
       left join f on f.customer_id=e.customer_id and f.since_launch and f.period='night' group by all),
     a as (select g, count(*) users, avg(n) night_orders_per_user from u group by 1)
     select g, users, round(night_orders_per_user,4) night_orders_per_user,
       round(100*(night_orders_per_user/max(night_orders_per_user) filter (where g='control') over () -1),2) lift_pct from a order by g""",
}
answers = {k: q(v) for k,v in Q.items()}
