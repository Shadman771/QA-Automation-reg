"""Workspace > TP Documenter - Local File project and Economic Research
project lifecycles, wizard validation and edge cases.

Every test creates its own `WorkspaceQA_<tag>_<timestamp>` project and
removes it in a `finally` block; pre-existing projects are never opened,
edited or removed. Tests stop before anything that generates documents,
uploads files or contacts other people (the Local Files step, spreadsheet
import, "Ask colleagues", attachments, and Economic Research's Comparable
Search / Profitability / Report steps)."""
import pytest

from pages.workspace.workspace_entities_page import WorkspaceEntitiesPage
from tests.workspace._flows import (
    doc_back_to_listing, doc_create_project, doc_open_entities_modal, doc_open_wizard, doc_row_action, finish, mk,
    open_documenter, open_economic_research, uid,
)
from utils.wait import wait_for_content

FEATURE = "Workspace TP Documenter"
PRE = "User is logged in. The test creates its own WorkspaceQA_ project and removes it afterwards."


# ------------------------------------------------------------------ wizard
@pytest.mark.regression
def test_workspacedocumenter_18_new_project_wizard_opens_with_defaults(page, result):
    case = mk(page, "WorkspaceDocumenter_18", FEATURE, "'Start a new project' opens the 3-step wizard with defaults",
              "The wizard must open on Setup with Project Name and Group Name pre-filled, the Transactions and "
              "Local Files steps disabled, and a 'Choose entities' button. Opening it must not create a project.",
              "1. Record the 'All' count\n2. Click 'Start a new project'\n3. Verify the defaults and locked steps\n"
              "4. Go back and verify the count is unchanged", "-")
    doc = open_documenter(case, page)
    before = doc.chip_counts().get("All")
    doc_open_wizard(case, doc)
    name, group = doc.project_name_input.input_value(), doc.group_name_input.input_value()
    locked = doc.step_transactions.first.is_disabled() and doc.step_local_files.first.is_disabled()
    choose = wait_for_content(doc.choose_entities_button, timeout=20000)
    case.check("Name and group are pre-filled, later steps are locked, entities can be chosen",
               bool(name.strip()) and bool(group.strip()) and locked and choose,
               expected="pre-filled, locked, Choose entities",
               actual=f"name='{name}', group='{group}', locked={locked}, choose={choose}",
               locator=doc.project_name_input)
    doc_back_to_listing(case, doc)
    after = doc.chip_counts().get("All")
    ok = bool(name.strip()) and bool(group.strip()) and locked and choose and after == before
    case.check("Opening the wizard created nothing", after == before, expected=before, actual=after)
    finish(case, result, ok, "The wizard opened with its defaults and created nothing.",
           f"Wizard wrong: name='{name}', group='{group}', locked={locked}, All {before}->{after}.")


@pytest.mark.regression
def test_workspacedocumenter_19_empty_project_name_blocks_choosing_entities(page, result):
    case = mk(page, "WorkspaceDocumenter_19", FEATURE, "An empty Project Name disables 'Choose entities'",
              "Project Name is required: clearing it must disable the 'Choose entities' button, and typing a name "
              "again must re-enable it.",
              "1. Open the wizard\n2. Clear Project Name - verify 'Choose entities' is disabled\n"
              "3. Type a name - verify it is enabled", "Project Name: (empty)")
    doc = open_documenter(case, page)
    doc_open_wizard(case, doc)
    case.fill(doc.project_name_input, "", "Project Name field")
    page.wait_for_timeout(600)
    disabled = doc.choose_entities_button.first.is_disabled()
    case.fill(doc.project_name_input, uid("name"), "Project Name field")
    page.wait_for_timeout(600)
    enabled = not doc.choose_entities_button.first.is_disabled()
    ok = disabled and enabled
    case.check("'Choose entities' is disabled without a name and enabled with one", ok,
               expected="disabled -> enabled", actual=f"disabled={disabled}, enabled after={enabled}",
               locator=doc.choose_entities_button)
    finish(case, result, ok, "An empty project name blocked choosing entities.",
           f"Name gating wrong: disabled when empty={disabled}, enabled when named={enabled}.")


@pytest.mark.regression
def test_workspacedocumenter_20_whitespace_only_project_name_must_be_rejected(page, result):
    case = mk(page, "WorkspaceDocumenter_20", FEATURE, "A whitespace-only Project Name must be rejected",
              "Project Name is required, so a value of only spaces must be treated as empty and keep 'Choose "
              "entities' disabled. KNOWN APPLICATION DEFECT (confirmed live on RC): the button is enabled for a "
              "whitespace-only name - this test fails until that is fixed. (Nothing is saved: no entity is chosen.)",
              "1. Open the wizard\n2. Enter three spaces as the Project Name\n3. Verify 'Choose entities' is disabled",
              "Project Name: '   '")
    doc = open_documenter(case, page)
    doc_open_wizard(case, doc)
    case.fill(doc.project_name_input, "   ", "Project Name field")
    page.wait_for_timeout(800)
    disabled = doc.choose_entities_button.first.is_disabled()
    case.check("'Choose entities' stays disabled for a whitespace-only name", disabled, expected="disabled",
               actual=f"disabled={disabled}", locator=doc.choose_entities_button)
    finish(case, result, disabled, "A whitespace-only project name was rejected.",
           "APPLICATION DEFECT: 'Choose entities' is enabled for a whitespace-only Project Name, so a project "
           "with a blank name can be started.")


