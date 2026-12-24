"""Read PaySim Kaggle archive in chunks, validate data and preserve source-row identity."""
from pathlib import Path
import zipfile, json, hashlib
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'; OUT=ROOT/'outputs'
COLUMNS=['step','type','amount','isFraud','isFlaggedFraud']
TYPES={'CASH-IN','CASH-OUT','DEBIT','PAYMENT','TRANSFER'}

def main():
    archive=DATA/'paysim.zip'
    if not archive.is_file(): raise FileNotFoundError('Download ealaxi/paysim1 into data/paysim.zip (see README).')
    output=DATA/'transactions_clean.csv'; temp=output.with_suffix('.tmp')
    sha=hashlib.sha256()
    with archive.open('rb') as source:
        for b in iter(lambda:source.read(1024*1024),b''): sha.update(b)
    raw_rows=valid_rows=fraud_rows=flagged_rows=amount_cents=fraud_cents=0
    with zipfile.ZipFile(archive) as z:
        csvs=[s for s in z.namelist() if s.lower().endswith('.csv') and not s.endswith('/')]
        if len(csvs)!=1: raise ValueError(f'Expected one CSV, got {csvs}')
        with z.open(csvs[0]) as f, temp.open('w',encoding='utf-8',newline='') as dest:
            for d in pd.read_csv(f,usecols=COLUMNS,chunksize=250000):
                n=len(d)
                d.insert(0,'transaction_id',range(raw_rows+1,raw_rows+n+1))
                raw_rows += n
                d=d.rename(columns={'type':'transaction_type','isFraud':'is_fraud','isFlaggedFraud':'is_flagged_fraud'})
                d.transaction_type=d.transaction_type.str.replace('_','-',regex=False)
                for col in ['step','amount','is_fraud','is_flagged_fraud']:
                    d[col]=pd.to_numeric(d[col],errors='coerce')
                valid=(d.step.ge(1)&d.step.le(744)&d.step.mod(1).eq(0)&d.transaction_type.isin(TYPES)&
                       d.amount.ge(0)&d.amount.notna()&d.amount.lt(10**12)&d.is_fraud.isin([0,1])&d.is_flagged_fraud.isin([0,1]))
                d=d.loc[valid].copy()
                d['amount']=d.amount.round(2)
                cents=(d.amount*100).round().astype('int64')
                valid_rows+=len(d); fraud_rows+=int(d.is_fraud.sum()); flagged_rows+=int(d.is_flagged_fraud.sum())
                amount_cents+=int(cents.sum()); fraud_cents+=int((cents*d.is_fraud).sum())
                d=d[['transaction_id','step','transaction_type','amount','is_fraud','is_flagged_fraud']]
                for c in ['step','is_fraud','is_flagged_fraud']: d[c]=d[c].astype(int)
                d.to_csv(dest,index=False,header=(raw_rows==n),float_format='%.2f')
                print(f'Processed {raw_rows:,} source transactions',flush=True)
    temp.replace(output)
    result={'source':'https://www.kaggle.com/datasets/ealaxi/paysim1','sha256':sha.hexdigest(),
      'raw_rows':raw_rows,'valid_rows':valid_rows,'rejected_rows':raw_rows-valid_rows,'fraud_rows':fraud_rows,
      'flagged_rows':flagged_rows,'total_amount_cents':amount_cents,'fraud_amount_cents':fraud_cents}
    (OUT/'data_quality.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()

