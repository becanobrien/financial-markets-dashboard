import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from macro import show_macro
from news import show_news, show_briefing, show_calendar
from auth import show_auth, require_login
from research import (
    show_journal,
    show_watchlist,
    show_portfolio
)

# PAGE CONFIGURATION
st.set_page_config(
    page_title="Global Markets Terminal",
    page_icon="📈",
    layout="wide"
)

# CUSTOM DESIGN
st.markdown("""
<style>
    .stApp {
        background-color: #0b1120;
        color: #e2e8f0;
    }
    [data-testid="stSidebar"] {
        background-color: #111827;
    }
    [data-testid="stMetric"] {
        background-color: #151e2e;
        border: 1px solid #263449;
        padding: 16px;
        border-radius: 8px;
    }
    h1, h2, h3 {
        color: #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

# MARKET INSTRUMENTS
EQUITIES = {
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "Dow Jones": "^DJI",
    "Russell 2000": "^RUT",
    "FTSE 100": "^FTSE",
    "Nikkei 225": "^N225"
}

FX = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "JPY=X",
    "USD/CHF": "CHF=X",
    "USD/CAD": "CAD=X",
    "AUD/USD": "AUDUSD=X",
    "US Dollar Index": "DX-Y.NYB"
}

BONDS = {
    "13-Week Treasury": "^IRX",
    "5-Year Treasury": "^FVX",
    "10-Year Treasury": "^TNX",
    "30-Year Treasury": "^TYX"
}

COMMODITIES = {
    "Gold": "GC=F",
    "Silver": "SI=F",
    "WTI Crude Oil": "CL=F",
    "Brent Crude Oil": "BZ=F",
    "Natural Gas": "NG=F",
    "Copper": "HG=F"
}

CRYPTO = {
    "Bitcoin": "BTC-USD",
    "Ethereum": "ETH-USD",
    "Solana": "SOL-USD"
}

MARKETS = {
    **EQUITIES,
    **FX,
    **BONDS,
    **COMMODITIES,
    **CRYPTO,
    "VIX": "^VIX"
}

OVERVIEW = {
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "Dow Jones": "^DJI",
    "10-Year Treasury": "^TNX",
    "VIX": "^VIX",
    "USD/JPY": "JPY=X",
    "GBP/USD": "GBPUSD=X",
    "EUR/USD": "EURUSD=X",
    "Gold": "GC=F",
    "WTI Crude Oil": "CL=F",
    "Bitcoin": "BTC-USD",
    "US Dollar Index": "DX-Y.NYB"
}

# DATA RETRIEVAL
@st.cache_data(ttl=300, show_spinner=False)
def get_data(ticker, period="1mo"):
    try:
        data = yf.Ticker(ticker).history(
            period=period,
            auto_adjust=False
        )
        return data.dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()

def market_snapshot(markets):
    results = []

    for name, ticker in markets.items():
        data = get_data(ticker, "5d")

        if len(data) >= 2:
            latest = float(data["Close"].iloc[-1])
            previous = float(data["Close"].iloc[-2])

            change = (
                (latest / previous - 1) * 100
                if previous != 0 else float("nan")
            )

            results.append({
                "Asset": name,
                "Price": latest,
                "Change": change,
                "Basis Points": (latest - previous) * 100,
                "Date": data.index[-1].strftime("%Y-%m-%d")
            })

    return pd.DataFrame(results)

# MARKET METRICS
def show_metrics(markets):
    snapshot = market_snapshot(markets)
    columns = st.columns(4)

    for i, (name, ticker) in enumerate(markets.items()):
        with columns[i % 4]:

            if snapshot.empty:
                st.metric(name, "Unavailable")
                continue

            match = snapshot[snapshot["Asset"] == name]

            if match.empty:
                st.metric(name, "Unavailable")
                continue

            row = match.iloc[0]

            if name in BONDS:
                value = f'{row["Price"]:.2f}%'
                delta = f'{row["Basis Points"]:+.1f} bps'

            elif name in FX and name not in [
                "USD/JPY", "US Dollar Index"
            ]:
                value = f'{row["Price"]:.4f}'
                delta = f'{row["Change"]:+.2f}%'

            else:
                value = f'{row["Price"]:,.2f}'
                delta = f'{row["Change"]:+.2f}%'

            st.metric(name, value, delta)
            st.caption(f'Observation: {row["Date"]}')

    return snapshot

# HISTORICAL CHARTS
def historical_chart(name, ticker, period):
    data = get_data(ticker, period)

    if data.empty:
        st.warning("Historical data unavailable.")
        return

    data = data.copy()

    data["MA20"] = data["Close"].rolling(20).mean()
    data["MA50"] = data["Close"].rolling(50).mean()

    chart_type = st.radio(
        "Chart type",
        ["Line", "Candlestick"],
        horizontal=True
    )

    show_ma = st.checkbox("Show moving averages")

    fig = go.Figure()

    if chart_type == "Candlestick":
        fig.add_trace(go.Candlestick(
            x=data.index,
            open=data["Open"],
            high=data["High"],
            low=data["Low"],
            close=data["Close"],
            name=name
        ))
    else:
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data["Close"],
            mode="lines",
            name=name,
            line=dict(color="#38bdf8", width=2)
        ))

    if show_ma:
        fig.add_trace(go.Scatter(
            x=data.index,
            y=data["MA20"],
            name="20-Day MA",
            line=dict(color="#f59e0b")
        ))

        fig.add_trace(go.Scatter(
            x=data.index,
            y=data["MA50"],
            name="50-Day MA",
            line=dict(color="#a78bfa")
        ))

    fig.update_layout(
        template="plotly_dark",
        height=500,
        title=name,
        paper_bgcolor="#0b1120",
        plot_bgcolor="#0b1120",
        xaxis_rangeslider_visible=False,
        hovermode="x unified",
        yaxis_title="Yield (%)" if name in BONDS else "Price"
    )

    st.plotly_chart(fig, use_container_width=True)

    # PERFORMANCE ANALYTICS
    close = data["Close"]
    daily_returns = close.pct_change().dropna()

    if len(close) > 1:

        c1, c2, c3, c4 = st.columns(4)

        if name in BONDS:
            c1.metric(
                "Yield Change",
                f"{(close.iloc[-1] - close.iloc[0]) * 100:+.1f} bps"
            )
            c2.metric(
                "Daily Yield Volatility",
                f"{close.diff().std() * 100:.2f} bps"
            )
        else:
            total_return = (
                close.iloc[-1] / close.iloc[0] - 1
            ) * 100

            trading_days = 365 if name in CRYPTO else 252

            volatility = (
                daily_returns.std() *
                trading_days ** 0.5 * 100
            )

            c1.metric("Price Return", f"{total_return:+.2f}%")
            c2.metric("Annualized Volatility", f"{volatility:.2f}%")

        c3.metric("Period High", f"{data['High'].max():,.2f}")
        c4.metric("Period Low", f"{data['Low'].min():,.2f}")

    with st.expander("Historical Data"):
        st.dataframe(
            data.sort_index(ascending=False),
            use_container_width=True
        )

    st.download_button(
        "Download Historical Data (CSV)",
        data.to_csv(),
        file_name=f"{ticker}_historical_data.csv",
        mime="text/csv"
    )

# ASSET CLASS PAGE
def asset_page(title, markets, period):
    st.header(title)

    show_metrics(markets)

    st.divider()

    selected = st.selectbox(
        "Select an instrument",
        list(markets.keys())
    )

    historical_chart(
        selected,
        markets[selected],
        period
    )

# SIDEBAR
st.sidebar.title("GLOBAL MARKETS")
st.sidebar.caption("Intelligence & Analytics")

page = st.sidebar.radio(
    "Navigation",
    [
        "Morning Briefing",
        "Market Overview",
        "Equities",
        "Foreign Exchange",
        "Fixed Income",
        "Commodities",
        "Cryptocurrency",
        "Macroeconomics",
        "Risk Analytics",
        "Financial News",
        "Economic Calendar",
        "Market Journal",
        "Investment Watchlist",
        "Portfolio Tracker",
        "Account"
    ],
    index=0
)

period = st.sidebar.selectbox(
    "Historical Time Period",
    ["5d", "1mo", "3mo", "6mo", "1y", "5y"],
    index=2
)

if st.sidebar.button("Refresh Market Data"):
    st.cache_data.clear()
    st.rerun()

st.sidebar.divider()
st.sidebar.caption("Developed by Becan O'Brien")
st.sidebar.caption("Version 6.0")

# MAIN HEADER
st.title("Global Markets Terminal")
st.caption("Cross-Asset Market Intelligence & Financial Analytics")

# MARKET OVERVIEW
if page == "Market Overview":

    st.header("Market Snapshot")
    snapshot = show_metrics(OVERVIEW)

    st.divider()
    st.subheader("Cross-Asset Performance")

    if not snapshot.empty:

        performance = snapshot[
            ~snapshot["Asset"].isin(BONDS.keys())
        ].sort_values("Change")

        fig = px.bar(
            performance,
            x="Change",
            y="Asset",
            orientation="h",
            color="Change",
            color_continuous_scale=[
                "#ef4444", "#64748b", "#22c55e"
            ],
            color_continuous_midpoint=0,
            labels={"Change": "Price Change (%)"}
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b1120",
            plot_bgcolor="#0b1120",
            height=450,
            coloraxis_showscale=False
        )

        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    selected = st.selectbox(
        "Explore Historical Performance",
        list(MARKETS.keys())
    )

    historical_chart(selected, MARKETS[selected], period)

# EQUITIES
elif page == "Equities":
    asset_page("Global Equity Markets", EQUITIES, period)

# FOREIGN EXCHANGE
elif page == "Foreign Exchange":
    asset_page("Foreign Exchange Markets", FX, period)

# FIXED INCOME
elif page == "Fixed Income":

    st.header("US Treasury Markets")

    snapshot = show_metrics(BONDS)

    st.subheader("Treasury Yield Curve")

    if not snapshot.empty:

        curve = snapshot.copy()

        curve["Maturity"] = curve["Asset"].map({
            "13-Week Treasury": 0.25,
            "5-Year Treasury": 5,
            "10-Year Treasury": 10,
            "30-Year Treasury": 30
        })

        curve = curve.sort_values("Maturity")

        fig = px.line(
            curve,
            x="Maturity",
            y="Price",
            markers=True,
            labels={
                "Maturity": "Maturity (Years)",
                "Price": "Yield (%)"
            }
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b1120",
            plot_bgcolor="#0b1120",
            height=400
        )

        st.plotly_chart(fig, use_container_width=True)

        st.caption(
            "Indicative curve using available Yahoo Finance "
            "yield indices. Not an official Treasury curve."
        )

    st.divider()

    selected = st.selectbox(
        "Select Treasury Maturity",
        list(BONDS.keys())
    )

    historical_chart(selected, BONDS[selected], period)

# COMMODITIES
elif page == "Commodities":
    asset_page("Commodity Markets", COMMODITIES, period)

# CRYPTOCURRENCY
elif page == "Cryptocurrency":
    asset_page("Digital Asset Markets", CRYPTO, period)

# MACROECONOMICS
elif page == "Macroeconomics":
    show_macro()

# RISK ANALYTICS
elif page == "Risk Analytics":

    st.header("Cross-Asset Risk Analytics")

    choices = [
        name for name in MARKETS
        if name not in BONDS
    ]

    selected_assets = st.multiselect(
        "Select Assets to Compare",
        choices,
        default=[
            "S&P 500",
            "NASDAQ",
            "Gold",
            "Bitcoin",
            "US Dollar Index"
        ]
    )

    prices = {}

    for name in selected_assets:

        data = get_data(MARKETS[name], period)

        if not data.empty:

            series = data["Close"].copy()
            series.index = pd.to_datetime(
                series.index.date
            )

            prices[name] = series

    if len(prices) >= 2:

        price_data = pd.DataFrame(prices).dropna()

        if len(price_data) >= 3:

            normalized = (
                price_data / price_data.iloc[0] * 100
            )

            st.subheader("Relative Performance")

            fig = px.line(
                normalized,
                labels={
                    "value": "Indexed Price (Start = 100)",
                    "index": "Date"
                }
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0b1120",
                plot_bgcolor="#0b1120",
                height=450
            )

            st.plotly_chart(fig, use_container_width=True)

            returns = price_data.pct_change().dropna()

            st.subheader("Return Correlation Matrix")

            correlation = returns.corr()

            fig = px.imshow(
                correlation,
                text_auto=".2f",
                color_continuous_scale="RdBu",
                zmin=-1,
                zmax=1
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0b1120",
                height=500
            )

            st.plotly_chart(fig, use_container_width=True)

            st.subheader("Risk and Return Summary")

            summary = pd.DataFrame({
                "Price Return (%)": (
                    price_data.iloc[-1] /
                    price_data.iloc[0] - 1
                ) * 100,
                "Annualized Volatility (%)":
                    returns.std() * 252 ** 0.5 * 100,
                "Maximum Drawdown (%)": (
                    price_data /
                    price_data.cummax() - 1
                ).min() * 100
            })

            st.dataframe(
                summary.round(2),
                use_container_width=True
            )

            st.caption(
                "Analytics use common observation dates "
                "and a 252-period annualization assumption. "
                "Markets may close at different times."
            )

        else:
            st.warning("Insufficient overlapping historical data.")

    else:
        st.info("Select at least two available assets.")


# MORNING BRIEFING
elif page == "Morning Briefing":
    show_briefing(market_snapshot(OVERVIEW))

# FINANCIAL NEWS
elif page == "Financial News":
    show_news()

# ECONOMIC CALENDAR
elif page == "Economic Calendar":
    show_calendar()


# MARKET JOURNAL
elif page == "Market Journal":
    if require_login():
        show_journal()

# INVESTMENT WATCHLIST
elif page == "Investment Watchlist":
    if require_login():
        show_watchlist()

# PORTFOLIO TRACKER
elif page == "Portfolio Tracker":
    if require_login():
        show_portfolio()

# ACCOUNT
elif page == "Account":
    show_auth()


# FOOTER
st.divider()
st.caption(
    "Source: Yahoo Finance via yfinance. Data may be delayed "
    "or incomplete. Returns exclude dividends and trading costs. "
    "For educational and informational purposes only."
)

# FOOTER
st.divider()
st.caption(
    "Source: Yahoo Finance via yfinance. Data may be delayed "
    "or incomplete. Returns exclude dividends and trading costs. "
    "For educational and informational purposes only."
)
