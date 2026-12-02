"""M8 approved initial bank; assessment independent of stored review keys."""
import json
from pathlib import Path
from mm110_polynomial_worker import verify_isolated
REVISION="935043b7c66f94a447c25e11b63cba67dd73d533b9bee19856eec6fa817c6765"
D=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_M8_BANK.json").read_text(encoding="utf8"))
if D["revision"]!=REVISION:raise ValueError("M8 bank revision")
BANK=tuple(D["items"])
POOLS={f:tuple(i for i in BANK if i["id"].startswith("m8-"+f.lower()+"-")) for f in ("F52","F53","F54","F55","F56","F57","F58","F59")}
ALL_INDEX={i["id"]:i for i in BANK}
if len(ALL_INDEX)!=len(BANK) or any(not p for p in POOLS.values()):raise ValueError("M8 bank identity")
def assess(item_id,solution,reason,step):
    i=ALL_INDEX[item_id]
    if type(reason) is not int or not 0<=reason<len(i["choices"]):raise ValueError("reason")
    v=verify_isolated("composition",i["operation"],i["stimulus"],step,solution)
    if v.status=="INCONCLUSIVE":return {"status":"RETRY"}
    if v.reason=="INVALID_FORMAT_OR_DOMAIN":return {"status":"INVALID_INPUT"}
    accepted=v.status=="VERIFIED" and reason==i["correct_reason"]
    return {"status":"ASSESSED","accepted":accepted,"oracle_status":v.status,"oracle_reason":v.reason,"assisted":i["stage"] in ("A","B"),"eligible_evidence":accepted and i["stage"] in ("C1","C2","T") and not i.get("coverage_only"),"feedback":("Revisa también tu justificación. " if v.status=="VERIFIED" and not accepted else "")+i["feedback"]}
