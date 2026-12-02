"""Reuse audited route engine; separate M6 revision and SQLite namespace."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m6_assess import POOLS,REVISION,assess
from mm110_function_checks import rules
class Store(RouteStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m6"
    def __init__(self,path,family="F36"):super().__init__(path,family)
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)

    def _public(self,k,a):
        # Graph endpoints are stimulus data only, never answer keys or scores.
        public=super()._public(k,a)
        item=self.index[a["item"]]
        if self.family in ("F39","F40") or item["operation"]=="construct_transform":
            # In F42 show the given base graph, never the transformed target.
            rs=item["stimulus"].split("#",1)[1] if item["operation"]=="construct_transform" else item["stimulus"].split("#",1)[0]
            pieces=[]
            for d,m,b in rules(rs):
                for i in d:
                    if i.lo is None or i.hi is None:
                        return public  # exact textual fallback for unbounded graphs
                    pieces.append({"x1":str(i.lo),"y1":str(m*i.lo+b),"x2":str(i.hi),
                                   "y2":str(m*i.hi+b),"lc":i.lc,"hc":i.hc})
            public["graph_segments"]=pieces
        return public
