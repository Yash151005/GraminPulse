"""
GraminPulse — AI-Driven Cash Flow Prediction & Risk Flagging System
for Rural Micro Enterprises
--------------------------------------------------------------------
Prototype demo built for the NABARD Hackathon @ Global FinTech Fest 2026.

Everything in this app runs on SIMULATED / MOCK data generated locally.
No real personal, financial, or transaction data is used or required.

Run with:
    pip install streamlit pandas numpy plotly
    streamlit run app.py
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from datetime import datetime, timedelta

# ----------------------------------------------------------------------------
# PAGE CONFIG & THEME
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="GraminPulse | AI Cash Flow & Risk Intelligence",
    page_icon="🌾",
    layout="wide",
)

PRIMARY = "#1B4332"
ACCENT = "#E76F51"
TEAL = "#2A9D8F"
GOLD = "#D4A373"

RISK_COLORS = {"LOW": TEAL, "MEDIUM": GOLD, "HIGH": ACCENT}

st.markdown(
    """<style>
    /* Dark theme: black background, white text */
    html, body, .stApp, .main, .block-container, [data-testid="stSidebar"] {
        background-color: #000000 !important;
        color: #ffffff !important;
    }
    /* Cards and suggestions use a slightly lighter dark */
    .metric-card { background:#121212; color:#ffffff; border-radius:10px; padding:14px 18px; margin-bottom:8px; border:1px solid #222; }
    .suggestion { background:#121212; color:#ffffff; border-left:4px solid <<PRIMARY>>; border-radius:6px; padding:8px 14px; margin-bottom:6px; }
    .risk-badge { display:inline-block; padding:6px 16px; border-radius:20px; color:#ffffff; font-weight:700; font-size:0.95rem; }

    /* Widgets */
    .stButton button, .stNumberInput input, .stSelectbox select, .stTextInput input, textarea {
        background-color: #111 !important; color: #fff !important; border-color: #333 !important;
    }

    /* Dataframe/table cells in dark mode */
    div[data-testid="stDataFrame"] table, div[data-testid="stDataFrame"] td, div[data-testid="stDataFrame"] th {
        background-color: #000000 !important; color: #ffffff !important; border-color: #222 !important;
    }
    </style>""".replace("<<PRIMARY>>", PRIMARY),
    unsafe_allow_html=True,
)

SECTORS = ["Dairy", "Poultry", "Food Processing", "Handicrafts", "Rural Retail"]

SECTOR_RISK_NOTES = {
    "Dairy": "Feed-cost spikes, milk-price cycles, animal-health shocks",
    "Poultry": "Feed price volatility, disease outbreaks, short production cycles",
    "Food Processing": "Raw-material price swings, demand seasonality, storage losses",
    "Handicrafts": "Order-based irregular income, festive demand spikes",
    "Rural Retail": "Local demand shocks, inventory financing, harvest cash cycles",
}

ENTERPRISE_NAMES = [
    ("Sunita Devi SHG", "Dairy"),
    ("Ravi Poultry Farm", "Poultry"),
    ("Lakshmi FPO Unit 4", "Food Processing"),
    ("Meena Handicrafts", "Handicrafts"),
    ("Anand Kirana Store", "Rural Retail"),
    ("Geeta Dairy Collective", "Dairy"),
    ("Suresh Broiler Farm", "Poultry"),
    ("Radha Pickle Works", "Food Processing"),
    ("Kamla Weaves", "Handicrafts"),
    ("Vinod General Store", "Rural Retail"),
]

MONTHS_HISTORY = 24
FORECAST_HORIZON = 6


# ----------------------------------------------------------------------------
# SYNTHETIC DATA GENERATION
# ----------------------------------------------------------------------------
@st.cache_data
def generate_enterprise_data(seed_offset: int, name: str, sector: str) -> dict:
    """Generate a mock financial + alt-data history for one enterprise."""
    rng = np.random.default_rng(seed_offset)

    base_income = rng.uniform(30000, 60000)
    trend = rng.uniform(-300, 700)          # slow growth/decline
    seasonal_amp = rng.uniform(3000, 9000)  # seasonal swing size
    noise_sd = base_income * 0.06

    dates = pd.date_range(end=datetime.today().replace(day=1), periods=MONTHS_HISTORY, freq="MS")
    months_idx = np.arange(MONTHS_HISTORY)

    seasonal = seasonal_amp * np.sin(2 * np.pi * months_idx / 12 + rng.uniform(0, 6))
    income = base_income + trend * months_idx + seasonal + rng.normal(0, noise_sd, MONTHS_HISTORY)
    income = np.clip(income, 5000, None)

    expense_ratio = rng.uniform(0.55, 0.8)
    expenses = income * expense_ratio + rng.normal(0, noise_sd * 0.4, MONTHS_HISTORY)
    net_cashflow = income - expenses

    # UPI proxy: correlated with income but noisier, purely anonymised counts/volume
    upi_volume = income * rng.uniform(0.5, 0.9) + rng.normal(0, noise_sd * 0.3, MONTHS_HISTORY)
    upi_txn_count = np.clip((upi_volume / rng.uniform(250, 500)).astype(int), 5, None)

    # Market intelligence proxy: commodity price index (100 = baseline)
    commodity_index = 100 + 10 * np.sin(2 * np.pi * months_idx / 12 + 1.5) + rng.normal(0, 3, MONTHS_HISTORY)

    # Climate proxy: rainfall index (100 = normal); occasional shock
    rainfall_index = 100 + rng.normal(0, 8, MONTHS_HISTORY)
    shock_month = rng.integers(MONTHS_HISTORY - 6, MONTHS_HISTORY)
    rainfall_index[shock_month:shock_month + 1] -= rng.uniform(25, 45)

    loan_outstanding = rng.uniform(20000, 120000)
    loan_emi = loan_outstanding * rng.uniform(0.03, 0.06)
    repayment_consistency = rng.uniform(55, 98)  # 0-100, historical on-time repayment %
    savings_balance = rng.uniform(2000, 25000)

    df = pd.DataFrame({
        "date": dates,
        "income": income.round(0),
        "expenses": expenses.round(0),
        "net_cashflow": net_cashflow.round(0),
        "upi_txn_volume": upi_volume.round(0),
        "upi_txn_count": upi_txn_count,
        "commodity_index": commodity_index.round(1),
        "rainfall_index": rainfall_index.round(1),
    })

    return {
        "name": name,
        "sector": sector,
        "history": df,
        "loan_outstanding": round(loan_outstanding, 0),
        "loan_emi": round(loan_emi, 0),
        "repayment_consistency": round(repayment_consistency, 1),
        "savings_balance": round(savings_balance, 0),
    }


@st.cache_data
def build_portfolio() -> dict:
    portfolio = {}
    for i, (name, sector) in enumerate(ENTERPRISE_NAMES):
        portfolio[name] = generate_enterprise_data(seed_offset=100 + i, name=name, sector=sector)
    return portfolio


# ----------------------------------------------------------------------------
# FORECASTING (simple, explainable time-series model for demo purposes)
# ----------------------------------------------------------------------------
def forecast_cashflow(history: pd.DataFrame, horizon: int = FORECAST_HORIZON):
    """
    Lightweight trend + seasonality forecast with a confidence band.
    In production this stage would be a gradient-boosted / LSTM ensemble
    trained across enterprises and sectors; here we keep it transparent
    and dependency-light for the prototype.
    """
    y = history["net_cashflow"].values
    n = len(y)
    x = np.arange(n)

    # trend via linear fit on last 12 months (recent behaviour weighted higher)
    recent = min(12, n)
    coeffs = np.polyfit(x[-recent:], y[-recent:], 1)
    trend_fn = np.poly1d(coeffs)

    # seasonal component: average deviation from trend by calendar month
    detrended = y - trend_fn(x)
    month_of_year = history["date"].dt.month.values
    seasonal_by_month = {}
    for m in range(1, 13):
        vals = detrended[month_of_year == m]
        seasonal_by_month[m] = vals.mean() if len(vals) else 0.0

    resid_sd = detrended.std() if n > 1 else 0.0

    last_date = history["date"].iloc[-1]
    future_dates = pd.date_range(last_date + pd.DateOffset(months=1), periods=horizon, freq="MS")
    future_x = np.arange(n, n + horizon)

    point_forecast = []
    for i, d in enumerate(future_dates):
        base = trend_fn(future_x[i])
        seas = seasonal_by_month[d.month]
        point_forecast.append(base + seas)
    point_forecast = np.array(point_forecast)

    # widen the band the further out we forecast
    band_width = resid_sd * np.sqrt(np.arange(1, horizon + 1))
    upper = point_forecast + band_width
    lower = point_forecast - band_width

    return pd.DataFrame({
        "date": future_dates,
        "forecast": point_forecast.round(0),
        "upper": upper.round(0),
        "lower": lower.round(0),
    })


# ----------------------------------------------------------------------------
# RISK ENGINE
# ----------------------------------------------------------------------------
def compute_risk_score(enterprise: dict, forecast_df: pd.DataFrame) -> dict:
    """
    Composite Financial Stress Score (0-100, higher = riskier), built from
    four weighted factors mirroring the pitch-deck risk engine design.
    """
    hist = enterprise["history"]

    # 1) Liquidity risk (30%): near-term forecast cashflow vs loan EMI obligation
    near_term_cf = forecast_df["forecast"].iloc[:3].mean()
    emi = enterprise["loan_emi"]
    liquidity_ratio = near_term_cf / emi if emi else 3.0
    liquidity_risk = np.clip(100 * (1.5 - liquidity_ratio) / 1.5, 0, 100)

    # 2) Repayment behaviour (25%): lower historical consistency -> higher risk
    repayment_risk = 100 - enterprise["repayment_consistency"]

    # 3) Sector & seasonal risk (25%): recent income volatility relative to mean
    recent_income = hist["income"].iloc[-6:]
    cv = recent_income.std() / recent_income.mean() if recent_income.mean() else 0
    sector_risk = np.clip(cv * 250, 0, 100)

    # 4) Climate & market shock (20%): recent rainfall anomaly + commodity volatility
    rainfall_dev = abs(hist["rainfall_index"].iloc[-3:].mean() - 100)
    commodity_vol = hist["commodity_index"].iloc[-6:].std()
    climate_risk = np.clip(rainfall_dev * 1.5 + commodity_vol * 2, 0, 100)

    weights = {"liquidity": 0.30, "repayment": 0.25, "sector": 0.25, "climate": 0.20}
    composite = (
        weights["liquidity"] * liquidity_risk
        + weights["repayment"] * repayment_risk
        + weights["sector"] * sector_risk
        + weights["climate"] * climate_risk
    )

    if composite < 35:
        tier = "LOW"
    elif composite < 60:
        tier = "MEDIUM"
    else:
        tier = "HIGH"

    return {
        "composite": round(composite, 1),
        "tier": tier,
        "liquidity_risk": round(liquidity_risk, 1),
        "repayment_risk": round(repayment_risk, 1),
        "sector_risk": round(sector_risk, 1),
        "climate_risk": round(climate_risk, 1),
    }


def generate_suggestions(enterprise: dict, risk: dict, forecast_df: pd.DataFrame) -> list:
    suggestions = []
    if risk["liquidity_risk"] > 50:
        suggestions.append(
            f"Upcoming cash flow may not comfortably cover your loan EMI of ₹{enterprise['loan_emi']:,.0f}. "
            "Consider setting aside a fixed share of this week's sales toward the next instalment."
        )
    if risk["repayment_risk"] > 40:
        suggestions.append("Recent repayment consistency has dipped — talk to your field officer about a revised schedule before the due date.")
    if risk["sector_risk"] > 50:
        suggestions.append(f"Income has been volatile recently, typical for {enterprise['sector']} in this season. Build a small buffer during better months.")
    if risk["climate_risk"] > 50:
        suggestions.append("Recent weather/market swings may affect upcoming income — avoid non-essential purchases for the next few weeks.")
    if not suggestions:
        suggestions.append("Your cash flow and repayment trend look healthy. Keep logging income and expenses regularly to maintain an accurate risk picture.")
    return suggestions


# ----------------------------------------------------------------------------
# CHART HELPERS
# ----------------------------------------------------------------------------
def cashflow_chart(history: pd.DataFrame, forecast_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=history["date"], y=history["net_cashflow"], name="Actual",
        line=dict(color=PRIMARY, width=3), mode="lines+markers", marker=dict(size=4),
    ))
    fig.add_trace(go.Scatter(
        x=forecast_df["date"], y=forecast_df["forecast"], name="Forecast",
        line=dict(color=ACCENT, width=3, dash="dash"), mode="lines+markers", marker=dict(size=4),
    ))
    fig.add_trace(go.Scatter(
        x=pd.concat([forecast_df["date"], forecast_df["date"][::-1]]),
        y=pd.concat([forecast_df["upper"], forecast_df["lower"][::-1]]),
        fill="toself", fillcolor="rgba(231,111,81,0.15)",
        line=dict(color="rgba(255,255,255,0)"), name="Confidence band", showlegend=True,
    ))
    fig.update_layout(
        margin=dict(l=10, r=10, t=30, b=10), height=380,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        yaxis_title="Net cash flow (₹/month)", template="plotly_dark",
        paper_bgcolor="#000000", plot_bgcolor="#000000", font_color="#ffffff",
    )
    return fig


def risk_factor_chart(risk: dict) -> go.Figure:
    factors = ["Liquidity", "Repayment", "Sector/Seasonal", "Climate/Market"]
    values = [risk["liquidity_risk"], risk["repayment_risk"], risk["sector_risk"], risk["climate_risk"]]
    colors = [ACCENT if v > 60 else GOLD if v > 35 else TEAL for v in values]
    fig = go.Figure(go.Bar(x=values, y=factors, orientation="h", marker_color=colors, text=[f"{v:.0f}" for v in values], textposition="outside"))
    fig.update_layout(margin=dict(l=10, r=30, t=10, b=10), height=260, xaxis_range=[0, 105], template="plotly_dark", xaxis_title="Risk contribution (0-100)")
    fig.update_layout(paper_bgcolor="#000000", plot_bgcolor="#000000", font_color="#ffffff")
    return fig


def risk_badge_html(tier: str) -> str:
    return f'<span class="risk-badge" style="background:{RISK_COLORS[tier]}; color: #ffffff">{tier} RISK</span>'


# ----------------------------------------------------------------------------
# SESSION STATE (for interactive data entry)
# ----------------------------------------------------------------------------
if "portfolio" not in st.session_state:
    st.session_state.portfolio = build_portfolio()

portfolio = st.session_state.portfolio

# ----------------------------------------------------------------------------
# SIDEBAR NAVIGATION
# ----------------------------------------------------------------------------
st.sidebar.title("🌾 GraminPulse")
st.sidebar.caption("AI Cash Flow Prediction & Risk Flagging\nNABARD Hackathon @ GFF 2026")
role = st.sidebar.radio("View as:", ["Micro Enterprise", "Field Officer"])
st.sidebar.markdown("---")
st.sidebar.caption("⚠️ All data on this screen is simulated for demo purposes. No real personal or financial data is used.")

# ----------------------------------------------------------------------------
# MICRO ENTERPRISE VIEW
# ----------------------------------------------------------------------------
if role == "Micro Enterprise":
    enterprise_name = st.sidebar.selectbox("Log in as:", list(portfolio.keys()))
    ent = portfolio[enterprise_name]

    st.title(f"Namaste, {ent['name'].split()[0]} 👋")
    st.caption(f"{ent['sector']} enterprise  ·  {SECTOR_RISK_NOTES[ent['sector']]}")

    forecast_df = forecast_cashflow(ent["history"])
    risk = compute_risk_score(ent, forecast_df)

    col1, col2, col3, col4 = st.columns(4)
    col1.markdown(f"<div class='metric-card'><b>Risk status</b><br>{risk_badge_html(risk['tier'])}</div>", unsafe_allow_html=True)
    col2.markdown(f"<div class='metric-card'><b>Savings balance</b><br>₹{ent['savings_balance']:,.0f}</div>", unsafe_allow_html=True)
    col3.markdown(f"<div class='metric-card'><b>Loan outstanding</b><br>₹{ent['loan_outstanding']:,.0f}</div>", unsafe_allow_html=True)
    col4.markdown(f"<div class='metric-card'><b>Monthly EMI</b><br>₹{ent['loan_emi']:,.0f}</div>", unsafe_allow_html=True)

    st.markdown("### 📈 Your cash flow — actual & next 6-month forecast")
    st.plotly_chart(cashflow_chart(ent["history"], forecast_df), use_container_width=True)

    left, right = st.columns([1.3, 1])

    with left:
        st.markdown("### ✅ Suggested actions")
        for s in generate_suggestions(ent, risk, forecast_df):
            st.markdown(f"<div class='suggestion'>{s}</div>", unsafe_allow_html=True)

    with right:
        st.markdown("### ✏️ Add today's entry")
        with st.form("entry_form", clear_on_submit=True):
            entry_type = st.selectbox("Entry type", ["Income", "Expense", "Savings deposit", "Loan repayment"])
            amount = st.number_input("Amount (₹)", min_value=0, step=100)
            submitted = st.form_submit_button("Save entry")
            if submitted and amount > 0:
                if entry_type == "Savings deposit":
                    ent["savings_balance"] += amount
                    st.success(f"Saved ₹{amount:,.0f} to your savings. New balance: ₹{ent['savings_balance']:,.0f}")
                elif entry_type == "Loan repayment":
                    ent["loan_outstanding"] = max(0, ent["loan_outstanding"] - amount)
                    st.success(f"Repayment recorded. Outstanding loan: ₹{ent['loan_outstanding']:,.0f}")
                else:
                    st.success(f"{entry_type} of ₹{amount:,.0f} recorded for this month.")
                    last_row = ent["history"].index[-1]
                    if entry_type == "Income":
                        ent["history"].loc[last_row, "income"] += amount
                    else:
                        ent["history"].loc[last_row, "expenses"] += amount
                    ent["history"].loc[last_row, "net_cashflow"] = (
                        ent["history"].loc[last_row, "income"] - ent["history"].loc[last_row, "expenses"]
                    )

# ----------------------------------------------------------------------------
# FIELD OFFICER VIEW
# ----------------------------------------------------------------------------
else:
    st.title("📋 Field Officer Dashboard")
    st.caption("Portfolio-level risk monitoring across all assigned enterprises")

    # build summary table
    rows = []
    for name, ent in portfolio.items():
        fc = forecast_cashflow(ent["history"])
        risk = compute_risk_score(ent, fc)
        rows.append({
            "Enterprise": name,
            "Sector": ent["sector"],
            "Risk Tier": risk["tier"],
            "Risk Score": risk["composite"],
            "Next 3-mo Avg Forecast (₹)": round(fc["forecast"].iloc[:3].mean(), 0),
            "Loan EMI (₹)": ent["loan_emi"],
        })
    summary_df = pd.DataFrame(rows).sort_values("Risk Score", ascending=False)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total enterprises", len(summary_df))
    m2.metric("High risk", int((summary_df["Risk Tier"] == "HIGH").sum()))
    m3.metric("Medium risk", int((summary_df["Risk Tier"] == "MEDIUM").sum()))
    m4.metric("Low risk", int((summary_df["Risk Tier"] == "LOW").sum()))

    st.markdown("### Portfolio risk list")
    fcol1, fcol2 = st.columns(2)
    sector_filter = fcol1.multiselect("Filter by sector", SECTORS, default=SECTORS)
    risk_filter = fcol2.multiselect("Filter by risk tier", ["LOW", "MEDIUM", "HIGH"], default=["LOW", "MEDIUM", "HIGH"])
    filtered = summary_df[summary_df["Sector"].isin(sector_filter) & summary_df["Risk Tier"].isin(risk_filter)]

    def _style_risk(val):
        return f"background-color: {RISK_COLORS.get(val, '#fff')}; color: white; font-weight: 600;"

    st.dataframe(
        filtered.style.applymap(_style_risk, subset=["Risk Tier"]).format({
            "Next 3-mo Avg Forecast (₹)": "₹{:,.0f}",
            "Loan EMI (₹)": "₹{:,.0f}",
        }),
        use_container_width=True, hide_index=True,
    )

    st.markdown("---")
    st.markdown("### 🔎 Enterprise detail view")
    selected = st.selectbox("Select an enterprise to inspect", filtered["Enterprise"].tolist() if len(filtered) else summary_df["Enterprise"].tolist())

    if selected:
        ent = portfolio[selected]
        forecast_df = forecast_cashflow(ent["history"])
        risk = compute_risk_score(ent, forecast_df)

        st.markdown(f"#### {selected}  {risk_badge_html(risk['tier'])}", unsafe_allow_html=True)
        st.caption(f"{ent['sector']}  ·  {SECTOR_RISK_NOTES[ent['sector']]}")

        p1, p2, p3, p4 = st.columns(4)
        p1.markdown(f"<div class='metric-card'><b>Composite risk score</b><br>{risk['composite']}/100</div>", unsafe_allow_html=True)
        p2.markdown(f"<div class='metric-card'><b>Repayment consistency</b><br>{ent['repayment_consistency']}%</div>", unsafe_allow_html=True)
        p3.markdown(f"<div class='metric-card'><b>Loan outstanding</b><br>₹{ent['loan_outstanding']:,.0f}</div>", unsafe_allow_html=True)
        p4.markdown(f"<div class='metric-card'><b>Savings balance</b><br>₹{ent['savings_balance']:,.0f}</div>", unsafe_allow_html=True)

        c1, c2 = st.columns([1.4, 1])
        with c1:
            st.markdown("**Cash flow forecast**")
            st.plotly_chart(cashflow_chart(ent["history"], forecast_df), use_container_width=True)
        with c2:
            st.markdown("**Risk factor breakdown**")
            st.plotly_chart(risk_factor_chart(risk), use_container_width=True)

        st.markdown("**Suggested field actions**")
        for s in generate_suggestions(ent, risk, forecast_df):
            st.markdown(f"<div class='suggestion'>{s}</div>", unsafe_allow_html=True)
