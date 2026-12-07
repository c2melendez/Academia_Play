"""P19.7 independent one-attempt local expansion assessment.

The bank is distinct from formative, route and historical banks. No grades,
answer keys or feedback until all seven responses are recorded and finished.
Assessment never awards route mastery or academic/empirical certification.
"""
import json,secrets,sqlite3
from contextlib import closing
from mm110_expansion_foundations import design,REVISION
from mm110_expansion_route import parse,FAMILIES
from mm110_expansion_oracle import verify

BANK=tuple(dict(id=f+"-E-1",family=f,stage="E",prompt=p,fields=fields,checks=checks,choices=choices,reason=reason,feedback=feedback)
           for f,p,fields,checks,choices,reason,feedback in json.loads("[[\"P19-C1\",\"Calcula (5−2i)/(3+i) y expresa el cociente exactamente.\",[{\"label\":\"Cociente\",\"format\":\"complex\"}],[[\"complex\",{\"op\":\"div\",\"left\":[5,-2],\"right\":[3,1]}]],[\"Multiplicar por el conjugado del divisor conserva el cociente y hace real el denominador.\",\"Conjugar únicamente el denominador conserva el cociente.\",\"Se dividen por separado las componentes.\"],0,\"Multiplicar por el conjugado de 3+i preserva el cociente; el denominador real es 3²+1².\"],[\"P19-C2\",\"Resuelve 3x²−6x+5=0 en C; expresa todas las raíces con multiplicidad.\",[{\"label\":\"Raíces y multiplicidades\",\"format\":\"roots\"}],[[\"quadratic\",[3,-6,5]]],[\"La fórmula cuadrática se limita a raíces reales incluso cuando se trabaja en C.\",\"La fórmula cuadrática exige conservar ambos signos y verificar las multiplicidades.\",\"La multiplicidad se determina por el signo del coeficiente principal.\"],1,\"La fórmula cuadrática divide los dos términos por 2a. Comprueba ambas raíces en la ecuación original.\"],[\"P19-C3\",\"Determina todos los ceros de x³+5x²+16x+30 en C. Se sabe que −1+3i es un cero.\",[{\"label\":\"Ceros y multiplicidades\",\"format\":\"roots4\"}],[[\"polynomial\",[1,5,16,30]]],[\"El conjugado cambia también la parte real.\",\"El grado tres obliga a tres ceros no reales.\",\"Para coeficientes reales, la conjugación y la división exacta permiten recuperar los factores restantes.\"],2,\"La conjugación para coeficientes reales y la división por el factor cuadrático permiten verificar completitud.\"],[\"P19-S1\",\"En un taller se hicieron 9 piezas de dos tipos. Cada pieza A consume 2 horas y cada B consume 3; se usaron 22 horas. Determina (A,B).\",[{\"label\":\"Conjunto solución\",\"format\":\"affine2\"}],[[\"linear2\",[[1,1,9],[2,3,22]]]],[\"El total de piezas y el de horas son restricciones independientes.\",\"El total de horas basta sin conocer el número de piezas.\",\"Las horas de ambos tipos deben ser iguales.\"],0,\"Se verifica simultáneamente el balance de piezas y de horas; las cantidades obtenidas son enteras no negativas.\"],[\"P19-S2\",\"Determina el conjunto completo de x+y+z=4; 2x+2y+2z=8; −3x−3y−3z=−12.\",[{\"label\":\"Conjunto solución\",\"format\":\"affine3\"}],[[\"linear3\",[[1,1,1,4],[2,2,2,8],[-3,-3,-3,-12]]]],[\"Tres ecuaciones garantizan tres pivotes.\",\"La consistencia se comprueba con los rangos y la dimensión libre se obtiene del rango de coeficientes.\",\"El signo negativo de una fila hace inconsistente el sistema.\"],1,\"Las filas ampliadas son proporcionales; un punto particular y dos direcciones independientes describen el plano solución.\"],[\"P19-S3\",\"Halla todos los puntos de intersección de y=2x²−3 e y=x+3.\",[{\"label\":\"Pares ordenados\",\"format\":\"pairs\"}],[[\"intersection\",{\"parabola\":[2,0,-3],\"line\":[-1,1,3]}]],[\"Solo es válida la abscisa positiva.\",\"La ordenada siempre coincide con x.\",\"Igualar las expresiones y sustituir cada raíz en las ecuaciones originales recupera todos los pares.\"],2,\"Comprueba los dos pares en ambas expresiones, no únicamente la ecuación reducida.\"],[\"P19-S4\",\"Construye y clasifica la región común a x≥2, y≥x−1, y<2x+3.\",[{\"label\":\"Restricciones\",\"format\":\"region\"},{\"label\":\"Clasificación\",\"format\":\"region_class\"}],[[\"region\",[[1,0,2,\">=\"],[-1,1,-1,\">=\"],[-2,1,3,\"<\"]]],[\"region_class\",[[1,0,2,\">=\"],[-1,1,-1,\">=\"],[-2,1,3,\"<\"]]]],[\"La acotación se decide comprobando direcciones factibles; la pertenencia a una frontera depende del comparador.\",\"Toda región de tres semiplanos es acotada.\",\"La recta y=2x+3 pertenece.\"],0,\"Conservar los comparadores y buscar una dirección que siga siendo factible distingue una región no acotada.\"]]"))
