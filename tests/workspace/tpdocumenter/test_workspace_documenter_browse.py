"""Workspace > TP Documenter - sections, the Local File project list
(status chips, search, sort, row menu) and the read-only parts of Economic
Research. Nothing is created, edited or removed here, and no pre-existing
project is opened (opening one changes its "last worked on" time).
See pages/workspace/workspace_documenter_page.py for the confirmed layout."""
import datetime
import re

import pytest

from pages.workspace.workspace_dashboard_page import WorkspaceDashboardPage
from pages.workspace.workspace_documenter_page import DOCUMENTER_BASE, WorkspaceDocumenterPage
from tests.workspace._flows import finish, mk, open_documenter, open_economic_research
from utils.auth import perform_login
from utils.wait import wait_for_content

FEATURE = "Workspace TP Documenter"
MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct",
                                          "nov", "dec"])}


def _date(text):
    """'27-Oct-2026' / '18-Sept-2026' -> date (the app abbreviates September as 'Sept')."""
    d, m, y = text.strip().split("-")
    return datetime.date(int(y), MONTHS[m[:3].lower()], int(d))


@pytest.mark.smoke
def test_workspacedocumenter_01_opens_on_local_file_projects(page, result):
    case = mk(page, "WorkspaceDocumenter_01", FEATURE, "TP Documenter opens on the Local File project list",
              "The sidebar route /companydata/Documenter/ must land on .../Documenter/localfile/ and show 'Local "
              "File Projects' with the 'Start a new project' button and the status chips.",
              "1. Log in and open /companydata/Documenter/\n2. Verify the route, heading, button and chips", "-")
    perform_login(case, page)
    doc = WorkspaceDocumenterPage(page)
    case.action("Navigating to /companydata/Documenter/", kind="navigate")
    page.goto(DOCUMENTER_BASE, wait_until="domcontentloaded")
    heading = case.verify_visible(doc.heading_local_file, "'Local File Projects' heading")
    button = wait_for_content(doc.start_project_button, timeout=20000)
    chips = wait_for_content(doc.status_chips, timeout=20000) and set(doc.chip_counts()) == {
        "All", "Still being worked on", "Completed"}
    ok = heading and button and chips and "/companydata/Documenter/localfile" in page.url
    case.check("Local File list is shown on its own route", ok, expected=".../Documenter/localfile/",
               actual=f"url={page.url}, heading={heading}, button={button}, chips={doc.chip_counts()}")
    finish(case, result, ok, f"TP Documenter opened on Local File ({doc.chip_counts()}).",
           f"TP Documenter did not open as expected: url={page.url}, heading={heading}, chips ok={chips}.")


@pytest.mark.smoke
def test_workspacedocumenter_02_reachable_from_workspace_sidebar(page, result):
    case = mk(page, "WorkspaceDocumenter_02", FEATURE, "TP Documenter is reachable from the Workspace sidebar",
              "Clicking 'TP Documenter' in the Workspace sidebar from the Dashboard must open the Local File list.",
              "1. Open Workspace > Dashboard\n2. Click 'TP Documenter'\n3. Verify the Local File list", "-")
    perform_login(case, page)
    dash = WorkspaceDashboardPage(page)
    case.action("Navigating to Workspace > Dashboard", kind="navigate")
    dash.goto()
    doc = WorkspaceDocumenterPage(page)
    case.click(doc.sidebar_link.first, "'TP Documenter' sidebar link")
    opened = wait_for_content(doc.start_project_button, timeout=30000)
    ok = opened and "/companydata/Documenter/localfile" in page.url
    case.check("Local File list opened from the sidebar", ok, expected=".../Documenter/localfile/", actual=page.url,
               locator=doc.start_project_button)
    finish(case, result, ok, "TP Documenter opened from the sidebar.", f"Sidebar navigation failed: url={page.url}.")


@pytest.mark.regression
def test_workspacedocumenter_03_four_sections_with_their_routes(page, result):
    case = mk(page, "WorkspaceDocumenter_03", FEATURE, "TP Documenter offers four sections with their own routes",
              "The section bar must link Local File, Master File, CbC Report and Economic Research to "
              "localfile/, masterfile/, cbcreporting/ and economic-analysis/.",
              "1. Open TP Documenter\n2. Verify the four section links and their labels", "-")
    doc = open_documenter(case, page)
    links = {"Local File": doc.link_local_file, "Master File": doc.link_master_file,
             "CbC Report": doc.link_cbc_report, "Economic Research": doc.link_economic_research}
    got = {k: (v.first.inner_text().strip() if v.count() and v.first.is_visible() else None) for k, v in links.items()}
    ok = all(got[k] == k for k in links)
    case.check("All four section links are shown with the right labels", ok, expected=list(links), actual=got,
               locator=doc.link_local_file)
    finish(case, result, ok, "All four sections are linked.", f"Section links were {got}.")


