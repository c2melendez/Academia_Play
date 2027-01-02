# STEM-05 — prevalidación en sombra
Usar `python sistema-maestro/stem/frontend_evidence.py`. Captura de cuatro jobs de los PR STEM-04, con extractos estrictamente seleccionados de los logs y workflows congelados. Distingue head_sha de Actions del checkout real observado en git, registra imagen, versión, Node, npm, hash de lockfile, fases, resultados y controles exclusivos. No presume que el SHA de PR es el checkout. Diferencia observable: RUN; coincidencia observable: REVIEW, nunca REUSE. No se cancela ni modifica ningún gate. Para pasar a reutilización operativa se requiere evidencia completa verificable, igualdad de insumos efectivos y criterios, artefactos y política de invalidación, además de una integración que preserve checks exclusivos. El snapshot histórico no es autorización de despacho ni evidencia de producción.

## Corte de continuidad · 2027-01-01T08:26Z · UN-05

- Coordinador `main@4edf89f674b26a2af7baefa0eb22751ed2613b47`; consumidor `curriculum/mm110@350c19849954935868920acf330b7dc45e060cfd`.
- E1 local: `python sistema-maestro/stem/implementation_audit.py` exit 0; JSON `/tmp/stem-audit.json` con `errors={}` y 75 pares; `policy_sentinel.py` exit 0 sobre 76 archivos, 94 hallazgos heurísticos conservados como REVIEW y sin reparación aplicada.
- Estado observado UN-05: IMPLEMENTADO; vigencia REVALIDACIÓN PENDIENTE. Cambio respecto del corte anterior: avance neto cero; la ejecución actual confirmó la identidad de rama/SHA y dejó pendiente la proyección externa.
- Dependencias contrastadas: continuidad, auditor, recibo UNI, fichas y SHAs coordinador/consumidor. No se acreditó PASS, REUSE, publicación ni despacho.
- Bloqueos: proyección `desafio-gramatical/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html` pendiente; PR 385 y 384 abiertas pero atrás de los HEAD observados. Próxima acción: conservar el corte y completar únicamente cambios afectados por recibos vigentes.

## Reconciliación integrada · 2027-01-01T17:26Z · UN-05

- Coordinador integrado `main@cd15c0acd980d4c34896739afff1150c3d3c598e`; consumidor integrado `curriculum/mm110@ed43668a84b3883aaf052da4954b891ba2a7415f`.
- PR #427 integrada en main y PR #428 integrada en curriculum/mm110 mediante squash; ambas eran registros de continuidad.
- Auditor previo: 75 pares, 15 celdas UNI observadas; vigencia sin cambio respecto del corte 08:26Z.
- Cambio respecto del corte anterior: avance neto 0; nuevos SHAs son integración documental y no reabren mecanismos.
- Sin PASS, REUSE, despacho, publicación o despliegue. Consolidado externo pendiente de proyección.

## Discrepancia H-27 · 2027-01-01T17:28Z · UN-05

- Auditor exacto con main `cd15c0a` y consumidor `ed43668`: STEM-05 queda PARCIAL, junto con STEM-01/06/07.
- Corte previo 08:26Z reportó 15 celdas UNI IMPLEMENTADO; el corte 17:28Z reporta 11 en el árbol integrado actual.
- Evidencia: auditor `/tmp/stem-audit-final.json`, `errors={}`, 75 pares. No se atribuye regresión pedagógica ni PASS.
- Consolidado externo observado solo con curriculum `350c198`; no verifica cd15c0a ni ed43668.
- Estado nativo de la causa: DETECTADA, recomendación ABIERTA. Próxima acción: recuperar PR #429, su Contracts y ejecutar únicamente las obligaciones afectadas por los nuevos HEADs.

## Revalidación exacta H-27 · 2027-01-01T18:02Z · UN-05

- Coordinador `main@cd15c0acd980d4c34896739afff1150c3d3c598e`; consumidor `curriculum/mm110@e0bb3cd72d55c5dd4606647bf0508d26adc2f480`.
- Auditor local exacto: 75 pares; matriz UNI 3 IMPLEMENTADO, 69 PARCIAL/PENDIENTE/NO_VERIFICADO.
- Cambio observado desde el corte 17:28Z: la implementación UNI cayó de 12 a 3 celdas. Es discrepancia de auditor/recibo, no PASS de producto ni regresión pedagógica demostrada.
- Runs post-merge equivalentes: contract 53177165276, PostgreSQL 53177165202 y browser 53177165135 sobre e0bb3cd; no relanzar.
- Próxima acción: mantener H-27 DETECTADA/ABIERTA, recuperar pruebas completas y corregir solo el instrumento/recepción responsable.

