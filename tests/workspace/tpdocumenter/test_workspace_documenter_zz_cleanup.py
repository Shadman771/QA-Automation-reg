"""Runs last in the TP Documenter module (file name sorts after the
others): proves no `WorkspaceQA_` Local File project or Economic Research
project was left behind by any test, and removes any that were."""
import pytest

from tests.workspace._flows import QA_PREFIX, finish, mk, open_documenter

FEATURE = "Workspace TP Documenter"


@pytest.mark.smoke
@pytest.mark.regression
def test_workspacedocumenter_99_no_test_projects_left_behind(page, result):
    case = mk(page, "WorkspaceDocumenter_99", FEATURE, "No WorkspaceQA_ test project is left behind",
              "After the TP Documenter tests, neither the Local File list nor Economic Research may contain a "
              "project carrying the WorkspaceQA_ prefix. Any that are found are removed and reported as a failure "
              "of this check.",
              "1. Open the Local File list and collect WorkspaceQA_ projects\n"
              "2. Open Economic Research and collect WorkspaceQA_ projects\n3. Remove any found\n"
              "4. Verify none remain", f"Prefix: {QA_PREFIX}")
    doc = open_documenter(case, page)
    local = [r["name"] for r in doc.all_rows_info() if QA_PREFIX in r["name"]]
    case.action("Navigating to TP Documenter > Economic Research", kind="navigate")
    doc.goto_economic_research()
    research = [n for n in doc.er_card_names() if QA_PREFIX in n]
    found = local + research
    case.check("No leftover test project before cleanup", not found, expected="0",
               actual=f"Local File: {local}; Economic Research: {research}")
    removed = (doc.remove_all_matching(QA_PREFIX) if local else 0) + (doc.er_remove_all_matching(QA_PREFIX) if research else 0)
    doc.goto()
    left_local = doc.row(QA_PREFIX).count()
    doc.goto_economic_research()
    left_er = doc.er_card(QA_PREFIX).count()
    ok = not found and left_local == 0 and left_er == 0
    case.check("No test project remains", left_local == 0 and left_er == 0, expected=0,
               actual=f"Local File {left_local}, Economic Research {left_er}")
    finish(case, result, ok, "No test projects were left behind.",
           f"{len(found)} test project(s) had been left behind: {found}; removed {removed}; "
           f"remaining: Local File {left_local}, Economic Research {left_er}.")
