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

Constructor visual de conjuntos solución F22–F28 y dominio contextual F28 en práctica y simulacro: casillas separadas para extremos enteros y fraccionarios, infinitos, corchetes/paréntesis seleccionables, uniones, conjunto vacío, todos los reales y rangos de enteros. Representación natural inmediata y serialización al contrato existente sin ordenar, fusionar ni decidir inclusión. Las estructuras incompletas no se registran. Se actualizan las pruebas de navegador existentes para utilizar controles reales, no para introducir respuestas en campos internos. La alternativa textual sigue disponible. Pendientes: editor de procedimientos (F23–F27), restricciones de modelación, exclusiones M2, logaritmos M9, generalización, CI exacta y despliegue.

## Ampliación de procedimientos: ramas y exclusiones

F24/F27: cada rama usa el constructor de conjuntos ya integrado, con elección explícita del caso de umbral negativo en F27. F08–F11: lista natural de exclusiones racionales con opción explícita de ausencia de exclusiones. La interfaz conserva multiplicidad de entradas y no infiere raíces ni valores excluidos. Se preservan los contratos `rama1;rama2`, `negativo` y lista de exclusiones. No se implementan aún listas visuales de factores F25/F26 ni las restricciones de F23/F28. Pruebas de navegador y CI exacta pendientes.

## Factorización natural F25/F26

Constructor de productos por factores y términos, coeficientes enteros/fraccionarios, exponentes de x y multiplicidad explícita; representación MathML sin calcular. F26 exige exclusiones originales, factores del numerador y del denominador por separado. La multiplicidad se serializa como repeticiones del factor para el contrato vigente, sin cancelación, simplificación, combinación de términos ni inferencia de raíces. Admite factores polinómicos por suma de términos y conserva alternativa textual para expresiones no representables en este corte. Pruebas adaptadas de práctica y simulacro, y regresión de multiplicidad y dominio original. CI exacta pendiente.
