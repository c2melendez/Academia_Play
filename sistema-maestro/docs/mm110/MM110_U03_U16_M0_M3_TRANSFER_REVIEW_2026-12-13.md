# MM-110 · Revisión interna U03/U16 de M0–M3
Fecha: 2026-12-13  
Base revisada: `curriculum/mm110` · `77b269ed031f02df596dd4fc67fb9c9c6111e68a`  
Decisión interna: **REVIEW** para U03 y U16. No equivale a PASS académico ni a cierre de módulo.

## Alcance y fuentes

Revisión estática de las rutas de fundamentos y de las variantes T de F01–F21. Los libros se usan como anclas matemáticas, no como sustitutos del sílabo ni como prueba de oficialidad curricular:

- Swokowski y Cole, *Álgebra y trigonometría con geometría analítica*, 13.ª ed., §1.1, pp. impresas 3–4 (PDF pp. 22–23): propiedad distributiva en ambos sentidos y producto de dos sumas mediante aplicaciones sucesivas. El ejemplo numérico sirve como comprobación, no como demostración de identidad.
- Sullivan, *Algebra & Trigonometry*, 11.ª ed., §R.1, p. impresa 10 (PDF p. 48) y ejercicios/discusión p. 16 (PDF p. 54): distribución para quitar paréntesis, combinar expresiones y multiplicar binomios.
- Sullivan, §R.4, pp. 39–46 (PDF pp. 77–84), §R.5, pp. 49–55 (PDF pp. 87–93) y §R.6, pp. 57–60 (PDF pp. 95–98): operaciones polinómicas, factorización y división.

Las referencias anteriores apoyan el contenido matemático examinado; no acreditan por sí mismas que el programa reconstruido sea un sílabo oficial vigente.

## U03 · Fundamentos, diagnóstico y recuperación

- 67/67 objetivos tienen grupo de diagnóstico directo; 137 componentes y 274 sondas tipadas.
- El mapa contiene 67 objetivos, 168 enlaces únicos entre familias, cero fuentes desconocidas, cero grupos de sonda ausentes y cero ciclos en el grafo de apoyo. Las 67 familias tienen 139 referencias bibliográficas a fuentes declaradas; no hay referencias a identificadores de fuente desconocidos. Esto acredita trazabilidad estructural, no una reapertura página por página de las 139 citas.
- El diagnóstico es voluntario, no concede crédito ni bloquea el acceso a una ruta. La recuperación es orientativa y separa observación, práctica dirigida y revisión; una observación ausente no se interpreta como déficit demostrado.
- Las 67 rutas del manifiesto ya declaran `diagnostic_oracle_id = mm110-direct-foundation-exact`. La brecha técnica era que el motor no verificaba que ese identificador resolviera al evaluador que procesa las sondas. El PR #286 añade el enlace ejecutable y pruebas que fallan cerrado si el manifiesto, las rutas y los 67 grupos dejan de corresponder.
- No se ha adjudicado todavía la validez semántica de los 168 enlaces ni la eficacia de recuperación con estudiantes.

**Valoración U03: 2/4 (parcial; REVIEW).** La cobertura estructural y el carácter no punitivo están comprobados; queda validar la pertinencia de cada enlace y observar recuperación real. No promover estado ni gate.

## U16 · Transferencia por módulo

Se inspeccionaron 72 variantes T de M0–M3: F01 (10), F02–F07 (18), F08–F13 (12) y F14–F21 (32).

