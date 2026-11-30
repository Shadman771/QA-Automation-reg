"""Workspace > Drive - navigation, layout, views, search and the read-only
TP Documents tab. Nothing is created, uploaded, changed or deleted here.
See pages/workspace/workspace_drive_page.py for the confirmed live layout."""
import pytest

from pages.workspace.workspace_dashboard_page import WorkspaceDashboardPage
from pages.workspace.workspace_drive_page import WorkspaceDrivePage
from tests.workspace._flows import drive_search, finish, mk, open_drive
from utils.auth import perform_login
from utils.wait import wait_for_content

FEATURE = "Workspace Drive"
ROOT_TOOLBAR = ["New folder", "Upload", "Select all", "Refresh", "Search files", "View", "Details"]


@pytest.mark.smoke
def test_workspacedrive_01_my_drive_loads_with_file_manager(page, result):
    case = mk(page, "WorkspaceDrive_01", FEATURE, "Drive opens on My Drive with the file manager",
              "The direct link /companydata/drive/ must land on /drive/mydrive at the 'My Drive' root and show the "
              "file manager with its toolbar and either a listing or the empty state.",
              "1. Log in and open /companydata/drive/\n2. Verify the route, breadcrumb, toolbar and listing", "-")
    drv = open_drive(case, page)
    case.step(2, "Verify the route, breadcrumb, toolbar and listing")
    fm = case.verify_visible(drv.file_manager, "file manager")
    tools = drv.toolbar_titles()
    listing = drv.rows.count() > 0 or drv.empty_state.count() > 0
    ok = fm and "/companydata/drive/mydrive" in page.url and drv.crumbs() == ["My Drive"] \
        and all(t in tools for t in ROOT_TOOLBAR) and listing
    case.check("My Drive root is shown with the full root toolbar", ok, expected=f"mydrive, ['My Drive'], {ROOT_TOOLBAR}",
               actual=f"{page.url}, {drv.crumbs()}, {tools}, listing={listing}", locator=drv.file_manager)
    finish(case, result, ok, f"Drive loaded on My Drive with {drv.rows.count()} item(s).",
           f"Drive did not load as expected: url={page.url}, crumbs={drv.crumbs()}, toolbar={tools}.")


@pytest.mark.smoke
def test_workspacedrive_02_reachable_from_sidebar_more_menu(page, result):
    case = mk(page, "WorkspaceDrive_02", FEATURE, "Drive is reachable from the Workspace sidebar's '...' menu",
              "Drive is not one of the four visible sidebar links: it sits in the unlabeled '...' overflow menu. "
              "Opening that menu from the Dashboard and clicking 'Drive' must open the file manager.",
              "1. Open Workspace > Dashboard\n2. Click the '...' menu\n3. Click 'Drive'\n4. Verify Drive opened", "-")
    perform_login(case, page)
    dash = WorkspaceDashboardPage(page)
    case.action("Navigating to Workspace > Dashboard", kind="navigate")
    dash.goto()
    drv = WorkspaceDrivePage(page)
    case.click(drv.more_menu_toggle.first, "sidebar '...' overflow menu")
    listed = wait_for_content(drv.more_menu_drive_link, timeout=10000)
    case.check("'Drive' is listed in the overflow menu", listed, expected="visible", actual=listed,
               locator=drv.more_menu_drive_link)
    case.click(drv.more_menu_drive_link.first, "'Drive' menu link")
    opened = wait_for_content(drv.file_manager, timeout=30000)
    ok = listed and opened and "/companydata/drive" in page.url
    case.check("Drive opened from the menu", ok, expected="/companydata/drive...", actual=page.url,
               locator=drv.file_manager)
    finish(case, result, ok, "Drive opened from the sidebar's overflow menu.",
           f"Menu navigation failed: listed={listed}, opened={opened}, url={page.url}.")


