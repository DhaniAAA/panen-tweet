"""
Core functionality for scraping Twitter/X
"""
import time
import pandas as pd
from urllib.parse import quote
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
import datetime
import tempfile
import shutil
import requests
import os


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
        self.user_data_dir = None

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

        return True

    def download_media(self, media_url, output_folder):
        """
        Download media from URL to the target folder
        """
        if not media_url:
            return None

        try:
            if not os.path.exists(output_folder):
                os.makedirs(output_folder)

            # Simple filename from URL
            filename = os.path.join(output_folder, os.path.basename(media_url.split('?')[0]))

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
        if search_type == 'latest':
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

                    if tweet_url and tweet_url not in tweets_data:
                        username = tweet.find_element(By.XPATH, ".//div[@data-testid='User-Name']//span").text
                        handle = tweet.find_element(By.XPATH, ".//span[contains(text(), '@')]").text
                        timestamp = tweet.find_element(By.XPATH, ".//time").get_attribute('datetime')
                        tweet_text = tweet.find_element(By.XPATH, ".//div[@data-testid='tweetText']").text.replace('\n', ' ')
                        reply_count = tweet.find_element(By.XPATH, ".//button[@data-testid='reply']").text or "0"
                        retweet_count = tweet.find_element(By.XPATH, ".//button[@data-testid='retweet']").text or "0"
                        like_count = tweet.find_element(By.XPATH, ".//button[@data-testid='like']").text or "0"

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
        if not self.setup_driver():
            return None

        try:
            self.login()

            self.login()

            all_scraped_data = []
            current_date = start_date

            # Auto-Resume Logic
            if resume and os.path.exists(output_filename):
                try:
                    print(f"Checking existing file for resume: {output_filename}")
                    df_existing = pd.read_csv(output_filename)
                    if not df_existing.empty and 'timestamp' in df_existing.columns:
                        # Convert to datetime to find max
                        df_existing['timestamp'] = pd.to_datetime(df_existing['timestamp'])
                        last_date_scraped = df_existing['timestamp'].max()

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
                        all_scraped_data.extend(session_data)

                        # Incremental Save & Media Download
                        if output_filename:
                            df_session = pd.DataFrame(session_data)
                            # Convert list to string for CSV
                            if 'media_urls' in df_session.columns:
                                df_session['media_urls'] = df_session['media_urls'].apply(lambda x: ';'.join(x) if isinstance(x, list) else x)

                            header = not os.path.exists(output_filename)
                            # Determine mode: 'a' if appending, 'w' if new file
                            mode = 'a' if os.path.exists(output_filename) else 'w'

                            df_session.to_csv(output_filename, mode=mode, header=header, index=False, encoding='utf-8-sig')
                            print(f"Saved {len(session_data)} tweets to {output_filename} (Incremental)")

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
                return None

            print("\n--- ALL SESSIONS FINISHED ---")
            print("Merging and cleaning duplicate data...")

            df = pd.DataFrame(all_scraped_data)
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
        if self.user_data_dir:
            print(f"Cleaning up temporary directory: {self.user_data_dir}")
            shutil.rmtree(self.user_data_dir, ignore_errors=True)

    def save_to_csv(self, df, filename):
        """
        Save DataFrame to CSV file

        Args:
            df (pd.DataFrame): DataFrame to be saved
            filename (str): Output filename
        """
        df.to_csv(filename, index=False, encoding='utf-8-sig')
        print(f"\nData has been saved to file: {filename}")