| Módulo | Hallazgo de transferencia | Decisión |
|---|---|---|
| M0 · F01 | Contextos de perímetro, descuento fraccionario, cargos negativos, tasa, variación, escala, reparto, factorización inversa e inventario neto. No se encontró que la opción de razonamiento correcta adelantara el resultado. Las pruebas de transferencia verifican que usar una pista vuelve asistido el intento y no genera evidencia elegible; existe recorrido sin ayuda. | REVIEW; sin corrección de contenido adicional identificada en esta pasada. |
| M1 · F02–F07 | Variantes sobre cancelación de términos principales, suma/resta de modelos, área de rectángulo, diferencia de áreas, productos conjugados, factorización y división polinómica. Las opciones correctas revisadas aportan el principio de decisión, no el resultado calculado. Las pruebas de banco y almacenamiento separan intentos asistidos de evidencia autónoma. | REVIEW; sin filtración directa adicional identificada en esta pasada. |
| M2 · F08–F13 | Se localizaron anticipaciones en F10-T2 (exclusión numérica), F11-T2 (valores excluidos enumerados) y F13-T1 (producto del conjugado adelantado). | Reparaciones en PR #257; preservar ID, respuesta y criterio. |
| M3 · F14–F21 | Se localizaron anticipaciones en F19-T1/T2 (candidatos del cuadrado adelantados). F21-T1/T2 repetían el mismo modelo de movimiento con datos distintos. | PR #257 retira las anticipaciones; PR #261 añade F21-T5, comparación de recibos para reconstruir costo unitario y cargo fijo, y retira T2 de nuevas emisiones conservando intentos históricos. PR #276 reconcilia el censo global F21/F43. |

### Correcciones U16 relacionadas fuera de M0–M3

- M4/F26-T3/T4: PR #257 elimina resultados intermedios anticipados.
- M5/F32, F33 y F34: las correcciones previas están documentadas en `MM110_U16_M5_TRANSFER_REVIEW_2026-12-10.md`.
- M6/M7: los hallazgos previos F37, F39, F45 y F51 están documentados en `MM110_U16_M6_M7_TRANSFER_REVIEW_2026-12-10.md`; PR #259 corrige F51-T4 y PR #266 conserva intentos ante respuestas de dominio/formato en F37/F43.
- M8/M9: los hallazgos previos están documentados en `MM110_U16_M8_M9_TRANSFER_REVIEW_2026-12-10.md`; PR #259 corrige opciones de F61/F62/F63.

Los PR #257, #259, #261, #266 y #276 tienen suites técnicas verdes en sus SHA candidatos. Permanecen en borrador para revisión; #276 declara expresamente que no autoriza cerrar los PR de origen. Checks verdes no equivalen a aceptación docente, empírica ni a integración en la rama curricular.

**Valoración U16: 2/4 (parcial; REVIEW).** Se comprobó diversidad de contextos y se localizaron/encaminaron correcciones de anticipación. No se eleva a 3/4: falta completar la revisión semántica independiente de todas las variantes, confirmar la retirada de ayudas en todos los recorridos pertinentes y obtener observación de transferencia en estudiantes.

## Límites y continuidad

- U03 y U16 siguen en REVIEW; no se cambia `MM110_DESIGN_TRACE` a PASS ni se cierra M0–M3 o MM-110.
- La reconstrucción curricular conserva su condición de propuesta; no se declara sílabo oficial vigente.
- No se atribuye aprobación docente o empírica, no se modifica examen ni crédito, no se promueve ningún gate y no se solicita despliegue Render ni integración Supabase.
- Próxima acción pedagógica prioritaria: revisar la semántica y la autonomía de las variantes T restantes en M4–M9 contra el mismo criterio, integrar únicamente candidatos autorizados y volver a ejecutar las pruebas afectadas antes de cualquier cierre.


## Revisión focal M0–M4 — 2026-12-14

Base candidata #294 `e524567de6979a6546d0ad3d583c29e1d028696e`, CI 49446861355/49446861378 aún no terminal al preparar este corte; PG 49446861400, contenedor 49446861323 y exportación 49446861304 verdes. Se conserva la campaña anterior, no se atribuye su evidencia al árbol nuevo. Cribado de justificaciones y estímulos de 100 T (M0=10, M1=18, M2=12, M3=32, M4=28), sin afirmar revisión semántica integral ni eficacia empírica. U03 y U16 §12 del mandato UNI v6.1: recuperación no punitiva y caso nuevo pertinente sin apoyos de resolución indebidos. Fuentes/páginas del anclaje adoptado preservadas; no se reabren los libros ni literatura en este corte (consulta nueva NOT_VERIFIED).

