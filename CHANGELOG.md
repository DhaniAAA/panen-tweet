# Changelog

All notable changes to this project will be documented in this file.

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
