# MM110 · Entrada matemática natural — corte de implementación 1

## Directriz de producto (aclaración explícita del usuario, 2026-12-09)

La entrada del estudiante debe ser natural, no literal: acercar la resolución al ejercicio matemático real y no condicionar el desempeño a la sintaxis interna del software. Una vista previa de texto ASCII no satisface esta directriz. La serialización de la notación corresponde a la plataforma. El criterio no autoriza a corregir razonamientos, adivinar agrupaciones ambiguas, simplificar automáticamente, ofrecer pistas en examen ni alterar el oráculo.

## Candidato y alcance

- M2 F09–F13: editor estructurado nativo para numerador, denominador y denominador común en el gateway integrado, incluida su evaluación individual y acumulativa. Casillas editables de fracción, potencia, agrupación, radical, valor absoluto según familia. Entrada física y herramientas de inserción; alternativa textual explícita, no experiencia primaria. No se requiere sintaxis de funciones ni delimitadores técnicos para crear estructuras.
- Las expresiones incompletas en el editor no deben enviarse ni consumir un intento; se comunica únicamente el defecto de estructura. No se anticipa la corrección matemática.
- El adaptador produce la sintaxis del contrato existente, sin calcular: fracción racional literal con signo trasladable, agrupación explícita de expresiones, cbrt para raíz cúbica, abs para valor absoluto. Mantiene cero en denominador y expresiones matemáticamente incorrectas para que el oráculo decida. No elimina exclusiones ni restricciones.
- La vista previa literal anterior queda como transición y alternativa, no como evidencia de cumplimiento de UNI §9.2. No se declara equivalencia completa a MathLive.

## Criterios de aceptación pendientes

1. Comprobar en navegador real creación, edición, eliminación, selección, foco, accesibilidad, móvil y escritorio, reinicio al cambiar reactivo, y todos los tipos de entrada exigidos por las actividades.
2. Verificar equivalencias y no equivalencias contra el oráculo independiente, incluyendo raíces reales negativas, valor absoluto, fracciones con signo, denominador cero, dominio y respuesta simplificada; ningún rechazo por paréntesis de serialización artificiales.
3. Probar que la estructura incompleta no consume ítem, que los exámenes no revelan respuestas ni invocan corrección anticipada, y que no se altera el crédito de dominio.
4. Extender a exclusiones estructuradas y conjuntos solución M4 (extremos, unión, enteros); después M9 (logaritmos con base, exponentes), los demás campos, enunciados y explicaciones, conservando notación y accesibilidad. Revisar MathLive/KaTeX o equivalente validado antes de declarar cumplimiento general.
5. No declarar cierre efectivo ni desplegar sin superar los controles del mandato vigente y CI exacta.

Este expediente documenta una decisión de interfaz candidata; no activa UNI v6.0, ni modifica las fuentes curriculares o sus denominadores, ni reemplaza reglas del oráculo.

## Ampliación M4

Constructor visual de conjuntos solución F22–F28 y dominio contextual F28 en práctica y simulacro: casillas separadas para extremos enteros y fraccionarios, infinitos, corchetes/paréntesis seleccionables, uniones, conjunto vacío, todos los reales y rangos de enteros. Representación natural inmediata y serialización al contrato existente sin ordenar, fusionar ni decidir inclusión. Las estructuras incompletas no se registran. Se actualizan las pruebas de navegador existentes para utilizar controles reales, no para introducir respuestas en campos internos. La alternativa textual sigue disponible. El detalle de las ampliaciones de procedimientos se recoge en las secciones siguientes.

## Ampliación de procedimientos: ramas y exclusiones

F24/F27: cada rama usa el constructor de conjuntos ya integrado, con elección explícita del caso de umbral negativo en F27. F08–F11: lista natural de exclusiones racionales con opción explícita de ausencia de exclusiones. La interfaz conserva multiplicidad de entradas y no infiere raíces ni valores excluidos. Se preservan los contratos `rama1;rama2`, `negativo` y lista de exclusiones. Las restricciones de F23/F28 quedan pendientes. Pruebas de navegador y CI exacta pendientes.

## Entrada exacta de logaritmos en M9, F62

En los reactivos de valor exacto de un logaritmo se puede elegir entero, fracción, logaritmo natural, logaritmo con base o cociente de logaritmos naturales y completar sus componentes. En los reactivos de aproximación, estas formas corresponden al paso exacto y el resultado redondeado conserva su campo. La elección de forma no depende de la clave del reactivo. El oráculo existente sigue decidiendo equivalencia, dominio y exactitud. La ayuda textual queda disponible por elección del estudiante y el simulacro difiere la corrección hasta su cierre.

Fundamento y transferencia vigentes: exponente de una potencia equivalente, signo bajo base fraccionaria y paso entre representaciones exactas. Se cotejó Swokowski/Cole, 13.ª, §5.4, pp. 327–330 impresas (PDF 346–349), apoyo bibliográfico. Se reutiliza el patrón de campos estructurados del curso. La alternativa textual requiere manejar delimitadores de transporte y un editor de expresiones generales permitiría introducir sintaxis ajena al contrato acotado de este ítem. La hipótesis de este corte es que separar base, argumento y componentes reduce errores de formato durante la recuperación sin ayudas. La verificación funcional comprueba formato y corrección diferida; la hipótesis de aprendizaje requiere observación con estudiantes.

