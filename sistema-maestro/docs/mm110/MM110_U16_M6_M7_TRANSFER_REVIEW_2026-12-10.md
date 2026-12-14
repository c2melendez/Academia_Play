# UNI v6.0 — Auditoría U16: transferencias restantes M6 y M7

**Situación:** esta revisión técnica es una corrección acotada bajo la rúbrica U16, que permanece en 2/4 para M0–M9; U03 también permanece 2/4. No acredita suficiencia docente, transferencia empírica ni cambios curriculares oficiales.

Se relevaron justificaciones T de los bancos F36–F43 y F44–F51. Cinco opciones de respuesta correcta anticipaban parte del resultado y fueron reformuladas para exigir cálculo o análisis del estudiante:

| Módulo/familia | Variante | Pista antes de responder | Corrección |
|---|---|---|---|
| M6/F37 | t-3 | Indicaba explícitamente la meseta completa como preimagen del nivel dado. | Resolver la preimagen tramo por tramo y unir solo los instantes admisibles. |
| M6/F39 | t-4 | Enumeraba el tramo horizontal, el cruce inclinado y el punto aislado como ceros. | Determinar ceros de cada tramo y comprobar apertura y pertenencia. |
| M7/F45 | t-4 | Indicaba que el polinomio reducía a constante no nula y su grado. | Reducir antes de decidir entre cero y constante. |
| M7/F51 | t-2 y t-3 | Afirmaba que el costo medio decrecía, revelando cómo elegir el lote óptimo. | Construir el costo medio y comparar tamaños admisibles. |

El testigo histórico F51 t-2 conserva `retired_from_new_attempts=true` y no se reactivó. Se conservan `expected`, `correct_reason`, identificadores, operaciones y feedback posterior. Regresiones en las suites M6/M7 verifican la no anticipación y la aceptación/rechazo mediante los respectivos oráculos. La ausencia de filtración literal no es prueba de independencia semántica universal.

**Continuidad:** U16 y U03 permanecen 2/4 en M6 y M7; no se promueven gates, no se declara cierre ni despliegue docente Render o integración Supabase.


## Revisión focal F44 · fundamentos y transferencia (2026-12-14)

**Fuente de contraste bibliográfico, no sustituto de las fuentes adoptadas:** Sullivan, *Algebra & Trigonometry*, 11.ª ed., §4.3, pp. impresas 299–306. La sección define la función cuadrática y dominio real, desarrolla la forma de vértice mediante completar el cuadrado, identifica vértice/eje, transformaciones, y máximos/mínimos. La propuesta M7 mantiene como fuentes trazadas Swokowski 13.ª y Larson 8.ª; Sullivan se usa aquí solo como contraste adicional y no se declara texto prescrito.

**Cobertura observada en el banco activo F44:**
- Fundamento A: completar cuadrado, forma canónica, vértice, eje y rango.
- Puente B/C1: discriminante/raíces reales y paso de la forma general a la forma de vértice.
- C2: discriminante negativo/positivo y rango en dominios restringidos, con extremos abiertos/cerrados.
- Transferencia activa: T3 y T4 exigen reconstruir la forma de vértice y rango desde polinomios con orientaciones y vértices distintos; T5 exige reconstruir (a,h,k) desde tres lecturas, justificando simetría y escala. T1/T2 permanecen retirados de nuevas emisiones.
- Las opciones correctas expresan principios generales y no anticipan los valores de los modelos. T3/T4 son consolidación estructural, no se cuentan como dos contextos semánticamente independientes; T5 es la transferencia contextual distinta. El banco no afirma extrapolación física: el dominio R corresponde al modelo matemático solicitado, no a validez física universal.

**Defecto de prueba Chromium #280 (actualización de evidencia):** el candidato `42c357e0410d89b44a1ceaf5c67a169358e5b567` ya incluía la preparación de M5/M6 y la comprobación `m7_ready`; sin embargo, [Chromium 49209672497](https://github.com/c2melendez/Academia_Play/actions/runs/49209672497/job/151386176390) falló al leer `store.active(learner)` inmediatamente después de pulsar inicio, con `NoneType` en C1. Por tanto, la omisión de prerrequisitos por sí sola no explica ese fallo. El inicio de F44 hace un POST asíncrono; el candidato combinado conserva la preparación existente y espera explícitamente la respuesta satisfactoria de `/api/f44/start`, la etapa renderizada y la persistencia del mismo intento. Además espera el feedback de formato y la vuelta al control de inicio. Se trata de una hipótesis de sincronización del fixture, no de un resultado Chromium aprobado. No se altera la autorización de acceso ni el oráculo para resolver el fallo; el nuevo candidato requiere evidencia E1 exacta.

**Decisión:** conservar contenidos, IDs, oráculos y respuestas de F44. La corrección de prueba no eleva U03/U16; permanecen 2/4 en M7 hasta evaluación semántica completa, revisión docente y transferencia empírica.