@pytest.mark.regression
def test_workspacedrive_03_grid_columns_and_folders_first(page, result):
    case = mk(page, "WorkspaceDrive_03", FEATURE, "The listing shows Name / Tags / Date Modified, folders before files",
              "The grid must expose the NAME, TAGS and DATE MODIFIED columns, and list every folder before any file "
              "(read from each row's icon).",
              "1. Open Drive\n2. Read the column headers\n3. Read each row's type and verify folders come first", "-")
    drv = open_drive(case, page)
    headers = [h.strip().upper() for h in drv.column_headers.all_inner_texts() if h.strip()]
    kinds = page.evaluate("""() => [...document.querySelectorAll('.e-filemanager .e-gridcontent tr.e-row')]
        .map(r => r.querySelector('.e-fe-folder') ? 'folder' : 'file')""")
    first_file = kinds.index("file") if "file" in kinds else len(kinds)
    folders_first = "folder" not in kinds[first_file:]
    ok = all(h in headers for h in ("NAME", "TAGS", "DATE MODIFIED")) and folders_first
    case.check("Columns are present and folders precede files", ok, expected="NAME/TAGS/DATE MODIFIED, folders first",
               actual=f"{headers}, order={kinds}", locator=drv.file_manager)
    finish(case, result, ok, f"Columns {headers[:3]} shown; {kinds.count('folder')} folder(s) listed before "
                             f"{kinds.count('file')} file(s).",
           f"Listing wrong: headers={headers}, order={kinds}.")


@pytest.mark.regression
def test_workspacedrive_04_navigation_tree_matches_root_folders(page, result):
    case = mk(page, "WorkspaceDrive_04", FEATURE, "The left navigation tree lists exactly the root folders",
              "Data integrity: the folder tree on the left must show the same folders as the root listing.",
              "1. Open Drive\n2. Read the root folders from the grid\n3. Compare with the tree", "-")
    drv = open_drive(case, page)
    folders = page.evaluate("""() => [...document.querySelectorAll('.e-filemanager .e-gridcontent tr.e-row')]
        .filter(r => r.querySelector('.e-fe-folder')).map(r => r.querySelector('td.e-fe-grid-name').title)""")
    tree = [t.strip() for t in drv.tree_text().split("\n") if t.strip()]
    ok = tree[:1] == ["My Drive"] and sorted(tree[1:]) == sorted(folders)
    case.check("Tree = 'My Drive' + the root folders", ok, expected=sorted(folders), actual=tree, locator=drv.tree)
    finish(case, result, ok, f"Tree lists the same {len(folders)} root folder(s) as the grid.",
           f"Tree {tree} does not match root folders {folders}.")


@pytest.mark.regression
def test_workspacedrive_05_view_switches_between_large_icons_and_details(page, result):
    case = mk(page, "WorkspaceDrive_05", FEATURE, "View switches between Large icons and Details",
              "The View menu must offer 'Large icons' and 'Details'. Large icons must show one tile per item; "
              "Details must bring the grid back with the same items.",
              "1. Open Drive and count the items\n2. View > Large icons - verify the tiles\n"
              "3. View > Details - verify the grid is back", "-")
    drv = open_drive(case, page)
    names = drv.names()
    if not names:
        actual = "My Drive is empty on this account - there is nothing to show in either view."
        result(case, actual, True)
        pytest.skip(actual)
    case.click(drv.tool("View"), "'View' toolbar button")
    options = [o.strip() for o in drv.view_menu_items.all_inner_texts() if o.strip()]
    case.click(drv.view_menu_items.filter(has_text="Large icons").first, "'Large icons' option")
    wait_for_content(drv.large_icon_items, timeout=10000)
    tiles = drv.large_icon_items.count()
    case.check("Large icons shows one tile per item", tiles == len(names), expected=len(names), actual=tiles)
    case.click(drv.tool("View"), "'View' toolbar button")
    case.click(drv.view_menu_items.filter(has_text="Details").first, "'Details' option")
    wait_for_content(drv.rows, timeout=10000)
    back = drv.names()
    ok = options == ["Large icons", "Details"] and tiles == len(names) and back == names
    case.check("Details view is restored with the same items", back == names, expected=len(names), actual=len(back))
    finish(case, result, ok, f"Both views showed the same {len(names)} item(s).",
           f"View switch wrong: options={options}, tiles={tiles}, items {len(names)} -> {len(back)}.")


