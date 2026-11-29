import hashlib
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from sci_evidence import manifest_index,verify_report,capture,KEYS,SCI_REPOS

class SciEvidenceTests(unittest.TestCase):
    def fixture(self):
        sha="1"*40
        manifest=manifest_index([{"key":k,"canonical_gz":k+".md.gz","sha256_raw":"a"*64,"bytes_raw":1} for k in sorted(KEYS)])
        rows=[{"id":"case-"+str(i),"matrix":"TR324","source_sha256":"a"*64,"fixture_row_sha256":"b"*64,
               "observation":"FAIL_OBSERVED" if i==0 else "REVIEW_TEST_OK","certification":"REVIEW"} for i in range(324)]
        xml=b"<testsuites/>";junit=hashlib.sha256(xml).hexdigest()
        report={"schema":"certification-observation-v2","product":"lite","matrix":"TR324","sha":sha,"run":"10","attempt":"1",
                "sources":manifest,"certification_pass_count":0,"rows":rows,"counts":{"FAIL_OBSERVED":1,"REVIEW_TEST_OK":323},
                "test_exit_code":1,"junit_sha256":junit}
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:
            z.writestr("tr324.xml",xml)
        raw=b.getvalue();digest=hashlib.sha256(raw).hexdigest()
        receipt={"certification_pass_count":0,"counts":dict(report["counts"]),"fail_ids":["case-0"],
                 "artifact_sha256":digest,"junit_sha256":junit}
        return [report,SCI_REPOS[0],sha,10,receipt,manifest,raw,"sha256:"+digest]

    def test_native_failure_is_diagnostic_not_pass(self):
        row=verify_report(*self.fixture())
        self.assertEqual(row["diagnostic_ids"],324)
        self.assertEqual(row["certification_pass_count"],0)
        self.assertEqual(row["fail_ids"],["case-0"])

    def test_reject_tampered_cohort_count_digest_and_promotion(self):
        for alter in (lambda x:x[0]["rows"].pop(),lambda x:x[0]["rows"].append(x[0]["rows"][0]),
                      lambda x:x[0]["rows"][0].update(certification="PASS"),
                      lambda x:x[0].update(attempt="2"),lambda x:x[4].update(junit_sha256="c"*64),
                      lambda x:x[4].update(artifact_sha256="d"*64),lambda x:x[0]["counts"].update(FAIL_OBSERVED=0)):
            args=self.fixture();alter(args)
            with self.subTest(alter=alter),self.assertRaises(ValueError):verify_report(*args)

    def test_manifest_rejects_truncation_and_duplicate(self):
        rows=[{"key":k,"canonical_gz":k+".md.gz","sha256_raw":"a"*64,"bytes_raw":1} for k in sorted(KEYS)]
        with self.assertRaises(ValueError):manifest_index(rows[:-1])
        rows[-1]=rows[0]
        with self.assertRaises(ValueError):manifest_index(rows)

    def test_unavailable_peer_does_not_promote(self):
        def observe(repo):
            if repo==SCI_REPOS[1]:raise ValueError("unavailable")
            return {"repository":repo,"global_accepted":None}
        r=capture(observe)
        self.assertEqual(r["errors"][SCI_REPOS[1]]["status"],"UNKNOWN")
        self.assertIsNone(r["pair"])
        self.assertIsNone(r["members"][SCI_REPOS[0]]["global_accepted"])
