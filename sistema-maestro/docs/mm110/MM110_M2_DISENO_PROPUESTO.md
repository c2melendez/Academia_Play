# MM-110 — M2 Expresiones racionales y radicales: propuesta de diseño r1

Estado: DESIGN_PROPOSED / E3. No es APROBAR_DISEÑO, implementación curricular, certificación docente ni confirmación institucional del sílabo. IDs F08–F13 propuestos, no incorporados al manifiesto vigente. Prerrequisitos: M0/F01, M1/F02–F07; las rutas de exponenciales, ecuaciones e inecuaciones generales siguen fuera de M2. Implementación local, sin Supabase ni publicación productiva, conforme a la decisión vigente.

## Fuentes y decisiones

- Expediente MM110_RECONSTRUCCION_CURRICULAR.json, C2, S2/S3 (corroboración histórica parcial, no nueva inspección institucional); mapa M2 y sílabo reconstruido: simplificación y restricciones. Vigencia oficial pendiente (AMBIGUO).
- Larson, Precálculo, 8.ª edición, A.2, pp. A21–A23 impresas: fragmentos sobre radicales semejantes, racionalización, raíz principal y exponentes racionales. A.4, fragmento inmediatamente anterior a A41, A41–A43: cancelar factores, conservar exclusiones de dominio, operaciones y MCD, fracciones complejas. A44 inicia expresiones con exponentes negativos y radicales; no se certifica la totalidad de esta página. Inspección textual de fragmentos recuperados, notación OCR imperfecta; no se atribuyen ejemplos propios a la fuente.
- Swokowski y Cole, Álgebra y trigonometría con geometría analítica, 13.ª edición, 1.2 p. 23 y 1.4 pp. 42–46 impresas: fragmentos sobre extracción de factores, denominador común, fracciones complejas y conjugados. Algunos ejemplos de raíces suponen variables positivas; no extender esa hipótesis sin declararla. No reproducir figuras ni ejercicios protegidos.
- Investigación pedagógica: What Works Clearinghouse, Teaching Strategies for Improving Algebra Knowledge in Middle and High School Students (2015), página pública https://ies.ed.gov/ncee/wwc/practiceguide/20 y resumen ERIC https://eric.ed.gov/?id=ED555576, consultados mediante resultados textuales: analizar problemas resueltos, reconocer estructura, comparar estrategias. La población es secundaria, no estudiantes UNAH; no se infiere eficacia local ni se afirma revisión integral del informe. Hipótesis falsable: el retiro gradual de ayudas y comparación de estrategias favorecen transferencia a estímulos inéditos; contraste futuro con evaluación autónoma equivalente y revisión docente.

DETERMINADO: no dividir por cero; equivalencia incluye dominio; raíz par principal no negativa, raíces impares reales de radicandos negativos admitidas. DEDUCIBLE: reutilizar operaciones exactas de M1, representación simbólica y ciclo A/B/C/T. AMBIGUO: profundidad institucional, expresiones multivariadas, denominadores con raíces algebraicas generales, alcance de exponentes racionales variables y cociente de diferencias; estos casos no se dan por cubiertos por el primer corte.

## Familias propuestas y secuencia

| Familia | A fundamento / diagnóstico | B puente | C competencia | T transferencia inédita |
|---|---|---|---|---|
| F08 Dominio racional | Dividir por cero y raíces de factores | Recta con puntos excluidos y tabla textual | Determinar dominio original; distinguir identidad formal de igualdad de funciones | Detectar un punto perdido al simplificar un modelo |
| F09 Reducción, producto y cociente | Factorización F06 y reciprocidad | Fichas de factores numerador/denominador, no cancelación de términos | Factorizar y cancelar factores no nulos, multiplicar y dividir; conservar exclusiones y ceros del divisor | Comparar dos expresiones simplificadas que difieren en dominio |
| F10 Suma y resta | Fracciones y signos F03 | Tabla de factores y exponentes máximos para denominador común | MCD, numeradores equivalentes, resta distribuida y reducción | Combinar tasas racionales justificando restricciones |
| F11 Fracciones complejas | Cociente de fracciones, F08–F10 | Árbol de subexpresiones y tabla de restricciones | Reducir numerador y denominador, invertir solo divisor no nulo; estrategia alternativa MCD | Simplificar un cociente compuesto y detectar exclusiones internas |
| F12 Exponentes racionales y radicales | Potencias, paridad, valor absoluto y raíz principal | Tabla radicando/índice/signo, recta real | Convertir potencias y radicales; extraer factores, radicales semejantes; identificar casos no reales y restricciones | Refutar una simplificación incorrecta para x negativo |
| F13 Racionalización | Conjugados F05, radicales F12 | Productos cruzados y tabla de diferencia de cuadrados | Racionalizar denominador monomial o binomial con radicales numéricos exactos; conservar equivalencia | Elegir y justificar conjugado, verificar forma y valor sin aproximación |

## Tres alternativas por familia

| Familia | Visual manipulable | Reparación y comparación | Sin simulación |
|---|---|---|---|
| F08 | Recta con exclusiones | Comparar dos dominios y refutar cancelación | Resolver factores nulos y escribir conjunto |
| F09 | Fichas de factores | Identificar cancelación de sumandos o ceros del divisor | Factorización simbólica y restricciones |
| F10 | Tabla de multiplicidades | Comparar MCD con producto de denominadores | Algoritmo algebraico con pasos retirados |
| F11 | Árbol de cocientes | Comparar simplificación interior con multiplicar por MCD | Secuencia escrita con registro de exclusiones |
| F12 | Tabla de paridad y signos | Contraejemplo de raíz de cuadrado o suma | Simplificación exacta por factorización |
| F13 | Tabla de conjugados | Detectar multiplicación por un factor nulo o por solo el numerador | Derivación simbólica y comprobación exacta |

