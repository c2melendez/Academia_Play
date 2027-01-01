# STEM-10 · Regresión por impacto · UNI MM-110

<!-- stem-sync:v1 -->
## Sincronización documental · UN-10

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) · 2026-12-24T01:10:18.672433+00:00 · artefacto 17724688023
- Implementación en ese corte · PARCIAL · vigencia · PARCIAL
- SHA observado del coordinador · `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) · Curso unah-mm110 · referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local · `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acción del informe · Mantener selección por impacto ante fuentes, prerrequisitos y recursos comunes

Lectura documental. Contrastar con la revisión actual. No otorga aceptación, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->

## Revalidación de blob · 29 dic 2026

- `mm110_closure_inventory.py`: blob revalidado de `acc91be…` a `b3cc0ea…` en `UNI_EXTENDED_REVIEW` (STEM-10), mismo cambio material que STEM-04 (`platform_scope_decision` + `TEST_END`→`TEST_START`), verificado por `test_mm110_closure_inventory.py` 17 passed.
- La revisión extendida se reconcilió al recibo vigente (checkout `25d4c62`, run `52440603430`, artifact `18111516803`); el blob rezagado `mm110_acceptance_receipts.py` se alineó a `4380f0b…`. Celda permanece `PARCIAL`. No se concede PASS ni REUSE.


## Continuidad UNI · 2026-12-30 · STEM-10

- Autoridad STEM v2.2 y UNI v6.1. Coordinador `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f` y consumidor integrado `curriculum/mm110@22f29f3c828d1e98e9cb52dc85f2cdba77bf1c2d`. Auditor transversal `implementation_audit.py` en main y lector de recibos `uni_receipts.py` en curriculum.
- [Recibo anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52665594438) sobre curriculum `383e900a2c9963684ea3e790d308946a4bac0891`: implementación PARCIAL, vigencia PARCIAL. Este estado pertenece al corte anterior. El SHA integrado cambia adaptadores de evidencia STEM-05 y sus pruebas. Revisar el impacto específico antes de trasladar vigencia.
- [PR 386](https://github.com/c2melendez/Academia_Play/pull/386), [contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52675587770) job 163016979794, artefacto 18210796722 digest `sha256:d7cc3653d8cf0ec86bef5afce2d59b10d6daf51911afc6b185d3aebc00100749`, checkout de integración `6e60e2a75da658aa579343645070a88d5adb62d2`, 1341 pruebas OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52675587935) job 163016981118. El checkout provisional no acredita el SHA integrado. [Contratos del push integrado](https://github.com/c2melendez/Academia_Play/actions/runs/52677871295) job 163024519276, artefacto 18212051160 digest `sha256:038d63d4f328dbe67d290d6c350a788b08fc7ec389f319daf4ff7f77cf8c0ba7`, 1341 pruebas OK; [navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52677871215) job 163024518755, artefacto 18209584591 digest `sha256:f37b803168ffbcacf6b58f9f43dcd519238f2c6814299d45b7088395b92fd91a`, 324 pruebas OK. Ambos checkout exacto 22f29f3c.
- Decisión 7.11 UNI sin fuente localizada, REVIEW. Acción anterior del mecanismo: Mantener selección por impacto ante fuentes, prerrequisitos y recursos comunes. Revalidar únicamente fuentes y dependencias afectadas. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por coordinador.
- Huellas del corte anterior en QA 52677292185, job 163022610539, artefacto 18210667304 digest `sha256:622d50529115a0b1a7dc7138d399a3d83a892b8e7ef43d916dc4db9450924e1b`. Mapa observado de 3 blobs Git, SHA-256 JSON canónico `3697748316041b56c7d99e17157aefd9e835905c2b49b2d196af97e96b06db3b`; grafo NOT_ADAPTED, límite completo no acreditado. Consultar rutas y blobs del recibo antes de reutilizar.


## Corte integrado UNI · 2026-12-30 · STEM-10

- Consumidor `curriculum/mm110@aa1b00487251dde3c430080271fa2f355b252e0f`; coordinador observado `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f`. Autoridad STEM v2.2 y UNI v6.1. [Contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52682958447) job 163041236675, artefacto 18214105058 digest `sha256:a14b4d99d46ba4066bf662cdf7bea0ae85819810dd92d4ca83493bcba1335460`, 1342 OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52682958407) job 163041236455, artefacto 18213266452 digest `sha256:0abf653b47b9db7296ef47f997e2ffe14c0ddc37c45c68ec92a0e692721511a8`, 324 OK. Auditor transversal en main y lector uni_receipts.py en curriculum.
- El cambio desde el corte anterior afecta el lector de huellas STEM-05 y su prueba. Conservar decisiones históricas; revisar vigencia por dependencia. Decisión 7.11 UNI sin fuente localizada, REVIEW. SAC MEASURE_AND_CONTINUE sin ventana comparable. Producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección externa pendiente por el coordinador.


## Vigencia observada UNI · 2026-12-30 · STEM-10

