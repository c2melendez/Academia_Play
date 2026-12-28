# STEM-01 · Autoridad e interoperabilidad · UNI

**Corte de auditoría: 28 de diciembre de 2026 · actualización H08/H09**
Rama: `curriculum/mm110` · HEAD base observado `82507f37a7470696acbf4c7a15164f5326159a62`
Coordinador: `main` · HEAD `8aff410afff5af46d06b8ad1d13fecd74741c6f0`
Corte anterior: 26 de diciembre de 2026 · curricular `bc40d8d1` · coordinador `8c4c3ef0`.
Autoridad: observación técnica únicamente. No concede PASS, REUSE, aceptación curricular ni publicación.

## 1. Instrumentos auditores UNI

| Instrumento | Ruta | Rama | SHA observado | Responsabilidad |
|---|---|---|---|---|
| `implementation_audit.py` | `sistema-maestro/stem/implementation_audit.py` | `curriculum/mm110` | `15993caf5163ac0f363a4a2a48e5adf397c23c73` | Auditor transversal: resuelve árboles, verifica contratos, observaciones nativas, perfiles y celdas STEM. |
| `implementation_audit.py` | `sistema-maestro/stem/implementation_audit.py` | `main` | `1de760d8a1abd402051c004f209e3fa9025cf66b` | Versión coordinadora (255 KB); incluye STEM-01..15, pilotos, publicación y productividad. |
| `uni_receipts.py` | `sistema-maestro/stem/uni_receipts.py` | `curriculum/mm110` | `eefdcf2bf6de9faeeb0f1bd8e58c09d5f73e4f4f` | Lee recibos auténticos de push UNI; no reejecuta pruebas ni concede gates. |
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
| `STEM-01.md` | No existe | Existe (este documento) |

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

## 9. Corte 2026-12-28 · autoridad e interoperabilidad UNI

