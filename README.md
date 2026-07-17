## GraminPulse — AI-Driven Cash Flow Prediction & Risk Flagging

GraminPulse is a lightweight prototype demo for predicting short-term cash flow
and flagging repayment risk for rural micro-enterprises. It uses simulated,
locally-generated data and a transparent, explainable forecasting + scoring
pipeline to illustrate the product concept.

**Key features**
- Time-series cashflow forecasting (6-month horizon)
- Composite risk scoring (liquidity, repayment, sector-seasonal, climate)
- Portfolio view for field officers and a simple enterprise-facing dashboard
- Inline suggestions and interactive data entry for demos

**Quick start (Python / Streamlit)**
1. Create and activate a Python 3.10+ virtual environment (recommended).

```bash
python -m venv .venv
.\.venv\Scripts\activate    # Windows
source .venv/bin/activate    # macOS / Linux
```

2. Install dependencies and run the app:

```bash
pip install streamlit pandas numpy plotly
streamlit run app.py
```

3. Open the Streamlit URL shown in your terminal (usually http://localhost:8501).

**Usage notes**
- Use the sidebar to switch between "Micro Enterprise" and "Field Officer" views.
- The app provides a "Highlight mode" control to toggle colored badges/cards vs.
  a minimal dark UI.
- All data is synthetic — the app is a demo/prototype only.

**Files**
- `app.py` — main Streamlit app and logic

**Customization**
- Theme and key colors are defined near the top of `app.py` (`PRIMARY`, `ACCENT`, etc.).
- Plotly chart backgrounds and fonts are configured in the chart helper functions.

**Development**
- Add new enterprise synthetic profiles in the `ENTERPRISE_NAMES` list in `app.py`.
- Forecast model is intentionally simple and self-contained; you can replace
  `forecast_cashflow()` with a model that reads persisted historical data.

**License & attribution**
This repository contains demo code and synthetic data for prototype purposes.
Reuse and modify as you like; add a proper license file if needed for distribution.

---
If you'd like, I can also add a `requirements.txt`, a small CONTRIBUTING guide,
or commit these changes to a git branch. Which would you prefer next?
