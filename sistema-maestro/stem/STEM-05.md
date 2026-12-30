# STEM-05 — prevalidación en sombra
Usar `python sistema-maestro/stem/frontend_evidence.py`. Captura de cuatro jobs de los PR STEM-04, con extractos estrictamente seleccionados de los logs y workflows congelados. Distingue head_sha de Actions del checkout real observado en git, registra imagen, versión, Node, npm, hash de lockfile, fases, resultados y controles exclusivos. No presume que el SHA de PR es el checkout. Diferencia observable: RUN; coincidencia observable: REVIEW, nunca REUSE. No se cancela ni modifica ningún gate. Para pasar a reutilización operativa se requiere evidencia completa verificable, igualdad de insumos efectivos y criterios, artefactos y política de invalidación, además de una integración que preserve checks exclusivos. El snapshot histórico no es autorización de despacho ni evidencia de producción.

<!-- stem-sync:v1 -->
## Sincronización documental · UN-05

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) · 2026-12-24T01:10:18.672433+00:00 · artefacto 17724688023
- Implementación en ese corte · PARCIAL · vigencia · PARCIAL
- SHA observado del coordinador · `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) · Curso unah-mm110 · referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local · `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acción del informe · Validar equivalencia e invalidación, completar cobertura de criterio curricular

Lectura documental. Contrastar con la revisión actual. No otorga aceptación, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->


## Continuidad UNI · 2026-12-30 · STEM-05

