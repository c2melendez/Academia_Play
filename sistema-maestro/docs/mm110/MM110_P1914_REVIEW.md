# MM110 P19.14 — revisión técnica para evaluación humana

Autoridad: propuesta de revisión; no cambia diseño aprobado, denominador oficial, gates ni certificación académica. Diseño 27be6f3f5733234ddd2e611da61c4a9d76927a9e901f1779b082a725fc9ae8ce. Base E1 d559bc12045b185b8c7b791a75af8e6e6f7472d2: 1025 contratos, 270 navegador, 5 PG; observaciones exitosas. Los sucesores P19.14 requieren CI propio.

| Competencia | Evidencia implementada | Revisión restante |
|---|---|---|
| C1 | Repaso producto/cociente, A suma y conjugado, B sucesor resta y dominio, C1 producto con signos y componentes nulas, C2 cociente, T factor | Evaluar claridad de justificación y retirar pistas en autónomos; verificar nuevo caso de divisor nulo |
| C2 | Repaso discriminante y gráfica, A/B raíces complejas, C1 radicales, C2 multiplicidades reales, T reconstrucción | A persistente no solicita D como campo independiente; comprobar si el repaso basta o requerir sucesor |
| C3 | Repaso factor/multiplicidad, A/B par conjugado y omisión, C1 cociente, C2 multiconjunto, T reconstrucción | Verificar completitud de procedimiento y no solo producto final |
| S1 | Repaso eliminación/rangos, A/B matriz y dependencia, C1 sucesores fraccionarios, C2 dependencia/incompatibilidad, T contexto | A acepta equivalencia de espacio de filas sin demostrar eliminación específica; revisar guía y criterio |
| S2 | Repaso sustitución/reducción, A/B matriz/dependencia, C1 pivote nulo, C2 clasificación, T contexto | A presenta sistema ya triangular; falta exigir eliminación sucesiva en esa etapa, revisar B pivote cero |
| S3 | Repaso diferencia y tangencia, C1 racional/radical, C2 sucesores tangencia/ausencia/vertical, T dominio físico | A persistente solicita pares pero no coeficientes de diferencia; revisar puente y evaluación de construcción |
| S4 | Repaso punto testigo, A/B regiones, C1 pertenencia, C2 sucesor acotada/no acotada y variante vacía, T recursos | La variante C2 vacía por sí sola no cubre ambas clases no vacías; revisar muestreo y razonamiento de dirección |

No inferir que el estudiante aprende por completar pruebas automatizadas. Revisión humana: claridad de enunciados, nivel MM110, equivalencia de respuestas, accesibilidad manual teclado/lector, tiempo y transferencia sin ayudas; registrar observación por ID, evidencia y decisión. Examen independiente de siete reactivos no es medición empírica ni dominio certificado. Mantener SQLite y no desplegar hasta autorización. Los 14 fundamentos no dan crédito. Inventario candidato 72 registrados/56 activos/16 históricos. Mantener reservas anteriores.

## P19.15 candidate follow-up

P19.14 E1 confirmed: 1301/1301 at a6fcceb. Five guided successors now require intermediate evidence (C2 D, C3 conjugate/norm term, S1 specific row operation, S2 ordered elimination, S3 difference coefficients). Exact CI pending; historic A-1 attempts preserved. S1/S2 optional matrix load copies only public source rows or the learner's own previous field. No auto-grade. C3 C1 already checks exact factor and quotient and all roots; explicit remainder witness and remaining A/B contrasts remain review points. Human evaluation remains mandatory.

## P19.16 candidate follow-up

P19.15 E1 confirmed at 0fb0f22: 1302/1302, including actual matrix building in Chromium. P19.16 adds C3 exact remainder (two new polynomials), C2 R/C contrast, S1/S2 compatible vs incompatible, S2 pivot exchange, S3 tangent vs empty, S4 union vs intersection. Exact-stimulus collision test is limited to matching operation and serialized mathematical data; it cannot establish semantic independence. Pending exact CI and human review. S4 C2 sampling remains a review point. No production or authority changes.

P19.16 sampling follow-up: S4 C2 now requires all three region classes in either issued variant; 86 registered / 56 active / 30 historical, prior attempts preserved. Exact successor CI pending.
