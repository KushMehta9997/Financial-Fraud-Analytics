"""Independent SQL cube reconciliation and a compact portfolio EDA figure."""
from pathlib import Path
import json
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
ROOT=Path(__file__).resolve().parents[1]
d=pd.read_csv(ROOT/'outputs/fraud_cube.csv')
d['fraud_count']=d.transaction_count*d.is_fraud
d['fraud_value']=d.transaction_amount*d.is_fraud
k=json.loads((ROOT/'outputs/kpis.json').read_text())
assert int(d.transaction_count.sum())==int(k['total_transactions'])
assert int(d.fraud_count.sum())==int(k['fraud_transactions'])
assert abs(d.fraud_value.sum()-float(k['fraud_amount']))<0.01
cat=d.groupby('transaction_type').agg(tx=('transaction_count','sum'),fraud=('fraud_count','sum'),value=('fraud_value','sum'))
cat['rate']=100*cat.fraud/cat.tx
day=d.groupby('simulation_day').agg(tx=('transaction_count','sum'),fraud=('fraud_count','sum'))
day['rate']=100*day.fraud/day.tx
hour=d.groupby('simulation_hour').agg(fraud=('fraud_count','sum'))
sns.set_theme(style='whitegrid',font='DejaVu Sans')
fig,ax=plt.subplots(2,2,figsize=(14,8),layout='constrained',facecolor='#F2F5F8')
fig.suptitle('FRAUD INTELLIGENCE  |  PaySim analytics',fontsize=20,fontweight='bold',color='#183044')
ax[0,0].plot(day.index,day.rate,color='#137E87',linewidth=2);ax[0,0].set(title='Fraud rate by simulation day',xlabel='Simulation day',ylabel='Fraud rate (%)')
c=cat.sort_values('rate');ax[0,1].barh(c.index,c.rate,color='#E96B61');ax[0,1].set(title='Fraud incidence by transaction type',xlabel='Fraud rate (%)')
c=cat.sort_values('value');ax[1,0].barh(c.index,c.value/1e9,color='#137E87');ax[1,0].set(title='Labeled fraud transaction value',xlabel='Billions (local currency units)')
ax[1,1].bar(hour.index,hour.fraud,color='#2B4B70');ax[1,1].set(title='Fraud labels by simulated hour',xlabel='Hour index',ylabel='Labeled transactions')
for a in ax.flat:a.spines[['top','right']].set_visible(False)
fig.savefig(ROOT/'outputs/eda.png',dpi=160);plt.close(fig)
print('SQL cube reconciles with KPIs; EDA exported.')

