# 🔒 SECURITY - MUST READ!

## 🚨 Major Warning: Twitter/X Auth Token

> **The Auth token is the full access key to your Twitter/X account.**
> Anyone who holds this token can read, post, and even delete your entire account — **without even needing a password.**

---

## ❌ DO NOT DO THIS!

```python
# ❌ WRONG - DANGEROUS! Never write the token directly in code
auth_token = "1a2b3c4d5e6f..."  # Real token exposed!
```

If you store the token directly in a Python file and commit it to Git, **anyone who views the repository can take over your Twitter/X account.**

---

## ✅ Safe Ways to Store the Auth Token

### Option 1: `.env` File _(Most Recommended)_

This method is the easiest and safest for beginners.

**Step 1** — Create a `.env` file in the project folder:

```
TWITTER_AUTH_TOKEN=your_token_here
```

> This file is automatically added to `.gitignore`, so it **will not be uploaded to GitHub**.

**Step 2** — Install the `python-dotenv` library:

```bash
pip install python-dotenv
```

**Step 3** — Load the token in your Python code:

```python
from dotenv import load_dotenv
import os

load_dotenv()  # Reads the .env file
auth_token = os.getenv('TWITTER_AUTH_TOKEN')
```

---

### Option 2: Environment Variable (Directly in Terminal)

The token is only valid while the terminal session is active, **and is not saved to any file**.

**Windows PowerShell:**

```powershell
$env:TWITTER_AUTH_TOKEN = "your_token_here"
python main.py
```

**Windows Command Prompt:**

```cmd
set TWITTER_AUTH_TOKEN=your_token_here
python main.py
```

**Linux / Mac / Google Colab:**

```bash
export TWITTER_AUTH_TOKEN="your_token_here"
python main.py
```

---

### Option 3: `config.ini` File

Suitable if you want to manage multiple configurations at once.

**Step 1** — Create a `config.ini` file:

```ini
[twitter]
auth_token = your_token_here
```

**Step 2** — Read it in Python code:

```python
import configparser

config = configparser.ConfigParser()
config.read('config.ini')
auth_token = config['twitter']['auth_token']
```

> The `config.ini` file is also added to `.gitignore`, so it's safe.

---
