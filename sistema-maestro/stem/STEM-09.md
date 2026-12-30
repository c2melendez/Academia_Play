# STEM-09 · Recibos entre etapas · UNI MM-110

<!-- stem-sync:v1 -->
## Sincronización documental · UN-09

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) · 2026-12-24T01:10:18.672433+00:00 · artefacto 17724688023
- Implementación en ese corte · PARCIAL · vigencia · PARCIAL
- SHA observado del coordinador · `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) · Curso unah-mm110 · referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local · `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acción del informe · Consumir recibos equivalentes una vez y conservar validación contextual por actividad

Lectura documental. Contrastar con la revisión actual. No otorga aceptación, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->


## Continuidad UNI · 2026-12-30 · STEM-09

- Autoridad STEM v2.2 y UNI v6.1. Coordinador `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f` y consumidor integrado `curriculum/mm110@22f29f3c828d1e98e9cb52dc85f2cdba77bf1c2d`. Auditor transversal `implementation_audit.py` en main y lector de recibos `uni_receipts.py` en curriculum.
- [Recibo anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52665594438) sobre curriculum `383e900a2c9963684ea3e790d308946a4bac0891`: implementación PARCIAL, vigencia PARCIAL. Este estado pertenece al corte anterior. El SHA integrado cambia adaptadores de evidencia STEM-05 y sus pruebas. Revisar el impacto específico antes de trasladar vigencia.
- [PR 386](https://github.com/c2melendez/Academia_Play/pull/386), [contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52675587770) job 163016979794, artefacto 18210796722 digest `sha256:d7cc3653d8cf0ec86bef5afce2d59b10d6daf51911afc6b185d3aebc00100749`, checkout de integración `6e60e2a75da658aa579343645070a88d5adb62d2`, 1341 pruebas OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52675587935) job 163016981118. El checkout provisional no acredita el SHA integrado. [Contratos del push integrado](https://github.com/c2melendez/Academia_Play/actions/runs/52677871295) job 163024519276, artefacto 18212051160 digest `sha256:038d63d4f328dbe67d290d6c350a788b08fc7ec389f319daf4ff7f77cf8c0ba7`, 1341 pruebas OK; [navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52677871215) job 163024518755, artefacto 18209584591 digest `sha256:f37b803168ffbcacf6b58f9f43dcd519238f2c6814299d45b7088395b92fd91a`, 324 pruebas OK. Ambos checkout exacto 22f29f3c.
- Decisión 7.11 UNI sin fuente localizada, REVIEW. Acción anterior del mecanismo: Consumir recibos equivalentes una vez y conservar validación contextual por actividad. Revalidar únicamente fuentes y dependencias afectadas. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por coordinador.
- Huellas del corte anterior en QA 52677292185, job 163022610539, artefacto 18210667304 digest `sha256:622d50529115a0b1a7dc7138d399a3d83a892b8e7ef43d916dc4db9450924e1b`. Mapa observado de 4 blobs Git, SHA-256 JSON canónico `68a2cf2ddf94c1e71789154e44b9b2480ff585d4e0940c76854bc81ed746732d`; grafo NOT_ADAPTED, límite completo no acreditado. Consultar rutas y blobs del recibo antes de reutilizar.


## Corte integrado UNI · 2026-12-30 · STEM-09

- Consumidor `curriculum/mm110@aa1b00487251dde3c430080271fa2f355b252e0f`; coordinador observado `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f`. Autoridad STEM v2.2 y UNI v6.1. [Contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52682958447) job 163041236675, artefacto 18214105058 digest `sha256:a14b4d99d46ba4066bf662cdf7bea0ae85819810dd92d4ca83493bcba1335460`, 1342 OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52682958407) job 163041236455, artefacto 18213266452 digest `sha256:0abf653b47b9db7296ef47f997e2ffe14c0ddc37c45c68ec92a0e692721511a8`, 324 OK. Auditor transversal en main y lector uni_receipts.py en curriculum.
- El cambio desde el corte anterior afecta el lector de huellas STEM-05 y su prueba. Conservar decisiones históricas; revisar vigencia por dependencia. Decisión 7.11 UNI sin fuente localizada, REVIEW. SAC MEASURE_AND_CONTINUE sin ventana comparable. Producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección externa pendiente por el coordinador.


## Vigencia observada UNI · 2026-12-30 · STEM-09

