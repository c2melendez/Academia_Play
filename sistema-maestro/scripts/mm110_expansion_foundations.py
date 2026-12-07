"""P19.3 first implementation: bounded formative foundations, no learner credit.

Fixed original exercises. Exact arithmetic over rational coordinates, not a
general expression parser or the full autonomous assessment oracle.
"""
import hashlib,json,re,subprocess,sys
from fractions import Fraction as Q
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs/mm110"
REVISION="27be6f3f5733234ddd2e611da61c4a9d76927a9e901f1779b082a725fc9ae8ce"
def design():
    doc=json.loads((DOCS/"MM110_P192_EXPANSION_DESIGN.json").read_text(encoding="utf8"))
    approval=json.loads((DOCS/"MM110_P193_APPROVAL.json").read_text(encoding="utf8"))
    digest=hashlib.sha256(json.dumps(doc["design"],sort_keys=True,ensure_ascii=False,separators=(",",":")).encode("utf8")).hexdigest()
    if not (digest==doc["design_revision_id"]==approval["design_revision_id"]==REVISION and approval["authority"]=="DIRECT_USER_APPROVAL" and approval["scope"]=="SEVEN_EXPANSIONS_PLATFORM_ONLY" and approval["official_syllabus"] is False and approval["academic_approval"] is False and approval["empirical_approval"] is False and approval["deployment_authorized"] is False):
        raise ValueError("expansion approval mismatch")
    return doc["design"]
def case(family,key,title,prompt,fields,op,data,feedback):
    return dict(id=family+"-"+key,family=family,title=title,prompt=prompt,fields=fields,op=op,data=data,feedback=feedback)
