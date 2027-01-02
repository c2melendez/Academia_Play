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


## Continuidad UNI · 2026-12-30 · STEM-06

- Autoridad STEM v2.2 y UNI v6.1. Coordinador `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f` y consumidor integrado `curriculum/mm110@22f29f3c828d1e98e9cb52dc85f2cdba77bf1c2d`. Auditor transversal `implementation_audit.py` en main y lector de recibos `uni_receipts.py` en curriculum.
- [Recibo anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52665594438) sobre curriculum `383e900a2c9963684ea3e790d308946a4bac0891`: implementación PARCIAL, vigencia PARCIAL. Este estado pertenece al corte anterior. El SHA integrado cambia adaptadores de evidencia STEM-05 y sus pruebas. Revisar el impacto específico antes de trasladar vigencia.
- [PR 386](https://github.com/c2melendez/Academia_Play/pull/386), [contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52675587770) job 163016979794, artefacto 18210796722 digest `sha256:d7cc3653d8cf0ec86bef5afce2d59b10d6daf51911afc6b185d3aebc00100749`, checkout de integración `6e60e2a75da658aa579343645070a88d5adb62d2`, 1341 pruebas OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52675587935) job 163016981118. El checkout provisional no acredita el SHA integrado. [Contratos del push integrado](https://github.com/c2melendez/Academia_Play/actions/runs/52677871295) job 163024519276, artefacto 18212051160 digest `sha256:038d63d4f328dbe67d290d6c350a788b08fc7ec389f319daf4ff7f77cf8c0ba7`, 1341 pruebas OK; [navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52677871215) job 163024518755, artefacto 18209584591 digest `sha256:f37b803168ffbcacf6b58f9f43dcd519238f2c6814299d45b7088395b92fd91a`, 324 pruebas OK. Ambos checkout exacto 22f29f3c.
- Decisión 7.11 UNI sin fuente localizada, REVIEW. Acción anterior del mecanismo: Reconciliar checkpoint local, PR y publicación sin promover. Revalidar únicamente fuentes y dependencias afectadas. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por coordinador.
- Huellas del corte anterior en QA 52677292185, job 163022610539, artefacto 18210667304 digest `sha256:622d50529115a0b1a7dc7138d399a3d83a892b8e7ef43d916dc4db9450924e1b`. Mapa observado de 2 blobs Git, SHA-256 JSON canónico `7f2bd51054a0c1b2bb1d5135734157fcf76bb5e0bd52e5c476aaf9caae567ff5`; grafo NOT_ADAPTED, límite completo no acreditado. Consultar rutas y blobs del recibo antes de reutilizar.


## Corte integrado UNI · 2026-12-30 · STEM-06

- Consumidor `curriculum/mm110@aa1b00487251dde3c430080271fa2f355b252e0f`; coordinador observado `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f`. Autoridad STEM v2.2 y UNI v6.1. [Contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52682958447) job 163041236675, artefacto 18214105058 digest `sha256:a14b4d99d46ba4066bf662cdf7bea0ae85819810dd92d4ca83493bcba1335460`, 1342 OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52682958407) job 163041236455, artefacto 18213266452 digest `sha256:0abf653b47b9db7296ef47f997e2ffe14c0ddc37c45c68ec92a0e692721511a8`, 324 OK. Auditor transversal en main y lector uni_receipts.py en curriculum.
- El cambio desde el corte anterior afecta el lector de huellas STEM-05 y su prueba. Conservar decisiones históricas; revisar vigencia por dependencia. Decisión 7.11 UNI sin fuente localizada, REVIEW. SAC MEASURE_AND_CONTINUE sin ventana comparable. Producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección externa pendiente por el coordinador.


## Vigencia observada UNI · 2026-12-30 · STEM-06

