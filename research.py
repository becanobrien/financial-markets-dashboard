
import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.express as px

from datetime import date

# SESSION STORAGE
def initialize_storage():

    if "journal" not in st.session_state:
        st.session_state.journal = []

    if "watchlist" not in st.session_state:
        st.session_state.watchlist = []

    if "portfolio" not in st.session_state:
        st.session_state.portfolio = []


# MARKET DATA
@st.cache_data(ttl=300, show_spinner=False)
def get_prices(ticker, period="1y"):

    try:
        data = yf.Ticker(ticker).history(
            period=period,
            auto_adjust=False
        )

        return data.dropna(subset=["Close"])

    except Exception:
        return pd.DataFrame()


# IMPORT AND EXPORT
def manage_records(key, columns):

    records = pd.DataFrame(
        st.session_state[key],
        columns=columns
    )

    st.download_button(
        "Download Records",
        records.to_csv(index=False),
        file_name=f"{key}.csv",
        mime="text/csv",
        key=f"download_{key}"
    )

    uploaded = st.file_uploader(
        "Import Saved Records",
        type=["csv"],
        key=f"upload_{key}"
    )

    if uploaded is not None:

        if st.button(
            "Restore Records",
            key=f"restore_{key}"
        ):

            try:
                data = pd.read_csv(uploaded)

                if set(columns).issubset(data.columns):

                    st.session_state[key] = (
                        data[columns]
                        .fillna("")
                        .to_dict("records")
                    )

                    st.rerun()

                else:
                    st.error("Invalid file format.")

            except Exception:
                st.error("Unable to import records.")

    st.caption(
        "Records are stored temporarily in your session. "
        "Download your CSV before leaving the application."
    )


# DAILY MARKET JOURNAL
def show_journal():

    initialize_storage()

    st.header("Daily Market Journal")

    st.caption(
        "Develop independent market views and track "
        "your reasoning over time."
    )

    with st.form("journal_form"):

        entry_date = st.date_input(
            "Date", value=date.today()
        )

        sentiment = st.selectbox(
            "Overall Market Outlook",
            ["Bullish", "Neutral", "Bearish"]
        )

        events = st.text_area(
            "Major Economic and Market Events"
        )

        equities = st.text_area(
            "Equity Market Observations"
        )

        fx = st.text_area(
            "Foreign Exchange Observations"
        )

        bonds = st.text_area(
            "Treasury and Interest Rate Observations"
        )

        thesis = st.text_area(
            "Market Thesis and Predictions"
        )

        risks = st.text_area(
            "Key Risks and Upcoming Catalysts"
        )

        confidence = st.slider(
            "Confidence in Your Outlook",
            1, 10, 5
        )

        submitted = st.form_submit_button(
            "Save Journal Entry"
        )

        if submitted:

            st.session_state.journal.append({
                "Date": str(entry_date),
                "Sentiment": sentiment,
                "Events": events,
                "Equities": equities,
                "FX": fx,
                "Bonds": bonds,
                "Thesis": thesis,
                "Risks": risks,
                "Confidence": confidence
            })

            st.success("Entry added to your session.")

    st.divider()
    st.subheader("Previous Journal Entries")

    for entry in reversed(st.session_state.journal):

        with st.expander(
            f'{entry["Date"]} — {entry["Sentiment"]}'
        ):

            for key, value in entry.items():
                st.markdown(f"**{key}**")
                st.text(str(value))

    manage_records(
        "journal",
        [
            "Date", "Sentiment", "Events",
            "Equities", "FX", "Bonds",
            "Thesis", "Risks", "Confidence"
        ]
    )


