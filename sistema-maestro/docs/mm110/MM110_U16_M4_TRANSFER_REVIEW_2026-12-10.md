# UNI v6.0 — Continuación U16, M4 (evaluación correctiva)

**Ámbito:** F22, F25 y F27 de MM-110, sobre `curriculum/mm110` posterior a las integraciones #195 y #197. La evaluación de fundamentos U03 y transferencia U16 se rige por el expediente modular: **2/4 parcial** en M0–M9. Las correcciones no son certificación ni equivalen a aceptación docente o empírica.

## Deficiencia verificada y reparación

Se inspeccionaron justificaciones de transferencia `stage=T` antes de registrar el intento. En cinco casos, el texto indicaba una conclusión de forma del conjunto solución que el estudiante debía deducir: singleton de intersección (**F22 t-3**); región interior o exterior del producto de factores (**F25 t-1 y t-2**); admisibilidad de un punto aislado de multiplicidad par (**F25 t-3**); y exclusión exacta del cero de una desviación absoluta (**F27 t-4**).

Se reemplazaron únicamente las opciones correctas de razonamiento por principios que requieren verificar intersecciones, signos por intervalos, multiplicidad par y ramas de valor absoluto. Permanecen intactos la expresión principal, las respuestas `expected`, los índices `correct_reason`, los demás distractores y el `feedback` posterior a la respuesta.

Las tres suites independientes existentes de F22, F25 y F27 recibieron regresiones de no anticipación y pruebas con oráculo de solución correcta, solución equivocada y razonamiento equivocado. CI del SHA final pendiente de comprobación en este expediente.

**Limitaciones:** el análisis contextual de estos cinco casos no demuestra suficiencia ni generalización de todas las variantes M4. U03/U16 continúan 2/4 para M4, sin elevar gates, sin adopción oficial, sin despliegue docente en Render y sin cambios Supabase. El contraste de F25 respeta la distinción entre signo al atravesar una raíz de multiplicidad par e inclusión de ese valor si el comparador lo permite.
