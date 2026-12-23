
import streamlit as st
import pandas as pd
import plotly.express as px
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from macro import get_fred

# NEWS CATEGORIES
NEWS_CATEGORIES = {
    "Global Markets": "global financial markets stocks bonds",
    "Equities": "stock market corporate earnings",
    "Foreign Exchange": "forex dollar yen euro pound",
    "Federal Reserve": "Federal Reserve interest rates",
    "Fixed Income": "US Treasury bonds yields",
    "Commodities": "oil gold commodity markets",
    "Cryptocurrency": "bitcoin cryptocurrency markets",
    "AI & Technology": "artificial intelligence technology stocks",
    "Economic Data": "US inflation GDP unemployment"
}

# RETRIEVE NEWS
@st.cache_data(ttl=900, show_spinner=False)
def get_news(query):

    encoded = urllib.parse.quote(query + " when:7d")

    url = (
        "https://news.google.com/rss/search"
        f"?q={encoded}&hl=en-US&gl=US&ceid=US:en"
    )

    try:
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(
            request, timeout=15
        ) as response:
            root = ET.fromstring(response.read())

        articles = []

        for item in root.findall(".//item"):

            title = item.findtext("title", "")
            link = item.findtext("link", "")
            published = item.findtext("pubDate", "")
            source = item.findtext("source", "Unknown")

            if not link.startswith("https://"):
                continue

            articles.append({
                "Title": title,
                "Link": link,
                "Published": published,
                "Source": source
            })

        return articles[:20]

    except Exception:
        return []


# DISPLAY NEWS ARTICLES
def display_articles(articles, limit=10):

    if not articles:
        st.warning("News feed temporarily unavailable.")
        return

    for article in articles[:limit]:

        with st.container(border=True):

            st.subheader(article["Title"])

            st.caption(
                f'{article["Source"]} | '
                f'{article["Published"]}'
            )

            st.link_button(
                "Read Article",
                article["Link"]
            )


# FINANCIAL NEWS PAGE
def show_news():

    st.header("Financial News Center")

    st.caption(
        "Recent financial headlines from Google News RSS."
    )

    category = st.selectbox(
        "Select News Category",
        list(NEWS_CATEGORIES.keys())
    )

    custom_search = st.text_input(
        "Search a Company or Topic",
        placeholder="Oracle, Federal Reserve, Nvidia..."
    )

    query = (
        custom_search.strip()
        if custom_search.strip()
        else NEWS_CATEGORIES[category]
    )

    articles = get_news(query)

    st.subheader(
        f"Latest Headlines — {custom_search or category}"
    )

    display_articles(articles, limit=15)

    st.divider()

    st.caption(
        "Headlines are aggregated through Google News RSS. "
        "Articles may require a publisher subscription."
    )


