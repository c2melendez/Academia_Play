# UNI v6.0 — Auditoría correctiva U16 de M8 y M9

La evaluación académica vigente permanece en **U03=2/4, U16=2/4** para M8 y M9; no hay promoción de gates ni verificación docente/empírica. Inspección contextual de variantes T ordinarias de las ocho familias de cada módulo.

## Hallazgos y reparaciones

- **M8/F58 t-5:** la justificación enseñaba antes de responder la desigualdad concreta de rama `t−7≤0` y qué lado del vértice ocupan todas las entradas. El estudiante debía descubrir la condición y determinar si la inversa propuesta recupera el dominio. La nueva opción solicita comprobar coherencia de la rama sobre el dominio completo sin revelar la desigualdad.
- **M9/F60 t-4:** la justificación adelantaba que la potencia de exponente racional negativo daba un factor menor que uno; ahora exige transformarla en recíproco y raíz principal antes de decidir magnitud y signo.
- **M9/F65 t-5:** la justificación resolvía de antemano el signo de la razón `c/A` necesaria para aplicar logaritmos. Ahora solicita aislar la potencia, comprobar validez del argumento y despejar el exponente antes de redondear.

Se conservaron los enunciados, `expected`, `correct_reason`, los distractores restantes y `feedback` posterior. Se añaden regresiones en las suites M8/M9: ausencia de pistas concretas, resultado correcto e incorrecto, y error de selección de justificación. Estas pruebas son técnicas, no evidencia autónoma de aprendizaje; U03/U16 siguen 2/4 en M8/M9 y M0–M9. No se cambia Render, Supabase ni certificación académica.


## Revisión focal F55/F64 — 2026-12-14

Base acumulativa #294 `ab2d1c2b3fb46eed2a221fc2664255a829955dfa`: contratos 1180/1180, Chromium 309/309 y nueve contrastes matemáticos, PostgreSQL 5/5, contenedor y exportación correctos (Actions 49354189044/49354189089/49354189047/49354189074/49354189165). No se atribuye esa evidencia al nuevo árbol.

- F55-T4: la opción correcta entregaba la identidad completa de diferencias y su conclusión antes de decidir la inyectividad. Se sustituye por una invitación a contrastar dos entradas admisibles sin entregar la demostración. Conserva determinante, respuesta, explicación posterior, distractores e ID. El fundamento de denominadores no nulos se recupera voluntariamente mediante F54/reciproca; el test existente demuestra la identidad, comprueba ambos lados del polo y verifica rechazo de respuestas erróneas.
- F64-T2: la opción correcta entregaba la fórmula explícita de cambio de base. Se solicita reconstruir el exponente desde la igualdad exponencial con una base válida; la fórmula queda en feedback. Se enlaza F62/potencia, ya enseñado, como recuperación voluntaria; el enlace F62/identidades permanece. El test exacto existente conserva el valor -1/2 y los rechazos de inversión, base no válida o respuesta incorrecta.
- Inventario candidato: 260 apoyos, 172 relaciones interfamiliares únicas, 67 grupos, sin ciclos (comprobación estática). No se cambia banco de examen, criterio de crédito, política de acceso, oráculo ni revisión curricular. No se han reabierto fuentes bibliográficas; se conserva el anclaje del diseño adoptado. Regresiones de no anticipación y navegación preparadas, E2 hasta CI exacta. U03 y U16 permanecen REVIEW 2/4; no se declara eficacia empírica ni cierre de módulo.


## Revisión focal M8–M9 — 2026-12-14

Base #294 `f3d15004d8d513b7a58f581346e4669919fd2110`: 1210/1210 contratos (49443967459, recibo 16833904186), Chromium 312/312 y 9 contrastes (49443967799, recibo 16836010011), PG 5/5, contenedor/exportación OK. Cribado de justificaciones de 51 T activas (25 M8, 26 M9), no revisión semántica integral. Aplicación focal U03/U16 de UNI v6.1 §12: recuperar prerrequisitos enseñados y retirar las ayudas de resolución en el caso nuevo, no elevar rúbrica. Se conservan fuentes adoptadas; no hay nueva consulta bibliográfica ni prueba empírica.

- F56 T3/T4/T5: el procedimiento completo de intercambio de coordenadas y ordenamiento se daba en la opción correcta. Ahora se exige reconstruir la correspondencia que devuelve cada entrada original; la regla permanece en enseñanza y feedback posterior. Se contrastan extremos abiertos/cerrados, dominio/rango, pendiente negativa y punto aislado. Las tres T siguen siendo una operación de construcción gráfica, no tres operaciones cognitivas distintas; T1/T2 históricas no se reactivan.
- F58 T2/T3: la identidad de raíz principal sqrt(u²)=|u| se retira de opciones T y se conserva en enseñanza de rama C2 y retroalimentación. Deben comprobarse composición y dominio, distinguiendo rama correcta con extremo excluido de una inversa válida. T2: f(t)=4−(t−3)² en [3,5], g(f(t))=3+|t−3|=t y rango [0,4]. T3: f(t)=20−2(t−5)² en [2,5), la rama negativa es correcta pero el dominio inverso debe incluir 2; no cambiar el oráculo.
- F67 T1: se aclara el feedback del modelo constante M(t)=12·1^(t/1), con horizonte [0,8]. Toda entrada es solución para lectura 12 g y ninguna para otra lectura. No logaritmo de base 1 ni división por ln(1)=0. Sin modificar enunciado u opciones.
- U03: recuperación voluntaria F56→F39/extremos, F58→F12/Raíz principal y valor absoluto y F67→F60/base, habilidades previamente enseñadas. Censo candidato 265 apoyos, 174 relaciones únicas, 67 familias, DAG sin ciclos; pruebas de enlaces y censo coherentes. Se preservan IDs, respuestas, distractores, exámenes, enseñanza, evaluación, elegibilidad e historial. Regresiones de no anticipación y soluciones/negativos exactos preparadas, E2 hasta CI. U03/U16 REVIEW 2/4. No cierre ni deploy.
