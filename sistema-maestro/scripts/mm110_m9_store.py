"""Reuse audited route engine; separate M9 revision and SQLite namespace."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m9_assess import POOLS,REVISION,assess

class Store(RouteStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m9"
    def __init__(self,path,family="F60"):super().__init__(path,family)
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)

    def _public(self,k,a):
        public=super()._public(k,a)
        i=self.index[a["item"]]
        if i["operation"] in ("exp_graph","log_graph"):
            b,params=i["stimulus"].split("|")
            # Model parameters are original stimulus, not derived answers.
            public["exp_log_spec"]={"kind":i["operation"],"base":b,"params":params.split(",")}
        return public
