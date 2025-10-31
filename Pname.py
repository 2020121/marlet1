# app.py

import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta

# --- CONFIGURE ---
API_KEY = "YOUR_API_KEY"  # replace with your key
API_ENDPOINT = "https://api.hasdata.com/scrape/google/news"  # example endpoint, adjust per provider :contentReference[oaicite:3]{index=3}
HEADERS = {
    "x-api-key": API_KEY,
    "Content-Type": "application/json"
}

# Example F&O stocks (symbols or keywords). Adjust as per your market/country.
FNO_STOCKS = ["RELIANCE", "TCS", "HDFC", "INFY", "ICICI"]  

TIME_HORIZONS = {
    "1 week": 7,
    "1 month": 30,
    "3 months": 90,
    "6 months": 180
}

# --- helper functions ---
def fetch_news_for_stock(stock_keyword: str, days: int):
    """
    Fetch news for a given stock keyword in last `days` days.
    Returns list of articles or empty list.
    """
    # compute date filter
    to_date = datetime.utcnow()
    from_date = to_date - timedelta(days=days)
    params = {
        "q": stock_keyword,
        "hl": "en",     # language english
        "gl": "US",     # geographic/region; adjust as needed
        "after": from_date.strftime("%Y-%m-%d"),
        "before": to_date.strftime("%Y-%m-%d")
    }

    resp = requests.get(API_ENDPOINT, headers=HEADERS, params=params)
    if resp.status_code == 200:
        data = resp.json()
        # assume data["articles"] or similar
        return data.get("articles", [])
    else:
        st.error(f"Error fetching news for {stock_keyword}: {resp.status_code} {resp.text}")
        return []

def make_dataframe(articles: list, stock: str, horizon: str):
    """
    Create DataFrame from articles list, annotate with stock & horizon.
    """
    if not articles:
        return pd.DataFrame()
    df = pd.json_normalize(articles)
    df["stock"] = stock
    df["horizon"] = horizon
    # ensure published date is parsed
    if "date" in df.columns:
        df["publishedAt"] = pd.to_datetime(df["date"])
    elif "publishedAt" in df.columns:
        df["publishedAt"] = pd.to_datetime(df["publishedAt"])
    else:
        df["publishedAt"] = pd.NaT
    return df[["stock", "horizon", "title", "description", "link", "publishedAt"]]

# --- UI / Streamlit app ---
def main():
    st.set_page_config(page_title="F&O Stocks News", layout="wide")
    st.title("F&O Stocks News Dashboard")

    st.markdown("This app shows recent news for selected F&O stocks over various time-horizons.")

    stocks_input = st.text_input("Enter stock keywords (comma separated)", ",".join(FNO_STOCKS))
    stocks = [s.strip() for s in stocks_input.split(",") if s.strip()]

    # select time horizons
    selected_horizons = st.multiselect("Select time horizons", list(TIME_HORIZONS.keys()), default=list(TIME_HORIZONS.keys()))

    if st.button("Fetch News"):
        all_dfs = []
        with st.spinner("Fetching news..."):
            for stock in stocks:
                for horizon in selected_horizons:
                    days = TIME_HORIZONS[horizon]
                    articles = fetch_news_for_stock(stock, days)
                    df = make_dataframe(articles, stock, horizon)
                    if not df.empty:
                        all_dfs.append(df)
        if all_dfs:
            result_df = pd.concat(all_dfs, ignore_index=True)
            # sort by published date descending
            result_df = result_df.sort_values(by="publishedAt", ascending=False)
            st.dataframe(result_df)
            # Optionally allow download
            csv = result_df.to_csv(index=False)
            st.download_button("Download as CSV", csv, file_name="fno_news.csv", mime="text/csv")
        else:
            st.write("No news found for the given inputs/parameters.")

    st.markdown("---")
    st.markdown("**Note:** Using a third-party Google News-scraper API. Adjust the endpoint, parameters & your key accordingly.")

if __name__ == "__main__":
    main()