CASES=(
    case("P19-C1","1","Producto y unidad imaginaria","Multiplica (4+3i)(2-i). Introduce primero los cuatro productos y luego las partes real e imaginaria.",["4·2","4·(-1) (coeficiente de i)","3·2 (coeficiente de i)","3·(-1)·i² (parte real)","Parte real final","Coeficiente de i final"],"product",[4,3,2,-1],"i²=-1: el producto de los términos imaginarios cambia de signo; agrupa componentes."),
    case("P19-C1","2","Cociente y conjugado","Divide (5+i)/(2-i). Multiplica por el conjugado del divisor y construye el numerador, denominador y resultado.",["Numerador real","Numerador imaginario","Denominador real","Cociente real","Cociente imaginario"],"divide",[5,1,2,-1],"Multiplicar ambos miembros por 2+i preserva el cociente; el denominador es 2²+1², no cero."),
    case("P19-C2","1","Discriminante y raíces","Resuelve x²-6x+13=0 en C. Escribe D, parte real común, magnitud de la parte imaginaria y cantidad de raíces distintas.",["Discriminante","Parte real","Magnitud imaginaria no negativa","Raíces distintas"],"quadratic",[1,-6,13],"D<0: la raíz de D es imaginaria; el signo ± produce un par conjugado. No hay cortes reales."),
    case("P19-C2","2","Raíz repetida","Resuelve 3x²+12x+12=0. Escribe D, parte real, magnitud imaginaria y cantidad de raíces distintas.",["Discriminante","Parte real","Magnitud imaginaria","Raíces distintas"],"quadratic",[3,12,12],"D=0: las dos expresiones de la fórmula coinciden; una raíz distinta tiene multiplicidad dos."),
    case("P19-C3","1","Factor conjugado","Un polinomio real tiene cero 3+2i. Construye el factor mónico (x-z)(x-conj(z)) y el conjugado.",["Parte real del conjugado","Parte imaginaria del conjugado","Coeficiente de x","Término constante"],"conjugate",[3,2],"El producto elimina la parte imaginaria: x²−2ax+a²+b²."),
    case("P19-C3","2","Multiplicidad y grado","Para (x+1)²(x²+9), determina el grado, multiplicidad de -1, multiplicidad de 3i y multiplicidad de -3i.",["Grado","Multiplicidad de -1","Multiplicidad de 3i","Multiplicidad de -3i"],"multiplicity",[2,3],"El grado es la suma de multiplicidades; un cero no real de un polinomio real exige su conjugado."),
    case("P19-S1","1","Eliminación en dos variables","Resuelve 3x+y=11; x-y=1. Suma las dos ecuaciones, escribe el coeficiente de x, el término independiente y las coordenadas.",["Coeficiente de x tras sumar","Término independiente tras sumar","x","y"],"linear2",[3,1,11,1,-1,1],"Al sumar se elimina y. Sustituye x en una ecuación y verifica ambas originales."),
    case("P19-S1","2","Dependencia de rectas","Clasifica 2x+6y=8; x+3y=4. Escribe rango de coeficientes, rango ampliado y dimensión de la solución.",["Rango de coeficientes","Rango ampliado","Dimensión de solución"],"rank",[[2,6,8],[1,3,4]],"Ecuaciones proporcionales incluidas sus constantes: una restricción independiente; una variable libre."),
    case("P19-S2","1","Sustitución hacia atrás","Resuelve z=2; 2y+z=8; x+y+z=9. Escribe x, y, z en ese orden.",["x","y","z"],"triangular",[2,2,8,9],"Parte de z y sustituye hacia atrás; comprueba las tres ecuaciones."),
    case("P19-S2","2","Pivotes y rango","Determina el rango de los coeficientes, rango ampliado y dimensión de solución para x+y+z=6; 2x+2y+2z=12; y+z=4.",["Rango de coeficientes","Rango ampliado","Dimensión de solución"],"rank",[[1,1,1,6],[2,2,2,12],[0,1,1,4]],"Una ecuación redundante no aporta pivote; dos pivotes para tres incógnitas dejan una variable libre."),
    case("P19-S3","1","Recuperar pares ordenados","Interseca y=x²-6 e y=x. Escribe D de x²-x-6=0 y los pares (x,y) ordenados por x creciente.",["Discriminante","x menor","y correspondiente","x mayor","y correspondiente"],"intersection",[1,0,-6,1,0],"Iguala las expresiones de y, resuelve la cuadrática y recupera y para cada x."),
    case("P19-S3","2","Tangencia","Interseca y=x² e y=4x-4. Escribe D, x, y y cantidad de pares distintos.",["Discriminante","x","y","Pares distintos"],"tangent",[1,0,0,4,-4],"Discriminante cero: la recta toca la parábola en un único punto; verifica sus dos coordenadas."),
    case("P19-S4","1","Frontera estricta","Para x>=0, y>0, x+y<=6, decide pertenencia de los puntos. Escribe 1 si pertenece, 0 si no.",["(2,4)","(6,0)","(3,4)","(0,1)"],"membership",[[[1,0,0,">="],[0,1,0,">"],[1,1,6,"<="]],[[2,4],[6,0],[3,4],[0,1]]],"Comprueba todas las restricciones simultáneamente. y=0 está excluido; x+y=6 está incluido."),
    case("P19-S4","2","Semiplanos e intersección","Para x+y<3 y x-y>=1, decide pertenencia de los puntos. Escribe 1 si pertenece, 0 si no.",["(2,0)","(2,1)","(0,0)","(1,0)"],"membership",[[[1,1,3,"<"],[1,-1,1,">="]],[[2,0],[2,1],[0,0],[1,0]]],"La primera frontera es abierta y la segunda cerrada; un punto debe satisfacer ambas condiciones.")
)
INDEX={c["id"]:c for c in CASES}
def catalog():
    d=design()
    families=[{k:r[k] for k in ("id","objective","foundation","bridge","prerequisites","dependencies")} for r in d["families"]]
    return {"authority":"FORMATIVE_ONLY","families":families,"cases":[{k:c[k] for k in ("id","family","title","prompt","fields")} for c in CASES]}
def rank(rows):
    a=[list(map(Q,r)) for r in rows];i=0
    for j in range(len(a[0])):
        p=next((k for k in range(i,len(a)) if a[k][j]),None)
        if p is None:continue
        a[i],a[p]=a[p],a[i];v=a[i][j];a[i]=[x/v for x in a[i]]
        for k in range(i+1,len(a)):
            v=a[k][j];a[k]=[x-v*y for x,y in zip(a[k],a[i])]
        i+=1
        if i==len(a):break
    return i
