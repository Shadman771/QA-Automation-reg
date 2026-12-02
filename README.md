# QA_Automation — Regplus World Tax Analyzer

Playwright + Pytest regression framework, built from the real application
(discovered via live browser inspection, not assumed markup). Current scope
spans 4 parent modules behind the app's own top-level product tabs -
**World Tax Analyzer (WTA)**, **RegBriefings**, **Transfer Pricing Analyzer
(TPA)**, and **Workspace** - plus the platform-level **Login** and
**post-login landing page/Dashboard**. See [CLAUDE.md](CLAUDE.md) for the
full, current per-module breakdown (this section below reflects WTA's own
original build and is kept for historical/architectural reference - WTA
remains the module with the deepest coverage: the **Information** workspace,
all 6 **Pillar 2** dropdown sub-pages (Information, Compliance Calendar,
Forms, Simulator, Country Commentary, Regulation, News), the top-level
**News**, **Forms** and **Regulations** modules, all 5 **Treaties** dropdown
sub-pages (Full DTA, PE Clause, Other Articles, WHT Rates, MLI Data), both
**Tools** dropdown sub-pages (Projects - a project management workspace
with create/rename/delete; Questionnaire Creator - a rich-text
questionnaire builder with Start Over/Add to Project), and all 6
**Calculators** dropdown sub-pages). **Workspace** (added most recently)
covers **Dashboard** (Risk Heatmap + filterable News/Alerts feed, 20
tests), **Entities** (data grid, full create/edit/delete through the
3-step wizard, validation, import/export, TP View and chart views, 56
tests), and **Calendar** (custom-event create/edit/delete, validation,
every filter, Agenda and month-grid views, 46 tests), **TP Documenter**
(Local File project create/edit/remove through the wizard, Economic
Research configuration create/remove, the Coming-soon sections, 43
tests) and **Drive** (folder and file create/rename/upload/tag/download/
delete in My Drive, the read-only TP Documents tab, 36 tests) - 201 tests
in all.
Its CRUD tests only touch records they create themselves
(`WorkspaceQA_<tag>_<timestamp>`) and delete them again, on every
environment - see
[Workspace/WORKSPACE_BUSINESS_EXPLORATION.md](Workspace/WORKSPACE_BUSINESS_EXPLORATION.md).

## Architecture

```text
QA_Automation/
├── tests/login/          Login test cases (platform-level, outside the WTA parent module)
├── tests/dashboard/      Landing page test cases (platform-level)
├── tests/wta/            The WTA (World Tax Analyzer) parent module - everything below is a
│                         WTA feature; run them all at once with --feature wta
│   ├── information/      WTA Information workspace test cases
│   ├── pillar2/          Pillar 2 menu + all 6 sub-page test cases
│   ├── news/             WTA News (top-level) test cases
│   ├── forms/            WTA Forms (top-level) test cases
│   ├── regulations/      WTA Regulations (top-level) test cases
│   ├── treaties/         Treaties menu + all 5 sub-page test cases
│   ├── tools/            Tools menu + Projects + Questionnaire Creator test cases
│   └── calculator/       Calculators menu + Corporate Rate Finder, Repatriation Calculator
├── pages/
│   ├── login_page.py, landing_page.py   platform-level (outside pages/wta/)
│   └── wta/              Page Object Model for every WTA feature - wta_common.py (shared
│                         JurisdictionPanel/CategoryTree), information_page.py, pillar2_menu.py,
│                         pillar2_information_page.py, pillar2_compliance_calendar_page.py,
│                         pillar2_forms_page.py, pillar2_country_commentary_page.py,
│                         pillar2_regulation_page.py, pillar2_news_page.py, news_page.py,
│                         forms_page.py, regulations_page.py, treaties_menu.py,
│                         treaties_full_dta_page.py, treaties_pe_clauses_page.py,
│                         treaties_other_articles_page.py, treaties_wht_rates_page.py,
│                         treaties_mli_data_page.py, tools_menu.py, tools_projects_page.py,
│                         tools_questionnaire_creator_page.py, calculator_menu.py,
│                         calculator_rate_finder_page.py, calculator_repatriation_page.py
├── utils/                logger, screenshot (+ per-step evidence),
│                         highlight, Excel writer, HTML report builder,
│                         failure-log writer, cleanup, Case model
├── test_data/            One Excel workbook per feature (generated) - Login/, Dashboard/ at
│                         the top level, every WTA feature nested under WTA/<Feature>/
├── screenshots/PASS|FAIL/<Feature>|WTA/<Feature>/<CaseID>/   final shot + per-step evidence
├── logs/<Feature>|WTA/<Feature>/       action log + failure logs
├── reports/              automation_report.html + execution_results.json
├── config/settings.py    reads .env; also APP_ORIGIN, timeouts, feature_dir() (the shared
│                         platform-vs-WTA path rule every feature-keyed output dir uses)
├── conftest.py           fixtures, session-level report/Excel/summary
├── run_tests.py          entry point (see ALL_COMMANDS.md)
└── .env                  BASE_URL / LOGIN_EMAIL / LOGIN_PASSWORD / HEADLESS
```

