"""First persistent routes C1/C2, revision-bound; local evidence only.

Single HTTPServer serializes native and expansion requests. No external deployment.
Autonomous wrong answers consume a reserved original; exhausted stages stay open.
"""
import json,sqlite3,secrets
from contextlib import closing
from mm110_expansion_foundations import design,REVISION
from mm110_expansion_oracle import verify,rational,Invalid

STAGES=("A","B","C1","C2","T")
FAMILIES=("P19-C1","P19-C2","P19-C3","P19-S1","P19-S2","P19-S3","P19-S4")
def item(f,s,n,prompt,fields,checks,reason,distractors,feedback):
    # Stable reasons, with different correct positions across stages.
    choices=list(distractors);k=(STAGES.index(s)+n)%3;choices.insert(k,reason)
    return dict(id=f+"-"+s+"-"+str(n),family=f,stage=s,prompt=prompt,fields=fields,checks=checks,choices=choices,reason=k,feedback=feedback)
def cf(label):return {"label":label,"format":"complex"}
def roots(label):return {"label":label,"format":"roots"}
def coeff(label):return {"label":label,"format":"coeff"}
def cx(op,l,r):return ("complex",{"op":op,"left":l,"right":r})
def quad(a,b,c):return ("quadratic",[a,b,c])
def poly(a,b,c):return ("polynomial_identity",{"coefficients":[a,b,c],"up_to_scale":False})
C="P19-C1";D="P19-C2"
BANK=(
item(C,"A",1,"Sean z=2+3i y w=4−i. Construye z+w, zw y el conjugado de z. Distribuye cada producto y reduce i².",[cf("z+w"),cf("zw"),cf("Conjugado de z")],[cx("add",[2,3],[4,-1]),cx("mul",[2,3],[4,-1]),cx("mul",[2,-3],[1,0])],"i²=−1 y el conjugado invierte solo la componente imaginaria.",["i²=1 y el conjugado cambia ambas componentes.","Se multiplican solo las partes reales."],"Distribuye los cuatro términos; agrupa las partes reales e imaginarias. El conjugado conserva la parte real."),
item(C,"B",1,"Un compañero afirma que (3+2i)/(1−i) se obtiene dividiendo las componentes por separado. Corrige el cociente.",[cf("Cociente")],[cx("div",[3,2],[1,-1])],"Multiplicar por el conjugado del divisor produce un denominador real no nulo.",["Se dividen las componentes independientemente.","La parte imaginaria del divisor se elimina sin modificar el numerador."],"Multiplica numerador y denominador por 1+i; el denominador es 1²+1²."),
item(C,"C1",1,"Calcula (−3+2i)(4+5i).",[cf("Producto")],[cx("mul",[-3,2],[4,5])],"El término i² se reduce a −1.",["i² se reduce a 1.","Los productos cruzados se cancelan siempre."],"Distribuye y usa i²=−1; conserva ambos productos cruzados."),
item(C,"C1",2,"Calcula (2−3i)(3+2i).",[cf("Producto")],[cx("mul",[2,-3],[3,2])],"El término i² aporta a la parte real.",["El término i² aporta a la parte imaginaria.","Solo se multiplican partes iguales."],"Agrupa los cuatro productos en sus componentes."),
item(C,"C2",1,"Calcula (7−i)/(2+3i).",[cf("Cociente")],[cx("div",[7,-1],[2,3])],"El denominador tras conjugar es 2²+3²>0.",["El denominador tras conjugar es 2²−3².","Se divide real entre real e imaginario entre imaginario."],"El conjugado elimina el término imaginario del denominador."),
item(C,"C2",2,"Calcula (−2+5i)/(4−i).",[cf("Cociente")],[cx("div",[-2,5],[4,-1])],"El producto del divisor con su conjugado es 4²+1².",["El conjugado del divisor es −4+i.","El denominador se conserva como 4−i."],"Multiplica arriba y abajo por 4+i."),
item(C,"T",1,"Un factor complejo desconocido z cumple (2−i)z=5+10i. Recupera z.",[cf("Factor z")],[cx("div",[5,10],[2,-1])],"El factor conocido es no nulo; dividir y comprobar el producto recupera z.",["Se resta 2−i de ambos miembros.","Se divide solo la parte real."],"El cociente debe reproducir el producto original."),
item(C,"T",2,"Un factor complejo desconocido z cumple (1+3i)z=−7+9i. Recupera z.",[cf("Factor z")],[cx("div",[-7,9],[1,3])],"La división por 1+3i es válida porque su norma cuadrada es positiva.",["El factor desconocido es el conjugado del producto.","La ecuación requiere dos divisiones independientes."],"Comprueba el resultado multiplicándolo por el factor conocido."),
item(D,"A",1,"Para x²−4x+8=0, calcula las raíces en C. Usa D=b²−4ac y la fórmula cuadrática.",[roots("Raíces y multiplicidad")],[quad(1,-4,8)],"D<0 genera dos raíces conjugadas no reales.",["D<0 elimina todas las raíces en C.","D<0 significa una raíz real doble."],"En R no hay intersecciones; en C el radical negativo se representa con i."),
item(D,"B",1,"Una solución propuesta para x²+2x+5=0 es −1+2i únicamente. Completa el conjunto en C.",[roots("Conjunto completo")],[quad(1,2,5)],"Los coeficientes reales exigen el conjugado de un cero no real.",["Basta escoger el signo positivo de la fórmula.","El discriminante negativo implica conjunto vacío en C."],"El signo ± y la conjugación producen dos raíces distintas."),
item(D,"C1",1,"Resuelve x²−2x+7=0 en C.",[roots("Raíces y multiplicidad")],[quad(1,-2,7)],"El radical negativo admite dos signos imaginarios.",["El radical negativo se reemplaza por su valor absoluto real.","Una cuadrática no puede tener raíces no reales."],"Normaliza el radical y verifica ambas raíces."),
item(D,"C1",2,"Resuelve 2x²+4x+7=0 en C.",[roots("Raíces y multiplicidad")],[quad(2,4,7)],"El denominador 2a divide toda la expresión de la fórmula.",["El denominador divide solo el término real.","Se omite el signo negativo de b."],"Conserva el denominador tanto en la parte real como en la imaginaria."),
item(D,"C2",1,"Resuelve 2x²−8x+8=0 y x²−5x+6=0. Distingue multiplicidades.",[roots("Primera ecuación"),roots("Segunda ecuación")],[quad(2,-8,8),quad(1,-5,6)],"D=0 da una raíz distinta doble; D>0 da dos raíces reales distintas.",["Una raíz doble se escribe dos veces como raíces distintas.","Ambas ecuaciones tienen raíces no reales."],"La suma de multiplicidades es dos en cada ecuación."),
item(D,"C2",2,"Resuelve 3x²+18x+27=0 y x²−8x+15=0. Distingue multiplicidades.",[roots("Primera ecuación"),roots("Segunda ecuación")],[quad(3,18,27),quad(1,-8,15)],"Una raíz doble tiene multiplicidad dos, no dos valores distintos.",["Toda cuadrática tiene dos valores distintos.","D positivo implica raíz doble."],"Comprueba discriminantes y multiplicidades por separado."),
item(D,"T",1,"Reconstruye la cuadrática de coeficientes reales, coeficiente principal 2 y cero 3−i.",[coeff("Coeficientes a,b,c")],[poly(2,-12,20)],"El otro cero es 3+i y el coeficiente principal fija la escala.",["El otro cero es −3+i.","Se puede omitir el coeficiente principal."],"Multiplica los factores conjugados y aplica la escala pedida."),
item(D,"T",2,"Reconstruye la cuadrática de coeficientes reales, coeficiente principal 3 y cero −2+2i.",[coeff("Coeficientes a,b,c")],[poly(3,12,24)],"Los factores conjugados generan coeficientes reales y el líder fija la escala.",["Se usa el mismo cero dos veces.","El coeficiente principal debe ser siempre 1."],"El producto conjugado tiene término constante igual al módulo cuadrado por el líder.")
)
from mm110_expansion_route_extra import build
BANK+=build(item)
# Keep historical item identities and checks readable; issue successors only.
BANK+=(
    item("P19-S4","C1",3,"Para x≥−1, y<2 y x+y≤4, decide si pertenece cada punto: (−1,1), (1,2), (3,1), (0,0), (4,1). Conserva el orden.",[{"label":"Pertenencia de los cinco puntos","format":"membership","points":[[-1,1],[1,2],[3,1],[0,0],[4,1]]}],[("membership",[[1,0,-1,">="],[0,1,2,"<"],[1,1,4,"<="]])],"La pertenencia exige satisfacer cada desigualdad; la igualdad se admite solo con un comparador inclusivo.",["Basta satisfacer una de las tres desigualdades.","Todas las fronteras se incluyen por ser rectas."],"Sustituye ambas coordenadas en cada condición. Distingue frontera estricta, frontera incluida e incumplimiento de otra restricción."),
    item("P19-S4","C1",4,"Para 2x−y>1, x+2y≤5 y y≥−1, clasifica (1/2,0), (2,3/2), (1,−1), (3,2), (2,0). Conserva el orden.",[{"label":"Pertenencia de los cinco puntos","format":"membership","points":[["1/2",0],[2,"3/2"],[1,-1],[3,2],[2,0]]}],[("membership",[[2,-1,1,">"],[1,2,5,"<="],[0,1,-1,">="]])],"La sustitución exacta permite comprobar la conjunción, incluyendo el caso de igualdad en cada restricción.",["Un punto sobre cualquier frontera queda siempre excluido.","Una desigualdad satisfecha compensa otra que no se cumple."],"Compara cada expresión con su constante sin redondear fracciones. La condición estricta excluye la igualdad."),
    item("P19-C1","C1",3,"Calcula (3−2i)(3+2i) y (3+i)(1+3i). Expresa ambos productos en forma rectangular.",[cf("Primer producto"),cf("Segundo producto")],[cx("mul",[3,-2],[3,2]),cx("mul",[3,1],[1,3])],"Los términos reales y los imaginarios se agrupan por separado después de sustituir i².",["Cada componente de un producto de números no reales debe ser distinta de cero.","La potencia i² se sustituye por 1."],"Distribuye los cuatro términos en cada producto. Una componente puede anularse exactamente; no añadas términos que no existen."),
    item("P19-S1","C2",3,"Determina el conjunto solución completo de −2x−6y=8; x+3y=−4.",[{"label":"Conjunto solución","format":"affine2"}],[("linear2",[[-2,-6,8],[1,3,-4]])],"Las operaciones reversibles permiten comprobar la dependencia y distinguirla de una contradicción.",["La proporcionalidad de los coeficientes basta para concluir inconsistencia.","Dos ecuaciones siempre determinan un punto."],"Comprueba la proporcionalidad de toda la fila ampliada; expresa un punto particular y una base de las direcciones libres."),

    item("P19-S2","C1",3,"Resuelve y+2z=4; 2x−y+z=3; x+y−z=0. Para iniciar la eliminación, intercambia las dos primeras filas. Escribe la primera fila ampliada resultante (x,y,z,constante) y el conjunto solución completo.",[{"label":"Primera fila después del intercambio","format":"row4"},{"label":"Conjunto solución","format":"affine3"}],[("row4_exact",[2,-1,1,3]),("linear3",[[0,1,2,4],[2,-1,1,3],[1,1,-1,0]])],"El intercambio de filas es reversible y evita dividir por un pivote nulo.",["Un pivote cero demuestra inconsistencia.","Se puede intercambiar solo el coeficiente de x sin mover la constante."],"Intercambia la fila completa antes de eliminar; verifica las tres ecuaciones."),
    item("P19-S2","C1",4,"Resuelve 2y−z=1; y+z=5; 3x−y+z=4. Para iniciar la eliminación en la columna x, intercambia la primera y tercera fila. Escribe la nueva primera fila ampliada (x,y,z,constante) y el conjunto solución.",[{"label":"Primera fila después del intercambio","format":"row4"},{"label":"Conjunto solución","format":"affine3"}],[("row4_exact",[3,-1,1,4]),("linear3",[[0,2,-1,1],[0,1,1,5],[3,-1,1,4]])],"Si el primer coeficiente es cero, se busca un pivote no nulo en otra fila y se conserva la equivalencia.",["La primera fila debe dividirse por cero.","Una fila con coeficiente de x nulo se elimina sin comprobarla."],"Mueve también la constante al intercambiar; completa la eliminación y comprueba los residuales."),
    item("P19-S3","C1",3,"Interseca y=2x²−3x−1 e y=2x+2. Expresa las coordenadas como fracciones exactas.",[{"label":"Conjunto de pares ordenados","format":"pairs"}],[("intersection",{"parabola":[2,-3,-1],"line":[-2,1,2]})],"Igualar ambas expresiones determina las abscisas; la ordenada se obtiene sustituyendo cada una.",["La ecuación cuadrática reducida da directamente las dos ordenadas.","Solo debe conservarse la raíz positiva."],"Conserva las dos abscisas exactas y calcula sus correspondientes ordenadas."),
    item("P19-S3","C1",4,"Interseca primero y=2x²+x−1 e y=4x+1. Después interseca y=x²−1 e y=1. Escribe todos los pares exactos para cada sistema.",[{"label":"Primer conjunto de pares","format":"pairs"},{"label":"Segundo conjunto de pares","format":"pairs"}],[("intersection",{"parabola":[2,1,-1],"line":[-4,1,1]}),("intersection",{"parabola":[1,0,-1],"line":[0,1,1]})],"Cada raíz de la igualdad determina una pareja que debe cumplir ambas ecuaciones.",["Una abscisa negativa se descarta aunque satisfaga ambas ecuaciones.","Dos raíces distintas pueden representarse con un solo par."],"Iguala cada par de funciones; conserva las fracciones y radicales exactos, y recupera las ordenadas."),

    item("P19-S3","T",3,"En una prueba de movimiento vertical, dos alturas en metros se modelan por h₁(t)=−t²+5t+2 y h₂(t)=t+2, con t en segundos. La observación comienza después del instante inicial y termina en t=5: 0<t≤5. Determina todos los instantes y alturas de coincidencia dentro de ese intervalo.",[{"label":"Pares (tiempo en s, altura en m)","format":"pairs"}],[("intersection_interval",{"parabola":[-1,5,2],"line":[-1,1,2],"interval":[0,5,False,True]})],"Una solución algebraica solo representa un encuentro observado si cumple el intervalo temporal y ambas ecuaciones.",["Cualquier raíz real cuenta aunque esté fuera del intervalo de observación.","La coincidencia solo exige que las alturas sean positivas."],"Iguala las alturas, calcula los tiempos candidatos y descarta los que no pertenecen al intervalo. Recupera las alturas en metros."),
    item("P19-S3","T",4,"Un elevador sigue el modelo de altura h(t)=t²−6t+12 metros; una plataforma está a 3 metros. El registro comprende 3≤t≤6 segundos. Determina todos los pares (tiempo, altura) de contacto dentro del registro.",[{"label":"Pares (tiempo en s, altura en m)","format":"pairs"}],[("intersection_interval",{"parabola":[1,-6,12],"line":[0,1,3],"interval":[3,6,True,True]})],"Una tangencia produce un solo instante distinto; se comprueba además la inclusión de los extremos del registro.",["Un contacto tangente debe registrarse como dos tiempos diferentes.","Los extremos de cualquier intervalo temporal se excluyen siempre."],"Iguala la altura del elevador a la de la plataforma. Considera multiplicidad, intervalo y altura correspondiente."),

    item("P19-C1","B",2,"Sean z=3+2i y w=1−i. Calcula z−w y z/w. Después determina si z/(0+0i) está definido en C.",[cf("Resta z−w"),cf("Cociente z/w"),{"label":"División por 0+0i","format":"defined"}],[cx("sub",[3,2],[1,-1]),cx("div",[3,2],[1,-1]),("complex_defined",[0,0])],"La resta cambia ambas componentes del sustraendo; el cociente solo existe cuando la norma cuadrada del divisor es distinta de cero.",["Se resta solo la parte real y la división por cero da cero.","Se dividen las componentes por separado, incluso con divisor nulo."],"Distribuye el signo menos en w; racionaliza el divisor no nulo y distingue el caso en que su norma cuadrada es cero."),
    item("P19-S1","C1",3,"Resuelve (1/2)x+(1/3)y=2; (1/4)x−(1/3)y=1. Expresa el conjunto solución completo.",[{"label":"Conjunto solución","format":"affine2"}],[("linear2",[["1/2","1/3",2],["1/4","-1/3",1]])],"Sumar ecuaciones conserva la solución; los denominadores se tratan con aritmética racional exacta.",["Se suman solo los numeradores sin atender denominadores.","Las fracciones hacen que el sistema tenga infinitas soluciones."],"Elimina y, despeja x con el coeficiente racional y comprueba ambas ecuaciones."),
    item("P19-S1","C1",4,"Resuelve (2/3)x−(1/2)y=1; (1/3)x+(1/2)y=2. Expresa el conjunto solución completo.",[{"label":"Conjunto solución","format":"affine2"}],[("linear2",[["2/3","-1/2",1],["1/3","1/2",2]])],"La combinación de ecuaciones elimina una incógnita sin alterar el conjunto común.",["Una ecuación con fracciones no puede resolverse por eliminación.","Cambiar el signo de y sin cambiar la constante es equivalente."],"Opera sobre filas completas y verifica la solución en las ecuaciones originales."),
    item("P19-S3","C2",3,"Determina todos los pares de intersección en cada caso: (I) y=x²−4x+5 e y=1; (II) y=x²+4 e y=2x+1.",[{"label":"Caso I","format":"pairs"},{"label":"Caso II","format":"pairs"}],[("intersection",{"parabola":[1,-4,5],"line":[0,1,1]}),("intersection",{"parabola":[1,0,4],"line":[-2,1,1]})],"La raíz doble determina un solo par; un discriminante negativo no da pares reales.",["La tangencia produce dos puntos distintos.","Toda recta intersecta una parábola real."],"Iguala las expresiones, distingue raíz doble de ausencia real y recupera cada ordenada."),
    item("P19-S3","C2",4,"Determina todos los pares de intersección en cada caso: (I) y=2x²+1 e y=4x−1; (II) y=x²+2 e y=0; (III) y=−x²+5 y x=−2.",[{"label":"Caso I","format":"pairs"},{"label":"Caso II","format":"pairs"},{"label":"Caso III","format":"pairs"}],[("intersection",{"parabola":[2,0,1],"line":[-4,1,-1]}),("intersection",{"parabola":[1,0,2],"line":[0,1,0]}),("intersection",{"parabola":[-1,0,5],"line":[1,0,-2]})],"Una tangencia cuenta como un punto, la ausencia de raíces reales como ninguno, y una recta vertical fija la abscisa.",["Una recta vertical no puede intersectar una parábola.","La raíz doble se cuenta como dos pares distintos."],"Resuelve cada caso por separado; en el vertical sustituye la abscisa directamente."),
    item("P19-S4","C2",3,"Reescribe sin cambiar cada región y clasifícala: (I) −2x≤−4, 3y>3; (II) 2x+2y≤6, −x<0, y≥0.",[{"label":"Restricciones I","format":"region"},{"label":"Clasificación I","format":"region_class"},{"label":"Restricciones II","format":"region"},{"label":"Clasificación II","format":"region_class"}],[("region",[[-2,0,-4,"<="],[0,3,3,">"]]),("region_class",[[-2,0,-4,"<="],[0,3,3,">"]]),("region",[[2,2,6,"<="],[-1,0,0,"<"],[0,1,0,">="]]),("region_class",[[2,2,6,"<="],[-1,0,0,"<"],[0,1,0,">="]])],"La equivalencia conserva comparadores y sentidos; una dirección factible ilimitada distingue una región no acotada.",["Toda región con fronteras estrictas es no acotada.","Dividir una desigualdad por un número negativo conserva el comparador."],"Normaliza las desigualdades, invierte el comparador al dividir por un negativo y analiza si existe una dirección ilimitada."),

    item("P19-C2","A",2,"Para x²−4x+8=0, construye el discriminante D=b²−4ac y luego calcula todas las raíces en C con sus multiplicidades.",[{"label":"Discriminante D","format":"rational"},roots("Raíces y multiplicidad")],[("discriminant",[1,-4,8]),quad(1,-4,8)],"El signo del discriminante distingue las raíces reales de las conjugadas no reales.",["El discriminante negativo implica que no existe solución en C.","El discriminante es b²+4ac."],"Calcula el discriminante antes de interpretar el radical; conserva ambos signos y verifica las raíces."),
    item("P19-C3","A",2,"Un polinomio real tiene cero 1+3i. Construye el factor cuadrático mónico del par conjugado; escribe también el conjugado y el producto de las magnitudes de las componentes imaginarias.",[coeff("Coeficientes del factor cuadrático"),cf("Conjugado"),{"label":"Producto 3·3","format":"rational"}],[poly(1,-2,10),cx("mul",[1,-3],[1,0]),("rational_equal",9)],"Los términos imaginarios se cancelan en el producto de los factores conjugados.",["El conjugado cambia la parte real.","El producto conjugado resta el cuadrado de la magnitud imaginaria."],"Construye el segundo cero y expande (x−1)²+3²; el factor resultante tiene coeficientes reales."),
    item("P19-S1","A",2,"Resuelve 2x+y=8; x−y=1. En la matriz ampliada aplica exactamente F₁←F₁+F₂, conserva F₂ y expresa el conjunto solución.",[{"label":"Matriz después de F₁+F₂","format":"rows2","source_rows":[[2,1,8],[1,-1,1]]},{"label":"Conjunto solución","format":"affine2"}],[("row_steps",{"rows":[[2,1,8],[1,-1,1]],"steps":[[0,1,1]]}),("linear2",[[2,1,8],[1,-1,1]])],"Sumar una fila a otra es reversible y elimina y sin modificar la otra ecuación.",["La matriz inicial ya demuestra la eliminación solicitada.","La constante no se modifica al sumar filas."],"Aplica la suma a todos los elementos de F₁, incluida la constante; verifica ambas ecuaciones."),
    item("P19-S2","A",2,"Resuelve x+y+z=9; 2x+3y+4z=26; x+2y+4z=20. Primero aplica F₂←F₂−2F₁ y F₃←F₃−F₁. Después aplica F₃←F₃−F₂ usando la segunda fila ya modificada. Escribe la matriz tras cada etapa y el conjunto solución.",[{"label":"Matriz tras eliminar x","format":"rows3","source_rows":[[1,1,1,9],[2,3,4,26],[1,2,4,20]]},{"label":"Matriz tras eliminar y","format":"rows3","previous_field":0},{"label":"Conjunto solución","format":"affine3"}],[("row_steps",{"rows":[[1,1,1,9],[2,3,4,26],[1,2,4,20]],"steps":[[1,0,-2],[2,0,-1]]}),("row_steps",{"rows":[[1,1,1,9],[2,3,4,26],[1,2,4,20]],"steps":[[1,0,-2],[2,0,-1],[2,1,-1]]}),("linear3",[[1,1,1,9],[2,3,4,26],[1,2,4,20]])],"La eliminación sucesiva conserva el conjunto solución y produce una matriz triangular con pivotes no nulos.",["Se puede usar la fila F₂ original en la última operación.","Una matriz equivalente cualquiera demuestra las dos etapas pedidas."],"Realiza las operaciones en orden, conserva cada constante y resuelve desde la última fila hacia arriba."),
    item("P19-S3","A",2,"Interseca y=x²−2 e y=x. Resta la recta a la parábola; escribe los coeficientes de la ecuación resultante igualada a cero y recupera todos los pares ordenados.",[coeff("Coeficientes de la diferencia"),{"label":"Conjunto de pares ordenados","format":"pairs"}],[("difference_coefficients",{"parabola":[1,0,-2],"line":[1,0]}),("intersection",{"parabola":[1,0,-2],"line":[-1,1,0]})],"La ecuación de diferencia determina las abscisas; cada ordenada debe satisfacer las dos expresiones originales.",["La ecuación de diferencia ya contiene los pares completos.","Se suman las expresiones de y."],"Resta coeficientes en el orden solicitado y sustituye cada raíz para recuperar y."),

    item("P19-C3","C1",3,"Para P(x)=x³−5x²+12x−8 se conoce el cero 2+2i. Construye el factor cuadrático real mónico, el cociente lineal, el residuo de la división (coeficiente de x y constante, incluso si son cero) y todos los ceros con multiplicidad.",[coeff("Factor cuadrático"),{"label":"Cociente lineal","format":"coeff2"},{"label":"Residuo: coeficiente de x y constante","format":"coeff2"},{"label":"Ceros y multiplicidades","format":"roots4"}],[poly(1,-4,8),("polynomial_identity",{"coefficients":[1,-1],"up_to_scale":False}),("division_remainder",{"dividend":[1,-5,12,-8],"divisor":[1,-4,8]}),("polynomial",[1,-5,12,-8])],"El par conjugado genera un factor real; la división exacta debe dejar residuo cero y recuperar todos los ceros.","El residuo puede ser cualquier constante; basta el cero dado.|El factor cuadrático se construye repitiendo el mismo cero.".split("|"),"Comprueba P=Q·F+R con grado de R menor que dos; la suma de multiplicidades debe ser tres."),
    item("P19-C3","C1",4,"Para P(x)=x³+7x²+17x+15 se conoce el cero −2+i. Construye el factor cuadrático real mónico, el cociente lineal, el residuo de la división (coeficiente de x y constante, incluso si son cero) y todos los ceros con multiplicidad.",[coeff("Factor cuadrático"),{"label":"Cociente lineal","format":"coeff2"},{"label":"Residuo: coeficiente de x y constante","format":"coeff2"},{"label":"Ceros y multiplicidades","format":"roots4"}],[poly(1,4,5),("polynomial_identity",{"coefficients":[1,3],"up_to_scale":False}),("division_remainder",{"dividend":[1,7,17,15],"divisor":[1,4,5]}),("polynomial",[1,7,17,15])],"Los coeficientes reales exigen el conjugado; factor, cociente y residuo reconstruyen exactamente el dividendo.",["Una división con residuo no nulo prueba que el divisor es factor.","El conjugado de −2+i es 2−i."],"Comprueba cada coeficiente al reconstruir el polinomio y verifica que no falten ceros."),
    item("P19-C2","B",2,"Una solución propuesta para x²+2x+5=0 es −1+2i únicamente. Completa las raíces con multiplicidades en C e indica cuántas raíces reales distintas tiene la misma ecuación.",[roots("Conjunto completo en C"),{"label":"Cantidad de raíces reales distintas","format":"rational"}],[quad(1,2,5),("real_root_count",[1,2,5])],"El discriminante negativo excluye raíces en R, no en C; se requieren ambos conjugados.",["El signo positivo basta y la otra raíz es real.","No tener raíz real significa no tener raíz compleja."],"Distingue los universos R y C y conserva los dos signos del radical."),
    item("P19-S1","B",2,"Contrasta los sistemas (I) 3x−6y=9; x−2y=3 y (II) 3x−6y=10; x−2y=3. Expresa cada conjunto solución completo y la constante que queda al aplicar F₁−3F₂ en el segundo sistema.",[{"label":"Conjunto I","format":"affine2"},{"label":"Conjunto II","format":"affine2"},{"label":"Constante reducida II","format":"rational"}],[("linear2",[[3,-6,9],[1,-2,3]]),("linear2",[[3,-6,10],[1,-2,3]]),("rational_equal",1)],"La proporcionalidad de coeficientes no basta: una fila 0=0 es redundante y 0=1 es contradictoria.",["Ambos sistemas son dependientes por tener los mismos coeficientes.","Toda fila con coeficientes nulos implica inconsistencia."],"Compara también las constantes; verifica las rectas coincidentes y las paralelas distintas."),
    item("P19-S2","B",2,"Contrasta (I) y−z=1; x+y+z=7; 2x+2y+2z=14 y (II) el mismo sistema con última constante 15. Para el primero intercambia F₁ y F₂: escribe la nueva primera fila ampliada. Expresa ambos conjuntos solución completos.",[{"label":"Primera fila tras el intercambio I","format":"row4"},{"label":"Conjunto I","format":"affine3"},{"label":"Conjunto II","format":"affine3"}],[("row4_exact",[1,1,1,7]),("linear3",[[0,1,-1,1],[1,1,1,7],[2,2,2,14]]),("linear3",[[0,1,-1,1],[1,1,1,7],[2,2,2,15]])],"Un pivote nulo se resuelve con intercambio; una fila redundante no equivale a una fila contradictoria.",["El pivote inicial cero demuestra que ambos sistemas son incompatibles.","Tres ecuaciones siempre producen tres pivotes."],"Intercambia filas completas; contrasta 0=0 con 0=1 al reducir la última ecuación."),
    item("P19-S3","B",2,"Un compañero anota solo x=1 para y=x²+1 e y=2x. Completa todos los pares de ese sistema (I) y de (II) y=x²+5 e y=2x.",[{"label":"Pares I","format":"pairs"},{"label":"Pares II","format":"pairs"}],[("intersection",{"parabola":[1,0,1],"line":[-2,1,0]}),("intersection",{"parabola":[1,0,5],"line":[-2,1,0]})],"La raíz doble da un par completo y el discriminante negativo da un conjunto vacío en R².",["La abscisa sola es un par solución completo.","Toda recta corta una parábola en dos puntos."],"Recupera la ordenada del contacto y distingue ese caso de la ausencia de raíces reales."),
    item("P19-S4","B",2,"Construye y clasifica la intersección de x+y<2 y x+y≥2. Después decide si cada punto (0,0), (2,0), (3,0), (1,1), (−1,0) pertenece a la UNIÓN de esos dos semiplanos. Conserva el orden.",[{"label":"Restricciones de la intersección","format":"region"},{"label":"Clasificación de la intersección","format":"region_class"},{"label":"Pertenencia a la unión","format":"membership","points":[[0,0],[2,0],[3,0],[1,1],[-1,0]]}],[("region",[[1,1,2,"<"],[1,1,2,">="]]),("region_class",[[1,1,2,"<"],[1,1,2,">="]]),("union_membership",[[1,1,2,"<"],[1,1,2,">="]])],"La intersección exige ambas condiciones; la unión exige al menos una, incluida la frontera cuando es inclusiva.",["La unión y la intersección siempre coinciden.","La frontera x+y=2 pertenece a ambos semiplanos."],"Comprueba los comparadores por separado y distingue Y de O."),
    item("P19-S4","C2",4,"Reescribe sin cambiar cada región y clasifícala: (I) −2x≤−4, 3y>3; (II) 2x+2y≤6, −x<0, y≥0; (III) 2x−2y>6, x−y≤3.",[{"label":"Restricciones I","format":"region"},{"label":"Clasificación I","format":"region_class"},{"label":"Restricciones II","format":"region"},{"label":"Clasificación II","format":"region_class"},{"label":"Restricciones III","format":"region"},{"label":"Clasificación III","format":"region_class"}],[["region",[[-2,0,-4,"<="],[0,3,3,">"]]],["region_class",[[-2,0,-4,"<="],[0,3,3,">"]]],["region",[[2,2,6,"<="],[-1,0,0,"<"],[0,1,0,">="]]],["region_class",[[2,2,6,"<="],[-1,0,0,"<"],[0,1,0,">="]]],["region",[[2,-2,6,">"],[1,-1,3,"<="]]],["region_class",[[2,-2,6,">"],[1,-1,3,"<="]]]],"Una contradicción excluye todo punto; si hay puntos factibles, la existencia de una dirección ilimitada distingue una región no acotada.",["Una frontera estricta hace que toda región sea vacía.","Toda región de tres restricciones está acotada."],"Simplifica cada restricción sin alterar el comparador; comprueba factibilidad y dirección de crecimiento de cada región."),
    item("P19-S4","C2",5,"Reescribe sin cambiar cada región y clasifícala: (I) 2x+2y<0, x+y≥1; (II) −2x≤2, −3y≤0, x+y≤2; (III) −2x<0, y−x≥1.",[{"label":"Restricciones I","format":"region"},{"label":"Clasificación I","format":"region_class"},{"label":"Restricciones II","format":"region"},{"label":"Clasificación II","format":"region_class"},{"label":"Restricciones III","format":"region"},{"label":"Clasificación III","format":"region_class"}],[["region",[[2,2,0,"<"],[1,1,1,">="]]],["region_class",[[2,2,0,"<"],[1,1,1,">="]]],["region",[[-2,0,2,"<="],[0,-3,0,"<="],[1,1,2,"<="]]],["region_class",[[-2,0,2,"<="],[0,-3,0,"<="],[1,1,2,"<="]]],["region",[[-2,0,0,"<"],[-1,1,1,">="]]],["region_class",[[-2,0,0,"<"],[-1,1,1,">="]]]],"Una contradicción excluye todo punto; si hay puntos factibles, la existencia de una dirección ilimitada distingue una región no acotada.",["Una frontera estricta hace que toda región sea vacía.","Toda región de tres restricciones está acotada."],"Simplifica cada restricción sin alterar el comparador; comprueba factibilidad y dirección de crecimiento de cada región."),

    item("P19-S1","C1",5,"Resuelve (2/3)x−(1/2)y=2; (1/3)x+(1/2)y=3. Expresa el conjunto solución completo.",[{"label":"Conjunto solución","format":"affine2"}],[("linear2",[["2/3","-1/2",2],["1/3","1/2",3]])],"La suma de ecuaciones elimina y; la aritmética exacta permite recuperar ambas coordenadas.",["Las fracciones impiden aplicar eliminación.","La constante se conserva al sumar dos ecuaciones."],"Suma las filas completas, despeja x y sustituye para recuperar y sin redondear."),
    item("P19-S2","C2",3,"Determina el conjunto solución completo de x+y+z=2; 2x+2y+2z=5; y+2z=0.",[{"label":"Conjunto solución","format":"affine3"}],[("linear3",[[1,1,1,2],[2,2,2,5],[0,1,2,0]])],"Una fila con coeficientes cero y constante no nula hace incompatible todo el sistema.",["La última restricción permite elegir un parámetro para satisfacer la contradicción.","Las dos primeras filas son equivalentes porque sus coeficientes son proporcionales."],"Resta el doble de la primera fila a la segunda y conserva la constante; ninguna elección de incógnitas elimina la contradicción."),
    item("P19-S3","C2",5,"Determina todos los pares en cada caso: (I) y=x²−10x+27 e y=2; (II) y=x²+4 e y=2x+1.",[{"label":"Caso I","format":"pairs"},{"label":"Caso II","format":"pairs"}],[("intersection",{"parabola":[1,-10,27],"line":[0,1,2]}),("intersection",{"parabola":[1,0,4],"line":[-2,1,1]})],"La raíz doble da un solo par y un discriminante negativo no da pares reales.",["Una raíz doble corresponde a dos pares distintos.","Toda recta corta una parábola en R²."],"Iguala las expresiones, distingue raíz doble de ausencia real y recupera la ordenada."),
    item("P19-S3","C2",6,"Determina todos los pares en cada caso: (I) y=2x²+1 e y=16x−31; (II) y=x²+2 e y=0; (III) y=−x²+5 y x=−2.",[{"label":"Caso I","format":"pairs"},{"label":"Caso II","format":"pairs"},{"label":"Caso III","format":"pairs"}],[("intersection",{"parabola":[2,0,1],"line":[-16,1,-31]}),("intersection",{"parabola":[1,0,2],"line":[0,1,0]}),("intersection",{"parabola":[-1,0,5],"line":[1,0,-2]})],"La tangencia cuenta como un punto, la ausencia real como ninguno y la recta vertical fija la abscisa.",["La recta vertical no intersecta una parábola.","La raíz doble debe escribirse dos veces como pares distintos."],"Resuelve cada igualdad y recupera todas las ordenadas; sustituye directamente la abscisa del tercer caso."),
)
RETIRED=frozenset(("P19-S4-C1-1","P19-S4-C1-2","P19-C1-C1-2","P19-S1-C2-1","P19-S2-C1-1","P19-S2-C1-2","P19-S3-C1-1","P19-S3-C1-2","P19-S3-T-1","P19-S3-T-2","P19-C1-B-1","P19-S1-C1-1","P19-S1-C1-2","P19-S3-C2-1","P19-S3-C2-2","P19-S4-C2-1","P19-C2-A-1","P19-C3-A-1","P19-S1-A-1","P19-S2-A-1","P19-S3-A-1","P19-C3-C1-1","P19-C3-C1-2","P19-C2-B-1","P19-S1-B-1","P19-S2-B-1","P19-S3-B-1","P19-S4-B-1","P19-S4-C2-2","P19-S4-C2-3","P19-S1-C1-4","P19-S2-C2-2","P19-S3-C2-4","P19-S3-C2-3"))
ACTIVE_BANK=tuple(i for i in BANK if i["id"] not in RETIRED)
INDEX={i["id"]:i for i in BANK}
def parse(text,kind):
    if type(text) is not str or not 0<len(text)<=160:raise ValueError("answer format")
    if kind=="complex":return text
    if kind=="rational":return str(rational(text))
    if kind=="defined":return {"definido":"defined","no definido":"undefined"}[text.strip().lower()]
    if kind in ("coeff","coeff2","coeff5","row4"):
        parts=text.split(",")
        if len(parts)!={"coeff":3,"coeff2":2,"coeff5":5,"row4":4}[kind]:raise ValueError("coefficients")
        return [str(rational(v)) for v in parts]
    if kind in ("roots","roots4"):
        limit=2 if kind=="roots" else 4
        out=[]
        for entry in text.split(";"):
            parts=entry.split(",")
            if len(parts)!=4:raise ValueError("roots")
            a,b,d,m=map(rational,parts)
            if d.denominator!=1 or m.denominator!=1 or abs(d)>10**6 or not 1<=m<=limit:raise ValueError("roots")
            out.append({"root":[str(a),str(b),int(d)],"multiplicity":int(m)})
        if not 1<=len(out)<=limit:raise ValueError("roots")
        return out
    if kind in ("affine2","affine3","rows2","rows3"):
        n=int(kind[-1])
        if kind.startswith("affine") and text.strip().lower() in ("vacío","vacio","empty"):
            return {"kind":"empty"}
        parts=text.split(";")
        if not 1<=len(parts)<=n+1:raise ValueError("rows")
        a=[[str(rational(v)) for v in p.split(",")] for p in parts]
        if kind.startswith("rows"):
            if len(a)!=n or any(len(v)!=n+1 for v in a):raise ValueError("matrix")
            return a
        if any(len(v)!=n for v in a):raise ValueError("affine")
        return {"kind":"affine","point":a[0],"basis":a[1:]}
    if kind=="pairs":
        if text.strip().lower() in ("vacío","vacio","empty"):return []
        def coordinate(v):
            p=v.split(":")
            if len(p)==1:return str(rational(v))
            if len(p)!=3:raise ValueError("coordinate")
            d=rational(p[2])
            if d.denominator!=1 or not 0<=d<=10**6:raise ValueError("radical")
            return [str(rational(p[0])),str(rational(p[1])),int(d)]
        a=[p.split(",") for p in text.split(";")]
        if not 1<=len(a)<=2 or any(len(p)!=2 for p in a):raise ValueError("pairs")
        return [[coordinate(v) for v in p] for p in a]
    if kind=="region":
        a=[p.split(",") for p in text.split(";")]
        if not 1<=len(a)<=4 or any(len(p)!=4 for p in a):raise ValueError("region")
        if any(p[3].strip() not in ("<","<=",">",">=") for p in a):raise ValueError("comparator")
        return [[str(rational(v)) for v in p[:3]]+[p[3].strip()] for p in a]
    if kind=="region_class":
        return {"vacío":"empty","vacio":"empty","acotado":"bounded","no acotado":"unbounded","empty":"empty","bounded":"bounded","unbounded":"unbounded"}[text.strip().lower()]
    raise ValueError("unknown format")