- F02 T5/T-v2: las preguntas anticipaban una disminución del grado y excluían el cuarto grado; se solicita determinar el criterio después de reducir, sin entregar cancelación concreta. La diferencia es 3x−3 (grado 1) y 5x²+2 (grado 2), respectivamente; conservadas en explicación y oráculo.
- F07 T-v3: la pregunta de justificación entregaba el residuo 4 y la opción correcta su grado cero. Se sustituye por el criterio general R=0 o grado(R)<grado(D), con reconstrucción P=DQ+R. El cálculo (x²+1)(2x²+1)+4=2x⁴+3x²+5 queda en explicación posterior; 0<2. No se cambia cociente/residuo ni forma exigida.
- F10 T2: opciones incluso incorrectas revelaban que el numerador final era cero. Se retira esa pista en ambas y se conserva el criterio de dominio original; respuesta reducida 0/1, LCD x−8 y exclusión {8}, no todos los reales. F11 T1: opciones daban explícitamente una exclusión (cero); se solicitan las restricciones de los denominadores internos y del divisor completo, sin darlas. (x+7)/(x−2) solo para x≠0,2. Se conservan claves de razón; se reformulan distractores únicamente cuando también entregan el resultado. M0/M3/M4: no se detectó otra filtración concreta que justifique cambios en esta pasada; F23 mantiene decisión anterior de alerta descartada, F25/F26 conservan el análisis de factores y dominio original.
- U03: F07→F02/Grado tras reducción y F10→F08/Hueco tras cancelar, apoyos voluntarios existentes, sin nuevos bloqueos; 267 apoyos, 176 relaciones únicas, 67 familias, DAG sin ciclos. Regresiones preparadas para el texto público M1, aceptación y rechazo de matemáticas/razón, exclusiones completas y LCD exacto en M2, censo y navegación. Decisión pedagógica: preferir criterio general recuperable a ocultar toda representación; hipótesis verificable en estudiantes: justificar y resolver sin recibir el resultado anticipado, sin inferir eficacia de CI. Diversidad pendiente: F07 tres divisiones con grados distintos, F10 dos combinaciones (no nula y cancelación total), F11 dos cocientes compuestos; no equivalen a operaciones cognitivas necesariamente distintas. F20 mantiene tres ecuaciones de distancia y una imposibilidad; F23 cuatro desigualdades afines con condiciones distintas. Requiere revisión de diversidad con criterio y evidencia, no inflar conteos. Sin promoción, examen, gates, diseño, acceso ni deploy. U03/U16 REVIEW 2/4; E2 hasta CI del árbol nuevo.


## Revisión focal de diversidad y canales reales — 2026-12-14

Base del nuevo corte `c244f2039eb00d4eaa976ac606c7102b47ae4568`, publicada en #294 tras verificar 1539/1539 pruebas del padre e524567de6979a6546d0ad3d583c29e1d028696e (1213 contratos, 312 Chromium, 9 contrastes, 5 PG; contenedor/exportación OK). No transferir evidencia a otro árbol. CI del HEAD en curso al preparar este trabajo. Releído el mandato UNI v6.1 §§11.2 y 12: U03 fundamentos accesibles/recuperables y diagnóstico no punitivo; U14 consolidación y variación significativa, sin novedad artificial; U16 caso nuevo pertinente y retirada de ayudas cuando corresponda. No exigir dos etiquetas de operación ni una cuota artificial: evaluar la finalidad de la tarea y los casos de frontera del diseño aprobado. Fuentes existentes preservadas; no nueva revisión bibliográfica (NOT_VERIFIED).

### Censo corregido de las seis familias prioritarias

Se contrastaron MANIFEST, bancos ordinarios, M1_RESERVED, M2_RECOVERY, carga de POOLS y proyector nativo transfer_inventory/active_review_packet. El cribado previo de 100 T se refería a los bancos ordinarios, no al inventario completo ejecutable. Este corte focal comprende 37 T registradas, 35 activas (32 candidatas autónomas y 3 guiadas de F07), 2 históricas F56. Candidata no equivale a primera exposición sin ayuda observada ni competencia aceptada. Las seis familias tienen una sola etiqueta de operación y de representación en sus candidatos activos; esto no es un fallo automático de U14/U16.

