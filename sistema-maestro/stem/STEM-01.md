# STEM-01 · Autoridad e interoperabilidad · UNI

**Corte de auditoría: 26 de diciembre de 2026**
Rama: `curriculum/mm110` · HEAD `bc40d8d19653aa15fe55b3115a9bdff660c4df7b`
Coordinador: `main` · HEAD `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
Autoridad: observación técnica únicamente. No concede PASS, REUSE, aceptación curricular ni publicación.

## 1. Instrumentos auditores UNI

| Instrumento | Ruta | Rama | SHA observado | Responsabilidad |
|---|---|---|---|---|
| `implementation_audit.py` | `sistema-maestro/stem/implementation_audit.py` | `curriculum/mm110` | `d850a509753c7ed06efb95679ed402118b9f2c55` | Auditor transversal: resuelve árboles, verifica contratos, observaciones nativas, perfiles y celdas STEM. |
| `implementation_audit.py` | `sistema-maestro/stem/implementation_audit.py` | `main` | `0b650034f8daed96b04509f084ac9d44262db65a` | Versión coordinadora (255 KB); incluye STEM-01..15, pilotos, publicación y productividad. |
| `uni_receipts.py` | `sistema-maestro/stem/uni_receipts.py` | `curriculum/mm110` | (ver checkout) | Lee recibos auténticos de push UNI; no reejecuta pruebas ni concede gates. |
| `stem_audit.py` | `.github/scripts/stem_audit.py` | `main` | `d0b71613bc9b1fe99499b11a055891fe60185482` | Auditoría horaria de actividad GitHub (commits, runs, PRs, comentarios). |
| `implementation_audit.py` | `.github/scripts/implementation_audit.py` | `desafio-gramatical` | (ver repo) | Auditor de Play/PAA; verifica recibos E1 y huellas E2. |

### Limitaciones conocidas

- `implementation_audit.py` no reconstruye por sí mismo el grafo transitivo de dependencias, la autoridad del consumidor ni la causalidad de cambios pertinentes/ajenos (H-02, ABIERTA).
- `uni_receipts.py` solo existe en `curriculum/mm110`, no en `main`.
- `stem_audit.py` solo existe en `main`, no en `curriculum/mm110`.
- El veredicto de actividad CI no es un dictamen STEM-01.

## 2. Fuentes de autoridad UNI

| Fuente | Ruta | Blob observado | Autoridad |
|---|---|---|---|
| Ejecutor UNI | `PROMPT_EJECUTOR_REPOSITORIO.md` | `0103869a6bfd5b0091a0ace0cc65ea27c1ee24f7` | Entrada del consumidor curricular. |
| Directiva STEM | `sistema-maestro/stem/DIRECTIVA.md` | `2febdafec6d3988d66997a341399711656bad6e0` | Directiva de autoridad STEM. |
| Planificador | `sistema-maestro/stem/pace.py` | `b1f1ab0c195d565b355eccb407c5b22665915333` | Planificador 7.11 de impacto. |
| Prompt Maestro STEM | `sistema-maestro/stem/PROMPT_MAESTRO_STEM.md` | `6023acff082de404bb2eedd234bea9c3b0c3f95a` | Prompt maestro coordinador. |
| Maestro coordinador | `sistema-maestro/PROMPT_MAESTRO.md` | `eae0d080764af03d3795071df7462c8cdb7fa386` | Autoridad coordinadora. |
| Constitución | `sistema-maestro/CONSTITUCION.md` | `5f5f6352b97dc269071190424a623dcb92c7342c` | Precedencia, permisos, invariantes. |
| Gates | `sistema-maestro/GATES.md` | `f246e41afddc9461d0887150cdb4db2a74262519` | Certificación. |
| Runbook | `sistema-maestro/RUNBOOK.md` | `48bdcc58e4989200eb5647fdd5cc3f378d671ef6` | Semántica de comandos. |

### Responsabilidades

- **Propietario**: decisiones curriculares, aceptación docente/empírica, autorización de publicación.
- **Coordinador (main)**: PROMPT_MAESTRO_STEM, contratos, perfiles canónicos, índice STEM.
- **Sistema Maestro (Academia_Play)**: continuidad, validadores, recibos, planificador 7.11.
- **Rama curricular (curriculum/mm110)**: consumidor UNI, implementación curricular, recibos nativos.
- **Consumidores**: Play, SIM, LITE, PLUS — cada uno con su propio alcance.

## 3. Contratos de interoperabilidad

### Revisión actual (STEM 2.2)

| Campo | Valor observado |
|---|---|
| Estado | `INTEROPERABILITY_VERIFIED` |
| Perfil | `STEM_22_UNI_SCOPED` |
| Autoridad | `STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS` |
| Revisión local | `bc40d8d19653aa15fe55b3115a9bdff660c4df7b` |
| Revisión coordinadora | `8c4c3ef0f56b98d03575b644506885c9c3356fc6` |
| `closure_authorized` | `false` |
| `product_pass` | `false` |
| `reuse_authorized` | `false` |

### Dependencias verificadas

| Dependencia | Blob coordinador | Blob consumidor | Estado |
|---|---|---|---|
| `PROMPT_MAESTRO_STEM.md` | `6023acff082de404bb2eedd234bea9c3b0c3f95a` | `6023acff082de404bb2eedd234bea9c3b0c3f95a` | `COMPATIBLE_CONTENT` |
| `pace.py` | `b1f1ab0c195d565b355eccb407c5b22665915333` | `b1f1ab0c195d565b355eccb407c5b22665915333` | `COMPATIBLE_CONTENT` |
| `DIRECTIVA.md` | `2febdafec6d3988d66997a341399711656bad6e0` | `2febdafec6d3988d66997a341399711656bad6e0` | `UNCHANGED_REVIEWED_BLOB` |

### Revisión histórica (UNI v6)

| Campo | Valor |
|---|---|
| Estado | `REVIEW_REQUIRED` |
| Razón | `canonical contract changed; review compatibility` |
| Dependencias cambiadas | `PROMPT_MAESTRO_STEM.md`, `pace.py` |
| Dependencias sin cambios | `DIRECTIVA.md` |

La revisión histórica requiere revalidación porque los blobs de `PROMPT_MAESTRO_STEM.md` y `pace.py` cambiaron respecto a la revisión anterior. La revisión actual (STEM 2.2) verifica compatibilidad. No se revoca la historia.

## 4. Interoperabilidad entre ramas

| Aspecto | `main` (coordinador) | `curriculum/mm110` (consumidor) |
|---|---|---|
| `implementation_audit.py` | Existe (255 KB) | Existe (125 KB) |
| `uni_receipts.py` | No existe | Existe |
| `stem_audit.py` | Existe | No existe |
| `STEM-01.md` | No existe | No existe (este documento) |

La interoperabilidad técnica se verifica mediante hashes de contratos y dependencias compartidas. La existencia de archivos con el mismo nombre no demuestra interoperabilidad funcional.

## 5. Hallazgos

### H-01 · Revisión histórica requiere revalidación
- **Estado**: `REVALIDACION_PENDIENTE`
- **Descripción**: La revisión UNI v6 anterior detectó cambios en `PROMPT_MAESTRO_STEM.md` y `pace.py` respecto a los blobs revisados. La revisión actual (STEM 2.2) verifica compatibilidad, pero la revisión histórica no se ha revalidado.
- **Impacto**: Los consumidores que dependen de la revisión histórica deben revalidarse.
- **Corrección**: La revisión actual (STEM 2.2) ya verifica compatibilidad. No se requiere corrección adicional.

### H-02 · Límites del instrumento auditor
- **Estado**: `CORREGIDA_CANDIDATA`
- **Descripción**: `implementation_audit.py` ahora reconstruye el grafo transitivo de dependencias UNI v6.1 (7 nodos) mediante `reconstruct_uni_transitive_deps()`. Verifica cada blob alcanzable, no solo los pins directos. La causalidad de cambios pertinentes/ajenos sigue sin reconstruirse (limitación residual).
- **Impacto**: REUSE selectivo sigue bloqueado hasta completar la causalidad de cambios.
- **Corrección implementada**: Función `reconstruct_uni_transitive_deps()` integrada en `review_uni_v6()`. Constantes `UNI_V6_TRANSITIVE_DEPS` y `UNI_V6_TRANSITIVE_BLOBS`. 4 pruebas de regresión añadidas. Commit: `47d1c1e`.
- **Revalidación**: El grafo detecta correctamente que RUNBOOK.md cambió respecto al baseline revisado.
- **Observación 2026-12-26**: SHA actual de `RUNBOOK.md` es `48bdcc58e4989200eb5647fdd5cc3f378d671ef6`; baseline revisado UNI v6 era `026fd8b16bc70dcc54f1f751dd965583a84a1cc7`. La ficha actualiza el blob observado. Revalidación del alcance RUNBOOK pendiente. No se concede PASS ni REUSE.
- **Revalidación 2026-12-26 (alcance RUNBOOK.md)**: cambio clasificado como **PERTINENTE** (RUNBOOK es fuente de autoridad declarada en §2 de esta ficha y su blob cambió). Impacto bajo: solo actualización de puntero URL a `PROMPT_UNI.md` (`ba4666a5` → `3f0c0183`) en la enmienda del propietario 2026-12-14 y rewording de la decisión del propietario 2026-12-16. Sin cambio en semántica de comandos, autoridad, gates, enums ni permisos. Revalidación completada: STEM-01 autoridad/interoperabilidad sigue vigente; no se invalida evidencia de consumidores. No se concede PASS ni REUSE.

### H-03 · `uni_receipts.py` solo en rama curricular
- **Estado**: `DETECTADA`
- **Descripción**: `uni_receipts.py` solo existe en `curriculum/mm110`, no en `main`. El coordinador no puede verificar recibos UNI sin acceder a la rama curricular.
- **Impacto**: La verificación de recibos UNI depende de la rama curricular.
- **Corrección recomendada**: Documentar la dependencia de rama en el contrato de interoperabilidad.

### H-04 · `stem_audit.py` solo en coordinador
- **Estado**: `DETECTADA`
- **Descripción**: `stem_audit.py` solo existe en `main`, no en `curriculum/mm110`. El consumidor curricular no tiene auditoría horaria local.
- **Impacto**: La auditoría de actividad en la rama curricular depende del coordinador.
- **Corrección recomendada**: Documentar la dependencia; no duplicar el instrumento.

## 6. Pruebas de autoridad e interoperabilidad

| Caso | Resultado |
|---|---|
| Autoridad válida e identificada | Verificada (revisión actual) |
| Autoridad ajena al ámbito | Rechazada por diseño (sin autoridad cruzada) |
| Revisión no autorizada | Detectada (revisión histórica) |
| Checkout diferente del acreditado | Rechazado por `uni_receipts.py` |
| Contrato válido | Verificado |
| Contrato incompatible | Rechazado por `need()` en `contract_review` |
| Consumidor ausente | No aplicable (UNI presente) |
| Productor con versión diferente | Detectado (cambios en PROMPT_MAESTRO_STEM, pace.py) |
| Dependencia transitiva ausente | No verificable (limitación H-02) |
| Cambio pertinente | Detectado (revisión histórica) |
| Cambio ajeno | No probado (limitación H-02) |
| Evidencia histórica como vigente | Rechazada (revisión histórica en REVIEW_REQUIRED) |
| Recibo con identidad incorrecta | Rechazado por `uni_receipts.py` |
| Resultado técnico como adjudicación | Rechazado por diseño (authority = STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS) |

## 7. Estado de la celda STEM-01 en UNI

| Dimensión | Estado |
|---|---|
| Implementación | `PARCIAL` (auditoría detecta dependencias compatibles pero no cierra) |
| Vigencia | `REVALIDACION_PENDIENTE` (revisión histórica requiere revalidación) |
| Aceptación | No adjudicada (sin PASS, REUSE ni aceptación curricular) |

## 8. Próxima acción

1. Revalidar la revisión histórica UNI v6 con los blobs actuales de `PROMPT_MAESTRO_STEM.md` y `pace.py`.
2. Extender el auditor para reconstruir dependencias transitivas (H-02).
3. Documentar la dependencia de rama para `uni_receipts.py` y `stem_audit.py`.
4. No conceder REUSE selectivo hasta completar el grafo de dependencias.
5. Continuar con STEM-02 de forma independiente.
## 9. Corte de auditoría 2026-12-28 · UN-01

Observación técnica. No concede PASS, REUSE, despacho, aceptación curricular, docente ni publicación.

**Identidades del corte.** Coordinador `main` `8aff410afff5af46d06b8ad1d13fecd74741c6f0` · consumidor `curriculum/mm110` `7f76bb2c1e6b339e9226812d6a3d6e87d64a364e` (sin cambios desde el corte del 26-dic) · base común `4fe888922ecfb4f2ee505650ad53ef6750b45e44` (main +118, mm110 +1204). Recibo transversal vigente: run [52286321472](https://github.com/c2melendez/Academia_Play/actions/runs/52286321472) (push main, success, intento 1), artefacto `stem-implementation-audit` 18046167182, digest `sha256:0689553638d8c2ab0b5fdc9fe394d666cf4ab6f0d7fb5a5043d91fa1dd2f5f05`, `observed_at` 2026-12-28T11:35:58Z, `errors: {}`. Recibo del consumidor: run [52023733891](https://github.com/c2melendez/Academia_Play/actions/runs/52023733891) en `7f76bb2`, artefactos `stem-uni-receipts` 17940979370 y `mm110-contract-receipt` 17942286860.

**Versiones del maestro.** Copia adjunta por el propietario (edición operativa del 23-dic) blob `7a09d77a5bb21ead18a027c128f60c2243f7bf31`; canónico `main:sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md` blob `9d51faebfd4384e48a45d92dbbb5e9ada18c7552` (edición integrada del 17-dic, sin cambios desde #339). La copia añade la cabecera operativa, enlaces absolutos a `b467496` y la sección «Aplicación operativa del 23 de diciembre». Esa sección no existe en ninguna rama. El Mensaje 0 de mm110 fija el maestro en `ba4666a5` (blob `3891d1ce…`), predecesor 01–08 con 224 líneas añadidas en main; según la conciliación del 22-dic se conserva como testigo de implementación. `PROMPT_UNI.md` es idéntico en la copia adjunta, en `main`, en `b467496` y en el pin `3f0c0183` (blob `b011ba803906ba32d301e6c7b9d823b4778b96f7`).

### 9.1 Instrumentos (inventario real)

| Instrumento | main | curriculum/mm110 | Ejecuta | Alcance real |
|---|---|---|---|---|
| `sistema-maestro/stem/implementation_audit.py` | `1de760d8` (360 KB) | `bb20ff15` (129 KB, copia divergente) | contract QA en main (paso «Reconcile transversal STEM…») | Productor del recibo de 75 celdas. La revisión `STEM_22_UNI_SCOPED` verifica entrada, autoridades locales, pins y testigos integrados por blob. |
| `reconstruct_uni_transitive_deps()` (H-02) | **ausente** | presente (4 refs) | solo CI de mm110 | No llega al recibo transversal. |
| `sistema-maestro/stem/policy_sentinel.py` | `6c03b872` | `831ecc00` (divergente) | contract QA | Deriva de política; no adjudica. |
| `sistema-maestro/stem/uni_receipts.py` | ausente | `eefdcf2b` | CI de mm110 | Lee recibos push UNI; artefacto `stem-uni-receipts` solo en runs de mm110. |
| `sistema-maestro/scripts/mm110_acceptance_receipts.py` | ausente | `4380f0bd` | CI de mm110 | Proyección `project_amsmath` U09/U10. |
| `.github/scripts/stem_audit.py` (+ `v2.2/stem_audit.py`) | `d0b71613` | ausente | `stem-audit.yml` cron `57 * * * *` | Seguimiento horario de actividad; no es matriz técnica ni dictamen STEM-01. |

Ejecución local reproducible: `python -m unittest discover -s sistema-maestro/tests` en main → 677 OK; `doc_lint.py` PASS. Sin token, `implementation_audit.py` agota la cuota anónima (403 RATE_LIMIT_EXHAUSTED en todas las lecturas); se usó el conector autenticado del propietario, solo lectura.

### 9.2 Pruebas de autoridad e interoperabilidad (E1 local sobre árboles reales)

Se ejecutó `policy_check` + `contract_review` + `reconcile_contracts` de main `8aff410` sobre los árboles reales con una única mutación por caso. Evidencia: `mutations.json` sha256 `8f34f21313e973b9eebb3c974e5d4ff73950de0d4bd41da172a6e4fe5a53e467`.

| Caso | Esperado | Observado | Detector |
|---|---|---|---|
| T0 base real | aceptar | INTEROPERABILITY_VERIFIED | correcto |
| T1 cambio ajeno: banco M1 | conservar | VERIFIED | correcto |
| T2 cambio ajeno: archivo nuevo en main | conservar | VERIFIED | correcto |
| T3 DIRECTIVA.md del consumidor | rechazar | REVIEW_REQUIRED | correcto |
| T4 RUNBOOK.md del consumidor | rechazar | REVIEW_REQUIRED | correcto |
| T5 pace.py del consumidor | rechazar | REVIEW_REQUIRED | correcto |
| T6 PROMPT_UNI.md en coordinador | rechazar | REVIEW_REQUIRED | correcto |
| T7 `mm110_acceptance_receipts.py` (U09/U10) | señalar | VERIFIED, sin cambio declarado | **falso negativo** |
| T8 `uni_receipts.py` | señalar | VERIFIED, sin cambio declarado | **falso negativo** |
| T9 copia local de `implementation_audit.py` | señalar | VERIFIED, sin cambio declarado | **falso negativo** |
| T10 Mensaje 0 delega en `PROMPT_ADM.md` (autoridad ajena) | rechazar | REVIEW_REQUIRED | correcto |
| T11 pin con contenido idéntico en revisión no revisada (`b467496`) | rechazar | REVIEW_REQUIRED | correcto |
| T12 checkout `bc40d8d` (autoridades idénticas) | rechazar | VERIFIED | limitación (ver UN01-H07) |
| T12b checkout `7312b1f` (entrada distinta) | rechazar | REVIEW_REQUIRED | correcto |
| T13 contrato canónico `PROMPT_MAESTRO_STEM.md` alterado | rechazar | REVIEW_REQUIRED | correcto |
| T14 árbol mm110 presentado como coordinador AP | rechazar | REVIEW_REQUIRED | correcto |
| T15 resultado técnico como adjudicación | sin PASS | closure/product_pass/reuse/dispatch/publication = false | correcto |

Con la corrección candidata (PR #372), T7–T9 conservan el estado y aparecen en `dependency_boundary.unreviewed_changes` con `impact: UNKNOWN`; T1 sigue sin señal (`after.json` sha256 `62dac2d3b4136524d8095c863894bb4114f7a3363766d2c08f6cbdafe8009e87`).

### 9.3 Hallazgos del corte

- **H-01** · `REVALIDACION_PENDIENTE` conservado. La revisión histórica UNI v6 sigue `REVIEW_REQUIRED` en el recibo 18046167182; la sucesora `STEM_22_UNI_SCOPED` verifica. No se revoca la historia.
- **H-02** · `CORREGIDA_CANDIDATA` (sin cambio). Hallazgo **Recurrente en alcance**: la reconstrucción transitiva existe solo en la copia de mm110 y no en el auditor de main que produce el recibo. No está INTEGRADA ni la consume el coordinador. Próxima acción: portarla a main dentro de la frontera de #372, con pruebas, en lugar de mantener la copia.
- **H-03 / H-04** · `DETECTADA` (repetidos). Confirmado: el run de main no publica `stem-uni-receipts`; `stem_audit.py` no existe en mm110. Mantener la dependencia documentada; no duplicar.
- **UN01-H05** · `DETECTADA` · Versión. La edición operativa del 23-dic solo existe en la copia del propietario. Impacto: sin efecto en la autoridad UNI (perfil idéntico). La aplicación operativa §9 no está en el repositorio, así que ningún lector la consume. Decisión del propietario: integrarla o mantenerla como instrucción de sesión. REVIEW localizado.
- **UN01-H06** · `CORREGIDA_CANDIDATA` · Falsos negativos T7–T9. Instrumentos pertinentes del consumidor fuera del conjunto revisado. Corrección: [PR #372](https://github.com/c2melendez/Academia_Play/pull/372), rama `stem/uni-01-boundary-20261228`, commit `62e9a5f8d108d11959f87a3c71d3ad75a1aece75`. Es solo observación. Las 5 pruebas nuevas y las 677 locales pasan. Pendiente: CI exacta, integración y nuevo recibo transversal.
- **UN01-H07** · `ABIERTA` · Identidad por contenido frente a checkout. La revisión acepta cualquier checkout de mm110 con autoridades idénticas por blob (T12). La evidencia de la celda conserva el checkout histórico `337bac44` en `REVIEW_REQUIRED`. Es correcto para la compatibilidad contractual. No basta para vincular un recibo a un checkout acreditado; esa obligación queda en STEM-05/09 y no se adjudica aquí.
- **UN01-H08** · `ABIERTA` · REUSE selectivo. El recibo marca para UN-01 `impact: UNKNOWN` («incomplete dependency boundary») y `tracked_dependency_graph: NOT_ADAPTED`. Además, `known_dependency_diagnostic` está en `PARTIAL_DEPENDENCY_OBSERVATION` con `complete: false`. Ha cambiado en AP: `PROMPT_EJECUTOR_REPOSITORIO.md`, `PHUMA_PAIR_MASTER.md`, `PROMPT_MAESTRO_STEM.md` y `pace.py`. No procede REUSE selectivo y se mantiene la cobertura amplia nativa.
- **UN01-H09** · `DETECTADA` · Continuidad. `continuity.json` mantiene `repo_head_sha` `11b71829…` (17-dic) frente a HEAD `7f76bb2`. No se obedece `next_action` sin conciliar. La dependencia con STEM-06 queda registrada y no se adjudica.

### 9.4 Compatibilidad curricular

La revisión UNI declara que §9.2 fijado es idéntico y que U09/U10 siguen requiriendo evidencia contextual. Ningún campo de STEM-01 acepta U09/U10, diseño ni LIVE. La proyección `project_amsmath` estaba fuera de la frontera observada (T7) y queda visible con #372. La aceptación curricular, docente y empírica sigue separada.

### 9.5 Estado UN-01 tras el corte

| Dimensión | Estado |
|---|---|
| Implementación | `PARCIAL`. Autoridad y contrato verificados por identidad. La frontera de dependencias está incompleta y el grafo no está adaptado. |
| Vigencia | `PARCIAL` (`NO_VERIFIED_HISTORICAL_CLOSURE`). No es una regresión. |
| Aceptación | No adjudicada |

**Próxima acción.** (1) Recuperar la CI de #372 sobre `62e9a5f`, integrarla si queda en verde y confirmar `dependency_boundary` en el siguiente recibo de main. (2) Portar la reconstrucción transitiva H-02 a main sobre esa frontera. (3) Conciliar `continuity.json` con HEAD. (4) Pedir al propietario la decisión UN01-H05. (5) Proyectar en el consolidado por la sincronización programada: **pendiente** hasta que el bloque stem-sync refleje el recibo posterior a #372.

<!-- stem-sync:v1 -->
## Sincronización documental · UN-01

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) · 2026-12-24T01:10:18.672433+00:00 · artefacto 17724688023
- Implementación en ese corte · PARCIAL · vigencia · PARCIAL
- SHA observado del coordinador · `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) · Curso unah-mm110 · referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local · `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acción del informe · Verificar referencia curricular y compatibilidad de consumidores

Lectura documental. Contrastar con la revisión actual. No otorga aceptación, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->
