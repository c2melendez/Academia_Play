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