| Familia | Canal y censo activo | Diversidad matemática observada, no empírica | Brecha / decisión |
|---|---|---|---|
| F07 | 3 guiadas, 11 reservadas autónomas; division, VERBAL | Divisor lineal y de grado superior; residuo nulo, constante y lineal; factor y no factor; evaluación P(r), potencias ausentes, divisor no mónico (T11). | No reducir el censo a 3 ni inventar etiquetas cognitivas. Retirar la anticipación de grado en reserve-T2 y normalización específica en reserve-T11; preservar cálculo y criterio de identidad. |
| F10 | 5 de ruta; f10, VERBAL | Suma no nula (T1/reserve1), cancelación total (T2/recovery), multiplicidad máxima y cancelación parcial (reserve2), dominio original. | Repetición útil para recuperación; retirar anticipación de cero en recovery; no exigir otro tipo de operación incompatible. |
| F11 | 5 de ruta; f11, VERBAL | Cociente con restricciones internas/externas, formas reducidas de grado distinto, numerador que se anula y dominio restringido (reserve2). | Retirar pista de numerador nulo de prompt/distractor de reserve2; conservar 0/1 y exclusiones 14,9 en feedback. |
| F20 | 4 de ruta; f20, VERBAL | 3 distancias positivas con dos fronteras y 1 umbral negativo imposible. | Falta caso autónomo T de distancia cero (enseñado y evaluado en C2 y E). Preparar nueva variante con ID distinto, no reemplazar histórico. |
| F23 | 4 de ruta; affine_inequality, VERBAL | 2 pendientes negativas (estricta y no estricta), 1 positiva, 1 comparación constante verdadera. | Falta contradicción constante en T (enseñada C2 y evaluada E). Preparar nueva variante con ID distinto; preservar criterios de equivalencia. |
| F56 | 3 de ruta; construct_inverse, GRAPHICAL; 2 retiradas | Construir inversa en tramos de pendientes diferentes, extremo abierto/cerrado, dominio/rango desconectados y puntos aislados. | Diseño exige también identificar no inyectividad y testigo de colisión; T2 de pares está retirada y no cuenta. Añadir caso nuevo que preserve construcción gráfica y testigo de colisión con contrato de evaluación explícito; no reactivar T1/T2 ni disminuir exigencia de construcción. |

### Reparaciones concretas preparadas en bancos secundarios

- F07 reserve-T2: pregunta/opción no declaran que el residuo sea lineal ni grado 1. Conserva x² y x+5; explicación verifica identidad y 1<2. F07 reserve-T11: no se regala 4(x−1/2) ni el ajuste numérico. Conserva cociente 3/2x²+2x−7/4, residuo 13/2 y clave; normalización y P(1/2) en explicación posterior. Contraste exacto: (4x−2)(3/2x²+2x−7/4)+13/2=6x³+5x²−11x+10.
- F10 T-recovery: retirar afirmación previa de cancelación/cero de todas las opciones; se conserva LCD x+9, 0/1 y exclusión {−9}. F11 T2-reserve: pregunta y distractor no anuncian numerador nulo; 0/1 solo para x≠14,9, explicación original intacta. Regressiones sobre texto previo completo, razones, respuestas, exclusiones incompletas y LCD no mínimo. Los 4 IDs, estímulos matemáticos, respuestas, claves, canales, políticas, exámenes e historial permanecen intactos. Censo de 267 apoyos/176 relaciones no cambia; fundamentos F07→F02 y F10→F08 ya incorporados en el HEAD.
- Se añade contrato de revisión de las seis familias por IDs, representación, operación, canal, aceptación desconocida y ausencia de autoridad; evita atribuir 3 candidatas a F07 o contar retiradas de F56. No cambiar proyector operativo ni gates. Pruebas preparadas, sin ejecutar en este árbol.

### Próximos casos propuestos (no registrados ni emitidos)

F20: sensor de ajuste exacto |7x−18|=0, dos ramas coincidentes 7x−18;7x−18, solución única 18/7, con rechazo de vacío/segunda raíz distinta. F23: dos indicadores con la misma tasa y condición estricta 19x+2>19x+5, paso 2>5, conjunto vacío, con rechazo de R y paso no equivalente. Antes de emitirlos: contrastar colisiones con TODO el runtime, registrar nuevos IDs/manifest/ruta y censo, validar oráculo independiente, retroalimentación, navegador y casos negativos. F56: diseñar gráfico de dos tramos de dominios disjuntos con imágenes superpuestas; exigir reflejo completo y testigo de dos entradas distintas para una salida, no aceptar como función inversa. Revisar si contrato construct_inverse admite relación no funcional; si no, ampliar contrato sin reducir evaluación ni romper historial. No ejecutar nueva campaña hasta verificar HEAD actual. U03/U16 permanecen REVIEW 2/4; U14 análisis focal, sin nueva calificación formal, sin PASS, SAC, cierre o despliegue.