# MORNING MARKET BRIEFING
def show_briefing(snapshot):

    st.header("Daily Market Briefing")

    st.caption(
        "Generated: "
        + datetime.now(timezone.utc).strftime(
            "%B %d, %Y | %H:%M UTC"
        )
    )

    if not snapshot.empty:

        st.subheader("Market Movers")

        excluded = [
            "13-Week Treasury",
            "5-Year Treasury",
            "10-Year Treasury",
            "30-Year Treasury"
        ]

        movers = snapshot[
            ~snapshot["Asset"].isin(excluded)
        ].dropna(subset=["Change"])

        if not movers.empty:

            strongest = movers.loc[
                movers["Change"].idxmax()
            ]

            weakest = movers.loc[
                movers["Change"].idxmin()
            ]

            c1, c2 = st.columns(2)

            c1.metric(
                "Strongest Price Movement",
                strongest["Asset"],
                f'{strongest["Change"]:+.2f}%'
            )

            c2.metric(
                "Weakest Price Movement",
                weakest["Asset"],
                f'{weakest["Change"]:+.2f}%'
            )

            st.caption(
                "Based on each asset's latest available "
                "daily observation. Market sessions differ."
            )

            fig = px.bar(
                movers.sort_values("Change"),
                x="Change",
                y="Asset",
                orientation="h",
                color="Change",
                color_continuous_scale=[
                    "#ef4444",
                    "#64748b",
                    "#22c55e"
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

            st.plotly_chart(
                fig, use_container_width=True
            )

        st.subheader("Key Market Indicators")

        st.dataframe(
            snapshot[[
                "Asset",
                "Price",
                "Change",
                "Date"
            ]].round(4),
            hide_index=True,
            use_container_width=True
        )

    else:
        st.warning("Market data unavailable.")

    st.divider()

    # ECONOMIC BACKDROP
    st.subheader("Economic Backdrop")

    indicators = [
        ("Effective Fed Funds Rate", "FEDFUNDS"),
        ("Unemployment Rate", "UNRATE"),
        ("2-Year Treasury", "DGS2"),
        ("10-Year Treasury", "DGS10")
    ]

    columns = st.columns(4)

    for i, (name, series) in enumerate(indicators):

        with columns[i]:

            data = get_fred(series)

            if not data.empty:

                latest = data["Value"].iloc[-1]

                st.metric(
                    name,
                    f"{latest:.2f}%"
                )

                st.caption(
                    f"Observation: "
                    f"{data.index[-1]:%Y-%m-%d}"
                )

            else:
                st.metric(name, "Unavailable")

    st.divider()

    st.subheader("Headlines to Watch")

    articles = get_news(
        NEWS_CATEGORIES["Global Markets"]
    )

    display_articles(articles, limit=5)

    st.divider()

    st.subheader("Daily Analyst Checklist")

    st.checkbox("Review global equity performance")
    st.checkbox("Review Treasury yields and yield spreads")
    st.checkbox("Review major currency pairs")
    st.checkbox("Review commodity price movements")
    st.checkbox("Read major financial headlines")
    st.checkbox("Check upcoming economic releases")
    st.checkbox("Form an independent market outlook")

    st.caption(
        "Checklist progress is temporary and is not "
        "saved permanently."
    )


# ECONOMIC CALENDAR
def show_calendar():

    st.header("Economic Calendar")

    st.caption(
        "Key economic releases and official schedules."
    )

    events = [
        {
            "Event": "FOMC Interest Rate Decision",
            "Frequency": "8 scheduled meetings per year",
            "Impact": "High",
            "Watch": "USD, Treasuries, equities"
        },
        {
            "Event": "Consumer Price Index (CPI)",
            "Frequency": "Monthly",
            "Impact": "High",
            "Watch": "USD, yields, equities"
        },
        {
            "Event": "Nonfarm Payrolls",
            "Frequency": "Monthly",
            "Impact": "High",
            "Watch": "USD, Treasuries, equities"
        },
        {
            "Event": "PCE Inflation",
            "Frequency": "Monthly",
            "Impact": "High",
            "Watch": "Fed expectations, yields"
        },
        {
            "Event": "GDP Growth",
            "Frequency": "Quarterly estimates",
            "Impact": "High",
            "Watch": "Equities, USD, yields"
        },
        {
            "Event": "Initial Jobless Claims",
            "Frequency": "Weekly",
            "Impact": "Moderate",
            "Watch": "USD, labor market"
        },
        {
            "Event": "Retail Sales",
            "Frequency": "Monthly",
            "Impact": "Moderate",
            "Watch": "Consumer stocks, USD"
        }
    ]

    st.dataframe(
        pd.DataFrame(events),
        hide_index=True,
        use_container_width=True
    )

    st.divider()

    st.subheader("Official Release Calendars")

    calendars = [
        (
            "Federal Reserve — FOMC Meetings",
            "https://www.federalreserve.gov/"
            "monetarypolicy/fomccalendars.htm"
        ),
        (
            "Bureau of Labor Statistics",
            "https://www.bls.gov/schedule/"
        ),
        (
            "Bureau of Economic Analysis",
            "https://www.bea.gov/news/schedule"
        ),
        (
            "FRED Economic Releases",
            "https://fred.stlouisfed.org/releases/calendar"
        ),
        (
            "European Central Bank",
            "https://www.ecb.europa.eu/press/calendars/"
            "mgcgc/html/index.en.html"
        ),
        (
            "US Census Bureau Economic Indicators",
            "https://www.census.gov/economic-indicators/"
        )
    ]

    for name, url in calendars:

        with st.container(border=True):
            st.write(name)
            st.link_button("View Official Schedule", url)

    st.divider()

    st.subheader("Why These Events Matter")

    with st.expander("Inflation Releases"):
        st.write(
            "Higher-than-expected inflation can increase "
            "expectations of tighter monetary policy, "
            "potentially raising Treasury yields and "
            "strengthening the dollar."
        )

    with st.expander("Employment Releases"):
        st.write(
            "Employment data helps investors assess "
            "economic strength and potential changes "
            "in Federal Reserve policy."
        )

    with st.expander("Central Bank Decisions"):
        st.write(
            "Currency and bond markets react to changes "
            "in interest rates and expectations for "
            "future monetary policy."
        )

    st.caption(
        "This page provides release frequencies and "
        "official calendar links, not a synchronized "
        "live calendar of upcoming release times."
    )
