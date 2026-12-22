import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.express as px

# Page configuration
st.set_page_config(
    page_title="Global Markets Monitor",
    page_icon="📈",
    layout="wide"
)

# Dashboard heading
st.title("Global Markets Monitor")
st.caption("Financial Markets & Macroeconomic Intelligence")
st.markdown("Developed by Becan O'Brien")

# Market instruments
MARKETS = {
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "Dow Jones": "^DJI",
    "10-Year Treasury Yield": "^TNX",
    "VIX": "^VIX",
    "USD/JPY": "JPY=X",
    "GBP/USD": "GBPUSD=X",
    "EUR/USD": "EURUSD=X",
    "Gold": "GC=F",
    "WTI Crude Oil": "CL=F",
    "Bitcoin": "BTC-USD",
    "US Dollar Index": "DX-Y.NYB"
}

# Retrieve market data
@st.cache_data(ttl=300)
def get_data(ticker, period="1mo"):
    data = yf.Ticker(ticker).history(period=period)
    return data.dropna(subset=["Close"])

# Sidebar
st.sidebar.header("Dashboard Controls")

selected_market = st.sidebar.selectbox(
    "Select an asset",
    list(MARKETS.keys())
)

period = st.sidebar.selectbox(
    "Chart time period",
    ["5d", "1mo", "3mo", "6mo", "1y", "5y"],
    index=1
)

if st.sidebar.button("Refresh Market Data"):
    st.cache_data.clear()
    st.rerun()

# Market overview
st.header("Market Overview")

columns = st.columns(4)

for i, (name, ticker) in enumerate(MARKETS.items()):
    with columns[i % 4]:
        try:
            data = get_data(ticker, "5d")

            if len(data) >= 2:
                latest = float(data["Close"].iloc[-1])
                previous = float(data["Close"].iloc[-2])

                if name == "10-Year Treasury Yield":
                    value = f"{latest:.2f}%"
                    change = f"{(latest - previous) * 100:+.1f} bps"
                else:
                    pct = (latest / previous - 1) * 100
                    change = f"{pct:+.2f}%"

                    if name in ["GBP/USD", "EUR/USD"]:
                        value = f"{latest:.4f}"
                    else:
                        value = f"{latest:,.2f}"

                st.metric(name, value, change)
            else:
                st.metric(name, "Unavailable")

        except Exception:
            st.metric(name, "Unavailable")

st.divider()

# Historical chart
st.header("Historical Market Performance")

try:
    history = get_data(MARKETS[selected_market], period)

    if not history.empty:
        chart_data = history.reset_index()

        fig = px.line(
            chart_data,
            x=chart_data.columns[0],
            y="Close",
            title=f"{selected_market} - Historical Performance"
        )

        fig.update_layout(
            template="plotly_dark",
            height=450,
            xaxis_title="Date",
            yaxis_title="Yield (%)" if selected_market ==
            "10-Year Treasury Yield" else "Price / Index Level",
            hovermode="x unified"
        )

        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Historical Data")
        st.dataframe(
            history[["Open", "High", "Low", "Close"]]
            .sort_index(ascending=False),
            use_container_width=True
        )

    else:
        st.warning("No historical data available.")

except Exception:
    st.error("Unable to retrieve historical market data.")

st.divider()

st.caption(
    "Data source: Yahoo Finance. Market data may be delayed. "
    "For educational and informational purposes only."
)
