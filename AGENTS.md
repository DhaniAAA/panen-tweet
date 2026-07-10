# AGENTS.md

## What this is
`panen-tweet` — a Python 3.7+ PyPI package that scrapes Twitter/X with Selenium. Version `1.1.0`. Single real entrypoint: `panen_tweet/cli.py:main` (also exposed as the `panen-tweet` console script).

## Source of truth vs. legacy
- Edit code in `panen_tweet/` (`core.py` for `TwitterScraper`, `cli.py` for CLI).
- **`main.py` at the repo root is a legacy standalone copy** (older, lacks auto-resume / media downloader / `panen_tweet` import path). Do not "fix" it to match — it is not shipped. Ignore it unless explicitly asked.
- Tests live in `tests/`. Fixtures in `tests/conftest.py`.

## Setup
- Dev install: `pip install -e .` (or `pip install -e ".[dev]"` is NOT defined — just `pip install -e .` then `pip install -r requirements.txt` for pytest/pytest-mock/requests).
- Runtime deps: `pandas>=2.0`, `selenium>=4.0`, `webdriver-manager>=4.0`. Real scraping needs Google Chrome installed.
- On Linux / Google Colab (no Chrome preinstalled), the package ships a helper: `panen-tweet install-chrome` (subcommand handled in `panen_tweet/cli.py:install_chrome_linux`).

## Tests
- Runner: `pytest` (config in `pytest.ini` and mirrored in `pyproject.toml`). Default addopts: `-v --tb=short`.
- Markers defined: `slow`, `integration`, `unit`. **Currently unused** by any test (no `@pytest.mark.*` decorators). Don't write new tests relying on them as functional filters without checking first.
- Tests import `from panen_tweet import TwitterScraper`, so the package must be importable. If `pytest` errors with `ModuleNotFoundError: No module named 'selenium'` or similar, the env isn't set up — install with `pip install -e .` (this pulls selenium/webdriver-manager from `pyproject.toml`).
- Selenium is **always mocked** (`unittest.mock.patch` on `panen_tweet.core.webdriver.Chrome` and `ChromeDriverManager`). Tests do not need a real browser and will not hit the network for scraping. The `requests.get` media download is also mocked. See `tests/test_basic.py`, `tests/test_new_features.py`.
- Pattern: `@patch.object(TwitterScraper, 'setup_driver')`, `@patch.object(TwitterScraper, 'login'|'scrape_tweets'|'quit')` for higher-level flows.

## No lint / typecheck / format / pre-commit
There is **no** configured `ruff`, `black`, `flake8`, `mypy`, `pre-commit`, or CI lint step. Do not add a one-off `ruff check`/`mypy` claim as a required command. If asked to add one, ask the user which tool to use.

CI (`.github/workflows/workflows.yaml`) only **builds and publishes to PyPI** on a GitHub `release: published` event (or manual `workflow_dispatch`), using trusted publishing (OIDC) — no PyPI token in repo secrets. It does **not** run tests.

## Versioning & release
Version is duplicated and **must be bumped in both**:
- `pyproject.toml` → `version = "1.1.0"`
- `setup.py` → `version='1.1.0'`
- `panen_tweet/__init__.py` → `__version__ = '1.1.0'` (also referenced; keep in sync)
- `CHANGELOG.md` (Indonesian; entries under `## [X.Y.Z] - YYYY-MM-DD`)

Release flow is documented in `GIT_FLOW.md` (PR to `main`, then `git tag vX.Y.Z && git push origin vX.Y.Z` → triggers publish workflow).

## Auth token is a secret
- Required: an `auth_token` cookie from a logged-in `x.com` session. Without it, scraping hits the login wall.
- **Never** hardcode, log, or commit a real token. Patterns used here: env var `TWITTER_AUTH_TOKEN`, or `python-dotenv` reading a `.env` file (see `SECURITY.md`).
- `.env` is in `.gitignore`. The placeholder `Token.md` is also gitignored. Do not remove `*.env`, `Token.md`, `GIT_FLOW.md`, `config.ini`, or `*auth_token*` from `.gitignore`.
- `TwitterScraper.login()` returns `False` (and warns) if `auth_token` is `None` or the literal sentinel `"cookie kalian"`. Don't add new sentinels.

## Known quirks (don't get caught out)
- `MANIFEST.in` line 4 still says `recursive-include scrape_x *.py` — `scrape_x/` was removed in commit `3f282e0`. `setup.py sdist` will print a "no files found" warning. Harmless; fix only if doing a packaging pass.
- `panen_tweet/core.py` calls `self.login()` twice in a row inside `scrape_with_date_range` (around lines 265–267). The second call is a no-op cost only. Treat as a pre-existing bug, not a regression to introduce fixes for unless asked.
- Output CSV is written with `encoding='utf-8-sig'` (UTF-8 with BOM) for Excel friendliness. New CSV writes should keep that encoding.
- Auto-Resume mode (`resume=True` in `scrape_with_date_range`) reads the existing `output_filename` CSV and starts the date loop at the day after the latest `timestamp`. The CSV is appended per session (`mode='a'`), not rewritten — preserve that behavior.

## Project layout
```
panen_tweet/
  __init__.py    # exposes TwitterScraper, __version__
  core.py        # TwitterScraper class (Selenium driver, scrape_tweets, scrape_with_date_range, download_media, save_to_csv)
  cli.py         # main() CLI + install_chrome_linux()
tests/
  conftest.py    # scraper, mock_driver, sample_tweets_data, sample_dataframe fixtures
  test_basic.py
  test_new_features.py   # covers auto-resume + media downloader (v1.1.0)
main.py          # LEGACY — do not edit as the source of truth
```

## Useful references already in the repo
- `README.md` — user-facing install/usage in Indonesian.
- `USAGE_GUIDE.md` — quick-start walkthroughs.
- `SECURITY.md` — token handling guidance.
- `GIT_FLOW.md` — branch / PR / tag / release runbook.
- `CHANGELOG.md` — release notes (Indonesian).
