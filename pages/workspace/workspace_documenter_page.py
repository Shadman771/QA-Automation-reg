"""Workspace > TP Documenter (`/companydata/Documenter/` -> `.../localfile/`).

Confirmed live via scratchpad discovery (HTML dumps plus real create /
edit / remove of throwaway projects on RC, not part of the suite).

Four sections, each a real `<a href>` under `/companydata/Documenter/`:
  - **Local File** (`localfile/`) - the working section, see below.
  - **Master File** (`masterfile/`) and **CbC Report** (`cbcreporting/`) -
    "Coming soon" placeholder pages with no controls.
  - **Economic Research** (`economic-analysis/`) - benchmarking projects.

**Local File projects** - "A project makes one local file for each company
or country you pick, for each financial year you add."
  - Listing: a "PICK UP WHERE YOU LEFT OFF" card for the most recently
    worked-on project, status chips "All (N)", "Still being worked on (N)",
    "Completed (N)" (All = the other two = row count; no pagination at 93
    rows), a keystroke search, and a table: Project (+ "N local files"),
    Where it stands (+ "Step X of 3"), Files ready ("x of N ready"), Last
    worked on (default sort, newest first), and a Continue / Open files /
    View files button. Each row's kebab (first cell) offers Edit and Remove.
  - **Two builds are live** (confirmed 2026-11-20): RC and Live show the
    pick-up card; Staging has no card and labels the newest row's button
    "Pick up here", uses a different Project Name placeholder, shows
    "Saved" in the wizard header from the start, and lists drafts with no
    entities as "Companies not chosen yet" / "Not created yet". Staging
    also holds a project that is "Completed" with only 1 of 8 files ready,
    so "Completed" does not imply every file is ready. On Staging the
    newest project stays pinned to the top under every sort, the
    Transactions options are cards with "Add" / "Import" / "Send" buttons,
    and a project name that already exists is REFUSED ("Another project
    already uses this name. Choose a different one.", "Choose entities"
    disabled) - whereas RC and Live allow duplicate names.
  - "Start a new project" opens the wizard at `editor/Local_File` with
    three steps: Setup -> Transactions -> Local Files (later steps are
    disabled until reached). Setup has Project Name* and Group Name* (both
    pre-filled), then "Choose entities" (a modal with Select All / Select
    None / search / a counter; Update is disabled with nothing selected),
    then one details row per chosen entity (jurisdiction, currency,
    financial year, industry code, filing deadline, attachments).
  - **The project is auto-saved the moment an entity is chosen** ("Last
    saved just now"; the URL gains the project id). Nothing is saved before
    that - opening the wizard, typing a name or cancelling the modal
    creates nothing. Renaming in the wizard auto-saves too.
  - "Continue to Transactions" shows three ways to add controlled
    transactions (one at a time - a 5-field form whose "Add Transaction" is
    disabled until complete; import a spreadsheet; ask colleagues by form).
  - Edit re-opens the wizard on the project; Remove asks 'Remove Project? -
    "<name>" will be removed right away and can't be undone.' (Cancel /
    Yes, Remove) and deletes it.
  - Duplicate project names: allowed on RC/Live (the account has many
    identical "Local File for Handy Home AG" projects), refused on Staging.
  - **Application defects**: (1) an empty Project Name disables "Choose
    entities", but a whitespace-only name does not; (2) an apostrophe in a
    Project Name is silently dropped when saved ("O'Brien" -> "OBrien"),
    while other special characters, accents and CJK text are kept.

Deliberately NOT automated (inspected only): step 3 "Local Files" (document
generation, "Upload & create", "Mark complete"), "Import a spreadsheet",
"Ask colleagues to fill it in" (sends forms to people) and "Attach Files" -
they generate documents, upload files or contact other people. Pre-existing
projects are never opened, edited or removed (opening one changes its "last
worked on" time and the pick-up card).

**Economic Research** - one card per project with four steps
(Configuration, Comparable Search, Profitability, Report), a pencil button
(edit configuration) and a delete icon ("Confirm Removal - Are you sure you
want to remove this project? This action cannot be undone." No / Yes,
Remove). "Economic Research Project" opens the Configuration form (Project
Name*, Number of Employees*, SIC Code*, NACE Code*, Industry*,
Jurisdiction*, Years to Consider*; Save / Next Page). Saving an empty form
shows one message per field; a valid Save shows "Configuration created
successfully" and the project appears as a card. Automation stops at the
Configuration step - Comparable Search / Profitability / Report run the
benchmarking analysis and are not exercised.

Automation only creates projects it named `WorkspaceQA_<tag>_<timestamp>`."""
import re

