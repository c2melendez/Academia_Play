import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_pilot_page import render_pilot_page,MARKER

class SharedPilotPageTests(unittest.TestCase):
    def test_both_pilots_load_same_renderer(self):
        for name in ("mm110_f01.html","mm110_m1.html"):
            html=render_pilot_page(name).decode()
            self.assertEqual(html.count("function renderStemAreaGrid("),1)
            self.assertNotIn(MARKER,html)
    def test_f01_reuses_structured_expression_composer(self):
        f01=render_pilot_page("mm110_f01.html").decode()
        self.assertEqual(f01.count("function serialize(row,level=0,allowEmpty=false)"),1)
        self.assertIn("data-natural-revision",f01)
        self.assertIn("uni-focus-answer",f01)
        self.assertNotIn("function serialize(row,level=0,allowEmpty=false)",render_pilot_page("mm110_m1.html").decode())
    def test_reject_unknown_template(self):
        with self.assertRaises(ValueError):
            render_pilot_page("../continuity.json")
