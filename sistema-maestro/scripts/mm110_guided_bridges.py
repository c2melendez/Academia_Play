"""Guided discovery: prediction, learner construction, justification, withdrawal.
Bounded exact expression interpreter; training only, never curriculum credit.
"""
import json,re,secrets,math
from pathlib import Path
from fractions import Fraction
from contextlib import closing
from mm110_m1_store import Store as SessionStore
from mm110_interval_checks import Interval,canonical,intersection,complement,parse as parse_interval
from mm110_f01_oracle import normalize,add,mul
from mm110_rational_checks import rational_normalize,_remainder,rational_roots,_synthetic
from mm110_semantic_screen import rational_key
from mm110_radical_checks import parse as parse_radical,NonReal

DOCS=Path(__file__).resolve().parents[1]/"docs/mm110"
SPEC=json.loads((DOCS/"MM110_GUIDED_BRIDGES.json").read_text(encoding="utf8"))
WITHDRAWAL_REVISIONS=json.loads((DOCS/"MM110_GUIDED_WITHDRAWAL_REVISIONS.json").read_text(encoding="utf8"))
GROUPS={g["family"]:g for g in SPEC["groups"]}
SUPPLEMENTS={g["family"]:g for g in SPEC.get("supplements",[])}
ALL_GROUPS={**GROUPS,**SUPPLEMENTS}
if len(ALL_GROUPS)!=len(GROUPS)+len(SUPPLEMENTS):raise ValueError("bridge identity")
if not WITHDRAWAL_REVISIONS.keys()<=GROUPS.keys():raise ValueError("withdrawal revision family")
REVISION="mm110-guided-bridges-r1"
WITHDRAWAL_REVISION="foundation-v2"
WITHDRAWAL_SUCCESSOR="foundation-v3"

def withdrawal_spec(family, attempt):
    if attempt.get("withdrawal_revision")==WITHDRAWAL_SUCCESSOR:
        return WITHDRAWAL_REVISIONS[family]["successor"]
    if attempt.get("withdrawal_revision")==WITHDRAWAL_REVISION:
        return WITHDRAWAL_REVISIONS[family]
    return ALL_GROUPS[family]["withdrawal"]

