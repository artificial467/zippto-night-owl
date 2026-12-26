# The 12 answers
Tables `f`, `m`, `std`, `dedup`, `store_nights` are built in `pipeline.py`.

## Q1
```sql
select count(*) delivered_orders from f
```
|   delivered_orders |
|-------------------:|
|             316981 |

## Q2
```sql
select city, round(sum(gmv-refund)) net_gmv from f where since_launch group by 1 order by 2 desc
```
| city      |     net_gmv |
|:----------|------------:|
| Bengaluru | 3.21238e+07 |
| Mumbai    | 2.9164e+07  |
| Gurugram  | 1.70174e+07 |
| Hyderabad | 1.68159e+07 |

## Q3
```sql
select round(100*avg((period='night')::int),2) night_share_pct from f where since_launch
```
|   night_share_pct |
|------------------:|
|             16.89 |

## Q4
```sql
select period, round(avg(gmv),2) aov from f where since_launch group by 1 order by 1
```
| period   |    aov |
|:---------|-------:|
| day      | 575.3  |
| night    | 475.08 |

## Q5
```sql
select period, round(100*avg((delivered_minutes<=promised_minutes)::int),2) on_time_pct from f where since_launch group by 1 order by 1
```
| period   |   on_time_pct |
|:---------|--------------:|
| day      |         66.58 |
| night    |         80.31 |

## Q6
```sql
select period, round((sum(var_margin) - case when period='night' then (select sum(cost) from store_nights) else 0 end)/count(*),2) cm_per_order
     from m where since_launch group by period order by 1
```
| period   |   cm_per_order |
|:---------|---------------:|
| day      |          97.17 |
| night    |         -21.52 |

## Q7
```sql
with o as (select city, sum(var_margin) v, count(*) n from m where since_launch and period='night' group by 1),
     s as (select city, sum(cost) c from store_nights group by 1)
     select city, round((v-c)/n,2) night_cm_per_order from o join s using(city) order by 2
```
| city      |   night_cm_per_order |
|:----------|---------------------:|
| Hyderabad |               -52.14 |
| Gurugram  |               -50.65 |
| Mumbai    |                -9.41 |
| Bengaluru |                -1.77 |

## Q8
```sql
with c as (select customer_id, count(*) n from f where since_launch and period='night' group by 1)
     select round(100*avg((n>=2)::int),2) night_repeat_pct, count(*) night_customers from c
```
|   night_repeat_pct |   night_customers |
|-------------------:|------------------:|
|              85.72 |              8968 |

## Q9
```sql
select period, round(100*sum(refund)/sum(gmv),3) refund_rate_pct from f where since_launch group by 1 order by 1
```
| period   |   refund_rate_pct |
|:---------|------------------:|
| day      |             1.81  |
| night    |             2.719 |

## Q10
```sql
select (select count(*) from std)-(select count(*) from dedup) duplicate_rows_removed
```
|   duplicate_rows_removed |
|-------------------------:|
|                     3702 |

## Q11
```sql
select count(*) utc_rows from orders where created_at like '%Z'
```
|   utc_rows |
|-----------:|
|     102224 |

## Q12
```sql
with u as (select e.experiment_group g, e.customer_id, count(f.order_id) n from experiment_assignment e
       left join f on f.customer_id=e.customer_id and f.since_launch and f.period='night' group by all),
     a as (select g, count(*) users, avg(n) night_orders_per_user from u group by 1)
     select g, users, round(night_orders_per_user,4) night_orders_per_user,
       round(100*(night_orders_per_user/max(night_orders_per_user) filter (where g='control') over () -1),2) lift_pct from a order by g
```
| g             |   users |   night_orders_per_user |   lift_pct |
|:--------------|--------:|------------------------:|-----------:|
| control       |   20902 |                  0.6501 |       0    |
| free_delivery |   21098 |                  0.7467 |      14.85 |
