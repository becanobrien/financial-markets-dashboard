
import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.express as px

from datetime import date
import math
import re

from database import get_supabase
from auth import get_user


# DATABASE CONFIGURATION

FIELDS = {
    "market_journal": {
        "Date": "entry_date",
        "Sentiment": "sentiment",
        "Events": "events",
        "Equities": "equities",
        "FX": "fx",
        "Bonds": "bonds",
        "Thesis": "thesis",
        "Risks": "risks",
        "Confidence": "confidence"
    },
    "watchlist": {
        "Ticker": "ticker",
        "Target": "target",
        "Conviction": "conviction",
        "Thesis": "thesis",
        "Risks": "risks"
    },
    "portfolio": {
        "Ticker": "ticker",
        "Shares": "shares",
        "Cost": "cost"
    }
}


def research_context(table):
    user = get_user()

    if user is None:
        st.warning("Please sign in to access your research.")
        st.stop()

    client = get_supabase()
    uid = str(user.id)
    scope = f"research_{table}_{uid}"

    notice = st.session_state.pop(
        f"{scope}_notice", None
    )

    if notice:
        st.success(notice)

    return client, uid, scope


# DATABASE OPERATIONS

def load_records(client, table, uid):
    records = []
    offset = 0

    try:
        while True:
            response = (
                client.table(table)
                .select("*")
                .eq("user_id", uid)
                .order("created_at", desc=True)
                .order("id", desc=True)
                .range(offset, offset + 499)
                .execute()
            )

            batch = response.data or []

            if not batch:
                break

            records.extend(batch)
            offset += len(batch)

        return records

    except Exception:
        st.error(
            "Unable to load your saved records. "
            "Please try again later."
        )
        st.stop()


def insert_records(client, table, uid, records):
    try:
        payload = [
            {**record, "user_id": uid}
            for record in records
        ]

        client.table(table).insert(payload).execute()

        return True

    except Exception:
        st.error(
            "Could not confirm the database save. "
            "Refresh your records before trying again."
        )
        return False


def delete_record(client, table, uid, record_id):
    try:
        response = (
            client.table(table)
            .delete()
            .eq("id", record_id)
            .eq("user_id", uid)
            .execute()
        )

        return bool(response.data)

    except Exception:
        st.error("Unable to confirm deletion.")
        return False


# INPUT VALIDATION

def valid_ticker(value):
    ticker = str(value).strip().upper()

    if not re.fullmatch(
        r"[A-Z0-9][A-Z0-9.-]{0,19}", ticker
    ):
        raise ValueError("Enter a valid stock or ETF ticker.")

    return ticker


def valid_number(value, minimum=0, positive=False):
    number = float(value)

    if not math.isfinite(number):
        raise ValueError("Enter a finite number.")

    if number < minimum or (positive and number <= 0):
        raise ValueError("Invalid numerical value.")

    return number


def validate_record(table, record):
    result = dict(record)

    if table == "market_journal":
        result["entry_date"] = date.fromisoformat(
            str(result["entry_date"])
        ).isoformat()

        if result["sentiment"] not in [
            "Bullish", "Neutral", "Bearish"
        ]:
            raise ValueError("Invalid market sentiment.")

        confidence = float(result["confidence"])

        if not confidence.is_integer() or not 1 <= confidence <= 10:
            raise ValueError("Confidence must be between 1 and 10.")

        result["confidence"] = int(confidence)

    elif table == "watchlist":
        result["ticker"] = valid_ticker(result["ticker"])

        result["target"] = valid_number(
            result["target"] or 0
        )

        if result["conviction"] not in [
            "Low", "Medium", "High"
        ]:
            raise ValueError("Invalid conviction value.")

    elif table == "portfolio":
        result["ticker"] = valid_ticker(result["ticker"])

        result["shares"] = valid_number(
            result["shares"], positive=True
        )

        result["cost"] = valid_number(
            result["cost"], positive=True
        )

    for value in result.values():
        if isinstance(value, str) and len(value) > 5000:
            raise ValueError("A text field exceeds 5,000 characters.")

    return result


def save_record(client, table, uid, record):
    try:
        validated = validate_record(table, record)

    except (ValueError, TypeError, OverflowError) as exc:
        st.warning(str(exc))
        return False

    return insert_records(
        client, table, uid, [validated]
    )


# PUBLIC MARKET DATA

@st.cache_data(ttl=300, show_spinner=False)
def get_prices(ticker, period="5d"):
    try:
        data = yf.Ticker(ticker).history(
            period=period,
            auto_adjust=False
        )

        return data.dropna(subset=["Close"])

    except Exception:
        return pd.DataFrame()


def latest_price(ticker):
    data = get_prices(ticker)

    if data.empty:
        return None, None

    price = float(data["Close"].iloc[-1])

    if not math.isfinite(price) or price <= 0:
        return None, None

    return price, str(data.index[-1].date())


# CSV IMPORT AND EXPORT