## H-27 corregida y verificada en alcance · 2027-01-02T04:55Z · UN-05

- Causa: no hubo regresión. Los sucesores de registro `3cfbe3f..e0bb3cd` de `curriculum/mm110` siguieron dos convenciones de escritor: notas al principio y al final de la continuidad, prefijo «Corte STEM UNI», y secciones de STEM-05 insertadas sobre la política. La equivalencia de solo registro falló cerrada y STEM-01/06/07 bajaron a PARCIAL.
- La lectura «de 12 a 3» de la sección anterior procede del recibo 18415068132, generado con la CI exacta del consumidor aún en curso (`CURRENT_RUN_PENDING`); la [CI de este PR](https://github.com/c2melendez/Academia_Play/actions/runs/53179069317) ya mostraba 12 implementadas y 3 PARCIAL.
- Corrección [PR #431](https://github.com/c2melendez/Academia_Play/pull/431), integrada como `main@f5f7a318cc33eba58002da0a0383a8314061ba0c`: notas STEM antes y/o después del bloque anterior intacto, prefijo `Corte STEM UNI`, y un solo bloque de secciones completas fuera de `stem-sync:v1`; negativos conservados. 718 pruebas OK, `doc_lint` PASS.
- E1: [QA main 53249794520](https://github.com/c2melendez/Academia_Play/actions/runs/53249794520) job 164904194249, artefacto 18446630951 `sha256:4d2b93cb…`, 75 pares, consumidor `e0bb3cd`: 15 celdas UNI IMPLEMENTADO; vigentes 01/06/07; 02–05 y 08–15 con REVALIDACIÓN PENDIENTE (`LEGACY_CLOSURE_REQUIRES_NATIVE_ADAPTER`). `errors` trae solo `SIM_HEAD` (otro consumidor).
- Registro curricular `039fd30`. Estado de H-27: causa identificada, corrección integrada, verificada en alcance. Consolidado `desafio-gramatical` pendiente (muestra `ed43668`). Sin PASS, REUSE, despacho ni publicación.

## Evolución aprobada 2026-12-14
Extender observadores, planificadores e índices existentes conforme [VIGENCIA-STEM-001](v2.2/PROMPT_MAESTRO.md) y [corte](CORTE_2026-12-14.md). Dos dimensiones de implementación y vigencia; grafo transitivo, baseline y HEAD separados, recibo auténtico y autoridad, CAS, invalidación selectiva y pruebas de transiciones iguales para los cinco repositorios. No emitir REUSE ni nuevos estados en enums anteriores sin migración probada. Política aprobada, mecanismo pendiente de integración y validación.

## Primer corte ejecutable VIGENCIA-STEM-001 (2026-12-14)
El núcleo `closure_vigence.py` amplía el artefacto existente `stem-implementation-audit.json`: estado legacy intacto, dimensión `vigence` por celda, `priority_selection.vigence_review` sin permiso de despacho y contadores separados. Baseline histórico autenticado: run 49342449249, job 151841171626, artifact 16784303847, digest sha256:5f3509344b73dea4249c06fce36637aac6bc12e85737141f1405668d207ed737; tres cierres exactos, sin adjudicar PAA04 por anticipado. El núcleo recupera únicamente artefactos main auténticos de productor compatible y ascendiente; conserva pines históricos en Git sin segundo ledger. Conservar cierre previo como hecho histórico aunque falte evidencia actual. Contrato uniforme y transición por alcance probados para los cinco miembros; adaptadores reales existentes STEM-01/02/04. La equivalencia requiere grafo transitivo completo y recibo vivo; un fallo genérico no demuestra regresión. Las huellas parciales reales son diagnóstico, no autorización. Pendientes: completar adaptadores nativos de grafo y regresión por obligación, consumo de estados por planificadores locales, continuidad durable de futuros cierres más allá de retención/actualización de productor, y migración de lectores/contadores según §10. No declara STEM-05 implementado ni autoriza REUSE, PASS de producto, despliegue o campaña. No cambiar contratos ni gates locales.

El auditor ejecuta también la evaluación del contrato común por cada celda (`vigence.common_contract`): obligaciones verificadas con identidad de evidencia, N/A justificado solo si procede, requisitos pendientes y numerador separado `uniform_contract_verified`. Una revisión nativa legacy vigente no equivale a satisfacer todas las obligaciones v2.2. Mientras falten adaptadores completos de impacto/continuidad, el contrato uniforme permanece REVIEW_REQUIRED; sin alterar la decisión histórica ni los gates.

## Segundo corte: grafo de dependencias Git de ADM (2026-12-14)
Se incorpora al mismo artefacto `vigence.tracked_dependency_graph` para STEM-01/04 de Play y PAA. Usa la revisión aceptada y HEAD observado por separado; recupera árbol Git histórico autenticando commit, árbol, completitud y ausencia de gitlinks no resueltos, deduplica únicamente por repositorio/SHA. Raíz de obligación, grupos y hojas de contenido: autoridad local/coordinadora, continuidad/licencia, runner, workflow, testigos, toolchain, consumidores build y criterio de adjudicación. Para M0 el resto de archivos Git se conserva como huella de inventario residual (relevancia no clasificada). Distingue ausencia demostrada de árbol no disponible y ruta afectada por cambio. `TRACKED_CHANGE`, `UNCLASSIFIED_TRACKED_CHANGE_REVIEW`, `NO_TRACKED_CHANGE_OBSERVED` y `FIRST_NATIVE_TRACKED_BASELINE` son diagnósticos del límite Git, no estados de aceptación ni equivalencia completa. Grupos afectados se exponen en la cola existente sin despacho. Otros alcances quedan NOT_ADAPTED. Faltan identidad de entorno, acciones/insumos externos, recibo vivo, metadatos de autoridad, adaptadores de regresión y continuidad durable; no cambia `classify`, el contrato uniforme ni REUSE. No se declaran cierres nuevos por este corte.

## Tercer corte: autenticación del recibo durable y contexto de ejecución (2026-12-14)
El lector `recover_durable_checkpoint` autentica el blob de continuidad de la revisión portadora y su último evento: proveedor, workflow, intento, job, pasos, checkout real, artefacto no expirado, finalización exacta del upload, ZIP, hash del JSON crudo y proyección de las cuatro celdas/grafos/recibos. Un PR solo puede recuperar la observación histórica del origen explícitamente revisado (checkout, padres y árbol exactos); jamás se adopta como historia main, aun si su checkpoint termina en main. Un recibo main requiere fuente main ascendiente, productor compatible y portador integrado; entonces puede recuperar historia en la misma máquina de estados cuando no se recuperó el artefacto main anterior. No confunde el puntero PR mutable con su checkout real. Error, expiración o productor no revisado permanecen REVIEW. Se conserva la autoridad legacy y el requisito de recibo vivo, grafo completo y revisión local para cualquier REUSE. Los observadores M0 de Play/PAA y el checkpoint extraen del log autenticado versiones de runner, imagen, acciones resueltas, Node/npm/Bun o Python según aplique; valores ausentes o ambiguos se marcan parciales. No se guardan secretos ni logs crudos, ni se infiere entorno efectivo de todos los comandos o igualdad completa de insumos externos. No hay gate, workflow, ledger ni despliegue nuevo. Pendientes: integración en main, comprobación de vigencia integral del entorno, retención/compatibilidad entre productores revisados, regresión material y consumo local.

## Lectura coordinadora del recibo UNI · 2026-12-31T07:20Z · STEM-05

- Coordinador `main@7f0967d` ([PR #415](https://github.com/c2melendez/Academia_Play/pull/415)); consumidor `curriculum/mm110@c20d1eb` (registro de solo fichas y continuidad sobre `5edb6be`). [QA main 52919370363](https://github.com/c2melendez/Academia_Play/actions/runs/52919370363), artefacto 18310968690 `sha256:ee209051…`, `errors={}`, 75 pares.
- H-03 UNI verificado en alcance: el coordinador importa `stem-uni-receipts` de la ejecución push exacta del consumidor y lo valida con el lector existente; no hay ledger ni lector nuevo. UNI STEM-01, 05 y 07 pasan a IMPLEMENTADO (01, 06, 07 vigentes); 05 con REVALIDACIÓN PENDIENTE (grafo de dependencias incompleto). H-25: STEM-04 y 09–11, 13–15 requieren revisión del coordinador por celda. Sin PASS, REUSE, despacho ni publicación. Consolidado externo pendiente.

## Procedencia en vivo del recibo UNI · 2026-12-31T07:55Z · STEM-05

- H-26 UNI corregido ([PR #417](https://github.com/c2melendez/Academia_Play/pull/417), main `b4c2aa5`): el coordinador lee en vivo las ejecuciones que respaldan el recibo `stem-uni-receipts` en lugar de repinar cada checkpoint; manifiesto e inventario de laboratorio siguen fijados. [QA main 52923823947](https://github.com/c2melendez/Academia_Play/actions/runs/52923823947), artefacto 18313411182, `errors={}`, 75 pares, consumidor `c20d1eb`: UNI 01/06/07 vigentes; 02/03/05/08/12 revalidación pendiente; 04 NO_VERIFICADO; 09–11 y 13–15 PARCIAL (H-25). Registro curricular `0938542` (contratos 52924316688 SUCCESS). Consolidado externo pendiente. Sin PASS, REUSE, despacho ni publicación.