## How a test case is built

Every test:
1. Builds a `Case` (utils/case.py) with the ID, title, description,
   precondition, test data and steps.
2. Drives the app through a page object.
3. Calls `case.check(...)` for each meaningful assertion (logged live).
4. Calls the `result(...)` fixture, which screenshots the page, writes the
   Excel/report row, and — on failure — writes a failure log.
5. Asserts `ok` so pytest reports the real pass/fail.

Nothing here is a placeholder: every locator in `pages/login_page.py` and
`pages/landing_page.py` came from inspecting the live DOM, and every
"Actual Result" is generated from what the browser actually returned.

## Watching it run

- `HEADLESS=false` by default (`.env`) - the browser is visible.
- Every run opens a **live dashboard** in your default browser
  (`http://127.0.0.1:8787/dashboard.html`, port auto-increments if busy):
  overall progress bar, pass/fail/blocked counts, the current test case's
  step list (pending → running → done), the current action (click/type/
  navigate/verify), the current assertion (pass/fail), and a live scrolling
  log - all polling `reports/live_state.json` every 400ms.
- In the actual test browser, the exact element being clicked, typed into,
  or verified is outlined in **red** for a moment before the action fires
  (`utils/highlight.py`), so you can follow the automation visually.
- Every one of those highlighted moments is also saved as a **per-step
  evidence screenshot** (`utils/case.py::Case._capture_evidence`), staged
  under `screenshots/_pending/` and moved into the case's PASS/FAIL bucket
  once its outcome is known (`utils/screenshot.py::finalize_evidence`,
  wired up in `conftest.py`'s `result`/`blocked` fixtures). The HTML report
  renders that full list as a labeled "Step-by-Step Evidence" gallery on
  each test case's card (`utils/report_utils.py`), alongside the final
  full-page screenshot - so the red highlight from every step, not just
  whatever was on screen at the very end, is visible in the saved evidence.

## Authentication / session reuse

A full module or suite run logs in **once**, not once per test case.
`conftest.py`'s `_auth_state_path` (session-scoped) calls
`utils/session.py::ensure_session_cached()`, which logs in through the real
UI (reusing pytest-playwright's own `browser` fixture - never a second
Playwright instance) and caches the resulting `storage_state` (cookies +
localStorage) to `.auth/state.json`. The default `page` fixture then builds
every test's context from that cached state, so each test starts already
authenticated instead of repeating the login form. If the cached session
has gone stale, it's detected and refreshed automatically (`_state_is_valid`
probes `/wta/Information` before trusting the cache).