def manage_records(client, table, uid, scope, records):
    st.divider()
    st.subheader("Import and Export")

    mapping = FIELDS[table]

    export_data = pd.DataFrame(
        [
            {
                label: record.get(column)
                for label, column in mapping.items()
            }
            for record in records
        ],
        columns=list(mapping.keys())
    )

    filename = (
        "journal.csv"
        if table == "market_journal"
        else f"{table}.csv"
    )

    st.download_button(
        "Download Records",
        export_data.to_csv(index=False),
        file_name=filename,
        mime="text/csv",
        key=f"{scope}_download"
    )

    uploaded = st.file_uploader(
        "Import Saved Records",
        type=["csv"],
        key=f"{scope}_upload"
    )

    if uploaded is not None:
        st.caption(
            "Importing appends records to your account. "
            "Existing records are not overwritten. "
            "Importing the same file twice may create duplicates."
        )

        if st.button(
            "Import and Append Records",
            key=f"{scope}_import"
        ):
            try:
                if uploaded.size > 5_000_000:
                    raise ValueError("CSV file is too large.")

                data = pd.read_csv(
                    uploaded,
                    dtype=str,
                    keep_default_na=False
                )

                if not set(mapping).issubset(data.columns):
                    raise ValueError("CSV column names do not match.")

                if len(data) == 0 or len(data) > 500:
                    raise ValueError(
                        "Import between 1 and 500 records at a time."
                    )

                payload = []

                for _, row in data.iterrows():
                    record = {
                        column: row[label]
                        for label, column in mapping.items()
                    }

                    payload.append(
                        validate_record(table, record)
                    )

                if insert_records(client, table, uid, payload):
                    st.session_state[f"{scope}_notice"] = (
                        f"{len(payload)} records imported successfully."
                    )
                    st.rerun()

            except Exception:
                st.error(
                    "Unable to import this CSV. "
                    "Check its columns and values."
                )

    st.caption(
        "Saved records are stored in your Supabase account. "
        "CSV downloads can be used as independent backups."
    )


# RECORD DELETION

def remove_saved_record(
    client, table, uid, scope, records, label_function
):
    if not records:
        return

    lookup = {
        record["id"]: f"{i + 1}. {label_function(record)}"
        for i, record in enumerate(records)
    }

    selected = st.selectbox(
        "Select Record to Remove",
        list(lookup.keys()),
        format_func=lambda record_id: lookup[record_id],
        key=f"{scope}_remove"
    )

    confirm = st.checkbox(
        "Confirm permanent deletion of selected record",
        key=f"{scope}_confirm_delete"
    )

    if st.button(
        "Delete Selected Record",
        disabled=not confirm,
        key=f"{scope}_delete"
    ):
        if delete_record(client, table, uid, selected):
            st.session_state[f"{scope}_notice"] = (
                "Record deleted successfully."
            )
            st.rerun()
        else:
            st.warning("No deletion was confirmed.")


# DAILY MARKET JOURNAL

def show_journal():
    st.header("Daily Market Journal")

    client, uid, scope = research_context(
        "market_journal"
    )

    st.caption(
        "Develop independent market views and track "
        "your reasoning over time."
    )

    with st.form(f"{scope}_form"):

        entry_date = st.date_input(
            "Date",
            value=date.today(),
            key=f"{scope}_date"
        )

        sentiment = st.selectbox(
            "Overall Market Outlook",
            ["Bullish", "Neutral", "Bearish"],
            key=f"{scope}_sentiment"
        )

        events = st.text_area(
            "Major Economic and Market Events",
            key=f"{scope}_events"
        )

        equities = st.text_area(
            "Equity Market Observations",
            key=f"{scope}_equities"
        )

        fx = st.text_area(
            "Foreign Exchange Observations",
            key=f"{scope}_fx"
        )

        bonds = st.text_area(
            "Treasury and Interest Rate Observations",
            key=f"{scope}_bonds"
        )

        thesis = st.text_area(
            "Market Thesis and Predictions",
            key=f"{scope}_thesis"
        )

        risks = st.text_area(
            "Key Risks and Upcoming Catalysts",
            key=f"{scope}_risks"
        )

        confidence = st.slider(
            "Confidence in Your Outlook",
            1, 10, 5,
            key=f"{scope}_confidence"
        )

        submitted = st.form_submit_button(
            "Save Journal Entry"
        )

    if submitted:
        record = {
            "entry_date": str(entry_date),
            "sentiment": sentiment,
            "events": events,
            "equities": equities,
            "fx": fx,
            "bonds": bonds,
            "thesis": thesis,
            "risks": risks,
            "confidence": confidence
        }

        if save_record(
            client, "market_journal", uid, record
        ):
            st.success(
                "Journal entry saved to your account."
            )

    records = load_records(
        client, "market_journal", uid
    )

    st.divider()
    st.subheader("Previous Journal Entries")

    if not records:
        st.info("You have no saved journal entries yet.")

    for record in records:
        with st.expander(
            f'{record["entry_date"]} — {record["sentiment"]}'
        ):
            for label, column in FIELDS["market_journal"].items():
                st.markdown(f"**{label}**")
                st.text(str(record.get(column) or ""))

    remove_saved_record(
        client,
        "market_journal",
        uid,
        scope,
        records,
        lambda r: f'{r["entry_date"]} — {r["sentiment"]}'
    )

    manage_records(
        client, "market_journal", uid, scope, records
    )


