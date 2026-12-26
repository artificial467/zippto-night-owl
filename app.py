import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')

@st.cache_data
def load():
    d = pd.read_csv('data/dashboard.csv.gz', parse_dates=['date'])
    for c in ['week','city','store','hour_band','experiment_group']: d[c] = d[c].astype(str).astype('category')
    return d
d = load()
st.title('Zippto Night Owl: do late-night orders make money?')
since = st.sidebar.checkbox('Since night launch only (28 Sep)', True)
if since: d = d[d.date >= '2026-09-28']
for label, col in [('City','city'),('Hour band','hour_band'),('Week','week'),('Experiment group','experiment_group')]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()))
    if pick: d = d[d[col].isin(pick)]
if d.empty: st.warning('No orders match these filters.'); st.stop()

def kpis(g):
    return dict(orders=len(g), gmv=g.gmv.sum(), aov=g.gmv.mean(), margin_per_order=g.margin.mean(),
                repeat_rate=100*(g.customer.value_counts()>=2).mean(), on_time=100*g.on_time.mean())
k = kpis(d)
for col, (name, val) in zip(st.columns(6), [('Orders',f"{k['orders']:,}"),('GMV',f"₹{k['gmv']/1e7:.2f} Cr"),('AOV',f"₹{k['aov']:.0f}"),
        ('Margin / order',f"₹{k['margin_per_order']:.1f}"),('Repeat rate',f"{k['repeat_rate']:.1f}%"),('On-time',f"{k['on_time']:.1f}%")]):
    col.metric(name, val)
st.caption('Margin = 22% of (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost (spread over each store-week’s night orders). Repeat rate = customers with 2+ orders in the current selection.')

metric = st.selectbox('Metric', list(k), index=3)
def table(by): return pd.DataFrame([{by: key, **kpis(g)} for key, g in d.groupby(by, observed=True)]).set_index(by)
a, b = st.columns(2)
a.subheader('By week'); a.line_chart(table('week')[metric])
b.subheader('By hour'); b.bar_chart(table('hour')[metric])

st.subheader('Drill down: city → store → hour')
city = st.selectbox('City', ['All'] + sorted(d.city.astype(str).unique()))
if city == 'All': st.dataframe(table('city').round(1))
else:
    d = d[d.city == city]
    store = st.selectbox('Store', ['All'] + sorted(d.store.astype(str).unique()))
    if store == 'All': st.dataframe(table('store').round(1))
    else:
        d = d[d.store == store]; st.dataframe(table('hour').round(1))
