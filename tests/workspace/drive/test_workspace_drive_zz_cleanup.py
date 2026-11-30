"""Runs last in the Drive module (file name sorts after the others): proves
no `WorkspaceQA_` folder or file was left at the My Drive root by any test,
and removes any that were. Everything the Drive tests upload lives inside
such a folder, so removing the folder removes it all."""
import pytest

from tests.workspace._flows import QA_PREFIX, finish, mk, open_drive

FEATURE = "Workspace Drive"


@pytest.mark.smoke
@pytest.mark.regression
def test_workspacedrive_99_no_test_items_left_behind(page, result):
    case = mk(page, "WorkspaceDrive_99", FEATURE, "No WorkspaceQA_ folder or file is left behind in Drive",
              "After the Drive tests, the My Drive root must contain no item carrying the WorkspaceQA_ prefix. Any "
              "that are found are deleted and reported as a failure of this check.",
              "1. Open Drive at the My Drive root\n2. List items containing 'WorkspaceQA_'\n3. Delete any found\n"
              "4. Verify none remain", f"Prefix: {QA_PREFIX}")
    drv = open_drive(case, page)
    found = [n for n in drv.names() if QA_PREFIX in n]
    case.check("No leftover test item before cleanup", not found, expected="0", actual=f"{len(found)}: {found}",
               locator=drv.file_manager)
    removed = drv.delete_all_matching(QA_PREFIX) if found else 0
    drv.goto()
    remaining = [n for n in drv.names() if QA_PREFIX in n]
    ok = not found and not remaining
    case.check("No test item remains", not remaining, expected=0, actual=len(remaining))
    finish(case, result, ok, "No test folders or files were left behind.",
           f"{len(found)} test item(s) had been left behind: {found}; removed {removed}, remaining {remaining}.")
