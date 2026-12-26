from pipeline import *
print(checks)
for k,v in answers.items(): print('Q',k,v.to_dict('records'))
night="(sum(var_margin))"
print(q("""select period, count(*) n, avg(gmv) gmv, avg(discount) disc, avg(net_rev) net_rev, avg(delivery_fee) fee, avg(rider_cost) rider, avg(var_margin) vm, avg(refund) ref from m where since_launch group by 1""").T)
print(q("select city, count(*)/56.0/count(distinct store_id) per_store_night, avg(var_margin) vm from m where since_launch and period='night' group by 1 order by 1"))
print(q("select hr, count(*) n, round(avg(var_margin),1) vm from m where since_launch and period='night' group by 1 order by 1"))
print(q("select week, count(*) n, avg(var_margin) vm, count(distinct customer_id) c from m where period='night' group by 1 order by 1"))