@pytest.mark.regression
def test_workspacedocumenter_21_entity_picker_selection_rules(page, result):
    case = mk(page, "WorkspaceDocumenter_21", FEATURE, "Select Entities: Update needs a selection; Select All / None work",
              "In the Select Entities modal, Update must be disabled with nothing selected ('Choose at least 1 "
              "entity to continue'); Select All must tick every entity and show the count; Select None must clear "
              "them and disable Update again.",
              "1. Open the wizard and 'Choose entities'\n2. Verify the empty state\n3. Select All - verify\n"
              "4. Select None - verify\n5. Cancel", "-")
    doc = open_documenter(case, page)
    doc_open_wizard(case, doc)
    case.fill(doc.project_name_input, uid("picker"), "Project Name field")
    doc_open_entities_modal(case, doc)
    total = doc.entities_checkboxes.count()
    empty = (doc.entities_update.is_disabled(), doc.entities_counter_text())
    case.click(doc.entities_select_all, "'Select All' button")
    page.wait_for_timeout(500)
    all_state = (doc.modal.locator("input[type='checkbox']:checked").count(), doc.entities_update.is_disabled(),
                 doc.entities_counter_text())
    case.check("Select All ticks every entity and enables Update",
               all_state[0] == total and not all_state[1] and str(total) in all_state[2],
               expected=f"{total} ticked, Update enabled", actual=str(all_state), locator=doc.entities_update)
    case.click(doc.entities_select_none, "'Select None' button")
    page.wait_for_timeout(500)
    none_state = (doc.modal.locator("input[type='checkbox']:checked").count(), doc.entities_update.is_disabled())
    case.click(doc.entities_cancel, "'Cancel' button")
    ok = total > 0 and empty == (True, "Choose at least 1 entity to continue") and all_state[0] == total \
        and not all_state[1] and str(total) in all_state[2] and none_state == (0, True)
    case.check("Empty and Select None states disable Update", empty[0] and none_state == (0, True),
               expected="(True, 'Choose at least 1 entity to continue') / (0, True)", actual=f"{empty} / {none_state}")
    finish(case, result, ok, f"The entity picker enforced its selection rules across {total} entities.",
           f"Picker wrong: total={total}, empty={empty}, select all={all_state}, select none={none_state}.")


@pytest.mark.regression
def test_workspacedocumenter_22_entity_picker_search_and_entities_grid_match(page, result):
    case = mk(page, "WorkspaceDocumenter_22", FEATURE, "The entity picker lists real entities and its search filters them",
              "Cross-module: every entity offered in Select Entities must exist in Workspace > Entities, and typing "
              "part of a name in the modal's search must leave only matching entities.",
              "1. Read the entity names from Workspace > Entities\n2. Open the wizard and 'Choose entities'\n"
              "3. Verify every offered name is a real entity\n4. Search for one name - verify the list narrows\n"
              "5. Cancel", "Search term: an offered entity name, read at runtime")
    case_page = WorkspaceEntitiesPage(page)
    doc = open_documenter(case, page)
    case.action("Reading entity names from Workspace > Entities", kind="navigate")
    case_page.goto()
    wait_for_content(case_page.table_rows, timeout=30000)
    grid = set(case_page.entity_names())
    doc_back_to_listing(case, doc)
    doc_open_wizard(case, doc)
    case.fill(doc.project_name_input, uid("search"), "Project Name field")
    doc_open_entities_modal(case, doc)
    offered = doc.entity_names()
    unknown = [n for n in offered if n not in grid]
    case.check("Every offered entity exists in the Entities grid", bool(offered) and not unknown,
               expected="none unknown", actual=f"{len(offered)} offered, unknown={unknown}")
    target = max(offered, key=len) if offered else ""
    case.click(doc.entities_search, "entity search box")
    doc.entities_search.press_sequentially(target[:6], delay=30)
    page.wait_for_timeout(800)
    visible = doc.modal.locator("input[type='checkbox']:visible").count()
    expected = len([n for n in offered if target[:6].lower() in n.lower()])
    case.click(doc.entities_cancel, "'Cancel' button")
    ok = bool(offered) and not unknown and visible == expected and 1 <= visible <= len(offered)
    case.check("Search leaves exactly the matching entities", visible == expected, expected=expected, actual=visible)
    finish(case, result, ok, f"All {len(offered)} offered entities are real; searching '{target[:6]}' left {visible}.",
           f"Picker wrong: unknown={unknown}, search '{target[:6]}' left {visible}, expected {expected}.")


@pytest.mark.regression
def test_workspacedocumenter_23_cancelling_entity_picker_creates_nothing(page, result):
    name = uid("cancel")
    case = mk(page, "WorkspaceDocumenter_23", FEATURE, "Cancelling the entity picker creates no project",
              "A project is only saved once entities are confirmed. Naming the project, ticking an entity and then "
              "clicking Cancel must create nothing.",
              "1. Record the 'All' count\n2. Open the wizard, name the project, tick an entity, Cancel\n"
              "3. Return to the list - verify no such project and the same count", f"Project: {name}")
    doc = open_documenter(case, page)
    try:
        before = doc.chip_counts().get("All")
        doc_open_wizard(case, doc)
        case.fill(doc.project_name_input, name, "Project Name field")
        doc_open_entities_modal(case, doc)
        case.click(doc.entity_option(doc.entity_names()[0]), "first entity checkbox")
        case.click(doc.entities_cancel, "'Cancel' button")
        doc.wait_modal_closed(10000)
        page.wait_for_timeout(3000)  # an auto-save, if one wrongly happened, lands within this
        saved = doc.project_id_from_url()
        doc_back_to_listing(case, doc)
        rows, after = doc.row(name).count(), doc.chip_counts().get("All")
        ok = saved == "" and rows == 0 and after == before
        case.check("Nothing was saved or listed", ok, expected=f"no project id, 0 rows, All {before}",
                   actual=f"project id='{saved}', rows={rows}, All {after}")
        finish(case, result, ok, "Cancelling the picker created nothing.",
               f"Cancel left data: project id='{saved}', rows={rows}, All {before}->{after}.")
    finally:
        doc.remove_all_matching(name)