# Method prompts, not diagnoses or expected values. The family-level rule is
# applicable to the related supplementary routes; distinct emphases override it.
BUILD_REVIEW_HINTS={
    "F01": "Comprueba qué partes se repiten en cada grupo; el factor exterior actúa sobre cada sumando, también cuando hay signos.",
    "F02": "Combina términos con igual exponente antes de contar coeficientes no nulos o determinar el grado; distingue el polinomio cero de una constante.",
    "F03": "Organiza por exponentes y distribuye el signo de la resta a cada término del segundo polinomio, incluso si ya es negativo.",
    "F04": "Forma todos los productos de un término de cada factor; después reúne solo los que tienen el mismo exponente.",
    "F05": "Expande por distribución antes de combinar; distingue productos conjugados, cuadrados y cubos y comprueba los términos mixtos.",
    "F06": "Identifica el factor completo común o agrupa términos; al volver a multiplicar debes reconstruir cada coeficiente original.",
    "F07": "Comprueba la identidad dividendo = divisor por cociente más residuo; el grado del residuo debe ser menor que el del divisor.",
    "F08": "Localiza los ceros del denominador original antes de simplificar y conserva esas exclusiones al comparar las expresiones.",
    "F09": "Separa factores de sumandos; para dividir, exige también que el divisor exista y no sea cero antes de invertirlo.",
    "F10": "Factoriza los denominadores, toma el mayor exponente de cada factor y multiplica cada numerador por lo que falta.",
    "F11": "Resuelve las ramas de la fracción por separado; invierte únicamente el divisor no nulo y conserva todas las restricciones originales.",
    "F12": "Distingue raíz principal, potencia y valor absoluto; para índices pares exige radicando no negativo en los reales.",
    "F13": "Multiplica numerador y denominador por el mismo factor no nulo; en productos conjugados revisa la cancelación de términos mixtos.",
    "F14": "Aplica operaciones equivalentes a ambos miembros; al cancelar la variable distingue una identidad de una contradicción.",
    "F15": "Separa las posibilidades del producto cero o de la raíz cuadrada; una raíz principal positiva no descarta la otra solución de la ecuación.",
    "F16": "Completa el cuadrado en ambos miembros o usa el discriminante; verifica si existen dos, una o ninguna raíz real.",
    "F17": "Escribe primero las restricciones de los denominadores; al simplificar verifica cada candidato contra la ecuación original.",
    "F18": "Al sustituir una potencia par por una variable auxiliar exige que esta sea no negativa; no dividas por un factor que pueda ser cero.",
    "F19": "Antes de elevar al cuadrado identifica las condiciones de signo y dominio; comprueba los candidatos en la igualdad original.",
    "F20": "Interpreta el valor absoluto como distancia a un centro; considera por separado radio positivo, cero o negativo.",
    "F21": "Escribe una igualdad con magnitudes compatibles; descarta soluciones que no representen dimensiones o recorridos admisibles.",
    "F22": "Comprueba pertenencia de cada extremo a los conjuntos originales; distingue intersección, unión, diferencia y complemento.",
    "F23": "Al dividir por un número negativo invierte la relación; si el coeficiente de la variable es cero, decide si la proposición es verdadera.",
    "F24": "Traduce cada condición por separado y combina sus conjuntos según el conector lógico; conserva la inclusión de fronteras.",
    "F25": "Ordena los ceros y comprueba el signo entre ellos; una raíz de multiplicidad par no invierte el signo, pero puede ser frontera.",
    "F26": "Localiza ceros y exclusiones originales antes de hacer la tabla de signos; nunca incorpores un polo o un hueco por admitir igualdad.",
    "F27": "Compara distancias con el umbral; distingue interior, exterior y los casos límite de radio cero o negativo.",
    "F28": "Separa el modelo continuo de la cantidad entera o dimensión física; verifica si se permite alcanzar el límite del presupuesto o tolerancia.",
    "F29": "Identifica abscisa y ordenada; la reflexión depende del eje o centro indicado, y un punto en un eje no está en un cuadrante.",
    "F30": "Calcula primero los desplazamientos por coordenada; sus cuadrados se suman antes de extraer la raíz de la distancia.",
    "F31": "Usa el promedio por cada coordenada; si falta un extremo, despeja esa coordenada y comprueba el punto medio.",
    "F32": "Conserva el mismo orden de resta en ambos desplazamientos; distingue pendiente nula de pendiente indefinida.",
    "F33": "Para un corte anula la otra coordenada; comprueba la ecuación general sin dividir por un coeficiente que pueda ser cero.",
    "F34": "Compara las normales y, si son proporcionales, también las constantes; el producto escalar distingue ortogonalidad.",
    "F35": "Divide el cambio de magnitud por el cambio de tiempo; reconstruye el valor inicial y respeta el intervalo físico.",
    "F36": "Cuenta imágenes distintas por cada entrada del dominio declarado; repetir un par no equivale a tener dos imágenes distintas.",
    "F37": "Sustituye la entrada completa entre paréntesis; para buscar preimágenes iguala la salida y conserva todas las soluciones admisibles.",
    "F38": "Revisa cada restricción por separado: raíz par, denominador y otras condiciones del dominio; después intersecta los conjuntos.",
    "F39": "Proyecta sobre el eje correcto; un extremo abierto solo elimina una salida si ningún otro punto de la gráfica la alcanza.",
    "F40": "Distingue la pendiente de la altura y el valor extremo de los lugares donde se alcanza; comprueba extremos abiertos y tramos constantes.",
    "F41": "Compara dominio, rango y simetría de la regla; para paridad comprueba también si el dominio es simétrico.",
    "F42": "Iguala la entrada transformada con la abscisa original; transforma las alturas aparte y traslada la inclusión de cada extremo.",
    "F43": "Determina qué condiciones contienen la entrada; un hueco no da imagen y un solapamiento exige que las salidas coincidan.",
    "F44": "Localiza el vértice y comprueba que pertenezca al dominio; compara únicamente candidatos admisibles, incluidas fronteras cerradas.",
    "F45": "Normaliza el polinomio antes de usar su término dominante; la cota de giros no determina el número exacto.",
    "F46": "Evalúa el candidato o divide por su factor lineal; cuenta cuántas divisiones exactas admite antes de decidir contacto o cruce.",
    "F47": "Ordena los ceros con sus multiplicidades y analiza los signos; si la relación admite igualdad, comprueba también los ceros aislados.",
    "F48": "Conserva el dominio original al cancelar; distingue el límite finito de un hueco del comportamiento de un polo.",
    "F49": "Divide numerador entre denominador y separa cociente de resto; distingue el comportamiento al infinito de la divergencia cerca del polo.",
    "F50": "Separa ceros, polos y asíntotas; para comprobar un cruce iguala la función a la altura indicada y verifica el dominio original.",
    "F51": "Expresa la magnitud que se optimiza o compara en función de la variable; impón las restricciones físicas antes de decidir el resultado.",
    "F52": "Respeta el orden de composición; la salida interior debe estar en el dominio de la función exterior.",
    "F53": "Sustituye la expresión interior completa y desarrolla; compara todos los coeficientes y no solo coincidencias en un punto.",
    "F54": "Intersecta el dominio de la función interior con las preimágenes de cada condición de la exterior.",
    "F55": "Cuenta todas las preimágenes y después aplica la restricción de rama; una salida repetida puede impedir la inyectividad.",
    "F56": "Intercambia las coordenadas y los conjuntos de entrada y salida; conserva las condiciones de inclusión de cada extremo.",
    "F57": "Despeja la entrada de la igualdad que define la función; comprueba qué valores hacen imposible esa inversión.",
    "F58": "Comprueba ambas composiciones como identidades en sus propios dominios; la raíz principal de un cuadrado recupera el valor absoluto.",
    "F59": "Deshaz las operaciones en orden inverso y verifica que la magnitud recuperada pertenezca al intervalo calibrado.",
    "F60": "Distingue diferencia constante de razón constante; un exponente negativo indica recíproco y uno fraccionario indica raíz.",
    "F61": "Considera por separado la base y el signo de la escala; la potencia positiva no alcanza la altura de la traslación vertical.",
    "F62": "Reescribe el logaritmo como ecuación exponencial con base válida y argumento positivo; compara potencias de una base común.",
    "F63": "Exige argumento estrictamente positivo; determina los signos por intervalos y excluye los ceros del argumento.",
    "F64": "Usa las leyes de producto, cociente y potencia solo en sus dominios; una igualdad formal puede perder argumentos válidos.",
    "F65": "Aísla la potencia antes de recuperar el exponente; compara exponentes solo con bases comunes válidas y comprueba la igualdad.",
    "F66": "Conserva las condiciones de positividad de todos los argumentos antes de condensar; filtra los candidatos después de resolver.",
    "F67": "Identifica si el cambio es aditivo o multiplicativo; comprueba las unidades del tiempo y si el modelo admite instantes intermedios.",
}
BUILD_REVIEW_OVERRIDES={
    "F12-potencias-racionales": "Reduce el exponente racional antes de interpretar su denominador; un índice impar permite base negativa y un exponente negativo exige recíproco.",
    "F26-hueco-identidad": "Simplifica solo en el dominio original; compara allí una identidad con una desigualdad estricta y conserva el hueco.",
    "F41-generatrices": "Compara las reglas generatrices por dominio y rango; la paridad exige dominio simétrico y comprobar f(−x) frente a f(x) o −f(x).",
    "F51-costo-medio": "Divide el costo total entre una cantidad positiva; despeja la restricción del promedio y verifica la cantidad entera factible.",
    "F58-identidad-restringida": "Distingue evaluar una expresión algebraica de componer funciones restringidas; la entrada debe pertenecer a la rama antes de aplicar la inversa.",
}
if set(BUILD_REVIEW_HINTS)!=set(GROUPS) or not set(BUILD_REVIEW_OVERRIDES)<=set(SUPPLEMENTS):
    raise ValueError("bridge review hint coverage")

