"""Workspace > Drive (`/companydata/drive/` -> `/companydata/drive/mydrive`).

Confirmed live via scratchpad discovery (HTML dumps plus real create /
rename / upload / tag / delete of throwaway folders on RC, not part of the
suite). There is no feature called "Drive AI"; the real feature is "Drive",
reached from the Workspace sidebar's unlabeled "..." overflow menu (which
also holds P2 Simulator and TRM - both out of scope) or by direct link.

It is a Syncfusion File Manager (`.e-filemanager`) with two tabs:
  - **My Drive** (`/drive/mydrive`) - the user's own folders and files.
  - **TP Documents** (`/drive/tp-documents`) - a READ-ONLY view of the
    documents produced by TP Documenter (toolbar is only Search + View; no
    New folder / Upload / Delete), so automation only reads it.

**Toolbar** - items are `<div class="e-toolbar-item" title="...">`. With
nothing selected: New folder, Upload, Select all, Refresh, Search files,
View, Details. With an item selected it is REPLACED by: Download, Cut,
Copy, Delete, Rename, (Manage Tags - files only), Select all, Clear
selection, Search files, View, Details.
**Real gotcha**: a newly created folder is auto-selected, so "New folder"
and "Upload" disappear until "Clear selection" is clicked.

**Grid** - rows are `tr.e-row`; the name cell is
`td.e-fe-grid-name[title="<exact name>"]` and carries `aria-selected`.
Columns: NAME, TAGS, DATE MODIFIED. Folders sort before files. Double-click
opens a folder (breadcrumb `.e-address-list-item`); double-clicking a file
opens it in a NEW browser tab. An empty folder shows "This folder is
empty".
**Real gotcha**: Drive remembers the last opened folder across reloads and
visits - `goto()` therefore always returns to the root via the breadcrumb.

**Operations (all confirmed live; every one POSTs `api/Drive`)**
  - New folder: dialog "Folder" (`#newname`, button Create). Empty -> "The file or folder name cannot be empty.";
    `\\ / : * ? " < > |` -> "...contains invalid characters..."; an existing
    name -> 'A file or folder with the name "<n>" already exists.'
  - Rename: dialog "Rename" (`#rename`, Save), same validation. It is
    pre-filled with the current name shortly AFTER opening - wait for the
    pre-fill before typing (`wait_name_prefilled()`).
  - Delete: "Delete Folder" / "Delete File" - "Are you sure you want to
    delete this folder|file?" Yes / No. Deleting a folder deletes its content.
  - Upload: hidden `input[name="uploadFiles"]` (.pdf .doc .docx .xls .xlsx
    .png .jpg .jpeg .zip .rar). On RC/Live a same-named file raises "File
    Already Exists" with Keep both / Replace / Skip; on Staging the upload
    simply completes and still leaves one file (no prompt).
  - Download, Details (Type / Size / Location / Modified, OK).
  - Manage Tags (files only): an rsuite modal (`drive-tag-*` classes) -
    Add is disabled while the input is empty, tags are lower-cased, max 10
    tags of 50 chars, Save is disabled until something changed; saved tags
    show in the TAGS column.
  - Cut / Copy / Paste, View (Large icons / Details), Select all.
  - Search: the "Search files" toolbar button opens a modal ("Search files,
    folders, or tags..."); results take a few seconds, replace the listing,
    include items inside sub-folders (with their path) and items matched by
    TAG, and add a "Clear search filter" toolbar button.

**Application defect**: whenever a duplicate name is refused (folder or
upload) the correct inline message is shown AND an unrelated "System error
- We couldn't complete this action..." rsuite modal pops up on top.

Automation only creates folders/files it named `WorkspaceQA_<tag>_<ts>`,
uploads only a 1-pixel PNG it generates itself, and deletes them again."""
import re

from playwright.sync_api import Page

from config.settings import APP_ORIGIN
from pages.workspace.workspace_common import workspace_goto
from utils.wait import wait_for_content

WORKSPACE_DRIVE_URL = APP_ORIGIN + "/companydata/drive/"