@pytest.mark.regression
@pytest.mark.parametrize("num,label,slug", [("04", "Master File", "masterfile"), ("05", "CbC Report", "cbcreporting")],
                         ids=["masterfile", "cbcreport"])
def test_workspacedocumenter_coming_soon_section(page, result, num, label, slug):
    case = mk(page, f"WorkspaceDocumenter_{num}", FEATURE, f"{label} is a 'Coming soon' page with no controls",
              f"{label} is not built yet: its page must say '{label} is coming soon', point the user to Local File, "
              "and offer no project list and no 'Start a new project' button.",
              f"1. Open /companydata/Documenter/{slug}/\n2. Verify the Coming soon message\n"
              "3. Verify there is no project table or create button", f"Section: {label}")
    perform_login(case, page)
    doc = WorkspaceDocumenterPage(page)
    case.action(f"Navigating to TP Documenter > {label}", kind="navigate")
    doc.goto_section(slug)
    soon = case.verify_visible(doc.coming_soon, "'Coming soon' badge")
    message = page.get_by_text(f"{label} is coming soon", exact=True)
    msg = wait_for_content(message, timeout=10000)
    controls = doc.start_project_button.count() + doc.table_rows.count()
    ok = soon and msg and controls == 0 and f"/Documenter/{slug}" in page.url
    case.check(f"'{label} is coming soon' is shown and there are no project controls", ok,
               expected="message, 0 controls", actual=f"badge={soon}, message={msg}, controls={controls}",
               locator=message)
    finish(case, result, ok, f"{label} shows its Coming soon page.",
           f"{label} page wrong: badge={soon}, message={msg}, controls={controls}, url={page.url}.")


@pytest.mark.regression
def test_workspacedocumenter_06_status_counts_add_up_and_match_rows(page, result):
    case = mk(page, "WorkspaceDocumenter_06", FEATURE, "Status counts add up and match the project rows",
              "Data integrity: 'Still being worked on' + 'Completed' must equal 'All', and 'All' must equal the "
              "number of project rows listed.",
              "1. Open TP Documenter\n2. Read the three chip counts and the row count\n3. Compare", "-")
    doc = open_documenter(case, page)
    c = doc.chip_counts()
    rows = doc.table_rows.count()
    ok = c.get("Still being worked on", 0) + c.get("Completed", 0) == c.get("All") == rows and rows > 0
    case.check("Working + Completed == All == rows", ok, expected=c.get("All"), actual=f"{c}, {rows} rows",
               locator=doc.status_chips.first)
    finish(case, result, ok, f"Counts are consistent: {c}, {rows} rows.", f"Counts inconsistent: {c}, {rows} rows.")


@pytest.mark.regression
@pytest.mark.parametrize("num,label,completed", [("07", "Completed", True), ("08", "Still being worked on", False)],
                         ids=["completed", "in_progress"])
def test_workspacedocumenter_status_chip_filters_projects(page, result, num, label, completed):
    case = mk(page, f"WorkspaceDocumenter_{num}", FEATURE, f"The '{label}' chip lists exactly those projects",
              f"Selecting '{label}' must list exactly that chip's count of projects, each "
              f"{'showing status Completed' if completed else 'not yet Completed'}; 'All' must restore the full list.",
              f"1. Read the counts\n2. Click '{label}' - verify the rows\n3. Click 'All' - verify the full list",
              f"Chip: {label}")
    doc = open_documenter(case, page)
    counts = doc.chip_counts()
    total = doc.table_rows.count()
    if counts.get(label, 0) == 0:
        actual = f"This account has no '{label}' project - the filter has nothing to list."
        result(case, actual, True)
        pytest.skip(actual)
    case.click(doc.chip(label), f"'{label}' chip")
    page.wait_for_timeout(1200)
    rows = doc.all_rows_info()
    statuses = {r["status"] for r in rows}
    right = all((r["status"] == "Completed") == completed for r in rows)
    case.check(f"Rows equal the '{label}' count and all have the right status",
               len(rows) == counts[label] and right, expected=f"{counts[label]} rows",
               actual=f"{len(rows)} rows, statuses={statuses}")
    case.click(doc.chip("All"), "'All' chip")
    page.wait_for_timeout(1200)
    restored = doc.table_rows.count()
    ok = len(rows) == counts[label] and right and restored == total
    case.check("'All' restores every project", restored == total, expected=total, actual=restored)
    finish(case, result, ok, f"'{label}' listed {len(rows)} project(s); 'All' restored {restored}.",
           f"Chip filter wrong: counts={counts}, listed={len(rows)}, statuses={statuses}, restored={restored}/{total}.")