Decisión propuesta: combinar organizadores breves, predicción y reparación, ruta simbólica accesible completa; no construir un laboratorio nuevo sin necesidad demostrada. Retirar ayudas antes de C/T autónomos. No confundir actividad manipulativa con evidencia de dominio.

## Alcance matemático y contrato de oráculos

REUSE del normalizador y operaciones polinómicas exactas F01/M1 tras inspección; EXTEND mediante pares P,Q en Q[x] más registro explícito de exclusiones de cada subexpresión, incluida división por una expresión racional cuyo numerador se anula. Equivalencia por identidad P1*Q2=P2*Q1 y dominio igual, no por muestreo ni solo simplificación. Para primer corte, denominadores factorizables en factores lineales con raíz racional verificable (y constantes no nulas); si no puede establecerse el conjunto real de ceros con método exacto acotado, INCONCLUSIVE. No afirmar que esto cubra todos los denominadores. Forma reducida exige comprobación adicional de coprimalidad; no asumirla por igualdad algebraica. Fracción cero conserva dominio original.

F12: exponentes racionales reducidos m/n, n positivo; raíz par real requiere radicando no negativo, raíz impar admite negativos, 0^0 fuera del alcance, 0 con exponente negativo inválido. Para raíces variables simples, declarar dominio (por ejemplo raíz de x^2=|x|, no x sin x>=0); no extender leyes de exponentes indiscriminadamente a bases negativas. Primer corte de radicales numéricos: raíces cuadradas y cúbicas exactas de racionales acotados, extracción de potencias perfectas; combinaciones de radicales semejantes con misma base normalizada. F13: racionalización con raíces cuadradas numéricas exactas y conjugados, verificar que multiplicador y denominador sean no nulos y resultado tenga denominador racional. Casos de radicales algebraicos generales, variables con hipótesis complejas y racionalización de numerador/cociente de diferencias: extensión propuesta pendiente de revisión; no se contabilizan como aprobados.

Oráculos independientes, fixtures positivos, negativos, equivalentes en distinta forma, dominios omitidos/excesivos, signo, división por cero, agotamiento computacional e INCONCLUSIVE. Entrada no confiable, parser permitido, proceso aislado, límites explícitos previos a exponer interfaz. Reusar SQLite transaccional solo local, sesiones y barreras de exposición M1; no trasladar PASS del componente reutilizado a M2. Inventariar activos SCI y ADM por necesidad verificable antes de crear motores, sin fusionar repos ni compartir certificaciones.

## Ejemplos originales y criterios de aceptación

- F08: (x-6)/(x-6) vale 1 solo si x distinto de 6; responder 1 sin exclusión no demuestra equivalencia de funciones.
- F09: ((x+4)/(x-3))/((x+4)/(x+2)) = (x+2)/(x-3), con exclusiones -4, -2, 3. Rechazar pérdida de exclusiones o inversión incorrecta.
- F10: 2/(x-4)-1/(x+1) = (x+6)/((x-4)(x+1)), x distinto de 4 y -1. Comprobar ambos coeficientes y signos.
- F11: (1+2/x)/(1-3/x)=(x+2)/(x-3), x distinto de 0 y 3; excluir también el cero del divisor externo.
- F12: raíz cuadrada de (x-8)^2=|x-8| en R; el signo de x-8 no se puede omitir. Raíz cúbica de -216=-6. Ejemplos independientes, no copiados.
- F13: 2/(sqrt(7)+1)=(sqrt(7)-1)/3; comprobar denominador racional y equivalencia exacta.

## Evaluación y salida de M2

Proponer la misma política de dos familias cognitivas distintas y transferencia sin ayuda, sujeta a aprobación específica; mantener cobertura complementaria separada del dominio. Banco de repaso, tutor, autónomo, transferencia y examen independientes según rol; no reutilizar estímulo o retroalimentación revelada para calificar dominio. Incluir diagnóstico de subhabilidades faltantes, oportunidad inédita cuando disponible, sin declarar cobertura completa si el banco se agota. Retroalimentación causal con hipótesis verificable y ejemplos alternativos; ayuda reveladora excluye evidencia autónoma.

Gates por etapas: G-SOURCE documental parcial, G-DESIGN pendiente de aprobación humana, G-ORACLE y G-PEDAGOGY requieren ejecución y casos adversariales; G-REGRESSION con navegador real, teclado, zoom, alternativas textuales y axe; G-A11Y-MANUAL y G-ACADEMIC/G-EMPIRICAL independientes; G-DEPLOY sigue diferido. No modificar aprobaciones F01/M1 ni afirmar cierre. Registrar alcance, pruebas y errores reales con SHA. El manifiesto vigente continúa con 7 objetivos hasta aprobación e incorporación de M2; la propuesta añade 6 familias candidatas, no denominador total de MM-110.

Revisión requerida: aprobar o ajustar familias, alcance exacto y política de dominio antes de implementar M2 curricular; reconciliar vigencia institucional y ampliar fuentes si se exige cobertura oficial. Mientras tanto continuar M1 con validación de agotamiento y cobertura, sin crear bucles documentales.