@pytest.mark.regression
def test_workspacedrive_06_select_all_and_clear_selection(page, result):
    case = mk(page, "WorkspaceDrive_06", FEATURE, "Select all selects every item; Clear selection deselects",
              "'Select all' must mark every listed item as selected and switch the toolbar to the selection actions; "
              "'Clear selection' must deselect everything and bring 'New folder' back. (No action is taken on the "
              "selected items.)",
              "1. Open Drive\n2. Click Select all - verify\n3. Click Clear selection - verify", "-")
    drv = open_drive(case, page)
    total = drv.rows.count()
    if total == 0:
        actual = "My Drive is empty on this account - nothing to select."
        result(case, actual, True)
        pytest.skip(actual)
    case.click(drv.tool("Select all"), "'Select all' toolbar button")
    wait_for_content(drv.tool("Clear selection"), timeout=10000)
    selected = drv.selected_count()
    tools = drv.toolbar_titles()
    case.check("Every item is selected and selection actions are offered",
               selected == total and "Delete" in tools and "New folder" not in tools,
               expected=f"{total} selected", actual=f"{selected} selected, toolbar {tools}")
    case.click(drv.tool("Clear selection"), "'Clear selection' toolbar button")
    wait_for_content(drv.tool("New folder"), timeout=10000)
    after = drv.selected_count()
    ok = selected == total and "Delete" in tools and after == 0 and drv.rows.count() == total
    case.check("Nothing is selected and nothing was changed", after == 0 and drv.rows.count() == total,
               expected=f"0 selected, {total} items", actual=f"{after} selected, {drv.rows.count()} items")
    finish(case, result, ok, f"Select all selected {selected}/{total}; Clear selection deselected them.",
           f"Selection wrong: {selected}/{total} selected, toolbar={tools}, after clear={after}.")


@pytest.mark.regression
def test_workspacedrive_07_no_match_search_shows_no_results(page, result):
    case = mk(page, "WorkspaceDrive_07", FEATURE, "A Drive search with no matches lists nothing",
              "Searching (Search files > term > Search) for a term no file, folder or tag contains must leave an "
              "empty listing and offer 'Clear search filter'.",
              "1. Open Drive\n2. Search for a term that matches nothing\n3. Verify zero rows and the clear button",
              "Search term: zzzqqq_no_such_file")
    drv = open_drive(case, page)
    names = drive_search(case, drv, "zzzqqq_no_such_file")
    clear = drv.tool("Clear search filter").is_visible()
    ok = names == [] and clear
    case.check("No rows are listed and the search can be cleared", ok, expected="0 rows, Clear search filter",
               actual=f"{len(names)} rows, clear button={clear}", locator=drv.file_manager)
    finish(case, result, ok, "A no-match search listed nothing.", f"No-match search listed {names} (clear button={clear}).")


@pytest.mark.regression
def test_workspacedrive_08_search_finds_items_and_clear_restores_listing(page, result):
    case = mk(page, "WorkspaceDrive_08", FEATURE, "Drive search returns matching items; clearing restores the listing",
              "Searching for part of a live item's name must return that item, every result must contain the term "
              "(in its name, path or tags - the search covers all three), and 'Clear search filter' must bring the "
              "original listing back.",
              "1. Open Drive and read an item name\n2. Search for its first 5 characters\n3. Verify the results\n"
              "4. Click 'Clear search filter' and verify the original listing",
              "Search term: first 5 characters of a live item name, read at runtime")
    drv = open_drive(case, page)
    before = drv.names()
    names = [n for n in before if len(n) >= 5 and not n.startswith("WorkspaceQA_")]
    if not names:
        actual = "My Drive has no item with a 5+ character name on this account."
        result(case, actual, True)
        pytest.skip(actual)
    target = names[-1]
    term = target[:5]
    found = drive_search(case, drv, term)
    texts = drv.result_texts()
    matching = all(term.lower() in t.lower() for t in texts)
    case.check("Results include the item and every result contains the term", target in found and matching,
               expected=f"includes '{target}', all contain '{term}'", actual=str(texts), locator=drv.file_manager)
    case.click(drv.tool("Clear search filter"), "'Clear search filter' toolbar button")
    waited = 0
    while waited < 20000 and drv.names() != before:
        page.wait_for_timeout(500)
        waited += 500
    restored = drv.names()
    ok = target in found and matching and restored == before
    case.check("Clearing the search restores the original listing", restored == before, expected=f"{len(before)} items",
               actual=f"{len(restored)} items, identical={restored == before}")
    finish(case, result, ok, f"Searching '{term}' returned {len(found)} matching item(s); clearing restored the listing.",
           f"Search '{term}': results={texts}; after clear {restored} (was {before}).")


