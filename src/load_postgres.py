"""Load a fresh dedicated Postgres database and export verified aggregate tables."""
from pathlib import Path
import os, getpass, json, csv
import psycopg2
from psycopg2 import sql
ROOT=Path(__file__).resolve().parents[1]
DB='financial_fraud_analytics'
def connect(database,password):
    return psycopg2.connect(host=os.getenv('PGHOST','127.0.0.1'),port=int(os.getenv('PGPORT','5432')),
        user=os.getenv('PGUSER','postgres'),password=password,dbname=database)
def main():
    password=os.environ.get('PGPASSWORD') or getpass.getpass('PostgreSQL password: ')
    admin=connect('postgres',password)
    admin.autocommit=True
    try:
        with admin.cursor() as c:
            c.execute('SELECT 1 FROM pg_database WHERE datname=%s',(DB,))
            if not c.fetchone(): c.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(DB)))
    finally:
        admin.close()
    with connect(DB,password) as conn:
        with conn.cursor() as c:
            c.execute((ROOT/'sql/01_schema.sql').read_text(encoding='utf-8'))
            c.execute('SELECT COUNT(*) FROM fact_transactions')
            existing=c.fetchone()[0]
            expected=json.loads((ROOT/'outputs/data_quality.json').read_text(encoding='utf-8'))['valid_rows']
            if existing > expected: raise ValueError('Existing database has more rows than source; inspect before proceeding.')
            if existing == expected:
                print(f'Database already contains {existing:,} rows; no duplicate load performed.')
            else:
                c.execute('CREATE TEMP TABLE stg_transactions(transaction_id BIGINT,step SMALLINT,transaction_type TEXT,amount NUMERIC(15,2),is_fraud SMALLINT,is_flagged_fraud SMALLINT) ON COMMIT DROP')
                with (ROOT/'data/transactions_clean.csv').open('r',encoding='utf-8') as f:
                    c.copy_expert('COPY stg_transactions FROM STDIN WITH CSV HEADER', f)
                print('Staged CSV; inserting validated fact rows',flush=True)
                c.execute('INSERT INTO fact_transactions SELECT s.transaction_id,s.step,t.type_id,s.amount,s.is_fraud,s.is_flagged_fraud FROM stg_transactions s JOIN dim_transaction_type t USING(transaction_type) ON CONFLICT (transaction_id) DO NOTHING')
                print(f'Inserted {c.rowcount:,} fact rows',flush=True)
                c.execute('CREATE INDEX IF NOT EXISTS ix_fact_step_type ON fact_transactions(step,type_id)')
                c.execute('CREATE INDEX IF NOT EXISTS ix_fact_fraud ON fact_transactions(transaction_id) WHERE is_fraud=1')
                c.execute('ANALYZE fact_transactions')
            c.execute((ROOT/'sql/02_views.sql').read_text(encoding='utf-8'))
            c.execute('SELECT * FROM v_fraud_kpis')
            row=c.fetchone(); cols=[d.name for d in c.description]
            k=dict(zip(cols,row))
            q=json.loads((ROOT/'outputs/data_quality.json').read_text(encoding='utf-8'))
            assert k['total_transactions']==q['valid_rows']
            assert k['fraud_transactions']==q['fraud_rows']
            assert int(k['total_amount']*100)==q['total_amount_cents']
            assert int(k['fraud_amount']*100)==q['fraud_amount_cents']
            assert k['flagged_transactions']==q['flagged_rows']
            print('SQL totals match Python source totals',flush=True)
            with (ROOT/'outputs/kpis.json').open('w',encoding='utf-8') as f: json.dump(k,f,default=str,indent=2)
            for table,query in [('fraud_cube','SELECT * FROM v_fraud_cube ORDER BY step,transaction_type,is_fraud,is_flagged_fraud'),
                 ('fraud_kpis','SELECT * FROM v_fraud_kpis')]:
                with (ROOT/'outputs'/f'{table}.csv').open('w',encoding='utf-8',newline='') as f:
                    c.copy_expert(f'COPY ({query}) TO STDOUT WITH CSV HEADER',f)
            queries='\n'.join(line for line in (ROOT/'sql/03_analysis.sql').read_text(encoding='utf-8').splitlines() if not line.strip().startswith('--'))
            for i,qry in enumerate(filter(str.strip,queries.split(';')),1):
                c.execute(qry)
                with (ROOT/'outputs'/f'analysis_{i:02d}.csv').open('w',encoding='utf-8',newline='') as f:
                    w=csv.writer(f);w.writerow([d.name for d in c.description]);w.writerows(c.fetchall())
    print('PostgreSQL load and analytics exports completed.')
if __name__=='__main__':main()

