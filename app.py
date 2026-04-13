import streamlit as st
import pandas as pd
import json
import os
import plotly.graph_objects as go
from datetime import datetime
from pathlib import Path

# ── page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FBA Valuation",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── simple file-based persistence (one JSON file per account) ─────────────────
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

def load_accounts():
    p = DATA_DIR / "accounts.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}

def save_accounts(accounts):
    (DATA_DIR / "accounts.json").write_text(json.dumps(accounts, indent=2))

def get_account(accounts, name):
    return accounts.setdefault(name, {"reports": [], "skus": []})

# ── helpers ───────────────────────────────────────────────────────────────────
def fmt(v):
    return f"£{float(v or 0):,.2f}"

def delta_colour(d):
    return "green" if d >= 0 else "red"

# ── load state ────────────────────────────────────────────────────────────────
accounts = load_accounts()

# ── sidebar: account management ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📦 FBA Valuation")
    st.markdown("---")

    account_names = list(accounts.keys()) or ["Default Account"]
    selected = st.selectbox("Active account", account_names)

    new_name = st.text_input("Create new account", placeholder="e.g. Scout – Elhan")
    if st.button("➕ Add account", use_container_width=True):
        if new_name and new_name not in accounts:
            accounts[new_name] = {"reports": [], "skus": []}
            save_accounts(accounts)
            st.rerun()
        elif new_name in accounts:
            st.warning("Account already exists.")

    if selected not in accounts:
        accounts[selected] = {"reports": [], "skus": []}

    acct = get_account(accounts, selected)

    st.markdown("---")
    st.caption("Navigate using the tabs above →")

# ── main tabs ─────────────────────────────────────────────────────────────────
tab_dash, tab_report, tab_history, tab_skus, tab_bank = st.tabs([
    "📊 Dashboard", "📝 New Report", "📈 History", "🏷️ SKU Costs", "🏦 Bank Analyser"
])


# ════════════════════════════════════════════════════════════════════════════
# TAB 1 — DASHBOARD
# ════════════════════════════════════════════════════════════════════════════
with tab_dash:
    st.subheader(f"Dashboard — {selected}")

    reports = acct.get("reports", [])

    if not reports:
        st.info("No reports yet. Go to **New Report** to create your first snapshot.")
    else:
        last = reports[-1]
        prev = reports[-2] if len(reports) > 1 else None
        diff = last["total"] - prev["total"] if prev else None

        # top metrics
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Amazon balance", fmt(last["amazon"]))
        c2.metric("Bank balance", fmt(last["bank"]))
        c3.metric("FBA inventory", fmt(last["fba"]))
        c4.metric(
            "Business value",
            fmt(last["total"]),
            delta=f"£{diff:+,.2f}" if diff is not None else None,
        )

        st.caption(f"Last report: {last['date']}  ·  {last.get('notes','')}")

        # mini trend
        if len(reports) > 1:
            st.markdown("#### Valuation trend")
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=[r["date"] for r in reports],
                y=[r["total"] for r in reports],
                mode="lines+markers",
                line=dict(color="#2563EB", width=2),
                marker=dict(size=7),
                fill="tozeroy",
                fillcolor="rgba(37,99,235,0.07)",
            ))
            fig.update_layout(
                margin=dict(l=0, r=0, t=10, b=0),
                height=220,
                yaxis_tickprefix="£",
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="rgba(0,0,0,0.06)"),
            )
            st.plotly_chart(fig, use_container_width=True)

    # all-accounts summary
    if len(accounts) > 1:
        st.markdown("#### All accounts — latest valuations")
        rows = []
        for aname, adata in accounts.items():
            rpts = adata.get("reports", [])
            if rpts:
                r = rpts[-1]
                p = rpts[-2] if len(rpts) > 1 else None
                rows.append({
                    "Account": aname,
                    "Date": r["date"],
                    "Business value": r["total"],
                    "Change": r["total"] - p["total"] if p else None,
                })
        if rows:
            df = pd.DataFrame(rows)
            st.dataframe(
                df.style.format({
                    "Business value": "£{:,.2f}",
                    "Change": lambda x: f"£{x:+,.2f}" if x is not None else "—",
                }),
                use_container_width=True,
                hide_index=True,
            )


