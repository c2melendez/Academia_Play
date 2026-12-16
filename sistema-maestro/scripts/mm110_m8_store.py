"""Reuse audited route engine; separate M8 revision and SQLite namespace."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m8_assess import POOLS,REVISION,assess
from mm110_composition_checks import rows
from mm110_function_checks import graph
class Store(RouteStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m8"
    def __init__(self,path,family="F52"):super().__init__(path,family)
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)

    def _public(self,k,a):
        public=super()._public(k,a)
        i=self.index[a["item"]]
        if i["operation"]=="inverse_pairs":
            # Original points only. Student must construct the reflection.
            public["point_spec"]=[[str(x),str(y)] for x,y in sorted(rows(i["stimulus"]).items())]
        if i["operation"] in ("construct_inverse","construct_inverse_relation"):
            # Only the source, not its reflection, is public.
            public["source_segments"]=[{"x1":str(v.lo),"y1":str(m*v.lo+b),"x2":str(v.hi),"y2":str(m*v.hi+b),"lc":v.lc,"hc":v.hc}
                for d,m,b in graph(i["stimulus"]) for v in d]
        return public