class WorkspaceDrivePage:
    def __init__(self, page: Page):
        self.page = page
        self.file_manager = page.locator(".e-filemanager")
        self.tab_my_drive = page.get_by_role("button", name="My Drive", exact=True)
        self.tab_tp_documents = page.get_by_role("button", name="TP Documents", exact=True)

        # sidebar "..." overflow menu (unlabeled toggle - confirmed via HTML dump)
        self.more_menu_toggle = page.locator("nav.rs-navbar a.rs-navbar-item[role='button']")
        self.more_menu_drive_link = page.locator('a[href="/companydata/drive/"]')

        self.rows = page.locator(".e-filemanager .e-gridcontent tr.e-row")
        self.column_headers = page.locator(".e-filemanager .e-gridheader .e-headertext")
        self.breadcrumbs = page.locator(".e-address-list-item")
        self.tree = page.locator(".e-filemanager .e-treeview")
        self.empty_state = page.locator(".e-filemanager .e-empty")
        # "Search files" opens its own small modal (input + Cancel / Search);
        # the results replace the listing and span sub-folders and tags.
        self.search_modal = page.locator(".rs-modal-wrapper").filter(has=page.locator(".drive-search-bar-wrap"))
        self.search_input = page.locator("input.drive-search-input")
        self.search_button = self.search_modal.get_by_role("button", name="Search", exact=True)
        self.search_cancel = self.search_modal.get_by_role("button", name="Cancel", exact=True)
        self.upload_input = page.locator("input[type='file'][name='uploadFiles']")
        self.large_icon_items = page.locator(".e-filemanager .e-large-icons .e-list-item")
        self.view_menu_items = page.locator(".e-dropdown-popup li")

        # Syncfusion dialogs (New folder / Rename / Delete / Details / duplicates)
        self.dialogs = page.locator(".e-dialog:visible")
        self.name_input = page.locator(".e-dialog:visible input.e-input").first
        self.dialog_primary_button = page.locator(".e-dialog:visible .e-footer-content button.e-primary").first
        self.dialog_error = page.locator(".e-dialog:visible .e-fe-error")
        self.confirm_dialog = self.dialogs.filter(has_text=re.compile(r"Are you sure you want to delete"))
        self.details_dialog = self.dialogs.filter(has_text="Location")
        self.any_dialog = page.locator(".e-dialog:visible, .rs-modal-wrapper")
        self.file_exists_dialog = self.any_dialog.filter(has_text="File Already Exists")
        # visible title only: a filter(has_text=...) also matches hidden text
        self.file_exists_title = page.get_by_text("File Already Exists", exact=True)
        # NOT a Syncfusion dialog: an rsuite modal (`drive-system-error-modal`).
        self.system_error_dialog = page.locator(".rs-modal-wrapper").filter(
            has=page.locator(".drive-system-error-modal"))
        self.system_error_ok = self.system_error_dialog.get_by_role("button", name="OK", exact=True)

        # Manage Tags (an rsuite modal, not a Syncfusion dialog)
        self.tags_modal = page.locator(".rs-modal-wrapper").filter(has=page.locator(".drive-tag-dialog-body"))
        self.tags_input = self.tags_modal.locator("input.drive-tag-input")
        self.tags_add_button = self.tags_modal.locator("button.drive-tag-add-btn")
        self.tags_counter = self.tags_modal.locator(".drive-tag-counter")
        self.tags_chip_list = self.tags_modal.locator(".drive-tag-chip-list")
        self.tags_save_button = self.tags_modal.get_by_role("button", name="Save", exact=True)
        self.tags_cancel_button = self.tags_modal.get_by_role("button", name="Cancel", exact=True)

    # ---- navigation -----------------------------------------------------
    def goto(self):
        """Opens Drive and always lands on the My Drive ROOT (Drive reopens
        in the last visited folder), waiting for the breadcrumb and the grid
        or empty state. The navigation is attempted twice: on a slow day RC
        exceeded the 30s navigation timeout on this route, and this method
        is also what every test's cleanup relies on."""
        try:
            workspace_goto(self.page, WORKSPACE_DRIVE_URL)
        except Exception:
            workspace_goto(self.page, WORKSPACE_DRIVE_URL)
        wait_for_content(self.tree, timeout=45000)
        wait_for_content(self.breadcrumbs, timeout=30000)
        self.wait_listing()
        self.go_root()

    def wait_listing(self, timeout: int = 45000) -> bool:
        return wait_for_content(self.page.locator(
            ".e-filemanager .e-gridcontent tr.e-row, .e-filemanager .e-empty"), timeout=timeout)

    def go_root(self):
        if self.breadcrumbs.count() > 1:
            self.breadcrumbs.first.click()
            try:
                self.breadcrumbs.nth(1).wait_for(state="hidden", timeout=10000)
            except Exception:
                pass
            self.wait_listing()

    def crumbs(self) -> list:
        return [c.strip() for c in self.breadcrumbs.all_inner_texts()]

    # ---- toolbar / grid ---------------------------------------------------
    def tool(self, title: str):
        return self.page.locator(f".e-toolbar-item[title='{title}']").first

    def toolbar_titles(self) -> list:
        return self.page.evaluate("""() => [...document.querySelectorAll('.e-toolbar-item')]
            .filter(e => e.offsetParent).map(e => e.title).filter(Boolean)""")

    def row(self, name: str):
        """Row whose name cell is EXACTLY `name`."""
        return self.rows.filter(has=self.page.locator(f'td.e-fe-grid-name[title="{name}"]'))

    def rows_containing(self, text: str):
        return self.rows.filter(has_text=text)

    def name_cell(self, name: str):
        return self.row(name).first.locator("td.e-fe-grid-name")

    def names(self) -> list:
        return [n for n in self.page.evaluate("""() => [...document.querySelectorAll(
            '.e-filemanager .e-gridcontent tr.e-row td.e-fe-grid-name')].map(td => td.getAttribute('title') || '')""")]

    def is_selected(self, name: str) -> bool:
        return self.name_cell(name).get_attribute("aria-selected") == "true"

    def selected_count(self) -> int:
        return self.page.locator(".e-filemanager .e-gridcontent td.e-fe-grid-name[aria-selected='true']").count()

    def row_tags(self, name: str) -> str:
        return self.row(name).first.locator(".fm-tags-holder").inner_text().strip()

    def wait_row(self, name: str, timeout: int = 60000) -> bool:
        return wait_for_content(self.row(name), timeout=timeout)

    def wait_row_gone(self, name: str, timeout: int = 60000) -> bool:
        try:
            self.row(name).first.wait_for(state="hidden", timeout=timeout)
        except Exception:
            pass
        return self.row(name).count() == 0

    def wait_no_dialog(self, timeout: int = 45000) -> bool:
        try:
            self.dialogs.first.wait_for(state="hidden", timeout=timeout)
        except Exception:
            pass
        return self.dialogs.count() == 0

    def wait_name_prefilled(self, expected: str, timeout: int = 15000) -> bool:
        """The Rename dialog fills in the current name a moment AFTER it
        opens (confirmed by a real run: typing straight away was overwritten
        and Save renamed the item to its own name). Wait for the pre-fill."""
        waited = 0
        while waited < timeout:
            if self.name_input.count() and self.name_input.input_value() == expected:
                return True
            self.page.wait_for_timeout(250)
            waited += 250
        return False

    def dialog_button(self, name: str):
        return self.dialogs.last.locator("button").filter(has_text=re.compile(rf"^{re.escape(name)}$")).first

    def dialog_texts(self) -> list:
        both = self.page.locator(".e-dialog:visible, .rs-modal-wrapper")
        return [d.inner_text().replace("\n", " | ") for d in both.all()]

    def result_texts(self) -> list:
        """Full text of each listed row (search results add a path column
        and can match on tags, so the name alone is not enough)."""
        return [r.inner_text().replace("\n", " ").replace("\t", " ") for r in self.rows.all()]

    def tree_text(self) -> str:
        return self.tree.first.inner_text()

    # ---- cleanup (teardown only) ------------------------------------------
    def close_all_dialogs(self):
        """Dismisses anything left open - Syncfusion dialogs and rsuite
        modals alike - without confirming a destructive action (prefers
        Skip / Cancel / No / OK, then the close icon, then Escape)."""
        for _ in range(10):
            if self.any_dialog.count() == 0:
                return
            d = self.any_dialog.last
            for label in ("Skip", "Cancel", "No", "OK"):
                b = d.locator("button").filter(has_text=re.compile(rf"^{label}$"))
                if b.count() and b.first.is_visible():
                    b.first.click()
                    break
            else:
                x = d.locator("button[aria-label='Close'], button.rs-modal-header-close")
                if x.count() and x.first.is_visible():
                    x.first.click()
                else:
                    self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(600)

    def delete_all_matching(self, prefix: str) -> int:
        """Deletes every ROOT item whose name contains `prefix` (always a
        `WorkspaceQA_` folder this run created; deleting a folder deletes
        what the test uploaded into it). Never raises, and a failed attempt
        (e.g. a slow page load) is retried instead of abandoning the rest."""
        deleted = 0
        for _ in range(10):
            try:
                self.close_all_dialogs()
                self.goto()
                target = self.rows_containing(prefix)
                if target.count() == 0:
                    break
                if self.tool("Clear selection").is_visible():
                    self.tool("Clear selection").click()
                target.first.locator("td.e-fe-grid-name").click()
                self.tool("Delete").click()
                self.confirm_dialog.locator("button").filter(has_text=re.compile("^Yes$")).click()
                self.wait_no_dialog(30000)
                self.page.wait_for_timeout(1500)
                deleted += 1
            except Exception:
                self.page.wait_for_timeout(1000)
        return deleted
