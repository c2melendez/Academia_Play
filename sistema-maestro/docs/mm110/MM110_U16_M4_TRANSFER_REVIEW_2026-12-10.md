# UNI v6.0 — Continuación U16, M4 (evaluación correctiva)

**Ámbito:** F22, F25 y F27 de MM-110, sobre `curriculum/mm110` posterior a las integraciones #195 y #197. La evaluación de fundamentos U03 y transferencia U16 se rige por el expediente modular: **2/4 parcial** en M0–M9. Las correcciones no son certificación ni equivalen a aceptación docente o empírica.

## Deficiencia verificada y reparación

Se inspeccionaron justificaciones de transferencia `stage=T` antes de registrar el intento. En cinco casos, el texto indicaba una conclusión de forma del conjunto solución que el estudiante debía deducir: singleton de intersección (**F22 t-3**); región interior o exterior del producto de factores (**F25 t-1 y t-2**); admisibilidad de un punto aislado de multiplicidad par (**F25 t-3**); y exclusión exacta del cero de una desviación absoluta (**F27 t-4**).

Se reemplazaron únicamente las opciones correctas de razonamiento por principios que requieren verificar intersecciones, signos por intervalos, multiplicidad par y ramas de valor absoluto. Permanecen intactos la expresión principal, las respuestas `expected`, los índices `correct_reason`, los demás distractores y el `feedback` posterior a la respuesta.

Las tres suites independientes existentes de F22, F25 y F27 recibieron regresiones de no anticipación y pruebas con oráculo de solución correcta, solución equivocada y razonamiento equivocado. CI del SHA final pendiente de comprobación en este expediente.

**Limitaciones:** el análisis contextual de estos cinco casos no demuestra suficiencia ni generalización de todas las variantes M4. U03/U16 continúan 2/4 para M4, sin elevar gates, sin adopción oficial, sin despliegue docente en Render y sin cambios Supabase. El contraste de F25 respeta la distinción entre signo al atravesar una raíz de multiplicidad par e inclusión de ese valor si el comparador lo permite.


## Revalidación 2026-12-13 · F23-T1/T2 (alerta descartada)

El barrido estático de tokens numéricos marcó F23-T1/T2 porque las justificaciones contienen −2, 11, 4 y 9. La inspección del contrato de entrega y de `pilot/mm110_m4_f22.html` confirma que `mm110_m4_f22.py::_public` incluye el campo `expression` en cada intento y que la interfaz lo presenta en el elemento `#expression` antes del enunciado y de las opciones. Por tanto, `-2x+11>=3` y `9x+4>31` son visibles al estudiante; los valores no se ocultan ni se revelan como solución. La alerta es un falso positivo. Se conservan banco, enunciados, oráculos y pruebas originales; no se registra brecha ni reparación para F23-T1/T2.


## Barrido de variantes activas M4–M9 · 2026-12-13

Se repitió el análisis excluyendo los ítems con `retired_from_new_attempts`. Resultado: 148 variantes T activas, distribuidas M4=28, M5=21, M6=24, M7=24, M8=25 y M9=26. No hay duplicados exactos de la pareja `(operation, stimulus)` entre esas variantes.

Las parejas de mayor similitud textual corresponden a plantillas de una misma familia con estímulos matemáticos distintos; no son duplicados de operación/estímulo. Dos alertas se descartaron al inspeccionar la ejecución: F23-T1/T2 muestran su expresión en la interfaz; M5-F33-T1/T2 están retirados y las variantes activas T3/T4 cubren una recta vertical y una oblicua. M5-F30-T1 es el caso límite de distancia cero y T2 el caso no nulo. No se cambia el banco de M5.

Este barrido es estructural y de similitud textual; no demuestra por sí solo novedad semántica ni transferencia empírica. **U16 permanece REVIEW, 2/4.**


## Revalidación acumulativa M4–M5 · 2026-12-15

Base técnica recuperada: 92c8f5ea3d1b10bf290c54a7d0c1a6c5aef9275b, checkout c86140ae228bcb30ac4e62c2f7031c94347fc3bf, árbol idéntico c806f1da6cabc5baf00c45903764556c911a080c. Contratos 49613203745/job 152787894742: 1248/1248, recibo 16915806661; Chromium 49613204010/job 152787895240: 318/318 y 9 contrastes, recibo 16915943128. PG 49613203776, contenedor 49613203826 y exportación 49613203977 correctos. Logs y metadatos consultados, no ZIP. Conservar evidencia por impacto, no repetir campañas terminales.

Auditoría semántica de las 28 T activas M4 y 21 M5, reconciliando correcciones anteriores. F25-T3 elimina del enunciado el anuncio de factor repetido y punto aislado, conserva factorización completa y criterio de multiplicidad. F25-T4 elimina clasificación anticipada, requiere examinar ceros, signos y multiplicidades. F26-T3 pregunta por el efecto de simplificar sobre el dominio, sin anunciar el punto de cancelación; T4 exige determinar puntos críticos sin enumerar de antemano hueco, polo par y cero repetido ni afirmar el signo del cociente reducido. F28-T4 conserva la instrucción condicional para responder vacio pero elimina la premisa anticipada de un intervalo real no vacío sin enteros; distractor de redondeo general. Se mantienen reglas generales necesarias y datos legítimos visibles de F22/F23/F24/F27 y otros T. Comparación estructural ejecutada: solo prompt y/o choices de cinco T M4, y expression/choices de una T M5; todos los estímulos matemáticos, resultados, claves, IDs, métodos, retroalimentación posterior, estados de retiro y demás registros preservados. Pruebas focales existentes amplían inspección de enunciado y opciones, sin duplicar suites.

U03: 48 recomendaciones de M4–M5 revisadas; 5 apoyos REUSE: F25/fixed → F26 (signo fijo), F24/union → F28 (alternativas y dominio), F14/Aislar variable → F31 (extremo desde promedio), F01/foundation-fraction → F32 (razón fraccionaria), F32/negative → F35 (tasa decreciente). Las cuatro habilidades de cobertura ordinarias están registradas; F01 usa la recuperación fraccionaria ya vigente. 53 filas M4–M5, total global 276 apoyos, 180 relaciones únicas y 67 familias. Comparación de grafo original/candidato y DAG ejecutadas; cuatro refuerzos de relaciones existentes, una nueva conexión orientativa F14→F31. Pruebas de proyección sobre estados sintéticos NOT_OBSERVED/OBSERVED, incluyendo opción F01 de referencia sintética, no observaciones de alumnos; ajustar inventario y recorrido Chromium. No cambio de acceso, evidencia acreditada ni dominio.

SAC: extracto de require/sac_action de pace.py blob b1f1ab0c195d565b355eccb407c5b22665915333 ejecutado en Python sobre proyecciones causales revisadas: M2-M3 técnico CONTINUE, transferencia y fundamentos M4–M5 VERIFY_CANDIDATE, revisión humana INTERVENE, F56 ESCALATE_RESERVED_DECISION, todos continue_independent=true, autoridad diagnóstica. STEM-08 MEASURE: registros nativos contienen observaciones de workflow/suites, no ventanas comparables de aceptación curricular. U03/U16 REVIEW 2/4, U14 sin nueva calificación. Sin nueva inspección bibliográfica, aprobación docente, revisión manual o empírica, cierre de módulo ni publicación. No checkout integral local ni ejecución integral del lote nuevo; E2 pendiente CI exacta.
