# UNI v6.0 — Auditoría correctiva U16 M5

**Estado académico:** U03=2/4, U16=2/4 para M5, según rúbrica vigente, sin promoción de gates. Revisión específica posterior a los PR #193–#197.

Se revisó el banco de M5 F29–F35, con atención a la información de `choices` disponible antes de contestar. Se localizaron tres casos en etapa T con conclusiones adelantadas:

- `m5-f32-t-3`: anunciaba el signo de la pendiente de una secante, en lugar de exigir que el estudiante distinguiera orden temporal y signo de la razón.
- `m5-f33-t-5`: declaraba de antemano que no había corte con el eje x.
- `m5-f34-t-4`: proporcionaba la clasificación «paralelas distintas» en la justificación que debía seleccionar el estudiante.

Las opciones correctas se sustituyeron por el procedimiento general de comparar cambios firmados, hallar cortes sustituyendo la coordenada pertinente, y clasificar rectas comparando determinante, normales y constantes.

Se mantuvieron `expected`, índices `correct_reason`, `stimulus`, enunciados, distractores no afectados y `feedback` posterior. Una regresión de `test_mm110_m5_route.py` contrasta ausencia de anticipación, solución exacta, justificación equivocada y formato de respuesta incorrecto a través del oráculo aislado.

El cribado semántico es acotado; no sustituye la medición de suficiencia de fundamentos y transferencia en estudiantes, ni promueve aprobación docente/empírica. No hay cierre de M5, despliegue Render ni cambio Supabase.
