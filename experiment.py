"""Free delivery vs control (user-level, intent-to-treat) + bonus analyses."""
import numpy as np, pandas as pd
from scipy import stats
from pipeline import db, q

u = q("""with a as (
 select customer_id,
  count(*) filter (where since_launch and period='night') night_orders,
  coalesce(sum(gmv) filter (where since_launch and period='night'),0) night_gmv,
  coalesce(sum(var_margin) filter (where since_launch and period='night'),0) night_margin,
  coalesce(sum(var_margin-refund) filter (where since_launch),0) total_margin_after_refunds,
  coalesce(sum(var_margin) filter (where since_launch),0) total_margin,
  count(*) filter (where since_launch and period='day') day_orders,
  count(*) filter (where not since_launch) pre_orders,
  coalesce(sum(gmv) filter (where not since_launch),0) pre_gmv
 from m group by 1)
 select e.customer_id, e.experiment_group g, c.city, c.signup_date, a.* exclude(customer_id)
 from experiment_assignment e join customers c using(customer_id) left join a using(customer_id)""")
u = u.fillna({k:0 for k in u.columns[4:]})
u['converted'] = (u.night_orders>0).astype(float)
T, C = u[u.g=='free_delivery'], u[u.g=='control']

def row(name, t, c):
    d = t.mean()-c.mean(); se = np.sqrt(t.var()/len(t)+c.var()/len(c))
    return dict(metric=name, control=c.mean(), free=t.mean(), diff=d, ci_low=d-1.96*se, ci_high=d+1.96*se,
                lift_pct=100*d/c.mean(), p=stats.ttest_ind(t,c,equal_var=False).pvalue)
def ratio(name, num, den):   # AOV: order-weighted, delta method clustered by user
    out=[]
    for g in (C,T):
        x,y=g[num].to_numpy(),g[den].to_numpy(); r=x.sum()/y.sum()
        out.append((r, np.var(x-r*y,ddof=1)/len(x)/y.mean()**2))
    (c,vc),(t,vt)=out; d=t-c; se=np.sqrt(vc+vt)
    return dict(metric=name,control=c,free=t,diff=d,ci_low=d-1.96*se,ci_high=d+1.96*se,lift_pct=100*d/c,p=2*stats.norm.sf(abs(d/se)))

srm = stats.chisquare([len(C),len(T)]).pvalue
balance = pd.DataFrame([row('pre-launch orders/user',T.pre_orders,C.pre_orders), row('pre-launch GMV/user',T.pre_gmv,C.pre_gmv)])
city_p = stats.chi2_contingency(pd.crosstab(u.city,u.g))[1]
signup_p = stats.ks_2samp(pd.to_datetime(T.signup_date).astype('int64'), pd.to_datetime(C.signup_date).astype('int64')).pvalue
effects = pd.DataFrame([row(n,T[k],C[k]) for n,k in [('night conversion','converted'),('night orders/user','night_orders'),
   ('night margin/user (before store cost)','night_margin'),('day orders/user','day_orders'),
   ('total margin/user','total_margin'),('total margin/user after refunds','total_margin_after_refunds')]]
   + [ratio('night AOV','night_gmv','night_orders'), ratio('night margin/order','night_margin','night_orders')])

w = q("""with wk as (select distinct week from f where since_launch),
 x as (select e.customer_id, e.experiment_group g, wk.week, count(f.order_id) n from experiment_assignment e cross join wk
       left join f on f.customer_id=e.customer_id and f.week=wk.week and f.period='night' group by all)
 select week,g,avg(n) mean,var_samp(n) var,count(*) users from x group by all order by all""")
p = w.pivot(index='week',columns='g',values=['mean','var','users']).astype(float)
d = p['mean','free_delivery']-p['mean','control']
se = np.sqrt(p['var','free_delivery']/p['users','free_delivery']+p['var','control']/p['users','control'])
weekly = pd.DataFrame(dict(week=d.index.astype(str), control=p['mean','control'].values, free=p['mean','free_delivery'].values,
    lift_pct=(100*d/p['mean','control']).values, ci_low=(100*(d-1.96*se)/p['mean','control']).values, ci_high=(100*(d+1.96*se)/p['mean','control']).values))
s = stats.linregress(range(len(weekly)), weekly.lift_pct); trend=dict(slope_pts_per_week=s.slope, p=s.pvalue)

# Bonus 1: day ordering of night users vs others, before and after launch
bonus_day = u.groupby('converted')[['pre_orders','day_orders']].mean()
# Bonus 2: 4-week night demand forecast (day-of-week mean of last 4 weeks), backtested on weeks 7-8
daily = q("select ist::date d, count(*) n from f where period='night' and since_launch group by 1 order by 1").set_index('d').n
def fc(hist, days):
    dow = hist.tail(28).groupby(pd.to_datetime(hist.tail(28).index).dayofweek).mean()
    return pd.Series([dow[x.dayofweek] for x in days], index=days)
idx = pd.to_datetime(daily.index)
bt = fc(daily[:-14], idx[-14:]); mape = float(np.mean(np.abs(bt.values-daily[-14:].values)/daily[-14:].values)*100)
future = fc(daily, pd.date_range(idx[-1]+pd.Timedelta(days=1), periods=28))
forecast = future.groupby((np.arange(28)//7)+1).sum()
