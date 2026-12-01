"""Reuse audited route engine; separate M7 revision and SQLite namespace."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m7_assess import POOLS,REVISION,assess
class Store(RouteStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m7"
    def __init__(self,path,family="F44"):super().__init__(path,family)
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)