@pytest.mark.regression
def test_workspacedocumenter_09_search_filters_projects_by_name(page, result):
    case = mk(page, "WorkspaceDocumenter_09", FEATURE, "Search filters the project list by name",
              "Typing part of a live project name must leave at least one project and only projects whose name "
              "contains the term.",
              "1. Read a project name\n2. Type its first 6 characters in Search\n3. Verify every remaining row",
              "Search term: first 6 characters of the last project's name, read at runtime")
    doc = open_documenter(case, page)
    total = doc.table_rows.count()
    names = [r["name"] for r in doc.all_rows_info() if len(r["name"]) >= 4 and not r["name"].startswith("WorkspaceQA_")]
    term = names[-1][:6].strip()
    case.click(doc.search_input, "project Search box")
    doc.type_search(term)
    page.wait_for_timeout(1500)
    found = [r["name"] for r in doc.all_rows_info()]
    ok = 1 <= len(found) <= total and all(term.lower() in n.lower() for n in found)
    case.check("Only projects containing the term remain", ok, expected=f"1..{total} rows containing '{term}'",
               actual=f"{len(found)} rows: {found[:5]}")
    finish(case, result, ok, f"Searching '{term}' left {len(found)} matching project(s).",
           f"Searching '{term}' left {found}.")


@pytest.mark.regression
def test_workspacedocumenter_10_no_match_search_lists_nothing(page, result):
    case = mk(page, "WorkspaceDocumenter_10", FEATURE, "A project search with no matches lists nothing",
              "Typing a term no project contains must leave zero project rows.",
              "1. Open TP Documenter\n2. Type a term that matches nothing\n3. Verify zero rows",
              "Search term: zzzqqq_no_such_project")
    doc = open_documenter(case, page)
    case.click(doc.search_input, "project Search box")
    doc.type_search("zzzqqq_no_such_project")
    page.wait_for_timeout(2000)
    rows = doc.table_rows.count()
    ok = rows == 0
    case.check("No project rows remain", ok, expected=0, actual=rows)
    finish(case, result, ok, "A no-match search listed nothing.", f"No-match search still listed {rows} row(s).")


@pytest.mark.regression
def test_workspacedocumenter_11_default_order_is_last_worked_on_newest_first(page, result):
    case = mk(page, "WorkspaceDocumenter_11", FEATURE, "Projects are listed newest 'Last worked on' first by default",
              "On load the 'Last worked on' column must be the sorted one (aria-sort descending) and the dates must "
              "run newest to oldest.",
              "1. Open TP Documenter\n2. Read aria-sort and every row's date\n3. Verify the order", "-")
    doc = open_documenter(case, page)
    state = doc.column_sort_state("Last worked on")
    dates = [_date(r["date"]) for r in doc.all_rows_info()]
    ordered = dates == sorted(dates, reverse=True)
    ok = state == "descending" and ordered and len(dates) > 0
    case.check("'Last worked on' is descending and the dates are newest first", ok, expected="descending, ordered",
               actual=f"aria-sort={state}, ordered={ordered}, first={dates[:3]}",
               locator=doc.sortable_header("Last worked on"))
    finish(case, result, ok, f"{len(dates)} projects are listed newest first.",
           f"Default order wrong: aria-sort={state}, dates ordered={ordered}.")


def _first_keys(names):
    """First letter/digit of each name, lower-cased. The app sorts with a
    locale collation (punctuation, dashes and spaces are weighed differently
    from Python's ordering - confirmed on Staging), so only the leading
    character is compared, plus the two directions being exact mirrors."""
    keys = []
    for n in names:
        m = re.search(r"[0-9A-Za-z]", n)
        keys.append(m.group(0).lower() if m else "")
    return keys


