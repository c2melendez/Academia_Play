"""M7 cumulative exam: first-exposure balance, deferred review."""
from mm110_m3_cumulative import Cumulative as Balanced
from mm110_m7_assess import POOLS,REVISION,ALL_INDEX,assess
class Cumulative(Balanced):
    table="m7_cumulative"
    pools={f:tuple(i for i in p if not i.get("retired_from_new_attempts")) for f,p in POOLS.items()}
    revision=REVISION
    index=ALL_INDEX
    def _validate_step(self,f,step):
        if not step.strip():raise ValueError("proof required")
    def _grade(self,i,p,q,r):return assess(i["id"],q,r,p)