# INVESTMENT WATCHLIST

def show_watchlist():
    st.header("Investment Watchlist")

    client, uid, scope = research_context("watchlist")

    st.caption("Track USD-denominated stocks and ETFs.")

    with st.form(f"{scope}_form"):

        ticker = st.text_input(
            "Stock Ticker",
            placeholder="ORCL, NVDA, AAPL...",
            key=f"{scope}_ticker"
        )

        target = st.number_input(
            "Research Target Price ($)",
            min_value=0.0,
            value=0.0,
            key=f"{scope}_target"
        )

        conviction = st.selectbox(
            "Research Conviction",
            ["Low", "Medium", "High"],
            key=f"{scope}_conviction"
        )

        thesis = st.text_area(
            "Investment Thesis",
            key=f"{scope}_thesis"
        )

        risks = st.text_area(
            "Investment Risks",
            key=f"{scope}_risks"
        )

        submitted = st.form_submit_button(
            "Add to Watchlist"
        )

    if submitted:
        record = {
            "ticker": ticker,
            "target": target,
            "conviction": conviction,
            "thesis": thesis,
            "risks": risks
        }

        if save_record(
            client, "watchlist", uid, record
        ):
            st.success("Watchlist entry saved to your account.")

    records = load_records(client, "watchlist", uid)

    st.divider()

    results = []

    for item in records:
        ticker = item["ticker"]
        price, observation = latest_price(ticker)
        target = float(item["target"] or 0)

        upside = (
            (target / price - 1) * 100
            if price and target > 0
            else None
        )

        results.append({
            "Ticker": ticker,
            "Price ($)": price,
            "Target ($)": target,
            "Implied Upside (%)": upside,
            "Conviction": item["conviction"],
            "Observation": observation
        })

    if results:
        st.dataframe(
            pd.DataFrame(results).round(2),
            hide_index=True,
            use_container_width=True
        )
    else:
        st.info("Your watchlist is empty.")

    st.subheader("Investment Research")

    for item in records:
        with st.expander(item["ticker"]):
            st.markdown("**Investment Thesis**")
            st.text(item["thesis"] or "")

            st.markdown("**Investment Risks**")
            st.text(item["risks"] or "")

    remove_saved_record(
        client,
        "watchlist",
        uid,
        scope,
        records,
        lambda r: r["ticker"]
    )

    manage_records(
        client, "watchlist", uid, scope, records
    )


# HYPOTHETICAL PORTFOLIO TRACKER

def show_portfolio():
    st.header("Hypothetical Portfolio Tracker")

    client, uid, scope = research_context("portfolio")

    st.caption(
        "Educational paper portfolio for USD-denominated "
        "stocks and ETFs. No real trades are executed."
    )

    with st.form(f"{scope}_form"):

        ticker = st.text_input(
            "Ticker Symbol",
            placeholder="SPY",
            key=f"{scope}_ticker"
        )

        shares = st.number_input(
            "Number of Shares",
            min_value=0.01,
            value=1.0,
            key=f"{scope}_shares"
        )

        cost = st.number_input(
            "Purchase Price per Share ($)",
            min_value=0.01,
            value=100.0,
            key=f"{scope}_cost"
        )

        submitted = st.form_submit_button(
            "Add Position"
        )

    if submitted:
        record = {
            "ticker": ticker,
            "shares": shares,
            "cost": cost
        }

        if save_record(
            client, "portfolio", uid, record
        ):
            st.success("Position saved to your account.")

    records = load_records(client, "portfolio", uid)

    results = []
    missing = []

    for holding in records:
        ticker = holding["ticker"]
        shares = float(holding["shares"])
        cost = float(holding["cost"])

        price, observation = latest_price(ticker)

        if price is None:
            missing.append(ticker)
            continue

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
            "Return (%)": profit / invested * 100,
            "Observation": observation
        })

    st.divider()

    if missing:
        st.warning(
            "Excluded positions with unavailable prices: "
            + ", ".join(missing)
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

        allocation = (
            portfolio.groupby("Ticker", as_index=False)
            ["Market Value ($)"].sum()
        )

        fig = px.pie(
            allocation,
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
            fig,
            use_container_width=True
        )

        st.caption(
            "Totals include priced positions only. "
            "Returns exclude dividends, fees and taxes."
        )

    elif not records:
        st.info("You have no saved portfolio positions.")

    remove_saved_record(
        client,
        "portfolio",
        uid,
        scope,
        records,
        lambda r: f'{r["ticker"]} — {r["shares"]} shares'
    )

    manage_records(
        client, "portfolio", uid, scope, records
    )