- Coordinación `main@5429463516fdc7c2d1dbd9d61b702cce4b8625db`, consumidor `curriculum/mm110@95beb7360892f091ccb6226414515753d1a4b8bb`. Autoridad STEM v2.2 y UNI v6.1. [QA integrada](https://github.com/c2melendez/Academia_Play/actions/runs/52689779250) job 163063525588, artefacto 18214669032 digest `sha256:4f09deb445d99267d30744688c841d399559472cbcc0ffd0f98e4604c2343d96`.
- Implementación PARCIAL, vigencia PARCIAL, contrato uniforme REVIEW_REQUIRED. Alcance Regresión por impacto. Consultar huellas y dependencias del recibo antes de reutilizar. Acción previa Mantener selección por impacto ante fuentes, prerrequisitos y recursos comunes. Decisión 7.11 UNI sin fuente localizada, REVIEW.
- Producto sin adjudicar. Sin PASS, REUSE ni publicación. SAC MEASURE_AND_CONTINUE por falta de ventana comparable. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.

## Reconciliación de revisiones UNI · 2026-12-30T22:45Z · STEM-10

- Consumidor `curriculum/mm110@bb2a050`, coordinador `main@0674405`. [Contratos 52850980960](https://github.com/c2melendez/Academia_Play/actions/runs/52850980960) SUCCESS, 1349 pruebas OK, artefacto `mm110-contract-receipt` 18282977721 digest `sha256:c5ec529259ba40101bf4087bd5c4a5dbb9057bdf500d70fa5447eca1adb6e891`; navegador 52850981047 y PostgreSQL 52850980979 SUCCESS.
- `UNI_EXTENDED_REVIEW` repinado al checkout `bb2a050` y recibo 52850980960; blobs rezagados `mm110_closure_inventory.py` `79d14c6192ad9ee3169c331a1e6c635984a69049` y `test_mm110_closure_inventory.py` `074af1970f8a33a1a7ddd7b1476cb03fa6d8e95d` alineados. [Auditor 18282073274](https://github.com/c2melendez/Academia_Play/actions/runs/52850980960/artifacts/18282073274) digest `sha256:7f24af2696d3a82a4dd4b95af9a56ef93f71645c0bf8dfd33e6bea0d0e0306f3`, `errors={}`: STEM-10 pasa de PARCIAL a IMPLEMENTADO en alcance técnico revisado.
- Implementación IMPLEMENTADO, vigencia IMPLEMENTADO en alcance técnico revisado; contrato uniforme REVIEW_REQUIRED; producto sin adjudicar. Decisión 7.11 UNI sin fuente localizada, REVIEW. Sin PASS, REUSE ni publicación. Consolidado pendiente por su coordinador.

## Verificación STEM-10 · 2026-12-31T04:30Z · UNI

- Mecanismo STEM-10 (Regresión por impacto). Código `mm110_closure_inventory.py` (`impact_selection`, `execution_selection`) sin cambios desde `bb2a050`; pruebas locales: `test_mm110_closure_inventory.py` 27 passed (43 subtests), `test_stem_implementation_audit.py` 81 passed, `test_stem_uni_receipts.py` 11 passed. Consumidor `curriculum/mm110@b7131a6`; coordinador observado `main@06744050734d36cf5686c9d014a51f009f4ceacf`. Residuales H-14, H-16, H-17 abiertos.
- Revalidación por impacto: `impact_selection` propaga cambios materiales por referencias de fuente y prerrequisitos de módulo; ediciones inertes no seleccionan; alcance desconocido cae al conjunto completo de módulos. `execution_selection` deriva suites contracts/browser por módulo afectado. Autoridad DIAGNOSTIC_ONLY_NO_GATE_PROMOTION; no autoriza saltar gates ni certificar contenido.
- Implementación IMPLEMENTADO en alcance técnico revisado; vigencia IMPLEMENTADO en alcance técnico revisado; contrato uniforme REVIEW_REQUIRED; producto sin adjudicar. Sin PASS, REUSE, despacho ni publicación. Consolidado pendiente por su coordinador.


## Revisión por celda H-25 · 2027-01-01T04:45Z · UNI

- `STEM-10` (Regresión por impacto) en el coordinador: revisión por celda integrada en [PR #424](https://github.com/c2melendez/Academia_Play/pull/424) (`main@07fdb1ce48718ea72a85ea76d041cdd09d97cd3b`) contra el recibo exacto de esta rama [contratos 53077001035](https://github.com/c2melendez/Academia_Play/actions/runs/53077001035), artifact `mm110-contract-receipt` `18376618450`, digest `sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c`, 1516/1516 OK, checkout `curriculum/mm110@3cfbe3ff85795bfda1677f3506905eeaa901b604`. `mm110_closure_inventory.py` `79d14c61…` y prueba `074af197…`; `module_tests` 27.
- E1 [QA de main 53089672970](https://github.com/c2melendez/Academia_Play/actions/runs/53089672970) SUCCESS, artefacto `stem-implementation-audit` `18382231034` (`sha256:e83e268b2b4a7f61b5edd4ea87536013334bac0af07863b82ee9fcb6e994a755`), `errors={}`, 75 pares; UNI `INTEROPERABILITY_VERIFIED`, reconciliación `MATCHED`.
- Estado observado de la celda: `IMPLEMENTADO`; vigencia `REVALIDACIÓN PENDIENTE (LEGACY_CLOSURE_REQUIRES_NATIVE_ADAPTER)`. El auditor local de esta rama no cambia y no adjudica la matriz. H-14 causalidad general abierta; H-16 `ACLARADA`; H-17 `CERRADA_SUPERSEDED`. Sin PASS, REUSE, despacho ni publicación.
