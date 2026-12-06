# MM-110 — M5 Plano cartesiano: propuesta de diseño r1

Estado DESIGN_PROPOSED / E3. Requiere APROBAR_DISEÑO de esta revisión antes de implementar F29–F35. No es sílabo oficial, ni firma docente. El mapa preliminar identifica M0 como prerrequisito curricular de M5; F12 (raíces), F14 (equivalencia), F22 (intervalos) son puentes recuperables según diagnóstico, no nuevos requisitos institucionales. Mantener política de acceso local y revisión de dependencias antes de modificarla. SQLite; publicación y Supabase diferidas.

## Alcance y procedencia

MM110_RECONSTRUCCION_CURRICULAR.json C4, S2/S3 y MM110_SILABO_PROPUESTO.md M5: coordenadas, distancia y rectas. C4 es inferencia académica sobre fuentes históricas y desglose docente, no vigencia institucional comprobada. M6 reserva dominio, rango y análisis general de funciones. Cónicas, regresión estadística, sistemas generales, complejos y geometría avanzada no se incorporan a M5 por el solo índice del libro.

Fuentes disponibles localmente, extracción textual inspeccionada el 2026-12-01; notación matemática de PDF puede estar degradada y no se reproduce ningún problema editorial:
- Swokowski/Cole 13.ª, SHA-256 fd7e66c407e92cf18ea05dbce53c8e51a0bf8b57520ca7353dd0842f8a2d4b1a. §3.1 impresas 126–129 (físicas 145–148): ejes, cuadrantes, Pitágoras, distancia, punto medio. §3.2 impresas 134–139 (físicas 153–158): pertenencia, representación, intersecciones y simetría. §3.3 impresas 148–159 (físicas 167–178): pendientes, rectas verticales/horizontales, ecuaciones, paralelismo/perpendicularidad, mediatriz y modelos.
- Larson 8.ª, SHA-256 b34730be79b84a9becd76888d87ba1561de1a0534430a01f133cb17093809b0a. §1.1 impresas 2,4–6 (físicas 12,14–16); §1.2 impresas 13–17 (físicas 23–27); §1.3 impresas 24–30 (físicas 34–40). Coordenadas, distancia, punto medio, gráfica, pendiente, formas lineales y tasas. Licencia STRUCTURE_ONLY; referencias no equivalen a autorización de redistribución.

DETERMINADO: par ordenado, ejes/cuadrantes, distancia euclidiana, punto medio, pendiente como razón, recta como conjunto de puntos, paralelismo/perpendicularidad. DEDUCIBLE: agrupación de siete familias y secuencia de apoyo, oráculos racionales y organizadores. AMBIGUO: profundidad exigida en simetrías, regresión, mediatrices, sistemas y evaluación institucional. Primer corte acotado a los contratos siguientes.

## Competencias, fundamentos y tres alternativas por familia

| Familia y desempeño observable | Fundamento y puente | A: organizador manipulable | B: contraste de ejemplos y reparación | C: ruta sin simulación |
|---|---|---|---|---|
| F29 Coordenadas y pertenencia: localizar y leer pares, distinguir ejes y cuadrantes, comprobar pertenencia y reflexión puntual | Recta numérica, signo, par ordenado, dos desplazamientos | Cuadrícula accesible con dos controles independientes y tabla de coordenadas | Detectar intercambio x/y, confusión de signo y punto sobre eje | Clasificar pares, aplicar reflexión y sustituir en una relación dada |
| F30 Distancia: deducir y calcular la longitud exacta entre dos puntos | Desplazamientos, Pitágoras, raíz principal | Triángulo de desplazamientos con catetos y distancia | Comparar distancia euclidiana con recorrido horizontal más vertical | Calcular diferencias, suma de cuadrados y raíz exacta |
| F31 Punto medio: hallar centro de segmento y reconstruir extremo desconocido | Promedio, fracciones, simetría central | Segmento y centro con coordenadas vinculadas | Distinguir promediar de dividir una sola coordenada | Resolver promedio por componente y verificar equidistancia colineal |
| F32 Pendiente: calcular razón, interpretar signo, horizontal, vertical e inversión del orden de puntos | Razón, cambio firmado, división no nula | Dos puntos móviles, tabla delta x/delta y y razón | Diferenciar razón, ángulo y altura; reparar inversión parcial del orden | Calcular razón y clasificar desde dos puntos |
| F33 Ecuaciones de recta: construir y reconocer formas equivalentes, interceptos y casos vertical/horizontal | Pendiente, ecuación equivalente, par solución | Tabla y gráfica coordinadas con controles de pendiente/intercepto | Contrastar ecuación y puntos de una recta; detectar recta vertical tratada como función | Obtener Ax+By=C y comprobar pertenencia y cortes |
| F34 Relaciones entre rectas: distinguir coincidentes, paralelas distintas, perpendiculares y otras secantes; construir una recta pedida | Vectores normales, proporcionalidad, producto escalar | Par de rectas con tabla de normales y relación | Refutar pendiente igual como prueba de paralelismo distinto, incluir ejes | Determinantes, producto escalar, proporcionalidad y punto dado |
| F35 Modelación lineal: identificar tasa y valor inicial, interpretar unidades y dominio, predecir sin extrapolar indebidamente | Proporción, ecuación lineal, intervalos, F32–F33 | Tabla de cantidades con escala/unidades y límite contextual | Contrastar modelos con pendiente/intercepto intercambiados | Construir modelo a partir de dos observaciones y comprobar dominio y predicción |

