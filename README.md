# Global Markets Terminal

An interactive financial research and market analytics platform developed to track global financial markets, analyze cross-asset relationships, and organize personal investment research.

**Current Version:** 6.0.0

**[Launch the Global Markets Terminal](https://becan-markets.streamlit.app)**

## Project Overview

The Global Markets Terminal combines financial market data, visualization, economic analysis, and personalized research tools within a single web application.

The project was developed to strengthen my understanding of global markets, financial analytics, macroeconomic relationships, and practical technology applications in finance.

## Features

### Market Intelligence

- Morning Briefing
- Market Overview
- Equities
- Foreign Exchange
- Fixed Income
- Commodities
- Cryptocurrency
- Macroeconomics
- Risk Analytics
- Financial News
- Economic Calendar

### Personal Research

- Market Journal
- Investment Watchlist
- Portfolio Tracker
- Individual Research Accounts

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Application development |
| Streamlit | Web application framework |
| Pandas | Financial data processing |
| Plotly | Interactive visualizations |
| yfinance | Financial market data |
| Supabase | Database and user authentication |
| PostgreSQL | Persistent research storage |
| GitHub | Version control and development |
| Streamlit Community Cloud | Application deployment |

## Authentication and Data Storage

Version 6.0 introduces individual user accounts and persistent cloud database storage.

Registered users can save their market journal entries, investment watchlists, and portfolio holdings. Supabase row-level security policies restrict access to records based on the authenticated user's identity.

## Version 6.0 Highlights

- Fifteen integrated navigation pages
- Individual user registration and authentication
- Persistent cloud-based research storage
- Account-specific journals, watchlists, and portfolios
- Cross-asset market analysis
- Interactive financial visualizations

## Running Locally

Install the required Python dependencies:

```bash
pip install -r requirements.txt
```

Configure a Supabase project with the required database tables, authentication settings, and row-level security policies.

Create a local `.streamlit/secrets.toml` file containing your Supabase project URL, publishable or anon key, and appropriate authentication redirect URL.

Never commit credentials to GitHub.

Launch the application:

```bash
streamlit run app.py
```

## Limitations

Market data may be delayed or incomplete. Portfolio calculations may exclude dividends and transaction costs. This application is intended for educational and informational purposes and does not execute financial transactions.

## Author

**Becan O'Brien**

Connecticut College | Economics & Finance

Interests: Global Markets, Investment Banking, Foreign Exchange, Asset Management, and Financial Technology.

## License

MIT License
