# MM-110 — auditoría integral, corte inicial 2026-12-01

Naturaleza: evidencia de inspección y ejecución observada, no nuevo ledger de aceptación. Autoridad: CONSTITUCION, RUNBOOK, GATES, continuity, manifiesto y expedientes aprobados. No modifica ni reinterpreta el hash de la reconstrucción adoptada parcialmente para F01.

## Reconciliación de fuentes
Se reabrió https://ie.unah.edu.hn/estudiantes/plan-de-estudios/ (primer período, MM110: Matemática I, 5 UV, sin requisito). https://matematica.unah.edu.hn/escuela/departamentos/matematica-pura/ (listado de asignaturas; actualización indicada 2025-09-04) confirma MM110 y distingue MM111. Ninguna página acredita temario vigente completo.
Se reabrió el documento atribuido a UNAH-VS I PAC 2024 en https://www.studocu.com/latam/document/universidad-nacional-autonoma-de-honduras/matematica-1/silabo-de-matematica-i-mm-110-i-pac-2024-1-07b017bc8b25215-f0d3183637530201-a/84177969, vista previa textual, competencias específicas 16–32 y descripción general. Es una copia subida por terceros, no publicación institucional autenticada ni sílabo 2026. El programa histórico S2 (https://tzibalnaah.unah.edu.hn/bitstream/handle/123456789/4467/T-MSc00144.pdf?isAllowed=y&sequence=2) no abrió por timeout; no se atribuyen observaciones nuevas a su contenido.
La bibliografía de la copia 2024 menciona Sullivan 9.ª y Swokowski/Cole 13.ª; el proyecto utiliza también ediciones alternativas aportadas. No equivale a autorización de reutilización ni a reconciliación página a página. C5 (sistemas, complejos y vigencia) sigue UNRESOLVED. No incorporar competencias sin revisión exacta. No afirmar sílabo oficial.

### Correspondencia propuesta de los 17 numerales específicos históricos (paráfrasis)
| Numeral | Contenido | Familias relacionadas | Brecha de revisión |
|---|---|---|---|
| 16 | Operaciones polinómicas | F01, F03–F04, F07 | Operaciones, diversidad y transferencia |
| 17 | Identidades notables | F05 | Cubos, conjugados, reparación |
| 18 | Factorización por métodos diversos | F06, F07, F46 | Agrupación, tanteo, ceros racionales; no solo producto correcto |
| 19 | División larga y sintética | F07 | Procedimiento independiente y transferencia inédita |
| 20 | Operaciones racionales | F08–F11 | Exclusiones originales y equivalencia |
| 21 | Familias de ecuaciones | F14–F20 | Completitud y candidatos extraños |
| 22 | Desigualdades | F22–F27 | Signos y solución exacta |
| 23 | Aplicaciones lineales/cuadráticas | F21, F35, F51 | Modelación y unidades |
| 24 | Reconocimiento de exp/log y ecuaciones | F60–F66 | Base válida y formas equivalentes |
| 25 | Puntos y distancias | F29–F30 | Coordenadas y radicales |
| 26 | Reconocimiento de función y biblioteca | F36, F39–F42 | Alcance de gráficas no afines |
| 27 | Gráficas de funciones de referencia | F41–F43 | Construcción por estudiante, no solo lectura |
| 28 | Función racional y gráfica | F48–F50 | Ramas, polos y huecos |
| 29 | Identificación exp/log | F61–F63 | Diferenciar inversa y recíproca |
| 30 | Gráficas exp/log | F61, F63 | Dominio, corte, asíntota y trazado |
| 31 | Composición | F52–F54 | Preimagen y restricciones |
| 32 | Inversas | F55–F58 | Rama, doble identidad y dominio |

17/17 numerales históricos tienen relaciones candidatas en el manifiesto; no significa cumplimiento de cada desempeño ni denominador adoptado. M0 es apoyo fundacional; otros objetivos de apoyo/transferencia no se cuentan como numerales institucionales. Las 15 competencias generales de la copia 2024 no se certifican mediante ejercicios matemáticos. Vigencia, validación docente y profundidad pendientes.

