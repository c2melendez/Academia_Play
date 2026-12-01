"""Reuse audited route engine; separate M7 revision and SQLite namespace."""
from mm110_m4_f22 import Store as RouteStore
from mm110_m7_assess import POOLS,REVISION,assess
from mm110_polygraph_checks import factors,rational,holes,division,degree,ONE
class Store(RouteStore):
    pools=POOLS
    revision=REVISION
    module_prefix="m7"
    def __init__(self,path,family="F44"):
        super().__init__(path,family)
        # Index retains every historical ID for in-flight and reviewed attempts;
        # only issuance/counting uses the active subset.
        self.bank=tuple(i for i in self.bank if not i.get("retired_from_new_attempts"))
    @staticmethod
    def grade(item,solution,reason,step):return assess(item,solution,reason,step)

    def _public(self,k,a):
        public=super()._public(k,a)
        i=self.index[a["item"]]
        # These are trusted, immutable stimulus coefficients, not answers.
        if i["operation"]=="poly_sign":
            p,_=factors(i["stimulus"]);d=ONE;dr={};hh={}
        elif i["operation"] in ("rational_sign","crossing"):
            p,d,nr,dr=rational(i["stimulus"]);hh=holes(p,d,nr,dr)
        else:return public
        def coefficients(poly):return [str(poly.get(j,0)) for j in range(degree(poly)+1)]
        public["graph_spec"]={"numerator":coefficients(p),"denominator":coefficients(d),
                              "excluded":[str(x) for x in sorted(dr)],
                              "open_points":[[str(x),str(y)] for x,y in sorted(hh.items())]}
        return public