# INVESTMENT WATCHLIST
def show_watchlist():

    initialize_storage()

    st.header("Investment Watchlist")

    with st.form("watchlist_form"):

        ticker = st.text_input(
            "Stock Ticker",
            placeholder="ORCL, NVDA, AAPL..."
        ).upper().strip()

        target = st.number_input(
            "Research Target Price ($)",
            min_value=0.0,
            value=0.0
        )

        conviction = st.selectbox(
            "Research Conviction",
            ["Low", "Medium", "High"]
        )

        thesis = st.text_area("Investment Thesis")

        risks = st.text_area("Investment Risks")

        submitted = st.form_submit_button(
            "Add to Watchlist"
        )

        if submitted:

            if not ticker:
                st.error("Enter a ticker symbol.")

            else:

                st.session_state.watchlist.append({
                    "Ticker": ticker,
                    "Target": target,
                    "Conviction": conviction,
                    "Thesis": thesis,
                    "Risks": risks
                })

                st.success(f"{ticker} added.")

    st.divider()

    results = []

    for item in st.session_state.watchlist:

        ticker = item["Ticker"]
        data = get_prices(ticker, "5d")

        if not data.empty:

            price = float(data["Close"].iloc[-1])

            try:
                target = float(item["Target"])
            except (ValueError, TypeError):
                target = 0

            upside = (
                (target / price - 1) * 100
                if target > 0 and price > 0
                else None
            )

            results.append({
                "Ticker": ticker,
                "Price ($)": price,
                "Target ($)": target,
                "Implied Upside (%)": upside,
                "Conviction": item["Conviction"],
                "Observation": str(data.index[-1].date())
            })

        else:

            results.append({
                "Ticker": ticker,
                "Price ($)": None,
                "Conviction": item["Conviction"]
            })

    if results:

        st.dataframe(
            pd.DataFrame(results).round(2),
            hide_index=True,
            use_container_width=True
        )

    st.subheader("Investment Research")

    for item in st.session_state.watchlist:

        with st.expander(item["Ticker"]):

            st.markdown("**Investment Thesis**")
            st.text(str(item["Thesis"]))

            st.markdown("**Investment Risks**")
            st.text(str(item["Risks"]))

    if st.session_state.watchlist:

        choices = [
            f'{i + 1}: {item["Ticker"]}'
            for i, item in enumerate(
                st.session_state.watchlist
            )
        ]

        selected = st.selectbox(
            "Remove Watchlist Entry",
            choices
        )

        if st.button("Remove Selected Entry"):

            index = int(selected.split(":")[0]) - 1

            st.session_state.watchlist.pop(index)
            st.rerun()

    manage_records(
        "watchlist",
        [
            "Ticker", "Target", "Conviction",
            "Thesis", "Risks"
        ]
    )


# HYPOTHETICAL PORTFOLIO
def show_portfolio():

    initialize_storage()

    st.header("Hypothetical Portfolio Tracker")

    st.caption(
        "Educational paper portfolio. "
        "No actual trades are executed."
    )

    with st.form("portfolio_form"):

        ticker = st.text_input(
            "Ticker Symbol",
            placeholder="SPY"
        ).upper().strip()

        shares = st.number_input(
            "Number of Shares",
            min_value=0.01,
            value=1.0
        )

        cost = st.number_input(
            "Purchase Price per Share ($)",
            min_value=0.01,
            value=100.0
        )

        submitted = st.form_submit_button(
            "Add Position"
        )

        if submitted:

            if ticker:

                st.session_state.portfolio.append({
                    "Ticker": ticker,
                    "Shares": shares,
                    "Cost": cost
                })

                st.success(f"{ticker} position added.")

            else:
                st.error("Enter a ticker symbol.")

    results = []
    missing = []

    for holding in st.session_state.portfolio:

        ticker = holding["Ticker"]

        try:
            shares = float(holding["Shares"])
            cost = float(holding["Cost"])

            if shares <= 0 or cost <= 0:
                raise ValueError()

        except (ValueError, TypeError):

            missing.append(ticker)
            continue

        data = get_prices(ticker, "5d")

        if data.empty:

            missing.append(ticker)
            continue

        price = float(data["Close"].iloc[-1])

        invested = shares * cost
        value = shares * price
        profit = value - invested

        results.append({
            "Ticker": ticker,
            "Shares": shares,
            "Cost Basis ($)": invested,
            "Market Price ($)": price,
            "Market Value ($)": value,
            "Unrealized P&L ($)": profit,
            "Return (%)": profit / invested * 100
        })

    if missing:

        st.warning(
            "Excluded positions with unavailable "
            "or invalid data: " + ", ".join(missing)
        )

    if results:

        portfolio = pd.DataFrame(results)

        invested = portfolio["Cost Basis ($)"].sum()
        value = portfolio["Market Value ($)"].sum()
        profit = value - invested

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Invested Capital",
            f"${invested:,.2f}"
        )

        c2.metric(
            "Market Value",
            f"${value:,.2f}"
        )

        c3.metric(
            "Unrealized P&L",
            f"${profit:,.2f}"
        )

        c4.metric(
            "Portfolio Return",
            f"{profit / invested * 100:+.2f}%"
        )

        st.dataframe(
            portfolio.round(2),
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Portfolio Allocation")

        fig = px.pie(
            portfolio,
            names="Ticker",
            values="Market Value ($)",
            hole=0.55
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b1120",
            height=450
        )

        st.plotly_chart(
            fig, use_container_width=True
        )

        st.caption(
            "Totals include priced positions only. "
            "Returns exclude dividends, fees and taxes."
        )

    if st.session_state.portfolio:

        choices = [
            f'{i + 1}: {item["Ticker"]}'
            for i, item in enumerate(
                st.session_state.portfolio
            )
        ]

        selected = st.selectbox(
            "Remove Position", choices
        )

        if st.button("Remove Selected Position"):

            index = int(selected.split(":")[0]) - 1

            st.session_state.portfolio.pop(index)
            st.rerun()

    manage_records(
        "portfolio",
        ["Ticker", "Shares", "Cost"]
    )

    st.caption(
        "Designed for hypothetical USD-denominated "
        "equity and ETF positions."
    )
