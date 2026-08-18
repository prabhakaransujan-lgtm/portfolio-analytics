"""
Portfolio Risk & Performance Analytics Tool
============================================
Interactive Streamlit dashboard that fetches live market data via yfinance,
computes institutional-grade risk/return metrics, and benchmarks a
user-defined portfolio against the S&P 500.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

# ──────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────
TRADING_DAYS = 252
RISK_FREE_RATE = 0.035  # 3.5 % annualized
BENCHMARK_TICKER = "SPY"
DEFAULT_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN"]

MODEL_PORTFOLIOS: dict[str, dict[str, float]] = {
    "Custom": {},
    "Bogleheads 3-Fund": {
        "VTI": 60.0,   # Total US Stock Market
        "VXUS": 30.0,  # Total International Stock
        "BND": 10.0,   # Total US Bond Market
    },
    "All-Weather (Ray Dalio)": {
        "VTI": 30.0,   # US Equities
        "TLT": 40.0,   # Long-Term Treasuries
        "IEI": 15.0,   # Intermediate Treasuries
        "GLD": 7.5,    # Gold
        "DBC": 7.5,    # Commodities
    },
    "Tech Heavyweight": {
        "AAPL": 25.0,  # Apple
        "MSFT": 25.0,  # Microsoft
        "GOOGL": 25.0, # Alphabet
        "NVDA": 25.0,  # Nvidia
    },
}

# ──────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="Portfolio Risk & Performance Analytics",
    page_icon="📊",
    layout="wide",
)


# ──────────────────────────────────────────────
# Helper: fetch & cache data
# ──────────────────────────────────────────────
@st.cache_data(show_spinner="Fetching market data …", ttl=900)
def fetch_prices(
    tickers: list[str],
    start: dt.date,
    end: dt.date,
) -> pd.DataFrame:
    """Download adjusted-close prices for *tickers* from Yahoo Finance.

    Returns a DataFrame indexed by date with one column per ticker.
    """
    all_tickers = tickers + [BENCHMARK_TICKER]
    raw = yf.download(
        all_tickers,
        start=start,
        end=end,
        auto_adjust=True,
        progress=False,
    )
    # yf.download returns MultiIndex columns when > 1 ticker
    if isinstance(raw.columns, pd.MultiIndex):
        prices = raw["Close"]
    else:
        prices = raw[["Close"]].rename(columns={"Close": all_tickers[0]})
    prices = prices.dropna()
    return prices


# ──────────────────────────────────────────────
# Financial metric helpers
# ──────────────────────────────────────────────
def annualized_return(cum_returns: pd.Series) -> float:
    total = cum_returns.iloc[-1]
    n_days = len(cum_returns)
    if n_days <= 1 or total <= 0:
        return 0.0
    return float((total ** (TRADING_DAYS / n_days)) - 1)


def annualized_volatility(daily_returns: pd.Series) -> float:
    return float(daily_returns.std() * np.sqrt(TRADING_DAYS))


def sharpe_ratio(ann_ret: float, ann_vol: float) -> float:
    if ann_vol == 0:
        return 0.0
    return (ann_ret - RISK_FREE_RATE) / ann_vol


def max_drawdown(cum_returns: pd.Series) -> float:
    running_max = cum_returns.cummax()
    drawdowns = (cum_returns - running_max) / running_max
    return float(drawdowns.min())


def portfolio_beta(
    port_daily: pd.Series,
    bench_daily: pd.Series,
) -> float:
    aligned = pd.concat([port_daily, bench_daily], axis=1).dropna()
    if aligned.shape[0] < 2:
        return 0.0
    cov_matrix = np.cov(aligned.iloc[:, 0], aligned.iloc[:, 1])
    var_bench = cov_matrix[1, 1]
    if var_bench == 0:
        return 0.0
    return float(cov_matrix[0, 1] / var_bench)


# ──────────────────────────────────────────────
# Sidebar – user inputs
# ──────────────────────────────────────────────
st.sidebar.title("⚙️  Portfolio Settings")

# ── Quick Start: Model Portfolios ──
st.sidebar.subheader("📋  Quick Start")


def _on_model_change():
    """Populate tickers and weights from the selected model portfolio."""
    name = st.session_state._model_select
    if name != "Custom":
        model = MODEL_PORTFOLIOS[name]
        st.session_state._ticker_input = ", ".join(model.keys())
        st.session_state._active_preset = dict(model)
        for tkr, w in model.items():
            st.session_state[f"_w_{tkr}"] = w
    else:
        st.session_state._ticker_input = ", ".join(DEFAULT_TICKERS)
        st.session_state._active_preset = {}
        equal_w = round(100.0 / len(DEFAULT_TICKERS), 1)
        for tkr in DEFAULT_TICKERS:
            st.session_state[f"_w_{tkr}"] = equal_w


st.sidebar.selectbox(
    "Model Portfolio",
    options=list(MODEL_PORTFOLIOS.keys()),
    key="_model_select",
    on_change=_on_model_change,
    help="Select a pre-built allocation strategy or choose **Custom**.",
)

# ── CSV / Excel Upload ──
uploaded_file = st.sidebar.file_uploader(
    "📁  Or upload a portfolio file",
    type=["csv", "xlsx", "xls"],
    help=(
        "File must contain a **Ticker** column and a **Weight** (%) column. "
        "A **Shares** or **Allocation** column is also accepted as the weight."
    ),
)

if uploaded_file is not None:
    file_id = f"{uploaded_file.name}_{uploaded_file.size}"
    if st.session_state.get("_last_csv_id") != file_id:
        st.session_state._last_csv_id = file_id
        try:
            if uploaded_file.name.endswith((".xlsx", ".xls")):
                df_upload = pd.read_excel(uploaded_file)
            else:
                df_upload = pd.read_csv(uploaded_file)

            df_upload.columns = df_upload.columns.str.strip().str.lower()

            # Identify weight column (accept several common names)
            weight_col = None
            for candidate in ("weight", "shares", "allocation", "pct", "%"):
                if candidate in df_upload.columns:
                    weight_col = candidate
                    break

            if "ticker" in df_upload.columns and weight_col is not None:
                csv_map: dict[str, float] = {}
                for _, row in df_upload.iterrows():
                    t = str(row["ticker"]).strip().upper()
                    w = float(row[weight_col])
                    if t:
                        csv_map[t] = round(w, 1)
                if csv_map:
                    st.session_state._ticker_input = ", ".join(csv_map.keys())
                    st.session_state._active_preset = dict(csv_map)
                    for tkr, w in csv_map.items():
                        st.session_state[f"_w_{tkr}"] = w
                    st.sidebar.success(
                        f"✅ Loaded {len(csv_map)} assets from **{uploaded_file.name}**"
                    )
                else:
                    st.sidebar.error("No valid rows found in the uploaded file.")
            else:
                found_cols = ", ".join(df_upload.columns.str.title())
                st.sidebar.error(
                    f"Need **Ticker** + **Weight** columns. Found: {found_cols}"
                )
        except Exception as exc:
            st.sidebar.error(f"Error reading file: {exc}")
    else:
        st.sidebar.info(f"📄  Using **{uploaded_file.name}**")

st.sidebar.markdown("---")

# ── Tickers ──
st.sidebar.subheader("📈  Portfolio Composition")

if "_ticker_input" not in st.session_state:
    st.session_state._ticker_input = ", ".join(DEFAULT_TICKERS)
if "_active_preset" not in st.session_state:
    st.session_state._active_preset = {}

tickers_input = st.sidebar.text_input(
    "Ticker symbols (comma-separated)",
    key="_ticker_input",
    help="Enter stock tickers separated by commas, e.g. AAPL, MSFT, TSLA",
)
tickers: list[str] = [
    t.strip().upper() for t in tickers_input.split(",") if t.strip()
]

if len(tickers) == 0:
    st.error("Please enter at least one ticker symbol.")
    st.stop()

st.sidebar.markdown("---")
st.sidebar.subheader("📅  Date Range")
col_s, col_e = st.sidebar.columns(2)
start_date = col_s.date_input(
    "Start",
    value=dt.date.today() - dt.timedelta(days=3 * 365),
    max_value=dt.date.today() - dt.timedelta(days=30),
)
end_date = col_e.date_input(
    "End",
    value=dt.date.today(),
    max_value=dt.date.today(),
)

if start_date >= end_date:
    st.error("Start date must be before end date.")
    st.stop()

# ── Weight sliders ──
st.sidebar.markdown("---")
st.sidebar.subheader("⚖️  Portfolio Weights (%)")

preset = st.session_state.get("_active_preset", {})
raw_weights: dict[str, float] = {}
for ticker in tickers:
    default_w = preset.get(ticker, round(100.0 / len(tickers), 1))
    raw_weights[ticker] = st.sidebar.slider(
        ticker,
        min_value=0.0,
        max_value=100.0,
        value=default_w,
        step=0.5,
        format="%.1f%%",
        key=f"_w_{ticker}",
    )

total_weight = sum(raw_weights.values())

# Show live weight status
if abs(total_weight - 100.0) < 0.01:
    st.sidebar.success(f"✅  Weights sum to {total_weight:.1f}%")
else:
    st.sidebar.warning(f"⚠️  Weights sum to {total_weight:.1f}% — must equal 100%")

weights = np.array([raw_weights[t] / 100.0 for t in tickers])

if abs(total_weight - 100.0) >= 0.5:
    st.error(
        f"Portfolio weights must sum to 100 %. Current total: **{total_weight:.1f} %**. "
        "Please adjust the sliders in the sidebar."
    )
    st.stop()

# Normalize tiny floating-point drift
weights = weights / weights.sum()

# ──────────────────────────────────────────────
# Fetch data
# ──────────────────────────────────────────────
try:
    prices = fetch_prices(tickers, start_date, end_date)
except Exception as exc:
    st.error(f"Failed to download data: {exc}")
    st.stop()

missing = [t for t in tickers if t not in prices.columns]
if missing:
    st.error(f"No data returned for: {', '.join(missing)}. Check the ticker symbols.")
    st.stop()

if BENCHMARK_TICKER not in prices.columns:
    st.error(f"Benchmark ({BENCHMARK_TICKER}) data not available for the selected range.")
    st.stop()

# ──────────────────────────────────────────────
# Compute returns & portfolio series
# ──────────────────────────────────────────────
daily_returns = prices.pct_change().dropna()

# Weighted portfolio daily return
port_daily_ret = (daily_returns[tickers] * weights).sum(axis=1)
port_daily_ret.name = "Portfolio"

# Cumulative growth (starting at $1)
port_cum = (1 + port_daily_ret).cumprod()
bench_cum = (1 + daily_returns[BENCHMARK_TICKER]).cumprod()

# ──────────────────────────────────────────────
# Metrics
# ──────────────────────────────────────────────
port_ann_ret = annualized_return(port_cum)
port_ann_vol = annualized_volatility(port_daily_ret)
port_sharpe = sharpe_ratio(port_ann_ret, port_ann_vol)
port_mdd = max_drawdown(port_cum)
port_beta = portfolio_beta(port_daily_ret, daily_returns[BENCHMARK_TICKER])

bench_ann_ret = annualized_return(bench_cum)
bench_ann_vol = annualized_volatility(daily_returns[BENCHMARK_TICKER])
bench_sharpe = sharpe_ratio(bench_ann_ret, bench_ann_vol)
bench_mdd = max_drawdown(bench_cum)

# ──────────────────────────────────────────────
# Main layout
# ──────────────────────────────────────────────
st.title("📊  Portfolio Risk & Performance Analytics")
st.caption(
    f"Benchmarked against **{BENCHMARK_TICKER}** · "
    f"{start_date.strftime('%b %d, %Y')} → {end_date.strftime('%b %d, %Y')} · "
    f"Risk-free rate: {RISK_FREE_RATE:.1%}"
)

# ── KPI cards ──
st.markdown("### Key Metrics")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Annualized Return", f"{port_ann_ret:.2%}", delta=f"{port_ann_ret - bench_ann_ret:+.2%} vs SPY")
k2.metric("Annualized Volatility", f"{port_ann_vol:.2%}")
k3.metric("Sharpe Ratio", f"{port_sharpe:.2f}", delta=f"{port_sharpe - bench_sharpe:+.2f} vs SPY")
k4.metric("Max Drawdown", f"{port_mdd:.2%}")
k5.metric("Portfolio Beta", f"{port_beta:.2f}")

st.markdown("---")

# ── Cumulative Growth Chart ──
st.markdown("### Cumulative Growth of $1 Invested")

fig_growth = go.Figure()
fig_growth.add_trace(
    go.Scatter(
        x=port_cum.index,
        y=port_cum.values,
        mode="lines",
        name="Portfolio",
        line=dict(color="#636EFA", width=2.5),
    )
)
fig_growth.add_trace(
    go.Scatter(
        x=bench_cum.index,
        y=bench_cum.values,
        mode="lines",
        name=f"{BENCHMARK_TICKER} (Benchmark)",
        line=dict(color="#EF553B", width=2, dash="dot"),
    )
)
fig_growth.update_layout(
    template="plotly_white",
    yaxis_title="Growth of $1",
    xaxis_title="",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=40, r=20, t=30, b=40),
    height=450,
)
st.plotly_chart(fig_growth, use_container_width=True)

# ── Drawdown Chart ──
st.markdown("### Underwater (Drawdown) Chart")

port_running_max = port_cum.cummax()
port_drawdown_series = (port_cum - port_running_max) / port_running_max

bench_running_max = bench_cum.cummax()
bench_drawdown_series = (bench_cum - bench_running_max) / bench_running_max

fig_dd = go.Figure()
fig_dd.add_trace(
    go.Scatter(
        x=port_drawdown_series.index,
        y=port_drawdown_series.values,
        fill="tozeroy",
        name="Portfolio",
        line=dict(color="#636EFA", width=1.5),
    )
)
fig_dd.add_trace(
    go.Scatter(
        x=bench_drawdown_series.index,
        y=bench_drawdown_series.values,
        fill="tozeroy",
        name=BENCHMARK_TICKER,
        line=dict(color="#EF553B", width=1.5),
    )
)
fig_dd.update_layout(
    template="plotly_white",
    yaxis_title="Drawdown",
    yaxis_tickformat=".0%",
    xaxis_title="",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    margin=dict(l=40, r=20, t=30, b=40),
    height=350,
)
st.plotly_chart(fig_dd, use_container_width=True)

# ── Side-by-side comparison table ──
st.markdown("### Portfolio vs Benchmark Summary")

summary_df = pd.DataFrame(
    {
        "Portfolio": [
            f"{port_ann_ret:.2%}",
            f"{port_ann_vol:.2%}",
            f"{port_sharpe:.2f}",
            f"{port_mdd:.2%}",
            f"{port_beta:.2f}",
        ],
        BENCHMARK_TICKER: [
            f"{bench_ann_ret:.2%}",
            f"{bench_ann_vol:.2%}",
            f"{bench_sharpe:.2f}",
            f"{bench_mdd:.2%}",
            "1.00",
        ],
    },
    index=[
        "Annualized Return",
        "Annualized Volatility",
        "Sharpe Ratio",
        "Max Drawdown",
        "Beta",
    ],
)
st.dataframe(summary_df, use_container_width=True)

# ── Individual asset returns ──
st.markdown("### Individual Asset Performance")

asset_metrics: list[dict[str, str]] = []
for t in tickers:
    t_cum = (1 + daily_returns[t]).cumprod()
    t_ret = annualized_return(t_cum)
    t_vol = annualized_volatility(daily_returns[t])
    t_sr = sharpe_ratio(t_ret, t_vol)
    t_mdd = max_drawdown(t_cum)
    t_beta = portfolio_beta(daily_returns[t], daily_returns[BENCHMARK_TICKER])
    asset_metrics.append(
        {
            "Ticker": t,
            "Weight": f"{raw_weights[t]:.1f}%",
            "Ann. Return": f"{t_ret:.2%}",
            "Ann. Volatility": f"{t_vol:.2%}",
            "Sharpe": f"{t_sr:.2f}",
            "Max Drawdown": f"{t_mdd:.2%}",
            "Beta": f"{t_beta:.2f}",
        }
    )

st.dataframe(
    pd.DataFrame(asset_metrics).set_index("Ticker"),
    use_container_width=True,
)

# ── Correlation heatmap ──
st.markdown("### Return Correlation Matrix")

corr = daily_returns[tickers].corr()

fig_corr = go.Figure(
    data=go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.index.tolist(),
        colorscale="RdBu_r",
        zmin=-1,
        zmax=1,
        text=corr.round(2).values,
        texttemplate="%{text}",
        textfont=dict(size=13),
    )
)
fig_corr.update_layout(
    template="plotly_white",
    height=400,
    margin=dict(l=40, r=20, t=30, b=40),
)
st.plotly_chart(fig_corr, use_container_width=True)

# ── Footer ──
st.markdown("---")
st.caption(
    "Data sourced from Yahoo Finance via yfinance. "
    "Past performance does not guarantee future results. "
    "This tool is for educational purposes only."
)
