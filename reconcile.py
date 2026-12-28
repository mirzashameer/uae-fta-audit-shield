import sqlite3
import pandas as pd

conn = sqlite3.connect("corporate_ledger.db")
ledger = pd.read_sql_query("SELECT * FROM ledger_entries", conn)
parties = pd.read_sql_query("SELECT * FROM counterparties", conn)
bank = pd.read_sql_query("SELECT * FROM bank_settlements", conn)
conn.close()

ledger["ledger_amount"] = ledger.apply(
    lambda r: r["credit_aed"] if r["credit_aed"] > 0 else r["debit_aed"], axis=1
)

recon = (
    ledger.merge(parties, on="party_id", how="left")
    .merge(bank, on="entry_id", how="left")
)
recon["bank_amount"] = recon["settled_amount_aed"].fillna(0.0)
recon["variance_aed"] = (recon["ledger_amount"] - recon["bank_amount"]).abs()

def classify(row):
    if pd.isna(row["settlement_id"]):
        return "UNSETTLED / MISSING"
    if row["variance_aed"] == 0:
        return "MATCHED"
    return "VARIANCE_REVIEW"

recon["recon_status"] = recon.apply(classify, axis=1)

summary = (
    recon.groupby("recon_status", as_index=False)
    .agg(
        entry_count=("entry_id", "count"),
        total_ledger_aed=("ledger_amount", "sum"),
        total_bank_aed=("bank_amount", "sum"),
        total_variance_aed=("variance_aed", "sum"),
    )
    .sort_values("total_ledger_aed", ascending=False)
)

print(recon[["entry_id", "party_name", "ledger_amount", "bank_amount", "variance_aed", "recon_status"]])
print("\n--- Executive Summary ---")
print(summary.round(2))
summary.to_csv("recon_summary_pandas.csv", index=False)
