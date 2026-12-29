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


## 2. Corte de continuidad — 2026-12-29T19:08Z

- **Mecanismo/consumidor:** STEM-05 · UNI · `curriculum/mm110` · checkout observado `4c3a471c6f70f3bda7f5fe40903f365603219127`. Estado de implementación: PARCIAL; vigencia de evidencia: requiere relectura; aceptación: no adjudicada.
- **Evidencia:** contract QA `52588124133` (1329/1329), Chromium QA `52588124223` y PostgreSQL QA `52588124272` terminaron SUCCESS. El lector `uni_receipts.py` produjo `stem-uni-receipts` artifact `18174780827` con estado OBSERVED para el checkpoint anterior `9c65c9d4`; no demuestra todavía el recibo del checkout `4c3a`.
- **Discrepancia H-18 (`DETECTADA`; recomendación `ABIERTA`; vigencia `REVALIDACIÓN_PENDIENTE`):** el JSON actual de `uni_receipts.py` no declara `schema_version=stem-uni-receipts/v2` ni contiene `dependency_fingerprints` por familia. El recibo v1 no expone versión contractual ni huellas transitivas por familia; el cierre anterior no exigía una comparación de dependencias. No es una diferencia de forma de los campos de laboratorio, sino una capacidad ausente del contrato de recibo. PR #385 incorpora un guard fail-closed: v1, grafo incompleto o ausencia de baseline/HEAD/candidate permanecen REVIEW_REQUIRED.
- **Cobertura existente reutilizable:** `mm110_closure_inventory.py` ya construye paquetes de revisión para 67 familias con fuentes, módulo, prerrequisitos, rutas, oráculos, componentes diagnósticos, escenarios y enlaces de apoyo. Todavía no emite huellas transitivas por criterio que enlacen contrato, oráculo, fixture, componente y entorno con sus blobs.
- **Corrección candidata:** ampliar los instrumentos existentes `mm110_closure_inventory.py`, `mm110_acceptance_receipts.py` y `uni_receipts.py`; no crear ledger paralelo. El recibo debe separar diseño aprobado, último checkpoint verificado, HEAD y candidate, calcular fingerprint por familia y propagar invalidación solo a dependencias demostradas. Un nodo ausente debe forzar impacto UNKNOWN y cobertura amplia.
- **Pruebas requeridas:** cambio de oráculo/fixture pertinente invalida familia y descendientes; cambio ajeno conserva familias independientes demostradas; contrato/esquema incompatible se rechaza; dependencia ausente fuerza UNKNOWN; entorno compartido alterado invalida el alcance que lo consume; conservar DONE_LOCAL y decisiones curriculares sin convertirlas en PASS.
- **H-19 · `UNI_RECEIPT_REVIEW` indefinido en coordinador (causa `DETECTADA`; recomendación `CORREGIDA_CANDIDATA`; vigencia `REVALIDACIÓN_PENDIENTE`):** `main/sistema-maestro/stem/implementation_audit.py` referencia una constante no definida dentro de `reviewed_uni_receipt_closure`. Un recibo v2 completo podría alcanzar esa referencia y producir NameError. PR #384, head `13ec9ca92a67804ea76966be5ac0c84f73ce365a`, añade guard v2 y captura fail-closed; run `52594726953` SUCCESS, artifact `18175664055` (digest `sha256:df3e88cf0f0412411f8cae4bb39f5735342f9b788db57dfff8685ed8773c4f78`), salida `errors=[]` y STEM-05 permanece PARCIAL/REVIEW_REQUIRED por recibo v1. La corrección es candidata, no está integrada en `main`. Próxima acción: sustituir la referencia estática por el recibo nativo revisado o introducir un pin exacto solo tras disponer del mapa v2; mantener REVIEW_REQUIRED mientras tanto.
- **Próxima acción:** implementar el mapa en los productores/lectores nativos existentes, emitir recibo v2 en el consumidor, validar positivos/negativos y actualizar la revisión del auditor solo con evidencia E1 exacta. Hasta entonces STEM-05 permanece PARCIAL y bloquea los mecanismos dependientes; no se concede REUSE.