- Autoridad STEM v2.2 y UNI v6.1. Coordinador `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f` y consumidor integrado `curriculum/mm110@22f29f3c828d1e98e9cb52dc85f2cdba77bf1c2d`. Auditor transversal `implementation_audit.py` en main y lector de recibos `uni_receipts.py` en curriculum.
- [Recibo anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52665594438) sobre curriculum `383e900a2c9963684ea3e790d308946a4bac0891`: implementación PARCIAL, vigencia PARCIAL. Este estado pertenece al corte anterior. El SHA integrado cambia adaptadores de evidencia STEM-05 y sus pruebas. Revisar el impacto específico antes de trasladar vigencia.
- [PR 386](https://github.com/c2melendez/Academia_Play/pull/386), [contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52675587770) job 163016979794, artefacto 18210796722 digest `sha256:d7cc3653d8cf0ec86bef5afce2d59b10d6daf51911afc6b185d3aebc00100749`, checkout de integración `6e60e2a75da658aa579343645070a88d5adb62d2`, 1341 pruebas OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52675587935) job 163016981118. El checkout provisional no acredita el SHA integrado. [Contratos del push integrado](https://github.com/c2melendez/Academia_Play/actions/runs/52677871295) job 163024519276, artefacto 18212051160 digest `sha256:038d63d4f328dbe67d290d6c350a788b08fc7ec389f319daf4ff7f77cf8c0ba7`, 1341 pruebas OK; [navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52677871215) job 163024518755, artefacto 18209584591 digest `sha256:f37b803168ffbcacf6b58f9f43dcd519238f2c6814299d45b7088395b92fd91a`, 324 pruebas OK. Ambos checkout exacto 22f29f3c.
- Decisión 7.11 UNI sin fuente localizada, REVIEW. Acción anterior del mecanismo: Validar equivalencia e invalidación, completar cobertura de criterio curricular. Revalidar únicamente fuentes y dependencias afectadas. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por coordinador.
- Corrección INTEGRADA en PR 386 para huellas por familia, dependencias y comparación de impacto. El fallo anterior de proyección de contenido y de inventario de pruebas se corrigió en el candidato; pruebas positivas y negativas ejecutadas en el checkout provisional. Verificado el recibo integrado 22f29f3c y sus pruebas de comparación y rechazo. El mapa contiene 67 familias, 63 completas y 4 incompletas por diagnostic_components (F15, F30, F41, F64); graph_complete=false. Huella compartida `9e46d6025e09b4486f5849c8f42c8d654f8ea79eda1c3aac85e2d0f8909f5250`. Mantener PARCIAL y revalidar criterios y entorno pendientes.
- Huellas del corte anterior en QA 52677292185, job 163022610539, artefacto 18210667304 digest `sha256:622d50529115a0b1a7dc7138d399a3d83a892b8e7ef43d916dc4db9450924e1b`. Mapa observado de 3 blobs Git, SHA-256 JSON canónico `0d6ab3bf0c151c2a22bd57303b8cfdf4d9f6f338c3b4b4ac176ba41841ec67b9`; grafo NOT_ADAPTED, límite completo no acreditado. Consultar rutas y blobs del recibo antes de reutilizar.


## Corte integrado UNI · 2026-12-30 · STEM-05

- Consumidor `curriculum/mm110@aa1b00487251dde3c430080271fa2f355b252e0f`; coordinador observado `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f`. Autoridad STEM v2.2 y UNI v6.1. [Contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52682958447) job 163041236675, artefacto 18214105058 digest `sha256:a14b4d99d46ba4066bf662cdf7bea0ae85819810dd92d4ca83493bcba1335460`, 1342 OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52682958407) job 163041236455, artefacto 18213266452 digest `sha256:0abf653b47b9db7296ef47f997e2ffe14c0ddc37c45c68ec92a0e692721511a8`, 324 OK. Auditor transversal en main y lector uni_receipts.py en curriculum.
- El cambio desde el corte anterior afecta el lector de huellas STEM-05 y su prueba. Conservar decisiones históricas; revisar vigencia por dependencia. Decisión 7.11 UNI sin fuente localizada, REVIEW. SAC MEASURE_AND_CONTINUE sin ventana comparable. Producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección externa pendiente por el coordinador.
- [PR 397](https://github.com/c2melendez/Academia_Play/pull/397) integra el vínculo por familia, oráculo y sondas. El recibo observa 67 familias enlazadas, graph_complete=true para el grafo nativo, huella compartida `73ea02fc59d6f3f47f9d451fc7e3861f4c3e61d0121b3bf13c7a3d3e5f4587cd`. La comparación requiere baseline compatible y revisión de entorno; mantener PARCIAL hasta verificar el alcance completo.


## Vigencia observada UNI · 2026-12-30 · STEM-05

- Coordinación `main@5429463516fdc7c2d1dbd9d61b702cce4b8625db`, consumidor `curriculum/mm110@95beb7360892f091ccb6226414515753d1a4b8bb`. Autoridad STEM v2.2 y UNI v6.1. [QA integrada](https://github.com/c2melendez/Academia_Play/actions/runs/52689779250) job 163063525588, artefacto 18214669032 digest `sha256:4f09deb445d99267d30744688c841d399559472cbcc0ffd0f98e4604c2343d96`.
- Implementación PARCIAL, vigencia PARCIAL, contrato uniforme REVIEW_REQUIRED. Alcance Evidencia incremental. Consultar huellas y dependencias del recibo antes de reutilizar. Acción previa Validar equivalencia e invalidación, completar cobertura de criterio curricular. Decisión 7.11 UNI sin fuente localizada, REVIEW.
- Producto sin adjudicar. Sin PASS, REUSE ni publicación. SAC MEASURE_AND_CONTINUE por falta de ventana comparable. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.


## Corrección candidata UNI · 2026-12-30 · STEM-05

- Autoridad STEM v2.2 y UNI v6.1. Coordinador observado `main@e01b93898716313ed643a284139199dacbaae12f`; consumidor de partida `curriculum/mm110@6a1d3861d4c29d97856fe640386e55a0f9d99f4f`. [QA anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52693516568) job 163075703967, artefacto 18217716050 digest `sha256:b4895aac7d3f3d66e40f3b9026af483c85d681a3a3df2c272512529a5100dbdd`.
- H-14 RECURRENTE en la comparación de alcance: un prerrequisito desconocido podía quedar sin invalidar, y un cambio de aristas con huella igual no se detectaba. Reproducción local: dos pruebas, tres fallos. Corrección candidata en `mm110_closure_inventory.compare_dependency_fingerprints`: validar ambos grafos, detectar cambios de aristas y entorno compartido, propagar por la unión de dependencias. Un destino de módulo desconocido produce UNKNOWN.
- Pruebas locales `python -m unittest discover -s sistema-maestro/tests -p test_mm110_closure_inventory.py` 27 OK y `test_stem_uni_receipts.py` 9 OK. Se comprobó el mapa real de 67 familias contra sí mismo, negativos de prerrequisito y módulo, cambio de aristas y entorno y propagación selectiva. La integración y E1 del checkout candidato siguen pendientes.
- Implementación PARCIAL, vigencia PARCIAL. El grafo observado no prueba por sí solo cobertura completa del entorno ni autorización REUSE. H-14 mantiene causalidad general DETECTADA. H-16 ABIERTA sin planificador UNI 7.11 localizado, REVIEW; H-17 DETECTADA para roles del PR 23. H-15 y H-20 VERIFICADA_EN_ALCANCE según recibos anteriores. Revalidar solo el comparador y sus consumidores tras integrar.
- Auditor transversal `implementation_audit.py` en main, lector curricular `uni_receipts.py`. SAC MEASURE_AND_CONTINUE sin ventana comparable. Sin adjudicación de producto, PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.