# ════════════════════════════════════════════════════════════════════════════
# TAB 2 — NEW REPORT
# ════════════════════════════════════════════════════════════════════════════
with tab_report:
    st.subheader(f"New valuation report — {selected}")

    with st.expander("💰 Amazon & bank balances", expanded=True):
        r1, r2 = st.columns(2)
        amazon_bal  = r1.number_input("Amazon Seller Central balance (£)", value=0.0, step=0.01, format="%.2f", key="r_amazon")
        bank_bal    = r2.number_input("Bank account balance (£)", value=0.0, step=0.01, format="%.2f", key="r_bank")
        r3, r4 = st.columns(2)
        transit_disb = r3.number_input("In-transit disbursement from Amazon (£)", value=0.0, step=0.01, format="%.2f", key="r_disb",
                                        help="Money Amazon has sent but not yet landed in bank")
        cc_liab     = r4.number_input("Credit card liability (£, enter as negative)", value=0.0, step=0.01, format="%.2f", key="r_cc")

    with st.expander("📦 Inventory", expanded=True):
        i1, i2 = st.columns(2)

        # auto-fill from SKU sheet
        skus = acct.get("skus", [])
        fba_auto = sum(s["cost"] * s["qty"] for s in skus)
        if fba_auto > 0:
            i1.caption(f"Auto-calculated from SKU sheet: **{fmt(fba_auto)}**")

        fba_val     = i1.number_input("Amazon FBA inventory value (£)", value=float(round(fba_auto, 2)), step=0.01, format="%.2f", key="r_fba")
        prep_val    = i2.number_input("Stock in prep / 3PL warehouse (£)", value=0.0, step=0.01, format="%.2f", key="r_prep")
        i3, i4 = st.columns(2)
        inv_transit = i3.number_input("Inventory in transit from suppliers (£)", value=0.0, step=0.01, format="%.2f", key="r_transit_inv")
        stuck_val   = i4.number_input("Stuck / slow-moving inventory (£)", value=0.0, step=0.01, format="%.2f", key="r_stuck")

    with st.expander("🛒 Supplier orders & liabilities", expanded=True):
        s1, s2 = st.columns(2)
        supplier_orders = s1.number_input("Outstanding supplier orders paid but not received (£)", value=0.0, step=0.01, format="%.2f", key="r_supplier")
        other_adj       = s2.number_input("Other adjustments (£, negative = liability)", value=0.0, step=0.01, format="%.2f", key="r_other")
        notes = st.text_area("Notes", placeholder="e.g. Client withdrew £500, CC charge for Dec...", key="r_notes")

    # live calculation
    total = amazon_bal + bank_bal + transit_disb + cc_liab + fba_val + prep_val + inv_transit + stuck_val + supplier_orders + other_adj

    st.markdown("---")
    prev_reports = acct.get("reports", [])
    prev_total = prev_reports[-1]["total"] if prev_reports else None

    col_val, col_btn = st.columns([2, 1])
    with col_val:
        st.metric(
            "Calculated business value",
            fmt(total),
            delta=f"£{total - prev_total:+,.2f} vs last report" if prev_total else None,
        )
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("💾 Save report snapshot", type="primary", use_container_width=True):
            report = {
                "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
                "ts": datetime.now().isoformat(),
                "amazon": amazon_bal,
                "bank": bank_bal,
                "transit_disb": transit_disb,
                "cc": cc_liab,
                "fba": fba_val,
                "prep": prep_val,
                "inv_transit": inv_transit,
                "stuck": stuck_val,
                "supplier": supplier_orders,
                "other": other_adj,
                "notes": notes,
                "total": total,
            }
            acct["reports"].append(report)
            save_accounts(accounts)
            st.success(f"Report saved! Business value: **{fmt(total)}**")
            st.rerun()

    # breakdown table
    with st.expander("View breakdown"):
        rows = [
            ("Amazon Seller Central balance", amazon_bal),
            ("Bank account balance", bank_bal),
            ("In-transit disbursement", transit_disb),
            ("Credit card liability", cc_liab),
            ("FBA inventory value", fba_val),
            ("Prep / 3PL warehouse stock", prep_val),
            ("Inventory in transit", inv_transit),
            ("Stuck / slow-moving inventory", stuck_val),
            ("Supplier orders (paid, not received)", supplier_orders),
            ("Other adjustments", other_adj),
        ]
        df_breakdown = pd.DataFrame(rows, columns=["Component", "Value (£)"])
        df_breakdown["Value (£)"] = df_breakdown["Value (£)"].map(lambda x: f"£{x:,.2f}")
        st.dataframe(df_breakdown, use_container_width=True, hide_index=True)