@pytest.mark.regression
def test_workspacedocumenter_12_project_column_sorts_both_directions(page, result):
    case = mk(page, "WorkspaceDocumenter_12", FEATURE, "'Project' sorts ascending and descending",
              "Clicking the 'Project' header must sort the list by project name: aria-sort must flip, the leading "
              "characters must run A->Z (then Z->A), and the descending list must be the exact reverse of the "
              "ascending one.",
              "1. Click the 'Project' header - record the order\n2. Click again - record the opposite order\n"
              "3. Verify both orders and that they mirror each other", "Column: Project")
    doc = open_documenter(case, page)
    header = doc.sortable_header("Project")
    seen = {}
    for _ in range(3):
        case.click(header, "'Project' column header")
        page.wait_for_timeout(1500)
        state = doc.column_sort_state("Project")
        if state in ("ascending", "descending") and state not in seen:
            rows = doc.all_rows_info()
            # Staging pins the newest ("Pick up here") project to the top
            # under every sort - it is not part of the sorted sequence.
            if rows and rows[0]["action"] == "Pick up here":
                rows = rows[1:]
            seen[state] = [r["name"] for r in rows]
        if len(seen) == 2:
            break
    asc, desc = seen.get("ascending", []), seen.get("descending", [])
    asc_ok = bool(asc) and _first_keys(asc) == sorted(_first_keys(asc))
    desc_ok = bool(desc) and _first_keys(desc) == sorted(_first_keys(desc), reverse=True)
    mirror = sorted(asc) == sorted(desc) and _first_keys(asc) == _first_keys(desc)[::-1]
    ok = asc_ok and desc_ok and mirror
    case.check("Ascending runs A->Z, descending Z->A, and they mirror each other", ok,
               expected="ordered both ways", actual=f"asc ok={asc_ok} {asc[:3]}, desc ok={desc_ok} {desc[:3]}, "
                                                    f"mirror={mirror}", locator=header)
    finish(case, result, ok, "'Project' sorted correctly in both directions.",
           f"'Project' sort check failed: asc ok={asc_ok}, desc ok={desc_ok}, mirror={mirror}; "
           f"asc starts {asc[:4]}, desc starts {desc[:4]}.")


@pytest.mark.regression
def test_workspacedocumenter_13_row_progress_figures_are_consistent(page, result):
    case = mk(page, "WorkspaceDocumenter_13", FEATURE, "Each project's file count matches its 'x of N ready' figure",
              "Data integrity: for every project, the N in 'N local file(s)' must equal the N in 'x of N ready' and "
              "x must not exceed N. A draft with no entities yet must say so in both columns ('Companies not "
              "chosen yet' / 'Not created yet'). (A 'Completed' project is not required to have every file ready - "
              "Staging holds a completed project with 1 of 8 ready.)",
              "1. Open TP Documenter\n2. Parse both figures for every row\n3. Verify they agree", "-")
    doc = open_documenter(case, page)
    bad = []
    rows = doc.all_rows_info()
    for r in rows:
        f = re.match(r"^(\d+) local files?$", r["files"])
        g = re.match(r"^(\d+) of (\d+) ready$", r["ready"])
        empty_draft = r["files"] == "Companies not chosen yet" and r["ready"] == "Not created yet"
        counted = bool(f and g and int(f.group(1)) == int(g.group(2)) and int(g.group(1)) <= int(g.group(2)))
        if not (counted or empty_draft):
            bad.append((r["name"], r["files"], r["ready"], r["status"]))
    ok = bool(rows) and not bad
    case.check("File counts and ready figures agree on every row", ok, expected="no inconsistent rows",
               actual=f"{len(rows)} rows, inconsistent={bad[:5]}")
    finish(case, result, ok, f"All {len(rows)} projects have consistent progress figures.",
           f"Inconsistent rows: {bad[:8]}.")


@pytest.mark.regression
def test_workspacedocumenter_14_row_action_matches_project_status(page, result):
    case = mk(page, "WorkspaceDocumenter_14", FEATURE, "Each row's button matches where the project stands",
              "The row button must be 'View files' for a Completed project, 'Open files' once the files step is "
              "reached (Step 3 of 3) and 'Continue' for earlier steps. On the build that has no pick-up card "
              "(Staging) the newest row's button reads 'Pick up here' instead.",
              "1. Open TP Documenter\n2. For every row compare the status/step with the button label", "-")
    doc = open_documenter(case, page)
    rows = page.evaluate("""() => [...document.querySelectorAll('table tbody tr')].map(tr => {
        const c = [...tr.children].map(td => td.innerText.trim());
        return [c[1].split('\\n')[0], c[2].replace(/\\n+/g, ' | '), c[5]];
    })""")
    bad = []
    for i, (name, stands, action) in enumerate(rows):
        want = "View files" if stands.startswith("Completed") else ("Open files" if "Step 3 of 3" in stands else "Continue")
        if action != want and not (i == 0 and action == "Pick up here"):
            bad.append((name, stands, action, want))
    pick_up_rows = [i for i, r in enumerate(rows) if r[2] == "Pick up here"]
    if pick_up_rows not in ([], [0]):
        bad.append(("'Pick up here' must only be on the newest row", pick_up_rows, "", ""))
    ok = bool(rows) and not bad
    case.check("Every row's button matches its status", ok, expected="no mismatches",
               actual=f"{len(rows)} rows, mismatches={bad[:5]}")
    finish(case, result, ok, f"All {len(rows)} rows offer the right action for their status.",
           f"Rows with the wrong button (name, status, shown, expected): {bad[:8]}.")


