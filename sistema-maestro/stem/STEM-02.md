# STEM-02 · Oráculos independientes · UNI

<!-- stem-sync:v1 -->
## Sincronizaci�n documental � UN-02

- [Informe transversal](https://github.com/c2melendez/Academia_Play/actions/runs/51479359723) � 2026-12-24T01:10:18.672433+00:00 � artefacto 17724688023
- Implementaci�n en ese corte � IMPLEMENTADO � vigencia � REVALIDACI�N PENDIENTE
- SHA observado del coordinador � `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
- [Fuente nativa](https://github.com/c2melendez/Academia_Play/blob/curriculum/mm110/continuity.json) � Curso unah-mm110 � referencia curricular 11b7182965747948ce0335b314ee07e5aa85d4e9
- Huella de la entrada local � `7451cb18f8e1ef97bc298edde89c2ac983b927489423974c321b25290ae2a84d`
- Acci�n del informe � Conservar implementaci�n revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicaci�n

Lectura documental. Contrastar con la revisi�n actual. No otorga aceptaci�n, PASS ni REUSE. Registrar los hallazgos fuera de este bloque.
<!-- /stem-sync:v1 -->


**Corte de auditoría: 26 de diciembre de 2026**
Rama: `curriculum/mm110` · HEAD `bb31872055b6320b1b2b329a8552ad2dec2e50b2`
Coordinador: `main` · HEAD `8c4c3ef0f56b98d03575b644506885c9c3356fc6`
Autoridad: observación técnica únicamente. No concede PASS, REUSE, aceptación curricular ni publicación.

## 1. Instrumentos auditores UNI

| Instrumento | Ruta | Rama | SHA observado | Responsabilidad |
|---|---|---|---|---|
| `implementation_audit.py` | `sistema-maestro/stem/implementation_audit.py` | `curriculum/mm110` | `d850a509753c7ed06efb95679ed402118b9f2c55` | Auditor transversal: verifica contratos, observaciones nativas, perfiles y celdas STEM. |
| `mm110_f01_oracle.py` | `sistema-maestro/scripts/mm110_f01_oracle.py` | `curriculum/mm110` | `263fd02535ec42f8ad2054172129cf8c092df630` | Oráculo independiente de equivalencia polinómica exacta sobre Q[x]. |
| `mm110_f01_oracle_worker.py` | `sistema-maestro/scripts/mm110_f01_oracle_worker.py` | `curriculum/mm110` | `e1e8136d7f32f192bf48f9d8dbbd91fe0ce0d7c5` | Adaptador de subproceso aislado para el oráculo. |
| `test_mm110_f01_oracle_independent.py` | `sistema-maestro/tests/test_mm110_f01_oracle_independent.py` | `curriculum/mm110` | (nuevo) | Verificación cruzada independiente contra sympy (variantes inéditas y errores del generador). |
| `mm110_f01_activities.py` | `sistema-maestro/scripts/mm110_f01_activities.py` | `curriculum/mm110` | (ver checkout) | Consumidor del oráculo en actividades F01. |
| `pilot.py` | `sistema-maestro/stem/pilot.py` | `curriculum/mm110` | `4e285f82273cffe19c3f21be4f247e827503c6ac` | Piloto racional y líneaje. |
| `arithmetic-pilot.json` | `sistema-maestro/stem/arithmetic-pilot.json` | `curriculum/mm110` | `fcea552a7aee4431261d195bf81a3423fc1bf544` | Fixture congelado del piloto. |

### Limitaciones conocidas

- El oráculo sigue siendo su propio referente en el consumidor real, pero ahora existe una verificación cruzada independiente (sympy) en `tests/test_mm110_f01_oracle_independent.py` que contrasta `compare()` contra una referencia independiente en un subconjunto de casos. El riesgo de autooráculo persiste en el consumidor (`mm110_f01_activities`), que sigue usando el mismo oráculo para validar y diagnosticar.
- Los mutantes probados son los del conjunto de pruebas existente (5 falsas identidades); no cubren todas las salidas erróneas posibles del generador.
- La variante inédita no se ejercita de forma sistemática fuera de las pruebas unitarias.
- `implementation_audit.py` verifica blobs y recibos, pero no reconstruye la causalidad de cambios pertinentes/ajenos (limitación H-02 de STEM-01).

## 2. Fuentes de autoridad UNI

| Fuente | Ruta | Blob observado | Autoridad |
|---|---|---|---|
| Oráculo F01 | `sistema-maestro/scripts/mm110_f01_oracle.py` | `263fd02535ec42f8ad2054172129cf8c092df630` | Equivalencia exacta polinómica sobre Q[x]. |
| Trabajador aislado | `sistema-maestro/scripts/mm110_f01_oracle_worker.py` | `e1e8136d7f32f192bf48f9d8dbbd91fe0ce0d7c5` | Aislamiento de subproceso. |
| Actividades F01 | `sistema-maestro/scripts/mm110_f01_activities.py` | (ver checkout) | Consumidor del oráculo. |
| Directiva STEM | `sistema-maestro/stem/DIRECTIVA.md` | `2febdafec6d3988d66997a341399711656bad6e0` | Directiva de autoridad STEM. |
| Planificador | `sistema-maestro/stem/pace.py` | `b1f1ab0c195d565b355eccb407c5b22665915333` | Planificador 7.11 de impacto. |

### Responsabilidades

- **Propietario**: decisiones curriculares, aceptación docente/empírica.
- **Coordinador (main)**: contratos, perfiles canónicos, índice STEM.
- **Sistema Maestro**: continuidad, validadores, recibos, planificador 7.11.
- **Rama curricular**: consumidor UNI, implementación curricular, recibos nativos.
- **Consumidores**: Play, SIM, LITE, PLUS.

## 3. Contratos de interoperabilidad

### Revisión actual (STEM 2.2)

| Campo | Valor observado |
|---|---|
| Estado | `INTEROPERABILITY_VERIFIED` |
| Perfil | `STEM_22_UNI_SCOPED` |
| Autoridad | `STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS` |
| Revisión local | `bb31872055b6320b1b2b329a8552ad2dec2e50b2` |
| Revisión coordinadora | `8c4c3ef0f56b98d03575b644506885c9c3356fc6` |
| `closure_authorized` | `false` |
| `product_pass` | `false` |
| `reuse_authorized` | `false` |

### Revisión base (UNI v6)

| Campo | Valor |
|---|---|
| Estado | `IMPLEMENTATION_SCOPE_VERIFIED` (blobs coinciden con el checkout revisado) |
| Alcance | `UNI_ORACULO_INDEPENDIENTE_FIJO_POSITIVO_NEGATIVO` |
| Pruebas de módulo | 40 |
| Checkout revisado | `337bac441f4efa8b87916af66344af718772386f` |

El oráculo compara dos expresiones polinómicas y devuelve `VERIFIED`/`REJECTED`/`INCONCLUSIVE`. El consumidor (`mm110_f01_activities.assess`) lo utiliza para contrastar la respuesta del estudiante con el resultado esperado y con respuestas erróneas (mutantes) para diagnóstico.

## 4. Interoperabilidad entre ramas

| Aspecto | `main` (coordinador) | `curriculum/mm110` (consumidor) |
|---|---|---|
| `implementation_audit.py` | Existe (255 KB) | Existe (125 KB) |
| `mm110_f01_oracle.py` | No existe | Existe |
| `uni_receipts.py` | No existe | Existe |
| `stem_audit.py` | Existe | No existe |

La interoperabilidad técnica se verifica mediante hashes de contratos y dependencias compartidas.

## 5. Hallazgos

### H-01 · Ausencia de referencia independiente

- **Estado**: `DETECTADA` (mitigada parcialmente)
- **Descripción**: El oráculo `mm110_f01_oracle.py` es el único referente de equivalencia polinómica. No existe una implementación independiente (por ejemplo, basada en sympy o en un parser alternativo) que contraste sus resultados en el dominio y canal reales. El consumidor (`mm110_f01_activities`) utiliza el mismo oráculo para validar la respuesta y para diagnosticar errores, lo que constituye un autooráculo parcial.
- **Observación 2026-12-29**: se añadió `tests/test_mm110_f01_oracle_independent.py` que contrasta `compare()` contra sympy en 16 casos curados + 40 variantes generadas + errores del generador. Resultado: 3 passed, 54 subtests passed. Concordancia 15/16 en casos curados (la única diferencia es sintáctica: `x^(2)` rechazado por el oráculo, aceptado por sympy). Las variantes generadas y los errores coinciden. Esto mitiga H-01 en un subconjunto, pero no cierra el autooráculo porque la referencia sigue siendo externa al consumidor real.
- **Impacto**: Un defecto sistemático del oráculo podría pasar desapercibido. El diagnóstico de mutantes depende del mismo motor.
- **Corrección recomendada**: Introducir una verificación cruzada con una referencia independiente en al menos un subconjunto de casos, o documentar el límite explícitamente.

### H-02 · Cobertura de mutantes incompleta

- **Estado**: `DETECTADA` (parcialmente mitigada)
- **Descripción**: Las pruebas existentes (`test_mm110_f01_oracle.py`) cubren 5 falsas identidades y 11 identidades exactas. Las salidas erróneas del generador (expresiones mal formadas, denominadores cero, exponentes no enteros) se rechazan, pero no se prueba exhaustivamente que todo error plausible del generador se detecte.
- **Observación 2026-12-29**: `test_mm110_f01_oracle_independent.py` añade 4 mutantes adicionales y 40 casos generados con mutación de coeficiente constante. Todos rechazados correctamente por el oráculo y por sympy. La cobertura sigue siendo finita; no se prueba exhaustividad.
- **Impacto**: Un generador que produzca una expresión inválida podría no ser detectado si el caso no está en el conjunto de pruebas.
- **Corrección recomendada**: Ampliar la suite con casos generados (variantes inéditas) y verificar que el oráculo los rechaza o acepta correctamente.

### H-03 · Variante inédita no ejercitada sistemáticamente

- **Estado**: `DETECTADA` (parcialmente mitigada)
- **Descripción**: No se ejercita de forma sistemática una variante inédita (expresión no presente en las pruebas actuales) para confirmar que el oráculo la evalúa correctamente en el canal real (entrada de texto del estudiante).
- **Observación 2026-12-29**: el test independiente genera 40 variantes inéditas (polinomios aleatorios grado 0-4, coeficientes -6..6) y las contrasta con sympy. Todas coinciden. Esto cubre un subconjunto; no acredita robustez ante todo espacio de entrada.
- **Impacto**: La robustez del oráculo ante entradas no vistas no está acreditada.
- **Corrección recomendada**: Añadir pruebas de propiedad o mutación que generen variantes inéditas y verifiquen la salida.

### H-04 · `implementation_audit.py` no verifica el oráculo

- **Estado**: `DETECTADA`
- **Descripción**: `implementation_audit.py` verifica los blobs y recibos de STEM-02, pero no ejecuta ni valida el comportamiento del oráculo. La coincidencia de hashes no demuestra interoperabilidad funcional.
- **Impacto**: Un cambio en el oráculo que preserve el hash del archivo pero altere el comportamiento no se detectaría.
- **Corrección recomendada**: Documentar el límite; no crear un segundo validador. El oráculo se valida mediante sus propias pruebas unitarias.

## 6. Pruebas de autoridad e interoperabilidad

| Caso | Resultado |
|---|---|
| Autoridad válida e identificada | Verificada (revisión base) |
| Oráculo exacto (identidades) | 11 casos VERIFIED |
| Falsas identidades (mutantes) | 5 casos REJECTED (UNEQUAL_COEFFICIENTS) |
| Dominio inválido | Rechazado (INVALID_FORMAT_OR_DOMAIN) |
| Límites computacionales | INCONCLUSIVE (COMPUTATION_LIMIT) |
| Fallo interno inyectado | INCONCLUSIVE (INTERNAL_FAILURE) |
| Trabajador aislado (subproceso) | 16 pruebas pasan, 43 subtests |
| Contrato válido | Verificado (blobs coinciden) |
| Contrato incompatible | Rechazado por `need()` en `contract_review` |
| Consumidor ausente | No aplicable (UNI presente) |
| Productor con versión diferente | No detectado (blobs coinciden) |
| Dependencia transitiva ausente | No verificable (limitación H-02 de STEM-01) |
| Cambio pertinente | Detectado (revisión base) |
| Cambio ajeno | No probado |
| Evidencia histórica como vigente | No aplicable |
| Recibo con identidad incorrecta | Rechazado por `uni_receipts.py` |
| Resultado técnico como adjudicación | Rechazado por diseño |

## 7. Estado de la celda STEM-02 en UNI

| Dimensión | Estado |
|---|---|
| Implementación | `PARCIAL` (oráculo funciona y se utiliza, pero sin referencia independiente) |
| Vigencia | `REVALIDACION_PENDIENTE` (sin revalidación de variantes inéditas) |
| Aceptación | No adjudicada (sin PASS, REUSE ni aceptación curricular) |

## 8. Próxima acción

1. Introducir una verificación cruzada con referencia independiente en un subconjunto de casos.
2. Ampliar la suite con variantes inéditas y mutantes del generador.
3. Documentar el límite del autooráculo en el contrato de interoperabilidad.
4. No conceder REUSE selectivo hasta completar la verificación independiente.
5. Continuar con STEM-03 de forma independiente.


## Continuidad UNI · 2026-12-30 · STEM-02

- Autoridad STEM v2.2 y UNI v6.1. Coordinador `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f` y consumidor integrado `curriculum/mm110@22f29f3c828d1e98e9cb52dc85f2cdba77bf1c2d`. Auditor transversal `implementation_audit.py` en main y lector de recibos `uni_receipts.py` en curriculum.
- [Recibo anterior](https://github.com/c2melendez/Academia_Play/actions/runs/52665594438) sobre curriculum `383e900a2c9963684ea3e790d308946a4bac0891`: implementación IMPLEMENTADO, vigencia REVALIDACIÓN PENDIENTE. Este estado pertenece al corte anterior. El SHA integrado cambia adaptadores de evidencia STEM-05 y sus pruebas. Revisar el impacto específico antes de trasladar vigencia.
- [PR 386](https://github.com/c2melendez/Academia_Play/pull/386), [contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52675587770) job 163016979794, artefacto 18210796722 digest `sha256:d7cc3653d8cf0ec86bef5afce2d59b10d6daf51911afc6b185d3aebc00100749`, checkout de integración `6e60e2a75da658aa579343645070a88d5adb62d2`, 1341 pruebas OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52675587935) job 163016981118. El checkout provisional no acredita el SHA integrado. [Contratos del push integrado](https://github.com/c2melendez/Academia_Play/actions/runs/52677871295) job 163024519276, artefacto 18212051160 digest `sha256:038d63d4f328dbe67d290d6c350a788b08fc7ec389f319daf4ff7f77cf8c0ba7`, 1341 pruebas OK; [navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52677871215) job 163024518755, artefacto 18209584591 digest `sha256:f37b803168ffbcacf6b58f9f43dcd519238f2c6814299d45b7088395b92fd91a`, 324 pruebas OK. Ambos checkout exacto 22f29f3c.
- Decisión 7.11 UNI sin fuente localizada, REVIEW. Acción anterior del mecanismo: Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación. Revalidar únicamente fuentes y dependencias afectadas. SAC MEASURE_AND_CONTINUE sin ventana comparable; producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por coordinador.
- Huellas del corte anterior en QA 52677292185, job 163022610539, artefacto 18210667304 digest `sha256:622d50529115a0b1a7dc7138d399a3d83a892b8e7ef43d916dc4db9450924e1b`. Mapa observado de 7 blobs Git, SHA-256 JSON canónico `1138800e9fa7bc3fc1c3044ab8b8170b679b958aec237700486bab699290a054`; grafo NOT_ADAPTED, límite completo no acreditado. Consultar rutas y blobs del recibo antes de reutilizar.


## Corte integrado UNI · 2026-12-30 · STEM-02

- Consumidor `curriculum/mm110@aa1b00487251dde3c430080271fa2f355b252e0f`; coordinador observado `main@61f39ca810f97f1ac4b5f80c344a58cd6975ab1f`. Autoridad STEM v2.2 y UNI v6.1. [Contratos](https://github.com/c2melendez/Academia_Play/actions/runs/52682958447) job 163041236675, artefacto 18214105058 digest `sha256:a14b4d99d46ba4066bf662cdf7bea0ae85819810dd92d4ca83493bcba1335460`, 1342 OK. [Navegador](https://github.com/c2melendez/Academia_Play/actions/runs/52682958407) job 163041236455, artefacto 18213266452 digest `sha256:0abf653b47b9db7296ef47f997e2ffe14c0ddc37c45c68ec92a0e692721511a8`, 324 OK. Auditor transversal en main y lector uni_receipts.py en curriculum.
- El cambio desde el corte anterior afecta el lector de huellas STEM-05 y su prueba. Conservar decisiones históricas; revisar vigencia por dependencia. Decisión 7.11 UNI sin fuente localizada, REVIEW. SAC MEASURE_AND_CONTINUE sin ventana comparable. Producto sin adjudicar, sin PASS, REUSE ni publicación. Proyección externa pendiente por el coordinador.


## Vigencia observada UNI · 2026-12-30 · STEM-02

- Coordinación `main@5429463516fdc7c2d1dbd9d61b702cce4b8625db`, consumidor `curriculum/mm110@95beb7360892f091ccb6226414515753d1a4b8bb`. Autoridad STEM v2.2 y UNI v6.1. [QA integrada](https://github.com/c2melendez/Academia_Play/actions/runs/52689779250) job 163063525588, artefacto 18214669032 digest `sha256:4f09deb445d99267d30744688c841d399559472cbcc0ffd0f98e4604c2343d96`.
- Implementación IMPLEMENTADO, vigencia REVALIDACIÓN PENDIENTE, contrato uniforme REVIEW_REQUIRED. Alcance Fixture y oráculo. Consultar huellas y dependencias del recibo antes de reutilizar. Acción previa Conservar implementación revisada; revalidar si cambia mecanismo, consumidor, prueba, interfaz o recibo; sin PASS ni publicación. Decisión 7.11 UNI sin fuente localizada, REVIEW.
- Producto sin adjudicar. Sin PASS, REUSE ni publicación. SAC MEASURE_AND_CONTINUE por falta de ventana comparable. Proyección del [consolidado](https://github.com/c2melendez/desafio-gramatical/blob/main/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html) pendiente por su coordinador.


### H-05 · Exención N/A elude control no_aids en Examen/Simulacro · observación 2027-01-02

- **Estado:** DETECTADA; corrección candidata integrada en rama de trabajo; CI y vigencia del consumidor pendientes.
- **Discrepancia y ubicación:** `sistema-maestro/scripts/mm110_acceptance_receipts.py::project_amsmath` aceptaba `{"reason", "evidence"}` y devolvía `REVIEW_NA` antes de aplicar la regla que exige `no_aids` para U10 en modo `Examen` o `Simulacro`. Un recibo podía omitir el control de no exposición de ayudas y aun así eludir la comprobación obligatoria. La ruta de proyección es una autoridad diagnóstica, no el UI de evaluación.
- **Evidencia reproducible:** `sistema-maestro/tests/test_uni_amsmath.py::AMSMathTests.test_exam_and_non_editable_surfaces`; el test anterior cubría N/A en Ruta pero no N/A en Examen. El nuevo caso negativo exige `ValueError` para U10 N/A en Examen, y conserva N/A en Ruta. El caso positivo existente sigue exigiendo la suite browser `no_aids` en Examen.
- **Impacto:** evidencia incompleta podría proyectarse como REVIEW_NA en un modo donde la salvaguarda es obligatoria. No se observó exposición real de ayudas ni se afirma que haya ocurrido.
- **Causa:** condición N/A genérica evaluada antes de la regla específica de modo; confirmada por inspección del código y del test.
- **Corrección candidata:** impedir N/A para U10 en Examen/Simulacro y mantener la excepción documentada en modos no evaluativos. Código y prueba en rama `stem/uni-02-amsmath-oracle-guard-20270102`; commits de cambio `b425a6e7d4eaab7921cb27760c9356d4ce4c15ac` y `027db4279078a8f9271647c09df146bb3d8551fa`.
- **Prueba requerida:** suite contracts en el checkout integrado; positivos U09/U10 y U10 no_aids, negativos N/A en Examen/Simulacro, test de N/A en Ruta y compatibilidad con el resto de modos. La ejecución aún no está verificada.
- **Revalidación:** proyección U10 por unidad/campo/estructura en Examen y Simulacro; revisar U09 y modos no evaluativos solo por compatibilidad. No reabrir módulos ni alterar contenido curricular.
- **Recomendación:** cerrar H-05 únicamente tras CI del consumidor exacto y recibo raw ligado a ese checkout; revisar después la reconciliación del coordinador. No PASS, REUSE, aceptación curricular ni publicación.

### Continuidad del corte · STEM-02 · 2027-01-02

- Autoridad vigente declarada por el propietario: STEM v2.2 y UNI v6.1; alcance exclusivo de mecanismos STEM en Academia_Play. El maestro integrado y mandato UNI se leyeron desde los archivos adjuntos de esta conversación; los ficheros canónicos de autoridad en GitHub se mantienen como fuente de revisión de rama, no se inventa un SHA que no se consultó.
- Consumidor: `c2melendez/Academia_Play`, `curriculum/mm110`; HEAD de base observado antes de la rama `85e9c7786107f89b2d9874b035fce7515fb2066b`. Rama candidata `stem/uni-02-amsmath-oracle-guard-20270102`; cambios iniciales en los commits indicados arriba. Coordinador `main`: continuidad disponible, pero la actualización del coordinador y su auditor transversal quedan pendientes hasta recibir el recibo integrado del consumidor.
- Instrumentos: `mm110_acceptance_receipts.py` y `test_uni_amsmath.py` en curriculum/mm110; `uni_receipts.py` es el lector nativo de recibos push/contracts+browser; `implementation_audit.py` reside en main como coordinador y también existe una copia curricular. No se ha ejecutado todavía el lector de recibos para este candidato.
- Dependencias y huellas: revisión de `project_amsmath`, `AMS_CHECKS`, `test_uni_amsmath.py` y recibos U09/U10; la prueba usa recibos sintéticos, por lo que no acredita ejecución real de navegador. `continuity.json` conserva `repo_head_sha=qa_ci_verified_sha=039fd305975a054924fcd7e7aa6eba67828b5a8d`, anterior al HEAD base `85e9c778...`; se registra como cursor obsoleto, sin sobrescribirlo ni obedecer su `next_action` como estado actual.
- Decisión de planificación: no duplicar STEM-05, que mantiene campañas/PR abiertas; ejecutar STEM-02 como trabajo independiente. No se encontró un planificador UNI 7.11 aplicable; `pace.py` es STEM-08/SAC. SAC: `MEASURE_AND_CONTINUE`; no hay ventana comparable compatible para declarar tiempo, ahorro o beneficio.
- Estado separado: implementación observada parcialmente en el consumidor; vigencia de la evidencia REVALIDACIÓN PENDIENTE; aceptación de producto NO ADJUDICADA. Avance neto adjudicado: 0 hasta CI integrada y recibo. Consolidado `desafio-gramatical/qa/stem/Auditoria-STEM-UNI-ADM-SCI.html` pendiente por alcance de solo lectura. Índice/huellas globales y proyección coordinadora pendientes de conciliar después del recibo; no se declara actualización.
- Próxima acción: abrir PR de la rama hacia `curriculum/mm110`, recuperar CI equivalente o esperar la nueva, leer artifacts de contratos y browser, y ejecutar/revisar `uni_receipts.py` contra el checkout exacto. Si el PR merge commit no coincide con el SHA del consumidor, no usar ese run como push E1; esperar push integrado y revalidar. Mantener STEM-05 en su PR activo y no transferir resultados.