# ════════════════════════════════════════════════════════════════════════════
# TAB 3 — HISTORY
# ════════════════════════════════════════════════════════════════════════════
with tab_history:
    st.subheader(f"Valuation history — {selected}")

    reports = acct.get("reports", [])
    if not reports:
        st.info("No reports saved yet.")
    else:
        # trend chart
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=[r["date"] for r in reports],
            y=[r["total"] for r in reports],
            mode="lines+markers+text",
            text=[fmt(r["total"]) for r in reports],
            textposition="top center",
            line=dict(color="#2563EB", width=2),
            marker=dict(size=8),
        ))
        fig.update_layout(
            height=300,
            margin=dict(l=0, r=0, t=20, b=0),
            yaxis_tickprefix="£",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(0,0,0,0.06)"),
        )
        st.plotly_chart(fig, use_container_width=True)

        # history table
        rows = []
        for i, r in enumerate(reversed(reports)):
            prev = reports[len(reports) - i - 2] if (len(reports) - i - 2) >= 0 else None
            diff = r["total"] - prev["total"] if prev else None
            rows.append({
                "Date": r["date"],
                "Amazon": r["amazon"],
                "Bank": r["bank"],
                "FBA inventory": r["fba"],
                "Total value": r["total"],
                "Change": diff,
                "Notes": r.get("notes", ""),
            })

        df_hist = pd.DataFrame(rows)
        st.dataframe(
            df_hist.style.format({
                "Amazon": "£{:,.2f}",
                "Bank": "£{:,.2f}",
                "FBA inventory": "£{:,.2f}",
                "Total value": "£{:,.2f}",
                "Change": lambda x: f"£{x:+,.2f}" if x is not None else "Baseline",
            }),
            use_container_width=True,
            hide_index=True,
        )

        if st.button("🗑️ Delete last report", type="secondary"):
            acct["reports"].pop()
            save_accounts(accounts)
            st.rerun()


