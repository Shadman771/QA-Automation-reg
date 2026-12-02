# Project Setup — from a brand-new computer to your first passing test

This guide takes you from "I just received this project as a ZIP file" to "I ran a test and opened its report". It assumes you have never used this framework, Python test tools or VS Code before. Follow the sections in order.

- **What this project is:** an automated test suite for the Regplus web application (World Tax Analyzer, Transfer Pricing Analyzer, RegBriefings and Workspace). It opens a real Chrome-type browser, clicks through the live application like a person would, checks the results, and produces an HTML report with screenshots.
- **What it is built with:** Python, pytest (the test runner) and Playwright (the browser driver). You do **not** install Java, Maven, Selenium, ChromeDriver or Node.js — Playwright downloads and manages its own browser.
- **Time needed:** about 15–20 minutes, most of it downloads.

---

## Contents

1. [What you need before you start](#1-what-you-need-before-you-start)
2. [The complete workflow at a glance](#2-the-complete-workflow-at-a-glance)
3. [Step 1 — Install the tools (Windows)](#3-step-1--install-the-tools-windows)
4. [Step 1 — Install the tools (macOS)](#4-step-1--install-the-tools-macos)
5. [Step 2 — Unzip the project and open it in VS Code](#5-step-2--unzip-the-project-and-open-it-in-vs-code)
6. [Step 3 — Install the project (Windows)](#6-step-3--install-the-project-windows)
7. [Step 3 — Install the project (macOS)](#7-step-3--install-the-project-macos)
8. [Step 4 — Configure the environment (.env)](#8-step-4--configure-the-environment-env)
9. [Step 5 — Tell VS Code to use the project's Python](#9-step-5--tell-vs-code-to-use-the-projects-python)
10. [Step 6 — Run your first test](#10-step-6--run-your-first-test)
11. [Running tests — every option](#11-running-tests--every-option)
12. [Reports, screenshots, logs and Excel test cases](#12-reports-screenshots-logs-and-excel-test-cases)
13. [Every day after setup](#13-every-day-after-setup)
14. [Troubleshooting](#14-troubleshooting)
15. [For the person sending the ZIP](#15-for-the-person-sending-the-zip)
16. [Project layout and other documents](#16-project-layout-and-other-documents)

---

## 1. What you need before you start

| You need | Why | Where it comes from |
|---|---|---|
| A Windows 10/11 PC or a Mac (macOS 12 or newer) | — | — |
| An internet connection | Downloads Python packages (~50 MB) and the Playwright browser (~150 MB), and the tests run against the live website | — |
| **Python 3.11, 3.12 or 3.13** | Runs the tests. The project is validated on Python 3.13 | Installed in Step 1 |
| **VS Code** | Editor and built-in terminal | Installed in Step 1 |
| **A Regplus test account**: login URL, email and password | The tests log in to the real application | Ask the person who sent you the project |

Python packages the project uses (all installed automatically from `requirements.txt` in Step 3 — you never install these one by one):

| Package | What it does here |
|---|---|
| `playwright` | Drives the browser |
| `pytest` | Finds and runs the tests |
| `pytest-playwright` | Connects pytest and Playwright (gives each test a fresh browser page) |
| `python-dotenv` | Reads your settings from the `.env` file |
| `openpyxl` | Writes the auto-generated Excel test-case sheets |
| `jinja2` | Builds the HTML report |
| `Pillow` | Processes the evidence screenshots |
| `requests` | Calls a few public calculator APIs to cross-check results |

> **Important:** if you only have Python 3.10 or older, install a newer one in Step 1. Older versions are not supported.

---

## 2. The complete workflow at a glance

```
Install Python + VS Code            (Step 1, once per computer)
        |
Unzip the project, open it in VS Code    (Step 2)
        |
Run the setup script in VS Code's terminal   (Step 3)
   -> creates .venv, installs requirements.txt, installs the Chromium browser, creates .env
        |
Put the real URL / email / password in .env   (Step 4)
        |
Select the .venv Python in VS Code   (Step 5)
        |
python run_tests.py --test LOGIN_01   (Step 6)  ->  report opens in your browser
```

---

## 3. Step 1 — Install the tools (Windows)

### 3.1 Install Python

1. Open **https://www.python.org/downloads/** and download the latest **Python 3.13** Windows installer (64-bit).
2. Run the installer. On the very first screen, **tick "Add python.exe to PATH"** at the bottom. This is the most common thing people miss.
3. Click **Install Now** and wait for "Setup was successful".

Alternative (if you prefer the command line and have `winget`): open PowerShell and run

```powershell
winget install -e --id Python.Python.3.13
```

### 3.2 Install VS Code

1. Download from **https://code.visualstudio.com/** and run the installer.
2. On the "Select Additional Tasks" screen, tick **"Add 'Open with Code' action to Windows Explorer directory context menu"** and **"Add to PATH"**.

Or with winget: `winget install -e --id Microsoft.VisualStudioCode`

### 3.3 Check that both work

Close any open terminals, then open a **new** PowerShell window (Start menu → type `PowerShell` → Enter) and run:

```powershell
python --version
code --version
```

You should see `Python 3.13.x` (or 3.11/3.12) and a VS Code version number.

- If `python --version` opens the Microsoft Store or says "not recognized", Python was installed without "Add to PATH". Re-run the installer, choose **Modify**, and tick **Add Python to environment variables** — or use `py --version` instead (the setup script accepts either).

Git is **not** required to run the project from a ZIP.

---

## 4. Step 1 — Install the tools (macOS)

### 4.1 Install Homebrew (the macOS package manager)

Open **Terminal** (press `Cmd + Space`, type `Terminal`, press Enter) and paste:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Follow the prompts (it asks for your Mac password). **At the end it prints two or three "Next steps" commands — run them**; on Apple Silicon Macs (M1/M2/M3/M4) they add `/opt/homebrew/bin` to your PATH. Then close and reopen Terminal.

### 4.2 Install Python and VS Code

```bash
brew install python@3.13
brew install --cask visual-studio-code
```

(Without Homebrew: download Python from https://www.python.org/downloads/macos/ and VS Code from https://code.visualstudio.com/, then drag VS Code into Applications.)

### 4.3 Check that both work

```bash
python3 --version
code --version
```

If `code` is "command not found": open VS Code, press `Cmd + Shift + P`, type **Shell Command: Install 'code' command in PATH**, press Enter, then reopen Terminal.

> On macOS the command is **`python3`**, not `python`, until you activate the project's virtual environment in Step 3. After activation, `python` works too.

---

## 5. Step 2 — Unzip the project and open it in VS Code

1. Move the ZIP somewhere simple, for example `Documents`, and extract it:
   - **Windows:** right-click the ZIP → **Extract All…** → Extract.
   - **macOS:** double-click the ZIP.
2. You should now have a folder (for example `QA_Automation`) that **directly** contains `run_tests.py`, `requirements.txt`, `conftest.py` and the folders `pages`, `tests`, `utils`, `config`. If you instead see a single folder inside a folder, use the inner one.
   - Avoid putting it inside a OneDrive/iCloud-synced folder if you can — syncing can lock files while tests write screenshots.
3. Open VS Code → **File → Open Folder…** (macOS: **File → Open…**) → select that project folder → **Select Folder / Open**.
4. If VS Code asks **"Do you trust the authors of the files in this folder?"**, click **Yes, I trust the authors**. (In Restricted Mode the Python extension and terminal tasks are limited.)
5. Install the Python extension: click the **Extensions** icon on the left bar (four squares) or press `Ctrl + Shift + X` (macOS `Cmd + Shift + X`), search **Python**, and install **Python** by **Microsoft** (it also installs Pylance). Optional but helpful: **Playwright Test for VSCode** is *not* needed — this project uses Python, not the Node.js Playwright runner.
6. Open the built-in terminal: menu **Terminal → New Terminal** (or `` Ctrl + ` ``). The terminal opens **already inside the project folder** — every command below is typed there.
   - **Windows:** make sure the terminal is **PowerShell** (the dropdown arrow next to `+` in the terminal panel → **PowerShell**). The commands below are PowerShell commands.
   - **macOS:** the default `zsh` terminal is fine.

---

## 6. Step 3 — Install the project (Windows)

In VS Code's PowerShell terminal, inside the project folder:

### 6.1 Allow local scripts to run (one time per Windows user)

Windows blocks `.ps1` scripts by default. This allows scripts you created or downloaded and unblocked, for your user only:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Answer **Y** if asked. Files extracted from a downloaded ZIP are marked as "from the internet"; unblock the project's files once:

```powershell
Get-ChildItem -Recurse | Unblock-File
```

### 6.2 Run the setup script (recommended)

```powershell
.\scripts\setup.ps1
```

It does, in order, and is safe to run again at any time:

1. Checks that Python 3.11+ is installed.
2. Creates a private Python environment in the folder `.venv` (so nothing is installed into your system Python).
3. Installs every package in `requirements.txt`.
4. Downloads Playwright's **Chromium** browser (the only browser this project uses — no separate ChromeDriver needed).
5. Creates `.env` from `.env.example` **only if `.env` does not exist yet** (it never overwrites your settings).

It ends with `== Setup complete ==`.

### 6.3 Or do the same steps by hand

Use this if the script fails or you want to see each step:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
Copy-Item .env.example .env      # skip this line if .env already exists
```

(If `python` isn't recognised, use `py` in the first line: `py -m venv .venv`.)

### 6.4 Activate the environment

Every new terminal needs this once before running tests:

```powershell
.\.venv\Scripts\Activate.ps1
```

Your prompt now starts with `(.venv)`. Check it:

```powershell
python --version
python -m playwright --version
```

---

## 7. Step 3 — Install the project (macOS)

In VS Code's terminal, inside the project folder:

### 7.1 Run the setup script (recommended)

```bash
bash scripts/setup.sh
```

It performs the same five steps as the Windows script (check Python, create `.venv`, install `requirements.txt`, install Chromium, create `.env` if missing) and ends with `== Setup complete ==`. A message about skipping `install-deps` is normal on macOS — that step only matters on Linux.

### 7.2 Or do the same steps by hand

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
cp -n .env.example .env          # -n = don't overwrite an existing .env
```

### 7.3 Activate the environment

Every new terminal needs this once before running tests:

```bash
source .venv/bin/activate
```

Your prompt now starts with `(.venv)`. Check it:

```bash
python --version
python -m playwright --version
```

---

## 8. Step 4 — Configure the environment (.env)

All settings — which website to test, the login, timeouts — live in one file named **`.env`** in the project folder. The code never contains credentials; it reads them from here.

1. In VS Code's Explorer panel, click **`.env`** to open it. (Files starting with a dot are hidden in Windows Explorer/Finder but always visible in VS Code. If it doesn't exist, re-run the setup script or copy `.env.example` to `.env`.)
2. Fill in the three required values with what you were given:

```ini
BASE_URL=https://<the-environment-host>/auth/login/
LOGIN_EMAIL=your.test.account@example.com
LOGIN_PASSWORD=your-password
```

3. Save the file (`Ctrl + S` / `Cmd + S`).

### All settings

| Setting | Required | Default | Meaning |
|---|---|---|---|
| `BASE_URL` | **Yes** | — | The **login page URL** of the environment to test, ending in `/auth/login/`. The site's address (origin) is worked out from it. |
| `LOGIN_EMAIL` | **Yes** | — | Test account email |
| `LOGIN_PASSWORD` | **Yes** | — | Test account password |
| `HEADLESS` | No | `false` | `false` = you watch the browser work (recommended). `true` = runs invisibly, a bit faster. |
| `BROWSER` | No | `chromium` | Leave as `chromium` — the only browser installed and supported. |
| `TIMEOUT` | No | `30000` | General timeout in milliseconds |
| `DEFAULT_TIMEOUT_MS` | No | `60000` | Max wait for an element to become clickable/fillable (ms) |
| `NAVIGATION_TIMEOUT_MS` | No | `30000` | Max wait for a page to load (ms) |
| `ASSERTION_TIMEOUT_MS` | No | `60000` | Max wait for expected content to appear (ms). Raise it if a slow environment times out. |
| `DEPLOYMENT_SUCCESS_THRESHOLD` | No | `95` | Pass-rate % the report needs to show "Deployment Successful" |

### Rules for values

- No spaces around `=`.
- If a password contains `#`, spaces or quotes, wrap it in double quotes: `LOGIN_PASSWORD="p@ss #1 word"` — otherwise everything after `#` is treated as a comment.
- One setting per line.

### Switching between environments (RC / Staging / Live)

The project tests whichever environment `BASE_URL` points to. A convenient way to switch is to keep one block per environment in `.env` and comment out (`#`) the ones you are not using:

```ini
# --- RC ---
BASE_URL=https://<rc-host>/auth/login/
LOGIN_EMAIL=rc.account@example.com
LOGIN_PASSWORD=rc-password

# --- Staging ---
# BASE_URL=https://<staging-host>/auth/login/
# LOGIN_EMAIL=staging.account@example.com
# LOGIN_PASSWORD=staging-password
```

Ask the sender for each environment's URL and account. After switching, nothing else is needed: the framework notices the login session belongs to a different site and logs in again automatically. (Deleting the `.auth` folder also forces a fresh login and is always safe.)

> **Live is production.** Some tests create and then delete their own clearly-named test records (`WorkspaceQA_...`, `ToolsQA_...`). They clean up after themselves, but only run against Live if the project owner has said you may.

### Keep `.env` private

`.env` holds a real password. Don't email it, commit it, or paste it into chats. It is listed in `.gitignore`, so git never uploads it.

---

## 9. Step 5 — Tell VS Code to use the project's Python

So VS Code's editor (and its Run/Testing buttons) use the packages you just installed:

1. Press `Ctrl + Shift + P` (macOS `Cmd + Shift + P`).
2. Type **Python: Select Interpreter** and press Enter.
3. Pick the entry that shows **`.venv`** — e.g. `Python 3.13.x ('.venv': venv) .\.venv\Scripts\python.exe` on Windows or `./.venv/bin/python` on macOS. If it isn't listed, choose **Enter interpreter path… → Find…** and select `.venv\Scripts\python.exe` (Windows) or `.venv/bin/python` (macOS).
4. Close the terminal (trash-can icon) and open a new one (**Terminal → New Terminal**). VS Code now activates `.venv` automatically — the prompt shows `(.venv)`. If it doesn't, run the activate command from Step 3.

Optional — the **Testing** panel (beaker icon on the left): press `Ctrl/Cmd + Shift + P` → **Python: Configure Tests** → **pytest** → **. (root directory)**. VS Code then lists every test and lets you run one by clicking ▶. The terminal commands below remain the recommended way, because they also clean old results and print the report link.

---

## 10. Step 6 — Run your first test

With `(.venv)` showing in the terminal prompt:

```bash
python run_tests.py --test LOGIN_01
```

What you should see:

1. The terminal prints `Running single test case: LOGIN_01`.
2. A **live dashboard** opens in your browser at `http://127.0.0.1:8787/dashboard.html`, showing progress.
3. A Chromium window opens, loads the login page, and red boxes briefly highlight each element as it is checked.
4. The terminal ends with a line like `1 passed in 12.3s`.
5. The HTML report opens automatically, and its location is printed as a `file://...` link.

LOGIN_01 only checks that the login page loads, so it confirms the setup and the `BASE_URL`. Then confirm your credentials with a test that actually logs in:

```bash
python run_tests.py --test LOGIN_05
```

**If both pass, setup is complete.** If not, see [Troubleshooting](#14-troubleshooting).

> The very first login on a new computer can be slow. If LOGIN_05 fails with "did not redirect … Ended on …/auth/login/", run it once more before changing anything — it allows the redirect only a short moment. If it fails again, check the credentials in `.env`.
>
> A yellow "1 warning" (`PytestRemovedIn10Warning … base_url`) at the end of a run is harmless; it comes from a plugin, not from the tests.

---

## 11. Running tests — every option

Always run from the project folder with `(.venv)` active. Commands are identical on Windows and macOS.

### A single test case

```bash
python run_tests.py --test LOGIN_05
python run_tests.py --test WorkspaceDrive_26
python run_tests.py --test P2Info_04
```

The ID is the Test Case ID shown in the report and the Excel sheets (case does not matter). `--test` matches test **names**, so for a few parametrized cases whose ID isn't in the function name use pytest directly with part of the function name:

```bash
python -m pytest tests -k "status_chip_filters" -v
```

### One feature

```bash
python run_tests.py --feature login
python run_tests.py --feature calculator
python run_tests.py --feature drive
```

### One whole product (parent module)

```bash
python run_tests.py --feature wta            # World Tax Analyzer
python run_tests.py --feature tpa            # Transfer Pricing Analyzer
python run_tests.py --feature regbriefings   # RegBriefings
python run_tests.py --feature workspace      # Workspace
```

### All feature names accepted by `--feature`

| Area | Names |
|---|---|
| Platform | `login`, `dashboard` |
| World Tax Analyzer | `wta` (all), `information`, `pillar2`, `news`, `forms`, `regulations`, `treaties`, `tools`, `calculator` |
| RegBriefings | `regbriefings` (all), `mybriefs`, `worldtaxbrief`, `transferpricingbrief`, `taxtreatybrief`, `archive`, `preferences` |
| Transfer Pricing Analyzer | `tpa` (all), `tpahome`, `nationalrules`, `internationalguidelines`, `tpanews`, `tpaforms`, `tparegulations`, `caselaw`, `tpatreaties`, `tpacommentary`, `tpatools`, `tpabeps`, `bepsquestionnaire`, `bepsmapper` |
| Workspace | `workspace` (all), `workspacedashboard`, `entities`, `calendar`, `tpdocumenter`, `drive` |

A typo prints the full list of valid names.

### Smoke and regression

```bash
python run_tests.py --smoke                          # quick critical-path check, whole project
python run_tests.py --regression                     # full functional coverage
python run_tests.py --feature workspace --smoke      # combine with a feature
```

### The complete suite

```bash
python run_tests.py
```

About 670 tests; expect several hours with a visible browser. Use `--headless` to run it without a window (somewhat faster).

### Useful options

| Option | Effect |
|---|---|
| `--headed` | Force a visible browser for this run |
| `--headless` | Force an invisible browser for this run |
| `--keep` | Don't delete the previous run's screenshots/logs/report first |

Stop a run at any time with `Ctrl + C` in the terminal.

### See what would run, without running it

```bash
python -m pytest tests/workspace --collect-only -q
```

---

## 12. Reports, screenshots, logs and Excel test cases

Every run creates these automatically — you don't need a separate "generate report" step. Each new run first clears the previous run's results (use `--keep` to keep them).

| Output | Where | What's in it |
|---|---|---|
| **HTML report** | `reports/automation_report.html` | One self-contained page: totals, pass rate, every test with its steps, expected vs. actual, and embedded screenshots. Opens automatically at the end of a run; otherwise double-click it in Explorer/Finder, or right-click it in VS Code → **Reveal in File Explorer / Finder**. You can email this single file. |
| Raw results | `reports/execution_results.json` | The same results as data |
| **Live dashboard** | `http://127.0.0.1:8787/dashboard.html` | Real-time progress while a run is going (local only, stops with the run) |
| **Screenshots** | `screenshots/PASS/...` and `screenshots/FAIL/...` | Evidence screenshots, sorted by result, then product and feature |
| **Logs** | `logs/<Feature>/<Feature>.log` (or `logs/<Product>/<Feature>/...`) | Detailed step-by-step log per feature — the first place to look when a test fails |
| **Excel test cases** | `test_data/<Product>/<Feature>/<Feature>_Test_Cases.xlsx` | Test case sheet per feature (ID, title, steps, expected, actual, status), regenerated from every run. Don't edit by hand. |

A **failed** test is not always a setup problem: some tests deliberately fail because they document real, known application defects (listed in `CLAUDE.md`). Read the failure's "Actual" text in the report — it explains what the application did.

---

## 13. Every day after setup

```bash
# open the project folder in VS Code, open a terminal, then:
.\.venv\Scripts\Activate.ps1        # Windows (skip if the prompt already shows (.venv))
source .venv/bin/activate           # macOS  (skip if the prompt already shows (.venv))

python run_tests.py --feature login   # or any command from section 11
```

If you receive an updated copy of the project, re-run the setup script — it only installs what changed and never touches your `.env`.

---

## 14. Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognised (Windows) | Python isn't on PATH. Re-run the Python installer → Modify → tick "Add Python to environment variables", then open a new terminal. Or use `py` instead of `python`. |
| `python` opens the Microsoft Store | Windows Settings → Apps → Advanced app settings → **App execution aliases** → turn off both "python" entries. |
| `command not found: python` (macOS) | Use `python3` until `.venv` is activated. |
| `...setup.ps1 cannot be loaded because running scripts is disabled` | Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, then `Get-ChildItem -Recurse \| Unblock-File`. |
| `ModuleNotFoundError: No module named 'playwright'` (or pytest, dotenv…) | `.venv` isn't active. Run the activate command (section 13), or re-run the setup script. |
| `Executable doesn't exist at ...ms-playwright...` | The browser wasn't downloaded: `python -m playwright install chromium` |
| Browser download blocked by a company proxy/firewall | Set the proxy first, e.g. PowerShell `$env:HTTPS_PROXY="http://proxy:port"` / macOS `export HTTPS_PROXY=http://proxy:port`, then rerun the install command, or ask IT to allow `playwright.azureedge.net` and `cdn.playwright.dev`. |
| Every test fails at login / lands back on the login page | Check `BASE_URL` (must end with `/auth/login/`), `LOGIN_EMAIL`, `LOGIN_PASSWORD` in `.env`. Quote passwords containing `#`. Then delete the `.auth` folder and retry. |
| Many tests suddenly time out at the very first step | The saved login session went stale. Delete the `.auth` folder and run again. |
| Timeouts on a slow environment | Increase `ASSERTION_TIMEOUT_MS` / `DEFAULT_TIMEOUT_MS` in `.env` (e.g. to `90000`). |
| `Unknown feature '...'` | Use a name from the table in section 11 (the error message lists them all). |
| `--test` runs nothing (`0 selected`) | The ID may belong to a parametrized test — use `python -m pytest tests -k "<part of the test name>" -v`. |
| Port 8787 already in use | Another run is still open. Close the other terminal (or wait for it to finish). The tests still run either way. |
| Locked-file errors when cleaning old results (Windows) | Close the report/Excel file if it is open, or move the project out of a OneDrive-synced folder. |
| Message "not published this run" at the end | Harmless — see section 15. |

---

## 15. For the person sending the ZIP

### What to leave out of the ZIP

| Leave out | Why |
|---|---|
| `.venv/` | Computer-specific (and large). The recipient's setup script recreates it. A Windows `.venv` does not work on a Mac and vice versa. |
| `.auth/` | Your saved login session. |
| `.env` | Contains your password. Send credentials separately (e.g. by a password manager or a separate secure message), and let the recipient fill in their own `.env` from `.env.example`. If you do include it, tell the recipient. |
| `.git/` (optional) | Not needed to run tests. Leave it out unless the recipient should be able to push to your repository. |
| `__pycache__/`, `.pytest_cache/`, `reports/*.html`, `screenshots/PASS/*`, `screenshots/FAIL/*`, `logs/*` | Regenerated by every run. |
| `.claude/` (optional) | Claude Code's local settings for this folder; not needed to run tests. |

**Windows (PowerShell, from the folder that contains the project folder)** — a clean ZIP without those folders:

```powershell
$src = "QA_Automation"; $tmp = "$env:TEMP\qa_share\QA_Automation"
robocopy $src $tmp /E /XD .venv .auth .git __pycache__ .pytest_cache /XF .env | Out-Null
Compress-Archive -Path $tmp -DestinationPath QA_Automation.zip -Force
Remove-Item "$env:TEMP\qa_share" -Recurse -Force
```

**macOS (Terminal, from the folder that contains the project folder):**

```bash
zip -r QA_Automation.zip QA_Automation -x "*/.venv/*" "*/.auth/*" "*/.git/*" "*/__pycache__/*" "*/.pytest_cache/*" "*/.env"
```

Send the recipient: the ZIP, the environment URL(s), and a test account email/password.

### The automatic report publishing step

After each run the framework tries to commit the HTML report to `docs/index.html` and push it to the project owner's GitHub repository (remote `newrepo`) for GitHub Pages. On a copy without `.git`, or without access to that repository, this step simply prints **"not published this run"** and nothing else is affected. To skip it deliberately on a machine that *does* have git access, prefix a command with `GIT_DIR=/nonexistent_no_publish` (macOS/Git Bash) or run `$env:GIT_DIR="C:\nonexistent_no_publish"` first (PowerShell).

---

## 16. Project layout and other documents

```
QA_Automation/
├── run_tests.py          <- the command you run
├── requirements.txt      <- Python packages
├── .env.example          <- settings template (copied to .env)
├── conftest.py           <- browser/session setup, report + Excel generation
├── pytest.ini            <- pytest markers (smoke, regression)
├── config/settings.py    <- reads .env
├── pages/                <- one class per application page (locators + actions)
├── tests/                <- the tests, one folder per product/feature
├── utils/                <- reporting, screenshots, login session, helpers
├── scripts/setup.ps1     <- Windows setup
├── scripts/setup.sh      <- macOS/Linux setup
├── reports/  screenshots/  logs/  test_data/   <- generated by each run
└── docs/                 <- published copy of the latest report
```

| Document | Read it for |
|---|---|
| `README.md` | Overview of the framework |
| `ALL_COMMANDS.md` | Every command, with more examples |
| `CLAUDE.md` / `AGENT.md` | Detailed per-module notes, known application defects, environment differences |
| `GIT_WORKFLOW.md` | Pulling, committing and pushing with git |
| `TPA/`, `Workspace/` | Business explanations of what each product's features do |
