"""F22 assessment adapter: exact oracle and independent reasoning choice."""
import json
from pathlib import Path
from mm110_polynomial_worker import verify_isolated

REVISION="992d6f3d82a7423edf1301cc869022c6a4e7b4bfdda931b5f315df4c6a9d5752"
BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M4_F22_BANK.json").read_text(encoding="utf8"))["items"])
INDEX={i["id"]:i for i in BANK}

def assess(item_id,solution,reason):
    item=INDEX[item_id]
    if type(reason) is not int or not 0<=reason<len(item["choices"]):
        raise ValueError("reason")
    v=verify_isolated("interval_set",item["operation"],item["left"],item["right"],solution)
    if v.status=="INCONCLUSIVE":return {"status":"RETRY"}
    if v.reason=="INVALID_FORMAT_OR_DOMAIN":return {"status":"INVALID_INPUT"}
    accepted=v.status=="VERIFIED" and reason==item["correct_reason"]
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":v.status,
            "oracle_reason":v.reason,"assisted":item["stage"] in ("A","B"),
            "eligible_evidence":accepted and item["stage"] in ("C1","C2","T"),
            "feedback":("Revisa la justificación. " if v.status=="VERIFIED" and not accepted else "")+item["feedback"]}
