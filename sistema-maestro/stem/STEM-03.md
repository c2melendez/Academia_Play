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


## Continuidad UNI · 2026-12-30 · STEM-03

- Autoridad STEM v2.2 y UNI v6.1. Coordinador `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f` y consumidor integrado `curriculum/mm110@22f29f3c828d1e98e9cb52dc85f2cdba77bf1c2d`. Auditor transversal `implementation_audit.py` en main y lector de recibos `uni_receipts.py` en curriculum.
- [Recibo anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52665594438) sobre curriculum `383e900a2c9963684ea3e790d308946a4bac0891`: implementación IMPLEMENTADO, vigencia REVALIDACIÓN PENDIENTE. Este estado pertenece al corte anterior. El SHA integrado cambia adaptadores de evidencia STEM-05 y sus pruebas. Revisar el impacto específico antes de trasladar vigencia.
- [PR 386](https://github.com/c2melendez/Academia_Play/pull/386), [contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52675587770) job 163016979794, artefacto 18210796722 digest `sha256:d7cc3653d8cf0ec86bef5afce2d59b10d6daf51911afc6b185d3aebc00100749`, checkout de integración `6e60e2a75da658aa579343645070a88d5adb62d2`, 1341 pruebas OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52675587935) job 163016981118. El checkout provisional no acredita el SHA integrado. [Contratos del push integrado](https://github.com/c2melendez/Academia_Play/actions/runs/52677871295) job 163024519276, artefacto 18212051160 digest `sha256:038d63d4f328dbe67d290d6c350a788b08fc7ec389f319daf4ff7f77cf8c0ba7`, 1341 pruebas OK; [navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52677871215) job 163024518755, artefacto 18209584591 digest `sha256:f37b803168ffbcacf6b58f9f43dcd519238f2c6814299d45b7088395b92fd91a`, 324 pruebas OK. Ambos checkout exacto 22f29f3c.
- Decisión 7.11 UNI sin fuente localizada, REVIEW. Acción anterior del mecanismo: Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación. Revalidar únicamente fuentes y dependencias afectadas. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por coordinador.
- Huellas del corte anterior en QA 52677292185, job 163022610539, artefacto 18210667304 digest `sha256:622d50529115a0b1a7dc7138d399a3d83a892b8e7ef43d916dc4db9450924e1b`. Mapa observado de 3 blobs Git, SHA-256 JSON canónico `38dd5520165feefbca4723d4f981e75c55713c98f5751d6c8e89ad8fe03a350d`; grafo NOT_ADAPTED, límite completo no acreditado. Consultar rutas y blobs del recibo antes de reutilizar.


## Corte integrado UNI · 2026-12-30 · STEM-03

- Consumidor `curriculum/mm110@aa1b00487251dde3c430080271fa2f355b252e0f`; coordinador observado `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f`. Autoridad STEM v2.2 y UNI v6.1. [Contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52682958447) job 163041236675, artefacto 18214105058 digest `sha256:a14b4d99d46ba4066bf662cdf7bea0ae85819810dd92d4ca83493bcba1335460`, 1342 OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52682958407) job 163041236455, artefacto 18213266452 digest `sha256:0abf653b47b9db7296ef47f997e2ffe14c0ddc37c45c68ec92a0e692721511a8`, 324 OK. Auditor transversal en main y lector uni_receipts.py en curriculum.
- El cambio desde el corte anterior afecta el lector de huellas STEM-05 y su prueba. Conservar decisiones históricas; revisar vigencia por dependencia. Decisión 7.11 UNI sin fuente localizada, REVIEW. SAC MEASURE_AND_CONTINUE sin ventana comparable. Producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección externa pendiente por el coordinador.


## Vigencia observada UNI · 2026-12-30 · STEM-03

- Coordinación `main@5429463516fdc7c2d1dbd9d61b702cce4b8625db`, consumidor `curriculum/mm110@95beb7360892f091ccb6226414515753d1a4b8bb`. Autoridad STEM v2.2 y UNI v6.1. [QA integrada](https://github.com/c2melendez/Academia_Play/actions/runs/52689779250) job 163063525588, artefacto 18214669032 digest `sha256:4f09deb445d99267d30744688c841d399559472cbcc0ffd0f98e4604c2343d96`.
- Implementación IMPLEMENTADO, vigencia REVALIDACIÓN PENDIENTE, contrato uniforme REVIEW_REQUIRED. Alcance Auditor transversal. Consultar huellas y dependencias del recibo antes de reutilizar. Acción previa Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación. Decisión 7.11 UNI sin fuente localizada, REVIEW.
- Producto sin adjudicar. Sin PASS, REUSE ni publicación. SAC MEASURE_AND_CONTINUE por falta de ventana comparable. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.