def square(n):
    from math import isqrt
    if n<0:raise ValueError("negative")
    r=isqrt(n)
    if r*r!=n:raise ValueError("unsupported radical in foundation")
    return r
def expected(c):
    d=c["data"];op=c["op"]
    if op=="product":
        a,b,x,y=d;return [a*x,a*y,b*x,-b*y,a*x-b*y,a*y+b*x]
    if op=="divide":
        a,b,x,y=d;r=a*x+b*y;i=b*x-a*y;n=x*x+y*y
        return [r,i,n,Q(r,n),Q(i,n)]
    if op=="quadratic":
        a,b,c=d;D=b*b-4*a*c;return [D,Q(-b,2*a),Q(square(-D),abs(2*a)),2 if D else 1]
    if op=="conjugate":
        a,b=d;return [a,-b,-2*a,a*a+b*b]
    if op=="multiplicity":
        m,b=d;return [m+2,m,1,1]
    if op=="linear2":
        a,b,c,d,e,f=d;x=Q(c+f,a+d);y=Q(c-a*x,b)
        return [a+d,c+f,x,y]
    if op=="rank":
        r=rank([v[:-1] for v in d]);s=rank(d)
        if r!=s:raise ValueError("fixture requires consistent system")
        return [r,s,len(d[0])-1-r]
    if op=="triangular":
        z,k,c,t=d;y=Q(c-z,k);return [t-y-z,y,z]
    if op in ("intersection","tangent"):
        a,b,c,m,k=d;D=(b-m)**2-4*a*(c-k)
        x=Q(m-b-square(D),2*a);z=Q(m-b+square(D),2*a)
        if op=="tangent":return [D,x,m*x+k,1]
        return [D,x,m*x+k,z,m*z+k]
    if op=="membership":
        rows,points=d
        def ok(p,row):
            x,y=p;a,b,c,op=row;v=a*x+b*y
            return {">=":v>=c,">":v>c,"<=":v<=c,"<":v<c}[op]
        return [int(all(ok(p,row) for row in rows)) for p in points]
    raise ValueError("unknown operation")
NUMBER=re.compile(r"[+-]?(?:[0-9]{1,10}(?:/[1-9][0-9]{0,9}|\.[0-9]{1,10})?|\.[0-9]{1,10})\Z")
def rational(s):
    if type(s) is not str or len(s)>32 or not NUMBER.fullmatch(s.strip()):raise ValueError("rational format")
    return Q(s.strip())
def direct(ident,values):
    if type(ident) is not str or ident not in INDEX or type(values) is not list or len(values)!=len(INDEX[ident]["fields"]):raise ValueError("request")
    c=INDEX[ident];e=expected(c);rows=[]
    for v,w in zip(values,e):
        try:rows.append("CORRECT" if rational(v)==w else "REVIEW")
        except (ValueError,ZeroDivisionError):rows.append("FORMAT")
    return rows
def check(ident,values):
    # Bound the request before invoking an isolated worker. No user expression evaluation.
    if type(ident) is not str or ident not in INDEX or type(values) is not list or len(values)!=len(INDEX[ident]["fields"]) or any(type(v) is not str or len(v)>32 for v in values):raise ValueError("request")
    base={"authority":"FORMATIVE_ONLY","eligible_evidence":False}
    try:
        p=subprocess.run([sys.executable,"-I",str(Path(__file__).resolve())],input=json.dumps([ident,values]),text=True,capture_output=True,timeout=3,check=False)
        rows=json.loads(p.stdout) if p.returncode==0 and len(p.stdout)<256 else None
        if type(rows) is not list or len(rows)!=len(values) or any(r not in ("CORRECT","REVIEW","FORMAT") for r in rows):raise ValueError("worker")
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return {**base,"status":"INCONCLUSIVE","feedback":"No se pudo comprobar. Conserva tus respuestas y reintenta."}
    return {**base,"status":"ASSESSED","rows":rows,"accepted":all(r=="CORRECT" for r in rows),"feedback":INDEX[ident]["feedback"]}
if __name__=="__main__":
    import resource
    resource.setrlimit(resource.RLIMIT_CPU,(1,1))
    resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    print(json.dumps(direct(*json.loads(sys.stdin.read(4096)))))
