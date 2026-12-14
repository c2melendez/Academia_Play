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

## F44-T6 · ampliación de la transferencia y recuperación U03 (2026-12-14)

**Base técnica verificada:** candidato #291 `1cba2ef72addc08dcca66ab832cc4295b2482716`, checkout `cd27da9d03426f6d82680c3934bf46227dc3d8ad`. Contratos 1178/1178 (artefacto 16788310147), Chromium 308/308 (16785497362), PostgreSQL 5/5, contenedor y build Pages correctos; deploy omitido por PR. Recibos contrastados por SHA, CRC, identificadores planificados y resultados. Los tests de recuperación F44 y sesión/transferencia F21 pasan. Esto no declara aceptación académica.

**Brecha material:** en la base, las tres T activas de F44 eran construcciones de parábolas en R. C2 y E2 contienen rango acotado, pero la T1 anterior quedó retirada y no constituye una oportunidad de transferencia. El diseño de F44 incluye optimización acotada y evaluación de fronteras. Se conserva T1/T2 como historial y T5/T3/T4 como alternativas activas, sin modificar sus enunciados ni respuestas.

- Nuevo `m7-f44-t-6` (T, `quad_interval`): señal idealizada R(t)=−2t²+12t+7 durante 1≤t<6. El estudiante determina vértice y rango sin laboratorio, gráfica resuelta ni clave adelantada. La descomposición independiente R(t)=25−2(t−3)² demuestra máximo 25 en t=3. El nivel 7 solo ocurre en 0 y 6, ambos fuera del dominio; el rango es (7,25]. Se distinguen frontera abierta, máximo alcanzado y rango global. Reusar oráculo exacto, UI y aislamiento de examen existentes.
- Orden explícito de nuevas emisiones F44-T: T6 → T5 → T3 → T4. Se prioriza la brecha y preserva la recuperación gráfica histórica; no se cambia la política general de dominio por una T aceptada ni se afirma que cada estudiante resolverá las cuatro. Los intentos existentes conservan ID y resultado. No se reutilizan reactivos retirados.
- U03: F37 incorpora recuperación de F14 (`Aislar variable`) y F15 (`Extraer dos raíces`), porque las sondas de preimagen requieren despeje y solución completa. F44 enlaza F39 (`extremos`) para interpretar fronteras abiertas/cerradas. Son apoyos voluntarios existentes, no prerrequisitos de acceso ni nuevos diagnósticos punitivos. Mapa: 258 enlaces de apoyo (171 aristas únicas entre familias), 67 grupos de sondas; sin ciclos ni cambios en los grupos.
- Manifiesto y censos: 1392 variantes registradas, 1281 activas, 111 retiradas; 264 candidatas de transferencia autónoma, 232 reactivos de examen activos. Los valores nuevos son inventario esperado del candidato hasta CI. F44 tiene cuatro T activas, dos operaciones distintas; las tres construcciones no se cuentan como tres contextos semánticamente independientes.
- Regresiones preparadas: test matemático independiente y negativos (inclusión falsa de 7, exclusión falsa de 25, rango global, pérdida de valores); formato inválido conserva intento y ayudas retiradas en SQLite/Chromium móvil; navegación y recuperación de apoyos; pruebas gráficas anteriores se ejercen en sus rutas de recuperación tras rechazo conceptual de T6, no se suprimen. Sin cambio de motor, UI de evaluación, criterios de acceso, gates, exámenes ni revisión curricular aprobada.

**Estado:** E2 hasta validar los recibos del nuevo candidato. U03/U16 2/4 (REVIEW); falta revisión semántica integral y validación docente/empírica. No cerrar módulos ni promover infraestructura o publicación a partir de esta ampliación.
