"""Approved M5 bank and isolated exact geometry oracle adapter."""
import json
from pathlib import Path
from mm110_polynomial_worker import verify_isolated
REVISION="b50c85191d685307aa2383399d085fb4ec4c3da1a22d8b24f8ddd5e12af8d563"
BANK=tuple(json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M5_BANK.json").read_text(encoding="utf8"))["items"])
POOLS={f:tuple(i for i in BANK if i["id"].startswith("m5-"+f.lower()+"-")) for f in ("F29","F30","F31","F32","F33","F34","F35")}
ALL_INDEX={i["id"]:i for i in BANK}
def assess(item_id,solution,reason,step):
    i=ALL_INDEX[item_id]
    if type(reason) is not int or not 0<=reason<3:raise ValueError("reason")
    v=verify_isolated("cartesian",i["operation"],i["stimulus"],step,solution)
    if v.status=="INCONCLUSIVE":return {"status":"RETRY"}
    if v.reason=="INVALID_FORMAT_OR_DOMAIN":return {"status":"INVALID_INPUT"}
    accepted=v.status=="VERIFIED" and reason==i["correct_reason"]
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":v.status,"oracle_reason":v.reason,"assisted":i["stage"] in ("A","B"),"eligible_evidence":accepted and i["stage"] in ("C1","C2","T"),"feedback":("Comprueba también la justificación. " if v.status=="VERIFIED" and not accepted else "")+i["feedback"]}