# ════════════════════════════════════════════════════════════════════════════
# TAB 4 — SKU COSTS
# ════════════════════════════════════════════════════════════════════════════
with tab_skus:
    st.subheader(f"SKU landing costs — {selected}")

    skus = acct.get("skus", [])

    with st.expander("➕ Add / update SKU", expanded=True):
        k1, k2, k3, k4 = st.columns([2, 3, 1.5, 1.5])
        sku_id   = k1.text_input("ASIN / SKU", placeholder="B0XXXXXXXX")
        sku_desc = k2.text_input("Description", placeholder="Product name")
        sku_cost = k3.number_input("Landing cost / unit (£)", value=0.0, step=0.01, format="%.2f")
        sku_qty  = k4.number_input("Units at FBA", value=0, step=1)

        if st.button("Save SKU", type="primary"):
            if sku_id:
                existing = next((i for i, s in enumerate(skus) if s["id"] == sku_id), None)
                entry = {"id": sku_id, "desc": sku_desc, "cost": sku_cost, "qty": sku_qty}
                if existing is not None:
                    skus[existing] = entry
                    st.success(f"Updated {sku_id}")
                else:
                    skus.append(entry)
                    st.success(f"Added {sku_id}")
                acct["skus"] = skus
                save_accounts(accounts)
                st.rerun()
            else:
                st.warning("Enter an ASIN/SKU first.")

    # bulk CSV upload
    with st.expander("📤 Bulk import from CSV"):
        st.caption("CSV must have columns: `asin`, `description`, `landing_cost`, `qty`")
        uploaded_csv = st.file_uploader("Upload SKU CSV", type="csv", key="sku_csv")
        if uploaded_csv:
            df_upload = pd.read_csv(uploaded_csv)
            df_upload.columns = [c.strip().lower() for c in df_upload.columns]
            required = {"asin", "landing_cost", "qty"}
            if required.issubset(set(df_upload.columns)):
                imported = 0
                for _, row in df_upload.iterrows():
                    entry = {
                        "id": str(row["asin"]).strip(),
                        "desc": str(row.get("description", "")).strip(),
                        "cost": float(row["landing_cost"]),
                        "qty": int(row["qty"]),
                    }
                    existing = next((i for i, s in enumerate(skus) if s["id"] == entry["id"]), None)
                    if existing is not None:
                        skus[existing] = entry
                    else:
                        skus.append(entry)
                    imported += 1
                acct["skus"] = skus
                save_accounts(accounts)
                st.success(f"Imported {imported} SKUs.")
                st.rerun()
            else:
                st.error(f"Missing columns. Found: {list(df_upload.columns)}")

    if skus:
        total_fba = sum(s["cost"] * s["qty"] for s in skus)
        st.metric("Total FBA inventory value", fmt(total_fba))

        df_skus = pd.DataFrame(skus)
        df_skus.columns = ["ASIN/SKU", "Description", "Landing cost (£)", "Units"]
        df_skus["Value (£)"] = df_skus["Landing cost (£)"] * df_skus["Units"]
        df_skus = df_skus.sort_values("Value (£)", ascending=False)

        st.dataframe(
            df_skus.style.format({
                "Landing cost (£)": "£{:.2f}",
                "Value (£)": "£{:.2f}",
            }),
            use_container_width=True,
            hide_index=True,
        )

        # delete by SKU ID
        del_id = st.text_input("Delete SKU by ASIN/SKU ID", placeholder="B0XXXXXXXX")
        if st.button("Delete SKU", type="secondary"):
            acct["skus"] = [s for s in skus if s["id"] != del_id]
            save_accounts(accounts)
            st.rerun()
    else:
        st.info("No SKUs yet. Add them above or import a CSV.")