- Coordinación `main@5429463516fdc7c2d1dbd9d61b702cce4b8625db`, consumidor `curriculum/mm110@95beb7360892f091ccb6226414515753d1a4b8bb`. Autoridad STEM v2.2 y UNI v6.1. [QA integrada](https://github.com/c2melendez/Academia_Play/actions/runs/52689779250) job 163063525588, artefacto 18214669032 digest `sha256:4f09deb445d99267d30744688c841d399559472cbcc0ffd0f98e4604c2343d96`.
- Implementación PARCIAL, vigencia PARCIAL, contrato uniforme REVIEW_REQUIRED. Alcance Reconciliación de ramas. Consultar huellas y dependencias del recibo antes de reutilizar. Acción previa Reconciliar checkpoint local, PR y publicación sin promover. Decisión 7.11 UNI sin fuente localizada, REVIEW.
- Producto sin adjudicar. Sin PASS, REUSE ni publicación. SAC MEASURE_AND_CONTINUE por falta de ventana comparable. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.

## Sucesor de registro · 2026-12-31T07:05Z · STEM-06

- Corte `2026-12-31T07:05Z`. Coordinador `main@7f0967d4668b5c735157ce441743c52063614d77` ([PR #415](https://github.com/c2melendez/Academia_Play/pull/415), squash de `84e761f`); consumidor observado `curriculum/mm110@5edb6be58ded91a497667344e5825db3e22834ff`. Autoridad leída: `sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md` blob `9d51fae` y `PROMPT_UNI.md` blob `b011ba8` (main). Auditor coordinador: `main:sistema-maestro/stem/implementation_audit.py`; la copia de esta rama sigue siendo lector local, no coordinador.
- E1: [QA main 52919370363](https://github.com/c2melendez/Academia_Play/actions/runs/52919370363) push, job 163835506047, intento 1, SUCCESS; artefacto `stem-implementation-audit` 18310968690 `sha256:ee209051983a33471164ceeb26953baf963720747fe42fad5decc95a14f559fd`, JSON `sha256:fbc2a68b23a37b8656b836065a1bde1edf732b1eaa3277cc6c7a87c73daf46a4`, `observed_at` 2026-12-31T06:57:49Z, `errors={}`, 75 pares. CI del PR: [52918897532](https://github.com/c2melendez/Academia_Play/actions/runs/52918897532), artefacto 18311575109.
- Pruebas locales en `84e761f`: `python -m unittest discover -s sistema-maestro/tests` 711 OK (8 nuevas en `test_stem_uni_coordinator_receipt.py`: importación positiva, 10 negativas de identidad/integridad, ejecución pendiente, recibo obsoleto, sucesor STEM-06 positivo y 4 negativos, prefijo de nota, frontera); `doc_lint.py` PASS.
- Estados UNI en 18310968690: STEM-01 IMPLEMENTADO/vigente; 02, 03, 05, 08, 12 IMPLEMENTADO con REVALIDACIÓN PENDIENTE; 06 y 07 IMPLEMENTADO/vigente; 04 NO_VERIFICADO; 09, 10, 11, 13, 14, 15 PARCIAL. Implementación, vigencia y aceptación de producto separadas: ninguna aceptación de producto. Sin PASS, REUSE, despacho ni publicación.
- Decisión 7.11: sin fuente canónica localizada (H-16 abierto); no se usa `pace.py` como planificador 7.11. Consolidado `desafio-gramatical/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html`: PENDIENTE (solo lectura en esta directriz); proyección por `stem_sync.py` con este recibo.

- H-24 corregido: el alcance de continuidad de `5edb6be` se conserva en sucesores verificados de solo registro (`stem06_record_equivalence`). Esta celda sigue IMPLEMENTADO/vigente en 18310968690.


## Revisión por celda H-25 · 2027-01-01T04:45Z · UNI

- `STEM-06` (Reconciliación de ramas) en el coordinador: revisión por celda integrada en [PR #424](https://github.com/c2melendez/Academia_Play/pull/424) (`main@07fdb1ce48718ea72a85ea76d041cdd09d97cd3b`) contra el recibo exacto de esta rama [contratos 53077001035](https://github.com/c2melendez/Academia_Play/actions/runs/53077001035), artifact `mm110-contract-receipt` `18376618450`, digest `sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c`, 1516/1516 OK, checkout `curriculum/mm110@3cfbe3ff85795bfda1677f3506905eeaa901b604`. `current` al checkout `3cfbe3f`; 26 testigos de continuidad OK con blobs sin cambio.
- E1 [QA de main 53089672970](https://github.com/c2melendez/Academia_Play/actions/runs/53089672970) SUCCESS, artefacto `stem-implementation-audit` `18382231034` (`sha256:e83e268b2b4a7f61b5edd4ea87536013334bac0af07863b82ee9fcb6e994a755`), `errors={}`, 75 pares; UNI `INTEROPERABILITY_VERIFIED`, reconciliación `MATCHED`.
- Estado observado de la celda: `IMPLEMENTADO`; vigencia `IMPLEMENTADO (EXACT_NATIVE_SCOPE_REVALIDATED)`. El auditor local de esta rama no cambia y no adjudica la matriz. H-14 causalidad general abierta; H-16 `ACLARADA`; H-17 `CERRADA_SUPERSEDED`. Sin PASS, REUSE, despacho ni publicación.

## Revalidación H-27 · 2027-01-02T04:50Z · STEM-06

- Coordinador `main@f5f7a318cc33eba58002da0a0383a8314061ba0c`; consumidor `curriculum/mm110@e0bb3cd72d55c5dd4606647bf0508d26adc2f480`. Equivalencia de solo registro `3cfbe3f..e0bb3cd` verificada. [QA main 53249794520](https://github.com/c2melendez/Academia_Play/actions/runs/53249794520) job 164904194249 SUCCESS, artefacto 18446630951 `sha256:4d2b93cbf0a28455ff45b38ce9cf6e777c9508bf6df4a3c76cd55301aa7db794`, JSON `sha256:b379a3aacbd73cc88ef7b2a169bbfccd7debcae8c142919e2bee1a9ce6a63c2e`, `observed_at` 2027-01-02T04:46:38Z, 75 pares.
- STEM-06 UNI: IMPLEMENTADO, vigencia `IMPLEMENTADO` (`EXACT_NATIVE_SCOPE_REVALIDATED`). Cambio: PARCIAL → IMPLEMENTADO por H-27 corregida ([PR #431](https://github.com/c2melendez/Academia_Play/pull/431)). Recomendación: un solo formato de nota de continuidad (al principio, con prefijo `STEM-nn UNI`). Sin PASS, REUSE, despacho ni publicación. Consolidado `desafio-gramatical` pendiente: a las 04:48Z muestra `ed43668`, no `e0bb3cd` ni `f5f7a31`.
