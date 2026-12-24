# Financial Fraud Analytics | PaySim
**End-to-end transaction analytics and risk-monitoring portfolio case study**

## Business question
How can a fraud analytics team determine where simulated fraud is concentrated, quantify transaction exposure, and assess how effectively the existing flag identifies labeled fraudulent transactions?

This project analyzes the full PaySim mobile-money simulation dataset. It is an educational analytics project, not a production fraud detection system, real customer dataset, or trained prediction model.

## Results
| Metric | Value |
|---|---:|
| Total transactions | 6,362,620 |
| Fraud-labeled transactions | 8,213 |
| Fraud rate | 0.1291% |
| Total transaction value | 1,144,392,944,759.77 |
| Fraud-labeled transaction value | 12,056,415,427.84 |
| Existing flag precision | 100.00% |
| Existing flag recall | 0.19% |

Amounts are in the dataset's unspecified local currency units. Fraud-labeled transaction value is exposure, not actual realized loss.

### Findings
- **TRANSFER** has the highest observed fraud incidence, 0.7688% (4,097 labeled transactions).
- **CASH-OUT** has 4,116 labeled transactions (0.1840% of its volume), slightly more than TRANSFER.
- The existing simulation flag identifies 16 of 8,213 fraudulent labels, leaving 8,197 unflagged. Precision alone is misleading because recall is extremely low.
- Investigate TRANSFER and CASH-OUT separately, comparing rates and exposure rather than treating transaction counts as rates. Evaluate any proposed rules on out-of-time data, with costs of false positives and false negatives defined by the business.

- The final relative simulation day has 272 transactions, all fraud-labeled; its 100% rate is a small-denominator simulation artifact, not evidence of real-world risk escalation. The dashboard shows daily counts and rate/volume in hover tooltips.

## Technology
Python (Pandas, NumPy, Matplotlib, Seaborn), PostgreSQL, SQL (CTE, JOIN, aggregation, views, window functions), Power BI Desktop, Power Query (M), DAX, VS Code, Git.

## Architecture
```mermaid
flowchart LR
 A[PaySim Kaggle ZIP] --> B[Chunked Python validation]
 B --> C[Clean fact CSV]
 C --> D[(PostgreSQL fact + dimension)]
 D --> E[SQL fraud cube and KPI views]
 E --> F[SQL investigation CSVs]
 E --> G[Power BI semantic model]
 G --> H[Interactive dashboard]
```

The fact table preserves the source row number as its identifier; identical-looking transactions are not presumed to be duplicates. Source categories with underscores are normalized to hyphens. The four balance columns are excluded to avoid leakage, and simulated customer IDs are not needed for this aggregate analysis. The database uses NUMERIC currency columns and Python checks exact cents.

## Dashboard
Open `powerbi/report/Fraud Intelligence.pbix` in Power BI Desktop to view the saved offline report immediately. For source-controlled editing, open `powerbi/report/Fraud Intelligence.pbip`; refresh if its ignored model cache is absent. The first page is an executive overview with four KPI cards, simulated-day and hour trends, category comparison, transaction-type filtering and flag precision/recall. The compact SQL-derived summary is embedded in the Power Query import so the report is portable with no database credentials.

![Power BI dashboard](outputs/powerbi_dashboard.png)

![Exploratory analysis](outputs/eda.png)

## Repository structure
```
data/                          # locally downloaded source ZIP and cleaned CSV (Git ignored)
src/prepare.py                 # Chunked validation, normalization, quality log
src/load_postgres.py           # Credential-prompted Postgres ETL / reconciliation / exports
src/eda.py                     # Python exploratory plots and independent cube checks
src/build_powerbi.py           # Rebuild portable report model and visuals from SQL exports
sql/01_schema.sql              # Fact and type dimension tables, constraints
sql/02_views.sql               # KPI and hourly/type cube views
sql/03_analysis.sql            # Eight investigation queries
outputs/                       # Verified metrics, SQL result CSVs, EDA
powerbi/measures.dax           # DAX KPI definitions
powerbi/fraud_theme.json       # Theme for reuse
powerbi/report/                # Power BI project (PBIP), semantic model, report definitions
```

## How to run on Windows
1. Install Python 3.10+, PostgreSQL and free Power BI Desktop. Open this folder in VS Code.
2. Download the public [PaySim dataset](https://www.kaggle.com/datasets/ealaxi/paysim1) as `data/paysim.zip`. Do not rename the CSV inside the archive.
3. In a PowerShell terminal in the repository root:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/prepare.py
$env:PGHOST = "127.0.0.1"
$env:PGPORT = "5432"
$env:PGUSER = "postgres"
python src/load_postgres.py
python src/eda.py
```
   Enter your PostgreSQL password when prompted. Do not put it in a script. The loader creates the dedicated `financial_fraud_analytics` database, adds missing source-row IDs only, and reconciles SQL with Python totals. It refuses inconsistent totals rather than silently publishing stale figures. On an existing database with a different source/version, use a new dedicated database after reviewing the differences.
4. Open the report project in Power BI Desktop. If refreshing the data snapshot after a different SQL export, close Power BI first and run `python src/build_powerbi.py`, then reopen and refresh. For direct database refresh instead, use Get Data > PostgreSQL, server `localhost:5432`, database `financial_fraud_analytics`, import the view `v_fraud_cube`, and use the measures in `powerbi/measures.dax`. The shipped report uses a snapshot, not a live database connection.
5. The included `.pbix` was saved locally with its imported data. No online account is necessary.

## Data dictionary
| Field | Meaning |
|---|---|
| transaction_id | Sequential source row identifier, not a real account ID |
| step | Simulated hour index (1–744) |
| transaction_type | CASH-IN, CASH-OUT, DEBIT, PAYMENT or TRANSFER |
| amount | Transaction amount, local currency units |
| is_fraud | Simulated ground truth label (0/1) |
| is_flagged_fraud | Existing simulator flag (0/1) |
| simulation_day / simulation_hour | Relative day and hour derived from step; not calendar dates |
| transaction_count / transaction_amount | Additive count and amount at the aggregate cube grain |

## Data source and attribution
[PaySim — Synthetic Financial Datasets For Fraud Detection](https://www.kaggle.com/datasets/ealaxi/paysim1), Edgar A. Lopez-Rojas, Kaggle, **CC BY-SA 4.0**. E. A. Lopez-Rojas, A. Elmir and S. Axelsson, “PaySim: A financial mobile money simulator for fraud detection,” EMSS 2016. Data and data-derived exports/model snapshot retain the [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) attribution and share-alike terms. Changes: columns selected, category normalization, validation, SQL aggregation. Raw and clean CSVs are excluded from Git due to size; no real bank records are included.

## Limitations and next steps
PaySim is synthetic, one simulation period, and its fraud labels and existing flag behavior are specific to the simulator. No balance leakage, prediction claims or actual loss estimates are made. A future extension could evaluate a separately trained baseline with time-aware splits, precision-recall, and a documented operational cost model.


