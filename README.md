# 📊 Portfolio Risk & Performance Analytics Tool

A production-ready, interactive dashboard for analyzing the risk and return characteristics of a custom stock portfolio — benchmarked against the S&P 500.

Built with **Python**, **Streamlit**, **Pandas**, **NumPy**, **yfinance**, and **Plotly**.

---

## 🖥️ Project Overview

Managing an investment portfolio requires more than just picking stocks. It demands continuous, data-driven evaluation of how a portfolio performs on both an absolute and risk-adjusted basis.

This tool lets users:

1. **Define a portfolio** — choose any combination of publicly traded stocks and assign custom weights, pick a pre-built model portfolio, or upload a CSV/Excel file.
2. **Backtest it** — analyze historical performance over a user-selected date range.
3. **Benchmark it** — compare every metric side-by-side against the S&P 500 (SPY).
4. **Understand risk** — go beyond simple returns to examine volatility, drawdowns, beta exposure, and risk-adjusted performance (Sharpe Ratio).

The entire application runs locally in a web browser via Streamlit and fetches live data from Yahoo Finance — no API keys required.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| **Custom Portfolio Builder** | Enter any number of ticker symbols; adjust weights with interactive sliders (validated to 100 %). |
| **Model Portfolios** | One-click presets — Bogleheads 3-Fund, All-Weather (Ray Dalio), and Tech Heavyweight — that auto-fill tickers and weights. |
| **CSV / Excel Upload** | Upload a `.csv` or `.xlsx` file with **Ticker** and **Weight** columns to instantly populate the dashboard. |
| **Live Market Data** | Fetches historical adjusted-close prices in real time via yfinance with intelligent caching. |
| **Institutional-Grade Metrics** | Annualized Return, Annualized Volatility, Sharpe Ratio, Maximum Drawdown, and Portfolio Beta. |
| **Cumulative Growth Chart** | Interactive Plotly line chart showing growth of $1 invested — portfolio vs. S&P 500. |
| **Underwater (Drawdown) Chart** | Visualizes the depth and duration of portfolio losses from peak equity. |
| **Individual Asset Breakdown** | Per-ticker metrics table including weight, return, volatility, Sharpe, drawdown, and beta. |
| **Correlation Heatmap** | Color-coded matrix of pairwise return correlations across portfolio holdings. |
| **Responsive Layout** | Wide-mode Streamlit layout optimized for desktop analysis. |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| UI / Framework | [Streamlit](https://streamlit.io/) |
| Data Manipulation | [Pandas](https://pandas.pydata.org/) · [NumPy](https://numpy.org/) |
| Market Data | [yfinance](https://github.com/ranaroussi/yfinance) |
| Visualization | [Plotly](https://plotly.com/python/) |
| Excel Support | [openpyxl](https://openpyxl.readthedocs.io/) |
| Language | Python 3.10+ |

---

## 🚀 How to Run Locally

### Prerequisites

- Python 3.10 or later
- pip (or any Python package manager)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/portfolio-analytics.git
cd portfolio-analytics

# 2. (Recommended) Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # macOS / Linux
# .venv\Scripts\activate    # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch the app
streamlit run app.py
```

The dashboard will open automatically in your default browser at **http://localhost:8501**.

---

## 📋 Model Portfolios

Instead of building a portfolio from scratch, select one of the pre-loaded allocation strategies from the **Model Portfolio** dropdown in the sidebar:

| Portfolio | Tickers | Allocation |
|---|---|---|
| **Bogleheads 3-Fund** | VTI, VXUS, BND | 60 / 30 / 10 % |
| **All-Weather (Ray Dalio)** | VTI, TLT, IEI, GLD, DBC | 30 / 40 / 15 / 7.5 / 7.5 % |
| **Tech Heavyweight** | AAPL, MSFT, GOOGL, NVDA | 25 / 25 / 25 / 25 % |

Selecting a preset instantly fills the ticker input and weight sliders. You can further tweak the weights after loading.

---

## 📁 CSV / Excel Upload

You can upload a `.csv` or `.xlsx` file to populate your portfolio in one step. The file should have two columns:

| Ticker | Weight |
|---|---|
| AAPL | 40 |
| MSFT | 30 |
| TSLA | 30 |

The **Weight** column should contain percentage values (e.g., `40` for 40 %). The following column names are also accepted: `Shares`, `Allocation`, `Pct`, `%`.

---

## 📐 Financial Metrics Explained

### Sharpe Ratio

The Sharpe Ratio measures **risk-adjusted return** — how much excess return you receive per unit of total risk (volatility).

$$
\text{Sharpe Ratio} = \frac{R_p - R_f}{\sigma_p}
$$

- $R_p$: Annualized portfolio return
- $R_f$: Risk-free rate (set to 3.5 % in this tool)
- $\sigma_p$: Annualized portfolio standard deviation

**Interpretation:** A Sharpe Ratio above 1.0 is generally considered good; above 2.0 is very good. A higher Sharpe means you're being compensated more for the risk you're taking.

---

### Portfolio Beta (β)

Beta measures a portfolio's **sensitivity to market movements**, using the S&P 500 as the market proxy.

$$
\beta = \frac{\text{Cov}(R_p,\, R_m)}{\text{Var}(R_m)}
$$

- $\text{Cov}(R_p, R_m)$: Covariance between portfolio and market returns
- $\text{Var}(R_m)$: Variance of market returns

**Interpretation:**
| Beta | Meaning |
|---|---|
| β = 1.0 | Moves in line with the market |
| β > 1.0 | More volatile than the market (amplifies market moves) |
| β < 1.0 | Less volatile than the market (dampens market moves) |
| β < 0 | Moves inversely to the market |

---

### Maximum Drawdown (MDD)

Maximum Drawdown captures the **largest peak-to-trough decline** in portfolio value over the analyzed period.

$$
\text{MDD} = \frac{\text{Trough} - \text{Peak}}{\text{Peak}}
$$

**Interpretation:** A Max Drawdown of −30 % means the portfolio lost 30 % from its highest point before recovering. This metric is critical for understanding **downside risk** and worst-case scenarios an investor would have experienced.

---

## 📄 License

This project is released under the [MIT License](LICENSE).

---

## 🙏 Acknowledgments

- Market data provided by [Yahoo Finance](https://finance.yahoo.com/) via the [yfinance](https://github.com/ranaroussi/yfinance) library.
- Built with the incredible open-source Python data ecosystem.

> **Disclaimer:** This tool is for **educational and informational purposes only**. It does not constitute financial advice. Past performance does not guarantee future results.
