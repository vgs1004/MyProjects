# Banking Fraud and Risk Analytics Dashboard (Power BI)

**Business question:** a bank's fraud team uses several risk signals (device risk score, login
attempts, suspicious IP, transaction velocity, anomaly score). Which signals actually identify
fraud, and where should the alert threshold be set to catch the most fraud without flooding
analysts with false alarms?

## Key findings

Profiling the data first (10,000 transactions, 20 columns, 12.5% fraud, no nulls, no duplicates)
showed that only one signal separates fraud from normal transactions.

| Anomaly score band | Transactions | Fraud rate | Lift vs average (12.5%) |
|---|---:|---:|---:|
| 0.0 to 0.2 | 3,008 | 0.0% | 0.00 |
| 0.2 to 0.4 | 3,528 | 0.2% | 0.02 |
| 0.4 to 0.6 | 1,961 | 7.3% | 0.59 |
| 0.6 to 0.8 | 902 | 61.0% | 4.87 |
| 0.8 to 1.0 | 601 | 91.5% | 7.32 |

Every other signal sits between 11% and 14% fraud rate, with lift between 0.89 and 1.13:
device risk, login attempts, transaction velocity, IP flag, channel, authentication type, hour of
day, amount, and card presence. The one visible exception is **account age of 1 to 3 years**
(14.1% fraud, lift 1.13). It is a weak signal, about 1.8 standard errors above the average, so it
could be noise. It is worth monitoring, not a rule. The dashboard is therefore a **risk-rule review
and alert-threshold tool**: it tests which signals work and tunes the one that does.

## Recommended alert threshold: 0.60

| Threshold | Alerts raised | Detection rate | Alert precision | Alerts per 1,000 transactions |
|---:|---:|---:|---:|---:|
| 0.50 | 2,323 | 96.9% | 52.2% | 232 |
| 0.55 | 1,898 | 93.2% | 61.4% | 190 |
| **0.60** | **1,553** | **89.0%** | **71.7%** | **155** |
| 0.65 | 1,284 | 80.5% | 78.4% | 128 |
| 0.70 | 1,058 | 71.9% | 85.0% | 106 |

At **0.60**, the alert catches 89% of fraud (1,113 of 1,251 cases) and about 7 in 10 alerts are
real fraud. The highest F1 score is tied between 0.60 and 0.65. 0.65 is the more conservative
choice if analyst capacity is tighter. The threshold is a business decision: it trades fraud caught
against analyst workload. Full sweep: [`threshold_analysis.csv`](threshold_analysis.csv).

## Data

- **Source:** Kaggle, [Banking Fraud Detection & Risk Analytics Dataset](https://www.kaggle.com/datasets/deepeshkansotia/banking-fraud-detection-and-risk-analytics-dataset)
  by Deepesh Kansotia, MIT licence.
- **This data is synthetic.** The findings demonstrate the method (signal evaluation, threshold
  trade-off, KPI design). They are not a claim about any real bank.
- Target: `fraud_flag` (TRUE/FALSE). There is no date column, so the analysis is by hour of day,
  not by month.

## Data model (star schema)

```mermaid
erDiagram
    FactTransactions }o--|| DimChannel : payment_channel
    FactTransactions }o--|| DimAuthentication : authentication_type
    FactTransactions }o--|| DimHour : transaction_time_hour
    FactTransactions }o--|| AlertThreshold : "what-if parameter"
```

Band columns (anomaly, device risk, login attempts, velocity, amount, account age, time of day)
live on FactTransactions with sort-order columns, so charts sort logically.

## DAX measures

- **KPIs:** Total Transactions, Fraud Transactions, Fraud Rate %, Total Amount, Fraud Amount,
  Fraud Amount Share %, Avg Fraud Ticket
- **Signal evaluation:** Fraud Rate Lift (segment fraud rate divided by the overall rate)
- **Threshold simulator** (driven by the `Alert Threshold` what-if parameter): Alerts Raised,
  True Positives, False Positives, Missed Fraud, Detection Rate, Alert Precision, Fraud Amount
  Caught, Analyst Workload per 1,000 transactions

All formulas: [`BUILD_GUIDE.md`](BUILD_GUIDE.md), Part 4.

## Report pages

1. **Executive Overview:** KPI cards, fraud rate by channel, authentication and hour, slicers.
2. **Risk Signal Review:** "Only anomaly score identifies fraud." Fraud rate by anomaly band,
   and a lift chart per other signal with a reference line at 1.0.
3. **Alert Threshold Simulator:** threshold slider, detection rate, precision, missed fraud,
   workload, and the recommendation.
4. **Transaction Drill-down:** table of transactions with anomaly score at 0.8 and above;
   drill-through from any page.

## Files

| File | Purpose |
|---|---|
| `Banking Fraud and Risk Dashboard.pbix` | The report |
| `BUILD_GUIDE.md` | Power Query code, data model, DAX, and page specs |
| `scripts/verify_findings.py` | Reproduces every number above from the CSV |
| `threshold_analysis.csv` | Threshold trade-off table (written by the script) |
| `Data/banking_transactions.csv` | Source data |

To reproduce the numbers: `py scripts/verify_findings.py` from the project folder.

## Limitations

- Synthetic data, so thresholds and lift values will not transfer to a real bank without
  recalibration on real labelled outcomes.
- Lift is measured against the overall fraud rate in this dataset only.
- The anomaly score is the only signal with predictive value here. A production model would need
  features that carry signal, which this dataset does not contain.
