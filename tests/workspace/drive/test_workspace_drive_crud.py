"""Workspace > Drive - folder and file create / rename / tag / download /
delete, with validation and edge cases.

Every test works inside its own `WorkspaceQA_<tag>_<timestamp>` folder at
the My Drive root, uploads only a 70-byte 1x1 PNG it generates itself, and
deletes its folder (and everything in it) in a `finally` block. Pre-existing
files and folders are never touched."""

import pytest

from tests.workspace._flows import (
    drive_clear_selection, drive_create_folder, drive_delete, drive_new_folder_dialog, drive_open_folder,
    drive_rename, drive_search, drive_select, drive_upload, finish, make_png, mk, open_drive, uid,
)
from utils.wait import wait_for_content

FEATURE = "Workspace Drive"
PRE = "User is logged in. The test creates its own WorkspaceQA_ folder and deletes it afterwards."
SELECTION_TOOLBAR = ["Download", "Cut", "Copy", "Delete", "Rename"]
INVALID_MSG = "contains invalid characters"


@pytest.mark.regression
def test_workspacedrive_11_new_folder_dialog_defaults_and_rejects_empty_name(page, result):
    case = mk(page, "WorkspaceDrive_11", FEATURE, "The New folder dialog rejects an empty name",
              "Clicking Create in the 'Folder' dialog with an empty name must show 'The file or folder name cannot "
              "be empty.' and create nothing.",
              "1. Record the items\n2. Click New folder\n3. Leave the name empty and click Create\n"
              "4. Verify the error and that nothing was created", "Name: (empty)")
    drv = open_drive(case, page)
    try:
        before = drv.names()
        drive_new_folder_dialog(case, drv)
        case.fill(drv.name_input, "", "folder name field")
        case.click(drv.dialog_primary_button, "'Create' button")
        error = wait_for_content(drv.dialog_error.filter(has_text="cannot be empty"), timeout=10000)
        text = drv.dialog_error.first.inner_text().strip()
        drv.close_all_dialogs()
        drv.goto()
        after = drv.names()
        ok = error and after == before
        case.check("Empty name refused and nothing created", ok,
                   expected="'The file or folder name cannot be empty.', same items",
                   actual=f"error='{text}', items {len(before)}->{len(after)}")
        finish(case, result, ok, "Empty folder name was refused and nothing was created.",
               f"Empty-name handling wrong: error='{text}', items {len(before)}->{len(after)}.")
    finally:
        drv.close_all_dialogs()