Seleccionar A más B en etapas asistidas y C como alternativa completa para teclado/lector de pantalla y pruebas autónomas. Comparación: A facilita vincular representaciones pero agrega costo cognitivo y de accesibilidad; B explicita errores con bajo costo y requiere ejemplos bien contrastados; C es verificable y de bajo ancho de banda, puede ocultar relaciones geométricas. Elegir A solo si contribuye a la decisión cognitiva, no por animación. En cada familia diagnosticar, predecir, explorar, formalizar, practicar con ayudas decrecientes, transferir a estímulo inédito y recuperar. Cada distractor formula hipótesis, no diagnóstico personal.

## Evidencia didáctica y falsación

- Stump (2001), High School Precalculus Students' Understanding of Slope as Measure, DOI https://doi.org/10.1111/j.1949-8594.2001.tb18009.x. Abstract abierto en Wiley el 2026-12-01: entrevistas a 22 estudiantes de precálculo de secundaria; dificultades para diferenciar pendiente física/ángulo y para interpretar tasa. Estudio descriptivo, no comparación causal. Confianza moderada para formular errores, baja para extrapolar eficacia a MM-110. F32/F35: contraste de razón y ángulo, cambios firmados y unidades.
- Rittle-Johnson y Star (2007), revisión WWC de 2019, https://ies.ed.gov/ncee/wwc/study/79861, abierta el 2026-12-01. ECA, 69 estudiantes analizados de séptimo grado de escuela privada selectiva; comparación de métodos frente a ejemplos similares. Efectos favorables en flexibilidad y conocimiento procedimental según WWC, pero conceptual indeterminado y atajo no significativo. Evidencia indirecta, no aval de organizador ni transferencia universitaria. F29–F35: B como complemento, no sustituto de justificación ni transferencia.
- Comparar A+B frente a B+C con contenido, tiempo y práctica equiparables, orden balanceado, consentimiento si se recogen datos. Indicadores por familia: resolución nueva sin ayuda, razón explicada, representación alternativa y retención diferida. Hipótesis: mejora de comprensión y transferencia sin aumento de errores; refutar si no mejora, aparecen errores de lectura/escala o empeora acceso. No inventar efecto ni datos locales. Revisión docente y empírica independientes.

## Contratos de oráculos propuestos (no implementados)

