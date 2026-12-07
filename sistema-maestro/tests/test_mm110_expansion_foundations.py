"""Independent fixed witnesses and HTTP boundary for expansion foundations."""
import sys,unittest,tempfile,threading,json
from pathlib import Path
from urllib.request import Request,build_opener,HTTPCookieProcessor
from urllib.error import HTTPError
from http.cookiejar import CookieJar
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import mm110_expansion_foundations as e
from mm110_course_http import Server
# Independently derived values, never taken from expected().
ANSWERS={
"P19-C1-1":["8","-4","6","3","11","2"],"P19-C1-2":["9","7","5","9/5","7/5"],
"P19-C2-1":["-16","3","2","2"],"P19-C2-2":["0","-2","0","1"],
"P19-C3-1":["3","-2","-6","13"],"P19-C3-2":["4","2","1","1"],
"P19-S1-1":["4","12","3","2"],"P19-S1-2":["1","1","1"],
"P19-S2-1":["4","3","2"],"P19-S2-2":["2","2","1"],
"P19-S3-1":["25","-2","-2","3","3"],"P19-S3-2":["0","2","4","1"],
"P19-S4-1":["1","0","0","1"],"P19-S4-2":["1","0","0","1"]}
class ExpansionTests(unittest.TestCase):
    def test_exact_foundation_cases(self):
        catalog=e.catalog()
        self.assertEqual(7,len(catalog["families"]))
        self.assertEqual(set(ANSWERS),{c["id"] for c in catalog["cases"]})
        self.assertTrue(all(set(c)=={"id","family","title","prompt","fields"} for c in catalog["cases"]))
        for ident,answers in ANSWERS.items():
            with self.subTest(ident=ident):
                r=e.check(ident,answers)
                self.assertTrue(r["accepted"],r)
                self.assertFalse(r["eligible_evidence"])
                alternate=[str(e.Q(x)*2)+"/2" if "/" not in x else x for x in answers]
                self.assertTrue(e.check(ident,alternate)["accepted"])
                wrong=answers.copy();wrong[0]=str(e.Q(wrong[0])+1)
                r=e.check(ident,wrong)
                self.assertEqual("REVIEW",r["rows"][0]);self.assertFalse(r["accepted"])
                wrong[0]="1/0";self.assertEqual("FORMAT",e.check(ident,wrong)["rows"][0])
        with patch.object(e.subprocess,"run",side_effect=e.subprocess.TimeoutExpired("worker",3)):
            r=e.check("P19-C1-1",ANSWERS["P19-C1-1"])
            self.assertEqual("INCONCLUSIVE",r["status"]);self.assertFalse(r["eligible_evidence"])
        for bad in (["x"*33]*6,[True]*6,[]):
            with self.assertRaises(ValueError):e.check("P19-C1-1",bad)
        print("MM110_P193_FOUNDATIONS 14 exact constructions; alternate rationals; negative and format; isolated timeout no credit",flush=True)
    def test_http_formative_boundary(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                base="http://127.0.0.1:"+str(server.server_port);opener=build_opener(HTTPCookieProcessor(CookieJar()))
                def request(path,data=None,code=200):
                    req=Request(base+"/api/mm110/"+path,data=None if data is None else json.dumps(data).encode(),headers={"Content-Type":"application/json","Origin":base})
                    try:
                        with opener.open(req,timeout=15) as r:self.assertEqual(code,r.status);return json.loads(r.read())
                    except HTTPError as r:self.assertEqual(code,r.code);return json.loads(r.read())
                request("expansion-foundations",code=401)
                request("session",{},201)
                before=request("status")
                self.assertEqual(14,len(request("expansion-foundations")["cases"]))
                self.assertTrue(request("expansion-foundations/check",{"id":"P19-C1-1","values":ANSWERS["P19-C1-1"]})["accepted"])
                partial=request("expansion-foundations/check",{"id":"P19-C1-1","values":["8","-4","6","3","",""]})
                self.assertEqual(["CORRECT"]*4+["FORMAT"]*2,partial["rows"])
                self.assertFalse(partial["accepted"]);self.assertFalse(partial["eligible_evidence"])
                request("expansion-foundations/check",{"id":"unknown","values":[]},400)
                self.assertEqual(before,request("status"))
                with patch.object(server.course,"active_module",return_value="M3"):
                    request("expansion-foundations",code=403)
                    request("expansion-foundations/check",{"id":"P19-C1-1","values":ANSWERS["P19-C1-1"]},403)
            finally:server.shutdown();thread.join(timeout=5)