@pytest.mark.smoke
def test_workspacedrive_12_create_folder_appears_in_grid_and_tree(page, result):
    name = uid("folder")
    case = mk(page, "WorkspaceDrive_12", FEATURE, "Creating a folder adds it to the grid and the navigation tree",
              "New folder > name > Create must add the folder to the My Drive listing (as a folder, selected) and "
              "to the navigation tree, and raise the item count by exactly one.",
              "1. Record the item count\n2. Create a folder\n3. Verify the grid row, the tree and the count",
              f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        before = len(drv.names())
        created = drive_create_folder(case, drv, name)
        is_folder = created and drv.row(name).first.locator(".e-fe-folder").count() == 1
        in_tree = name in drv.tree_text()
        after = len(drv.names())
        ok = created and is_folder and in_tree and after == before + 1
        case.check("Folder is listed (as a folder), is in the tree, and the count rose by 1", ok,
                   expected=f"listed, in tree, {before + 1} items",
                   actual=f"listed={created}, folder icon={is_folder}, in tree={in_tree}, {after} items",
                   locator=drv.row(name))
        finish(case, result, ok, f"Folder '{name}' was created.",
               f"Create failed: listed={created}, folder icon={is_folder}, in tree={in_tree}, items {before}->{after}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_13_created_folder_persists_after_reload(page, result):
    name = uid("persist")
    case = mk(page, "WorkspaceDrive_13", FEATURE, "A created folder persists after a reload",
              "After creating a folder, re-opening Drive must still list it.",
              "1. Create a folder\n2. Re-open Drive\n3. Verify it is still listed", f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        case.action("Re-opening Drive", kind="navigate")
        drv.goto()
        ok = created and drv.wait_row(name)
        case.check("Folder is still listed after reload", ok, expected="listed", actual=drv.row(name).count(),
                   locator=drv.row(name))
        finish(case, result, ok, "The folder persisted across a reload.", "The folder was not listed after a reload.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_14_duplicate_folder_name_is_refused(page, result):
    name = uid("dup")
    case = mk(page, "WorkspaceDrive_14", FEATURE, "A second folder with the same name is refused",
              "Creating a folder whose name already exists must show 'A file or folder with the name \"<name>\" "
              "already exists.' and must not create a second folder.",
              "1. Create a folder\n2. Create another with the same name\n3. Verify the message\n"
              "4. Verify only one folder exists", f"Folder (twice): {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        drive_new_folder_dialog(case, drv)
        case.fill(drv.name_input, name, "folder name field")
        case.click(drv.dialog_primary_button, "'Create' button")
        error = wait_for_content(drv.dialog_error.filter(has_text="already exists"), timeout=15000)
        text = drv.dialog_error.first.inner_text().strip()
        case.check("'already exists' message names the folder", error and name in text,
                   expected=f'A file or folder with the name "{name}" already exists.', actual=text,
                   locator=drv.dialog_error)
        drv.close_all_dialogs()
        drv.goto()
        count = drv.row(name).count()
        ok = created and error and name in text and count == 1
        case.check("Only one folder with that name exists", count == 1, expected=1, actual=count)
        finish(case, result, ok, "The duplicate folder name was refused.",
               f"Duplicate handling wrong: message='{text}', folders with that name={count}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_15_duplicate_name_must_not_raise_system_error(page, result):
    name = uid("syserr")
    case = mk(page, "WorkspaceDrive_15", FEATURE, "Refusing a duplicate name must not also raise a 'System error'",
              "A duplicate name is a handled validation case: only the inline 'already exists' message should be "
              "shown. KNOWN APPLICATION DEFECT (confirmed live on RC): an unrelated 'System error - We couldn't "
              "complete this action. This may be due to a network issue or a temporary server problem.' dialog "
              "pops up on top as well - this test fails until that is fixed.",
              "1. Create a folder\n2. Create another with the same name\n3. Wait for the 'already exists' message\n"
              "4. Verify no 'System error' dialog is shown", f"Folder (twice): {name}", PRE)
    drv = open_drive(case, page)
    try:
        drive_create_folder(case, drv, name)
        drive_new_folder_dialog(case, drv)
        case.fill(drv.name_input, name, "folder name field")
        case.click(drv.dialog_primary_button, "'Create' button")
        handled = wait_for_content(drv.dialog_error.filter(has_text="already exists"), timeout=15000)
        page.wait_for_timeout(2500)  # the stray dialog appears with the response, not instantly
        system_error = drv.system_error_dialog.count()
        texts = drv.dialog_texts()
        ok = handled and system_error == 0
        case.check("Only the 'already exists' message is shown - no 'System error' dialog", ok,
                   expected="0 System error dialogs", actual=f"{system_error} System error dialog(s); dialogs={texts}")
        finish(case, result, ok, "The duplicate was refused without a stray System error.",
               f"APPLICATION DEFECT: a 'System error' dialog was shown alongside the handled duplicate message "
               f"(handled message shown={handled}; dialogs: {texts}).")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_16_invalid_characters_in_folder_name_are_refused(page, result):
    name = uid("bad") + "<>:"
    case = mk(page, "WorkspaceDrive_16", FEATURE, "A folder name with forbidden characters is refused",
              "A name containing any of \\ / : * ? \" < > | must be refused with a 'contains invalid characters' "
              "message and create nothing.",
              "1. Open New folder\n2. Enter a name containing < > :\n3. Click Create\n4. Verify the message and "
              "that nothing was created", f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        drive_new_folder_dialog(case, drv)
        case.fill(drv.name_input, name, "folder name field")
        case.click(drv.dialog_primary_button, "'Create' button")
        error = wait_for_content(drv.dialog_error.filter(has_text=INVALID_MSG), timeout=15000)
        text = drv.dialog_error.first.inner_text().strip()
        drv.close_all_dialogs()
        drv.goto()
        made = drv.rows_containing(name[:28]).count()
        ok = error and made == 0
        case.check("Invalid-characters message shown and nothing created", ok,
                   expected="'...contains invalid characters...', 0 folders", actual=f"'{text[:90]}', {made} folders")
        finish(case, result, ok, "The invalid folder name was refused.",
               f"Invalid-name handling wrong: message='{text}', folders created={made}.")
    finally:
        drv.delete_all_matching(name[:28])


@pytest.mark.regression
def test_workspacedrive_17_allowed_special_characters_are_stored_intact(page, result):
    key = uid("special")
    name = key + " &()' ñ中"
    case = mk(page, "WorkspaceDrive_17", FEATURE, "Allowed special characters in a folder name are stored intact",
              "Spaces, &, parentheses, an apostrophe, accents and CJK characters are permitted in names and must be "
              "saved and shown exactly as typed.",
              "1. Create a folder with the special-character name\n2. Re-open Drive\n3. Verify the exact name",
              f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        drv.goto()
        stored = [n for n in drv.names() if n.startswith(key)]
        ok = created and stored == [name]
        case.check("Stored name equals the typed name", ok, expected=[name], actual=stored, locator=drv.row(name))
        finish(case, result, ok, "The special-character folder name was stored exactly.",
               f"Stored name(s) {stored} differ from '{name}' (created={created}).")
    finally:
        drv.delete_all_matching(key)


@pytest.mark.regression
def test_workspacedrive_18_selecting_a_folder_offers_folder_actions(page, result):
    name = uid("select")
    case = mk(page, "WorkspaceDrive_18", FEATURE, "Selecting a folder swaps the toolbar to folder actions",
              "With a folder selected the toolbar must offer Download, Cut, Copy, Delete and Rename, must NOT offer "
              "'Manage Tags' (files only), and must hide 'New folder' until the selection is cleared.",
              "1. Create a folder (it is auto-selected)\n2. Verify the selection toolbar\n"
              "3. Clear selection and verify 'New folder' is back", f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        drive_select(case, drv, name)
        wait_for_content(drv.tool("Rename"), timeout=10000)
        tools = drv.toolbar_titles()
        good = all(t in tools for t in SELECTION_TOOLBAR) and "Manage Tags" not in tools and "New folder" not in tools
        case.check("Folder actions are offered, without Manage Tags or New folder", good,
                   expected=f"{SELECTION_TOOLBAR}, no Manage Tags/New folder", actual=str(tools))
        drive_clear_selection(case, drv)
        back = wait_for_content(drv.tool("New folder"), timeout=10000)
        ok = created and good and back
        case.check("'New folder' is back after clearing the selection", back, expected="visible", actual=back)
        finish(case, result, ok, "The toolbar followed the folder selection.",
               f"Toolbar wrong: selected={tools}, New folder back={back}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.smoke
def test_workspacedrive_19_rename_folder_updates_grid_tree_and_persists(page, result):
    name = uid("rename")
    new = name + "_renamed"
    case = mk(page, "WorkspaceDrive_19", FEATURE, "Renaming a folder updates the grid and tree and persists",
              "Rename > new name > Save must replace the old name in the listing and the tree, and survive a reload.",
              "1. Create a folder\n2. Rename it\n3. Verify the grid and tree\n4. Re-open Drive and verify again",
              f"Folder: {name} -> {new}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        renamed = drive_rename(case, drv, name, new)
        old_gone = drv.wait_row_gone(name, 10000)
        in_tree = new in drv.tree_text()
        case.check("New name is listed and in the tree; the old name is gone", renamed and old_gone and in_tree,
                   expected="renamed", actual=f"new listed={renamed}, old gone={old_gone}, in tree={in_tree}",
                   locator=drv.row(new))
        drv.goto()
        persisted = drv.wait_row(new) and drv.row(name).count() == 0
        ok = created and renamed and old_gone and in_tree and persisted
        case.check("Rename persisted after reload", persisted, expected="persisted", actual=persisted)
        finish(case, result, ok, f"Folder renamed to '{new}'.",
               f"Rename failed: new listed={renamed}, old gone={old_gone}, in tree={in_tree}, persisted={persisted}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_20_rename_to_empty_name_is_refused(page, result):
    name = uid("renempty")
    case = mk(page, "WorkspaceDrive_20", FEATURE, "Renaming to an empty name is refused",
              "The Rename dialog must be pre-filled with the current name; clearing it and clicking Save must show "
              "'The file or folder name cannot be empty.' and leave the folder's name unchanged.",
              "1. Create a folder\n2. Rename > clear the name > Save\n3. Verify the error and the unchanged name",
              f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        drive_select(case, drv, name)
        case.click(drv.tool("Rename"), "'Rename' toolbar button")
        wait_for_content(drv.name_input, timeout=15000)
        drv.wait_name_prefilled(name)
        prefilled = drv.name_input.input_value()
        case.fill(drv.name_input, "", "new name field")
        case.click(drv.dialog_primary_button, "'Save' button")
        error = wait_for_content(drv.dialog_error.filter(has_text="cannot be empty"), timeout=10000)
        drv.close_all_dialogs()
        drv.goto()
        still = drv.row(name).count() == 1
        ok = created and prefilled == name and error and still
        case.check("Dialog was pre-filled, the empty name was refused and the folder kept its name", ok,
                   expected=f"prefilled '{name}', error, unchanged",
                   actual=f"prefilled='{prefilled}', error={error}, still named={still}")
        finish(case, result, ok, "Renaming to an empty name was refused.",
               f"Empty rename wrong: prefilled='{prefilled}', error={error}, still named={still}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_21_delete_folder_asks_and_no_keeps_it(page, result):
    name = uid("delno")
    case = mk(page, "WorkspaceDrive_21", FEATURE, "Delete asks for confirmation and 'No' keeps the folder",
              "Delete must open 'Delete Folder - Are you sure you want to delete this folder?' with Yes / No; "
              "'No' must leave the folder in place.",
              "1. Create a folder\n2. Select it and click Delete\n3. Verify the dialog\n4. Click No\n"
              "5. Verify the folder is still listed", f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        text = drive_delete(case, drv, name, confirm=False)
        asked = "Delete Folder" in text and "Are you sure you want to delete this folder?" in text
        still = drv.row(name).count() == 1
        ok = created and asked and still
        case.check("Confirmation was shown and 'No' kept the folder", ok,
                   expected="Delete Folder | Are you sure you want to delete this folder?; folder kept",
                   actual=f"'{text}'; still listed={still}", locator=drv.row(name))
        finish(case, result, ok, "Delete asked for confirmation and 'No' kept the folder.",
               f"Delete/No wrong: dialog='{text}', still listed={still}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.smoke
def test_workspacedrive_22_delete_folder_removes_it_permanently(page, result):
    name = uid("delete")
    case = mk(page, "WorkspaceDrive_22", FEATURE, "Confirming Delete removes the folder permanently",
              "Delete > Yes must remove the folder from the grid and the tree, restore the item count, and it must "
              "stay gone after a reload.",
              "1. Record the item count\n2. Create a folder\n3. Delete it and confirm\n4. Verify grid, tree and "
              "count\n5. Re-open Drive and verify it is still gone", f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        before = len(drv.names())
        created = drive_create_folder(case, drv, name)
        drive_delete(case, drv, name, confirm=True)
        gone = drv.wait_row_gone(name)
        out_of_tree = name not in drv.tree_text()
        case.check("Folder left the grid and the tree", gone and out_of_tree, expected="gone",
                   actual=f"gone={gone}, out of tree={out_of_tree}")
        drv.goto()
        after = len(drv.names())
        ok = created and gone and out_of_tree and drv.row(name).count() == 0 and after == before
        case.check("Still gone after reload and the count is back", drv.row(name).count() == 0 and after == before,
                   expected=f"{before} items", actual=f"{after} items")
        finish(case, result, ok, "The folder was deleted permanently.",
               f"Delete failed: gone={gone}, out of tree={out_of_tree}, items {before}->{after}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_23_open_folder_shows_breadcrumb_and_empty_state(page, result):
    name = uid("open")
    case = mk(page, "WorkspaceDrive_23", FEATURE, "Opening a new folder shows its breadcrumb and the empty state",
              "Double-clicking a folder must open it: the breadcrumb becomes 'My Drive > <folder>', a new folder "
              "shows 'This folder is empty', and clicking 'My Drive' in the breadcrumb returns to the root.",
              "1. Create a folder\n2. Double-click it\n3. Verify the breadcrumb and empty state\n"
              "4. Click 'My Drive' in the breadcrumb and verify the root", f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        opened = drive_open_folder(case, drv, name)
        empty = wait_for_content(drv.empty_state.filter(has_text="This folder is empty"), timeout=10000)
        crumbs = drv.crumbs()
        case.check("Breadcrumb shows the folder and it is empty", opened and empty and crumbs == ["My Drive", name],
                   expected=f"['My Drive', '{name}'], empty", actual=f"{crumbs}, empty={empty}",
                   locator=drv.breadcrumbs.last)
        case.click(drv.breadcrumbs.first, "'My Drive' breadcrumb")
        back = drv.wait_row(name)
        ok = created and opened and empty and crumbs == ["My Drive", name] and back and drv.crumbs() == ["My Drive"]
        case.check("Breadcrumb returned to the root", back and drv.crumbs() == ["My Drive"], expected="['My Drive']",
                   actual=str(drv.crumbs()))
        finish(case, result, ok, "The folder opened, was empty, and the breadcrumb led back to the root.",
               f"Open-folder wrong: opened={opened}, empty={empty}, crumbs={crumbs}, back={back}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_24_drive_reopens_in_last_visited_folder(page, result):
    name = uid("memory")
    case = mk(page, "WorkspaceDrive_24", FEATURE, "Drive reopens in the last visited folder",
              "Confirmed live behaviour: Drive remembers where the user was. After opening a folder and reloading "
              "the page, the breadcrumb must still show that folder (not the root).",
              "1. Create and open a folder\n2. Reload the page\n3. Verify the breadcrumb still shows the folder",
              f"Folder: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        opened = drive_open_folder(case, drv, name)
        case.action("Reloading the page", kind="navigate")
        page.reload(wait_until="domcontentloaded")
        wait_for_content(drv.tree, timeout=30000)
        waited = 0
        while waited < 15000 and drv.crumbs() != ["My Drive", name]:
            page.wait_for_timeout(250)
            waited += 250
        crumbs = drv.crumbs()
        ok = created and opened and crumbs == ["My Drive", name]
        case.check("After reload Drive is still inside the folder", ok, expected=f"['My Drive', '{name}']",
                   actual=str(crumbs), locator=drv.breadcrumbs.last)
        finish(case, result, ok, "Drive reopened in the last visited folder.",
               f"After reload the breadcrumb was {crumbs}.")
    finally:
        drv.delete_all_matching(name)


@pytest.mark.regression
def test_workspacedrive_25_nested_folder_is_deleted_with_its_parent(page, result):
    name = uid("parent")
    child = uid("child")
    case = mk(page, "WorkspaceDrive_25", FEATURE, "A nested folder is created inside its parent and deleted with it",
              "A folder created inside another must be listed only inside the parent (not at the root), and "
              "deleting the parent must remove it too.",
              "1. Create a parent folder and open it\n2. Create a child folder inside\n3. Verify the child is "
              "inside and not at the root\n4. Delete the parent\n5. Search for the child - verify it is gone",
              f"Parent: {name}; Child: {child}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        drive_open_folder(case, drv, name)
        nested = drive_create_folder(case, drv, child)
        inside = drv.names() == [child]
        case.action("Returning to the My Drive root", kind="navigate")
        drv.goto()
        at_root = drv.row(child).count()
        case.check("Child exists inside the parent only", nested and inside and at_root == 0,
                   expected="inside parent, not at root", actual=f"nested={nested}, inside={inside}, at root={at_root}")
        drive_delete(case, drv, name, confirm=True)
        drv.wait_row_gone(name)
        found = len([n for n in drive_search(case, drv, child) if n == child])
        ok = created and nested and inside and at_root == 0 and found == 0
        case.check("Child is gone after deleting the parent", found == 0, expected=0, actual=found)
        finish(case, result, ok, "The nested folder lived inside its parent and was deleted with it.",
               f"Nested-folder wrong: nested={nested}, inside={inside}, at root={at_root}, found after delete={found}.")
    finally:
        drv.delete_all_matching(child)
        drv.delete_all_matching(name)


@pytest.mark.smoke
def test_workspacedrive_26_upload_file_into_own_folder(page, result, tmp_path):
    name = uid("upload")
    fname = name + ".png"
    case = mk(page, "WorkspaceDrive_26", FEATURE, "Uploading a file lists it in the folder",
              "Uploading a small PNG into a folder must list it there as a file with a modified date, and it must "
              "still be there after re-opening the folder.",
              "1. Create a folder and open it\n2. Upload a 1x1 PNG\n3. Verify the file row\n"
              "4. Re-open Drive, open the folder and verify again", f"File: {fname} (70 bytes, generated by the test)",
              PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        drive_open_folder(case, drv, name)
        uploaded = drive_upload(case, drv, make_png(tmp_path, fname))
        is_file = uploaded and drv.row(fname).first.locator(".e-fe-folder").count() == 0
        dated = uploaded and len(drv.row(fname).first.locator("td").last.inner_text().strip()) > 5
        case.check("File is listed as a file with a date", uploaded and is_file and dated, expected="listed",
                   actual=f"listed={uploaded}, file icon={is_file}, dated={dated}", locator=drv.row(fname))
        drv.goto()
        drive_open_folder(case, drv, name)
        persisted = drv.wait_row(fname)
        ok = created and uploaded and is_file and dated and persisted and drv.names() == [fname]
        case.check("File is still in the folder after re-opening", persisted, expected="listed", actual=drv.names())
        finish(case, result, ok, f"'{fname}' was uploaded and persisted.",
               f"Upload failed: listed={uploaded}, file={is_file}, dated={dated}, persisted={persisted}.")
    finally:
        drv.delete_all_matching(name)


def _folder_with_file(case, drv, tmp_path, tag):
    """Create an own folder, open it and upload one PNG. Returns (folder, file)."""
    name = uid(tag)
    fname = name + ".png"
    drive_create_folder(case, drv, name)
    drive_open_folder(case, drv, name)
    drive_upload(case, drv, make_png(tmp_path, fname))
    return name, fname


@pytest.mark.regression
def test_workspacedrive_27_selecting_a_file_offers_manage_tags(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_27", FEATURE, "Selecting a file offers the file actions including Manage Tags",
              "With a file selected the toolbar must offer Download, Cut, Copy, Delete, Rename and Manage Tags "
              "(tags exist for files only).",
              "1. Create a folder and upload a file\n2. Select the file\n3. Verify the toolbar", "-", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "filesel")
        drive_select(case, drv, fname)
        wait_for_content(drv.tool("Manage Tags"), timeout=10000)
        tools = drv.toolbar_titles()
        ok = all(t in tools for t in SELECTION_TOOLBAR + ["Manage Tags"])
        case.check("File actions including Manage Tags are offered", ok,
                   expected=str(SELECTION_TOOLBAR + ["Manage Tags"]), actual=str(tools))
        finish(case, result, ok, "File selection offered the file actions.", f"File toolbar was {tools}.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_28_rename_file_keeps_it_in_the_folder(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_28", FEATURE, "Renaming a file replaces its name in the folder",
              "Renaming an uploaded file must show the new name, drop the old one, and keep exactly one file in the "
              "folder.",
              "1. Create a folder and upload a file\n2. Rename the file\n3. Verify the folder's content", "-", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "frename")
        new = fname.replace(".png", "_renamed.png")
        renamed = drive_rename(case, drv, fname, new)
        drv.wait_row_gone(fname, 10000)
        names = drv.names()
        ok = renamed and names == [new]
        case.check("Folder contains only the renamed file", ok, expected=[new], actual=names, locator=drv.row(new))
        finish(case, result, ok, f"File renamed to '{new}'.", f"After rename the folder contained {names}.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_29_details_show_type_size_and_location(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_29", FEATURE, "Details show the file's type, size, location and modified date",
              "The Details dialog for an uploaded file must be titled with its name and list Type, Size, a Location "
              "of 'My Drive/<folder>/<file>' (or its folder) and a Modified date.",
              "1. Create a folder and upload a file\n2. Select the file and click Details\n3. Verify the dialog\n"
              "4. Click OK", "-", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "details")
        drive_select(case, drv, fname)
        case.click(drv.tool("Details"), "'Details' toolbar button")
        shown = wait_for_content(drv.details_dialog, timeout=10000)
        text = drv.details_dialog.first.inner_text().replace("\n", " | ").replace("\t", " ") if shown else ""
        good = shown and fname in text and all(k in text for k in ("Type", "Size", "Location", "Modified")) \
            and f"My Drive/{folder}" in text
        case.check("Details name the file and show Type, Size, Location and Modified", good,
                   expected=f"{fname}; Type/Size/Location My Drive/{folder}/Modified", actual=text,
                   locator=drv.details_dialog)
        case.click(drv.dialog_button("OK"), "'OK' button")
        closed = drv.wait_no_dialog(10000)
        ok = good and closed
        finish(case, result, ok, "Details showed the file's properties.", f"Details dialog was: '{text}' (closed={closed}).")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_30_download_returns_the_uploaded_file(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_30", FEATURE, "Download returns the uploaded file",
              "Downloading an uploaded file must produce a download with the same file name and the same bytes that "
              "were uploaded.",
              "1. Create a folder and upload a file\n2. Select it and click Download\n"
              "3. Verify the downloaded name and content", "-", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "download")
        drive_select(case, drv, fname)
        got, same = "", False
        try:
            with page.expect_download(timeout=30000) as dl:
                case.click(drv.tool("Download"), "'Download' toolbar button")
            got = dl.value.suggested_filename
            target = tmp_path / ("dl_" + got)
            dl.value.save_as(str(target))
            same = target.read_bytes() == (tmp_path / fname).read_bytes()
        except Exception as exc:
            got = f"<no download: {str(exc)[:80]}>"
        ok = got == fname and same
        case.check("Downloaded file has the same name and bytes", ok, expected=f"{fname}, identical bytes",
                   actual=f"{got}, identical={same}")
        finish(case, result, ok, f"Download returned '{got}' unchanged.",
               f"Download wrong: name='{got}', identical bytes={same}.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_31_add_tag_saves_it_to_the_tags_column(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_31", FEATURE, "A tag added in Manage Tags is saved to the TAGS column",
              "Manage Tags must start empty ('0 / 10 tags', Add and Save disabled). Typing a tag enables Add; adding "
              "it shows the tag lower-cased with '1 / 10 tags'; Save must close the dialog and show the tag in the "
              "file's TAGS column, also after re-opening the folder.",
              "1. Create a folder and upload a file\n2. Select it > Manage Tags - verify the empty state\n"
              "3. Type a tag and click Add\n4. Save\n5. Verify the TAGS column, then re-open and verify again",
              "Tag typed: WorkspaceQA_Tag (stored lower-case)", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "tags")
        drive_select(case, drv, fname)
        case.click(drv.tool("Manage Tags"), "'Manage Tags' toolbar button")
        wait_for_content(drv.tags_input, timeout=10000)
        start = (drv.tags_counter.inner_text().strip(), drv.tags_add_button.is_disabled(),
                 drv.tags_save_button.is_disabled())
        case.check("Dialog starts empty with Add and Save disabled", start == ("0 / 10 tags", True, True),
                   expected="('0 / 10 tags', True, True)", actual=str(start), locator=drv.tags_counter)
        case.fill(drv.tags_input, "WorkspaceQA_Tag", "tag input")
        case.click(drv.tags_add_button, "'Add' button")
        chips = drv.tags_chip_list.inner_text().strip()
        counter = drv.tags_counter.inner_text().strip()
        case.check("Tag is listed lower-cased and the counter reads 1 / 10", chips == "workspaceqa_tag" and
                   counter == "1 / 10 tags", expected="workspaceqa_tag, 1 / 10 tags", actual=f"{chips}, {counter}")
        case.click(drv.tags_save_button, "'Save' button")
        try:
            drv.tags_modal.first.wait_for(state="hidden", timeout=15000)
        except Exception:
            pass
        wait_for_content(drv.row(fname).filter(has_text="workspaceqa_tag"), timeout=15000)
        shown = drv.row_tags(fname)
        drv.goto()
        drive_open_folder(case, drv, folder)
        drv.wait_row(fname)
        persisted = drv.row_tags(fname)
        ok = start == ("0 / 10 tags", True, True) and chips == "workspaceqa_tag" and counter == "1 / 10 tags" \
            and shown == "workspaceqa_tag" and persisted == "workspaceqa_tag"
        case.check("TAGS column shows the tag, also after re-opening", shown == persisted == "workspaceqa_tag",
                   expected="workspaceqa_tag", actual=f"now '{shown}', after reopen '{persisted}'",
                   locator=drv.row(fname))
        finish(case, result, ok, "The tag was saved to the file.",
               f"Tagging wrong: start={start}, chips='{chips}', counter='{counter}', column='{shown}'/'{persisted}'.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_32_cancelling_manage_tags_discards_the_tag(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_32", FEATURE, "Cancelling Manage Tags discards an added tag",
              "Adding a tag and clicking Cancel (instead of Save) must leave the file without tags.",
              "1. Create a folder and upload a file\n2. Manage Tags > add a tag > Cancel\n"
              "3. Verify the TAGS column is empty", "Tag typed: WorkspaceQA_discard", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "tagcancel")
        drive_select(case, drv, fname)
        case.click(drv.tool("Manage Tags"), "'Manage Tags' toolbar button")
        wait_for_content(drv.tags_input, timeout=10000)
        case.fill(drv.tags_input, "WorkspaceQA_discard", "tag input")
        case.click(drv.tags_add_button, "'Add' button")
        added = "workspaceqa_discard" in drv.tags_chip_list.inner_text()
        case.click(drv.tags_cancel_button, "'Cancel' button")
        try:
            drv.tags_modal.first.wait_for(state="hidden", timeout=10000)
        except Exception:
            pass
        drv.goto()
        drive_open_folder(case, drv, folder)
        drv.wait_row(fname)
        tags = drv.row_tags(fname)
        ok = added and tags == ""
        case.check("File has no tags after Cancel", ok, expected="''", actual=f"added in dialog={added}, column='{tags}'",
                   locator=drv.row(fname))
        finish(case, result, ok, "Cancel discarded the tag.", f"After Cancel the TAGS column was '{tags}'.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_33_uploading_a_duplicate_file_never_creates_a_second_copy(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_33", FEATURE, "Uploading a same-named file never silently creates a second copy",
              "Uploading a file whose name already exists in the folder must not produce a second copy unasked. "
              "RC / Live build: a 'File Already Exists' dialog names the file and offers Keep both / Replace / "
              "Skip, and Skip leaves exactly one file. Staging build: no dialog is shown - the upload completes and "
              "the folder still holds exactly one file.",
              "1. Create a folder and upload a file\n2. Upload the same file again\n3a. If 'File Already Exists' "
              "is shown: verify its three choices and click Skip\n3b. Otherwise: wait for the upload to finish\n"
              "4. Re-open the folder and verify exactly one file", "-", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "dupfile")
        case.action("Uploading the same file a second time", kind="type")
        drv.upload_input.set_input_files(str(tmp_path / fname))
        asked = wait_for_content(drv.file_exists_title, timeout=25000)
        if asked:
            text = drv.file_exists_dialog.last.inner_text().replace("\n", " | ")
            options = all(o in text for o in ("Keep both", "Replace", "Skip")) and fname in text
            case.check("'File Already Exists' names the file and offers the three choices", options,
                       expected="Keep both | Replace | Skip", actual=text, locator=drv.file_exists_title)
            # The stray "System error" modal (the defect asserted by WorkspaceDrive_15)
            # opens on top and blocks these buttons; dismiss it the way a user must.
            if wait_for_content(drv.system_error_dialog, timeout=4000):
                case.click(drv.system_error_ok.first, "'OK' on the stray System error dialog")
            case.click(drv.file_exists_dialog.last.locator("button").filter(has_text="Skip").first, "'Skip' button")
            handled = options
            how = "asked (Keep both / Replace / Skip) and Skip was chosen"
        else:
            page.wait_for_timeout(8000)  # no prompt on this build: let the second upload finish
            handled = True
            how = "not asked on this build; the upload completed"
            case.check("No prompt on this build - the second upload completed", True, expected="upload finished",
                       actual=str(drv.dialog_texts()))
        drv.close_all_dialogs()
        drv.goto()
        drive_open_folder(case, drv, folder)
        drv.wait_row(fname)
        names = drv.names()
        ok = handled and names == [fname]
        case.check("Exactly one file is in the folder", names == [fname], expected=[fname], actual=names,
                   locator=drv.row(fname))
        finish(case, result, ok, f"Duplicate upload was {how}; exactly one file remains.",
               f"Duplicate upload wrong ({how}): files in the folder = {names}.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_34_delete_file_no_keeps_yes_removes(page, result, tmp_path):
    case = mk(page, "WorkspaceDrive_34", FEATURE, "Deleting a file: 'No' keeps it, 'Yes' removes it",
              "Delete on a file must ask 'Delete File - Are you sure you want to delete this file?'. 'No' keeps the "
              "file; 'Yes' removes it and the folder shows its empty state, also after re-opening.",
              "1. Create a folder and upload a file\n2. Delete > No - verify it stays\n3. Delete > Yes - verify it "
              "is gone\n4. Re-open the folder and verify it is empty", "-", PRE)
    drv = open_drive(case, page)
    folder = "WorkspaceQA_"
    try:
        folder, fname = _folder_with_file(case, drv, tmp_path, "fdelete")
        text = drive_delete(case, drv, fname, confirm=False)
        kept = drv.row(fname).count() == 1
        case.check("Dialog asks about the file and 'No' keeps it",
                   "Delete File" in text and "delete this file?" in text and kept,
                   expected="Delete File | Are you sure you want to delete this file?; kept",
                   actual=f"'{text}'; kept={kept}")
        drive_delete(case, drv, fname, confirm=True)
        gone = drv.wait_row_gone(fname)
        drv.goto()
        drive_open_folder(case, drv, folder)
        empty = wait_for_content(drv.empty_state, timeout=10000) and drv.names() == []
        ok = "Delete File" in text and kept and gone and empty
        case.check("'Yes' removed the file permanently", gone and empty, expected="folder empty",
                   actual=f"gone={gone}, folder empty={empty}")
        finish(case, result, ok, "The file was kept on 'No' and removed on 'Yes'.",
               f"File delete wrong: dialog='{text}', kept on No={kept}, gone on Yes={gone}, empty after={empty}.")
    finally:
        drv.delete_all_matching(folder)


@pytest.mark.regression
def test_workspacedrive_35_created_folder_is_found_by_search(page, result):
    name = uid("search")
    case = mk(page, "WorkspaceDrive_35", FEATURE, "A created folder is found by the Drive search",
              "Typing the new folder's unique name into 'Search My Drive' must list exactly that folder.",
              "1. Create a folder\n2. Search files > its name > Search\n"
              "3. Verify exactly that folder is listed", f"Search term: {name}", PRE)
    drv = open_drive(case, page)
    try:
        created = drive_create_folder(case, drv, name)
        names = drive_search(case, drv, name)
        ok = created and names == [name]
        case.check("Search lists exactly the created folder", ok, expected=[name], actual=names, locator=drv.row(name))
        finish(case, result, ok, "Search returned exactly the created folder.", f"Search returned {names}.")
    finally:
        drv.delete_all_matching(name)
