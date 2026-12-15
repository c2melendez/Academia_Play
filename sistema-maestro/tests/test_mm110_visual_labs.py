"""Check live visual catalogue and teacher projection without new evaluation authority."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_visual_labs import LAB_MODULES,live_visual_page,adapt_visual_lab
from mm110_pilot_page import render_pilot_page
import test_mm110_course as course_fixture

class VisualCatalogue(unittest.TestCase):
    def test_bounded_catalogue_and_native_adapters(self):
        count=0
        for m,(lo,hi) in LAB_MODULES.items():
            source=render_pilot_page(f"mm110_m{m}.html").decode("utf8")
            index=live_visual_page("geometria" if m==5 else "funciones")
            for i in range(lo,hi+1):
                slug=f"m{m}-f{i:02}"
                self.assertIn(("/laboratorio-visual/"+slug).encode(),index)
                live=live_visual_page(slug).decode("utf8")
                teacher=adapt_visual_lab(source,m,f"F{i:02}",teacher=True)
                self.assertIn('family="F'+f"{i:02}"+'"',live)
                self.assertIn('async function api(){throw Error("Solo laboratorio formativo;',live)
                self.assertIn('async function api(){throw Error("Solo laboratorio docente;',teacher)
                self.assertIn('#controls,#question{display:none!important}',teacher)
                self.assertNotIn('await api("session",{});await refresh()',live)
                self.assertIn('sin crédito de dominio',live)
                self.assertIn('data-lab-authority="FORMATIVE_ONLY_NO_CREDIT"',live)
                self.assertIn('<title>UNI · Laboratorio visual F'+f"{i:02}"+'</title>',live)
                self.assertIn('id="bridge-link" href="/puentes#F'+f"{i:02}"+'"',live)
                count+=1
        self.assertEqual(39,count)
        for bad in ("m5-f36","m8-f51","m9-f68","m4-f22","../m5-f29","m5-f29?x=1"):
            self.assertIsNone(live_visual_page(bad))

class VisualHttp(unittest.TestCase):
    setUp=course_fixture.CourseTests.setUp
    req=course_fixture.CourseTests.req
    def test_visual_no_credit_and_active_boundary(self):
        self.req("/api/mm110/session",{},201)
        before=self.req("/api/mm110/status")
        for path in ("geometria","funciones","m5-f29","m6-f36","m7-f44","m8-f52","m9-f60"):
            with self.opener.open(self.url+"/laboratorio-visual/"+path) as r:
                self.assertEqual(200,r.status)
                self.assertEqual(self.url+"/laboratorio-visual/"+path,r.geturl())
                body=r.read()
                self.assertIn(b"Laboratorio",body)
                self.assertIn(b'data-lab-authority="FORMATIVE_ONLY_NO_CREDIT"',body)
        self.req("/laboratorio-visual/m5-f36",expected=404)
        self.assertEqual(before,self.req("/api/mm110/status"))
        token=next(c.value for c in self.jar if c.name=="mm110")
        u=self.server.course.m2.learner_for_token(token)
        self.server.course.f01.start_exam_set(u)
        with self.opener.open(self.url+"/laboratorio-visual/m5-f29") as r:
            self.assertEqual(self.url+"/",r.geturl())
