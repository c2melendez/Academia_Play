# MM-110 — M4 Inecuaciones: propuesta de diseño r1

Estado DESIGN_PROPOSED / E3. No es sílabo oficial ni firma docente. F22–F28 son familias candidatas; se incorporarán al manifiesto operativo solo tras APROBAR_DISEÑO de esta revisión. Prerrequisitos M0–M3, en especial F14, F15, F17, F20 y F21. SQLite local; publicación y Supabase diferidas. M4 es uno de diez módulos reconstruidos, no la totalidad del curso.

## Fuentes cotejadas y límites

- MM110_RECONSTRUCCION_CURRICULAR.json C2, S2/S3, documentación histórica/curso 2024, vigencia no acreditada; MM110_SILABO_PROPUESTO.md M4 «Orden, intervalos y signos». M0 transversal, M5–M9 posteriores. Complejos y sistemas siguen pendientes de resolver institucionalmente.
- Larson, Precálculo 8.ª, A.6, A63–A68 (PDF físicas 873–878): recta e intervalos, propiedades de orden (inversión al multiplicar/dividir por negativo), lineales, doble desigualdad, valor absoluto y aplicación a comparación de planes. A69–A72 (879–882) ejercicios y aplicaciones. Lectura textual directa; símbolos extraídos con errores de codificación, cotejo conceptual; ejemplos propios.
- Swokowski y Cole, Álgebra y trigonometría con geometría analítica 13.ª, 2.6 pp.103–111 (PDF 122–130): equivalencia, extremos, intervalos infinitos, lineales, dobles, racionales, valor absoluto; aplicaciones p.112 (131). 2.7 pp.112–117 (131–136): polinómicas, factores, tablas/diagramas de signos y racionales; verificar huecos y multiplicidades. Lectura textual directa.
- DETERMINADO: conjunto solución, inversión de orden por constante negativa, extremos abiertos/cerrados, unión/intersección, exclusiones originales, signo constante entre ceros/polos de factores continuos. DEDUCIBLE: siete familias, su orden y puentes con M3, oráculos exactos y actividades propuestas. AMBIGUO: profundidad institucional vigente, inecuaciones trascendentes, radicales generales, parámetros libres, sistemas en dos variables y soluciones algebraicas arbitrarias. No afirmar cobertura de éstos.

## Familias y alternativas didácticas

| Familia | Fundamento y puente | Organizador manipulable | Comparación y reparación | Alternativa sin simulación |
|---|---|---|---|---|
| F22 Orden, intervalos y conjuntos | F01/F20; punto, extremo, unión e intersección | Recta con puntos abiertos/cerrados y dos intervalos | Detectar extremo mal incluido o unir en vez de intersectar | Traducir notaciones y calcular conjuntos |
| F23 Inecuaciones afines | F14; operación equivalente con orden | Balanza de orden: escalar por valor positivo/negativo | Reparar signo no invertido, identidad y contradicción | Resolver ax+b rel 0 y verificar intervalo |
| F24 Inecuaciones compuestas | F22/F23; y/o, desigualdad doble | Dos rectas y superposición, elegir unión/intersección | Detectar desigualdad incompatible o lógica mal aplicada | Resolver cada parte y combinar exactamente |
| F25 Polinómicas y análisis de signos | F15/F18; ceros, paridad de multiplicidades | Tabla de signos por factores y regiones | Refutar regla de producto cero aplicada a desigualdad | Factorizar, ordenar ceros, deducir signos y extremos |
| F26 Racionales y dominio | F17/F25; ceros vs polos, huecos | Tabla de signos con marcadores diferentes para polos y ceros | Detectar cancelación que recupera hueco o multiplicación por signo desconocido | Reducir diferencia, conservar dominio y resolver signos |
| F27 Valor absoluto e inecuaciones | F20/F22–F24; distancia, interior/exterior | Recta de radio y centro, elegir regiones y extremos | Comparar menor/mayor, cero/umbral negativo | Resolver por ramas equivalentes y combinar |
| F28 Modelación y restricciones | F21/F23/F24; unidades, presupuesto, tolerancia | Tabla de cantidades y límite ajustable | Reparar modelo dimensional, redondeo indebido o límite estricto | Plantear modelo, resolver, filtrar dominio discreto/continuo e interpretar |

Cada familia conserva A/B asistidos, C1/C2 distintos, T inédito, diagnóstico de subhabilidades separado y E independiente. Organizadores deben poder operarse por teclado y móvil, con ruta simbólica accesible sin simulación; ayudas no pueden exponer soluciones autónomas ni del examen.

## Contratos de oráculo y límites del primer corte

