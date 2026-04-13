# FBA Valuation MVP

Streamlit app for Amazon FBA business valuation — multi-account, report history, SKU cost sheet, and AI bank statement analysis.

---

## Quick start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

Opens at http://localhost:8501

---

## Features

| Tab | What it does |
|-----|-------------|
| Dashboard | Overview of all accounts, latest valuations, trend chart |
| New Report | Enter all valuation inputs, auto-fills FBA value from SKU sheet, saves snapshot |
| History | Full report history with delta between runs, trend chart |
| SKU Costs | Per-account landing cost database, bulk CSV import |
| Bank Analyser | Upload CSV/PDF or paste transactions, AI categorises and flags misc spend |

---

## Data storage

All data is saved locally in a `data/accounts.json` file next to `app.py`.  
No database setup needed for the MVP.

---

## Bank Analyser

The bank analyser uses the Anthropic API. You enter your API key in the app (it is never stored — session only).

Get a key at: https://console.anthropic.com

---

## SKU CSV import format

Your CSV must have these columns:

```
asin, description, landing_cost, qty
```

Example:
```csv
asin,description,landing_cost,qty
B0050IDM48,Kong Treat Liver Pk2,11.11,66
B0FNW4WX81,3in1 Kids Shampoo Pk2,2.49,43
```

---

## Deploying to the cloud (when ready)

- Push to GitHub
- Connect repo to [Streamlit Community Cloud](https://streamlit.io/cloud) — free hosting
- Or deploy to any server with `streamlit run app.py --server.port 8501`
