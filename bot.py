
import feedparser
import requests
import time
import hashlib
import os

# --- Configuration --- #
TELEGRAM_BOT_TOKEN = "8763749556:AAFQo8EqZUaSsKYK7uQPpQ75Jd9qQROrE8w"
TELEGRAM_CHAT_ID = "8146193350"

RSS_FEEDS = {
    "WSJ Markets": "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
    "WSJ World": "https://feeds.a.dj.com/rss/RSSWorldNews.xml",
    "MarketWatch": "https://www.marketwatch.com/rss/topstories",
    "Yahoo Finance": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
    "Federal Reserve": "https://www.federalreserve.gov/feeds/press_all.xml",
    "BLS PPI": "https://www.bls.gov/feed/ppi.rss",
    "BLS CPI": "https://www.bls.gov/feed/cpi.rss",
    "BLS Employment": "https://www.bls.gov/feed/empsit.rss",
}

KEYWORDS = [
    "cpi", "ppi", "unemployment", "fed rate", "interest rate", "gdp", "stock market",
    "recession", "inflation", "economic growth", "central bank", "dow jones", "s&p 500",
    "nasdaq", "earnings", "fiscal policy", "monetary policy", "jobs report", "nonfarm",
    "payroll", "consumer price", "producer price", "federal reserve", "fomc", "rate hike",
    "rate cut", "treasury", "bond yield", "trade deficit", "retail sales", "housing starts",
    "oil price", "crude oil", "market crash", "bear market", "bull market", "correction"
]

SENT_NEWS_FILE = os.path.expanduser("~/sent_news_hashes.txt")

# --- Functions --- #
def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()  # Raise an exception for HTTP errors
        print(f"Message sent: {message[:50]}...")
    except requests.exceptions.RequestException as e:
        print(f"Error sending message: {e}")

def load_sent_news_hashes():
    if os.path.exists(SENT_NEWS_FILE):
        with open(SENT_NEWS_FILE, "r") as f:
            return set(f.read().splitlines())
    return set()

def save_sent_news_hash(news_hash):
    with open(SENT_NEWS_FILE, "a") as f:
        f.write(news_hash + "\n")

def clean_html(html_content):
    # Very basic HTML cleaning - remove HTML tags
    import re
    clean = re.compile('<.*?>')
    return re.sub(clean, '', html_content)

def check_for_news():
    sent_hashes = load_sent_news_hashes()
    new_news_found = False

    for source_name, feed_url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(feed_url)
            for entry in feed.entries:
                title = entry.title
                summary = clean_html(entry.summary) if hasattr(entry, 'summary') else ""
                link = entry.link

                # Create a unique hash for the news item
                news_hash = hashlib.md5(f"{title}{link}".encode('utf-8')).hexdigest()

                if news_hash in sent_hashes:
                    continue  # Skip if already sent

                # Check for keywords in title or summary (case-insensitive)
                if any(keyword.lower() in title.lower() or keyword.lower() in summary.lower() for keyword in KEYWORDS):
                    message = (
                        f"<b>Source:</b> {source_name}\n"
                        f"<b>Headline:</b> {title}\n"
                        f"<b>Summary:</b> {summary[:200]}...\n"
                        f"<a href='{link}'>Read More</a>"
                    )
                    send_telegram_message(message)
                    save_sent_news_hash(news_hash)
                    new_news_found = True
                    time.sleep(1) # Avoid hitting Telegram API limits too quickly

        except Exception as e:
            print(f"Error processing feed {source_name} ({feed_url}): {e}")

    if not new_news_found:
        print("No new relevant news found.")

# --- Main execution loop (for local testing or always-on tasks) --- #
if __name__ == "__main__":
    print("Starting financial news bot...")
    # This loop is for local testing or if running as an "always-on" task.
    # For PythonAnywhere scheduled tasks, the script will run once and exit.
    # The scheduled task itself handles the 5-minute interval.
    check_for_news()
    print("Bot finished checking for news.")