- Coordinación `main@5429463516fdc7c2d1dbd9d61b702cce4b8625db`, consumidor `curriculum/mm110@95beb7360892f091ccb6226414515753d1a4b8bb`. Autoridad STEM v2.2 y UNI v6.1. [QA integrada](https://github.com/c2melendez/Academia_Play/actions/runs/52689779250) job 163063525588, artefacto 18214669032 digest `sha256:4f09deb445d99267d30744688c841d399559472cbcc0ffd0f98e4604c2343d96`.
- Implementación PARCIAL, vigencia PARCIAL, contrato uniforme REVIEW_REQUIRED. Alcance Reutilización entre etapas. Consultar huellas y dependencias del recibo antes de reutilizar. Acción previa Consumir recibos equivalentes una vez y conservar validación contextual por actividad. Decisión 7.11 UNI sin fuente localizada, REVIEW.
- Producto sin adjudicar. Sin PASS, REUSE ni publicación. SAC MEASURE_AND_CONTINUE por falta de ventana comparable. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.

## Corte de recibos y H-23 · 2026-12-30T20:30Z · STEM-09

- Consumidor `curriculum/mm110@84568a8ece773239aafb0cae078a383bd2c932c6`, coordinador observado `main@06744050734d36cf5686c9d014a51f009f4ceacf`. Autoridad STEM v2.2 y UNI v6.1. El lector `uni_receipts.py` pertenece a curriculum; el auditor transversal está en main.
- [Recibo stem-uni-receipts 18271765770](https://github.com/c2melendez/Academia_Play/actions/runs/52822428736/artifacts/18271765770) sobre `3f44e1d`: `OBSERVED`, `DIAGNOSTIC_ONLY_NO_PASS`, 10/10 módulos, 67/67 familias, 162/162 escenarios; no transfiere certificación ni autoriza reutilización entre etapas.
- H-23 CORREGIDA_CANDIDATA: `import os` en `sistema-maestro/stem/uni_receipts.py` (blob `0f50710f4a635f4ad6eec58ff500d50670b25daf`) y dos pruebas de regresión del entorno en `test_stem_uni_receipts.py` (blob `fde7ed188aafc4fa1f122eef0fe54b3f07233012`). Pruebas locales: 11 OK en `test_stem_uni_receipts.py`. El cambio mueve el blob del lector fijado en la clausura STEM-09; la vigencia se revalida tras la nueva observación push.
- Implementación PARCIAL, vigencia PARCIAL, contrato uniforme REVIEW_REQUIRED. Decisión 7.11 UNI sin fuente localizada, REVIEW. Residuales H-14, H-16 y H-17 abiertos. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar; sin PASS, REUSE ni publicación. Consolidado pendiente por su coordinador.


## Verificación CI de H-23 · 2026-12-30T21:35Z · STEM-09

- Consumidor `curriculum/mm110@e105b91fe807930c4d99833e6d395daee4be2a30`, coordinador observado `main@06744050734d36cf5686c9d014a51f009f4ceacf`. Autoridad STEM v2.2 y UNI v6.1. [Contratos 52841557236](https://github.com/c2melendez/Academia_Play/actions/runs/52841557236) SUCCESS, 1348 pruebas OK en `mm110-contract-receipt` 18279233537 (digest `sha256:8e85a7ec25f2c3010c3d0a6d3f906a71ca9dde07c3b2cb14aab12b7053cfce7f`); navegador 52841557170 y PostgreSQL 52841557466 SUCCESS.
- [Recibo stem-uni-receipts 18279027526](https://github.com/c2melendez/Academia_Play/actions/runs/52841557236/artifacts/18279027526) (digest `sha256:4980b6d4c93fde213f62577203c2f0daecb3d1da7e582b702fb4e3ba2a347307`) sobre `84568a8`: `OBSERVED`, `DIAGNOSTIC_ONLY_NO_PASS`, 10/10 módulos; sin `NameError`. H-23 CORREGIDA, INTEGRADA y VERIFICADA_EN_ALCANCE. El blob del lector cambió (`0f50710f4a635f4ad6eec58ff500d50670b25daf`); la clausura extendida de STEM-09 en el auditor coordinador conserva el pin anterior y debe revalidarse; no se transfiere vigencia ni autorización de reutilización.
- Implementación PARCIAL, vigencia PARCIAL, contrato uniforme REVIEW_REQUIRED. Punteros a `e105b91`. Decisión 7.11 UNI sin fuente localizada, REVIEW. Residuales H-14, H-16 y H-17 abiertos. SAC MEASURE_AND_CONTINUE; producto sin adjudicar; sin PASS, REUSE ni publicación.

## Reconciliación de revisiones UNI · 2026-12-30T22:45Z · STEM-09

- Consumidor `curriculum/mm110@bb2a050cf040da4c7081f37b3c308f14d4d5bb89`, coordinador observado `main@06744050734d36cf5686c9d014a51f009f4ceacf`. Autoridad STEM v2.2 y UNI v6.1. [Contratos 52850980960](https://github.com/c2melendez/Academia_Play/actions/runs/52850980960) SUCCESS (jobs contracts 163608283103 y observations 163614393911), `mm110-contract-receipt` 18282977721 digest `sha256:c5ec529259ba40101bf4087bd5c4a5dbb9057bdf500d70fa5447eca1adb6e891`, 1349 pruebas OK; navegador 52850981047 (`mm110-browser-receipt` 18283840601, digest `sha256:c3acb151140d7e65b5a8d273c4834831e26550d1e1607c24b3fed2f60c0a1231`) y PostgreSQL 52850980979 SUCCESS.
- [Auditor 18282073274](https://github.com/c2melendez/Academia_Play/actions/runs/52850980960/artifacts/18282073274) digest `sha256:7f24af2696d3a82a4dd4b95af9a56ef93f71645c0bf8dfd33e6bea0d0e0306f3`, `observed_at` 2026-12-30T22:27:53Z, `errors={}`, head UNI `bb2a050`; matriz 75: 15 IMPLEMENTADO (8 base + 7 extendidas, todas UNI), 58 PARCIAL, 2 PENDIENTE. [Recibo 18282243576](https://github.com/c2melendez/Academia_Play/actions/runs/52850980960/artifacts/18282243576) digest `sha256:006ff7a5021e6beaea901cb14c89e241224e3e91fbfee612db74cf50fb6fd3bd`: `OBSERVED`, `DIAGNOSTIC_ONLY_NO_PASS`, checkout `e105b91`, 10/10 módulos; `dependency_fingerprints.graph_complete=false`, comparación `UNKNOWN`.
- `UNI_EXTENDED_REVIEW` repinado al checkout `bb2a050` y recibo 52850980960/52850981047; blobs rezagados alineados: `uni_receipts.py` `0f50710f4a635f4ad6eec58ff500d50670b25daf`, `test_stem_uni_receipts.py` `fde7ed188aafc4fa1f122eef0fe54b3f07233012`, `mm110_acceptance_receipts.py` `47f9512c910a18a2a6e2576759ad5bdab14b6f30`, `test_mm110_acceptance_receipts.py` `44e77937cb49f48dbe77ccd4121ce5ab0683119e`. Pruebas locales: `test_stem_implementation_audit.py` 81 OK (nueva negativa de recibo obsoleto), `test_stem_uni_receipts.py` 11 OK. STEM-09 pasa de PARCIAL a IMPLEMENTADO en alcance técnico revisado. Errata del mensaje del commit `bb2a050`: cita el navegador 18278298518; el artefacto real es 18278298598.
- Implementación IMPLEMENTADO, vigencia IMPLEMENTADO en alcance técnico revisado; contrato uniforme REVIEW_REQUIRED; producto sin adjudicar. Punteros `repo_head_sha` y `qa_ci_verified_sha` = `bb2a050`. Decisión 7.11 UNI sin fuente localizada, REVIEW. Residuales H-14, H-16 y H-17 abiertos. SAC MEASURE_AND_CONTINUE sin ventana comparable; sin PASS, REUSE, despacho ni publicación. Consolidado pendiente por su coordinador.

## Verificación del registro · 2026-12-30T23:00Z · STEM-09

- Consumidor `curriculum/mm110@1bfb116acde275de74ac09c4882a64ee753ed6cf`; [contratos 52854922856](https://github.com/c2melendez/Academia_Play/actions/runs/52854922856) SUCCESS, `mm110-contract-receipt` 18283823243 digest `sha256:36ad0933d374670fd5ee9275383db1594ded3b0887dc749bedaf898f6d4f997c`, 1349 pruebas OK; navegador 52854922678 y PostgreSQL 52854922700 SUCCESS. [Auditor 18284928231](https://github.com/c2melendez/Academia_Play/actions/runs/52854922856/artifacts/18284928231) digest `sha256:4141ae0168a4623e7160b35172137e7fd9451b1443092c807b8a0538405edd69`, `errors={}`, head `1bfb116`: 15 celdas UNI en IMPLEMENTADO (alcance técnico revisado), matriz 75 con 58 PARCIAL y 2 PENDIENTE.
- [Recibo 18284662184](https://github.com/c2melendez/Academia_Play/actions/runs/52854922856/artifacts/18284662184) digest `sha256:eb7baa9c203225d91b86ebe6f09e8c29e27150ae16d1eef288981bb45acca3ac`: `OBSERVED`, checkout `bb2a050`, provenance 52850980960/52850981047, 10/10 módulos; coincide con los pins de la clausura revisada. Punteros `repo_head_sha` y `qa_ci_verified_sha` se conservan en `bb2a050`. Sin PASS, REUSE ni publicación; consolidado pendiente por su coordinador.
