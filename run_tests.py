"""Single entry point for the QA_Automation suite.

    python run_tests.py                     # everything (Final Suite)
    python run_tests.py --feature Login      # one feature only
    python run_tests.py --feature Dashboard
    python run_tests.py --test LOGIN_04      # one Test Case ID
    python run_tests.py --smoke              # smoke suite only
    python run_tests.py --regression         # regression suite only
    python run_tests.py --headed             # visible browser (overrides .env)
    python run_tests.py --headless           # headless (overrides .env)
    python run_tests.py --keep               # do not clean previous runtime data first

The HTML report and per-feature Excel files are (re)generated at the end of
every run; the terminal prints the final report path.
"""
import argparse
import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

# Parent module -> main feature -> subfeature/page -> test cases, mirrored
# physically: tests/wta/<feature>/, pages/wta/<feature>_page.py,
# test_data/WTA/<Feature>/. "login" and "dashboard" sit OUTSIDE the "wta"
# parent module - they're the pre-product/platform shell (auth, the
# post-login landing page's product picker), not part of the World Tax
# Analyzer product itself. Future parent modules (e.g. a "tpa" module for
# Transfer Pricing Analyzer) would get their own tests/<module>/,
# pages/<module>/, test_data/<MODULE>/ siblings of "wta" here, following
# the exact same pattern - see AGENT.md.
WTA_FEATURE_PATHS = {
    "information": "tests/wta/information",
    "pillar2": "tests/wta/pillar2",
    "news": "tests/wta/news",
    "forms": "tests/wta/forms",
    "regulations": "tests/wta/regulations",
    "treaties": "tests/wta/treaties",
    "tools": "tests/wta/tools",
    "calculator": "tests/wta/calculator",
}

# RegBriefings: a parent module sibling of WTA (see AGENT.md > "Parent
# module structure") - its own pages/regbriefings/, tests/regbriefings/
# <feature>/, test_data/REGBRIEFINGS/<Feature>/, same shape as WTA_FEATURE_PATHS.
REGBRIEFINGS_FEATURE_PATHS = {
    "mybriefs": "tests/regbriefings/mybriefs",
    "worldtaxbrief": "tests/regbriefings/worldtaxbrief",
    "transferpricingbrief": "tests/regbriefings/transferpricingbrief",
    "taxtreatybrief": "tests/regbriefings/taxtreatybrief",
    "archive": "tests/regbriefings/archive",
    "preferences": "tests/regbriefings/preferences",
}

# TPA (Transfer Pricing Analyzer): a parent module sibling of WTA/RegBriefings
# (see AGENT.md > "Parent module structure") - pages/tpa/, tests/tpa/
# <feature>/, test_data/TPA/<Feature>/, same shape as the other two.
TPA_FEATURE_PATHS = {
    "tpahome": "tests/tpa/home",
    "nationalrules": "tests/tpa/nationalrules",
    "internationalguidelines": "tests/tpa/internationalguidelines",
    "tpanews": "tests/tpa/news",
    "tpaforms": "tests/tpa/forms",
    "tparegulations": "tests/tpa/regulations",
    "caselaw": "tests/tpa/caselaw",
    "tpatreaties": "tests/tpa/treaties",
    "tpacommentary": "tests/tpa/commentary",
    "tpatools": "tests/tpa/tools",
    "tpabeps": "tests/tpa/beps",  # both BEPS sub-features at once
    "bepsquestionnaire": "tests/tpa/beps/test_tpa_beps_questionnaire.py",
    "bepsmapper": "tests/tpa/beps/test_tpa_beps_mapper.py",
}
# BEPS Questionnaire/Mapper are the newest TPA sub-features, added
# additively above without touching any existing TPA_FEATURE_PATHS entry.

# Workspace: a parent module sibling of WTA/RegBriefings/TPA (see
# CLAUDE.md > "Parent module structure") - pages/workspace/, tests/
# workspace/<feature>/, test_data/Workspace/<Feature>/, same shape as the
# other three. Dashboard, Entities, Calendar, TP Documenter and Drive are
# automated. Drive lives in the sidebar's "..." overflow menu together with
# P2 Simulator and TRM, which exist but were not requested and are not
# automated.
#
# "dashboard" is already taken by the platform-level execution dashboard
# (tests/dashboard/ - a different thing entirely, the live HEADLESS=false
# run dashboard, not this product's own Workspace > Dashboard page), so
# this product's own Dashboard sub-feature uses the non-colliding key
# "workspacedashboard" instead.
WORKSPACE_FEATURE_PATHS = {
    "workspacedashboard": "tests/workspace/workspacedashboard",
    "entities": "tests/workspace/entities",
    "calendar": "tests/workspace/calendar",
    "tpdocumenter": "tests/workspace/tpdocumenter",  # Workspace > TP Documenter
    "drive": "tests/workspace/drive",  # Workspace > Drive (the "..." sidebar menu)
}

FEATURE_PATHS = {
    "login": "tests/login",
    "dashboard": "tests/dashboard",
    "wta": "tests/wta",  # every WTA feature at once - the parent module
    "regbriefings": "tests/regbriefings",  # every RegBriefings feature at once - the parent module
    "tpa": "tests/tpa",  # every TPA feature at once - the parent module
    "workspace": "tests/workspace",  # every Workspace feature at once - the parent module
    **WTA_FEATURE_PATHS,
    **REGBRIEFINGS_FEATURE_PATHS,
    **TPA_FEATURE_PATHS,
    **WORKSPACE_FEATURE_PATHS,
}


def main():
    parser = argparse.ArgumentParser(description="Run the QA_Automation Playwright suite.")
    parser.add_argument("--feature", help="Run one feature only, e.g. --feature Login")
    parser.add_argument("--test", help="Run one Test Case ID, e.g. --test LOGIN_04")
    parser.add_argument("--smoke", action="store_true", help="Run only @pytest.mark.smoke tests")
    parser.add_argument("--regression", action="store_true", help="Run only @pytest.mark.regression tests")
    parser.add_argument("--headed", action="store_true", help="Force a visible browser")
    parser.add_argument("--headless", action="store_true", help="Force headless")
    parser.add_argument("--keep", action="store_true", help="Keep previous run's screenshots/logs/report")
    args, extra = parser.parse_known_args()

    if not args.keep:
        from utils.cleanup import clean_runtime
        clean_runtime()

    if args.headed:
        os.environ["HEADLESS"] = "false"
    if args.headless:
        os.environ["HEADLESS"] = "true"

    pytest_args = ["-v", "--color=yes"]

    if args.test:
        pytest_args += ["-k", args.test.strip().lower()]
        print("Running single test case: %s" % args.test)
    elif args.feature:
        key = args.feature.strip().lower()
        module = FEATURE_PATHS.get(key)
        if not module:
            print("Unknown feature '%s'. Known features: %s" % (args.feature, ", ".join(FEATURE_PATHS)))
            return 2
        pytest_args.append(module)
        print("Running feature: %s" % args.feature)
    else:
        pytest_args.append("tests")
        print("Running the FULL SUITE: %s" % ", ".join(FEATURE_PATHS))

    if args.smoke:
        pytest_args += ["-m", "smoke"]
    elif args.regression:
        pytest_args += ["-m", "regression"]

    pytest_args += extra
    print("=" * 60)
    print("QA AUTOMATION - PLAYWRIGHT + PYTEST")
    print("=" * 60)
    return pytest.main(pytest_args)


if __name__ == "__main__":
    sys.exit(main())
