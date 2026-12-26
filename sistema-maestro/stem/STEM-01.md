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
