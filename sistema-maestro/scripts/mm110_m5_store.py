"""Reuse M4 route engine with separate approved revision, item scope and ledgers."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m5_assess import POOLS,REVISION,assess
class Store(RouteStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m5"
    def __init__(self,path,family="F29"):super().__init__(path,family)
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)
