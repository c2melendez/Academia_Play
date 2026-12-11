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
