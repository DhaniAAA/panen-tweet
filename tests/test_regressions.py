"""
Regression tests for the fixes applied in 11.16.2026.1.

Each test pins one specific bug that was fixed so the behaviour cannot
regress silently.
"""
import datetime
import os

import pandas as pd
import pytest
from unittest.mock import MagicMock, patch

from panen_tweet import TwitterScraper


class TestMediaFilename:
    """Media filenames must keep their extension."""

    def test_extension_from_format_query_param(self):
        # Twitter puts the real extension in ?format=, not in the path.
        name = TwitterScraper._media_filename(
            "https://pbs.twimg.com/media/G9lzt1eaMAEw99k?format=jpg&name=small"
        )
        assert name == "G9lzt1eaMAEw99k.jpg"

    def test_extension_from_path_is_preserved(self):
        name = TwitterScraper._media_filename(
            "https://pbs.twimg.com/ext_tw_video_thumb/123/pu/img/abc-1.jpg"
        )
        assert name == "abc-1.jpg"

    def test_no_extension_available(self):
        name = TwitterScraper._media_filename("https://pbs.twimg.com/media/ABC123")
        assert name == "ABC123"

    def test_empty_path_falls_back(self):
        name = TwitterScraper._media_filename("https://pbs.twimg.com/")
        assert name == "media"


class TestHandleFromUrl:
    """Handle extraction falls back to the status URL."""

    def test_relative_url(self):
        assert TwitterScraper._handle_from_url("/Roebanie/status/123456") == "@Roebanie"

    def test_absolute_url(self):
        assert TwitterScraper._handle_from_url(
            "https://x.com/Roebanie/status/123456"
        ) == "@Roebanie"

    def test_interstitial_route_is_skipped(self):
        # x.com/i/web/status/... is a logged-in redirect route, not a handle.
        assert TwitterScraper._handle_from_url(
            "https://x.com/i/web/status/123456"
        ) == ""

    def test_url_without_status_segment(self):
        assert TwitterScraper._handle_from_url("/Roebanie") == "@Roebanie"

    def test_empty_url(self):
        assert TwitterScraper._handle_from_url("") == ""
        assert TwitterScraper._handle_from_url(None) == ""


class TestSafeFieldExtraction:
    """A missing optional element must not discard the whole tweet."""

    def test_missing_element_returns_default(self):
        tweet = MagicMock()
        tweet.find_element.side_effect = Exception("NoSuchElementException")

        assert TwitterScraper._safe_text(tweet, ".//div[@data-testid='tweetText']") == ""
        assert TwitterScraper._safe_text(tweet, ".//x", "0") == "0"
        assert TwitterScraper._safe_attr(tweet, ".//time", "datetime") == ""
        assert TwitterScraper._safe_attr(tweet, ".//time", "datetime", "n/a") == "n/a"

    def test_existing_element_returns_value(self):
        tweet = MagicMock()
        tweet.find_element.return_value.text = "hello"

        assert TwitterScraper._safe_text(tweet, ".//x") == "hello"

    def test_empty_text_falls_back_to_default(self):
        tweet = MagicMock()
        tweet.find_element.return_value.text = ""

        assert TwitterScraper._safe_text(tweet, ".//x", "fallback") == "fallback"


class TestAuthorNames:
    """The handle must be read from the User-Name block, not the tweet body."""

    def _tweet_with_user_name(self, spans):
        block = MagicMock()
        span_mocks = []
        for text in spans:
            span = MagicMock()
            span.text = text
            span_mocks.append(span)
        block.find_elements.return_value = span_mocks

        tweet = MagicMock()
        tweet.find_element.return_value = block
        return tweet

    def test_display_name_and_handle(self):
        tweet = self._tweet_with_user_name(["Roebanie Corp", "@Roebanie"])
        username, handle = TwitterScraper._author_names(tweet)
        assert username == "Roebanie Corp"
        assert handle == "@Roebanie"

    def test_missing_user_name_block(self):
        tweet = MagicMock()
        tweet.find_element.side_effect = Exception("NoSuchElementException")
        assert TwitterScraper._author_names(tweet) == ("", "")


class TestScrapeTweetsKeepsIncompleteTweets:
    """A tweet missing tweetText must still be collected."""

    def _driver_with_one_tweet(self):
        tweet = MagicMock()
        tweet.find_elements.return_value = [
            MagicMock(get_attribute=MagicMock(return_value="https://x.com/user/status/123"))
        ]
        # tweetText is absent -> find_element raises for that xpath only.
        def find_element(by, xpath):
            if "tweetText" in xpath:
                raise Exception("NoSuchElementException")
            el = MagicMock()
            el.text = "someuser"
            el.get_attribute.return_value = "2024-01-01T00:00:00.000Z"
            return el

        tweet.find_element.side_effect = find_element

        driver = MagicMock()
        driver.find_elements.return_value = [tweet]
        driver.execute_script.return_value = 1000
        return driver

    def test_tweet_without_text_is_kept(self):
        scraper = TwitterScraper()
        scraper.driver = self._driver_with_one_tweet()

        with patch("panen_tweet.core.WebDriverWait"):
            result = scraper.scrape_tweets("test", 1, "top")

        assert len(result) == 1
        assert result[0]["tweet_text"] == ""
        assert result[0]["timestamp"] == "2024-01-01T00:00:00.000Z"


