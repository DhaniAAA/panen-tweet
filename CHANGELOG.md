# Changelog

All notable changes to this project will be documented in this file.

## [11.29.2026.1] - 2026-11-29

### Fixed

- **`lang` Input Validation**: Passing a non-string `lang` value (e.g. forgetting quotes like `lang=id`, which passes Python's built-in `id` function) now raises a clear `ValueError` before starting Chrome instead of sending `<built-in function id>` into the X search URL. Whitespace-only `lang` values are normalized to `None`.
- **Case-Insensitive `search_type`**: `scrape_tweets()` now treats `search_type` case-insensitively (`'Latest'` / `'latest'`), so `&f=live` is properly applied instead of silently falling back to `'top'`.

### Changed

- **Language Filter Warnings & Docs**: Added runtime notes/tips in `scrape_with_date_range()`, the CLI prompt (`panen-tweet`), `README.md`, and `USAGE_GUIDE.md` recommending `lang=None` (blank) when scraping date ranges, as X's `lang:` search index frequently returns empty results on recent dates.

## [11.16.2026.1] - 2026-11-16

### Fixed

- **Tweet Data Loss**: A tweet missing an optional element (e.g. `tweetText` on media-only tweets) was previously discarded entirely because extraction used bare `find_element` calls inside a broad `except: continue`. Each field is now extracted defensively, so a missing element only degrades that one field.
- **Handle Extraction**: The handle is now read from the tweet's `User-Name` block instead of the first `@`-containing span on the whole tweet, which could pick up a mention in the tweet body. Falls back to deriving the handle from the status URL.
- **Media Filenames**: Media URLs carry the extension in the `format` query parameter (`.../media/ABC123?format=jpg`), so downloaded files had no extension. Filenames now keep their extension.
- **Resume Duplicates**: Auto-resume now skips tweets whose `url` is already present in the output CSV instead of appending duplicate rows, and the returned frame includes the previously collected rows.
- **CSV Corruption on Append**: If the existing CSV has a different column set than the current run, the file is rewritten with the union of both column sets instead of being appended to with mismatched columns.
- **Duplicate Login Call**: `scrape_with_date_range` called `self.login()` twice in a row. Now called once.

### Changed

- **Dependencies**: Added the missing `requests>=2.0.0` to the package dependencies — it was imported at module level but only present transitively through `webdriver-manager`.
- **Packaging**: `setup.py` was removed. `pyproject.toml` is now the single source of packaging metadata (the `[project]` table already took precedence, so `setup.py`'s values were silently ignored). Build now uses `python -m build`.
- **Versioning**: The version now lives only in `panen_tweet/__init__.py` (`__version__`) and is read by `pyproject.toml` via `dynamic = ["version"]`. There is no second place to bump.
- **CI**: Added a `test` job that runs `pytest`; publishing is now gated on it. Previously CI never ran tests.
- **Developer Extras**: Added a `dev` extra (`pip install -e ".[dev]"`) for pytest and pytest-mock.
- **Config**: Removed the duplicate `pytest.ini`; pytest configuration now lives only in `pyproject.toml`.

### Removed

- Unused imports (`tempfile`, `WebDriverException`) and the dead `user_data_dir` cleanup path in `TwitterScraper.quit()`.

## [7.10.2026.2] - 2026-07-11

### Fixed

- **Anti-Bot Detection**: Added Chrome flags (`--disable-blink-features=AutomationControlled`, `--excludeSwitches`, `--useAutomationExtension`) to evade X's bot detection.

## [7.10.2026.1] - 2026-07-10

### Changed

- Version scheme updated to date-based format (YY.DD.MM.YYYY.build).

## [1.1.3] - 2026-07-10

### Fixed

- **Chrome Install (Linux/Colab)**: Rewrote `install-chrome` command to run `apt-get update` first, use `--fix-missing` to handle 404 dependency errors, and automatically fall back to Chromium if Chrome installation fails.
- **WebDriver Stability (Linux)**: Added extra Chrome flags (`--disable-setuid-sandbox`, `--single-process`, etc.) for more reliable headless operation on Linux/Colab/VPS environments.

## [1.1.2] - 2026-07-10

### Changed

- **Localization**: Translated all user-facing documentation, CLI prompts, and python code strings from Indonesian to English.

## [1.1.1] - 2026-06-15

### Changed

- **Language Parameter**: Made the `lang` parameter optional in searches. Users can now search across all languages without being restricted to a default language.

## [1.1.0] - 2026-02-16

### Added

- **Auto-Resume**: Feature to resume scraping from the last scraped date if interrupted, preventing data duplication.
- **Media Downloader**: Option to automatically download images and video thumbnails from tweets.
- **Improved CLI**: A more interactive command-line interface with options for resume and media download.

### Fixed

- Fixed CSV saving logic to support _append_ mode (adding new data to an existing file).

## [1.0.5] - 2026-02-14

### Added

- First stable release on PyPI.
- Basic features for scraping based on query, date range, and tweet type (Top/Latest).
- Support for CSV output.
- Automated installation of Chrome Driver via `webdriver-manager`.
