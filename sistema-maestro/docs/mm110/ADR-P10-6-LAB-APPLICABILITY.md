# ADR P10.6 — pertinencia de laboratorios integrados MM-110

Estado: decisión técnica candidata; **G-LAB no cerrado**, no aprobación docente ni empírica.

Se inventarían las 67 familias del diseño aprobado y los 147 escenarios existentes. Se elige REUSE de la construcción guiada integrada: predicción, tabla editable, justificación, contraste y retiro; las vistas SVG ilustran los valores, no juzgan. El motor exacto formativo no es el oráculo curricular de dominio. La alternativa sin gráfica conserva los campos y comprobaciones. No se propone motor externo o laboratorio científico independiente sin necesidad disciplinar demostrada. Las competencias gráficas conservan los constructores específicos ya existentes; no se sustituyen por la tabla ni se degrada la transferencia autónoma.

Alternativas: (1) práctica simbólica sin simulación, válida para comprobar transferencia pero no reemplaza exploración previa; (2) extender organizadores existentes cuando un requisito de diseño no se cumple; (3) crear motor externo, descartado por ahora por duplicación, costo y falta de necesidad específica. Si una prueba de escenario demuestra una brecha se revisa REUSE a EXTEND; CREATE requiere ADR específico. 

El registro es de aplicabilidad y trazabilidad, no un manifiesto de laboratorios AVAILABLE ni un gate. Los 67 registros deben tener objetivo, escenario, diseño, alternativa, oráculo curricular y evaluador formativo diferenciados. No se declara NOT_APPLICABLE automáticamente. La revisión de casos límite, accesibilidad manual, pertinencia docente y evidencia E1 exacta sigue abierta. No se incorporan nuevos recursos ni se modifica el currículo aprobado.

### P11.3 — correcciones de representaciones F51/F55

Se conserva REUSE del motor integrado y se extienden dos vistas concretas, sin sustituir los oráculos. F51: los límites físicos x=0 y x=12 se muestran como puntos abiertos y no como rectángulos factibles. F55: la altura y=4 proviene del enunciado; no cambia con una propuesta incorrecta de f(-1). Cantidad y conjunto de preimágenes se muestran separados. Se añade un recorrido Chromium que verifica estímulo, marcas, mutantes de dominio/imagen/conjunto, alternativa textual y ancho 320px. La evidencia del candidato depende del CI exacto; no es firma docente ni G-LAB PASS.

### P11.3 — rectas y generatrices F33/F34/F41

La recta propuesta por dos cortes se prolonga hasta la frontera de la ventana; en F33/F34 ambas escalas tienen 9,1 unidades SVG por unidad matemática para que la comparación angular sea fiel. F41 distingue puntos de muestra, rango propuesto (incluyendo continuidad al infinito) y forma validada, sin entregar la curva durante construcción. La alternativa textual y el evaluador exacto se conservan. Prueba Chromium dirigida con mutantes de pertenencia, normales y rango truncado; CI pendiente. No es evidencia de G-LAB PASS ni de aprendizaje empírico.

### P11.3 — sintaxis de intervalos y reflexión F62

Se extiende la representación existente, no el oráculo: el lector gráfico de intervalos rechaza uniones mal formadas completas, denominadores nulos, extremos decimales no admitidos y límites invertidos mediante comparación racional exacta previa a la proyección aproximada. F62 incorpora pares potencia/exponente reflejados con escalas iguales; las curvas de referencia de bases 2 y 1/2 aparecen tras validar la construcción. La tabla accesible permanece como alternativa, el retiro elimina las gráficas. La prueba Chromium verifica mutantes, reflexión y transferencia. Pendiente CI exacto y revisión humana, sin promoción G-LAB.

### P11.3 — organizadores nativos F34/F67

En M5 se corrige el recorte de rectas por la ventana, evitando que las intersecciones duplicadas en esquinas reduzcan una diagonal a un punto. El mismo trazador se reutiliza en F29/F32/F33/F34. En M9 F67, el dominio de capitalización periódica explicita las fechas t=j/n con j entero en el horizonte, frente al intervalo continuo; se conserva la evaluación exacta y la distinción de puntos/curvas. Se amplían las pruebas existentes para las diagonales coincidentes/perpendiculares y las 25/49 fechas de capitalización. Las hipótesis de fallo F48/F57 no se confirman: los controles de F48 impiden coincidencia y F57 varía el punto de consulta, no el dominio de la rama. No se modifican estos casos. Candidato pendiente de CI, no promoción G-LAB.

### P11.3 — F20/F27 nativos y reparación de la prueba F67

F20 distingue el centro de referencia de los candidatos: una única marca para distancia cero, ninguna para distancia negativa y dos marcas etiquetadas para distancia positiva. F27 señala explícitamente rayos no acotados y distingue vacío, punto, intervalo y exterior; se verifican los 16 pares de comparación y umbral con los controles vigentes. Se repara el selector ambiguo de la prueba F67 mediante el encabezado de fila exacto, conservando los controles de 25/49 fechas y curva continua. CI exacto del candidato pendiente; sin promoción G-LAB.

### P11.3 — F20 accesibilidad y consistencia del inventario STEM

