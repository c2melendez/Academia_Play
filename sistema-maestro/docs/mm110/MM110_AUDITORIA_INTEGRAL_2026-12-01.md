# MM-110 — auditoría integral, corte inicial 2026-12-01

Naturaleza: evidencia de inspección y ejecución observada, no nuevo ledger de aceptación. Autoridad: CONSTITUCION, RUNBOOK, GATES, continuity, manifiesto y expedientes aprobados. No modifica ni reinterpreta el hash de la reconstrucción adoptada parcialmente para F01.

## Reconciliación de fuentes
Se reabrió https://ie.unah.edu.hn/estudiantes/plan-de-estudios/ (primer período, MM110: Matemática I, 5 UV, sin requisito). https://matematica.unah.edu.hn/escuela/departamentos/matematica-pura/ (listado de asignaturas; actualización indicada 2025-09-04) confirma MM110 y distingue MM111. Ninguna página acredita temario vigente completo.
Se reabrió el documento atribuido a UNAH-VS I PAC 2024 en https://www.studocu.com/latam/document/universidad-nacional-autonoma-de-honduras/matematica-1/silabo-de-matematica-i-mm-110-i-pac-2024-1-07b017bc8b25215-f0d3183637530201-a/84177969, vista previa textual, competencias específicas 16–32 y descripción general. Es una copia subida por terceros, no publicación institucional autenticada ni sílabo 2026. El programa histórico S2 (https://tzibalnaah.unah.edu.hn/bitstream/handle/123456789/4467/T-MSc00144.pdf?isAllowed=y&sequence=2) no abrió por timeout; no se atribuyen observaciones nuevas a su contenido.
La bibliografía de la copia 2024 menciona Sullivan 9.ª y Swokowski/Cole 13.ª; el proyecto utiliza también ediciones alternativas aportadas. No equivale a autorización de reutilización ni a reconciliación página a página. C5 (sistemas, complejos y vigencia) sigue UNRESOLVED. No incorporar competencias sin revisión exacta. No afirmar sílabo oficial.

### Correspondencia propuesta de los 17 numerales específicos históricos (paráfrasis)
| Numeral | Contenido | Familias relacionadas | Brecha de revisión |
|---|---|---|---|
| 16 | Operaciones polinómicas | F01, F03–F04, F07 | Operaciones, diversidad y transferencia |
| 17 | Identidades notables | F05 | Cubos, conjugados, reparación |
| 18 | Factorización por métodos diversos | F06, F07, F46 | Agrupación, tanteo, ceros racionales; no solo producto correcto |
| 19 | División larga y sintética | F07 | Procedimiento independiente y transferencia inédita |
| 20 | Operaciones racionales | F08–F11 | Exclusiones originales y equivalencia |
| 21 | Familias de ecuaciones | F14–F20 | Completitud y candidatos extraños |
| 22 | Desigualdades | F22–F27 | Signos y solución exacta |
| 23 | Aplicaciones lineales/cuadráticas | F21, F35, F51 | Modelación y unidades |
| 24 | Reconocimiento de exp/log y ecuaciones | F60–F66 | Base válida y formas equivalentes |
| 25 | Puntos y distancias | F29–F30 | Coordenadas y radicales |
| 26 | Reconocimiento de función y biblioteca | F36, F39–F42 | Alcance de gráficas no afines |
| 27 | Gráficas de funciones de referencia | F41–F43 | Construcción por estudiante, no solo lectura |
| 28 | Función racional y gráfica | F48–F50 | Ramas, polos y huecos |
| 29 | Identificación exp/log | F61–F63 | Diferenciar inversa y recíproca |
| 30 | Gráficas exp/log | F61, F63 | Dominio, corte, asíntota y trazado |
| 31 | Composición | F52–F54 | Preimagen y restricciones |
| 32 | Inversas | F55–F58 | Rama, doble identidad y dominio |

17/17 numerales históricos tienen relaciones candidatas en el manifiesto; no significa cumplimiento de cada desempeño ni denominador adoptado. M0 es apoyo fundacional; otros objetivos de apoyo/transferencia no se cuentan como numerales institucionales. Las 15 competencias generales de la copia 2024 no se certifican mediante ejercicios matemáticos. Vigencia, validación docente y profundidad pendientes.

## Inventario y evidencia
Manifiesto blob c7d3fa9d649bf375f1d92e78f038220cd7dbf6ef: 67 objetivos/rutas, 1120 variantes únicas por ID (730 práctica, 182 transferencia, 208 examen), 10/10 módulos propuestos iniciados. CI fd9640f contratos 625 OK, F01 PG 5 OK, navegador 64/65 por F63 SVG. M9 122 claves verificadas por worker; ocho rutas y simulacro. Corrección c9d8d52: atributo hidden de SVG; Chromium 46661098361 job 142690537879, checkout 341b7f3, 65 OK, ocho organizadores M9 con cero infracciones axe y color-contrast incompleto; examen 21 passes, sin incompletos ni infracciones. Contratos correctivos no confirmados al redactar este corte.
Inspección literal de 579 ítems M5–M9: sin duplicados de operación+estímulo sin espacios, 153 subhabilidades etiquetadas con dos variantes. M1/M2 262 ítems inspeccionados incluyendo recuperación, sin duplicados del campo de argumentos/expresión+operación+LCD; M3 130 sin duplicados por operación+expresión; M4 115 sin duplicados de campos de estímulo completos (no confundir instrucciones de formato iguales con estímulos iguales). F01 34 ítems reconciliados por CI y manifiesto; auditoría literal completa del código pendiente. Estos son filtros literales, no equivalencia matemática ni diversidad cognitiva. Nueva regresión global runtime test_mm110_crosscourse_audit.py 38859eb, pendiente de ejecución.
Diferencias entre rutas y cobertura: ruta primaria/mastery, subhabilidades observadas y acceso son dimensiones separadas. API y hub reportan M2–M9 cobertura del banco, familias observadas, pendientes agotadas; M2 38 subhabilidades registradas visibles desde estado bloqueado/incompleto. M0/M1 sin contrato uniforme de subhabilidades; no inventar denominador. No cambiar política de grants ni estimación aprobada. Pruebas HTTP y navegador agregadas; CI de esos commits pendiente.
G-LAB: manifiesto labs vacío y organizadores integrados; no declarar N/A ni PASS sin decisión específica de pertinencia y evidencia. Las 67 rutas tienen diagnostic_oracle_id vacío; recuperación implementada de forma heterogénea, revisar si diagnóstico previo explícito cumple el diseño, no deducir ausencia de toda recuperación. F01–M9 manual WCAG, fuente/alcance, revisión docente, empírica y seguridad/deploy productivos no cerrados. M1 11 complementos formativos aún requieren trazabilidad de transferencia y evaluación autónoma. 
Macro: denominador curricular aprobado, aceptadas, revocadas, pendientes y ritmo neto UNKNOWN. Inventario sin incremento; 67 familias examinadas estructuralmente, no 67 certificadas. No promover DONE_LOCAL/DONE_TECHNICAL sin evidencia aplicable.