class TestResumeDoesNotDuplicateRows:
    """Resume must not append tweets that are already in the output file."""

    def test_duplicate_tweets_are_not_appended(self, tmp_path):
        scraper = TwitterScraper()
        csv_file = tmp_path / "scraped.csv"

        df = pd.DataFrame({
            "timestamp": ["2024-01-01", "2024-01-02"],
            "url": ["https://x.com/a/status/1", "https://x.com/b/status/2"],
        })
        df.to_csv(csv_file, index=False, encoding="utf-8-sig")

        # The resumed session returns one already-known tweet and one new one.
        mock_data = [
            {"url": "https://x.com/a/status/1", "tweet_text": "old", "media_urls": []},
            {"url": "https://x.com/c/status/3", "tweet_text": "new", "media_urls": []},
        ]

        with patch.object(scraper, "setup_driver", return_value=True), \
             patch.object(scraper, "login", return_value=True), \
             patch.object(scraper, "scrape_tweets", return_value=mock_data), \
             patch.object(scraper, "quit"):

            scraper.scrape_with_date_range(
                keyword="test",
                target_per_session=10,
                start_date=datetime.datetime(2024, 1, 1),
                end_date=datetime.datetime(2024, 1, 4),
                interval_days=1,
                resume=True,
                output_filename=str(csv_file),
            )

        result = pd.read_csv(csv_file)
        assert len(result) == 3
        assert list(result["url"]).count("https://x.com/a/status/1") == 1
        assert "https://x.com/c/status/3" in list(result["url"])

    def test_resume_merges_previous_rows_into_returned_frame(self, tmp_path):
        scraper = TwitterScraper()
        csv_file = tmp_path / "scraped.csv"

        df = pd.DataFrame({
            "timestamp": ["2024-01-01"],
            "url": ["https://x.com/a/status/1"],
        })
        df.to_csv(csv_file, index=False, encoding="utf-8-sig")

        mock_data = [
            {"url": "https://x.com/c/status/3", "tweet_text": "new", "media_urls": []},
        ]

        with patch.object(scraper, "setup_driver", return_value=True), \
             patch.object(scraper, "login", return_value=True), \
             patch.object(scraper, "scrape_tweets", return_value=mock_data), \
             patch.object(scraper, "quit"):

            result = scraper.scrape_with_date_range(
                keyword="test",
                target_per_session=10,
                start_date=datetime.datetime(2024, 1, 1),
                end_date=datetime.datetime(2024, 1, 4),
                interval_days=1,
                resume=True,
                output_filename=str(csv_file),
            )

        assert result is not None
        assert len(result) == 2
        assert "https://x.com/a/status/1" in set(result["url"])


class TestSingleLoginCall:
    """login() must be invoked exactly once per run."""

    def test_login_called_once(self):
        scraper = TwitterScraper()

        with patch.object(scraper, "setup_driver", return_value=True), \
             patch.object(scraper, "login", return_value=True) as mock_login, \
             patch.object(scraper, "scrape_tweets", return_value=[]), \
             patch.object(scraper, "quit"):

            scraper.scrape_with_date_range(
                keyword="test",
                target_per_session=1,
                start_date=datetime.datetime(2024, 1, 1),
                end_date=datetime.datetime(2024, 1, 1),
                interval_days=1,
                output_filename=None,
            )

        assert mock_login.call_count == 1


class TestLangAndSearchTypeGuards:
    """Guard against unquoted lang values and case-sensitive search_type."""

    def test_non_string_lang_raises_value_error(self):
        scraper = TwitterScraper()

        with patch.object(scraper, "setup_driver") as mock_setup:
            with pytest.raises(ValueError, match="lang must be a string"):
                scraper.scrape_with_date_range(
                    keyword="jakarta",
                    target_per_session=10,
                    start_date=datetime.datetime(2024, 1, 1),
                    end_date=datetime.datetime(2024, 1, 1),
                    interval_days=1,
                    lang=id,
                )

        mock_setup.assert_not_called()

    def test_whitespace_lang_treated_as_none(self):
        from urllib.parse import unquote

        scraper = TwitterScraper()

        with patch.object(scraper, "setup_driver", return_value=True), \
             patch.object(scraper, "login", return_value=True), \
             patch.object(scraper, "scrape_tweets", return_value=[]) as mock_scrape, \
             patch.object(scraper, "quit"):

            scraper.scrape_with_date_range(
                keyword="jakarta",
                target_per_session=10,
                start_date=datetime.datetime(2024, 1, 1),
                end_date=datetime.datetime(2024, 1, 1),
                interval_days=1,
                lang="   ",
                output_filename=None,
            )

        query_passed = unquote(mock_scrape.call_args[0][0])
        assert "lang:" not in query_passed

    def test_search_type_latest_is_case_insensitive(self):
        scraper = TwitterScraper()
        driver = MagicMock()
        scraper.driver = driver

        with patch("panen_tweet.core.WebDriverWait") as mock_wait:
            from selenium.common.exceptions import TimeoutException
            mock_wait.return_value.until.side_effect = TimeoutException()
            scraper.scrape_tweets("test", 1, search_type="Latest")

        visited_url = driver.get.call_args[0][0]
        assert "&f=live" in visited_url

    def test_empty_result_with_lang_prints_tip(self, capsys):
        scraper = TwitterScraper()

        with patch.object(scraper, "setup_driver", return_value=True), \
             patch.object(scraper, "login", return_value=True), \
             patch.object(scraper, "scrape_tweets", return_value=[]), \
             patch.object(scraper, "quit"):

            result = scraper.scrape_with_date_range(
                keyword="geng solo",
                target_per_session=10,
                start_date=datetime.datetime(2026, 11, 20),
                end_date=datetime.datetime(2026, 11, 20),
                interval_days=1,
                lang="id",
                output_filename=None,
            )

        captured = capsys.readouterr().out
        assert result is None
        assert "lang=None" in captured