@pytest.mark.regression
def test_workspacedocumenter_15_row_menu_offers_edit_and_remove(page, result):
    case = mk(page, "WorkspaceDocumenter_15", FEATURE, "A project row's menu offers Edit and Remove",
              "Opening a row's menu must offer Edit and Remove. (The menu is only opened - no action is taken on "
              "the pre-existing project.)",
              "1. Open TP Documenter\n2. Open the first row's menu\n3. Verify Edit and Remove", "-")
    doc = open_documenter(case, page)
    first = doc.all_rows_info()[0]["name"]
    case.click(doc.table_rows.first.locator("td").first.locator(".reg-icon-button"), f"row menu of '{first}'")
    edit = wait_for_content(doc.menu_edit, timeout=10000)
    remove = doc.menu_remove.first.is_visible()
    ok = edit and remove
    case.check("Menu shows Edit and Remove", ok, expected="Edit + Remove", actual=f"Edit={edit}, Remove={remove}",
               locator=doc.menu_remove)
    finish(case, result, ok, "Row menu offered Edit and Remove.", f"Row menu showed Edit={edit}, Remove={remove}.")


@pytest.mark.regression
def test_workspacedocumenter_16_most_recent_project_is_offered_to_pick_up(page, result):
    case = mk(page, "WorkspaceDocumenter_16", FEATURE, "The most recent project is offered to pick up",
              "The project at the top of the default (newest first) list must be offered for resuming: as the "
              "'Pick up where you left off' card naming it (RC / Live build) or as a 'Pick up here' button on its "
              "row (Staging build).",
              "1. Open TP Documenter\n2. Read how the newest project is offered\n3. Verify it names the first row",
              "-")
    doc = open_documenter(case, page)
    first = doc.all_rows_info()[0]["name"]
    pick = doc.pickup_project()
    ok = pick["style"] in ("card", "row button") and first in pick["text"]
    case.check("The newest project is offered to pick up", ok, expected=f"card or row button naming '{first}'",
               actual=f"style={pick['style']}, text='{pick['text'][:120]}'",
               locator=doc.pickup_label if pick["style"] == "card" else doc.table_rows.first)
    finish(case, result, ok, f"'{first}' is offered to pick up ({pick['style']}).",
           f"Pick-up offer wrong: expected '{first}', style={pick['style']}, text='{pick['text'][:160]}'.")


@pytest.mark.regression
def test_workspacedocumenter_17_economic_research_lists_projects_with_four_steps(page, result):
    case = mk(page, "WorkspaceDocumenter_17", FEATURE, "Economic Research lists projects, each with its four steps",
              "Economic Research must show its heading, the 'Economic Research Project' button, and one card per "
              "project naming the steps Configuration, Comparable Search, Profitability and Report.",
              "1. Open TP Documenter > Economic Research\n2. Verify the heading and button\n3. Verify every card", "-")
    doc = open_economic_research(case, page)
    heading = case.verify_visible(doc.er_heading, "'Economic Research Projects' heading")
    button = doc.er_new_button.is_visible()
    cards = [c.inner_text() for c in doc.er_cards.all()]
    steps = ("Configuration", "Comparable Search", "Profitability", "Report")
    incomplete = [c.split("\n")[0] for c in cards if not all(s in c for s in steps)]
    ok = heading and button and not incomplete and "/Documenter/economic-analysis" in page.url
    case.check("Heading, create button and complete cards are shown", ok, expected="every card has 4 steps",
               actual=f"heading={heading}, button={button}, {len(cards)} cards, incomplete={incomplete}")
    finish(case, result, ok, f"Economic Research lists {len(cards)} project(s), each with four steps.",
           f"Economic Research wrong: heading={heading}, button={button}, incomplete cards={incomplete}.")