from playwright.sync_api import Page

from config.settings import APP_ORIGIN
from pages.workspace.workspace_common import workspace_goto
from utils.wait import wait_for_content

DOCUMENTER_BASE = APP_ORIGIN + "/companydata/Documenter/"
STATUS_CHIP_RE = r"^(All|Still being worked on|Completed) \(\d+\)$"


class WorkspaceDocumenterPage:
    def __init__(self, page: Page):
        self.page = page
        # ---- section links ----
        # Inside TP Documenter the SIDEBAR link's href also becomes
        # .../Documenter/localfile/ (confirmed by a real run: the unfiltered
        # locator returned the "TP Documenter" sidebar link), so the section
        # link is pinned by its own label.
        self.link_local_file = page.locator('a[href="/companydata/Documenter/localfile/"]').filter(
            has_text=re.compile(r"^\s*Local File\s*$"))
        self.link_master_file = page.locator('a[href="/companydata/Documenter/masterfile/"]')
        self.link_cbc_report = page.locator('a[href="/companydata/Documenter/cbcreporting/"]')
        self.link_economic_research = page.locator('a[href="/companydata/Documenter/economic-analysis/"]')
        self.sidebar_link = page.locator("a.custom-nav-items").filter(has_text=re.compile(r"^\s*TP Documenter\s*$"))
        self.coming_soon = page.get_by_text("Coming soon", exact=True)

        # ---- Local File listing ----
        self.heading_local_file = page.get_by_text("Local File Projects", exact=True)
        self.start_project_button = page.get_by_role("button", name="Start a new project", exact=True)
        # The label is upper-cased by CSS; its DOM text is not, so match
        # case-insensitively (an exact upper-case match never resolves).
        self.pickup_label = page.get_by_text(re.compile(r"^\s*pick up where you left off\s*$", re.I))
        self.pickup_card = self.pickup_label.locator("xpath=..")
        self.status_chips = page.locator("button").filter(has_text=re.compile(STATUS_CHIP_RE))
        self.search_input = page.locator('input[placeholder="Search"]').first
        self.table_rows = page.locator("table tbody tr")
        self.menu_edit = page.get_by_text("Edit", exact=True)
        self.menu_remove = page.get_by_text("Remove", exact=True)

        # ---- wizard ----
        # Two live builds (confirmed 2026-11-20): RC/Live use the placeholder
        # "e.g. Local files 2024", Staging uses "Enter Project Name".
        self.project_name_input = page.locator(
            "input[placeholder='e.g. Local files 2024'], input[placeholder='Enter Project Name']")
        self.group_name_input = page.locator("input[placeholder='Enter Group Name']")
        self.choose_entities_button = page.get_by_role("button", name=re.compile(r"^(Choose entities|Add or remove entities)"))
        # "Last saved just now" on RC/Live, plain "Saved" on Staging - where
        # it is shown even before anything exists, so it is NOT proof of a
        # save on its own (see wait_saved()).
        self.saved_indicator = page.get_by_text(re.compile(r"^(Last saved|Saved$)"))
        self.entities_summary = page.get_by_text(re.compile(r"\d+ entit(y|ies) selected"))
        self.details_table_rows = page.locator("table tbody tr")
        self.continue_to_transactions = page.get_by_role("button", name="Continue to Transactions", exact=True)
        self.back_to_projects = page.get_by_role("button", name="Back to projects", exact=True)
        self.step_setup = page.get_by_role("button", name=re.compile(r"Setup\s*Who the files are for"))
        self.step_transactions = page.get_by_role("button", name=re.compile(r"Transactions\s*Deals between your companies"))
        self.step_local_files = page.get_by_role("button", name=re.compile(r"Local Files\s*Write, review and sign off"))
        self.details_rows = page.locator("table tbody tr")

        self.modal = page.locator(".rs-modal-wrapper")
        self.entities_modal_title = self.modal.get_by_text("Select Entities", exact=True)
        self.entities_checkboxes = self.modal.locator("input[type='checkbox']")
        self.entities_select_all = self.modal.get_by_role("button", name="Select All", exact=True)
        self.entities_select_none = self.modal.get_by_role("button", name="Select None", exact=True)
        self.entities_search = self.modal.locator("input[placeholder='Search']")
        self.entities_update = self.modal.get_by_role("button", name="Update", exact=True)
        self.entities_cancel = self.modal.get_by_role("button", name="Cancel", exact=True)

        # ---- transactions step ----
        # RC/Live: each option is one big button named by its title.
        # Staging: each option is a card (title text) with its own small
        # "Add" / "Import" / "Send" button. The titles exist on both, so
        # they are used for presence; `tx_add_one` is the click target.
        self.tx_add_one_title = page.get_by_text("Add them one at a time", exact=True)
        self.tx_import_title = page.get_by_text("Import a spreadsheet", exact=True)
        self.tx_ask_colleagues_title = page.get_by_text("Ask colleagues to fill it in", exact=True)
        self.tx_add_one = page.get_by_role("button", name=re.compile(r"^Add them one at a time|^Add$"))
        self.duplicate_name_error = page.get_by_text("Another project already uses this name. Choose a different one.",
                                                     exact=True)
        self.tx_form_title = page.get_by_text("Add a transaction", exact=True)
        self.tx_add_button = page.get_by_role("button", name="Add Transaction", exact=True)
        self.tx_cancel_button = page.get_by_role("button", name="Cancel", exact=True)

        # ---- remove dialog ----
        self.remove_dialog_text = self.modal.get_by_text(re.compile(r"will be removed right away"))
        self.remove_confirm = self.modal.get_by_role("button", name="Yes, Remove", exact=True)
        self.remove_cancel = self.modal.get_by_role("button", name="Cancel", exact=True)

        # ---- Economic Research ----
        self.er_heading = page.get_by_text("Economic Research Projects", exact=True)
        self.er_new_button = page.get_by_role("button", name="Economic Research Project", exact=True)
        self.er_cards = page.locator("div.bg-reg-white.rounded-md.shadow-sm").filter(
            has=page.locator("button.reg-delete-icon-button"))
        self.er_name_input = page.locator("input[placeholder='Enter project name']")
        self.er_employees_input = page.locator("input[placeholder='Enter number of employees']")
        self.er_nace_input = page.locator("input[placeholder='Enter NACE code']")
        self.er_industry_input = page.locator("input[placeholder='Enter industry']")
        self.er_years_input = page.locator("input[placeholder='Enter years']")
        self.er_comboboxes = page.locator("[role='combobox']")
        self.options = page.locator("[role='option']")
        self.er_save_button = page.get_by_role("button", name="Save", exact=True)
        self.er_created_message = page.get_by_text("Configuration created successfully", exact=True)
        self.er_remove_dialog_text = self.modal.get_by_text(re.compile(r"Are you sure you want to remove this project"))
        self.er_remove_confirm = self.modal.get_by_role("button", name="Yes, Remove", exact=True)
        self.er_remove_no = self.modal.get_by_role("button", name="No", exact=True)

    ER_REQUIRED_MESSAGES = [
        "Configuration name is required", "Number of employees must be greater than 0", "SIC code is required",
        "NACE code is required", "Industry is required", "Jurisdiction is required", "Years to consider is required",
    ]

    # ---- navigation -----------------------------------------------------
    def goto(self):
        """Opens the Local File listing and waits for its real content."""
        workspace_goto(self.page, DOCUMENTER_BASE + "localfile/")
        wait_for_content(self.start_project_button, timeout=30000)
        wait_for_content(self.status_chips, timeout=30000)

    def goto_section(self, slug: str):
        """`slug`: "masterfile", "cbcreporting" or "economic-analysis"."""
        workspace_goto(self.page, DOCUMENTER_BASE + slug + "/")
        wait_for_content(self.link_local_file, timeout=30000)

    def goto_economic_research(self):
        self.goto_section("economic-analysis")
        wait_for_content(self.er_new_button, timeout=30000)
        # the cards load after the button (confirmed live)
        wait_for_content(self.er_cards, timeout=15000)

    # ---- Local File listing ---------------------------------------------
    def row(self, name: str):
        return self.table_rows.filter(has_text=name)

    def row_kebab(self, name: str):
        return self.row(name).first.locator("td").first.locator(".reg-icon-button")

    def row_action_button(self, name: str):
        """The Continue / Open files / View files button in the last cell."""
        return self.row(name).first.locator("td").last.locator("button")

    def row_info(self, name: str) -> dict:
        """Parsed cells of the first row containing `name`."""
        cells = [c.strip() for c in self.row(name).first.locator("td").all_inner_texts()]
        if len(cells) < 6:
            return {}
        project = cells[1].split("\n")
        stands = [s for s in cells[2].split("\n") if s.strip()]
        return {"name": project[0].strip(), "files": project[-1].strip(), "status": stands[0].strip() if stands else "",
                "step": stands[-1].strip() if stands else "", "ready": cells[3].strip(),
                "action": cells[5].strip()}

    def all_rows_info(self) -> list:
        return self.page.evaluate("""() => [...document.querySelectorAll('table tbody tr')].map(tr => {
            const c = [...tr.children].map(td => td.innerText.trim());
            const p = (c[1] || '').split('\\n');
            const s = (c[2] || '').split('\\n').filter(x => x.trim());
            return {name: p[0], files: p[p.length - 1], status: s[0] || '', ready: c[3] || '',
                    date: ((c[4] || '').split('\\n').pop() || '').trim(), action: c[5] || ''};
        })""")

    def chip_counts(self) -> dict:
        out = {}
        for t in self.status_chips.all_inner_texts():
            m = re.match(r"^(.*?) \((\d+)\)$", t.strip())
            if m:
                out[m.group(1)] = int(m.group(2))
        return out

    def chip(self, label: str):
        return self.page.locator("button").filter(has_text=re.compile(rf"^{re.escape(label)} \(\d+\)$"))

    def sortable_header(self, column_name: str):
        return self.page.locator("th").filter(has_text=re.compile(r"^%s$" % re.escape(column_name)))

    def column_sort_state(self, column_name: str) -> str:
        return self.sortable_header(column_name).first.get_attribute("aria-sort") or ""

    def type_search(self, term: str):
        self.search_input.press_sequentially(term, delay=30)

    def wait_row(self, name: str, timeout: int = 25000) -> bool:
        return wait_for_content(self.row(name), timeout=timeout)

    def project_id_from_url(self) -> str:
        m = re.search(r"/editor/Local_File/([0-9a-f-]{36})", self.page.url)
        return m.group(1) if m else ""

    def wait_saved(self, timeout: int = 40000) -> bool:
        """A project exists once its id is in the URL
        (`editor/Local_File/<uuid>/...`). The on-screen indicator differs
        per build and Staging shows "Saved" before anything exists, so the
        URL is the only signal trusted here."""
        waited = 0
        while waited < timeout and not self.project_id_from_url():
            self.page.wait_for_timeout(250)
            waited += 250
        return bool(self.project_id_from_url())

    def wait_details_rows(self, expected: int, timeout: int = 30000) -> int:
        """The "Details for each file" rows render after the save (slowly on
        Live); waits until `expected` rows are shown."""
        waited = 0
        while waited < timeout and self.details_table_rows.count() != expected:
            self.page.wait_for_timeout(250)
            waited += 250
        return self.details_table_rows.count()

    def pickup_project(self) -> dict:
        """How the UI points at the most recently worked-on project. RC/Live
        show a "PICK UP WHERE YOU LEFT OFF" card; Staging instead labels the
        newest row's button "Pick up here". Returns {"style", "text"}."""
        if self.pickup_label.count():
            return {"style": "card", "text": self.pickup_card.inner_text()}
        first = self.table_rows.first
        if first.count() and first.locator("td").last.inner_text().strip() == "Pick up here":
            return {"style": "row button", "text": first.inner_text()}
        return {"style": "none", "text": ""}

    def entity_option(self, name: str):
        return self.modal.get_by_text(name, exact=True)

    def entity_names(self) -> list:
        """Entity names offered in the Select Entities modal, read from its
        text: the lines between the selection counter and Cancel."""
        lines = [l.strip() for l in self.modal.first.inner_text().splitlines() if l.strip()]
        start = next((i for i, l in enumerate(lines) if re.match(r"^(Choose at least 1 entity|\d+ entit)", l)), -1)
        end = lines.index("Cancel") if "Cancel" in lines else len(lines)
        return lines[start + 1:end] if start >= 0 else []

    def entities_counter_text(self) -> str:
        t = self.modal.first.inner_text()
        m = re.search(r"(Choose at least 1 entity to continue|\d+ entit(?:y|ies) selected)", t)
        return m.group(1) if m else ""

    def wait_modal_closed(self, timeout: int = 15000) -> bool:
        try:
            self.modal.first.wait_for(state="hidden", timeout=timeout)
        except Exception:
            pass
        return self.modal.count() == 0

    # ---- Economic Research ------------------------------------------------
    def er_card(self, name: str):
        return self.er_cards.filter(has_text=name)

    def er_card_names(self) -> list:
        return [t.strip() for t in self.er_cards.locator("span.text-16-medium").all_inner_texts()]

    def er_card_delete(self, name: str):
        return self.er_card(name).first.locator("button.reg-delete-icon-button")

    def er_card_edit(self, name: str):
        """The pencil button right after the project name."""
        return self.er_card(name).first.locator("span.text-16-medium").first.locator("xpath=following-sibling::button")

    def er_missing_messages(self) -> list:
        return [m for m in self.ER_REQUIRED_MESSAGES if self.page.get_by_text(m, exact=True).count() == 0]

    # ---- cleanup (teardown only) ------------------------------------------
    def remove_all_matching(self, prefix: str) -> int:
        """Removes every Local File project whose row contains `prefix`
        (always a `WorkspaceQA_` project this run created). Never raises."""
        removed = 0
        try:
            if self.modal.count():
                self.page.keyboard.press("Escape")
                self.wait_modal_closed(5000)
            for _ in range(8):
                self.goto()
                wait_for_content(self.table_rows, timeout=20000)
                if self.row(prefix).count() == 0:
                    break
                self.row_kebab(prefix).click()
                self.menu_remove.first.click()
                self.remove_confirm.click()
                self.wait_modal_closed(15000)
                self.page.wait_for_timeout(1500)
                removed += 1
        except Exception:
            pass
        return removed

    def er_remove_all_matching(self, prefix: str) -> int:
        removed = 0
        try:
            for _ in range(6):
                self.goto_economic_research()
                if self.er_card(prefix).count() == 0:
                    break
                self.er_card_delete(prefix).click()
                self.er_remove_confirm.click()
                self.wait_modal_closed(15000)
                self.page.wait_for_timeout(1500)
                removed += 1
        except Exception:
            pass
        return removed