Representar conjuntos reales como unión canónica de intervalos con extremos racionales o infinito simbólico, apertura/cierre y puntos aislados [a,a]; vacío explícito, R equivalente a (-inf,inf). Rechazar extremos invertidos, infinito cerrado, entradas ambiguas; normalizar uniones, solapamientos y extremos tocantes solo cuando su unión contiene el punto. No aceptar aproximaciones decimales como igualdad exacta. Gramática acotada, proceso aislado, sin eval ni muestreo como prueba de conjunto. Estado INCONCLUSIVE si no se acredita totalidad de ceros o si excede presupuesto.

- F22: normalización de intervalos, unión e intersección, complemento relativo a R y equivalencia de notación. Verificar apertura/cierre de puntos exactos, incluyendo conjuntos unitarios y vacío.
- F23: normalizar diferencias afines Q[x], comparar coeficiente de x con cero, obtener intervalo incluyendo desigualdad no estricta; constantes verdaderas/falsas. Verificar un paso reversible con inversión cuando el escalar común es negativo, no asumir signo de factor variable. 
- F24: dos comparaciones afines conectadas por AND/OR, incluyendo desigualdad doble con tres expresiones; producir conjunto de cada rama y unión/intersección canónica según operador. No interpretar sintaxis libre ambigua.
- F25: polinomio de grado 1–8 completamente descompuesto en lineales racionales y cuadráticos irreducibles de signo fijo; verificación de reconstrucción exacta, ceros/multiplicidades y signos entre puntos críticos por evaluación racional exacta tras demostrar que no hay otros ceros. No aceptar muestras de puntos aisladas como demostración. Raíces irracionales que requieran extremos algebraicos quedan INCONCLUSIVE en primer corte.
- F26: diferencia racional mediante normalizador que conserve dominio original; numerador/denominador con factorización comprobable dentro de F25, incluidos ceros cancelados del denominador. Clasificar puntos excluidos aunque cancelen; estrictas/no estrictas, identidad restringida; ningún polo/hueco entra en solución. Sin raíz completa, INCONCLUSIVE.
- F27: abs(ax+b) rel c racional, a no nulo; comparar c con 0 antes de derivar intersección (menor) o unión (mayor), casos c=0 y negativos explícitos. Verificar ambas ramas y extremos; formas no afines INCONCLUSIVE.
- F28: modelos afines/compuestos de una variable, parámetros racionales positivos, campos estructurados de modelo original, unidad y dominio contextual; presupuesto/conteo entero, tiempo continuo, tolerancia. Intervalos reales exactos y, si conteo entero acotado, mínimo/máximo entero usando piso/techo exacto y ajuste por extremo abierto. No interpretar texto libre ni inferir una ecuación correcta de la solución final. No modelos no acotados con enumeración infinita.

## Casos sintéticos de aceptación, no banco operativo

F22: (-2,4] intersección [4,7) = [4,4]; (-inf,1) unión (1,inf) deja hueco en 1.
F23: -3x+6>=15 -> (-inf,-3]; 2x+1<2x+2 -> R; 5x+2>5x+8 -> vacío.
F24: -5<2x+1<=9 -> (-3,4]; x<0 o x>=3 -> (-inf,0) unión [3,inf).
F25: (x-2)^2(x+4)<=0 -> (-inf,-4] unión [2,2]; (x-1)(x+3)>0 -> (-inf,-3) unión (1,inf).
F26: (x²-9)/(x-3)>=0 -> [-3,3) unión (3,inf); (x+1)/(x-2)<0 -> (-1,2).
F27: abs(2x-4)<=6 -> [-1,5]; abs(x+1)>0 -> (-inf,-1) unión (-1,inf); abs(x)<=-1 -> vacío.
F28: presupuesto máximo L93, fijo L15 y L8 por unidad indivisible -> 0 a 9 unidades enteras; tolerancia abs(x-4)<1/2 en metros -> (7/2,9/2) m.

## Evaluación y gates

Como mínimo dos variantes autónomas inéditas por subhabilidad registrada y examen separado, acumulativo balanceado con historial de exposición compartido, corrección al final, reanudación, idempotencia, no promover dominio. Probar negativos: extremo incluido indebidamente, hueco cancelado, signo invertido incorrectamente, raíz par, unión/intersección equivocada, respuesta de punto sin intervalo, modelo contextual discreto inválido. Persistencia y prerrequisitos M0–M3, navegador, móvil, teclado y axe; G-SOURCE parcial hasta evidencia institucional, G-DESIGN requiere hash explícito, G-ORACLE/G-PEDAGOGY/G-REGRESSION mediante ejecución, revisión manual, docente, empírica y publicación independientes. No declarar DONE_TECHNICAL ni certificación integral. M3 sigue IN_PROGRESS hasta verificar el conjunto de gates aplicables. Alcance macro M0–M9 y denominador de competencias aceptadas permanecen UNKNOWN.