# ════════════════════════════════════════════════════════════════════════════
# TAB 5 — BANK ANALYSER
# ════════════════════════════════════════════════════════════════════════════
with tab_bank:
    st.subheader("Bank statement analyser")
    st.caption("Upload your bank statement — AI will categorise every transaction and flag misc/personal spend.")

    api_key = st.text_input(
        "Anthropic API key",
        type="password",
        placeholder="sk-ant-...",
        help="Your key is never stored — used only for this session.",
    )

    upload_mode = st.radio("Input method", ["Upload CSV", "Upload PDF", "Paste text"], horizontal=True)

    raw_text = ""

    if upload_mode == "Upload CSV":
        f = st.file_uploader("Bank statement CSV", type="csv", key="bank_csv")
        if f:
            df_bank = pd.read_csv(f)
            st.dataframe(df_bank.head(10), use_container_width=True, hide_index=True)
            raw_text = df_bank.to_csv(index=False)

    elif upload_mode == "Upload PDF":
        f = st.file_uploader("Bank statement PDF", type="pdf", key="bank_pdf")
        if f:
            try:
                import pdfplumber
                with pdfplumber.open(f) as pdf:
                    raw_text = "\n".join(page.extract_text() or "" for page in pdf.pages)
                st.text_area("Extracted text (preview)", raw_text[:1500], height=150, disabled=True)
            except Exception as e:
                st.error(f"PDF extraction failed: {e}")

    else:
        raw_text = st.text_area(
            "Paste transactions (one per line)",
            placeholder="15/03/2026, TESCO STORES, -45.23\n16/03/2026, RAYBURN TRADING, -1200.00\n17/03/2026, AMAZON PAYMENTS, 3200.00",
            height=180,
        )

    analyse_btn = st.button("🔍 Analyse with AI", type="primary", disabled=not (raw_text and api_key))

    if analyse_btn:
        skus = acct.get("skus", [])
        supplier_hints = ", ".join([s["desc"] for s in skus if s["desc"]]) or "none on record"

        with st.spinner("Categorising transactions…"):
            try:
                import anthropic
                client = anthropic.Anthropic(api_key=api_key)

                prompt = f"""You are a financial categorisation assistant for an Amazon FBA business based in the UK.

Categorise each transaction. Return ONLY valid JSON array, no preamble, no backticks, no markdown.

Categories:
- "supplier"       → payments to wholesalers / distributors (e.g. Rayburn, Pricecheck, APEX, Logdex)
- "amazon"         → payments from or to Amazon (disbursements, fees, ad spend)
- "misc_expense"   → personal or unrelated spend: supermarkets (Tesco, Asda, Sainsbury's), restaurants, clubs, subscriptions, fuel, clothing etc.
- "cc_payment"     → credit card repayment
- "bank_charge"    → bank fees or interest
- "other"          → anything else unclear

Known suppliers for this account: {supplier_hints}

Transactions:
{raw_text[:6000]}

Return a JSON array where each object has:
  date, description, amount (number), category, flagged (true if misc_expense or suspicious), note (one short sentence reason)
"""

                message = client.messages.create(
                    model="claude-opus-4-5",
                    max_tokens=4096,
                    messages=[{"role": "user", "content": prompt}],
                )

                raw_json = message.content[0].text.strip()
                raw_json = raw_json.replace("```json", "").replace("```", "").strip()
                txns = json.loads(raw_json)

                st.session_state["bank_txns"] = txns
                st.success(f"Done — {len(txns)} transactions categorised.")

            except json.JSONDecodeError as e:
                st.error(f"AI returned invalid JSON: {e}")
            except Exception as e:
                st.error(f"Error: {e}")

    # show results
    if "bank_txns" in st.session_state:
        txns = st.session_state["bank_txns"]

        flagged = [t for t in txns if t.get("flagged")]
        misc_total = sum(abs(float(t.get("amount", 0))) for t in txns if t.get("category") == "misc_expense")
        supplier_total = sum(abs(float(t.get("amount", 0))) for t in txns if t.get("category") == "supplier")
        amazon_total = sum(float(t.get("amount", 0)) for t in txns if t.get("category") == "amazon")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total transactions", len(txns))
        m2.metric("Flagged misc expenses", len(flagged), delta=fmt(misc_total) + " unaccounted")
        m3.metric("Supplier payments", fmt(supplier_total))
        m4.metric("Amazon net flow", fmt(amazon_total))

        st.markdown("#### All transactions")

        category_filter = st.multiselect(
            "Filter by category",
            ["supplier", "amazon", "misc_expense", "cc_payment", "bank_charge", "other"],
            default=["supplier", "amazon", "misc_expense", "cc_payment", "bank_charge", "other"],
        )

        df_txns = pd.DataFrame(txns)
        df_txns = df_txns[df_txns["category"].isin(category_filter)]

        def highlight_flagged(row):
            if row.get("flagged"):
                return ["background-color: #FFF3CD"] * len(row)
            return [""] * len(row)

        st.dataframe(
            df_txns.style.apply(highlight_flagged, axis=1).format({"amount": "£{:.2f}"}),
            use_container_width=True,
            hide_index=True,
        )

        if misc_total > 0:
            st.warning(
                f"⚠️ **£{misc_total:,.2f}** in misc/personal expenses detected. "
                "Consider deducting this from the bank balance in your next valuation report."
            )
            if st.button(f"Apply –£{misc_total:,.2f} as adjustment in New Report", type="primary"):
                st.session_state["misc_adjustment"] = -misc_total
                st.info("Adjustment saved. Go to **New Report** tab — enter it in 'Other adjustments'.")

        # download flagged
        if flagged:
            df_flagged = pd.DataFrame(flagged)
            csv_flagged = df_flagged.to_csv(index=False)
            st.download_button(
                "⬇️ Download flagged transactions CSV",
                csv_flagged,
                "flagged_transactions.csv",
                "text/csv",
            )
