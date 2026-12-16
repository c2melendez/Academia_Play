"""Real Chromium and axe checks for the local formative M1 pilot."""
import json
import os
import sys
import threading
import tempfile
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m1_http import Server
from mm110_m1_store import Store

CASES=(
    ("F02",1,3,"m1-f02-c-3",["2"],2),
    ("F03",2,3,"m1-f03-c-3",["3x^2-7x+10"],2),
    ("F04",0,2,"m1-f04-c-3",["2x^2+7x-15"],2),
    ("F05",1,2,"m1-f05-c-3",["4x^2-12x+9"],2),
    ("F06",2,3,"m1-f06-c-3",["2x+1","x+3"],2),
    ("F07",0,2,"m1-f07-c-4",["x^2+1","2"],0),
)

class BrowserM1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.server=Server(("127.0.0.1",0),Store(Path(tmp.name)/"m1.sqlite"))
        thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        thread.start()
        def stop():
            cls.server.shutdown()
            cls.server.server_close()
            thread.join(timeout=5)
        cls.addClassCleanup(stop)
        cls.pw=sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser=cls.pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)
        cls.url="http://127.0.0.1:"+str(cls.server.server_port)

    def setUp(self):
        self.context=self.browser.new_context(viewport={"width":390,"height":844})
        self.addCleanup(self.context.close)
        self.page=self.context.new_page()
        self.errors=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.goto(self.url)
        expect(self.page.locator("#review-title")).to_contain_text("F02")
        expect(self.page.locator("#activity")).to_be_enabled()

    def tearDown(self):
        self.assertEqual([],self.errors)

    def family(self,f):
        self.page.locator('button[data-family="'+f+'"]').click()
        expect(self.page.locator("#review-title")).to_contain_text(f)
        expect(self.page.locator("#activity")).to_be_enabled()
        expect(self.page.locator("#worked")).to_be_hidden()
        expect(self.page.locator("#activity option")).to_have_count({"F02":10,"F03":7,"F04":7,"F05":8,"F06":13,"F07":12}[f])

    def predict(self,key,count):
        self.page.locator('input[name="prediction-choice"]').nth(key).check()
        self.page.locator("#prediction button").click()
        expect(self.page.locator("#review-feedback")).to_contain_text("Correcto.")
        expect(self.page.locator("#rows tr")).to_have_count(1)
        for i in range(2,count+1):
            self.page.locator("#next-step").click()
            expect(self.page.locator("#rows tr")).to_have_count(i)
        expect(self.page.locator("#next-step")).to_be_disabled()

    def submit(self,item,answers,reason):
        self.page.locator("#activity").select_option(item)
        for i,answer in enumerate(answers):
            self.page.locator("#ans"+str(i)).fill(answer)
        self.page.locator('input[name="reason"]').nth(reason).check()
        self.page.locator("#assessment button").click()
        expect(self.page.locator("#result")).to_be_visible()
        expect(self.page.locator("#assessment button")).to_be_enabled()

    def audit(self,state):
        self.page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
        result=self.page.evaluate("""async () => await axe.run(document, {
            runOnly: {type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}
        })""")
        violations=[v["id"] for v in result["violations"]]
        print("M1_AXE "+json.dumps({"state":state,"passes":len(result["passes"]),
              "incomplete":[v["id"] for v in result["incomplete"]],"violations":violations}),flush=True)
        self.assertGreater(len(result["passes"]),0)
        self.assertEqual([],violations)

    def test_fourth_exam_form_classification_and_content(self):
        from mm110_m1_activities import INDEX
        token=next(c["value"] for c in self.context.cookies() if c["name"]=="m1")
        learner=self.server.store.learner_for_token(token)
        self.assertIsNotNone(learner)
        for _ in range(3):
            exam=self.server.store.start_exam(learner)
            for item in exam["items"]:
                raw=INDEX[item["id"]]
                key=item["choices"].index(raw["choices"][raw["correct_reason"]])
                self.assertEqual(self.server.store.submit(learner,item["attempt_id"],raw["expected"],key),{"status":"RECORDED"})
            self.server.store.finish_exam(learner,exam["exam_id"])
        self.page.locator("#start-exam").click()
        expect(self.page.locator("#exam-prompt")).to_contain_text("1/(x+5)")
        answers=[(["no"],"Se comprueba la forma de la expresión y si está definida para todos los reales."),
                 (["-7x+13"],"Se cambia el signo de cada término del sustraendo."),
                 (["x^3-7x+6"],"Se suman todos los productos parciales de grado dos con sus signos."),
                 (["27x^3+54x^2+36x+8"],"De las elecciones de dos términos de grado uno y uno constante en los tres factores."),
                 (["6","-3x^4+5x^2-7"],"Se calcula el MCD de 18, 30 y 42; los cocientes no comparten divisor entero mayor que 1."),
                 (["4x^2-12x","0"],"La evaluación del dividendo en la raíz del divisor debe coincidir con el residuo; el factor exige residuo nulo.")]
        for n,(values,reason) in enumerate(answers,1):
            if n==5:
                expect(self.page.get_by_label("Factor numérico")).to_be_visible()
                expect(self.page.get_by_label("Polinomio reducido")).to_be_visible()
            for i,value in enumerate(values):
                self.page.locator("#exam-ans"+str(i)).fill(value)
            self.page.get_by_text(reason,exact=True).click()
            self.page.locator("#exam-form button").click()
            expect(self.page.locator("#exam-count")).to_contain_text(str(n)+" de 6")
            expect(self.page.locator("#exam-review")).to_be_hidden()
        self.page.locator("#finish-exam").click()
        expect(self.page.locator("#exam-score")).to_contain_text("6 de 6")
        self.audit("fourth-exam-finished")

    def test_six_families_end_to_end(self):
        for f,key,count,item,answers,reason in CASES:
            with self.subTest(family=f):
                self.family(f)
                self.predict(key,count)
                self.submit(item,answers,reason)
                expect(self.page.locator("#result")).to_contain_text("Correcto.")
                expect(self.page.locator("#result")).to_be_focused()
                print("MM110_FOCUS_RETURN "+f,flush=True)
                self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                self.audit(f+"-worked-and-assessed")

    def test_shared_area_grid_reveals_only_after_prediction(self):
        self.family("F05")
        grid=self.page.locator("#m1-area")
        expect(grid).to_be_hidden()
        expect(grid.locator("[data-area-cell]")).to_have_count(0)
        self.page.locator('input[name="prediction-choice"]').nth(1).check()
        self.page.locator("#prediction button").click()
        expect(grid).to_be_visible()
        expect(grid.locator("[data-area-cell]")).to_have_count(4)
        expect(grid.locator('[data-revealed="true"]')).to_have_count(2)
        expect(grid.locator('[data-revealed="false"]').first).to_have_text("")
        self.page.locator("#next-step").click()
        expect(grid.locator('[data-revealed="true"]')).to_have_count(4)
        expect(grid).to_contain_text("x²")
        expect(grid.locator('[data-revealed="true"]').last).to_have_text("4")
        expect(self.page.locator("#rows tr")).to_have_count(2)
        self.audit("F05-shared-area-grid")
        self.family("F04")
        expect(grid).to_be_hidden()
        expect(grid.locator("[data-area-cell]")).to_have_count(0)
        # Signed products use the same renderer, not a geometric area.
        self.page.locator('input[name="prediction-choice"]').nth(0).check()
        self.page.locator("#prediction button").click()
        expect(grid).to_be_visible()
        expect(grid.locator('[data-stem-representation="symbolic-products"]')).to_have_count(1)
        expect(self.page.locator("#m1-area-caption")).to_contain_text("No representa áreas ni longitudes negativas")
        expect(grid.locator('[data-revealed="true"]')).to_have_count(2)
        expect(grid.locator('[data-revealed="false"]').first).to_have_text("")
        expect(self.page.locator("#rows tr")).to_have_count(1)
        self.page.locator("#next-step").click()
        expect(grid.locator('[data-revealed="true"]')).to_have_count(4)
        expect(grid).to_contain_text("−3x")
        expect(grid).to_contain_text("−12")
        expect(self.page.locator("#rows tr")).to_have_count(2)
        expect(self.page.locator("#next-step")).to_be_disabled()
        self.audit("F04-symbolic-products")
        self.family("F05")
        expect(grid).to_be_hidden()
        self.predict(1,2)
        expect(grid.locator('[data-stem-representation="area"]')).to_have_count(1)
        expect(self.page.locator("#m1-area-caption")).to_contain_text("x positivo")
        self.family("F03")
        self.predict(2,3)
        expect(grid).to_be_hidden()

    def test_rejected_answer_and_reason(self):
        self.family("F04")
        self.submit("m1-f04-c-3",["(2x-3)(x+5)"],2)
        expect(self.page.locator("#result")).to_contain_text("debes desarrollar")
        self.submit("m1-f04-c-3",["2x^2+7x-15"],0)
        expect(self.page.locator("#result")).to_contain_text("revisa el fundamento")
        self.submit("m1-f04-c-3",["2x^2+7x-15"],2)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")

    def test_api_boundary(self):
        result=self.page.evaluate("""async () => {
          const catalog=await (await fetch('/api/m1/catalog')).json();
          const review=await (await fetch('/api/m1/review/F02')).json();
          const post=async (path,body)=>fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
          const forbidden=await post('/api/m1/assess',{item_id:'m1-f02-e-6',answer:null,reason_choice:2});
          const formative=await (await post('/api/m1/assess',{item_id:'m1-f02-c-3',answer:2,reason_choice:2})).json();
          return {catalog,review,forbidden:forbidden.status,formative};
        }""")
        self.assertEqual(len(result["catalog"]["items"]),57)
        self.assertTrue(all(i["stage"]!="E" and "expected" not in i and "correct_reason" not in i for i in result["catalog"]["items"]))
        self.assertNotIn("rows",result["review"])
        self.assertNotIn("correct",result["review"])
        self.assertEqual(result["forbidden"],403)
        self.assertTrue(result["formative"]["accepted"])
        self.assertTrue(result["formative"]["assisted"])
        self.assertFalse(result["formative"]["eligible_evidence"])

    def test_keyboard_and_initial_accessibility(self):
        self.audit("initial-mobile")
        self.page.locator('button[data-family="F07"]').focus()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#review-title")).to_contain_text("F07")
        expect(self.page.locator("#activity")).to_be_enabled()
        expect(self.page.locator("#review-title")).to_be_focused()
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))

    def test_persistent_progress(self):
        self.family("F04")
        self.submit("m1-f04-c-3",["2x^2+7x-15"],2)
        expect(self.page.locator("#progress")).to_contain_text("1 de 57")
        self.page.reload()
        expect(self.page.locator("#progress")).to_contain_text("1 de 57")
        other=self.browser.new_context()
        self.addCleanup(other.close)
        page=other.new_page()
        page.goto(self.url)
        expect(page.locator("#progress")).to_contain_text("0 de 57")

    def test_exam_reload_and_deferred_review(self):
        self.page.locator("#start-exam").click()
        expect(self.page.locator("#exam-count")).to_contain_text("0 de 6")
        expect(self.page.locator("#review")).to_be_hidden()
        expect(self.page.locator("#practice")).to_be_hidden()
        expect(self.page.locator("#finish-exam")).to_be_hidden()
        self.assertEqual(self.page.evaluate("async () => (await fetch('/api/m1/review/F02')).status"),403)
        degree=self.page.locator("#exam-ans0")
        degree.fill("17")
        self.page.get_by_label("Se reduce primero y se busca el mayor exponente con coeficiente no nulo, si existe.",exact=True).check()
        degree.press("Enter")
        expect(self.page.locator("#exam-status")).to_contain_text("entre 0 y 16")
        expect(degree).to_be_focused()
        expect(degree).to_have_value("17")
        expect(degree).to_have_attribute("aria-invalid","true")
        expect(degree).to_have_attribute("aria-describedby","exam-status")
        expect(self.page.locator("#exam-count")).to_contain_text("0 de 6")
        self.page.locator("#exam-undefined").check()
        expect(degree).not_to_have_attribute("aria-invalid","true")
        self.page.locator("#exam-form button").click()
        expect(self.page.locator("#exam-count")).to_contain_text("1 de 6")
        expect(self.page.locator("#exam-review")).to_be_hidden()
        self.page.reload()
        expect(self.page.locator("#exam-count")).to_contain_text("1 de 6")
        self.audit("exam-active-recovered")
        polynomial=self.page.locator("#exam-ans0")
        polynomial.fill("1/0")
        self.page.get_by_label("Se combinan los coeficientes de cada potencia y se omiten los que resultan nulos.",exact=True).check()
        with self.page.expect_response(lambda r:r.url.endswith("/api/m1/submit")) as rejected:
            polynomial.press("Enter")
        self.assertEqual("INVALID_INPUT",rejected.value.json()["status"])
        expect(polynomial).to_be_focused()
        expect(polynomial).to_have_value("1/0")
        expect(polynomial).to_have_attribute("aria-invalid","true")
        expect(self.page.locator("#exam-status")).to_contain_text("denominador distinto de cero")
        expect(self.page.locator("#exam-count")).to_contain_text("1 de 6")
        expect(self.page.locator("#exam-review")).to_be_hidden()
        for n,(answers,reason) in enumerate([
            (["2x-2"],"Se combinan los coeficientes de cada potencia y se omiten los que resultan nulos."),
            (["3x^2-10x-8"],"Se suman los productos parciales de grado uno conservando sus signos."),
            (["9x^2+12x+4"],"Del doble producto de los términos del binomio."),
            (["x-3","x^2+3x+9"],"La diferencia de cubos"),
            (["2x^2-x+1","-6"],"Dividendo = divisor por cociente más residuo, con grado del residuo menor")
        ],2):
            for i,answer in enumerate(answers):
                self.page.locator("#exam-ans"+str(i)).fill(answer)
            self.page.get_by_label(reason,exact=True).check()
            self.page.locator("#exam-form button").click()
            expect(self.page.locator("#exam-count")).to_contain_text(str(n)+" de 6")
            expect(self.page.locator("#exam-review")).to_be_hidden()
        expect(self.page.locator("#finish-exam")).to_be_visible()
        self.page.reload()
        expect(self.page.locator("#finish-exam")).to_be_visible()
        expect(self.page.locator("#exam-title")).to_be_focused()
        self.page.keyboard.press("Tab")
        expect(self.page.locator("#finish-exam")).to_be_focused()
        self.page.keyboard.press("Enter")
        expect(self.page.locator("#exam-score")).to_be_focused()
        expect(self.page.locator("#exam-score")).to_contain_text("6 de 6")
        print("MM110_EXAM_FOCUS M1",flush=True)
        expect(self.page.locator("#exam-reviews li")).to_have_count(6)
        self.audit("exam-finished")
        self.page.locator("#back-study").click()
        expect(self.page.locator("#review")).to_be_visible()
        self.page.locator("#start-exam").click()
        expect(self.page.locator("#exam-count")).to_contain_text("0 de 6")
        expect(self.page.locator("#exam-prompt")).to_contain_text("3x^3-3x^3+7")

    def test_guided_route_in_browser(self):
        self.family("F03")
        self.page.locator("#practice-mode").select_option("guided")
        expect(self.page.locator("#guided-status")).to_contain_text("Etapa A")
        for item,answer,key,next_stage in [
            ("m1-f03-a-1","5x^2",0,"Etapa B"),
            ("m1-f03-b-2","3x^2+3x-5",1,"Etapa C"),
            ("m1-f03-c-3","3x^2-7x+10",2,"Etapa C"),
            ("m1-f03-c-4","6x-1",0,"Etapa T"),
            ("m1-f03-t-5","4x^2+5x-8",1,"Ruta completada"),
        ]:
            self.page.locator("#activity").select_option(item)
            self.page.locator("#ans0").fill(answer)
            self.page.locator('input[name="reason"]').nth(key).check()
            self.page.locator("#assessment button").click()
            expect(self.page.locator("#guided-status")).to_contain_text(next_stage)
        expect(self.page.locator("#assessment")).to_be_hidden()
        self.page.reload()
        self.family("F03")
        self.page.locator("#practice-mode").select_option("guided")
        expect(self.page.locator("#guided-status")).to_contain_text("Ruta completada: 5 de 5")
        self.audit("guided-complete")

    def test_reserved_autonomous_browser_resume_and_transfer(self):
        self.family("F03")
        self.page.locator("#practice-mode").select_option("guided")
        for item,answer,key in [
            ("m1-f03-a-1","5x^2",0),("m1-f03-b-2","3x^2+3x-5",1),
            ("m1-f03-c-3","3x^2-7x+10",2),("m1-f03-c-4","6x-1",0),
            ("m1-f03-t-5","4x^2+5x-8",1),
        ]:
            self.page.locator("#activity").select_option(item)
            self.page.locator("#ans0").fill(answer)
            self.page.locator('input[name="reason"]').nth(key).check()
            self.page.locator("#assessment button").click()
            expect(self.page.locator("#assessment button")).to_be_enabled()
        expect(self.page.locator("#start-reserved")).to_be_visible()
        self.page.locator("#start-reserved").click()
        expect(self.page.locator("#reserved")).to_be_visible()
        self.assertEqual(self.page.evaluate("async () => (await fetch('/api/m1/review/F03')).status"),403)
        first=self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()")
        self.assertNotIn("expected",first)
        self.assertNotIn("correct_reason",first)
        self.page.reload()
        expect(self.page.locator("#reserved")).to_be_visible()
        self.assertEqual(first,self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()"))
        self.audit("reserved-active-resumed")
        from mm110_m1_activities import RESERVED_INDEX
        for n,(answer,key) in enumerate([("2x^3+5x^2+6",2),("-x^3+3x^2+5",1),("5x^2+6x+5",0)],1):
            current=self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()")
            self.page.locator("#reserved-ans0").fill(answer)
            choice=RESERVED_INDEX[current["id"]]["choices"][key]
            self.page.get_by_label(choice,exact=True).check()
            self.page.locator("#reserved-form button").click()
            expect(self.page.locator("#reserved-status")).to_contain_text(str(n)+" de 3")
            if n<3:
                self.page.locator("#reserved-next").click()
                expect(self.page.locator("#reserved-form")).to_be_visible()
        expect(self.page.locator("#reserved-status")).to_contain_text("dominio local estimado")
        expect(self.page.locator("#reserved-next")).to_be_hidden()
        self.audit("reserved-complete")
        self.page.locator("#reserved-back").click()
        expect(self.page.locator("#review")).to_be_visible()

    def run_full_autonomous_family(self, family, numeric_fallback=False):
        # Reuse the independently authored mathematical fixtures; never use the
        # bank's expected field to choose an answer in this browser test.
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
        from test_mm110_m1_bank import CASES as BANK_CASES
        from test_mm110_m1_reserved import FIXTURES
        from mm110_m1_activities import RESERVED_INDEX
        self.family(family)
        self.page.locator("#practice-mode").select_option("guided")
        for stage,n,key in [("a",1,0),("b",2,1),("c",3,2),("c",4,0),("t",5,1)]:
            item_id=f"m1-{family.lower()}-{stage}-{n}"
            answer=next(a for i,a,_ in BANK_CASES if i==item_id)
            self.page.locator("#activity").select_option(item_id)
            values=answer if isinstance(answer,list) else [answer]
            for i,value in enumerate(values):
                if value is None:
                    self.page.locator("#undefined-degree").check()
                else:
                    self.page.locator("#ans"+str(i)).fill(str(value))
            self.page.locator('input[name="reason"]').nth(key).check()
            self.page.locator("#assessment button").click()
            expect(self.page.locator("#assessment button")).to_be_enabled()
        expect(self.page.locator("#start-reserved")).to_be_visible()
        self.page.locator("#start-reserved").click()
        expect(self.page.locator("#reserved")).to_be_visible()
        if numeric_fallback:
            self.assertEqual(family,"F06")
            for idx in (0,1):
                current=self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()")
                self.assertEqual(current["id"],f"m1-f06-reserve-c1-{idx+1}")
                _,wrong,key=FIXTURES[family][idx]
                for i,value in enumerate(wrong):
                    self.page.locator("#reserved-ans"+str(i)).fill(value)
                self.page.get_by_label(RESERVED_INDEX[current["id"]]["choices"][key],exact=True).check()
                self.page.locator("#reserved-form button").click()
                expect(self.page.locator("#reserved-status")).to_contain_text("0 de 3")
                self.page.locator("#reserved-next").click()
                expect(self.page.locator("#reserved-form")).to_be_visible()
        for count,index in enumerate((0,2,4),1):
            current=self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()")
            self.assertEqual(current["family"],family)
            self.assertNotIn("expected",current)
            expect(self.page.locator("#review")).to_be_hidden()
            expect(self.page.locator("#practice")).to_be_hidden()
            expect(self.page.locator("#reserved-reasoning")).to_have_text(current["reasoning_prompt"])
            for token in {
                "m1-f03-reserve-c1-1":["desaparece"],
                "m1-f04-reserve-c1-1":["cúbico es positivo"],
                "m1-f04-reserve-c2-1":["-14x"],
                "m1-f05-reserve-c1-1":["-8x"],
                "m1-f05-reserve-c2-1":["3 y 3"],
                "m1-f06-reserve-c1-1":["5x","x+3"],
                "m1-f06-reserve-c1-3":["12"],
                "m1-f06-reserve-c2-1":["9x","2x"],
                "m1-f07-reserve-c1-1":["x=-1"],
            }.get(current["id"],[]):
                expect(self.page.locator("#reserved-form fieldset")).not_to_contain_text(token)
            answer,_,key=FIXTURES[family][index]
            if family=="F02":
                expected_id=("c1-1","c2-1","t-1")[count-1]
                self.assertEqual(current["id"],"m1-f02-reserve-"+expected_id)
                expect(self.page.locator("#reserved-answer")).not_to_contain_text("polinomio cero")
                expect(self.page.locator("#reserved-choices")).not_to_contain_text("-6x")
                if count==3:
                    field=self.page.locator("#reserved-ans0")
                    field.fill("2.5")
                    reason=self.page.get_by_label(RESERVED_INDEX[current["id"]]["choices"][key],exact=True)
                    reason.check()
                    self.page.locator("#reserved-form button").click()
                    expect(field).to_have_attribute("aria-invalid","true")
                    expect(field).to_be_focused()
                    expect(reason).to_be_checked()
                    expect(self.page.locator("#review")).to_be_hidden()
                    self.assertEqual(current,self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()"))
                    self.page.reload()
                    expect(self.page.locator("#reserved-form")).to_be_visible()
                    expect(self.page.locator("#review")).to_be_hidden()
                    expect(self.page.locator("#practice")).to_be_hidden()
                    self.assertEqual(current,self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()"))

            if numeric_fallback and count==1:
                self.assertEqual(current['id'],'m1-f06-reserve-c1-3')
                expect(self.page.get_by_label('Factor numérico',exact=True)).to_be_visible()
                answer,key=['12','-2x^3+3x^2-5'],1
            for i,value in enumerate(answer if isinstance(answer,list) else [answer]):
                if value is None:
                    self.page.locator("#reserved-undefined").check()
                else:
                    self.page.locator("#reserved-ans"+str(i)).fill(str(value))
            self.page.get_by_label(RESERVED_INDEX[current["id"]]["choices"][key],exact=True).check()
            self.page.locator("#reserved-form button").click()
            expect(self.page.locator("#reserved-status")).to_contain_text(str(count)+" de 3")
            if count<3:
                self.page.locator("#reserved-next").click()
                expect(self.page.locator("#reserved-form")).to_be_visible()
        expect(self.page.locator("#reserved-status")).to_contain_text("dominio local estimado")
        expect(self.page.locator("#reserved-status")).to_contain_text("Subhabilidades del banco autónomo observadas:")
        expect(self.page.locator("#reserved-status")).to_contain_text("Sin evidencia autónoma todavía:")
        self.audit(family+"-reserved-complete")
        self.page.locator("#reserved-back").click()
        expect(self.page.locator("#review-title")).to_contain_text(family)
        expect(self.page.locator("#guided-status")).to_contain_text("Evidencia autónoma C1, C2 y T recogida")

    def test_complementary_coverage_browser_resume(self):
        self.run_full_autonomous_family("F06")
        expect(self.page.locator("#start-coverage")).to_be_visible()
        self.page.locator("#start-coverage").click()
        expect(self.page.locator("#reserved-status")).to_contain_text("no modifica el dominio")
        active=self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()")
        self.assertEqual(active["id"],"m1-f06-reserve-c1-2")
        self.assertTrue(active["coverage_only"])
        self.assertNotIn("expected",active)
        self.page.reload()
        expect(self.page.locator("#reserved-form")).to_be_visible()
        self.assertEqual(active,self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()"))
        self.audit("coverage-active")
        from mm110_m1_activities import RESERVED_INDEX
        self.page.locator("#reserved-ans0").fill("3x-5")
        self.page.locator("#reserved-ans1").fill("3x+5")
        self.page.get_by_label(RESERVED_INDEX[active["id"]]["choices"][2],exact=True).check()
        self.page.locator("#reserved-form button").click()
        expect(self.page.locator("#reserved-status")).to_contain_text("4 de 9")
        expect(self.page.locator("#reserved-status")).to_contain_text("dominio local estimado")
        expect(self.page.locator("#reserved-next")).to_be_visible()
        self.audit("coverage-recorded")
        self.page.locator("#reserved-next").click()
        expect(self.page.locator("#reserved-form")).to_be_visible()
        next_item=self.page.evaluate("async () => await (await fetch('/api/m1/reserved/active')).json()")
        self.assertNotEqual(active["id"],next_item["id"])
        self.assertTrue(next_item["coverage_only"])

    def test_reserved_f02(self):
        self.run_full_autonomous_family("F02")
        print("MM110_F02_DEPTH reduced degree, linear coefficient and constant difference; unaided retry after reload",flush=True)

    def test_reserved_f04(self):
        self.run_full_autonomous_family("F04")

    def test_reserved_f05(self):
        self.run_full_autonomous_family("F05")

    def test_reserved_f06(self):
        self.run_full_autonomous_family("F06")

    def test_reserved_f06_numeric_fallback(self):
        self.run_full_autonomous_family('F06',numeric_fallback=True)

    def test_reserved_f07(self):
        self.run_full_autonomous_family("F07")

    def test_supplemental_polynomial_classification_and_remainder(self):
        self.family("F02")
        self.submit("m1-f02-b-class-hole",["sí"],2)
        expect(self.page.locator("#result")).to_contain_text("Revisa el procedimiento")
        self.submit("m1-f02-b-class-hole",["no"],2)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        expect(self.page.locator("#result")).to_contain_text("no está definida en cero")
        self.family("F07")
        self.submit("m1-f07-c-remainder-value",["2x+5","6"],0)
        expect(self.page.locator("#result")).to_contain_text("P(2)=6")
        self.submit("m1-f07-c-factor-zero",["x^2-2x","0"],1)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        self.audit("F07-factor-theorem")
        self.page.locator("#practice-mode").select_option("guided")
        expect(self.page.locator("#activity option")).to_have_count(1)

    def test_factor_identity_supplemental_practice(self):
        self.family("F06")
        self.submit("m1-f06-c-perfect-square",["3x-5","3x+5"],0)
        expect(self.page.locator("#result")).to_contain_text("Revisa el procedimiento")
        self.submit("m1-f06-c-perfect-square",["3x+5","3x+5"],0)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        self.submit("m1-f06-c-sum-cubes",["2x+5","4x^2-10x+25"],1)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        self.submit("m1-f06-c-difference-cubes",["3x-4","9x^2+12x+16"],2)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        self.audit("F06-factor-identities")

    def test_synthetic_organizer_and_numeric_factor(self):
        self.family("F06")
        self.submit("m1-f06-c-content-positive",["3","4x^2+6x+10"],0)
        expect(self.page.locator("#result")).to_contain_text("Revisa el procedimiento")
        self.submit("m1-f06-c-content-positive",["6","2x^2+3x+5"],0)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        self.family("F07")
        self.page.locator("#synthetic-toggle").click()
        expect(self.page.locator("#review-title")).to_contain_text("División sintética")
        self.predict(1,4)
        expect(self.page.locator("#rows tr").last).to_contain_text("9")
        self.audit("F07-synthetic")
        self.submit("m1-f07-c-synthetic-missing",["3x^2+6x+8","17"],0)
        expect(self.page.locator("#result")).to_contain_text("Correcto.")
        self.page.locator("#synthetic-toggle").click()
        expect(self.page.locator("#review-title")).to_contain_text("División polinómica")
        expect(self.page.locator("#worked")).to_be_hidden()

    def test_depth_factor_and_synthetic_construction(self):
        self.family("F06")
        page=self.page
        baseline=page.locator("#progress").inner_text()
        expect(page.locator("#factor-depth")).to_be_visible()
        expect(page.locator("#synthetic-depth")).to_be_hidden()
        for case,m,n,product in (("0",9,2,"(3x + 1)(2x + 3)"),("1",3,-4,"(3x − 2)(2x + 1)"),("2",-6,-6,"(2x − 3)(2x − 3)")):
            page.locator("#factor-case").select_option(case)
            page.locator("#factor-m").fill("0")
            page.locator("#factor-n").fill("0")
            page.locator("#factor-check").click()
            expect(page.locator("#factor-status")).to_contain_text("Revisa")
            expect(page.locator("#factor-work")).to_be_hidden()
            for first,second in ((m,n),(n,m)):
                page.locator("#factor-m").fill(str(first))
                page.locator("#factor-n").fill(str(second))
                page.locator("#factor-check").click()
                expect(page.locator("#factor-status")).to_contain_text("Correcto")
                expect(page.locator("#factor-steps tr")).to_have_count(4)
                self.assertTrue(page.locator("#factor-work").is_visible())
            page.locator("#factor-m").fill("")
            expect(page.locator("#factor-work")).to_be_hidden()
        page.locator("#factor-m").fill("-6")
        page.locator("#factor-n").fill("-6")
        page.locator("#factor-check").click()
        expect(page.locator("#factor-steps tr").nth(2).locator("td")).to_have_text("(2x − 3)(2x − 3)")
        self.audit("depth-factor")
        self.family("F07")
        expect(page.locator("#factor-depth")).to_be_hidden()
        expect(page.locator("#synthetic-depth")).to_be_visible()
        for case,values in (("0",[3,6,5,12]),("1",[2,-5,5,0]),("2",[2,3,-2,0])):
            page.locator("#synth-case").select_option(case)
            for i,value in enumerate(values):
                page.locator("#synth-value").fill(str(value+1))
                page.locator("#synth-check").click()
                expect(page.locator("#synth-status")).to_contain_text("Revisa")
                expect(page.locator("#synth-out-"+str(i))).to_have_text("Pendiente")
                page.locator("#synth-value").fill(str(value))
                page.locator("#synth-check").click()
                expect(page.locator("#synth-out-"+str(i))).to_have_text(str(value))
            expect(page.locator("#synth-result")).to_contain_text("residuo P(")
            expect(page.locator("#synth-result")).to_contain_text("El divisor es factor." if values[-1]==0 else "El divisor no es factor.")
            page.locator("#synth-reset").click()
            expect(page.locator("#synth-out-0")).to_have_text("Pendiente")
            expect(page.locator("#synth-result")).to_have_text("")
        expect(page.locator("#progress")).to_have_text(baseline)
        self.audit("depth-synthetic")
        self.page.locator("#start-exam").click()
        expect(page.locator("#factor-depth")).to_be_hidden()
        expect(page.locator("#synthetic-depth")).to_be_hidden()
        print("MM110_M1_DEPTH 3 trinomials 6 valid pair orders 12 exact synthetic cells 0 formative credits",flush=True)