INDEX={i["id"]:i for i in BANK}
def public(i):
    return {k:i[k] for k in ("id","family","stage","prompt","fields","choices")}
class Store:
    def __init__(self,path):
        self.path=path
        with closing(self.connect()) as db:
            db.executescript("""CREATE TABLE IF NOT EXISTS mm110_expansion_exam(
            learner TEXT NOT NULL, revision TEXT NOT NULL, exam_id TEXT PRIMARY KEY,
            records TEXT NOT NULL, review TEXT, UNIQUE(learner,revision));""")
    def connect(self):return sqlite3.connect(self.path,timeout=10)
    def row(self,db,learner):
        return db.execute("SELECT exam_id,records,review FROM mm110_expansion_exam WHERE learner=? AND revision=?",(learner,REVISION)).fetchone()
    def projection(self,key,records):
        n=len(records)
        return {"exam_id":key,"recorded":n,"maximum":len(BANK),"ready_to_finish":n==len(BANK),"current":public(BANK[n]) if n<len(BANK) else None}
    def active(self,learner):
        with closing(self.connect()) as db:row=self.row(db,learner)
        return self.projection(row[0],json.loads(row[1])) if row and row[2] is None else None
    def status(self,learner,ready):
        with closing(self.connect()) as db:row=self.row(db,learner)
        if not row:return {"available":bool(ready),"exam":None,"review":None}
        if row[2] is not None:return {"available":False,"exam":None,"review":json.loads(row[2])}
        return {"available":False,"exam":self.projection(row[0],json.loads(row[1])),"review":None}
    def start(self,learner,ready):
        design()
        if not ready:raise ValueError("prerequisites")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row=self.row(db,learner)
            if row:
                if row[2] is not None:raise ValueError("already completed")
                return self.projection(row[0],json.loads(row[1]))
            key=secrets.token_urlsafe(24)
            db.execute("INSERT INTO mm110_expansion_exam VALUES (?,?,?,?,NULL)",(learner,REVISION,key,"[]"))
            db.commit();return self.projection(key,[])
    def submit(self,learner,key,ident,values,reason):
        if type(key) is not str or len(key)>64 or type(ident) is not str or ident not in INDEX or type(values) is not list or type(reason) is not int or not 0<=reason<3:raise ValueError("submission")
        item=INDEX[ident]
        if len(values)!=len(item["fields"]) or any(type(v) is not str or not 0<len(v)<=160 for v in values):raise ValueError("fields")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row=self.row(db,learner)
            if not row or row[0]!=key or row[2] is not None:raise ValueError("exam")
            records=json.loads(row[1])
            previous=next((v for v in records if v["id"]==ident),None)
            if previous:
                if previous["values"]!=values or previous["reason"]!=reason:raise ValueError("conflicting replay")
                return {"status":"RECORDED","exam":self.projection(key,records)}
            if len(records)>=len(BANK) or BANK[len(records)]["id"]!=ident:raise ValueError("order")
            try:claims=[parse(v,f["format"]) for v,f in zip(values,item["fields"])]
            except (ValueError,TypeError,KeyError,OverflowError):return {"status":"FORMAT","exam":self.projection(key,records)}
            verdicts=[verify(op,stimulus,claim) for (op,stimulus),claim in zip(item["checks"],claims)]
            if any(v[0]=="INCONCLUSIVE" for v in verdicts):return {"status":"INCONCLUSIVE","exam":self.projection(key,records)}
            if any(v[1]=="INVALID_FORMAT_OR_DOMAIN" for v in verdicts):return {"status":"FORMAT","exam":self.projection(key,records)}
            accepted=all(v[0]=="VERIFIED" for v in verdicts) and reason==item["reason"]
            records.append({"id":ident,"values":values,"reason":reason,"accepted":accepted})
            db.execute("UPDATE mm110_expansion_exam SET records=? WHERE exam_id=?",(json.dumps(records,ensure_ascii=False),key))
            db.commit()
            return {"status":"RECORDED","exam":self.projection(key,records)}
    def finish(self,learner,key):
        if type(key) is not str or len(key)>64:raise ValueError("exam")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row=self.row(db,learner)
            if not row or row[0]!=key:raise ValueError("exam")
            if row[2] is not None:return json.loads(row[2])
            records=json.loads(row[1])
            if [v["id"] for v in records]!=[i["id"] for i in BANK]:raise ValueError("incomplete")
            reviews=[{"id":v["id"],"family":INDEX[v["id"]]["family"],"prompt":INDEX[v["id"]]["prompt"],"accepted":v["accepted"],"response":v["values"],"justification":INDEX[v["id"]]["choices"][v["reason"]],"feedback":INDEX[v["id"]]["feedback"],"eligible_evidence":False} for v in records]
            result={"exam_id":key,"score":sum(v["accepted"] for v in records),"maximum":len(BANK),"reviews":reviews,"authority":"LOCAL_ASSESSMENT_ONLY"}
            db.execute("UPDATE mm110_expansion_exam SET review=? WHERE exam_id=?",(json.dumps(result,ensure_ascii=False),key))
            db.commit();return result
