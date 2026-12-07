# MM110 P19 — ejecución acotada de revisión humana

**Autoridad:** expediente de navegación, NO PASS. Baseline técnico completo observado: e2cc4fbf109ab7a153fa794694d26b323a6b8288; P18.6 656a4da5e7a74341805489b425b1d7af0d6b35a1 pendiente de navegador completo. Usar SHA exacto de la revisión, no mezclar recibos.

## Decisión de alcance (propietario autorizado)
Revisar `MM110_P11_SCOPE_RECONCILIATION.json`, incluidos los antecedentes de CURNO de 2008, junto con el sílabo propuesto. Elegir explícitamente una opción:
- Mantener los 10 módulos/67 familias como propuesta propia de Academia Play de dominio real, documentando exclusiones. No atribuir cobertura oficial.
- Solicitar diseño de ampliaciones delimitadas: introducción de C; resolución de cuadráticas en C; sistemas lineales de 2 y 3 variables; sistemas lineal-cuadrático; regiones de desigualdades en dos variables. Elegir cada extensión y aprobar revisión exacta antes de cambiar contratos.
- Aportar sílabo institucional vigente autenticado, con período, sede, procedencia y derechos, y cotejar diferencias antes de adopción.

No hay autorización implícita. F16/F46 y F28/F34 son fronteras de revisión, no acreditan las extensiones. La tesis de 2008 es una propuesta histórica y su captura remota no pudo verificarse; la identidad institucional no autentica el temario.

## Preparación del entorno de revisión
Desde un checkout exacto de la rama, usar una base local de prueba sin datos de estudiantes. En `sistema-maestro`: `python scripts/mm110_course_http.py --db /tmp/mm110-review.sqlite --port 8768`. Abrir http://127.0.0.1:8768. No publicar ese servidor. Para referencias, `python scripts/mm110_closure_inventory.py --review-packet`. Adjuntar los recibos y registros auténticos de ese SHA con las opciones --receipt (dos veces), --contract-log y --browser-log. No se transfieren firmas, puntuaciones o aprobación desde ese informe.

## Trabajo del revisor
| Control | Recorrido | Evidencia de salida |
|---|---|---|
| G-SOURCE / G-CURRICULUM | Revisar las tres preguntas C5, referencias y límites de 67 familias | Decisión expresa, fuentes y alcance, no denominador oficial inferido |
| G-LAB | Recorrer los 147 escenarios referenciados en el expediente, contrastar objetivo, alternativa sin gráfica, práctica y transferencia | Decisión y motivo por familia, incidencia reproducible si falla |
| G-A11Y-MANUAL | Teclado completo y lector de pantalla real en curso, diagnóstico, puente, ruta, constructores y simulacros; zoom 200/400%, ancho 320 px, errores y recuperación | Herramientas/versiones, SHA, rutas, observaciones, incidencias WCAG 2.2 AA, revisor identificable |
| G-ACADEMIC | Revisión docente de objetivos, originalidad, fuentes, alternativas matemáticas, retroalimentación causal y suficiencia de transferencia; examinar todas las familias, no confundir muestreo con revisión exhaustiva | Firma autorizada por alcance y SHA, incidencias, justificación |
| G-EMPIRICAL | Aprobar protocolo antes de reclutamiento: consentimiento, protección de datos, evaluación previa y posterior con ítems no practicados, retención diferida, transferencia, abandono y usabilidad. Definir muestra y criterios antes de medir; no inferir eficacia de pruebas sintéticas | Protocolo aprobado y resultados reales, limitaciones y evaluación independiente |

Las revisiones siguen abiertas hasta recibir evidencia por canal confiable. No generar participantes ficticios, aprobar por proxy ni reutilizar firmas de diseño. Registrar decisiones en los gates vigentes con sus campos exigidos. No desplegar ni integrar Supabase en esta fase.