def build_review_hint(family):
    return BUILD_REVIEW_OVERRIDES.get(family,BUILD_REVIEW_HINTS[family[:3]])


def exact(expr,depth=0):
    if depth>8:raise ValueError("expression depth")
    if type(expr) in (str,int):return Fraction(expr)
    if not isinstance(expr,list) or not expr:raise ValueError("expression")
    op=expr[0]
    if op=="composition_exact":
        kind=expr[1];args=expr[2:]
        def points(xs):return canonical([Interval(x,x,True,True) for x in xs])
        def contains(intervals,x):
            return any((i.lo is None or x>i.lo or x==i.lo and i.lc) and
                       (i.hi is None or x<i.hi or x==i.hi and i.hc) for i in intervals)
        def table(raw):
            if not isinstance(raw,list) or len(raw)>32:raise ValueError("finite relation bound")
            t={}
            for x,y in raw:
                x,y=Fraction(x),Fraction(y)
                if x in t and t[x]!=y:raise ValueError("not a function")
                t[x]=y
            return t
        def compose(f,g):
            f,g=normalize(f),normalize(g)
            result={}
            for k in range(max(f,default=0),-1,-1):
                result=add(mul(result,g),{0:f[k]} if k in f else {})
            return result
        if kind=="contains" and len(args)==2:return Fraction(contains(parse_interval(args[0]),Fraction(args[1])))
        if kind in ("finite_domain","finite_value","finite_defined"):
            if len(args)!=(2 if kind=="finite_domain" else 3):raise ValueError("finite composition arity")
            f,g=table(args[0]),table(args[1])
            h={x:f[y] for x,y in g.items() if y in f}
            if kind=="finite_domain":return points(h)
            x=Fraction(args[2])
            if kind=="finite_defined":return Fraction(x in h)
            if x not in h:raise ValueError("undefined composition")
            return h[x]
        if kind=="coef" and len(args)==3:
            if type(args[2]) is not int or not 0<=args[2]<=16:raise ValueError("coefficient index")
            return compose(*args[:2]).get(args[2],Fraction(0))
        if kind=="equal" and len(args)==4:return Fraction(compose(*args[:2])==compose(*args[2:]))
        if kind in ("mobius_det","mobius_excluded","mobius_image_excluded","mobius_inverse_value"):
            if len(args)!=(5 if kind=="mobius_inverse_value" else 4):raise ValueError("mobius arity")
            a,b,c,d=map(Fraction,args[:4]);det=a*d-b*c
            if not c or not det:raise ValueError("nondegenerate fractional linear map required")
            if kind=="mobius_det":return det
            if kind=="mobius_excluded":return -d/c
            if kind=="mobius_image_excluded":return a/c
            y=Fraction(args[4])
            if c*y==a:raise ValueError("excluded inverse input")
            return (b-d*y)/(c*y-a)
        raise ValueError("composition operation")
    if op=="rational_power":
        if len(expr)!=3:raise ValueError("power arity")
        b,e=map(Fraction,expr[1:])
        if b<=0 or b.numerator.bit_length()>128 or b.denominator.bit_length()>128 or not 1<=e.denominator<=12 or abs(e.numerator)>12:raise ValueError("exact power bounds")
        def root(n,k):
            lo,hi=0,1<<((n.bit_length()+k-1)//k)
            while lo<=hi:
                m=(lo+hi)//2;v=m**k
                if v==n:return m
                if v<n:lo=m+1
                else:hi=m-1
            raise ValueError("irrational root outside exact contract")
        return Fraction(root(b.numerator,e.denominator),root(b.denominator,e.denominator))**e.numerator
    if op=="exp_log_shape":
        if len(expr)!=5:raise ValueError("shape arity")
        kind=expr[1];a,b,k=map(Fraction,expr[2:])
        if not a or b<=0 or b==1:raise ValueError("nonconstant real exponential required")
        if kind=="exp_range":
            return (Interval(k,None,False,False),) if a>0 else (Interval(None,k,False,False),)
        if kind=="exp_direction":return Fraction(1 if a*(b-1)>0 else -1)
        raise ValueError("shape operation")
    if op=="polynomial_exact":
        kind=expr[1];args=expr[2:]
        if kind in ("vertex","extreme","range"):
            a,b,c=map(Fraction,args[:3])
            if not a:raise ValueError("quadratic required")
            h=-b/(2*a)
            if kind=="vertex":
                if len(args)!=3:raise ValueError("vertex arity")
                return h
            lo,hi=map(Fraction,args[3:5])
            if lo>hi:raise ValueError("ordered closed domain")
            xs=[lo,hi]+([h] if lo<=h<=hi else [])
            ys=[a*x*x+b*x+c for x in xs]
            if kind=="range":
                if len(args)!=5:raise ValueError("range arity")
                return (Interval(min(ys),max(ys),True,True),)
            if len(args)!=6 or args[5] not in ("min","max"):raise ValueError("extreme contract")
            return (min if args[5]=="min" else max)(ys)
        p=normalize(args[0])
        if not p:raise ValueError("zero polynomial has no degree or finite multiplicity")
        n=max(p)
        if kind=="degree" and len(args)==1:return Fraction(n)
        if kind=="leading" and len(args)==1:return p[n]
        if kind=="end" and len(args)==2 and args[1] in (-1,1):
            if n==0:raise ValueError("nonconstant polynomial required")
            v=p[n]*args[1]**n
            return Fraction((v>0)-(v<0))
        if kind=="multiplicity" and len(args)==2:
            x=Fraction(args[1]);count=0
            while max(p)>0:
                q,rem=_synthetic(p,x)
                if rem:break
                p=q;count+=1
            return Fraction(count)
        raise ValueError("polynomial operation")
    if op=="rational_point":
        if len(expr)!=5 or expr[1] not in ("kind","hole"):raise ValueError("rational point contract")
        kind,n,d,raw=expr[1:];x=Fraction(raw)
        p,q=normalize(n),normalize(d)
        if not p or not q:raise ValueError("nonzero polynomial operands required")
        def strip(t):
            count=0
            while max(t)>0:
                z,rem=_synthetic(t,x)
                if rem:break
                t=z;count+=1
            return count,t
        a,p=strip(p);b,q=strip(q)
        if not b:raise ValueError("point is not excluded")
        if kind=="kind":return Fraction(1 if a>=b else 2)
        if a<b:raise ValueError("pole has no finite hole height")
        if a>b:return Fraction(0)
        def ev(t):return sum(v*x**i for i,v in t.items())
        return ev(p)/ev(q)
    if op=="function_exact":
        kind=expr[1];args=expr[2:]
        def points(values):return canonical([Interval(x,x,True,True) for x in values])
        def contains(i,x):return (i.lo is None or x>i.lo or x==i.lo and i.lc) and (i.hi is None or x<i.hi or x==i.hi and i.hc)
        def ev(p,x):return sum(v*x**i for i,v in p.items())
        def segs(raw):
            if not isinstance(raw,list) or not 1<=len(raw)<=16:raise ValueError("segment count")
            out=[]
            for x,y,z,w,lc,hc in raw:
                x,y,z,w=map(Fraction,(x,y,z,w))
                if x>=z or type(lc) is not bool or type(hc) is not bool:raise ValueError("segment contract")
                out.append((x,y,z,w,lc,hc))
            return out
        def project(ss,axis):
            out=[]
            for x,y,z,w,lc,hc in ss:
                if axis==0:out.append(Interval(x,z,lc,hc))
                elif axis==1:out.append(Interval(y,w,lc,hc) if y<w else Interval(w,y,hc,lc) if y>w else Interval(y,y,True,True))
                else:raise ValueError("projection axis")
            return canonical(out)
        if kind=="is_function":
            domain,pairs=args;D=set(map(Fraction,domain));images={x:set() for x in D}
            for x,y in pairs:
                x,y=map(Fraction,(x,y))
                if x not in D:return Fraction(0)
                images[x].add(y)
            return Fraction(all(len(v)==1 for v in images.values()))
        if kind=="poly_value":return ev(normalize(args[0]),Fraction(args[1]))
        if kind=="preimage":
            p=add(normalize(args[0]),{0:Fraction(args[1])},-1)
            if not p:return parse_interval("R")
            if max(p)==2:return exact(["quadratic",str(p[2]),str(p.get(1,0)),str(p.get(0,0))],depth+1)
            return points(rational_roots(p))
        if kind in ("projection","segment_rate","segment_value","extrema_places"):
            ss=segs(args[0])
            if kind=="projection":return project(ss,args[1])
            if kind=="segment_rate":
                x,y,z,w,_,_=ss[args[1]];return (w-y)/(z-x)
            if kind=="segment_value":
                t=Fraction(args[1]);values={y+(w-y)*(t-x)/(z-x) for x,y,z,w,lc,hc in ss if contains(Interval(x,z,lc,hc),t)}
                if len(values)!=1:raise ValueError("undefined or ambiguous image")
                return values.pop()
            mode=args[1]
            if mode not in ("min","max"):raise ValueError("extremum")
            target=(min if mode=="min" else max)(v for x,y,z,w,lc,hc in ss for v in (y,w))
            result=[]
            for x,y,z,w,lc,hc in ss:
                if y==w==target:result.append(Interval(x,z,lc,hc))
                elif y==target and lc:result.append(Interval(x,x,True,True))
                elif w==target and hc:result.append(Interval(z,z,True,True))
            return canonical(result)
        if kind=="affine_set":
            source,a,b=args;a,b=map(Fraction,(a,b))
            if not a:raise ValueError("nonzero scale required")
            result=[]
            for i in parse_interval(source):
                lo=None if i.lo is None else a*i.lo+b;hi=None if i.hi is None else a*i.hi+b
                result.append(Interval(lo,hi,i.lc,i.hc) if a>0 else Interval(hi,lo,i.hc,i.lc))
            return canonical(result)
        if kind in ("generator_set","generator_parity"):
            name=args[0]
            generators={"identity":("R","R",2),"constant":("R","[1,1]",1),"absolute":("R","[0,inf)",1),"square":("R","[0,inf)",1),"cube":("R","R",2),"sqrt":("[0,inf)","[0,inf)",0),"reciprocal":("(-inf,0) union (0,inf)","(-inf,0) union (0,inf)",2)}
            if name not in generators:raise ValueError("generator")
            dom,rng,parity=generators[name]
            if kind=="generator_parity":return Fraction(parity)
            if args[1] not in ("domain","range"):raise ValueError("set kind")
            return parse_interval(dom if args[1]=="domain" else rng)
        if kind.startswith("piecewise_"):
            raw=args[0]
            if not 1<=len(raw)<=16:raise ValueError("piece count")
            pieces=[(parse_interval(domain),Fraction(m),Fraction(b)) for domain,m,b in raw]
            if kind=="piecewise_domain":return canonical([i for domain,m,b in pieces for i in domain])
            t=Fraction(args[1]);values=[m*t+b for domain,m,b in pieces if any(contains(i,t) for i in domain)]
            if kind=="piecewise_count":return Fraction(len(values))
            if kind=="piecewise_agreement":return Fraction(bool(values) and len(set(values))==1)
            if kind=="piecewise_value":
                if len(set(values))!=1:raise ValueError("undefined or ambiguous image")
                return values[0]
        raise ValueError("function operation")
    if op=="geometry":
        kind=expr[1]
        p=tuple(map(Fraction,expr[2]))
        if len(p)!=2:raise ValueError("point arity")
        if kind=="quadrant":
            x,y=p
            return Fraction(0 if not x or not y else 1 if x>0 and y>0 else 2 if x<0 and y>0 else 3 if x<0 else 4)
        if kind=="reflection":
            axis,i=expr[3:]
            if axis not in ("x","y","origin") or i not in (0,1):raise ValueError("reflection")
            return -p[i] if axis=="origin" or (axis=="x" and i==1) or (axis=="y" and i==0) else p[i]
        q=tuple(map(Fraction,expr[3]))
        if len(q)!=2:raise ValueError("point arity")
        dx,dy=q[0]-p[0],q[1]-p[1]
        if kind=="delta":return (dx,dy)[expr[4]]
        if kind=="distance_squared":return dx*dx+dy*dy
        if kind=="endpoint":return 2*q[expr[4]]-p[expr[4]]
        if kind=="slope_class":
            if not dx and not dy:raise ValueError("coincident points")
            return Fraction(1 if not dx else 0 if not dy else 2)
        if not dx:raise ValueError("undefined slope")
        m=dy/dx;b=p[1]-m*p[0]
        if kind=="slope":return m
        if kind=="intercept":return b
        if kind=="line_value":return m*Fraction(expr[4])+b
        if kind=="zero":
            if not m:raise ValueError("constant line")
            return -b/m
        if kind=="model_domain":
            if m>=0 or b<0:raise ValueError("depletion model required")
            return (Interval(Fraction(0),-b/m,True,True),)
        raise ValueError("geometry operation")
    if op=="line_geometry":
        kind=expr[1];a,b,*rest=map(Fraction,expr[2])
        if not a and not b:raise ValueError("zero normal")
        if kind=="constant":
            x,y=map(Fraction,expr[3]);return a*x+b*y
        (k,)=rest
        if kind=="residual":
            x,y=map(Fraction,expr[3]);return a*x+b*y-k
        if kind=="intercept":
            i=expr[3]
            if i not in (0,1) or not (a,b)[i]:raise ValueError("nonunique or absent intercept")
            return k/(a,b)[i]
        d,e,f=map(Fraction,expr[3])
        if not d and not e:raise ValueError("zero normal")
        det=a*e-b*d;dot=a*d+b*e
        if kind=="det":return det
        if kind=="dot":return dot
        if kind=="relation":
            if not det:return Fraction(0 if a*f==d*k and b*f==e*k else 1)
            return Fraction(2 if not dot else 3)
        raise ValueError("line operation")
    if op=="integer_capacity":
        if len(expr)!=5 or type(expr[4]) is not bool:raise ValueError("capacity contract")
        budget,fixed,price=map(Fraction,expr[1:4])
        if fixed<0 or price<=0 or budget<fixed or (expr[4] and budget==fixed):raise ValueError("no feasible nonnegative capacity")
        upper=(budget-fixed)/price
        return Fraction(math.ceil(upper)-1 if expr[4] else math.floor(upper))
    if op=="absolute_inequality":
        if len(expr)!=5:raise ValueError("absolute inequality arity")
        a,b,k=map(Fraction,expr[1:4]);rel=expr[4]
        if not a or rel not in ("<","<=",">",">="):raise ValueError("absolute inequality")
        if k<0:return parse_interval("R") if rel.startswith(">") else ()
        center=-b/a;radius=k/abs(a)
        if not radius:
            point=(Interval(center,center,True,True),)
            return {"<":(),"<=":point,">":complement(point),">=":parse_interval("R")}[rel]
        closed="=" in rel
        inside=(Interval(center-radius,center+radius,closed,closed),)
        if rel.startswith("<"):return inside
        return complement((Interval(center-radius,center+radius,not closed,not closed),))
    if op=="rational_sign":
        if len(expr)!=3:raise ValueError("sign arity")
        r=rational_normalize(expr[1]);x=Fraction(expr[2])
        if x in r.excluded:raise ValueError("excluded evaluation")
        def ev(p):return sum(v*x**i for i,v in p.items())
        value=ev(r.numerator)/ev(r.denominator)
        return Fraction((value>0)-(value<0))
    if op=="rational_inequality":
        if len(expr)!=3 or expr[2] not in ("<","<=",">",">="):raise ValueError("rational inequality")
        r=rational_normalize(expr[1]);rel=expr[2]
        excluded=canonical([Interval(x,x,True,True) for x in r.excluded])
        if not r.numerator:return complement(excluded) if "=" in rel else ()
        def multiplicities(p):
            result={}
            for root in rational_roots(p):
                q=p;count=0
                while max(q,default=0)>0:
                    nxt,rem=_synthetic(q,root)
                    if rem:break
                    q=nxt;count+=1
                result[root]=count
            return result
        n,d=multiplicities(r.numerator),multiplicities(r.denominator)
        factors=[[str(x),n.get(x,0),d.get(x,0)] for x in sorted(set(n)|set(d))]
        leading=1 if r.numerator[max(r.numerator)]/r.denominator[max(r.denominator)]>0 else -1
        signs=exact(["sign_regions",factors,leading,rel],depth+1)
        return intersection(signs,complement(excluded))
    if op=="linear_solutions":
        if len(expr)!=5:raise ValueError("linear arity")
        a,b,c,d=map(Fraction,expr[1:])
        if a==c:return parse_interval("R") if b==d else ()
        x=(d-b)/(a-c)
        return canonical([Interval(x,x,True,True)])
    if op=="discriminant":
        if len(expr)!=4:raise ValueError("quadratic arity")
        a,b,c=map(Fraction,expr[1:])
        if not a:raise ValueError("quadratic required")
        return b*b-4*a*c
    if op=="rational_solutions":
        if len(expr)!=3:raise ValueError("equation arity")
        p=rational_normalize("("+expr[1]+")-("+expr[2]+")")
        excluded=canonical([Interval(x,x,True,True) for x in p.excluded])
        if not p.numerator:return complement(excluded)
        # Negative quadratic discriminant proves there are no real roots.
        # Keep the bounded rational-root policy for every other case; an
        # unsupported positive irrational root must not become an empty set.
        if max(p.numerator)==2:
            a=p.numerator[2];b=p.numerator.get(1,Fraction(0));c=p.numerator.get(0,Fraction(0))
            if b*b-4*a*c<0:return ()
        return canonical([Interval(x,x,True,True) for x in rational_roots(p.numerator) if x not in p.excluded])
    if op=="biquadratic_solutions":
        if len(expr)!=4:raise ValueError("biquadratic arity")
        a,b,c=map(Fraction,expr[1:])
        if not a:raise ValueError("biquadratic required")
        us=exact(["quadratic",str(a),str(b),str(c)],depth+1)
        xs=set()
        for u in us:
            if u.lo>=0:
                root=exact(["sqrt",str(u.lo)],depth+1)
                xs.update((root,-root))
        return canonical([Interval(x,x,True,True) for x in xs])
    if op=="radical_solutions":
        if len(expr)!=5:raise ValueError("radical equation arity")
        a,b,c,d=map(Fraction,expr[1:])
        if not c:raise ValueError("nonconstant right member required")
        candidates=exact(["quadratic",str(c*c),str(2*c*d-a),str(d*d-b)],depth+1)
        return canonical([i for i in candidates if a*i.lo+b>=0 and c*i.lo+d>=0 and (c*i.lo+d)**2==a*i.lo+b])
    if op=="absolute_solutions":
        if len(expr)!=4:raise ValueError("absolute equation arity")
        a,b,k=map(Fraction,expr[1:])
        if not a:raise ValueError("nonconstant interior required")
        if k<0:return ()
        return canonical([Interval(x,x,True,True) for x in {(-b+k)/a,(-b-k)/a}])
    if op=="rational_exclusions":
        if len(expr)!=2:raise ValueError("rational arity")
        return canonical([Interval(x,x,True,True) for x in rational_normalize(expr[1]).excluded])
    if op=="rational_coef":
        if len(expr)!=4 or expr[2] not in ("n","d") or type(expr[3]) is not int or not 0<=expr[3]<=16:raise ValueError("rational coefficient")
        n,d,_=rational_key(expr[1])
        return dict(n if expr[2]=="n" else d).get(expr[3],Fraction(0))
    if op=="lcd_degree":
        if len(expr)!=3:raise ValueError("lcd arity")
        a,b=map(normalize,expr[1:])
        if not a or not b:raise ValueError("zero denominator")
        u,v=a,b
        while v:u,v=v,_remainder(u,v)
        return Fraction(max(a)+max(b)-max(u))
    if op=="radical_real":
        if len(expr)!=2:raise ValueError("radical arity")
        try:parse_radical(expr[1])
        except NonReal:return Fraction(0)
        return Fraction(1)
    if op=="radical_rational":
        if len(expr)!=2:raise ValueError("radical arity")
        value=parse_radical(expr[1])
        if any(k for k in value):raise ValueError("rational value required")
        return value.get((),Fraction(0))
    if op=="radical_coef":
        if len(expr)!=3:raise ValueError("radical coefficient arity")
        value,basis=map(parse_radical,expr[1:])
        if len(basis)!=1:raise ValueError("single radical basis required")
        (key,scale),=basis.items()
        if scale!=1:raise ValueError("unit radical basis required")
        return value.get(key,Fraction(0))
    if op in ("poly_coef","poly_count"):
        if len(expr)!=(3 if op=="poly_coef" else 2):raise ValueError("polynomial arity")
        p=normalize(expr[1])
        if op=="poly_count":return Fraction(len(p))
        n=expr[2]
        if type(n) is not int or not 0<=n<=16:raise ValueError("exponent")
        return p.get(n,Fraction(0))
    if op=="division_coef":
        if len(expr)!=5 or expr[3] not in ("q","r") or type(expr[4]) is not int or not 0<=expr[4]<=16:raise ValueError("division contract")
        p,d=normalize(expr[1]),normalize(expr[2]);q={}
        if not d:raise ValueError("zero divisor")
        while p and max(p)>=max(d):
            n=max(p)-max(d);k=p[max(p)]/d[max(d)]
            q[n]=k;p=add(p,mul(d,{n:k}),-1)
        return (q if expr[3]=="q" else p).get(expr[4],Fraction(0))
    if op=="log_power":
        if len(expr)!=3:raise ValueError("log power arity")
        a,b=[exact(x,depth+1) for x in expr[1:]]
        if not isinstance(a,Fraction) or not isinstance(b,Fraction) or a<=0 or a==1 or b<=0:raise ValueError("log domain")
        for k in range(-12,13):
            if a**k==b:return Fraction(k)
        raise ValueError("noninteger or out-of-bound logarithm outside bridge contract")
    if op=="images":
        if len(expr)!=3 or not isinstance(expr[1],list) or len(expr[1])>32:raise ValueError("relation contract")
        x=exact(expr[2],depth+1);outputs=set()
        for p in expr[1]:
            if not isinstance(p,list) or len(p)!=2:raise ValueError("ordered pair")
            a,b=[exact(q,depth+1) for q in p]
            if not isinstance(a,Fraction) or not isinstance(b,Fraction):raise ValueError("rational pair")
            if a==x:outputs.add(b)
        return Fraction(len(outputs))
    if op=="interval":return parse_interval(expr[1])
    if op=="finite":
        roots=[exact(x,depth+1) for x in expr[1:]]
        return canonical([Interval(x,x,True,True) for x in roots])
    if op in ("intersection","union","difference"):
        a,b=[parse_interval(x) if isinstance(x,str) else exact(x,depth+1) for x in expr[1:]]
        return intersection(a,b) if op=="intersection" else canonical(a+b) if op=="union" else intersection(a,complement(b))
    if op in ("quadratic","nonnegative_roots"):
        a,b,c=map(Fraction,expr[1:]);d=b*b-4*a*c
        if d<0:return ()
        n,k=math.isqrt(d.numerator),math.isqrt(d.denominator)
        if n*n!=d.numerator or k*k!=d.denominator:raise ValueError("nonrational roots outside bridge contract")
        roots=[(-b+sign*Fraction(n,k))/(2*a) for sign in (-1,1)]
        if op=="nonnegative_roots":roots=[x for x in roots if x>=0]
        return canonical([Interval(x,x,True,True) for x in roots])
    if op=="affine":
        a,b=map(Fraction,expr[1:3]);rel=expr[3]
        if rel not in ("<","<=",">",">="):raise ValueError("affine contract")
        if not a:
            truth={"<":b<0,"<=":b<=0,">":b>0,">=":b>=0}[rel]
            return parse_interval("R") if truth else ()
        if a<0:rel={"<":">","<=":">=",">":"<",">=":"<="}[rel]
        x=-b/a;closed="=" in rel
        return (Interval(None,x,False,closed),) if rel.startswith("<") else (Interval(x,None,closed,False),)
    if op=="sign_regions":
        factors,leading,rel=expr[1:]
        if leading not in (-1,1) or rel not in ("<","<=",">",">="):raise ValueError("sign contract")
        fs=sorted((Fraction(x),n,d) for x,n,d in factors)
        if len({x for x,n,d in fs})!=len(fs):raise ValueError("duplicate root")
        sign=leading;right=None;parts=[]
        wanted=1 if rel.startswith(">") else -1
        for x,n,d in reversed(fs):
            if sign==wanted:parts.append(Interval(x,right))
            if n and not d and "=" in rel:parts.append(Interval(x,x,True,True))
            if (n+d)%2:sign=-sign
            right=x
        if sign==wanted:parts.append(Interval(None,right))
        return canonical(parts)
    if not 2<=len(expr)<=3:raise ValueError("expression")
    a=exact(expr[1],depth+1)
    if op=="sgn" and len(expr)==2:return Fraction((a>0)-(a<0))
    if op=="floor" and len(expr)==2:return Fraction(math.floor(a))
    if op=="abs" and len(expr)==2:return abs(a)
    if op=="sqrt" and len(expr)==2:
        if a<0:raise ValueError("negative radicand")
        n,d=math.isqrt(a.numerator),math.isqrt(a.denominator)
        if n*n!=a.numerator or d*d!=a.denominator:raise ValueError("nonrational square root outside bridge contract")
        return Fraction(n,d)
    if len(expr)!=3:raise ValueError("arity")
    b=exact(expr[2],depth+1)
    if op=="+":return a+b
    if op=="-":return a-b
    if op=="*":return a*b
    if op=="/":return a/b
    if op=="max":return max(a,b)
    if op=="pow" and b.denominator==1 and abs(b)<=12:return a**int(b)
    raise ValueError("operation")

def parse(value):
    if not isinstance(value,str) or not re.fullmatch(r"[+-]?\d{1,12}(?:/\d{1,12}|\.\d{1,12})?",value.strip()):raise ValueError("exact rational required")
    try:return Fraction(value.strip())
    except ZeroDivisionError:raise ValueError("zero denominator") from None

def answer_text(value):
    if not isinstance(value,tuple):return str(value)
    if not value:return "vacio"
    return " union ".join(("[" if i.lc else "(")+("-inf" if i.lo is None else str(i.lo))+","+
                          ("inf" if i.hi is None else str(i.hi))+("]" if i.hc else ")") for i in value)

def parsed(value,target):
    if isinstance(target,tuple):
        try:return parse_interval(value)
        except (TypeError,ZeroDivisionError):raise ValueError("interval required") from None
    return parse(value)

def check(value,expr):
    target=exact(expr)
    return parsed(value,target)==target

class Store(SessionStore):
    def __init__(self,path):
        super().__init__(path)
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS mm110_bridge_sessions (learner TEXT PRIMARY KEY,payload TEXT NOT NULL)")
    def _run(self,learner,fn):
        if not isinstance(learner,str) or not learner or len(learner)>128:raise ValueError("learner")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                row=db.execute("SELECT payload FROM mm110_bridge_sessions WHERE learner=?",(learner,)).fetchone()
                s=json.loads(row[0]) if row else {"revision":REVISION,"groups":{}}
                if s["revision"]!=REVISION:raise ValueError("revision")
                result=fn(s["groups"])
                db.execute("INSERT INTO mm110_bridge_sessions VALUES (?,?) ON CONFLICT(learner) DO UPDATE SET payload=excluded.payload",(learner,json.dumps(s,ensure_ascii=False)))
                db.commit();return result
            except BaseException:db.rollback();raise
    @staticmethod
    def _view(f,a):
        g=ALL_GROUPS[f];phase=a["phase"]
        view={"family":f,"title":g["title"],"phase":phase,"training_only":True,"eligible_evidence":False}
        if phase=="PREDICT":view.update(stimulus=g["stimulus"],prompt=g["prediction"]["prompt"],answer_kind="interval" if isinstance(exact(g["prediction"]["expr"]),tuple) else "rational")
        elif phase=="BUILD":view.update(stimulus=g["stimulus"],organizer=g["organizer"],rows=[r["label"] for r in g["rows"]],prediction_accepted=a["prediction_accepted"])
        elif phase=="EXPLAIN":view.update(stimulus=g["stimulus"],organizer=g["organizer"],rows=[r["label"] for r in g["rows"]],values=a["values"],choices=[g["choices"][i] for i in a["order"]])
        elif phase=="REFLECT":
            reflection=WITHDRAWAL_REVISIONS.get(f,{}).get("reflection")
            view.update(explanation=g["explanation"]+" "+reflection if reflection else g["explanation"])
        elif phase=="WITHDRAW":
            exercise=withdrawal_spec(f,a)
            view.update(prompt=exercise["prompt"],answer_kind="interval" if isinstance(exact(exercise["expr"]),tuple) else "rational")
        elif phase=="DONE":view.update(withdrawal_accepted=a["withdrawal_accepted"],route=g["route"],explanation=g["explanation"])
        if phase in ("BUILD","EXPLAIN"):
            view["row_kinds"]=["interval" if isinstance(exact(r["expr"]),tuple) else "rational" for r in g["rows"]]
            if g.get("visual"):view["visual"]=g["visual"]
            if g.get("visual_spec"):view["visual_spec"]=g["visual_spec"]
        if phase=="DONE":
            feedback=withdrawal_spec(f,a).get("feedback")
            if feedback:view["withdrawal_feedback"]=feedback
            if a.get("recovery_probe_observation") in ("NEW_ACCEPTED_PROBE","NO_NEW_ACCEPTED_PROBE"):
                view["recovery_observation"]={"authority":"FORMATIVE_ONLY",
                    "probe":a["recovery_probe_observation"],"construction_corrected":True,
                    "transfer":"ACCEPTED" if a["withdrawal_accepted"] else "NOT_ACCEPTED"}
        return view
    def report(self,u):
        return self._run(u,lambda s:[{"family":f,"title":g["title"],"phase":s.get(f,{}).get("phase","NOT_STARTED")} for f,g in ALL_GROUPS.items()])
    def start(self,u,f):
        if not isinstance(f,str) or f not in ALL_GROUPS:raise ValueError("family")
        def run(s):
            if f not in s:
                order=list(range(3));secrets.SystemRandom().shuffle(order)
                s[f]={"phase":"PREDICT","order":order,"tries":0}
            return self._view(f,s[f])
        return self._run(u,run)
    def submit(self,u,f,phase,data,*,probe_accepted_count=None):
        if not isinstance(f,str) or f not in ALL_GROUPS or not isinstance(data,dict):raise ValueError("family/data")
        if probe_accepted_count is not None and (phase!="BUILD" or type(probe_accepted_count) is not int or probe_accepted_count<0):
            raise ValueError("probe observation")
        def run(s):
            a=s[f];g=ALL_GROUPS[f]
            if a["phase"]!=phase:raise ValueError("stale phase")
            if phase in ("PREDICT","WITHDRAW") and set(data)=={"answer"}:
                value=data["answer"]
                if not isinstance(value,str) or len(value)>1024:raise ValueError("answer format")
                predicting=phase=="PREDICT"
                exercise=g["prediction"] if predicting else withdrawal_spec(f,a)
                target=exact(exercise["expr"])
                try:
                    accepted=parsed(value,target)==target
                except ValueError:
                    return {**self._view(f,a),"answer_status":"FORMAT"}
                a["prediction_accepted" if predicting else "withdrawal_accepted"]=accepted
                a["phase"]="BUILD" if predicting else "DONE"
            elif phase=="BUILD" and set(data)=={"values"}:
                values=data["values"]
                if not isinstance(values,list) or len(values)!=len(g["rows"]):raise ValueError("row count")
                targets=[exact(r["expr"]) for r in g["rows"]]
                # Keep the request schema strict. A malformed mathematical
                # string is formative feedback, not a malformed JSON payload.
                if any(not isinstance(v,str) or len(v)>1024 for v in values):
                    raise ValueError("row value format")
                entered=[];statuses=[]
                for value,target in zip(values,targets):
                    try:
                        result=parsed(value,target)
                    except ValueError:
                        entered.append(None);statuses.append("FORMAT")
                    else:
                        entered.append(result)
                        statuses.append("CORRECT" if result==target else "REVISE")
                correct=[status=="CORRECT" for status in statuses]
                if not all(correct):
                    # Do not expose targets, parsed answers, or completed
                    # values until every cell is exact.
                    a["tries"]=min(1000,a["tries"]+1)
                    # Observe repeated valid mismatches at the same cell, not
                    # a presumed misconception. Persist only cell indices.
                    # A format error breaks the comparison; legacy sessions
                    # without indices do not infer a history from tries.
                    format_error="FORMAT" in statuses
                    wrong=[] if format_error else [i for i,status in enumerate(statuses) if status=="REVISE"]
                    repeated=sorted(set(wrong)&set(a.get("previous_wrong_cells",[])))
                    a["previous_wrong_cells"]=wrong
                    response={**self._view(f,a),"row_correct":correct,"row_status":statuses,
                            "feedback":"Revisa las celdas marcadas. Corrige primero el formato, después comprueba cada operación." if format_error else "Revisa las celdas marcadas. Pista: "+build_review_hint(f)}
                    if repeated:
                        if probe_accepted_count is not None and "recovery_probe_baseline" not in a:
                            a["recovery_probe_baseline"]=probe_accepted_count
                        response["recovery"]={"authority":"ADVISORY_ONLY","kind":"REPEATED_VALID_MISMATCH",
                                              "cells":repeated,"probe_group":f[:3]}
                    return response
                a.pop("previous_wrong_cells",None)
                baseline=a.pop("recovery_probe_baseline",None)
                if baseline is not None and probe_accepted_count is not None and probe_accepted_count>=baseline:
                    a["recovery_probe_observation"]="NEW_ACCEPTED_PROBE" if probe_accepted_count>baseline else "NO_NEW_ACCEPTED_PROBE"
                a["values"]=[answer_text(v) for v in entered];a["phase"]="EXPLAIN"
            elif phase=="EXPLAIN" and set(data)=={"reason"}:
                n=data["reason"]
                if type(n) is not int or not 0<=n<3:raise ValueError("reason")
                if a["order"][n]!=0:return {**self._view(f,a),"feedback":"Revisa la justificación: los resultados de la tabla deben corresponder a la regla general."}
                a["phase"]="REFLECT"
            elif phase=="REFLECT" and not data:
                # Keep the exercise already shown to an in-progress or finished learner.
                if f in WITHDRAWAL_REVISIONS:
                    a["withdrawal_revision"] = (
                        WITHDRAWAL_SUCCESSOR if "successor" in WITHDRAWAL_REVISIONS[f]
                        else WITHDRAWAL_REVISION
                    )
                a["phase"]="WITHDRAW"
            else:raise ValueError("invalid phase or payload")
            return self._view(f,a)
        return self._run(u,run)