Every non-Login test's `_login`/`_login_and_open` helper now just calls
`utils/auth.py::perform_login(case, page)`, which confirms the session (and
falls back to a real login only if it isn't already authenticated) - see
that module's docstring. This cut the full 64-case suite from ~9m17s to
~7m06s in testing.

`tests/login/conftest.py` overrides the `page` fixture back to a plain,
fresh, unauthenticated context for that directory only - those tests
exercise the login page/flow itself (invalid credentials, empty submit,
masked password, valid-credentials redirect) and must never start
pre-authenticated. `.auth/` is gitignored.

## Setup & running

**Setting up on a new computer (Windows or macOS, VS Code, from a ZIP)?** Follow [PROJECT_SETUP.md](PROJECT_SETUP.md) — the complete beginner-friendly walkthrough. See [ALL_COMMANDS.md](ALL_COMMANDS.md) for every command. Quick start (Windows):

```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
copy .env.example .env      # fill in BASE_URL / LOGIN_EMAIL / LOGIN_PASSWORD
python run_tests.py
```

## Credentials

Read only from `.env` (never committed - see `.gitignore`). The report is
scanned for the plaintext password before it's written (`conftest.py`,
`pytest_sessionfinish`); the run fails loudly if one leaks in.

## Reports

`reports/automation_report.html` is self-contained (screenshots embedded as
base64), filterable by result, and every test case expands to show
description, precondition, test data, steps, expected/actual result,
assertions, and (on failure) the failure diagnostics.

Embedded screenshots (the final-state shot and the full per-step evidence
gallery) are downscaled and re-encoded as JPEG before embedding
(`utils/report_utils.py::_b64_image`, requires `Pillow`) — final shots at
900px wide / quality 60, step-evidence thumbnails at 420px / quality 50 —
so the report stays a few MB instead of ballooning past 100MB on a run
with hundreds of highlighted step screenshots. Full-resolution PNGs are
always kept on disk under `screenshots/`, untouched.

The run also auto-opens the finished report in your default browser and
prints its `file://` URI at the end of every execution.

The report header shows a dynamic **Deployment Successful / Deployment
Blocked** banner with a pass-rate gauge. It compares the run's actual pass
rate against `DEPLOYMENT_SUCCESS_THRESHOLD` in `.env` (default `95`,
i.e. 95%) — change that value and the next report uses it automatically,
no code changes needed. This is computed in `utils/report_utils.py::build_html_report`
from `config/settings.py::DEPLOYMENT_SUCCESS_THRESHOLD`.

## Public report link

A local test run can't publish to the internet by itself, so every run
also best-effort copies `reports/automation_report.html` to
`docs/index.html` and pushes it to the `newrepo` remote's `main` branch
(`utils/publish.py::publish_report`, called from `conftest.py`'s
`pytest_sessionfinish`) — the original `origin` remote
(shadmanshilon/Reg-Automation) has a persistent, unresolved push
permission issue, so publishing targets a second, working remote
(Shadman771/QA-Automation-reg) instead. Once **GitHub Pages** is enabled
on that repo (one-time setup — GitHub → repo → Settings → Pages → Source:
"Deploy from a branch" → Branch: `main`, folder `/docs`), that push
republishes the same stable URL:

```text
https://shadman771.github.io/QA-Automation-reg/
```

The terminal prints this link (plus the local `file://` fallback) in a
clearly marked banner at the end of every run. If publishing fails for any
reason (no network, stale git credentials, nothing new to push), the run
still completes normally — the banner just says so instead of showing a
broken link. This never fails a test run; it's best-effort only.

## Adding / updating / removing a feature

- **Add**: new page object + tests + register in `run_tests.py`'s
  `FEATURE_PATHS`, then `python run_tests.py --feature <Name>`.
- **Update**: edit that feature's page object/tests only.
- **Remove**: delete its `tests/<feature>/`, `pages/<feature>_page.py`,
  `test_data/<Feature>/`, `screenshots/*/<Feature>/`, `logs/<Feature>/`, and
  its `FEATURE_PATHS` entry.

## Troubleshooting

- **`RuntimeError: BASE_URL / LOGIN_EMAIL / LOGIN_PASSWORD must be set`** —
  fill in `.env` (copy from `.env.example`).
- **Browser doesn't launch** — run `python -m playwright install chromium`.
- **A selector broke after an app UI change** — re-run discovery: open the
  page with Playwright, dump `document.querySelectorAll(...)`, and update
  the relevant `pages/*.py` locator.
