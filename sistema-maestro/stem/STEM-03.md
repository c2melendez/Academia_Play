# STEM-03 — auditor de solapamiento de workflows
Ejecutar desde el repositorio: `python sistema-maestro/stem/workflow_overlap.py`. La captura contiene cuatro workflows de los PR piloto Lite #64 y Plus #46, sus blobs Git, SHAs, IDs de corridas/jobs y tiempos de pasos obtenidos de la API de Actions. No contiene secretos ni logs. Los resultados son candidatos, nunca autorización de REUSE ni de cancelar/omitir un gate. La medición suma el mínimo de dos tiempos observados por comando, solo con jobs concluidos exitosamente: segundos de runner potencialmente redundantes, no tiempo de calendario ahorrado. Repetir con nuevas capturas antes de generalizar. No extrapolar a las 27 corridas completas.

Lite: CI usa checkout/setup-node v7 y el acumulativo v4; iguales comandos npm pero entorno declarado diferente. Plus: frontend comparte versiones y comandos, pero conserva auditoría, fixture, guard, artefactos, condiciones y pasos anteriores diferentes; revisar equivalencia efectiva antes de extraer un job común. Backend Plus no se considera equivalente: CI usa pytest -q; acumulativo añade -vv, -ra, duraciones y pytest-timeout con señal. No se elimina cobertura. Se propone reutilizar primero un bloque frontend con las mismas entradas y resultado verificado, manteniendo ambos nombres de gate y las comprobaciones exclusivas.

<!-- stem-sync:v1 -->
## Sincronización documental · UN-03

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) · 2026-12-24T01:10:18.672433+00:00 · artefacto 17724688023
- Implementación en ese corte · IMPLEMENTADO · vigencia · REVALIDACIÓN PENDIENTE
- SHA observado del coordinador · `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) · Curso unah-mm110 · referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local · `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acción del informe · Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación

Lectura documental. Contrastar con la revisión actual. No otorga aceptación, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->