# --------------------------------------------------------------- lifecycle
@pytest.mark.smoke
def test_workspacedocumenter_24_create_project_is_saved_and_listed(page, result):
    name = uid("create")
    case = mk(page, "WorkspaceDocumenter_24", FEATURE, "Choosing an entity saves the project and lists it as a draft",
              "Naming a project and confirming one entity must auto-save it ('Last saved', project id in the URL). "
              "The list must then show it as 'Setting up - Step 1 of 3' with '1 local file', '0 of 1 ready' and a "
              "'Continue' (or, on the Staging build, 'Pick up here') button.",
              "1. Start a project, name it, choose one entity\n2. Verify it was saved\n"
              "3. Return to the list and verify the draft row", f"Project: {name}; Entities: first one offered", PRE)
    doc = open_documenter(case, page)
    try:
        chosen = doc_create_project(case, doc, name, entities=1)
        pid = doc.project_id_from_url()
        case.check("Project was auto-saved", bool(chosen) and bool(pid), expected="saved with an id",
                   actual=f"entities={chosen}, id='{pid}'", locator=doc.saved_indicator)
        doc_back_to_listing(case, doc)
        shown = doc.wait_row(name)
        info = doc.row_info(name) if shown else {}
        want = {"name": name, "files": "1 local file", "status": "Setting up", "step": "Step 1 of 3",
                "ready": "0 of 1 ready"}
        action = info.pop("action", "")
        # "Continue" on RC/Live; the newest row reads "Pick up here" on Staging
        row_ok = info == want and action in ("Continue", "Pick up here")
        ok = bool(chosen) and bool(pid) and shown and row_ok
        case.check("Draft row shows the project at Setup with one file", row_ok,
                   expected=f"{want} + Continue / Pick up here", actual=f"{info} + {action}", locator=doc.row(name))
        finish(case, result, ok, f"Project '{name}' was saved and listed as a draft.",
               f"Create wrong: saved={bool(chosen)}, id='{pid}', row={info}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_25_create_and_remove_change_counts_by_one(page, result):
    name = uid("counts")
    case = mk(page, "WorkspaceDocumenter_25", FEATURE, "Create and Remove move the status counts by exactly one",
              "A new project must raise 'All' and 'Still being worked on' by one (not 'Completed'); removing it "
              "must return all three to their baseline.",
              "1. Record the counts\n2. Create a project and re-read\n3. Remove it and re-read", f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        base = doc.chip_counts()
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        mid = doc.chip_counts()
        up = mid.get("All") == base["All"] + 1 and mid.get("Still being worked on") == base["Still being worked on"] + 1 \
            and mid.get("Completed") == base["Completed"]
        case.check("All and 'Still being worked on' rose by 1", up, expected="+1 / +1 / +0", actual=f"{base} -> {mid}")
        doc_row_action(case, doc, name, "Remove")
        case.click(doc.remove_confirm, "'Yes, Remove' button")
        doc.wait_modal_closed(15000)
        doc_back_to_listing(case, doc)
        end = doc.chip_counts()
        ok = bool(created) and up and end == base
        case.check("Counts are back to the baseline", end == base, expected=str(base), actual=str(end))
        finish(case, result, ok, f"Counts went {base['All']} -> {mid.get('All')} -> {end.get('All')}.",
               f"Counts wrong: {base} -> {mid} -> {end}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_26_details_row_matches_the_chosen_entity(page, result):
    name = uid("details")
    case = mk(page, "WorkspaceDocumenter_26", FEATURE, "The details row carries the chosen entity and its jurisdiction",
              "Cross-module: after choosing an entity, 'Details for each file' must show exactly one row for it, "
              "whose jurisdiction equals that entity's Tax Residence in Workspace > Entities, with a financial "
              "year pre-filled and the summary reading '1 entity selected'.",
              "1. Read entity -> Tax Residence from Workspace > Entities\n2. Start a project and choose one entity\n"
              "3. Verify the details row", f"Project: {name}", PRE)
    ent = WorkspaceEntitiesPage(page)
    doc = open_documenter(case, page)
    try:
        case.action("Reading Tax Residence per entity from Workspace > Entities", kind="navigate")
        ent.goto()
        wait_for_content(ent.table_rows, timeout=30000)
        residence = dict(zip(ent.entity_names(), ent.column_values("Tax Residence")))
        doc_back_to_listing(case, doc)
        chosen = doc_create_project(case, doc, name)
        entity = chosen[0] if chosen else ""
        rows = [r.inner_text() for r in doc.details_rows.all()]
        row = rows[0] if rows else ""
        summary = doc.entities_summary.count() > 0 and "1 entity selected" in doc.entities_summary.first.inner_text()
        ok = len(rows) == 1 and entity in row and residence.get(entity, "?") in row and " to " in row and summary
        case.check("One details row for the entity, with its Tax Residence and a financial year", ok,
                   expected=f"{entity} / {residence.get(entity)} / financial year",
                   actual=f"{len(rows)} row(s): {row[:160]!r}, summary={summary}", locator=doc.details_rows.first)
        finish(case, result, ok, f"The details row matched '{entity}' ({residence.get(entity)}).",
               f"Details row wrong: entity='{entity}', expected residence='{residence.get(entity)}', rows={rows}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_27_two_entities_make_two_local_files(page, result):
    name = uid("two")
    case = mk(page, "WorkspaceDocumenter_27", FEATURE, "A project with two entities plans two local files",
              "'One file is created for each' entity: choosing two entities must give two details rows and the "
              "list must show '2 local files' / '0 of 2 ready'.",
              "1. Start a project and choose two entities\n2. Verify two details rows\n3. Verify the list row",
              f"Project: {name}; Entities: first two offered", PRE)
    doc = open_documenter(case, page)
    try:
        chosen = doc_create_project(case, doc, name, entities=2)
        detail_rows = doc.details_rows.count()
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        info = doc.row_info(name)
        ok = len(chosen) == 2 and detail_rows == 2 and info.get("files") == "2 local files" \
            and info.get("ready") == "0 of 2 ready"
        case.check("Two details rows and '2 local files' in the list", ok, expected="2 rows, 2 local files, 0 of 2 ready",
                   actual=f"{detail_rows} rows, {info.get('files')}, {info.get('ready')}", locator=doc.row(name))
        finish(case, result, ok, "Two entities produced a two-file project.",
               f"Two-entity project wrong: chosen={chosen}, details rows={detail_rows}, list={info}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_28_new_project_becomes_the_one_to_pick_up(page, result):
    name = uid("pickup")
    case = mk(page, "WorkspaceDocumenter_28", FEATURE, "A new project becomes the one offered to pick up",
              "The most recently worked-on project is the one offered for resuming: after creating a project it "
              "must be the first row and be named by the pick-up card (RC / Live build) or carry the 'Pick up "
              "here' button (Staging build).",
              "1. Create a project\n2. Return to the list\n3. Verify the first row and the pick-up offer",
              f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        first = doc.all_rows_info()[0]["name"]
        pick = doc.pickup_project()
        ok = bool(created) and first == name and pick["style"] in ("card", "row button") and name in pick["text"]
        case.check("The new project is the first row and is offered to pick up", ok,
                   expected=f"first row + pick-up offer naming {name}",
                   actual=f"first row='{first}', style={pick['style']}, text='{pick['text'][:120]}'",
                   locator=doc.row(name))
        finish(case, result, ok, f"The new project became the one to pick up ({pick['style']}).",
               f"Pick-up offer wrong: first row='{first}', style={pick['style']}, text='{pick['text'][:160]}'.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_29_created_project_is_found_by_search(page, result):
    name = uid("search")
    case = mk(page, "WorkspaceDocumenter_29", FEATURE, "A created project is found by the list search",
              "Typing the new project's unique name into Search must leave exactly that project.",
              "1. Create a project\n2. Type its name in Search\n3. Verify exactly one row", f"Search term: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        case.click(doc.search_input, "project Search box")
        doc.type_search(name)
        page.wait_for_timeout(1500)
        names = [r["name"] for r in doc.all_rows_info()]
        ok = bool(created) and names == [name]
        case.check("Search leaves exactly the created project", ok, expected=[name], actual=names, locator=doc.row(name))
        finish(case, result, ok, "Search returned exactly the created project.", f"Search returned {names}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.smoke
def test_workspacedocumenter_30_edit_renames_project_and_persists(page, result):
    name = uid("edit")
    new = name + "_edited"
    case = mk(page, "WorkspaceDocumenter_30", FEATURE, "Edit re-opens the project and a rename is auto-saved",
              "Row menu > Edit must re-open the wizard on the same project with its name and entity selection "
              "pre-filled. Changing the name must auto-save, and the list must show the new name only.",
              "1. Create a project\n2. Row menu > Edit - verify the pre-filled wizard\n3. Change the name\n"
              "4. Return to the list and verify", f"Project: {name} -> {new}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        pid = doc.project_id_from_url()
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        doc_row_action(case, doc, name, "Edit")
        wait_for_content(doc.project_name_input, timeout=30000)
        waited = 0
        while waited < 10000 and doc.project_name_input.input_value() != name:
            page.wait_for_timeout(250)
            waited += 250
        summary = wait_for_content(doc.entities_summary, timeout=30000)
        prefilled = doc.project_name_input.input_value() == name and doc.project_id_from_url() == pid and summary
        case.check("Edit opened the same project, pre-filled", prefilled, expected=f"{name}, id {pid}, 1 entity",
                   actual=f"name='{doc.project_name_input.input_value()}', id='{doc.project_id_from_url()}'",
                   locator=doc.project_name_input)
        case.fill(doc.project_name_input, new, "Project Name field")
        case.click(doc.group_name_input, "Group Name field (to commit the change)")
        page.wait_for_timeout(2500)  # auto-save debounce; the list below is the real check
        doc_back_to_listing(case, doc)
        shown = doc.wait_row(new)
        exact_old = [r["name"] for r in doc.all_rows_info() if r["name"] == name]
        ok = bool(created) and prefilled and shown and not exact_old
        case.check("List shows the new name and not the old one", shown and not exact_old, expected=new,
                   actual=f"new listed={shown}, old rows={exact_old}", locator=doc.row(new))
        finish(case, result, ok, f"Project renamed to '{new}'.",
               f"Edit failed: prefilled={prefilled}, new listed={shown}, old rows={exact_old}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_31_continue_to_transactions_advances_the_project(page, result):
    name = uid("tx")
    case = mk(page, "WorkspaceDocumenter_31", FEATURE, "'Continue to Transactions' moves the project to step 2",
              "Continuing from Setup must open the Transactions step (its own route) offering three ways to add "
              "transactions, and the list must then show the project as 'Adding transactions - Step 2 of 3'.",
              "1. Create a project\n2. Click 'Continue to Transactions'\n3. Verify the step and its three options\n"
              "4. Return to the list and verify the row", f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        case.click(doc.continue_to_transactions, "'Continue to Transactions' button")
        on_step = wait_for_content(doc.tx_add_one_title, timeout=30000)
        options = on_step and doc.tx_import_title.is_visible() and doc.tx_ask_colleagues_title.is_visible()
        route = "/controlled-transaction" in page.url
        case.check("Transactions step shows its three input methods", options and route,
                   expected="3 options on /controlled-transaction", actual=f"options={options}, url={page.url}",
                   locator=doc.tx_add_one_title)
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        info = doc.row_info(name)
        ok = bool(created) and options and route and info.get("status") == "Adding transactions" \
            and info.get("step") == "Step 2 of 3" and info.get("action") in ("Continue", "Pick up here")
        case.check("List shows the project at step 2", info.get("step") == "Step 2 of 3",
                   expected="Adding transactions / Step 2 of 3", actual=f"{info.get('status')} / {info.get('step')}",
                   locator=doc.row(name))
        finish(case, result, ok, "The project advanced to the Transactions step.",
               f"Step 2 wrong: options={options}, route={route}, row={info}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_32_add_transaction_form_requires_all_fields(page, result):
    name = uid("txform")
    case = mk(page, "WorkspaceDocumenter_32", FEATURE, "The add-transaction form keeps 'Add Transaction' disabled until complete",
              "'Add them one at a time' must open the 'Add a transaction' form; with no field filled the 'Add "
              "Transaction' button must be disabled, and Cancel must close the form without adding anything.",
              "1. Create a project and continue to Transactions\n2. Click 'Add them one at a time'\n"
              "3. Verify the form and the disabled button\n4. Cancel", f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        case.click(doc.continue_to_transactions, "'Continue to Transactions' button")
        wait_for_content(doc.tx_add_one_title, timeout=30000)
        case.click(doc.tx_add_one.first, "'Add them one at a time' option")
        form = wait_for_content(doc.tx_form_title, timeout=15000)
        disabled = form and doc.tx_add_button.is_disabled()
        case.check("Form is shown and 'Add Transaction' is disabled while empty", form and disabled,
                   expected="form, disabled", actual=f"form={form}, disabled={disabled}", locator=doc.tx_add_button)
        case.click(doc.tx_cancel_button, "'Cancel' button")
        try:
            doc.tx_form_title.first.wait_for(state="hidden", timeout=10000)
        except Exception:
            pass
        closed = doc.tx_form_title.count() == 0
        ok = bool(created) and form and disabled and closed
        case.check("Cancel closed the form", closed, expected="closed", actual=closed)
        finish(case, result, ok, "The transaction form required its fields and Cancel closed it.",
               f"Transaction form wrong: shown={form}, Add disabled={disabled}, closed on Cancel={closed}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_33_remove_asks_and_cancel_keeps_the_project(page, result):
    name = uid("rmcancel")
    case = mk(page, "WorkspaceDocumenter_33", FEATURE, "Remove asks for confirmation and Cancel keeps the project",
              "Row menu > Remove must ask 'Remove Project?' naming the project and warning it 'will be removed "
              "right away and can't be undone'; Cancel must leave it listed.",
              "1. Create a project\n2. Row menu > Remove\n3. Verify the dialog\n4. Cancel\n5. Verify it is still listed",
              f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        doc_row_action(case, doc, name, "Remove")
        shown = wait_for_content(doc.remove_dialog_text, timeout=10000)
        text = doc.modal.first.inner_text().replace("\n", " | ") if shown else ""
        named = "Remove Project?" in text and f'"{name}"' in text and "can't be undone" in text
        case.check("Dialog names the project and warns it cannot be undone", shown and named,
                   expected=f'Remove Project? "{name}" will be removed right away and can\'t be undone.', actual=text,
                   locator=doc.remove_dialog_text)
        case.click(doc.remove_cancel, "'Cancel' button")
        doc.wait_modal_closed(10000)
        still = doc.row(name).count() == 1
        ok = bool(created) and shown and named and still
        case.check("Project is still listed after Cancel", still, expected="1 row", actual=doc.row(name).count())
        finish(case, result, ok, "Remove asked for confirmation and Cancel kept the project.",
               f"Remove/Cancel wrong: dialog='{text}', still listed={still}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.smoke
def test_workspacedocumenter_34_remove_deletes_the_project_permanently(page, result):
    name = uid("remove")
    case = mk(page, "WorkspaceDocumenter_34", FEATURE, "Confirming Remove deletes the project permanently",
              "Row menu > Remove > 'Yes, Remove' must delete the project: it must leave the list and stay gone "
              "after a reload.",
              "1. Create a project\n2. Row menu > Remove > Yes, Remove\n3. Verify it left the list\n"
              "4. Reload and verify it is still gone", f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(name)
        doc_row_action(case, doc, name, "Remove")
        case.click(doc.remove_confirm, "'Yes, Remove' button")
        doc.wait_modal_closed(15000)
        try:
            doc.row(name).first.wait_for(state="hidden", timeout=15000)
        except Exception:
            pass
        gone = doc.row(name).count() == 0
        case.check("Project left the list", gone, expected="0 rows", actual=doc.row(name).count())
        doc_back_to_listing(case, doc)
        gone_after = doc.row(name).count() == 0
        ok = bool(created) and gone and gone_after
        case.check("Still gone after reload", gone_after, expected="0 rows", actual=doc.row(name).count())
        finish(case, result, ok, "The project was removed permanently.",
               f"Remove failed: created={bool(created)}, gone={gone}, gone after reload={gone_after}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_35_special_and_long_project_name_is_stored_intact(page, result):
    key = uid("special")
    name = key + " <b>&\"% ñ中文 #@! " + "L" * 120
    case = mk(page, "WorkspaceDocumenter_35", FEATURE, "A long, special-character project name is stored intact",
              "A 160+ character project name with markup, double quotes, an ampersand, symbols, accents and CJK "
              "characters must be saved and listed exactly as typed. (The apostrophe is covered separately by "
              "WorkspaceDocumenter_42.)",
              "1. Create a project with that name\n2. Return to the list\n3. Verify the listed name",
              f"Name length: {len(name)}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(key)
        stored = doc.row_info(key).get("name")
        ok = bool(created) and stored == name
        case.check("Listed name equals the typed name", ok, expected=f"{len(name)} chars",
                   actual=f"{len(stored or '')} chars, identical={stored == name}", locator=doc.row(key))
        finish(case, result, ok, "The special-character project name was stored exactly.",
               f"Stored name differed: '{stored}'.")
    finally:
        doc.remove_all_matching(key)


@pytest.mark.regression
def test_workspacedocumenter_36_duplicate_project_name_rule_is_applied_consistently(page, result):
    name = uid("dup")
    case = mk(page, "WorkspaceDocumenter_36", FEATURE, "A duplicate project name is either refused up front or saved as a second project",
              "The two live builds treat a repeated project name differently, and each must do so consistently. "
              "Staging build: typing an existing name shows 'Another project already uses this name. Choose a "
              "different one.', disables 'Choose entities', and no second project is created. RC / Live build: "
              "there is no uniqueness rule, so a second project with the same name is saved and both are listed.",
              "1. Create a project\n2. Start another and type the same name\n3a. If the name is refused: verify "
              "the message, the disabled button and that only one project exists\n3b. Otherwise: finish the "
              "second project and verify two rows with different ids", f"Name (twice): {name}", PRE)
    doc = open_documenter(case, page)
    try:
        first = doc_create_project(case, doc, name)
        id1 = doc.project_id_from_url()
        doc_back_to_listing(case, doc)
        doc_open_wizard(case, doc)
        case.fill(doc.project_name_input, name, "Project Name field")
        case.click(doc.group_name_input, "Group Name field (to commit the name)")
        refused = wait_for_content(doc.duplicate_name_error, timeout=6000)
        if refused:
            blocked = doc.choose_entities_button.first.is_disabled()
            case.check("Duplicate name is refused and 'Choose entities' is disabled", blocked,
                       expected="message + disabled", actual=f"message shown, disabled={blocked}",
                       locator=doc.duplicate_name_error)
            doc_back_to_listing(case, doc)
            doc.wait_row(name)
            rows = doc.row(name).count()
            ok = bool(first) and blocked and rows == 1
            case.check("Only the first project exists", rows == 1, expected=1, actual=rows)
            finish(case, result, ok, "This build refuses duplicate project names; only one project exists.",
                   f"Duplicate refusal wrong: 'Choose entities' disabled={blocked}, projects with that name={rows}.")
        else:
            doc_open_entities_modal(case, doc)
            case.click(doc.entity_option(doc.entity_names()[0]), "first entity checkbox")
            case.click(doc.entities_update, "'Update' button")
            doc.wait_modal_closed(15000)
            second = doc.wait_saved()
            id2 = doc.project_id_from_url()
            doc_back_to_listing(case, doc)
            doc.wait_row(name)
            rows = doc.row(name).count()
            ok = bool(first) and second and id1 != id2 and rows == 2
            case.check("Two distinct projects with the same name are listed", ok, expected="2 rows, different ids",
                       actual=f"{rows} rows, ids differ={id1 != id2}", locator=doc.row(name))
            finish(case, result, ok, "This build allows duplicate project names; both were saved separately.",
                   f"Duplicate names: rows={rows}, ids '{id1}' / '{id2}', second saved={second}.")
    finally:
        doc.remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_42_apostrophe_in_project_name_must_be_preserved(page, result):
    key = uid("apos")
    name = key + " O'Brien & Sons"
    case = mk(page, "WorkspaceDocumenter_42", FEATURE, "An apostrophe in a project name must be preserved",
              "Names such as \"O'Brien & Sons\" are ordinary company names and must be stored exactly. KNOWN "
              "APPLICATION DEFECT (found by a real run on RC): the apostrophe is silently dropped when the project "
              "is saved (\"O'Brien\" becomes \"OBrien\") - this test fails until that is fixed.",
              "1. Create a project whose name contains an apostrophe\n2. Return to the list\n"
              "3. Verify the listed name is identical", f"Project: {name}", PRE)
    doc = open_documenter(case, page)
    try:
        created = doc_create_project(case, doc, name)
        doc_back_to_listing(case, doc)
        doc.wait_row(key)
        stored = doc.row_info(key).get("name")
        ok = bool(created) and stored == name
        case.check("Listed name equals the typed name, apostrophe included", ok, expected=name, actual=stored,
                   locator=doc.row(key))
        finish(case, result, ok, "The apostrophe was preserved.",
               f"APPLICATION DEFECT: the project name was altered on save - typed '{name}', stored '{stored}'. "
               "(The test's own project was removed afterwards.)")
    finally:
        doc.remove_all_matching(key)


# ------------------------------------------------------ economic research
def _er_fill(case, doc, name, employees="10", years="3"):
    case.fill(doc.er_name_input, name, "Project Name field")
    case.fill(doc.er_employees_input, employees, "Number of Employees field")
    case.click(doc.er_comboboxes.first, "SIC Code picker")
    wait_for_content(doc.options, timeout=15000)
    case.click(doc.options.first, "first SIC code option")
    case.fill(doc.er_nace_input, "62", "NACE Code field")
    case.fill(doc.er_industry_input, "Software", "Industry field")
    case.click(doc.er_comboboxes.last, "Jurisdiction picker")
    wait_for_content(doc.options, timeout=15000)
    case.click(doc.options.first, "first jurisdiction option")
    case.fill(doc.er_years_input, years, "Years to Consider field")


@pytest.mark.regression
def test_workspacedocumenter_37_economic_research_empty_form_shows_every_required_error(page, result):
    case = mk(page, "WorkspaceDocumenter_37", FEATURE, "Economic Research: saving an empty configuration lists every required field",
              "Saving the empty Configuration form must show one message per required field (name, employees, SIC, "
              "NACE, industry, jurisdiction, years), stay on the form and create no project.",
              "1. Record the project cards\n2. Click 'Economic Research Project'\n3. Click Save with nothing filled\n"
              "4. Verify the seven messages\n5. Return and verify no card was added", "-")
    doc = open_economic_research(case, page)
    before = doc.er_card_names()
    case.click(doc.er_new_button, "'Economic Research Project' button")
    wait_for_content(doc.er_name_input, timeout=20000)
    case.click(doc.er_save_button, "'Save' button (empty form)")
    wait_for_content(page.get_by_text(doc.ER_REQUIRED_MESSAGES[0], exact=True), timeout=10000)
    missing = doc.er_missing_messages()
    on_form = doc.er_name_input.is_visible()
    case.check("All seven required-field messages are shown", not missing and on_form, expected="7 messages",
               actual=f"missing={missing}, still on form={on_form}")
    doc.goto_economic_research()
    after = doc.er_card_names()
    ok = not missing and on_form and after == before
    case.check("No project was created", after == before, expected=len(before), actual=len(after))
    finish(case, result, ok, "The empty configuration was refused with every required message.",
           f"Empty save wrong: missing messages={missing}, cards {len(before)}->{len(after)}.")


@pytest.mark.regression
def test_workspacedocumenter_38_economic_research_employees_must_be_positive(page, result):
    name = uid("er0")
    case = mk(page, "WorkspaceDocumenter_38", FEATURE, "Economic Research: Number of Employees must be greater than 0",
              "With every other field valid, saving with 0 employees must show 'Number of employees must be "
              "greater than 0' and create no project.",
              "1. Open the Configuration form\n2. Fill it validly but with 0 employees\n3. Save\n"
              "4. Verify the message and that no project was created", f"Project: {name}; Employees: 0")
    doc = open_economic_research(case, page)
    try:
        case.click(doc.er_new_button, "'Economic Research Project' button")
        wait_for_content(doc.er_name_input, timeout=20000)
        _er_fill(case, doc, name, employees="0")
        case.click(doc.er_save_button, "'Save' button")
        error = wait_for_content(page.get_by_text("Number of employees must be greater than 0", exact=True), timeout=10000)
        created = doc.er_created_message.count()
        doc.goto_economic_research()
        cards = doc.er_card(name).count()
        ok = error and created == 0 and cards == 0
        case.check("Employees error shown and nothing created", ok, expected="error, 0 cards",
                   actual=f"error={error}, created message={created}, cards={cards}")
        finish(case, result, ok, "Zero employees was refused.",
               f"Employees validation wrong: error={error}, created message={created}, cards={cards}.")
    finally:
        doc.er_remove_all_matching(name)


@pytest.mark.smoke
def test_workspacedocumenter_39_economic_research_create_and_remove_project(page, result):
    name = uid("er")
    case = mk(page, "WorkspaceDocumenter_39", FEATURE, "Economic Research: a configuration can be created and removed",
              "Saving a valid Configuration must show 'Configuration created successfully' and add a project card "
              "with the four steps; removing it (confirming 'Yes, Remove') must delete the card for good. (Only "
              "the Configuration step is saved - the analysis steps are not run.)",
              "1. Record the cards\n2. Create a configuration\n3. Verify the success message and the new card\n"
              "4. Delete the card and confirm\n5. Verify it is gone after a reload",
              f"Project: {name}; Employees 10; first SIC code; NACE 62; Industry Software; first jurisdiction; 3 years",
              PRE)
    doc = open_economic_research(case, page)
    try:
        before = doc.er_card_names()
        case.click(doc.er_new_button, "'Economic Research Project' button")
        wait_for_content(doc.er_name_input, timeout=20000)
        _er_fill(case, doc, name)
        case.click(doc.er_save_button, "'Save' button")
        saved = wait_for_content(doc.er_created_message, timeout=20000)
        doc.goto_economic_research()
        card = wait_for_content(doc.er_card(name), timeout=15000)
        text = doc.er_card(name).first.inner_text() if card else ""
        steps = all(s in text for s in ("Configuration", "Comparable Search", "Profitability", "Report"))
        case.check("Success message shown and the card lists its four steps",
                   saved and card and steps and len(doc.er_card_names()) == len(before) + 1,
                   expected=f"{len(before) + 1} cards", actual=f"saved={saved}, card={card}, steps={steps}, "
                                                               f"{len(doc.er_card_names())} cards",
                   locator=doc.er_card(name))
        case.click(doc.er_card_delete(name), "project delete icon")
        wait_for_content(doc.er_remove_dialog_text, timeout=10000)
        case.click(doc.er_remove_confirm, "'Yes, Remove' button")
        doc.wait_modal_closed(15000)
        doc.goto_economic_research()
        after = doc.er_card_names()
        ok = saved and card and steps and name not in after and after == before
        case.check("Card is gone and the list is back to the baseline", after == before, expected=before, actual=after)
        finish(case, result, ok, "The Economic Research project was created and removed.",
               f"ER lifecycle wrong: saved={saved}, card={card}, steps={steps}, cards {before} -> {after}.")
    finally:
        doc.er_remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_40_economic_research_remove_asks_and_no_keeps(page, result):
    name = uid("erno")
    case = mk(page, "WorkspaceDocumenter_40", FEATURE, "Economic Research: removal asks first and 'No' keeps the project",
              "The delete icon must ask 'Confirm Removal - Are you sure you want to remove this project? This "
              "action cannot be undone.' with No / Yes, Remove; 'No' must keep the card.",
              "1. Create a configuration\n2. Click its delete icon\n3. Verify the dialog\n4. Click No\n"
              "5. Verify the card is still there", f"Project: {name}", PRE)
    doc = open_economic_research(case, page)
    try:
        case.click(doc.er_new_button, "'Economic Research Project' button")
        wait_for_content(doc.er_name_input, timeout=20000)
        _er_fill(case, doc, name)
        case.click(doc.er_save_button, "'Save' button")
        saved = wait_for_content(doc.er_created_message, timeout=20000)
        doc.goto_economic_research()
        wait_for_content(doc.er_card(name), timeout=15000)
        case.click(doc.er_card_delete(name), "project delete icon")
        shown = wait_for_content(doc.er_remove_dialog_text, timeout=10000)
        text = doc.modal.first.inner_text().replace("\n", " | ") if shown else ""
        asked = "Confirm Removal" in text and "cannot be undone" in text
        case.click(doc.er_remove_no, "'No' button")
        doc.wait_modal_closed(10000)
        still = doc.er_card(name).count() == 1
        ok = saved and shown and asked and still
        case.check("Confirmation shown and 'No' kept the project", ok, expected="Confirm Removal ...; kept",
                   actual=f"'{text}'; kept={still}", locator=doc.er_card(name))
        finish(case, result, ok, "Removal asked for confirmation and 'No' kept the project.",
               f"ER remove/No wrong: dialog='{text}', kept={still}.")
    finally:
        doc.er_remove_all_matching(name)


@pytest.mark.regression
def test_workspacedocumenter_41_economic_research_edit_shows_saved_configuration(page, result):
    name = uid("eredit")
    case = mk(page, "WorkspaceDocumenter_41", FEATURE, "Economic Research: the pencil re-opens the saved configuration",
              "Clicking the pencil next to a project's name must open its Configuration form pre-filled with the "
              "saved name, employee count, NACE code, industry and years.",
              "1. Create a configuration\n2. Click the pencil on its card\n3. Verify the pre-filled form",
              f"Project: {name}; Employees 10; NACE 62; Industry Software; Years 3", PRE)
    doc = open_economic_research(case, page)
    try:
        case.click(doc.er_new_button, "'Economic Research Project' button")
        wait_for_content(doc.er_name_input, timeout=20000)
        _er_fill(case, doc, name)
        case.click(doc.er_save_button, "'Save' button")
        saved = wait_for_content(doc.er_created_message, timeout=20000)
        doc.goto_economic_research()
        wait_for_content(doc.er_card(name), timeout=15000)
        case.click(doc.er_card_edit(name), "project edit (pencil) button")
        wait_for_content(doc.er_name_input, timeout=20000)
        waited = 0
        while waited < 10000 and doc.er_name_input.input_value() != name:
            page.wait_for_timeout(250)
            waited += 250
        got = (doc.er_name_input.input_value(), doc.er_employees_input.input_value(), doc.er_nace_input.input_value(),
               doc.er_industry_input.input_value(), doc.er_years_input.input_value())
        want = (name, "10", "62", "Software", "3")
        ok = saved and got == want
        case.check("Configuration form shows the saved values", ok, expected=str(want), actual=str(got),
                   locator=doc.er_name_input)
        finish(case, result, ok, "The saved configuration was re-opened with its values.",
               f"ER edit pre-fill was {got}, expected {want}.")
    finally:
        doc.er_remove_all_matching(name)
