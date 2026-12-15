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
