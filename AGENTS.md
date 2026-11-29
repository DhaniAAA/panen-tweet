# AGENTS.md

## What this is
`panen-tweet` — a Python 3.7+ PyPI package that scrapes Twitter/X with Selenium. Version lives in `panen_tweet/__init__.py` (`__version__`). Single real entrypoint: `panen_tweet/cli.py:main` (also exposed as the `panen-tweet` console script).

## Source of truth vs. legacy
- Edit code in `panen_tweet/` (`core.py` for `TwitterScraper`, `cli.py` for CLI).
- **`main.py` at the repo root is a legacy standalone copy** (older, lacks auto-resume / media downloader / `panen_tweet` import path). Do not "fix" it to match — it is not shipped. Ignore it unless explicitly asked.
- Tests live in `tests/`. Fixtures in `tests/conftest.py`.

## Setup
- Dev install: `pip install -e ".[dev]"` (the `dev` extra pulls pytest + pytest-mock). Runtime deps alone: `pip install -e .`.
- Runtime deps: `pandas>=2.0`, `selenium>=4.0`, `webdriver-manager>=4.0`, `requests>=2.0`. Real scraping needs Google Chrome installed.
- On Linux / Google Colab (no Chrome preinstalled), the package ships a helper: `panen-tweet install-chrome` (subcommand handled in `panen_tweet/cli.py:install_chrome_linux`).

## Tests
- Runner: `pytest`. **Config lives only in `pyproject.toml` (`[tool.pytest.ini_options]`)** — `pytest.ini` was deleted to remove the duplicate that made pytest warn "ignoring pytest config in pyproject.toml". Default addopts: `-v --tb=short`.
- Markers defined: `slow`, `integration`, `unit`. **Currently unused** by any test (no `@pytest.mark.*` decorators). Don't write new tests relying on them as functional filters without checking first.
- Tests import `from panen_tweet import TwitterScraper`, so the package must be importable. If `pytest` errors with `ModuleNotFoundError: No module named 'selenium'` or similar, the env isn't set up — install with `pip install -e ".[dev]"`.
- Selenium is **always mocked** (`unittest.mock.patch` on `panen_tweet.core.webdriver.Chrome` and `ChromeDriverManager`). Tests do not need a real browser and will not hit the network for scraping. The `requests.get` media download is also mocked. See `tests/test_basic.py`, `tests/test_new_features.py`, `tests/test_regressions.py`.
- Pattern: `@patch.object(TwitterScraper, 'setup_driver')`, `@patch.object(TwitterScraper, 'login'|'scrape_tweets'|'quit')` for higher-level flows.

## No lint / typecheck / format / pre-commit
There is **no** configured `ruff`, `black`, `flake8`, `mypy`, `pre-commit`, or CI lint step. Do not add a one-off `ruff check`/`mypy` claim as a required command. If asked to add one, ask the user which tool to use.

CI (`.github/workflows/workflows.yaml`) has two jobs: `test` (runs `pytest`) and `build-and-publish` (needs `test`, so it only publishes after tests pass). Publishing happens on a GitHub `release: published` event (or manual `workflow_dispatch`), using trusted publishing (OIDC) — no PyPI token in repo secrets.

## Versioning & release
Version is **single-source**: `panen_tweet/__init__.py` → `__version__`. `pyproject.toml` reads it via `dynamic = ["version"]` + `[tool.setuptools.dynamic] version = {attr = "panen_tweet.__version__"}`, so there is nothing else to edit. `setup.py` was deleted (it was dead weight — the `[project]` table in `pyproject.toml` already won, so its values were silently ignored).

Release flow is documented in `GIT_FLOW.md` (PR to `main`, then `git tag vX.Y.Z && git push origin vX.Y.Z` → triggers publish workflow). Update `CHANGELOG.md` with the new version before tagging.

## Auth token is a secret
- Required: an `auth_token` cookie from a logged-in `x.com` session. Without it, scraping hits the login wall.
- **Never** hardcode, log, or commit a real token. Patterns used here: env var `TWITTER_AUTH_TOKEN`, or `python-dotenv` reading a `.env` file (see `SECURITY.md`).
- `.env` is in `.gitignore`. The placeholder `Token.md` is also gitignored. Do not remove `*.env`, `Token.md`, `GIT_FLOW.md`, `config.ini`, or `*auth_token*` from `.gitignore`.
- `TwitterScraper.login()` returns `False` (and warns) if `auth_token` is `None` or the literal sentinel `"cookie kalian"`. Don't add new sentinels.

## Known quirks (don't get caught out)
- Output CSV is written with `encoding='utf-8-sig'` (UTF-8 with BOM) for Excel friendliness. New CSV writes should keep that encoding. Appending does **not** re-emit the BOM, so a file stays a single-BOM file across sessions.
- Auto-Resume mode (`resume=True` in `scrape_with_date_range`) reads the existing `output_filename` CSV and starts the date loop at the day after the latest `timestamp`. Tweets whose `url` is already in the file are skipped before writing, so a resumed run does not append duplicate rows.
- If the existing CSV has a different column set than the current run (e.g. a file written by an older version), the file is **rewritten** with the union of both column sets instead of being appended to — appending mismatched columns corrupts the CSV.
- `scrape_with_date_range` returns a frame merged with the pre-existing CSV rows when `resume=True`, so the returned frame reflects the whole dataset, not just the new session.
- Tweet field extraction is per-field defensive (`_safe_text` / `_safe_attr` / `_author_names`): a missing optional element degrades that one field instead of discarding the whole tweet. Don't reintroduce bare `find_element` calls in the extraction loop.
- `TwitterScraper._handle_from_url()` derives the `@handle` from the status URL as a fallback when the `User-Name` block can't be parsed.

## Project layout
```
panen_tweet/
  __init__.py    # exposes TwitterScraper, __version__  <- single source of version
  core.py        # TwitterScraper class (Selenium driver, scrape_tweets, scrape_with_date_range, download_media, save_to_csv)
  cli.py         # main() CLI + install_chrome_linux()
tests/
  conftest.py    # scraper, mock_driver, sample_tweets_data, sample_dataframe fixtures
  test_basic.py
  test_new_features.py   # covers auto-resume + media downloader (v1.1.0)
  test_regressions.py    # regression tests pinning the 11.16.2026.1 fixes
main.py          # LEGACY — do not edit as the source of truth
```

## Useful references already in the repo
- `README.md` — user-facing install/usage in Indonesian.
- `USAGE_GUIDE.md` — quick-start walkthroughs.
- `SECURITY.md` — token handling guidance.
- `GIT_FLOW.md` — branch / PR / tag / release runbook.
- `CHANGELOG.md` — release notes (Indonesian).