@pytest.mark.regression
def test_workspacedrive_09_tp_documents_tab_is_read_only(page, result):
    case = mk(page, "WorkspaceDrive_09", FEATURE, "The TP Documents tab is a read-only view",
              "Switching to 'TP Documents' must change the route to /drive/tp-documents, mark that tab selected and "
              "offer only Search and View - no New folder, Upload, Delete or Rename.",
              "1. Open Drive\n2. Click 'TP Documents'\n3. Verify the route, the selected tab and the toolbar", "-")
    drv = open_drive(case, page)
    case.click(drv.tab_tp_documents, "'TP Documents' tab")
    page.wait_for_url("**/drive/tp-documents", timeout=20000)
    drv.wait_listing()
    waited = 0
    while waited < 20000 and ("New folder" in drv.toolbar_titles() or "Search files" not in drv.toolbar_titles()):
        page.wait_for_timeout(250)
        waited += 250
    tools = drv.toolbar_titles()
    selected = "selected" in (drv.tab_tp_documents.get_attribute("class") or "")
    writable = [t for t in ("New folder", "Upload", "Delete", "Rename", "Cut") if t in tools]
    # An account with no TP documents (Live, 2026-11-30) renders no breadcrumb at all; only check it when there is content.
    items = drv.rows.count()
    crumbs = drv.crumbs()
    crumb_ok = crumbs[:1] == ["TP Documents"] if items else True
    ok = "/drive/tp-documents" in page.url and selected and not writable and "Search files" in tools and crumb_ok
    case.check("TP Documents is selected and offers no write actions", ok, expected="Search + View only",
               actual=f"url={page.url}, selected={selected}, toolbar={tools}, items={items}, breadcrumb={crumbs}",
               locator=drv.file_manager)
    finish(case, result, ok, "TP Documents opened as a read-only view.",
           f"TP Documents check failed: url={page.url}, selected={selected}, write actions offered={writable}, "
           f"items={items}, breadcrumb={crumbs}.")


@pytest.mark.regression
def test_workspacedrive_10_tab_round_trip_returns_to_my_drive(page, result):
    case = mk(page, "WorkspaceDrive_10", FEATURE, "My Drive -> TP Documents -> My Drive restores the listing",
              "Going to TP Documents and back to My Drive must restore the My Drive route, toolbar and the same items.",
              "1. Record the My Drive items\n2. Click 'TP Documents', then 'My Drive'\n3. Verify the same items", "-")
    drv = open_drive(case, page)
    before = drv.names()
    case.click(drv.tab_tp_documents, "'TP Documents' tab")
    page.wait_for_url("**/drive/tp-documents", timeout=20000)
    case.click(drv.tab_my_drive, "'My Drive' tab")
    page.wait_for_url("**/drive/mydrive", timeout=20000)
    wait_for_content(drv.tool("New folder"), timeout=20000)
    drv.wait_listing()
    waited = 0
    while waited < 10000 and drv.names() != before:
        page.wait_for_timeout(250)
        waited += 250
    after = drv.names()
    ok = after == before and "New folder" in drv.toolbar_titles()
    case.check("My Drive shows the same items and its full toolbar again", ok, expected=f"{len(before)} items",
               actual=f"{len(after)} items, identical={after == before}", locator=drv.file_manager)
    finish(case, result, ok, "The tab round trip restored My Drive.",
           f"After the round trip My Drive showed {after} (was {before}).")
