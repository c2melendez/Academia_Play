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

## Corte UNI STEM-03 · 29 de diciembre de 2026

Observación técnica. No concede PASS, REUSE, aceptación curricular ni publicación.
Rama `curriculum/mm110` HEAD `5ae73c0` · coordinador `main` HEAD `b82ce608`.

### 1. Instrumentos auditores UNI

| Instrumento | Ruta | Rama | SHA observado | Responsabilidad |
|---|---|---|---|---|
| `workflow_overlap.py` | `sistema-maestro/stem/workflow_overlap.py` | `curriculum/mm110` | `f8243253f20ecdfe15a3dd939dc1c3f5b32e4861` | Auditor de solapamiento: `audit` (workflow overlap) y `deduplicate_checks` (deduplicación exacta conservando cobertura). |
| `test_stem_workflow_overlap.py` | `sistema-maestro/tests/test_stem_workflow_overlap.py` | `curriculum/mm110` | `113bb307b0910af85aae23b418d89c10653d1738` | 6 pruebas, 4 subtests. |
| `implementation_audit.py` | `sistema-maestro/stem/implementation_audit.py` | `curriculum/mm110` | `4089dd9a1aca7b7c11e072253fdf67dcb6d97576` | Reconoce STEM-03 con 6 pruebas de módulo. |

### 2. Prueba específica 03

Comparar checkout, entradas, efectos y obligación. Distinguir duplicación real de recurrencia pedagógica necesaria. `deduplicate_checks` elimina solo duplicados exactos (tupla id/scope/owner/evidence idéntica) y conserva cobertura; un mismo id con distinto alcance o propietario se retiene para revisión. `audit` agrupa por repository/commit/command/directory y clasifica `SAME_DECLARED_CONTEXT_REVIEW` o `CONTEXT_DIFF_REVIEW`; `reuse_authorized=false` siempre.

### 3. Pruebas ejecutadas

`python -m pytest sistema-maestro/tests/test_stem_workflow_overlap.py -q` → 6 passed, 4 subtests passed. Blobs coinciden con `UNI_BASE_MODULE_TESTS`.

### 4. Hallazgos

- **H-03-UNI-01 · Capturas congeladas.** El auditor opera sobre `workflow-observations.json` de cuatro workflows piloto Lite/Plus. No hay captura vigente de UNI/MM-110 ni de los cinco repositorios. Estado: `DETECTADA`.
- **H-03-UNI-02 · Dependencias transitivas no reconstruidas.** `deduplicate_checks` valida identidad por tupla y preserva cobertura, pero no reconstruye dependencias transitivas ni causalidad de cambios (limitación heredada H-02 de STEM-01). Estado: `DETECTADA`.
- **H-03-UNI-03 · Planificador sin vínculo.** `pace.py` (STEM-08) no vincula evidencia STEM-03; la matriz declara el mecanismo PARCIAL sin recibo E1 exacto de UNI. Estado: `DETECTADA`.

### 5. Estado de la celda UN-03

| Dimensión | Estado |
|---|---|
| Implementación | `PARCIAL` (auditor verificado, 6 pruebas OK, blobs coinciden) |
| Vigencia | `REVALIDACIÓN PENDIENTE` (capturas congeladas, sin recibo E1 exacto de UNI) |
| Aceptación | No adjudicada (sin PASS, REUSE ni aceptación curricular) |

No se concede PASS ni REUSE. Mantener STEM-03 PARCIAL.