## Inventario y evidencia
Manifiesto blob c7d3fa9d649bf375f1d92e78f038220cd7dbf6ef: 67 objetivos/rutas, 1120 variantes únicas por ID (730 práctica, 182 transferencia, 208 examen), 10/10 módulos propuestos iniciados. CI fd9640f contratos 625 OK, F01 PG 5 OK, navegador 64/65 por F63 SVG. M9 122 claves verificadas por worker; ocho rutas y simulacro. Corrección c9d8d52: atributo hidden de SVG; Chromium 46661098361 job 142690537879, checkout 341b7f3, 65 OK, ocho organizadores M9 con cero infracciones axe y color-contrast incompleto; examen 21 passes, sin incompletos ni infracciones. Contratos correctivos no confirmados al redactar este corte.
Inspección literal de 579 ítems M5–M9: sin duplicados de operación+estímulo sin espacios, 153 subhabilidades etiquetadas con dos variantes. M1/M2 262 ítems inspeccionados incluyendo recuperación, sin duplicados del campo de argumentos/expresión+operación+LCD; M3 130 sin duplicados por operación+expresión; M4 115 sin duplicados de campos de estímulo completos (no confundir instrucciones de formato iguales con estímulos iguales). F01 34 ítems reconciliados por CI y manifiesto; auditoría literal completa del código pendiente. Estos son filtros literales, no equivalencia matemática ni diversidad cognitiva. Nueva regresión global runtime test_mm110_crosscourse_audit.py 38859eb, pendiente de ejecución.
Diferencias entre rutas y cobertura: ruta primaria/mastery, subhabilidades observadas y acceso son dimensiones separadas. API y hub reportan M2–M9 cobertura del banco, familias observadas, pendientes agotadas; M2 38 subhabilidades registradas visibles desde estado bloqueado/incompleto. M0/M1 sin contrato uniforme de subhabilidades; no inventar denominador. No cambiar política de grants ni estimación aprobada. Pruebas HTTP y navegador agregadas; CI de esos commits pendiente.
G-LAB: manifiesto labs vacío y organizadores integrados; no declarar N/A ni PASS sin decisión específica de pertinencia y evidencia. Las 67 rutas tienen diagnostic_oracle_id vacío; recuperación implementada de forma heterogénea, revisar si diagnóstico previo explícito cumple el diseño, no deducir ausencia de toda recuperación. F01–M9 manual WCAG, fuente/alcance, revisión docente, empírica y seguridad/deploy productivos no cerrados. M1 11 complementos formativos aún requieren trazabilidad de transferencia y evaluación autónoma. 
Macro: denominador curricular aprobado, aceptadas, revocadas, pendientes y ritmo neto UNKNOWN. Inventario sin incremento; 67 familias examinadas estructuralmente, no 67 certificadas. No promover DONE_LOCAL/DONE_TECHNICAL sin evidencia aplicable.

## Adaptación UNI v6.0 del 10 de diciembre de 2026

Base curricular `93f54623722af10c13ebce976a643ebd3007867d`. Revisión interna de U03 (identificación y recuperación del fundamento sin penalización) y U16 (estímulo nuevo pertinente con retiro de ayudas). Se recorrió el inventario nativo de las familias y se contrastaron muestras de cada módulo con los diagnósticos, puentes y estímulos de transferencia en uso. Los conteos provienen de `mm110_closure_inventory.py --review-packet` y de los canales del banco activo. El veredicto por módulo es **parcial (2/4)** para ambos criterios: hay evidencia operativa y testigos concretos, y falta verificar suficiencia pedagógica de los prerrequisitos y retiro de ayudas en todas las variantes pertinentes. El 2 refleja la evidencia disponible en esta revisión. Los testigos observados no acreditan el módulo completo.

