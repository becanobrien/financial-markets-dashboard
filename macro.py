
import streamlit as st
import pandas as pd
import plotly.express as px

# Federal Reserve Economic Data series
INDICATORS = {
    "Federal Funds Rate": "FEDFUNDS",
    "CPI": "CPIAUCSL",
    "Core CPI": "CPILFESL",
    "Unemployment Rate": "UNRATE",
    "Real GDP": "GDPC1",
    "Nonfarm Payrolls": "PAYEMS",
    "Consumer Sentiment": "UMCSENT",
    "Fed Balance Sheet": "WALCL",
    "10Y-2Y Spread": "T10Y2Y",
    "10Y-3M Spread": "T10Y3M"
}

TREASURIES = {
    "1M": "DGS1MO",
    "3M": "DGS3MO",
    "6M": "DGS6MO",
    "1Y": "DGS1",
    "2Y": "DGS2",
    "3Y": "DGS3",
    "5Y": "DGS5",
    "7Y": "DGS7",
    "10Y": "DGS10",
    "20Y": "DGS20",
    "30Y": "DGS30"
}

@st.cache_data(ttl=3600, show_spinner=False)
def get_fred(series_id):
    url = (
        "https://fred.stlouisfed.org/graph/"
        f"fredgraph.csv?id={series_id}"
    )

    try:
        data = pd.read_csv(url)
        data.columns = ["Date", "Value"]
        data["Date"] = pd.to_datetime(data["Date"])
        data["Value"] = pd.to_numeric(
            data["Value"], errors="coerce"
        )

        return (
            data.dropna()
            .set_index("Date")
            .sort_index()
        )

    except Exception:
        return pd.DataFrame(columns=["Value"])


def show_macro():

    st.header("Macroeconomic Intelligence")
    st.caption("Federal Reserve Economic Data (FRED)")

    metrics = [
        ("Federal Funds Rate", "FEDFUNDS", "level", "%"),
        ("CPI Inflation YoY", "CPIAUCSL", "yoy", "%"),
        ("Core CPI Inflation YoY", "CPILFESL", "yoy", "%"),
        ("Unemployment Rate", "UNRATE", "level", "%"),
        ("Real GDP Growth YoY", "GDPC1", "gdp", "%"),
        ("10Y-2Y Spread", "T10Y2Y", "spread", "bps"),
        ("10Y-3M Spread", "T10Y3M", "spread", "bps"),
        ("Consumer Sentiment", "UMCSENT", "level", "")
    ]

    columns = st.columns(4)

    for i, (name, series, kind, unit) in enumerate(metrics):

        with columns[i % 4]:

            data = get_fred(series)

            if data.empty:
                st.metric(name, "Unavailable")
                continue

            values = data["Value"]

            if kind == "yoy":
                values = values.pct_change(12) * 100

            elif kind == "gdp":
                values = values.pct_change(4) * 100

            elif kind == "spread":
                values = values * 100

            values = values.dropna()

            if values.empty:
                st.metric(name, "Unavailable")
                continue

            latest = values.iloc[-1]

            st.metric(name, f"{latest:,.2f} {unit}")
            st.caption(
                f"Observation: {values.index[-1]:%Y-%m-%d}"
            )

    st.divider()

    st.subheader("Economic Indicator Explorer")

    selected = st.selectbox(
        "Select Economic Indicator",
        list(INDICATORS.keys())
    )

    years = st.selectbox(
        "Historical Period",
        [1, 3, 5, 10, 20],
        index=2,
        format_func=lambda x: f"{x} Years"
    )

    data = get_fred(INDICATORS[selected])

    if not data.empty:

        data = data.copy()
        chart_title = selected

        if selected in ["CPI", "Core CPI"]:
            data["Value"] = (
                data["Value"].pct_change(12) * 100
            )
            chart_title += " Inflation YoY (%)"

        elif selected == "Real GDP":
            data["Value"] = (
                data["Value"].pct_change(4) * 100
            )
            chart_title += " Growth YoY (%)"

        elif selected in [
            "10Y-2Y Spread", "10Y-3M Spread"
        ]:
            data["Value"] *= 100
            chart_title += " (bps)"

        cutoff = (
            data.index.max()
            - pd.DateOffset(years=years)
        )

        data = data.loc[data.index >= cutoff].dropna()

        fig = px.line(
            data,
            x=data.index,
            y="Value",
            title=chart_title
        )

        fig.update_traces(
            line_color="#38bdf8",
            line_width=2
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0b1120",
            plot_bgcolor="#0b1120",
            height=450,
            xaxis_title="Date",
            yaxis_title=chart_title
        )

        st.plotly_chart(fig, use_container_width=True)

        st.download_button(
            "Download Economic Data",
            data.to_csv(),
            file_name=f"{INDICATORS[selected]}.csv",
            mime="text/csv"
        )

    else:
        st.warning("Economic data unavailable.")

    st.divider()

    st.subheader("US Treasury Yield Curve")

    treasury_data = {}

    for maturity, series in TREASURIES.items():
        data = get_fred(series)

        if not data.empty:
            treasury_data[maturity] = data["Value"]

    if len(treasury_data) == len(TREASURIES):

        aligned = pd.DataFrame(treasury_data).dropna()

        if not aligned.empty:

            latest = aligned.iloc[-1]

            curve = pd.DataFrame({
                "Maturity": latest.index,
                "Yield": latest.values
            })

            fig = px.line(
                curve,
                x="Maturity",
                y="Yield",
                markers=True
            )

            fig.update_traces(
                line_color="#38bdf8",
                line_width=3
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0b1120",
                plot_bgcolor="#0b1120",
                height=400,
                yaxis_title="Treasury Yield (%)"
            )

            st.plotly_chart(
                fig, use_container_width=True
            )

            st.caption(
                f"Common observation date: "
                f"{aligned.index[-1]:%Y-%m-%d}"
            )

            spread = (latest["10Y"] - latest["2Y"]) * 100

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "2-Year Treasury",
                f'{latest["2Y"]:.2f}%'
            )

            c2.metric(
                "10-Year Treasury",
                f'{latest["10Y"]:.2f}%'
            )

            c3.metric(
                "10Y-2Y Spread",
                f"{spread:+.1f} bps"
            )

            if spread < 0:
                st.info(
                    "The 10Y-2Y yield curve is inverted."
                )
            else:
                st.info(
                    "The 10Y-2Y yield spread is nonnegative."
                )

        else:
            st.warning("No common Treasury observation date.")

    else:
        st.warning("Some Treasury series are unavailable.")

    st.divider()

    st.caption(
        "Source: Federal Reserve Economic Data (FRED), "
        "Federal Reserve Bank of St. Louis. Economic data "
        "may be delayed or revised."
    )