## Reconciliación tras CI del corte M0–M4 — 14-dic

HEAD publicado `c244f2039eb00d4eaa976ac606c7102b47ae4568`: contratos [49460058861](https://github.com/c2melendez/Academia_Play/actions/runs/49460058861), job 152254616833, 1214 pruebas, dos fallos (logs leídos): `test_transfer_prompts_do_not_expose_intermediate_results` F02-T5 y `test_reused_foundations_for_preimages_and_restricted_quadratics`. Chromium, PG, contenedor y exportación success según proveedor; no transferir PASS al nuevo árbol. F02 conserva pregunta, estímulo, resultado 1, razón correcta índice 1 y explicación; sustituye únicamente distractor que mencionaba descenso de grado por la idea errónea de tomar mayor exponente sin reducir. Para F07→F02 el servidor reconoce `/m1` (no `/m1-f02`), el cliente separa hash familia/subhabilidad y decodifica, y prueba preexistente usa `/m1#F03/...`: se corrige la expectativa exacta a `/m1#F02/Grado%20tras%20reducci%C3%B3n`, sin cambiar navegación, crédito ni reglas de recuperación. Se conserva como ancestro el commit preparado `2d635dd2c5982933f47873e8571378b3f20d216a` con cuatro correcciones F07/F10/F11 y pruebas de censo por canal; no publicar ese corte intermedio por separado. Comprobación estática: JSON válido, comparación estructural confirma único distractor modificado, URL coherente con servidor/cliente. E2 hasta nueva CI exacta; no ejecución local ni nueva fuente consultada. Mantener U03/U16 REVIEW 2/4, U14 sin nueva nota, 267 apoyos/176 aristas, sin cambio de oráculo, examen, alcance, gates, acceso ni deploy. Siguiente: verificar cinco flujos y recibos del nuevo HEAD; corregir únicamente defectos demostrados. Si verde, abordar F20 distancia cero y F23 contradicción constante dentro del diseño, con manifiesto/censos/oráculo/negativos/navegación; F56 construcción y testigo sin rebajar exigencia. No activar §10 ni fusionar PR duplicados.


## Corte candidato: casos límite F20/F23 y contrato F56 — 14-dic-2026

Base exacta: `396d3adeaed99485fc6e82201aeab3a7f30a48ba`, rama del PR #294. Se prepara un árbol hijo **sin publicar la referencia** mientras sus contratos y Chromium sigan activos. No se cancela/repite la campaña previa. Tres flujos de esa campaña observados SUCCESS (PG, contenedor, exportación); dos IN_PROGRESS en la observación previa a preparar el corte. Sin transferir PASS al árbol hijo.

- F20-T5: sensor de coincidencia exacta, |7x−18|=0. Las dos ramas son 7x−18 y 7x−18; x=18/7, solución única distinta. Sustitución independiente con racionales; se rechaza una segunda raíz inventada, rama alterada y razón incorrecta. Dentro del diseño adoptado M3 (cero, positivo, negativo), sin modificar oráculo. Conserva F20-T1–T4 y los C2/exámenes, incluidos históricos retirados.
- F23-T5: dos indicadores 19x+2 y 19x+5, requisito estricto primero>segundo. Restar 19x deja 2>5; la diferencia es −3 para todo real, por lo que no hay ajuste. Se rechaza R, paso invertido y razón incorrecta. Dentro del diseño M4 (identidades y contradicciones), sin modificar oráculo. Conserva T1–T4, exámenes y estados de retiro. Repetición útil con cambio de caso, no nueva operación cognitiva.
- Se agregan dos IDs nuevos después de T4, únicamente al banco T, manifiesto y ruta, no a exámenes. Proyección esperada: 1394 registrados, 1283 activos, 111 históricos; 332 T registradas, 284 T activas, 266 candidatas autónomas, 18 guiadas y 232 E activos. 267 apoyos y 176 aristas se conservan. Son cuentas esperadas; la prueba de runtime/manifest, el cribado exacto integral y las negativas se deben ejecutar en el SHA nuevo. El cribado manual inspeccionó bancos objetivo y grupos guía/diagnóstico F20 y F23; no es una certificación de no colisión semántica ni una nueva lectura bibliográfica.
- Pruebas preparadas: claves independientes, positivos/negativos, rechazo de las cuatro T anteriores con razones erróneas, quinto intento sin filtración, persistencia SQLite y aislamiento; recorrido Chromium móvil de ambos quintos intentos, laboratorio oculto en T, recarga, feedback y foco. Sin pruebas nuevas ejecutadas localmente. E2 hasta CI exacta.

### F56: ampliación de contrato propuesta, no emitida

Diseño M8 adoptado exige reflexión completa y reconocer cuándo la inversa no es función. El contrato vigente `construct_inverse` retorna INCONCLUSIVE mediante `Budget("noninjective graph")` ante imágenes de ramas que se solapan; el test de oráculo `test_inverse_full_graph_exact` preserva expresamente esa frontera. No registrar T6 ni cambiar una expectativa INCONCLUSIVE a VERIFIED para el contrato histórico; no usar `inverse_pairs` retirado como sustituto de construcción.

Caso de diseño original: f(x)=2x+11 en [−4,−2] y f(x)=9−x en (1,4]. Sus imágenes son [3,7] y [5,8), con intersección [5,7]. La relación inversa completa contiene dos segmentos (3,−4)→(7,−2), cerrados, y (5,4)→(8,1), cerrado/abierto. Dominio de relación [3,8), rango [−4,−2] ∪ (1,4]. Testigo exacto f(−5/2)=f(3)=6, entradas distintas. Debe exigirse la construcción íntegra y un testigo válido, no únicamente elegir "no". El contrato propuesto separado `construct_inverse_relation` validaría igualdad de relaciones de segmentos con solapamiento de abscisas, extremos, dominio/rango e inclusión de un par de preimágenes distintas de una misma salida. Mantener el contrato anterior intacto; especificar formato de respuesta, adaptador gráfico/textual accesible y oráculo independiente en revisión exacta antes de registrar ítem. Casos negativos: omitir tramo, cerrar extremo 8, cambiar signo en vez de reflejar, declarar función, testigo con dos entradas iguales o fuera de dominio, colisión no real. Revisión de pertinencia y autorización de modificación del contrato según RUNBOOK, no aprobación implícita de alcance. No se califica F56 como resuelta.

U03/U16 REVIEW 2/4; U14 sin nueva calificación. Siguiente: localizar resultados y recibos de `396d3ad` primero. Si cinco verdes, verificar que HEAD/base no se movieron, revisar el diff del objeto preparado, publicar por CAS y comprobar CI exacta. Si algún fallo, corregir la causa sobre HEAD y reconciliar este árbol; no saltar CI fallida. No merge, activación §10, SAC inventado ni publicación Render.


## Recuperación fundacional focal F20 — 14-dic, segundo lote

Base publicada `ae2856643afec65205c132bd05a6110a5f31bb3a` (PR #294), incorporación F20/F23. El grafo anterior de F20 solo alcanzaba F12/F01; no existía enlace directo ni transitivo hacia resolución lineal F14. El diseño adoptado de F20 exige dos ramas, caso cero e imposible; para resolver ambas ramas se requiere aislar la variable (incluidos coeficientes racionales). Se verificaron las variantes F14 C1-1/C1-2 y la subhabilidad registrada `Aislar variable`. Se añade exclusivamente un apoyo asesor F20→F14, con recuperación selectiva /m3-f14#Aislar%20variable al completar ruta y retorno a la página formativa si la ruta todavía no está completa. Conservar F12, sonda F20 y todos los otros enlaces. No se convierte en prerrequisito de acceso ni cambia dominio, reglas, currículo, ítems, oráculo, examen o estados históricos. El grafo esperado contiene 268 apoyos, 177 conexiones únicas, 67 familias, sin ciclos (inspección estructural). Se preparan pruebas de estado no observado/observado/agotado, URL exacta, alcance transitivo y actualización de la expectativa de navegador del contador. Reusar navegador existente; no nueva campaña mientras la de ae28566 esté activa. E2, no nuevo PASS de producto ni nueva nota U03/U16. No requiere nueva aprobación curricular porque solo materializa un apoyo voluntario del diseño existente.
