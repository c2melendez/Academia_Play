# STEM-06 — continuidad de ramas
Extensión de la reconciliación P0 existente: `scripts/branch_continuity.py` se ejecuta en el workflow contractual actual con permisos de lectura. Observa main y curriculum/mm110 por SHA, compara historial, valida checkpoints separados y registra corridas candidatas por workflow. Una diferencia de un commit en main exige revisión; un cambio concurrente o respuesta incompleta produce INCONCLUSIVE. Los resultados de PR requieren comprobar checkout real y pasos, jamás se convierten en PASS. No escribe continuidad.json, no abre PRs, no cambia la rama activa ni publica; Render sigue en reconciliación P0 autenticada. El informe se genera en el resumen de CI, sin una corrida adicional. Alcance inicial Academia Play; otros repositorios conservan sus mecanismos. No se certifica la actualidad de una evidencia solo porque el SHA coincida.

<!-- stem-sync:v1 -->
## Sincronización documental · UN-06

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) · 2026-12-24T01:10:18.672433+00:00 · artefacto 17724688023
- Implementación en ese corte · IMPLEMENTADO · vigencia · REVALIDACIÓN PENDIENTE
- SHA observado del coordinador · `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) · Curso unah-mm110 · referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local · `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acción del informe · Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación

Lectura documental. Contrastar con la revisión actual. No otorga aceptación, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->