El candidato 135abf0 conservó la semántica de F20, F27 y F67 pero Chromium registró contraste SVG indeterminado en F20. Se reemplazan solo las etiquetas SVG por etiquetas HTML sobre fondo blanco explícito, alineadas con las coordenadas de los puntos. Se conservan las marcas, los casos de cero/una/dos soluciones y la condición estricta de axe, con comprobaciones geométricas y de color en 320/390 px. Además se incorpora el validador compartido de `main` contra alias de una misma ubicación inmutable, con su prueba negativa. El inventario vigente no tiene ubicaciones duplicadas. Ninguna de estas intervenciones concede G-LAB PASS.

### P11.3 — bloqueo explícito de solicitudes y vigencia de retroalimentación

El CI de 6869dfc confirmó F20 (24 comprobaciones axe, sin incompletas ni violaciones), pero el caso repetido de F24 no pasó de construcción a justificación. El cliente ignoraba acciones durante una solicitud sin indicar indisponibilidad y mantenía la retroalimentación de la entrada anterior. Se bloquean temporalmente botones, selector y edición durante la petición, con aria-busy; al editar se invalida la marca de esa celda. Se exige respuesta HTTP nueva para cada caso y se agrega una prueba con solicitudes interceptadas para comprobar estados y transición. Causa de carrera plausible, no demostrada en la ejecución histórica. CI pendiente, sin modificar oráculos o gates.

### P11.3 — foco después de desbloqueo y observación por familia

El CI de 1f30295 confirmó el bloqueo de tres solicitudes interceptadas, F24/F62, F20 y F27. La única regresión fue recuperar el foco de una opción radio mientras aún estaba deshabilitada; ahora se restaura al final de la solicitud, tras habilitar los campos, solo si el nodo sigue conectado. Se añade una suite de navegador con 67 identidades estables, una por familia central, reutilizando fixtures independientes existentes y comprobando predicción, construcción, alternativa textual, justificación, contraste y retiro mediante HTTP real. Comparte el servidor y navegador para acotar costo; cada caso usa contexto nuevo. No sustituye las 147 observaciones contractuales ni valida la semántica de cada figura, aceptación docente o empírica. Candidato pendiente de ejecución CI.

### P11.3 — evidencia individual de escenarios complementarios

El push exacto d522977 obtuvo 783/783 contratos, 158/158 navegador y 5/5 PG. Los dos ZIP de recibos fueron cotejados localmente con SHA256 de proveedor y logs de subida; 941 identidades únicas, 129 módulos de prueba, 67 IDs centrales individuales OK y 67 marcadores de log. Se amplía el recorrido existente a los 80 complementarios (147 IDs, preservando los 67 centrales); se incorpora una proyección diagnóstica de los recibos en el observador UNI, con inventario fijado al mismo SHA, estados por escenario, comprobación de duplicados/ausencias/adversos y sin autoridad de gate. La ampliación debe ejecutarse en CI; no se transfiere PASS previo al nuevo SHA ni se concede aceptación docente.

### P11.3 — cobertura funcional íntegra y reconciliación de ramas

El checkout 601fc15 tiene 147/147 recorridos individuales satisfactorios (67 centrales y 80 complementarios), 784 contratos, 238 pruebas de navegador y 5 PostgreSQL. Los recibos originales coinciden con los hashes publicados y los logs de subida; 1022 IDs distintos, 129 módulos de prueba, sin errores de desconexión. Esto acredita ejecución funcional del alcance guiado, no revisión semántica exhaustiva de gráficos, WCAG manual o aceptación docente. Se conserva la autoridad candidata G-LAB. La integración de main 34b86803 se hace únicamente en la rama curricular con ambos padres y resolución explícita del workflow contractual: conservar runner/recibos nativos e incorporar sentinel y resúmenes compartidos. No integrar el PR en main ni publicar producción. El nuevo SHA exige CI propio.

### P11.4 — representación de dominio y extremos F38/F40

La proyección auténtica del observador UNI en 7bc6bc6 (artefacto 15710942728, checkout addcf21) confirma 10 módulos, 67 familias, 147 escenarios, autoridad diagnóstica. Se corrigen dos detalles semánticos del organizador nativo M6: F38 explicita la continuación al infinito con flecha y un solo extremo abierto cuando coinciden restricciones; F40 separa supremo/ínfimo de máximo/mínimo, no dibuja imagen de consulta fuera del dominio y conserva alternativa tabular. Prueba local de las ramas JS exactas: 49 combinaciones de umbral/exclusión, 40 combinaciones de pendiente/consulta/cierre (comprobación contra muestras de valores de las funciones afines); prueba Chromium dirigida incluida en suite existente, pendiente CI. Sin cambio en oráculos, banco, gates o despliegue.

### P11.4 — retroalimentación específica de retiro F01–F13

En los 13 escenarios centrales F01–F13 faltaba feedback del caso de retiro; la vista DONE recurría a la explicación del ejemplo previo, con otros datos. Se agrega explicación causal original y específica de cada caso, preservando los estímulos (salvo aclaración terminológica F10), expresiones exactas, fixtures, filas, anclas de diseño y evaluadores. En F10 y F10-resta se explicita «mínimo común denominador» para no confundirlo con máximo común divisor. Las 147 experiencias tienen ahora texto específico en su registro. Se refuerza el contrato de las 147 rutas y la prueba real de navegador existente para comprobar entrega del texto solo después del retiro; se añade prueba de rechazo y persistencia de los 13 casos reparados. No se concede dominio ni cierre G-LAB; CI pendiente. El expediente 15712955898 del observador (checkout 7bc6bc6) fue comprobado con SHA-256 local y contiene 10 módulos, 67 familias y 147 escenarios OK, autoridad diagnóstica.
