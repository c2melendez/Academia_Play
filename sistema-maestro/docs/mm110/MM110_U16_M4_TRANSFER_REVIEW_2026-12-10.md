# UNI v6.0 — Continuación U16, M4 (evaluación correctiva)

**Ámbito:** F22, F25 y F27 de MM-110, sobre `curriculum/mm110` posterior a las integraciones #195 y #197. La evaluación de fundamentos U03 y transferencia U16 se rige por el expediente modular: **2/4 parcial** en M0–M9. Las correcciones no son certificación ni equivalen a aceptación docente o empírica.

## Deficiencia verificada y reparación

Se inspeccionaron justificaciones de transferencia `stage=T` antes de registrar el intento. En cinco casos, el texto indicaba una conclusión de forma del conjunto solución que el estudiante debía deducir: singleton de intersección (**F22 t-3**); región interior o exterior del producto de factores (**F25 t-1 y t-2**); admisibilidad de un punto aislado de multiplicidad par (**F25 t-3**); y exclusión exacta del cero de una desviación absoluta (**F27 t-4**).

Se reemplazaron únicamente las opciones correctas de razonamiento por principios que requieren verificar intersecciones, signos por intervalos, multiplicidad par y ramas de valor absoluto. Permanecen intactos la expresión principal, las respuestas `expected`, los índices `correct_reason`, los demás distractores y el `feedback` posterior a la respuesta.

Las tres suites independientes existentes de F22, F25 y F27 recibieron regresiones de no anticipación y pruebas con oráculo de solución correcta, solución equivocada y razonamiento equivocado. CI del SHA final pendiente de comprobación en este expediente.

**Limitaciones:** el análisis contextual de estos cinco casos no demuestra suficiencia ni generalización de todas las variantes M4. U03/U16 continúan 2/4 para M4, sin elevar gates, sin adopción oficial, sin despliegue docente en Render y sin cambios Supabase. El contraste de F25 respeta la distinción entre signo al atravesar una raíz de multiplicidad par e inclusión de ese valor si el comparador lo permite.


## Revalidación 2026-12-13 · F23-T1/T2

La revisión transversal detectó que F23-T1 y F23-T2 contenían modelos y explicaciones con datos que no aparecían en sus enunciados. T1 suponía una lectura inicial de 11; T2 suponía un índice inicial de 4 y un incremento de 9. El estudiante no podía reconstruir esas condiciones desde el contexto original.

Corrección aplicada en el candidato PR #286:
- T1 ahora declara lectura inicial 11, disminución de 2 por unidad de ajuste y umbral mínimo 3. Se conserva el paso esperado `-2x>=-8` y la solución `(-inf,4]`.
- T2 ahora declara índice inicial 4, aumento de 9 por unidad de ajuste y umbral estricto 31. Se conserva el paso `9x>27` y la solución `(3,inf)`.
- Se añade una regresión que exige la presencia de valor inicial, tasa y umbral en ambos enunciados, y comprueba que las expresiones matemáticas del banco sigan alineadas.

F23-T3 ya declaraba lectura inicial y tasa; F23-T4 presenta explícitamente ambas expresiones. No se modificaron sus respuestas ni oráculos. La decisión permanece **REVIEW**; esta reparación no acredita por sí sola transferencia semántica completa ni eleva U16 por encima de 2/4.
