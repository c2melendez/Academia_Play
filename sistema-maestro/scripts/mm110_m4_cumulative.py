"""M4 balanced exam: reuse M3 transaction and exposure engine, native M4 oracle."""
from mm110_m3_cumulative import Cumulative as Balanced
from mm110_m4_f22 import POOLS,REVISION,ALL_INDEX,assess

LABELS={"union":"Unión","intersection":"Intersección","complement":"Complemento respecto de R","equivalence":"Notación equivalente"}

class Cumulative(Balanced):
    table="m4_cumulative"
    pools={f:tuple(i for i in p if not i.get("retired_from_new_attempts")) for f,p in POOLS.items()}
    revision=REVISION
    index=ALL_INDEX

    def _validate_step(self,f,step):
        if f=="F22" and step!="":
            raise ValueError("F22 does not require a proof field")
        if f!="F22" and not step.strip():
            raise ValueError("proof required")

    def _grade(self,i,p,q,r):
        return assess(i["id"],q,r,None if i["id"].startswith("m4-f22-") else p)

    def _stimulus(self,i):
        if "expression" in i:
            return i["expression"]
        if i["operation"]=="compound_branches":
            return i["left"]+(" Y " if i["connective"]=="AND" else " O ")+i["right"]
        return LABELS[i["operation"]]+": "+i["left"]+(" ; "+i["right"] if i["right"] else "")