Reusar proceso aislado y aritmética Fraction existentes; no eval ni igualdad por muestreo. Gramática acotada, números racionales exactos, límites de tamaño y cómputo. Respuestas estructuradas; no inferir corrección a partir de opciones ni de coordenadas aproximadas del SVG.
- F29: par racional y cuadrante/eje/origen exactos; reflexiones respecto a eje/origen; pertenencia a relaciones afines de dos variables mediante sustitución. No generalizar a curvas arbitrarias.
- F30: diferencias firmadas, d² racional no negativo; distancia no negativa en forma racional o radical exacta, reutilizar verificador de radicales si soporta contrato; aceptar igualdad exacta demostrada al cuadrar, no decimales aproximados. Puntos coincidentes d=0.
- F31: centro componente a componente, extremo faltante por reflexión central; comprobar identidad de promedio y no solo igualdad de distancias.
- F32: dos puntos distintos; delta firmado y razón exacta; dx=0, dy≠0 vertical SIN_PENDIENTE, dy=0 horizontal; puntos coincidentes no determinan recta. Escalas gráficas distintas no cambian coordenadas matemáticas.
- F33: tripleta racional (A,B,C), (A,B)≠(0,0); normalizar proporcionalidad mediante productos cruzados, no exigir una forma textual única. Puntos y ecuación original como fuente, no clave. Interceptos de recta coincidente con eje: conjunto de infinitos puntos del eje correspondiente, no un solo punto; recta paralela disjunta no tiene corte. Formas punto-pendiente y pendiente-intercepto convertidas a representación estructurada. No aceptar 0=0.
- F34: normales proporcionales y constantes proporcionales distinguen coincidencia de paralelismo distinto. Determinante no nulo prueba secancia; producto escalar cero prueba perpendicularidad, incluidos ejes. Recta construida requiere relación solicitada y punto. Intersección puntual solo cuando determinada, sin extender sistemas generales.
- F35: modelo afín con tasas racionales, dos observaciones con abscisas distintas, unidad de entrada/salida, dominio contextual racional e interpretación. Verificar ambos coeficientes y unidades, pertenencia al dominio y valor solicitado. No regresión ni extrapolación no autorizada; distinguir modelo aproximado de ley exacta. No evaluar texto libre.

## Ejemplos sintéticos de aceptación (no banco)

- F29: (-3,0) pertenece al eje x, no al III; reflexión de (-2,5) en eje y es (2,5).
- F30: A=(-1,2), B=(2,6), d²=25, d=5; A=B implica d=0; (0,0),(1,1) distancia sqrt(2).
- F31: A=(-3,2), B=(2,-1), M=(-1/2,1/2); con A y M reconstruir B.
- F32: A=(3,1), B=(-1,7): pendiente -3/2; (4,-1),(4,5) vertical; duplicado indeterminado.
- F33: recta por (1,2),(3,6) equivalente a 2x-y=0; x=4 no corta eje y; y=0 coincide con eje x.
- F34: x=2 y y=-3 perpendiculares; 2x-y=4 y 4x-2y=8 coincidentes; 2x-y=4 y 4x-2y=7 paralelas distintas.
- F35: un medidor pasa de 8 L a los 2 min a 20 L a los 6 min; tasa 3 L/min, modelo 3t+2, dominio observado [2,6], predicción en t=5 de 17 L; t=9 no pertenece al dominio.

## Implementación y aceptación

Primero F29 como corte vertical real: diagnóstico, organizador con botones/entradas semánticas y texto alternativo, feedback causal, persistencia y oráculo independiente, pruebas positivas/negativas/INCONCLUSIVE, rutas A/B/C1/C2/T y E reservado. Luego F30–F35, al menos dos variantes autónomas inéditas por subhabilidad y banco E separado, evaluación acumulativa de siete familias con exposición compartida y recuperación. Reusar componentes de M3/M4 solo tras regresiones. No revelar resultados de examen antes de finalizar; no convertir examen en dominio. Prueba de teclado, móvil, lector de pantalla y revisión humana; WCAG 2.2 AA manual pendiente, seguridad y privacidad vigentes. Sin publicación ni nueva BD. Gates G-SOURCE, G-CURRICULUM y G-DESIGN conforme a revisión y límites; G-ORACLE/G-PEDAGOGY/G-PROGRESS/G-REGRESSION según evidencia real, G-DEPLOY diferido, docente y empírico separados. M5 no se declara implementado ni aceptado al aprobar diseño.

Macro: M0–M9 son diez módulos de reconstrucción; F29–F35 son siete candidatos nuevos, no denominador definitivo de curso. No cambiar portafolio, certificaciones ni estados aprobados. M6–M9 pendientes de diseños exactos y aprobación. Próxima acción tras aprobación explícita y verificación M4: F29.
