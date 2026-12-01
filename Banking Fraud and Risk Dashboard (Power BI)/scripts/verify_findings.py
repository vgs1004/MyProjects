"""
Reproduces every number quoted in the README and the Power BI build guide,
using the exact band definitions from the Power Query steps. Run this before
trusting any figure on the dashboard: if Power BI disagrees with this output,
the Power Query steps have drifted.

Usage (from the project folder):
    py scripts/verify_findings.py
Writes: threshold_analysis.csv (alert threshold trade-off table)
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
df = pd.read_csv(os.path.join(HERE, "Data", "banking_transactions.csv"))
df["fraud"] = df["fraud_flag"].astype(str).str.upper().eq("TRUE").astype(int)

# --- band definitions (must match the Power Query steps in BUILD_GUIDE.md) ---
def anomaly_band(x):
    if x <= 0.2: return "0.0-0.2"
    if x <= 0.4: return "0.2-0.4"
    if x <= 0.6: return "0.4-0.6"
    if x <= 0.8: return "0.6-0.8"
    return "0.8-1.0"

def device_band(x):
    if x < 40: return "Low (0-39)"
    if x < 70: return "Medium (40-69)"
    return "High (70-100)"

def login_band(x):
    if x <= 3: return "1-3"
    if x <= 6: return "4-6"
    if x <= 9: return "7-9"
    return "10+"

def velocity_band(x):
    if x <= 25: return "0-25"
    if x <= 50: return "26-50"
    if x <= 75: return "51-75"
    return "76-100"

df["Anomaly Score Band"] = df["anomaly_score"].apply(anomaly_band)
df["Device Risk Band"] = df["device_risk_score"].apply(device_band)
df["Login Attempts Band"] = df["login_attempts"].apply(login_band)
df["Velocity Band"] = df["transaction_velocity_score"].apply(velocity_band)

overall = df["fraud"].mean()
print(f"Transactions: {len(df):,}   Fraud rate: {overall:.2%}")
print(f"Nulls: {int(df.isna().sum().sum())}   Duplicate rows: {int(df.duplicated().sum())}\n")

def lift_table(col):
    g = df.groupby(col)["fraud"].agg(["count", "mean"]).rename(columns={"mean": "fraud_rate"})
    g["lift"] = g["fraud_rate"] / overall
    return g.round(3)

print("Fraud rate and lift by anomaly band (the only strong signal):")
print(lift_table("Anomaly Score Band"), "\n")

for col in ["Device Risk Band", "Login Attempts Band", "Velocity Band",
            "payment_channel", "authentication_type", "suspicious_ip_flag"]:
    print(f"Lift by {col}:")
    print(lift_table(col)[["count", "fraud_rate", "lift"]], "\n")

# --- threshold trade-off: the numbers behind the recommended alert threshold ---
total = len(df)
total_fraud = df["fraud"].sum()
fraud_amount = df.loc[df["fraud"] == 1, "transaction_amount"].sum()
rows = []
for t in np.round(np.arange(0, 1.0001, 0.05), 2):
    alert = df["anomaly_score"] >= t
    alerts = int(alert.sum())
    tp = int((alert & (df["fraud"] == 1)).sum())
    recall = tp / total_fraud if total_fraud else 0
    precision = tp / alerts if alerts else 0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0
    rows.append({
        "threshold": t,
        "alerts_raised": alerts,
        "true_positives": tp,
        "false_positives": alerts - tp,
        "missed_fraud": int(total_fraud - tp),
        "detection_rate": round(recall, 3),
        "alert_precision": round(precision, 3),
        "f1": round(f1, 3),
        "fraud_amount_caught": round(df.loc[alert & (df["fraud"] == 1), "transaction_amount"].sum() / fraud_amount, 3),
        "alerts_per_1000": round(alerts / total * 1000, 1),
    })
sweep = pd.DataFrame(rows)
sweep.to_csv(os.path.join(HERE, "threshold_analysis.csv"), index=False)
print("Threshold trade-off (written to threshold_analysis.csv):")
print(sweep.to_string(index=False))
best = sweep.loc[sweep["f1"].idxmax()]
print(f"\nHighest F1 at threshold {best['threshold']:.2f}: "
      f"detection {best['detection_rate']:.1%}, precision {best['alert_precision']:.1%}, "
      f"{best['alerts_per_1000']:.0f} alerts per 1,000 transactions")