| Módulo | Familias / componentes diagnósticos / puentes / candidatos autónomos | Testigo U03 y retiro formativo | Testigo U16 y límite por verificar |
|---|---:|---|---|
| M0 | 1 / 2 / 2 / 10 | F01 recupera signo y fracción. El retiro pide evaluar un producto con resta sin cuadrícula. | `f01-route-transfer` cambia a un modelo de costo. Verificar la generalización a factorización inversa y coeficientes racionales en el conjunto de variantes. |
| M1 | 6 / 12 / 17 / 41 | F07 distingue el papel del divisor y del residuo. En el retiro se calcula un nuevo residuo sin tabla. | `m1-f07-reserve-t-1` pide cociente y residuo en un reparto algebraico. La revisión autónoma usa las variantes reservadas. El censo identifica por separado la práctica guiada. |
| M2 | 6 / 14 / 20 / 30 | F08 comprueba el cero del denominador y recupera el dominio factorizado. El retiro usa una cancelación distinta. | `m2-f08-t-1` presenta un costo medio y pregunta por la exclusión que subsiste aun con la forma reducida dada. Ese caso evidencia conservación del dominio, con alcance limitado para evaluar construcción de la reducción. |
| M3 | 8 / 16 / 20 / 32 | F17 recupera identidad restringida y contrasta una aparente solución excluida sin tabla. | `m3-f17-t-3` pasa de un cociente con cancelación a compensar dos ajustes con restricciones distintas. En F18 se conserva la consigna de construir la ecuación auxiliar. El testigo mide su aplicación y el filtrado de raíces; la elección de método queda fuera de esa consigna. |
| M4 | 7 / 14 / 20 / 28 | F24 recupera el significado de «o» y pide una unión nueva sin rectas de ayuda. | `m4-f24-t-3` cambia a dos restricciones simultáneas. Queda por comprobar la elección autónoma de la operación de conjuntos cuando la consigna solicita resultados intermedios. |
| M5 | 7 / 14 / 17 / 21 | F30 recupera Pitágoras y desplazamiento coordenado. En el retiro se calcula una distancia sin triángulo. | `m5-f30-t-3` cambia a dos posiciones de un dron respecto de una baliza. Revisar que las variantes discriminen la distancia directa de la distancia por ejes, además del cálculo numérico. |
| M6 | 8 / 16 / 17 / 24 | F43 comprueba cobertura y frontera. En el retiro se elige la regla aplicable en un punto de cambio sin organizador. | `m6-f43-t-5` pide construir la gráfica completa desde un relato de avance, pausa y retroceso; la gráfica que construye el estudiante forma parte de la respuesta. Revisar el resto de las fronteras y variantes fuera de este testigo. |
| M7 | 8 / 16 / 17 / 24 | F50 recupera la admisibilidad de cortes y contrasta un signo racional sin dibujo. | `m7-f50-t-6` reconstruye un modelo desde una asíntota, un cero, un polo y un hueco. El retiro del puente comprueba solo signos, por lo que la construcción completa se verifica en la ruta. |
| M8 | 8 / 16 / 16 / 25 | F58 recupera identidad y rama inversa. El retiro verifica una composición afín sin tabla. | `m8-f58-t-3` pide valorar si una inversa cuadrática deshace todas las lecturas. Comprobar rama, imagen y extremos en las demás variantes; una identidad algebraica por sí sola deja fuera esas condiciones. |
| M9 | 8 / 17 / 16 / 26 | F66 recupera positividad de argumentos y filtrado. El retiro pide resolver otro caso sin el esquema de candidatos. | `m9-f66-t-7` confronta una conclusión incorrecta de un programa. La opción de justificación anterior anticipaba el dominio y la comparación decisiva. Se retiraron del enunciado de las opciones y quedaron en el feedback posterior. |

**Correcciones verificadas.** Las fases de predicción y retiro de los 162 puentes mantienen la fase ante una entrada escalar o de intervalos mal formada. El navegador señala el campo, conserva el texto y devuelve el foco para editar. Durante el retiro siguen ocultos los organizadores y la solución. En F08, F17, F18, F24 y F66 se retiraron pistas anticipadas de las opciones de justificación, como exclusiones, una factorización ya resuelta, límites calculados o la conclusión del problema. La explicación concreta se conserva después del envío. En F66 la regresión de ruta rechaza tanto el candidato inadmisible como una justificación incorrecta.

El censo enlaza 67 familias, 137 componentes con 274 sondas, 162 puentes y 261 candidatos de transferencia autónoma. Comprueba identidad, canal y firmas de estímulo en el alcance del filtro implementado. La independencia cognitiva y el desempeño estudiantil siguen abiertos. Las siete ampliaciones de plataforma siguen su [expediente de revisión](MM110_P1917_REVIEW.md). El denominador curricular oficial, la accesibilidad manual y las revisiones docente y empírica siguen pendientes.

### Revisión adicional de variantes U03/U16 (mismo candidato)

