"""Protect the Chromium trigger for MM-110 data that the pilot renders."""

from ast import ImportFrom, parse, walk
from fnmatch import fnmatchcase
from pathlib import Path
from unittest import TestCase

from yaml import BaseLoader, load


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/f01-browser.yml"
BANK_ROOT = "sistema-maestro/docs/mm110/"


class BrowserWorkflowTrigger(TestCase):
    def test_browser_job_has_margin_for_full_suite_and_setup(self):
        workflow = load(WORKFLOW.read_text(encoding="utf-8"), Loader=BaseLoader)
        self.assertEqual(30, int(workflow["jobs"]["chromium"]["timeout-minutes"]))
        steps = workflow["jobs"]["chromium"]["steps"]
        self.assertTrue(any("mm110_acceptance_receipts.py run --suite browser" in step.get("run", "") for step in steps))
        self.assertTrue(any(step.get("name") == "Preserve exact executed browser receipts" for step in steps))

    def test_imported_geometry_and_function_fixtures_trigger_chromium(self):
        paths = load(WORKFLOW.read_text(encoding="utf-8"), Loader=BaseLoader)["on"]["pull_request"]["paths"]
        browser_fixtures = {
            "test_m5_organizers_browser.py": {"test_mm110_m5_oracle", "test_mm110_m5_route"},
            "test_m6_organizers_browser.py": {"test_mm110_m6_route"},
        }
        for consumer, fixtures in browser_fixtures.items():
            source = (ROOT / "sistema-maestro/pilot" / consumer).read_text(encoding="utf-8")
            imported = {node.module for node in walk(parse(source)) if isinstance(node, ImportFrom)}
            self.assertTrue(fixtures <= imported, consumer)
            for module in sorted(fixtures):
                path = f"sistema-maestro/tests/{module}.py"
                with self.subTest(consumer=consumer, fixture=path):
                    self.assertTrue((ROOT / path).is_file())
                    self.assertTrue(any(fnmatchcase(path, pattern) for pattern in paths), path)
        for contract_only in ("test_mm110_closure_inventory.py", "test_mm110_m5_geometry_format.py"):
            path = f"sistema-maestro/tests/{contract_only}"
            self.assertFalse(any(fnmatchcase(path, pattern) for pattern in paths), path)

    def test_data_paths_from_mm110_pull_requests_trigger_browser(self):
        paths = load(WORKFLOW.read_text(encoding="utf-8"), Loader=BaseLoader)["on"]["pull_request"]["paths"]
        previously_missed = {
            196: ("MM110_M2_RECOVERY.json",),
            198: ("MM110_M4_F22_BANK.json", "MM110_M4_F25_BANK.json", "MM110_M4_F27_BANK.json"),
            199: ("MM110_M5_BANK.json",),
            200: ("MM110_M6_BANK.json", "MM110_M7_BANK.json"),
            201: ("MM110_M8_BANK.json", "MM110_M9_BANK.json"),
        }
        for pr, names in previously_missed.items():
            for name in names:
                with self.subTest(pr=pr, bank=name):
                    bank = BANK_ROOT + name
                    self.assertTrue((ROOT / bank).is_file())
                    self.assertTrue(any(fnmatchcase(bank, pattern) for pattern in paths), paths)

    def test_loaded_family_banks_trigger_chromium_when_they_are_the_only_change(self):
        paths = load(WORKFLOW.read_text(encoding="utf-8"), Loader=BaseLoader)["on"]["pull_request"]["paths"]
        modules = {2: range(8, 14), 3: range(14, 22), 4: range(22, 29)}
        for module, families in modules.items():
            for family in families:
                bank = BANK_ROOT + f"MM110_M{module}_F{family:02d}_BANK.json"
                with self.subTest(bank=bank):
                    self.assertTrue((ROOT / bank).is_file())
                    self.assertTrue(any(fnmatchcase(bank, pattern) for pattern in paths), bank)

    def test_preserve_existing_trigger_scope_and_non_ui_negative_controls(self):
        workflow = load(WORKFLOW.read_text(encoding="utf-8"), Loader=BaseLoader)
        paths = workflow["on"]["pull_request"]["paths"]
        for existing in (BANK_ROOT + "MM110_M1_BANK.json", "sistema-maestro/pilot/mm110_m8.html",
                         "sistema-maestro/scripts/mm110_m8_store.py", ".github/workflows/f01-browser.yml"):
            with self.subTest(existing=existing):
                self.assertTrue(any(fnmatchcase(existing, pattern) for pattern in paths))
        for unrelated in (BANK_ROOT + "MM110_M8_DISENO_PROPUESTO.md",
                          BANK_ROOT + "MM110_M2_DISENO_PROPUESTO.md",
                          BANK_ROOT + "MM110_M3_PROFUNDIDAD.json",
                          "sistema-maestro/stem/v2/PROMPT_MAESTRO.md", "README.md"):
            with self.subTest(unrelated=unrelated):
                self.assertFalse(any(fnmatchcase(unrelated, pattern) for pattern in paths))