Observación técnica. No concede PASS, REUSE, aceptación curricular ni publicación.
Rama `curriculum/mm110` · HEAD `7f76bb2c1e6b339e9226812d6a3d6e87d64a364e`.
Coordinador `main` · HEAD `8aff410afff5af46d06b8ad1d13fecd74741c6f0` (antes `8c4c3ef0`; cambió por ADM STEM-15 #371, sin efecto en los pins UNI: `pace.py` y los perfiles `v2/` conservan blob).

### 9.1 Discrepancias de versión registradas

| Elemento | Copia observada | Repositorio | Impacto |
|---|---|---|---|
| Prompt Maestro STEM v2.2 | Adjunto `2713c1ff…` (sha256), edición operativa 23-dic, incluye §9 de aplicación operativa | `main` archivo `sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md`, blob `9d51faeb…`, edición integrada 17-dic, sin §9 | La copia adjunta es más nueva que la del coordinador. Las instrucciones operativas de §9 no están versionadas en `main`. `DETECTADA`. |
| Ficha STEM-01 | Decía «`STEM-01.md` no existe» en ambas ramas | Existe en `curriculum/mm110` | Error documental corregido en este corte. `SUPERADA`. |
| `continuity.json` | `repo_head_sha` = `11b71829…` (17-dic) | HEAD real `7f76bb2c` | Cursor curricular anterior al HEAD. No se modifica aquí; afecta a quien obedezca `next_action` sin contrastar. `ABIERTA`. |

### 9.2 H-05 · El perfil UNI v6 no se activaba · `CORREGIDA_CANDIDATA`

`policy_check()` reconocía solo el encabezado `# Academia Play — entrada UNI v6.1`. La entrada vigente del consumidor dice `# Academia Play — entrada operativa UNI v6.1`. El perfil `UNI_V6` no se seleccionaba, `review_uni_v6()` no se ejecutaba y la comprobación caía en la ruta genérica AP/UNI. El grafo transitivo quedaba declarado pero no usado: falso negativo del control 16 de §7.
Corrección: se aceptan los dos encabezados revisados, exactos. Prueba añadida sobre el archivo real del checkout.
Estado: candidato verificado por pruebas unitarias; falta la ejecución real del auditor sobre el SHA exacto.

### 9.3 H-06 · Pins UNI de generaciones mezcladas · `CORREGIDA_CANDIDATA`

| Pin | Valor anterior | Valor real en el consumidor | Observación |
|---|---|---|---|
| `UNI_V6_ENTRY` | `4d092753…` | `0103869a…` | El anterior no es alcanzable desde la historia de la rama. |
| `PROMPT_MAESTRO.md` | `eae0d080…` | `7c34ecd8…` | El anterior es el texto UNI v6.0. |
| `AGENTS.md` | `7d1cf682…` | `2ff7906e…` | El anterior es UNI v6.0. |
| `RUNBOOK.md` | `c576ec23…` | `48bdcc58…` | El anterior es el blob de `main`; el consumidor lleva otro. |

Efecto: `review_uni_v6()` rechazaba siempre el árbol real por «local authority differs», aunque los contratos fueran los revisados. La comprobación no podía distinguir un cambio material de un pin mal ubicado.
Corrección: pins alineados al árbol revisado v6.1. Deltas observados: etiqueta v6.0→v6.1, decisión del propietario 14/16-dic, regla de publicación docente y UNI §9.2. No cambian gates, enums, `APROBAR_DISEÑO`, esquemas ni permisos. Entrada y maestro conservan su blob exacto: cualquier cambio futuro vuelve a `REVIEW_REQUIRED`.
Estado: candidato verificado por pruebas unitarias; falta ejecución real.

### 9.4 H-07 · Perfiles v2.2 enlazados · `VERIFICADA_EN_ALCANCE`

El Mensaje 0 v6.1 enlaza `v2.2/PROMPT_UNI.md` (`3f0c0183`) y `v2.2/PROMPT_MAESTRO.md` (`ba4666a5`) por URL. Esos archivos solo existen en `main` y no son nodos del árbol del consumidor.
Corrección implementada: `verify_uni_url_pins()` extrae las dos URL exactas del texto de entrada, lee el blob en la revisión enlazada y exige ancestro integrado. Si la revisión no está integrada, exige un testigo integrado revisado con el mismo blob.

| Enlace | Revisión | Blob | Testigo integrado | Resultado |
|---|---|---|---|---|
| `v2.2/PROMPT_UNI.md` | `3f0c0183` | `b011ba80` | `3f0c0183` (integrada) | Verificado |
| `v2.2/PROMPT_MAESTRO.md` | `ba4666a5` (cabeza del PR #295, no integrada) | `3891d1ce` | `3c02bc3` (squash #295) | Verificado |

Pruebas: identidad del enlace, ancestro, testigo alterado y enlace movido. Comprobación en vivo con `gh` contra `main` `8aff410a` y `curriculum/mm110` `e18495d`: `INTEROPERABILITY_VERIFIED`, con testigo `3c02bc3` para el maestro.
Estado: `VERIFICADA_EN_ALCANCE`. La verificación cubre identidad y linaje del enlace, no equivalencia con revisiones posteriores.

### 9.4b H-08 · El perfil STEM v2.2 enlazado no es el actual · `ABIERTA`

El enlace revisado del maestro v2.2 es el blob `3891d1ce`. El `main` actual (`8aff410a`) contiene `9d51fae` en ese archivo, actualizado el 22-dic por #339 (conciliación de 40 + 35 celdas). El enlace del consumidor apunta a un testigo histórico integrado, no a la revisión vigente del coordinador.
Impacto: la identidad del enlace está probada; la equivalencia con el perfil vigente no. Bloquea REUSE y exige decisión del coordinador antes de mover el pin.
Corrección recomendada: revisar el delta `3891d1ce` → `9d51fae` y, si procede, actualizar el pin del consumidor con el blob exacto y prueba negativa.
Estado: `ABIERTA`.

### 9.5 Pruebas de autoridad e interoperabilidad ejecutadas

Comando: `python -m pytest tests/test_stem_implementation_audit.py -q` → **79 passed, 84 subtests passed**.

| Caso | Resultado |
|---|---|
| Pins locales iguales al checkout real | Verificado; falla si un pin viene de otra rama o generación. |
| Autoridad válida (entrada y maestro v6.1 exactos) | `INTEROPERABILITY_VERIFIED`, autoridad `STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS`. |
| Cambio pertinente (`GATES.md`) | `REVIEW_REQUIRED`. |
| Cambio ajeno (`web/`, otro mecanismo) | Conserva el alcance verificado. |
| Autoridad ajena / entrada distinta | `REVIEW_REQUIRED`. |
| Dependencia transitiva ausente | `UNI v6 transitive dependency incomplete`. |
| Revisión no integrada (compare sin ancestro) | `UNI v6 pin not integrated`. |
| Enlace v2.2 no integrado con testigo válido | Verificado con `integrated_witness`. |
| Testigo alterado o enlace movido | `REVIEW_REQUIRED`. |

La CI del SHA exacto se ejecutó tras integrar: [run 52308530765](https://github.com/c2melendez/Academia_Play/actions/runs/52308530765), `cdca33a3`, jobs `contracts` y `observations` en `success`. Produjo `stem-implementation-audit` (artefacto `18055024356`, digest `sha256:1efd2697…`) y `mm110-contract-receipt` (`18054843903`).

### 9.5b Veredicto UNI del artefacto `18055024356`

Leído con `gh api` el 28-dic. `observed_at` `2026-12-28T14:04:55Z`.

| Campo | Valor |
|---|---|
| `contract_reviews.UNI.status` | `INTEROPERABILITY_VERIFIED` |
| `review_profile` | `UNI_V6_EXACT_SCOPE` |
| `reviewed_entry_blob` | `0103869a` |
| `canonical_revision` | `8aff410a` |
| `local_authority_blobs` | 6 blobs = árbol real |
| `transitive_dependencies.complete` | `true`, 8 nodos, sin faltantes ni cambios |
| `changed` / `unchanged` | `null` (ruta exacta UNI, no la genérica) |
| `errors` del auditor | `{}` |
| `license` | `UNDECLARED_RESTRICTED`, sin redistribución |
| `authority` | `STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS` |
| `heads.UNI` | `cdca33a3` |

El veredicto cubre H-05 y H-06 en el alcance del SHA. No incluye la comprobación de enlaces v2.2, añadida después. No es PASS ni REUSE: la celda sigue `PARCIAL`.

### 9.5c Artefacto `18060506077` con los enlaces v2.2

Run [52317255851](https://github.com/c2melendez/Academia_Play/actions/runs/52317255851) sobre `93d0aa65`, `contracts` y `observations` en `success`. Leído con `gh api`. `observed_at` `2026-12-28T14:51:01Z`, `errors` `{}`.

| Campo | Valor |
|---|---|
| `contract_reviews.UNI.status` | `INTEROPERABILITY_VERIFIED` |
| `review_profile` | `UNI_V6_EXACT_SCOPE` |
| `heads.UNI` / `canonical_revision` | `93d0aa65` / `8aff410a` |
| `transitive_dependencies` | `complete: true`, 8 nodos |
| `uni_v2_2_links.PROMPT_UNI` | `3f0c0183`, blob `b011ba80`, testigo `3f0c0183` |
| `uni_v2_2_links.PROMPT_MAESTRO` | `ba4666a5`, blob `3891d1ce`, testigo `3c02bc3` |
| Artefacto | `18060506077`, digest `sha256:c1961c88…` |

H-07 queda confirmada por el artefacto de CI, no solo por la prueba local. H-08 sigue abierta.

### 9.6 Estado de la celda UN-01

| Dimensión | Estado |
|---|---|
| Implementación | `PARCIAL`: auditor corregido y ejecutado en el artefacto `18055024356`; enlaces v2.2 verificados en vivo. |
| Vigencia | `REVALIDACIÓN PENDIENTE`: H-08 mantiene sin revisar la equivalencia con el perfil v2.2 vigente del coordinador. |
| Aceptación | No adjudicada. |

Próxima acción: (1) revisar el delta `3891d1ce` → `9d51fae` y decidir el pin del perfil v2.2 (H-08); (2) conciliar el cursor `continuity.json`; (3) no conceder REUSE.


## 10. Corte de continuidad e interoperabilidad · 28-dic-2026

### 10.1 Autoridad y perfil STEM vigente

Se comparó el enlace histórico del consumidor (revisión `ba4666a5`, blob `3891d1ce`) con el archivo vigente de `Academia_Play/main`: revisión observada `8aff410afff5af46d06b8ad1d13fecd74741c6f0`, blob `9d51faebfd4384e48a45d92dbbb5e9ada18c7552`. El archivo vigente contiene la matriz de 75 celdas, la adenda transversal STEM-09–15, §§11–14 y la ampliación §9.2. La diferencia es sustantiva para la coordinación STEM; el testigo histórico no era equivalente. El archivo vigente se contrastó con el maestro adjunto del propietario.

### 10.2 H-08 · enlace del maestro v2.2

Se actualizaron `PROMPT_EJECUTOR_REPOSITORIO.md`, `sistema-maestro/PROMPT_MAESTRO.md` y `sistema-maestro/RUNBOOK.md` para enlazar la revisión coordinadora `8aff410a` y blob `9d51fae`. El pin de `PROMPT_UNI.md` permanece en `3f0c0183`, blob `b011ba80`. Las huellas nuevas son: entrada `0e3f6fa65c290a9e2452acc4fc1642d6ee89f691`, autoridad local `PROMPT_MAESTRO.md` `dd9293a1ed7c81acb113382a3e1a9894f3007b9d`, `RUNBOOK.md` `3d4bfc2d6949b8414c3efd7f54835f9c7892dcd0`, auditor curricular `15993caf5163ac0f363a4a2a48e5adf397c23c73`. No se conserva testigo alternativo histórico para el maestro vigente. La prueba negativa rechaza una revisión no integrada, un blob alterado y un enlace movido.

Estado H-08: `CORREGIDA_CANDIDATA`; pendiente CI exacta del checkout actualizado y consumo coordinador integrado. No concede REUSE.

### 10.3 H-09 · continuidad

El cursor previo de `continuity.json` señalaba `11b7182965747948ce0335b314ee07e5aa85d4e9`, mientras el HEAD curricular observado era `82507f37a7470696acbf4c7a15164f5326159a62`. Se actualizó `repo_head_sha` al HEAD observado antes de esta propuesta, `last_observed_at` y `last_verified_commands`; se conservaron los estados del curso, módulos, aprobaciones, despliegues y la acción curricular previa. El cursor se interpreta como último checkout observado, no como identidad del commit que contiene esta actualización.

Estado H-09: `CORREGIDA_CANDIDATA`; pendiente validación del workflow de continuidad en el PR. No reinicia MM-110 ni obedece el next_action histórico sin reconciliación.

### 10.4 Huellas, recibos y planificador

- `policy_sentinel.py`: blob `831ecc00`, sin cambio observado.
- `pace.py`: blob `b1f1ab0c`; `branch_continuity.py` importa `summarize` y `uni_work_selection`, que consume ventanas UNI/SAC en alcance MM-110.
- `uni_receipts.py`: blob `eefdcf2b`; lector de recibos nativos, sin reejecutar pruebas ni conceder gates.
- `mm110_acceptance_receipts.py`: blob `4380f0bd`; proyección por campo/modo U09/U10.
- No se localizó un archivo o identificador literal «planificador 7.11» en el árbol revisado. No se inventa esa versión; el planificador comprobado es `pace.py` (STEM-08).
- No existe un archivo índice independiente en `sistema-maestro/stem/`; la matriz `cells` + `extended_cells` de 75 celdas del auditor coordinador es la proyección nativa consultada. No se crea otro ledger.

### 10.5 Estado y límites

| Dimensión | Estado |
|---|---|
| Implementación | `PARCIAL`: pins y lector curricular actualizados como candidato; coordinador aún en PR #372. |
| Trazabilidad | `REVALIDACIÓN PENDIENTE`: CI exacta y recibo coordinador posteriores a la actualización pendientes. |
| Conformidad operativa | `REVIEW` localizado hasta integrar y verificar el pin coordinador; sin PASS ni REUSE. |

El consolidado HTML de `c2melendez/desafio-gramatical` queda pendiente: la autorización de esta ejecución limita la escritura a `Academia_Play`; los demás repositorios son solo lectura. Se conserva esta ficha y el enlace al recibo para la sincronización posterior por el coordinador autorizado. No se declara actualizado el HTML.

Próxima acción: completar CI del consumidor, alinear el coordinador main con los nuevos blobs de entrada y autoridad local y el pin vigente, ejecutar contract QA sobre el checkout exacto y conciliar los recibos. No publicar Render ni modificar producción, seguridad o Supabase.


## 11. Revalidación 2026-12-28 · STEM-01 UNI

### 11.1 Autoridad, ramas y escritores

Autoridad: decisión del propietario del 16-dic-2026; STEM v2.2 y UNI v6.1 definitivos y vigentes. No se condiciona su vigencia a la migración técnica. Alcance exclusivo: UNI, sin activar normas ADM/SCI.

| Elemento | Rama / SHA observado | Instrumento / evidencia |
|---|---|---|
| Coordinación, contratos, matriz | `main` · `8dbfbbaf61a5df20c785a2a71ad7d720cb88e66e` | `sistema-maestro/stem/implementation_audit.py` blob `09b0698250d13f426463768ec15eb88b04e7d8fe` |
| Consumidor curricular MM-110 | `curriculum/mm110` · `b238f231e63fc5fc71fabe23a58f09860450644f` | `PROMPT_EJECUTOR_REPOSITORIO.md`, `continuity.json`, esta ficha |
| Auditor local del consumidor | `curriculum/mm110` | `sistema-maestro/stem/implementation_audit.py` blob `15993caf5163ac0f363a4a2a48e5adf397c23c73` |
| Auditor coordinador | `main` | `sistema-maestro/stem/implementation_audit.py` blob `09b0698250d13f426463768ec15eb88b04e7d8fe` |
| Sentinel local | `curriculum/mm110` | `policy_sentinel.py` blob `831ecc00f35cdf21025447b6f462cc3c7e7397f2` |
| Auditor horario de actividad | Solo `main` | `.github/scripts/stem_audit.py` blob `d0b71613bc9b1fe99499b11a055891fe60185482`; no adjudica mecanismos ni consume recibos de implementación. No existe copia en curriculum/mm110. |

### 11.2 Índice, huellas y planificador

- Índice: no se encontró un `index.json` independiente en `sistema-maestro/stem/`. El índice operativo es la matriz coordinadora `cells` + `extended_cells`: 40 celdas base y 35 adicionales, 75 pares únicos repositorio/mecanismo. No se crea un segundo ledger.
- Huella de autoridad STEM-01: `policy_sentinel.py` `831ecc00`; prueba `test_stem_policy_sentinel.py` `bc80e729`; `CONSTITUCION.md` `5f5f6352`; `RUNBOOK.md` `3d4bfc2d`; `GATES.md` `f246e41a`.
- La comparación del RUNBOOK con el recibo anterior `026fd8b1` encontró únicamente dos líneas modificadas (110 y 112): actualización de enlaces exactos a UNI/STEM v2.2 y aclaración de la decisión de vigencia. No cambian comandos, precedencia local, gates, enums ni permisos. Constitución y GATES son idénticos; sentinel y sus pruebas también.
- Huellas transversales del consumidor: `uni_receipts.py` `eefdcf2b`; `mm110_acceptance_receipts.py` `4380f0bd`; `branch_continuity.py` `aa3eb000`; `pace.py` `b1f1ab0c`; sentinel `831ecc00`; auditor local `15993caf`. El grafo UNI del coordinador contiene 8 nodos, `complete=true`, sin `missing` ni `mismatched`.
- Planificador 7.11: la implementación identificada es `pace.py`; `branch_continuity.py` importa `summarize` y `uni_work_selection`, que alimenta selección advisory y SAC solo con ventanas revisadas. No se encontró un ejecutable separado llamado `planificador-7.11`; no se inventa otro. La salida sin ventanas auténticas conserva `MEASURE`, sin fabricar tasa, ahorro o denominador.
- Límite de dependencia: el corte coordinador `52334974845` observó cero cambios no revisados en los cinco instrumentos registrados; `boundary_complete=false`, `impact=NO_INDEPENDENCE_PROOF`. Esta incertidumbre se conserva como vigencia pendiente; no se transforma en PASS ni REUSE.

### 11.3 Recibos y ejecución exacta

- Contratos del consumidor: [run 52330189790](https://github.com/c2melendez/Academia_Play/actions/runs/52330189790), SHA `b238f231`, intento 1, job `161846963461`, 1321/1321 OK. Recibo `mm110-contract-receipt` artifact `18063394545`, digest `sha256:ec085c60e0920e308289e32773711a36327b3b0b54bbb4f31a0f021b5e7bb7f6`. La prueba `test_authority_precedence_local_only_and_foreign_change_inert` pasó junto con los cuatro controles del sentinel.
- Chromium [run 52330189711](https://github.com/c2melendez/Academia_Play/actions/runs/52330189711) y PostgreSQL [run 52330189799](https://github.com/c2melendez/Academia_Play/actions/runs/52330189799): SUCCESS sobre el mismo SHA. Acreditan suites de consumidor, no aceptación curricular.
- Recibo `stem-uni-receipts` artifact `18063894606`, digest `sha256:b0242e1b58ff49672a6e73f5f1ba093745d076d8bb1d44b6aa05480d17e8b1d2`, conserva `PINNED_PRIOR_VERIFIED_CHECKPOINT` sobre `11b71829`; no se transfiere al HEAD `b238f231`.
- Auditor coordinador [run 52334974845](https://github.com/c2melendez/Academia_Play/actions/runs/52334974845), main `8dbfbbaf`, artifact `18067755711`, digest `sha256:fa7dfaa0e556eab284a991ce4dc98fd8434caa1e81b8e0d2f8a9057832a66c62`, `errors={}`. `contract_reviews.UNI=INTEROPERABILITY_VERIFIED`; grafo de ocho dependencias completo. La matriz conserva 75 celdas. El corte aún muestra AP/STEM-01 `PARCIAL`: el lector de cierre fija una sola revisión/recibo global `337bac4` y no puede revalidar STEM-01 sin afectar las otras cinco celdas base.

### 11.4 H-10 · El recibo STEM-01 más reciente no es consumido por el lector · `ABIERTA`

- Discrepancia: `reviewed_uni_base_closure` en ambos `implementation_audit.py` fija `UNI_BASE_REVIEW.checkout=337bac4` y el recibo `50108340114/17143991709`. El consumidor actual `b238f231` tiene un recibo exacto posterior y pruebas positivas/negativas de precedencia; el RUNBOOK cambió solo en los dos renglones revisados arriba.
- Evidencia: run `52330189790`, artifact `18063394545`, 1321/1321; los cinco tests del sentinel están OK. El cierre antiguo no debe reescribirse ni aplicarse a STEM-02/03/04/06/08.
- Impacto: falso `REVIEW_REQUIRED` para STEM-01 y estado coordinador `PARCIAL`, aunque los blobs del mecanismo y sus pruebas permanecen iguales. No es defecto de producto ni autoriza PASS.
- Causa: lector sin recibo/checkpoint por celda. Recomendación: introducir override aislado STEM-01 y conservar el recibo global legado para las demás celdas; cubrir blob cambiado, recibo alterado, SHA incorrecto y compatibilidad histórica.
- Estado de corrección: `CORREGIDA_CANDIDATA` en PR de revalidación; pendiente CI exacta e integración. Alcance: únicamente STEM-01 en los dos lectores. Sin tocar `mm110_closure_inventory.py` ni el residual staged heredado.

### 11.5 Estados y límites

| Dimensión | Estado |
|---|---|
| Implementación histórica | `IMPLEMENTADO` en el recibo UNI anterior, conservada sin reescritura. |
| Implementación observada actual | Sentinel y pruebas exactas presentes; contratos, Chromium y PostgreSQL SUCCESS en `b238f231`. |
| Trazabilidad | `REVALIDACIÓN PENDIENTE`: lector coordinador/local todavía debe integrar el recibo por celda y registrar la nueva continuidad. |
| Vigencia | `REVALIDACIÓN PENDIENTE`: frontera de dependencias sin prueba de independencia completa. |
| Aceptación del producto | No adjudicada; sin PASS, REUSE, despacho, aprobación docente/empírica ni publicación. |

El HTML consolidado `c2melendez/desafio-gramatical/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html` queda pendiente: esta autorización permite escritura solo en Academia_Play; el repositorio externo permanece en solo lectura. Conservar esta ficha y el recibo como fuente para la sincronización posterior por el coordinador. No modificar contenido curricular, Render, producción, seguridad ni Supabase.


### 11.6. Revalidación de la corrección del lector · 2026-12-28

- CI PR #378, run `52338131523`, job `161874160506`: `FAILURE` por `SyntaxError: unterminated string literal` en `sistema-maestro/stem/implementation_audit.py:1216`, en el pin de `GATES.md`. El error impidió importar `test_stem_implementation_audit`; 1243 pruebas terminaron y una importación falló. No se acepta el artifact `18068787196` como recibo E1.
- Causa confirmada: faltaba la comilla de cierre del SHA en el literal del mapa STEM-01. Corrección aplicada en candidato, sin cambiar el valor del pin, la lógica ni el alcance.
- Estado H-10: `CORRECCIÓN_CANDIDATA`; CI completa y prueba negativa/positiva pendientes. No PASS, REUSE ni integración hasta que el nuevo run exacto sea satisfactorio.
