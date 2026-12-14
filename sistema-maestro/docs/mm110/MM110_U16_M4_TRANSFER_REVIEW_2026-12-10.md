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