## Resolución de ecuaciones logarítmicas en M9, F66

Ruta, Práctica y simulacro distinguen cuatro respuestas editables: dominio original, polinomio igualado a cero, candidatos algebraicos y soluciones admisibles. El estudiante puede usar notación como ∞, ² y ∅. La interfaz serializa las respuestas al contrato existente y conserva la entrada textual como alternativa. El oráculo independiente verifica cada paso. Una solución que incluye una raíz ajena al dominio sigue recibiendo retroalimentación en Ruta o Práctica y el simulacro conserva la revisión diferida.

Se reutilizan el diseño F66 y su cotejo bibliográfico de Swokowski/Cole, 13.ª, §5.6, pp. 349, 350 y 352 impresas (PDF 368, 369 y 371), y Sullivan, Precalculus, 11.ª, §5.6, pp. 318, 319 y 321 impresas (PDF 356, 357 y 359), registrados en `MM110_M9_DISENO_PROPUESTO.md`. La hipótesis es que distinguir los conjuntos de candidatos y soluciones reduce incidentes de formato en el procedimiento y permite observar el error conceptual de aceptar raíces extrañas. El recorrido móvil comprueba rechazo y recuperación, incluido un conjunto solución vacío. El examen comprueba que un campo incompleto no consume el reactivo y que el resultado aparece al finalizar. La hipótesis de aprendizaje queda pendiente de observación con estudiantes.

## Factorización natural F25/F26

Constructor de productos por factores y términos, coeficientes enteros/fraccionarios, exponentes de x y multiplicidad explícita; representación MathML sin calcular. F26 exige exclusiones originales, factores del numerador y del denominador por separado. La multiplicidad se serializa como repeticiones del factor para el contrato vigente, sin cancelación, simplificación, combinación de términos ni inferencia de raíces. Admite factores polinómicos por suma de términos y conserva alternativa textual para expresiones no representables en este corte. Pruebas adaptadas de práctica y simulacro, y regresión de multiplicidad y dominio original. CI exacta pendiente.

## F01 — reutilización del editor de expresiones y conservación del intento (2026-12-15)

Se recuperaron los cinco workflows del SHA `1227c6004cf4648d72f6f7a79660766b1c1ce440`, árbol e3d2ab995c1fd191985cef0ba2b797710e02e25e, checkout virtual c84deae50947e66c06d5f36a49730ba617068366 con el mismo árbol y padres curriculum/mm110 y HEAD: 1255 contratos (run 49636756607/job 152872417900, recibo 16927690665), 318 Chromium + 9 contrastes (run 49636756438/job 152872416855, recibo 16927335796), PG 5/5 y contenedor/exportación correctos. No repetir esa campaña.

Brecha U09/U10: F01 solo ofrecía un campo textual. REUSE/ADAPT de mm110_natural_input.js, sin dependencia, nuevo motor, nuevo oráculo ni modificación de datos. El editor primario permite fracciones editables, agrupación, potencias enteras no negativas y signos. Los campos estructurados serializan coeficiente racional junto a x (3/4x+9) y escalar junto a grupo (6(3x-2)); el transporte de multiplicación explícita equivalente no calcula ni reduce términos, no altera _form_ok ni el dominio. El formato textual anterior permanece como alternativa explícita. Denominador cero llega al oráculo, no se corrige en cliente. Una estructura incompleta no registra respuesta. Se preservan los campos del intento, selección de justificación, revisión diferida y retorno de foco/aria ante INVALID_INPUT. El editor no se reinicia durante bloqueo transitorio, sí al recibir una nueva presentación; bloqueo y edición se sincronizan. El perfil M2 conserva su sintaxis; M1 tiene campos dinámicos separados y no se monta todavía en ellos. No confundir la escritura estructurada F01 con la notación completa de enunciados, resultados, M1 ni del curso.

Preflight aislado sobre funciones extraídas del blob candidato: 605 transportes exactos y tres estructuras incompletas rechazadas; sintaxis JS válida y testigo M2 conservado. Son pruebas de representación/gramática, no 608 nuevos casos del oráculo curricular. Se preparan tres pruebas Chromium de Ruta (error e intento), Práctica/Tutor (coeficiente y factor), Examen (revisión diferida y reset), se adaptan las anteriores al acceso textual explícito y se verifica el montaje nativo. E2 hasta CI y revisión humana. U09/U10 no se promueven automáticamente, U03/U16 REVIEW 2/4, U14 sin nueva nota. Persistencia, dominio, crédito, retiros y criterios de F01 intactos. Pendiente contraste visual/manual, evaluación docente/empírica y extensión proporcional a M1. Sin despliegue ni cierre integral.