def parse_field(text,field):
    if field["format"]!="membership":return parse(text,field["format"])
    if type(text) is not str or not 0<len(text)<=160:raise ValueError("membership format")
    points=field["points"]
    answers=[v.strip().lower() for v in text.split(";")]
    if len(answers)!=len(points) or any(v not in ("sí","si","no") for v in answers):raise ValueError("membership requires every fixed point")
    return [{"point":p,"belongs":v in ("sí","si")} for p,v in zip(points,answers)]

class Store:
    def __init__(self,path):
        self.path=path
        with closing(self.connect()) as db:
            db.executescript("""CREATE TABLE IF NOT EXISTS mm110_expansion_attempt(
            learner TEXT NOT NULL, attempt_id TEXT PRIMARY KEY, revision TEXT NOT NULL,
            family TEXT NOT NULL, item TEXT NOT NULL, stage TEXT NOT NULL, result TEXT, payload TEXT);
            CREATE UNIQUE INDEX IF NOT EXISTS mm110_expansion_single_active
            ON mm110_expansion_attempt(learner) WHERE result IS NULL;
            CREATE UNIQUE INDEX IF NOT EXISTS mm110_expansion_unique_item
            ON mm110_expansion_attempt(learner,revision,item);""")
    def connect(self):return sqlite3.connect(self.path,timeout=10)
    def active(self,learner):
        with closing(self.connect()) as db:
            row=db.execute("SELECT attempt_id,item,revision FROM mm110_expansion_attempt WHERE learner=? AND result IS NULL",(learner,)).fetchone()
        if not row:return None
        if row[2]!=REVISION:raise ValueError("active revision mismatch")
        return self.public(row[0],INDEX[row[1]])
    def public(self,attempt,i):
        return {"attempt_id":attempt,**{k:i[k] for k in ("id","family","stage","prompt","fields","choices")}}
    def progress(self,learner,family,db=None):
        if family not in FAMILIES:raise ValueError("family")
        if db is None:
            with closing(self.connect()) as c:return self.progress(learner,family,c)
        rows=db.execute("SELECT item,stage,result FROM mm110_expansion_attempt WHERE learner=? AND revision=? AND family=?",(learner,REVISION,family)).fetchall()
        accepted={s for _,s,r in rows if r and json.loads(r)["accepted"]}
        stage=next((s for s in STAGES if s not in accepted),None)
        used={i for i,_,r in rows if r}
        remaining=[i for i in ACTIVE_BANK if i["family"]==family and i["stage"]==stage and i["id"] not in used]
        return {"family":family,"stage":stage,"completed":stage is None,"autonomous_evidence":sum(s in accepted for s in ("C1","C2","T")),"exhausted":stage is not None and not remaining,"remaining_variants":len(remaining)}
    def start(self,learner,family,ready):
        design()
        if family not in FAMILIES or not ready:raise ValueError("prerequisites")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            old=db.execute("SELECT attempt_id,item,revision FROM mm110_expansion_attempt WHERE learner=? AND result IS NULL",(learner,)).fetchone()
            if old:
                if old[2]!=REVISION or INDEX[old[1]]["family"]!=family:raise ValueError("active family")
                return self.public(old[0],INDEX[old[1]])
            p=self.progress(learner,family,db)
            used={r[0] for r in db.execute("SELECT item FROM mm110_expansion_attempt WHERE learner=? AND revision=?",(learner,REVISION))}
            candidates=[i for i in ACTIVE_BANK if i["family"]==family and i["stage"]==p["stage"] and i["id"] not in used]
            if not candidates:raise ValueError("no new item")
            i=candidates[0];key=secrets.token_urlsafe(24)
            db.execute("INSERT INTO mm110_expansion_attempt VALUES (?,?,?,?,?,?,NULL,NULL)",(learner,key,REVISION,family,i["id"],i["stage"]))
            db.commit()
            return self.public(key,i)
    def submit(self,learner,key,values,reason):
        if type(key) is not str or len(key)>64 or type(values) is not list or type(reason) is not int or not 0<=reason<3:raise ValueError("submission")
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT item,result,payload,revision FROM mm110_expansion_attempt WHERE learner=? AND attempt_id=?",(learner,key)).fetchone()
            if not row or row[3]!=REVISION:raise ValueError("attempt")
            i=INDEX[row[0]]
            if len(values)!=len(i["fields"]) or any(type(v) is not str or len(v)>160 for v in values):raise ValueError("fields")
            payload=json.dumps([values,reason],ensure_ascii=False,separators=(",",":"))
            if row[1]:
                if row[2]!=payload:raise ValueError("conflicting replay")
                return json.loads(row[1])
            try:claims=[parse_field(v,f) for v,f in zip(values,i["fields"])]
            except (ValueError,TypeError,KeyError):return {"status":"FORMAT","eligible_evidence":False,"feedback":"Revisa el formato; tu intento permanece abierto."}
            verdicts=[verify(op,stimulus,claim) for (op,stimulus),claim in zip(i["checks"],claims)]
            if any(v[0]=="INCONCLUSIVE" for v in verdicts):return {"status":"INCONCLUSIVE","eligible_evidence":False,"feedback":"No se pudo verificar. Reintenta sin perder el intento."}
            if any(v[1]=="INVALID_FORMAT_OR_DOMAIN" for v in verdicts):return {"status":"FORMAT","eligible_evidence":False,"feedback":"Revisa el formato y el dominio de la respuesta."}
            accepted=all(v[0]=="VERIFIED" for v in verdicts) and reason==i["reason"]
            result={"status":"ASSESSED","accepted":accepted,"eligible_evidence":accepted and i["stage"] in ("C1","C2","T"),"feedback":i["feedback"]+(" Revisa también la justificación." if all(v[0]=="VERIFIED" for v in verdicts) and reason!=i["reason"] else "")}
            # Guided stages permit retry of same construction; no autonomy credit.
            if not accepted and i["stage"] in ("A","B"):
                result["retry_same"]=True
                result["guided_rows"]=["CORRECT" if v[0]=="VERIFIED" else "REVIEW" for v in verdicts]
                result["review_reason"]=all(v[0]=="VERIFIED" for v in verdicts) and reason!=i["reason"]
                return result
            db.execute("UPDATE mm110_expansion_attempt SET result=?,payload=? WHERE learner=? AND attempt_id=?",(json.dumps(result,ensure_ascii=False),payload,learner,key))
            db.commit()
            return result
