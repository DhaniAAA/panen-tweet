"""
Command Line Interface for Scrape-X
"""
import datetime
from panen_tweet.core import TwitterScraper


def get_user_input():
    """Request user input for search parameters."""
    keyword = input("1. Enter search keyword/topic: ")

    while True:
        try:
            target_count = int(input("2. What is the MAXIMUM number of tweets to collect PER SESSION? "))
            if target_count > 0:
                break
            else:
                print("The number must be greater than 0.")
        except ValueError:
            print("Invalid input, please enter a number.")

    while True:
        start_date_str = input("3. Enter overall START DATE (YYYY-MM-DD): ")
        try:
            start_date_obj = datetime.datetime.strptime(start_date_str, '%Y-%m-%d')
            break
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD format.")

    while True:
        end_date_str = input("4. Enter overall END DATE (YYYY-MM-DD): ")
        try:
            end_date_obj = datetime.datetime.strptime(end_date_str, '%Y-%m-%d')
            if end_date_obj >= start_date_obj:
                break
            else:
                print("The end date must be on or after the start date.")
        except ValueError:
            print("Invalid date format. Use YYYY-MM-DD format.")

    while True:
        try:
            interval_days = int(input("5. How many interval days per scraping session? (e.g., 1 for per day): "))
            if interval_days > 0:
                break
            else:
                print("Interval must be greater than 0.")
        except ValueError:
            print("Invalid input, please enter a number.")

    lang = input("6. Enter language code (e.g., 'id' or 'en', leave blank for all languages): ").strip()
    if not lang:
        lang = None

    while True:
        choice = input("7. Select tweet type (1 for Top, 2 for Latest): ")
        if choice == '1':
            search_type = 'top'
            break
        elif choice == '2':
            search_type = 'latest'
            break
        else:
            print("Invalid input. Enter 1 or 2.")

    return keyword, target_count, start_date_obj, end_date_obj, interval_days, lang, search_type


def install_chrome_linux():
    """Helper function to install Chrome on Linux/Colab"""
    import subprocess
    import sys
    import platform

    if platform.system() != "Linux":
        print("❌ This feature is only for Linux operating systems (including Google Colab).")
        print("For Windows/Mac, please download Chrome from the official website.")
        return

    def run(cmd, check=True):
        print(f"Exec: {cmd}")
        return subprocess.run(cmd, shell=True, check=check, capture_output=False)

    # Check if Chrome already installed
    if subprocess.call(["which", "google-chrome"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
        print("✅ Google Chrome is already installed!")
        result = subprocess.run(["google-chrome", "--version"], capture_output=True, text=True)
        print(result.stdout.strip())
        return

    print("🚀 Starting Google Chrome installation...")
    print("Step 1/4: Updating apt package lists...")
    run("apt-get update -q", check=False)

    print("\nStep 2/4: Downloading Google Chrome...")
    try:
        run("wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb")
    except subprocess.CalledProcessError:
        print("❌ Failed to download Chrome .deb package. Check your internet connection.")
        return

    print("\nStep 3/4: Installing Chrome and fixing dependencies...")
    # First attempt: dpkg install (may fail due to missing deps)
    subprocess.run("dpkg -i google-chrome-stable_current_amd64.deb", shell=True, check=False)
    # Fix missing dependencies, ignoring unavailable packages
    fix_result = subprocess.run(
        "apt-get install -f -y --fix-missing",
        shell=True, check=False
    )

    print("\nStep 4/4: Verifying installation...")
    if subprocess.call(["which", "google-chrome"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
        result = subprocess.run(["google-chrome", "--version"], capture_output=True, text=True)
        print(f"✅ Google Chrome successfully installed! {result.stdout.strip()}")
        print("Please restart your runtime/notebook before running the scraper.")
        return

    # Fallback: try chromium-browser (usually available on Colab)
    print("\n⚠️  Google Chrome install failed. Trying Chromium as fallback...")
    fallback_result = subprocess.run(
        "apt-get install -y chromium-browser chromium-chromedriver --fix-missing",
        shell=True, check=False
    )

    if subprocess.call(["which", "chromium-browser"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0:
        result = subprocess.run(["chromium-browser", "--version"], capture_output=True, text=True)
        print(f"✅ Chromium installed as fallback! {result.stdout.strip()}")
        print()
        print("⚠️  Since Chromium was installed instead of Chrome, you must pass the binary path:")
        print("    scraper = TwitterScraper(")
        print("        auth_token=auth_token,")
        print("        headless=True,")
        print("        chrome_binary_path='/usr/bin/chromium-browser'")
        print("    )")
        print()
        print("Please restart your runtime/notebook before running the scraper.")
    else:
        print("\n❌ Both Chrome and Chromium installation failed.")
        print("Try running these commands manually in separate cells:")
        print("  !apt-get update")
        print("  !apt-get install -y chromium-browser chromium-chromedriver --fix-missing")



def main():
    """Main function for the CLI"""
    import sys

    # Check special arguments
    if len(sys.argv) > 1 and sys.argv[1] == "install-chrome":
        install_chrome_linux()
        return

    print("="*60)
    print("       SCRAPE-X - Twitter/X Scraping Tool")
    print("="*60)
    print()

    # Prompt for auth token
    print("IMPORTANT: You need the 'auth_token' cookie from your Twitter/X account.")
    print("How to get it:")
    print("1. Login to x.com")
    print("2. Open Developer Tools (F12)")
    print("3. Go to the Application/Storage tab > Cookies")
    print("4. Copy the value from the 'auth_token' cookie")
    print()

    auth_token = input("Enter your auth_token: ").strip()

    if not auth_token or auth_token == "cookie kalian":
        print("Error: Invalid auth_token!")
        return

    print("\n" + "="*60)
    print("       SCRAPING CONFIGURATION")
    print("="*60 + "\n")

    (keyword, target_per_session, start_date, end_date,
     interval, lang, search_type) = get_user_input()

    # Additional Options
    print("\n--- Additional Options ---")
    resume_input = input("Enable Auto-Resume if interrupted? (y/n, default n): ").lower()
    resume = resume_input == 'y'

    media_input = input("Download media (images)? (y/n, default n): ").lower()
    download_media = media_input == 'y'

    media_dir = "media"
    if download_media:
        media_dir_input = input("Folder name for media (default 'media'): ")
        if media_dir_input.strip():
            media_dir = media_dir_input.strip()

    # Generate filename early
    safe_keyword = "".join(c for c in keyword if c.isalnum())
    start_str = start_date.strftime('%Y%m%d')
    end_str = end_date.strftime('%Y%m%d')
    output_filename = f"tweets_{safe_keyword}_{search_type}_{start_str}-{end_str}.csv"


    # Initialize scraper
    scraper = TwitterScraper(auth_token=auth_token, scroll_pause_time=5, headless=True)

    # Run scraping
    df = scraper.scrape_with_date_range(
        keyword=keyword,
        target_per_session=target_per_session,
        start_date=start_date,
        end_date=end_date,
        interval_days=interval,
        lang=lang,
        search_type=search_type,
        resume=resume,
        output_filename=output_filename,
        download_media=download_media,
        media_dir=media_dir
    )


    if df is not None:
        print("\n--- PROCESS FINISHED ---")
        print(f"Data has been saved to: {output_filename}")
        if resume:
            print("(Resume Mode: New data was appended to the file)")

        print(f"Total unique tweets successfully collected: {len(df)}")
        print("\nData sample:")
        print(df.head())

    print("\nScript execution has finished. The program will now exit.")


if __name__ == "__main__":
    main()
