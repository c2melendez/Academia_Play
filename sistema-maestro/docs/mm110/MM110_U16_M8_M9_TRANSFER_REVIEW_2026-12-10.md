# UNI v6.0 — Auditoría correctiva U16 de M8 y M9

La evaluación académica vigente permanece en **U03=2/4, U16=2/4** para M8 y M9; no hay promoción de gates ni verificación docente/empírica. Inspección contextual de variantes T ordinarias de las ocho familias de cada módulo.

## Hallazgos y reparaciones

- **M8/F58 t-5:** la justificación enseñaba antes de responder la desigualdad concreta de rama `t−7≤0` y qué lado del vértice ocupan todas las entradas. El estudiante debía descubrir la condición y determinar si la inversa propuesta recupera el dominio. La nueva opción solicita comprobar coherencia de la rama sobre el dominio completo sin revelar la desigualdad.
- **M9/F60 t-4:** la justificación adelantaba que la potencia de exponente racional negativo daba un factor menor que uno; ahora exige transformarla en recíproco y raíz principal antes de decidir magnitud y signo.
- **M9/F65 t-5:** la justificación resolvía de antemano el signo de la razón `c/A` necesaria para aplicar logaritmos. Ahora solicita aislar la potencia, comprobar validez del argumento y despejar el exponente antes de redondear.

Se conservaron los enunciados, `expected`, `correct_reason`, los distractores restantes y `feedback` posterior. Se añaden regresiones en las suites M8/M9: ausencia de pistas concretas, resultado correcto e incorrecto, y error de selección de justificación. Estas pruebas son técnicas, no evidencia autónoma de aprendizaje; U03/U16 siguen 2/4 en M8/M9 y M0–M9. No se cambia Render, Supabase ni certificación académica.
