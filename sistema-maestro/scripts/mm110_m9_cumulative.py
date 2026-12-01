"""M9 cumulative exam: first-exposure balance, deferred review."""
from mm110_m3_cumulative import Cumulative as Balanced
from mm110_m9_assess import POOLS,REVISION,ALL_INDEX,assess
class Cumulative(Balanced):
    table="m9_cumulative"
    pools=POOLS
    revision=REVISION
    index=ALL_INDEX
    def _validate_step(self,f,step):
        if not step.strip():raise ValueError("proof required")
    def _grade(self,i,p,q,r):return assess(i["id"],q,r,p)
