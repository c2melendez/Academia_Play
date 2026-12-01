"""Reuse audited route engine; separate M8 revision and SQLite namespace."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m8_assess import POOLS,REVISION,assess
from mm110_composition_checks import rows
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
        return public
