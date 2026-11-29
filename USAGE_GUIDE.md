# 🚀 Quick Usage Guide - Panen Tweet

## 🎯 How to Use Panen Tweet Quickly

### Method 1: Using pip install (Recommended)

#### Step 1: Install Package

```bash
pip install panen-tweet
```

#### Step 2: Run CLI

```bash
panen-tweet
```

#### Step 3: Follow Instructions

The program will ask you to input:

1. **Auth token** (copied from x.com cookies)
2. **Keyword** (e.g., "python programming")
3. **Number of tweets** per session (e.g., 100)
4. **Start date** (e.g., 2024-01-01)
5. **End date** (e.g., 2024-01-07)
6. **Interval days** (e.g., 1)
7. **Language** (e.g., en or id — blank for all languages)
8. **Tweet type** (1=Top, 2=Latest)
9. **Auto-resume** (y/n — resume from an interrupted run)
10. **Download media** (y/n — save tweet images to a folder)

#### Step 4: Wait for Process to Finish

The program will:

- Automatically scrape tweets
- Save them to a CSV file
- Remove duplicates

**Output:** A CSV file in the same folder formatted as `tweets_[keyword]_[type]_[date].csv`

---

### Method 2: Using main.py Script

If you haven't installed the package or want to do development:

```bash
# Install dependencies
pip install pandas selenium webdriver-manager requests

# Run script
python main.py
```

Then follow the same instructions as Method 1.

> **Note:** `main.py` is a legacy standalone script kept for reference. It lacks the
> auto-resume and media-download features that the installed `panen-tweet` package has.
> Prefer Method 1 or Method 3 for full functionality.

---

### Method 3: Import as a Library

To integrate into your Python code:

```python
from panen_tweet import TwitterScraper
import datetime

# Setup (replace with your token)
scraper = TwitterScraper(
    auth_token="your_auth_token_here",
    headless=True  # False to see the browser
)

# Scraping
df = scraper.scrape_with_date_range(
    keyword="python",
    target_per_session=50,
    start_date=datetime.datetime(2024, 1, 1),
    end_date=datetime.datetime(2024, 1, 3),
    interval_days=1,
    lang='en',
    search_type='latest'
)

# Save
if df is not None:
    scraper.save_to_csv(df, "result.csv")
```

---

## 🔑 How to Get Auth Token

### Visual Guide:

1. **Open x.com** and login
2. **Press F12** → Developer Tools will open
3. **Click the "Application" tab** (Chrome) or "Storage" (Firefox)
4. On the left sidebar:
   - Expand **Cookies**
   - Click **`https://x.com`**
5. In the cookies table, look for **`auth_token`**
6. **Click** on that row
7. **Copy value** at the bottom or right-click → Copy value
8. **Paste** the token when prompted by the program

### 🎥 Screenshot Location:

```
Developer Tools (F12)
└── Application tab
    └── Storage
        └── Cookies
            └── https://x.com
                └── auth_token  ← Copy this value
```

---

## 💡 Real Usage Examples

### Example 1: Scraping Indonesian Tweets about "AI"

```bash
panen-tweet
```

Input:

- Auth token: `[paste your token]`
- Keyword: `AI artificial intelligence`
- Amount: `100`
- Start date: `2024-01-01`
- End date: `2024-01-07`
- Interval: `1`
- Language: `id`
- Type: `2` (Latest)

Output: `tweets_AIartificialintelligence_latest_20240101-20240107.csv`

### Example 2: Scraping Top Tweets about "Python"

Input:

- Keyword: `python programming`
- Amount: `50`
- Date: Dec 2024
- Language: `en`
- Type: `1` (Top)

### Example 3: Research on a Brand/Product

Input:

- Keyword: `iPhone 15`
- Amount: `200`
- Period: 1 week
- Language: `en`
- Type: `2` (Latest - for sentiment analysis)

---

## ⚙️ Usage Tips

### 1. For Large Datasets

- Use a small interval (1 day)
- Target per session: 50-100 tweets
- Do not rush

### 2. Avoiding Rate Limit

- Pause time: 5-10 seconds
- Interval between sessions: auto 10 seconds
- Do not run multiple instances

### 3. Effective Filters

- Use specific keywords
- Leave language blank (`lang=None`) when scraping recent date ranges — X's `lang:` operator often returns 0 results on recent dates
- Choose Top for quality, Latest for quantity

### 4. Token Security

```bash
# Use environment variable (safer)
$env:TWITTER_AUTH_TOKEN = "your_token"
panen-tweet
```

---

## 🐛 Quick Troubleshooting

| Problem               | Solution                                 |
| --------------------- | ---------------------------------------- |
| "Command not found"   | Reinstall: `pip install panen-tweet`     |
| "No tweets found"     | Check keyword, date, token, or set `lang=None` |
| "WebDriver error"     | Install Chrome browser                   |
| "Auth invalid"        | Get a new token from x.com               |
| Browser doesn't open  | Normal (headless mode)                   |

---

## 📊 Output CSV Format

The CSV file will contain the columns:

- `username` - User's name
- `handle` - @username
- `timestamp` - Time posted
- `tweet_text` - Tweet content (empty for media-only tweets)
- `url` - Link to tweet
- `reply_count` - Number of replies
- `retweet_count` - Number of RTs
- `like_count` - Number of likes
- `media_urls` - Media URLs separated by `;` (empty when the tweet has no media)

The file is appended to across sessions and saved with a UTF-8 BOM so Excel opens
it correctly.

Import into Excel/Google Sheets for further analysis!

---

## 🆘 Need Help?

- **Full README**: [README.md](README.md)
- **GitHub Issues**: [Issues](https://github.com/Dhaniaaa/panen-tweet/issues)
- **Email**: rhamadhanigb19@gmail.com

---

**Happy scraping! 🐦📊**
