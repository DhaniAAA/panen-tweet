"""
Core functionality for scraping Twitter/X
"""
import time
import pandas as pd
from urllib.parse import quote, urlparse, parse_qs
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
import datetime
import requests
import os

# Path segments that are x.com routes rather than user handles.
_ROUTE_PREFIXES = {"i", "web", "home", "search", "explore", "notifications", "messages"}


class TwitterScraper:
    """Main class for scraping Twitter/X"""

    def __init__(self, auth_token=None, scroll_pause_time=5, headless=True, chrome_binary_path=None):
        """
        Initialize TwitterScraper

        Args:
            auth_token (str): auth_token cookie for login
            scroll_pause_time (int): Pause time between scrolls (in seconds)
            headless (bool): Run browser in headless mode
            chrome_binary_path (str): Location of the Chrome executable (optional)
        """
        self.auth_token = auth_token
        self.scroll_pause_time = scroll_pause_time
        self.headless = headless
        self.chrome_binary_path = chrome_binary_path
        self.driver = None

    def setup_driver(self):
        """Setup Chrome WebDriver instance"""
        print("Attempting to setup WebDriver...")
        chrome_options = Options()

        if self.chrome_binary_path:
            chrome_options.binary_location = self.chrome_binary_path
            print(f"Using custom Chrome binary: {self.chrome_binary_path}")

        if self.headless:
            chrome_options.add_argument("--headless=new")

        # Core stability flags
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--log-level=3")

        # Anti-bot detection evasion
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # Extra flags for Linux/Colab/VPS stability
        import platform
        if platform.system() == "Linux":
            chrome_options.add_argument("--disable-setuid-sandbox")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-background-networking")
            chrome_options.add_argument("--disable-renderer-backgrounding")
            chrome_options.add_argument("--disable-background-timer-throttling")
            # NOTE: --single-process and --disable-software-rasterizer are excluded.
            # Disabling software rasterizer on headless Linux without GPU causes Chrome's renderer to crash.

        chrome_options.add_argument(
            'user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/122.0.0.0 Safari/537.36'
        )


        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            print("WebDriver setup successful.")
            return True
        except Exception as e:
            print("❌ Error setting up WebDriver.")
            print(f"Error details: {str(e)}")

            import platform
            if "cannot find Chrome binary" in str(e):
                if platform.system() == "Linux":
                    print("\n⚠️  LINUX/COLAB DETECTED: Google Chrome is not installed!")
                    print("Please run the following commands in your terminal/cell to install:")
                    print("-" * 50)
                    print("!wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb")
                    print("!dpkg -i google-chrome-stable_current_amd64.deb")
                    print("!apt-get install -f -y")
                    print("-" * 50)
                    print("After installation, restart your runtime/kernel.")

            elif "Chrome instance exited" in str(e) or "session not created" in str(e):
                print("\n⚠️  Chrome crashed on startup. Possible causes:")
                if platform.system() == "Linux":
                    print("  1. Run: panen-tweet install-chrome  (to install/reinstall Chrome)")
                    print("  2. Check Chrome version: google-chrome --version")
                    print("  3. Try reinstalling ChromeDriver: pip install --upgrade webdriver-manager")
                    print("  4. If on Colab, restart runtime and run install-chrome again.")
                else:
                    print("  1. Reinstall Google Chrome from https://www.google.com/chrome/")
                    print("  2. Run: pip install --upgrade webdriver-manager selenium")

            return False

    def login(self):
        """Login using auth_token cookie"""
        if not self.auth_token or self.auth_token == "cookie kalian":
            print("WARNING: Cookie not set. The script might get blocked by the login page.")
            return False

        print("Visiting x.com to inject login cookie...")
        self.driver.get("https://x.com")
        time.sleep(2)

        cookie = {'name': 'auth_token', 'value': self.auth_token, 'domain': '.x.com'}
        self.driver.add_cookie(cookie)
        print("Cookie successfully injected.")
        return True

    @staticmethod
    def _safe_text(tweet, xpath, default=""):
        """
        Return the text of the first element matching xpath, or `default`.

        A missing element yields `default` instead of raising, so a tweet
        whose optional field is absent (e.g. media-only tweets have no
        tweetText) is kept instead of being discarded.
        """
        try:
            text = tweet.find_element(By.XPATH, xpath).text
        except Exception:
            return default
        return text if text else default

    @staticmethod
    def _safe_attr(tweet, xpath, attribute, default=""):
        """Return an attribute of the first element matching xpath, or `default`."""
        try:
            value = tweet.find_element(By.XPATH, xpath).get_attribute(attribute)
        except Exception:
            return default
        return value if value else default

    @staticmethod
    def _author_names(tweet):
        """
        Extract (username, handle) from the tweet's User-Name block.

        The User-Name container holds the display name and the @handle as
        separate spans. Scoping the lookup to that container avoids picking
        up a mention inside the tweet body.
        """
        username, handle = "", ""
        try:
            block = tweet.find_element(By.XPATH, ".//div[@data-testid='User-Name']")
            spans = block.find_elements(By.XPATH, ".//span")
        except Exception:
            return username, handle

        for span in spans:
            try:
                text = (span.text or "").strip()
            except Exception:
                continue
            if not text:
                continue
            if text.startswith("@"):
                if not handle:
                    handle = text
            elif not username:
                username = text

        return username, handle

    @staticmethod
    def _handle_from_url(tweet_url):
        """
        Derive the @handle from a tweet URL.

        Twitter status URLs look like `/Roebanie/status/123456` or
        `https://x.com/Roebanie/status/123456`. Used as a fallback when the
        User-Name block cannot be parsed.
        """
        if not tweet_url:
            return ""

        path = urlparse(tweet_url).path if tweet_url.startswith("http") else tweet_url
        parts = [p for p in path.split("/") if p]

        # The handle is the segment right before "status".
        if "status" in parts:
            index = parts.index("status")
            if index > 0:
                candidate = parts[index - 1]
                if candidate.lower() in _ROUTE_PREFIXES:
                    return ""
                return candidate if candidate.startswith("@") else "@" + candidate
            return ""

        # Fallback: the first segment that is not a route prefix.
        for part in parts:
            if part.lower() in _ROUTE_PREFIXES:
                continue
            return part if part.startswith("@") else "@" + part

        return ""

    def download_media(self, media_url, output_folder):
        """
        Download media from URL to the target folder
        """
        if not media_url:
            return None

        try:
            if not os.path.exists(output_folder):
                os.makedirs(output_folder)

            filename = os.path.join(output_folder, self._media_filename(media_url))

            if os.path.exists(filename):
                return filename

            response = requests.get(media_url, stream=True, timeout=10)
            if response.status_code == 200:
                with open(filename, 'wb') as f:
                    for chunk in response.iter_content(1024):
                        f.write(chunk)
                return filename
        except Exception as e:
            print(f"Failed to download media {media_url}: {str(e)}")
            return None

    @staticmethod
    def _media_filename(media_url):
        """
        Build a local filename for a media URL.

        Twitter media URLs usually carry the real extension in the `format`
        query parameter rather than in the path
        (e.g. `.../media/ABC123?format=jpg&name=small`), so the path alone
        would produce an extension-less file.
        """
        parsed = urlparse(media_url)
        basename = os.path.basename(parsed.path)
        if not basename:
            basename = "media"

        if os.path.splitext(basename)[1]:
            return basename

        fmt = parse_qs(parsed.query).get("format", [None])[0]
        if fmt:
            return f"{basename}.{fmt}"

        return basename

    def scrape_tweets(self, query, target_count, search_type='top'):
        """
        Extract tweet data from the search page

        Args:
            query (str): Encoded search query
            target_count (int): Target number of tweets to collect
            search_type (str): 'top' for top tweets, 'latest' for latest tweets

        Returns:
            list: List of dictionaries containing tweet data
        """
        # Create base URL
        search_url = f"https://x.com/search?q={query}&src=typed_query"
        if isinstance(search_type, str) and search_type.strip().lower() == 'latest':
            search_url += "&f=live"

        print(f"Visiting search page: {search_url}")
        self.driver.get(search_url)

        try:
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.XPATH, "//article[@data-testid='tweet']"))
            )
            print("Tweet content detected. Starting data extraction process.")
        except TimeoutException:
            print("Timeout waiting for tweets. No tweets found for this session.")
            print("This could happen if there are no tweets in this date range or due to network issues.")
            return []

        # Scroll until target is reached
        tweets_data = {}
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        scroll_attempts = 0

        while len(tweets_data) < target_count:
            print(f"\nTweets collected this session: {len(tweets_data)}/{target_count}. Scrolling...")

            tweet_articles = self.driver.find_elements(By.XPATH, "//article[@data-testid='tweet']")

            for tweet in tweet_articles:
                try:
                    # Using URL as unique ID to avoid duplication
                    tweet_url_elements = tweet.find_elements(By.XPATH, ".//a[contains(@href, '/status/')]")
                    tweet_url = tweet_url_elements[0].get_attribute('href') if tweet_url_elements else None

                    if not tweet_url or tweet_url in tweets_data:
                        continue

                    # Each field is extracted independently so that a missing
                    # optional element (e.g. no tweetText on media-only tweets)
                    # degrades that field instead of dropping the whole tweet.
                    username, handle = self._author_names(tweet)
                    if not handle:
                        handle = self._handle_from_url(tweet_url)

                    timestamp = self._safe_attr(tweet, ".//time", 'datetime')
                    tweet_text = self._safe_text(tweet, ".//div[@data-testid='tweetText']").replace('\n', ' ')
                    reply_count = self._safe_text(tweet, ".//button[@data-testid='reply']", "0")
                    retweet_count = self._safe_text(tweet, ".//button[@data-testid='retweet']", "0")
                    like_count = self._safe_text(tweet, ".//button[@data-testid='like']", "0")

                    tweets_data[tweet_url] = {
                        "username": username,
                        "handle": handle,
                        "timestamp": timestamp,
                        "tweet_text": tweet_text,
                        "url": tweet_url,
                        "reply_count": reply_count,
                        "retweet_count": retweet_count,
                        "like_count": like_count,
                        "media_urls": []
                    }

                    # Extract Media URLs (Images)
                    try:
                        media_elements = tweet.find_elements(By.XPATH, ".//div[@data-testid='tweetPhoto']//img")
                        for el in media_elements:
                            src = el.get_attribute('src')
                            if src and src not in tweets_data[tweet_url]["media_urls"]:
                                tweets_data[tweet_url]["media_urls"].append(src)
                    except:
                        pass

                    # Extract Video Thumbnails (simple approach)
                    try:
                        video_elements = tweet.find_elements(By.XPATH, ".//div[@data-testid='videoPlayer']//video")
                        for el in video_elements:
                            poster = el.get_attribute('poster')
                            if poster and poster not in tweets_data[tweet_url]["media_urls"]:
                                tweets_data[tweet_url]["media_urls"].append(poster)
                    except:
                        pass

                except Exception:
                    continue

            if len(tweets_data) >= target_count:
                print(f"Target of {target_count} tweets for this session has been reached.")
                break

            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(self.scroll_pause_time)

            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                scroll_attempts += 1
                print("Reached the end of the page for this session...")
                if scroll_attempts > 3:
                    print("No new tweets loaded. Ending this session.")
                    break
            else:
                scroll_attempts = 0
            last_height = new_height

        return list(tweets_data.values())[:target_count]

    def scrape_with_date_range(self, keyword, target_per_session, start_date, end_date,
                                interval_days, lang=None, search_type='top',
                                resume=False, output_filename='scraped_data.csv',
                                download_media=False, media_dir='media'):

        """
        Scrape tweets with date range and interval

        Args:
            keyword (str): Search keyword
            target_per_session (int): Target number of tweets per session
            start_date (datetime): Start date
            end_date (datetime): End date
            interval_days (int): Interval days per session
            lang (str, optional): Language code (e.g., 'en', 'id'). If None/empty, searches all languages.
            search_type (str): 'top' or 'latest'

        Returns:
            pd.DataFrame: DataFrame containing all successfully collected tweets
        """
        if lang is not None:
            if not isinstance(lang, str):
                raise ValueError(
                    f"lang must be a string (e.g. 'id', 'en') or None, got {type(lang).__name__}. "
                    "Did you forget quotes around the language code?"
                )
            lang = lang.strip() or None

        if not self.setup_driver():
            return None

        try:
            self.login()

            all_scraped_data = []
            current_date = start_date

            # URLs already present in the output file. Used to avoid appending
            # the same tweet twice when resuming (the resume window can overlap
            # with sessions that were partially completed before the interrupt).
            seen_urls = set()

            # Auto-Resume Logic
            if resume and os.path.exists(output_filename):
                try:
                    print(f"Checking existing file for resume: {output_filename}")
                    df_existing = pd.read_csv(output_filename)
                    if not df_existing.empty and 'timestamp' in df_existing.columns:
                        # Convert to datetime to find max
                        df_existing['timestamp'] = pd.to_datetime(df_existing['timestamp'])
                        last_date_scraped = df_existing['timestamp'].max()

                        if 'url' in df_existing.columns:
                            seen_urls = set(df_existing['url'].dropna().tolist())

                        if pd.notna(last_date_scraped):
                            # Start from next day of last scraped date
                            next_start_date = last_date_scraped.date() + datetime.timedelta(days=1)
                            if next_start_date > current_date.date(): # Assuming start_date input is datetime
                                print(f"Resuming scraping from date: {next_start_date}")
                                # Adjust current_date to next_start_date (keeping time if needed, but usually 00:00)
                                current_date = datetime.datetime.combine(next_start_date, datetime.time.min)
                except Exception as e:
                    print(f"Failed to auto-resume: {str(e)}")

            # Main loop for scraping per interval
            if lang:
                print(
                    f"⚠️  Note: X/Twitter's 'lang:{lang}' filter often returns 0 results on recent dates "
                    "due to X search indexing limits. If results are empty, try lang=None."
                )

            try:
                while current_date <= end_date:
                    chunk_end_date = current_date + datetime.timedelta(days=interval_days)

                    since_str = current_date.strftime('%Y-%m-%d')
                    until_str = chunk_end_date.strftime('%Y-%m-%d')

                    print("\n" + "="*50)
                    print(f"--- STARTING SESSION FOR DATES: {since_str} to {until_str} ---")
                    print("="*50)

                    lang_query = f" lang:{lang}" if lang else ""
                    search_query_raw = f"{keyword}{lang_query} until:{until_str} since:{since_str}"
                    search_query = quote(search_query_raw)

                    session_data = self.scrape_tweets(search_query, target_per_session, search_type)

                    if session_data:
                        # Drop tweets already present in the output file so a
                        # resumed run never appends duplicate rows.
                        if seen_urls:
                            fresh_data = [t for t in session_data if t.get('url') not in seen_urls]
                            skipped = len(session_data) - len(fresh_data)
                            if skipped:
                                print(f"Skipped {skipped} tweet(s) already present in {output_filename}.")
                            session_data = fresh_data

                        if not session_data:
                            print("No new tweets in this session.")
                        else:
                            all_scraped_data.extend(session_data)

                            # Incremental Save & Media Download
                            if output_filename:
                                df_session = pd.DataFrame(session_data)
                                # Convert list to string for CSV
                                if 'media_urls' in df_session.columns:
                                    df_session['media_urls'] = df_session['media_urls'].apply(lambda x: ';'.join(x) if isinstance(x, list) else x)

                                file_exists = os.path.exists(output_filename)

                                if file_exists:
                                    # Appending rows whose column set differs from the
                                    # file's header corrupts the CSV. When the
                                    # schema differs (e.g. a file written by an
                                    # older version), rewrite the whole file with
                                    # the union of both column sets instead.
                                    try:
                                        df_previous = pd.read_csv(output_filename)
                                        if list(df_previous.columns) != list(df_session.columns):
                                            df_combined = pd.concat(
                                                [df_previous, df_session], ignore_index=True, sort=False
                                            )
                                            df_combined.to_csv(
                                                output_filename, index=False, encoding='utf-8-sig'
                                            )
                                        else:
                                            df_session.to_csv(
                                                output_filename, mode='a', header=False,
                                                index=False, encoding='utf-8-sig'
                                            )
                                    except Exception as e:
                                        print(f"Could not align with existing file, appending as-is: {str(e)}")
                                        df_session.to_csv(
                                            output_filename, mode='a', header=False,
                                            index=False, encoding='utf-8-sig'
                                        )
                                else:
                                    df_session.to_csv(
                                        output_filename, index=False, encoding='utf-8-sig'
                                    )

                                print(f"Saved {len(session_data)} tweets to {output_filename} (Incremental)")

                                seen_urls.update(t.get('url') for t in session_data if t.get('url'))

                            if download_media:
                                print(f"Downloading media for {len(session_data)} tweets...")
                                for tweet in session_data:
                                    for url in tweet.get('media_urls', []):
                                        if url:
                                            self.download_media(url, media_dir)

                    print(f"\nSession for {since_str} - {until_str} finished.")
                    print(f"Total tweets collected so far: {len(all_scraped_data)}")

                    current_date = chunk_end_date

                    if current_date <= end_date:
                        print("Pausing for 10 seconds before the next session...")
                        time.sleep(10)
            except KeyboardInterrupt:
                print("\n\n⚠️  PROCESS STOPPED BY USER (CTRL+C)!")
                print("🛑 Stopping the remaining scraping queue...")
                print("💾 Processing and saving the data collected so far...")
                # We do not raise error again, but let flow continue downwards
                # to save data present in all_scraped_data

            # Process after all sessions finish
            if not all_scraped_data:
                print("\nNo data was successfully collected from any session.")
                if lang:
                    print(
                        f"💡 Tip: 'lang:{lang}' combined with date filters often returns empty results on X. "
                        "Try running again with lang=None and filtering language after scraping."
                    )
                return None

            print("\n--- ALL SESSIONS FINISHED ---")
            print("Merging and cleaning duplicate data...")

            df = pd.DataFrame(all_scraped_data)

            # In resume mode the output file holds earlier runs as well, so merge
            # them back in to make the returned frame reflect the whole dataset.
            if resume and output_filename and os.path.exists(output_filename):
                try:
                    df_previous = pd.read_csv(output_filename)
                    if not df_previous.empty:
                        df = pd.concat([df_previous, df], ignore_index=True)
                except Exception as e:
                    print(f"Could not merge previous data: {str(e)}")

            df.drop_duplicates(subset=['url'], inplace=True, keep='first')

            print(f"Total unique tweets successfully collected: {len(df)}")
            return df

        finally:
            self.quit()

    def quit(self):
        """Close browser and clean up resources"""
        if self.driver:
            print("\nClosing browser...")
            self.driver.quit()

    def save_to_csv(self, df, filename):
        """
        Save DataFrame to CSV file

        Args:
            df (pd.DataFrame): DataFrame to be saved
            filename (str): Output filename
        """
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\nData has been saved to file: {filename}")