El recorrido posterior al primer corte examinó opciones de transferencia adicionales en bancos M1–M9, con un filtro literal de respuestas numéricas y una inspección contextual de los testigos señalados. Es un muestreo/cribado, no una prueba de independencia cognitiva del universo completo. Se identificaron y corrigieron fugas de solución anteriores a la respuesta en **M2/F13 t-2**, **M3/F15 t-2**, **M3/F16 t-3**, **M4/F26 t-3 y t-4**, **M4/F28 t-3 y t-4**, **M5/F29 t-4** y **M8/F52 t-4**. Las opciones ahora solicitan aplicar reglas generales de restricción de dominio, signos, localización cartesiana y composición; no enuncian el valor o resultado calculado. Se preservaron estímulos, claves, opciones distractoras no afectadas y feedback posterior, con regresiones específicas de aceptación y ausencia de anticipación. La prueba HTTP de F26 durante WITHDRAW ahora espera la recuperación FORMATO/HTTP 200, fase sin avance, sin evidencia ni otorgamiento, de acuerdo con el contrato corregido y sus pruebas nativas. No se concluye suficiencia por módulo: U03/U16 permanecen **2/4 en M0–M9** hasta examinar aprendizaje, autonomía, cobertura y revisión docente.

### Continuación de revisión de las restantes variantes U03/U16 (10 de diciembre de 2026)

Tras la integración del PR #192 (commit curricular `e953971e27a62bd7e525c99a17234d5eb9d2bd31`), se realizó otro cribado estructural de las justificaciones mostradas **antes del envío**. Se inspeccionaron las filas con `stage=T` de 27 archivos de bancos M1–M9, y los diez ítems de transferencia F01/M0 definidos en `mm110_f01_activities.py`. Este recuento por etiqueta de banco **no equivale** al inventario de 261 candidatos autónomos de la auditoría anterior: algunos tienen un estado, canal o elegibilidad diferente. Es un filtro literal más inspección contextual de los casos señalados; no verifica toda la independencia semántica ni la generalización estudiantil.

| Módulo | Filas T / casos F01 inspeccionados | U03 fundamentos | U16 transferencia | Hallazgo de esta continuación |
|---|---:|---:|---:|---|
| M0 | 10 casos F01 | 2/4 | 2/4 | Sin respuesta completa copiada literalmente en las opciones; revisar autonomía y criterios de asistencia. |
| M1 | 18 | 2/4 | 2/4 | Sin alerta de coincidencia numérica del filtro; revisión conceptual no exhaustiva. |
| M2 | 12 | 2/4 | 2/4 | F09 t-2 anticipaba la exclusión de un factor cancelado; corrección aplicada. |
| M3 | 32 | 2/4 | 2/4 | F20 t-1 entregaba la distancia escalada; corrección aplicada. |
| M4 | 28 | 2/4 | 2/4 | Sin nuevo hallazgo de ese filtro; conservar correcciones de F26/F28 de #192. |
| M5 | 25 | 2/4 | 2/4 | Sin nueva alerta de ese filtro; no equivale a cierre del módulo. |
| M6 | 31 | 2/4 | 2/4 | F41 t-3 indicaba el extremo abierto del rango; corrección aplicada. |
| M7 | 38 | 2/4 | 2/4 | Sin nueva alerta literal; pendientes evaluación de casos límite y transferencia. |
| M8 | 34 | 2/4 | 2/4 | Sin nueva alerta literal; pendientes rama inversa y rangos fuera del testigo. |
| M9 | 38 | 2/4 | 2/4 | Una coincidencia del número 1 en F60 t-4 es descriptiva, no respuesta calculada; seguimiento semántico abierto. |

En los tres casos corregidos se retiraron los valores ya calculados de la justificación previa al envío, reemplazándolos por principios matemáticos aplicables. Se conservaron estímulos, resultados esperados, índice de justificación correcta, distractores restantes y explicación posterior. Las pruebas de regresión comprueban la no anticipación y la aceptación/rechazo con el oráculo independiente. **U03/U16 permanecen 2/4** en todos los módulos: falta contrastar la suficiencia de los fundamentos para los estudiantes, progresión y generalización sin ayuda, cobertura y revisión docente/empírica. No hay nuevo cierre, promoción de gates ni cambio en la adopción curricular oficial.

**Brecha transversal U03 corregida en este PR.** En la pantalla del diagnóstico previo, una respuesta de formato inválido conservaba el intento en el servidor pero dejaba el foco en el botón y mostraba un mensaje genérico. Ahora el campo de respuesta conserva el texto, recibe foco y `aria-invalid=true` asociado a una explicación de formato (incluido denominador distinto de cero cuando se introduce una fracción); el aviso se retira al editar, y el intento y sus estados previos siguen intactos. Se añadieron pruebas de navegador para F62 y de persistencia del sondeo, sin cambiar el oráculo ni la concesión de evidencia. La modificación es compartida por las 67 familias diagnosticadas y no prueba por sí sola suficiencia de U03 en cada módulo.
