# MM-110 — M3 Ecuaciones: propuesta de diseño r1

Estado DESIGN_PROPOSED / E3. No constituye aprobación humana, sílabo oficial, certificación docente ni implementación. F14–F21 son familias candidatas; no se incorporan al manifiesto operativo hasta aprobar esta revisión. Prerrequisitos M0/F01, M1/F02–F07, M2/F08–F13. SQLite local; sin publicar currículo ni modificar Supabase. El curso comprende diez módulos reconstruidos, no ocho familias solamente.

## Evidencia y límites de adopción

- MM110_RECONSTRUCCION_CURRICULAR.json, C2, S2/S3: expresiones, ecuaciones e inecuaciones corroboradas históricamente, vigencia no acreditada; unidad M3 equivalencia, verificación y aplicaciones. El sílabo propuesto repite ese alcance. Sistemas y complejos C5 sin resolución.
- Larson, Precálculo 8.ª edición, A.5: A49–A51 (PDF 859–861) ecuación, identidad, equivalencia, lineales y fraccionarias; A52–A55 (862–865) cuadráticas por factorización, raíces, completar cuadrados y fórmula; A56 (866) polinomios superiores, evitar dividir por factor variable; A57–A58 (867–868) radicales, soluciones extrañas, valor absoluto; A61–A62 (871–872) aplicaciones propuestas (A61 inspeccionada, A62 citada por A49, pendiente cotejo). Lectura textual directa; símbolos OCR imperfectos; ejemplos propios.
- Swokowski y Cole, Álgebra y trigonometría con geometría analítica 13.ª edición: 2.1 pp.56–61 (PDF 75–80) equivalencia y resolución; 2.2 pp.64–71 (83–90) planteamiento y verificación de aplicaciones; 2.3 pp.75–83 (94–102) cuadráticas, completar cuadrados, fórmula y aplicaciones; 2.5 pp.94–100 (113–119) otros tipos, valor absoluto, potencias, radicales y sustitución. Lectura textual directa; 2.4 complejos y 2.6 desigualdades fuera de esta revisión.
- Diseño fundacional: reutilizar patrón de predicción, comparación de pasos, retirada de ayudas, razonamiento y transferencia de M0–M2. La hipótesis de transferencia exige contrastar desempeño en ítems inéditos; no inferir eficacia local de bibliografía ni de CI.

DETERMINADO: solución satisface la ecuación original y su dominio; transformación reversible conserva conjunto solución; dividir por cero no está permitido; elevar al cuadrado requiere verificar candidatos. DEDUCIBLE: ocho familias y orden propuesto, reutilización de normalizadores y organizadores. AMBIGUO: profundidad y vigencia institucional, complejos, sistemas, radicales múltiples, ecuaciones paramétricas generales, polinomios de raíces algebraicas arbitrarias; no se declaran cubiertos.

## Familias, fundamentos y alternativas

| Familia candidata | Fundamento y puente | Alternativa manipulable | Alternativa de comparación/reparación | Alternativa sin simulación |
|---|---|---|---|---|
| F14 Ecuaciones lineales y equivalencia | F01/F03; igualdad y operaciones reversibles | Balanza algebraica con ambos miembros | Detectar división nula y distinguir identidad, contradicción y solución única | Resolver y verificar ambos miembros |
| F15 Cuadráticas por factorización y raíz | F05/F06/F12; producto cero y dos signos | Tarjetas de factores y recta de raíces | Comparar extracción de raíz con pérdida del signo negativo | Resolver por factorización o extracción y sustituir |
| F16 Completar cuadrado y fórmula | F05/F12; mitad del coeficiente, discriminante | Cuadrado de área para completar | Reparar signo del discriminante y comparar métodos | Derivar fórmula, clasificar y resolver exacto |
| F17 Ecuaciones racionales | F08–F11; MCD y restricciones | Tabla de exclusiones y eliminación de denominadores | Detectar candidato excluido o identidad restringida | Multiplicar por MCD no nulo y verificar original |
| F18 Polinomiales de grado superior y reducibles | F06/F07/F15; producto cero y sustitución u=x² | Árbol de factores, sustitución y retorno | Detectar raíz perdida al dividir por x; descartar u negativo | Factorizar, resolver factores y comprobar conjunto |
| F19 Ecuaciones radicales | F12; raíz principal y signo del otro miembro | Árbol de candidatos y filtro de dominio/signo | Comparar original con cuadrado; rechazar solución extraña | Aislar raíz, elevar al cuadrado, verificar |
| F20 Ecuaciones de valor absoluto | F12; distancia no negativa | Recta de distancias al centro | Refutar rama omitida o distancia negativa | Resolver dos ramas, caso cero y caso imposible |
| F21 Aplicaciones y modelación | F14–F20; unidades y restricciones físicas | Tabla de cantidades y modelo con parámetro editable | Comparar ecuación correcta con modelo dimensionalmente inválido | Definir incógnita, plantear, resolver, filtrar e interpretar |

Decisión propuesta: combinar organizadores breves, predicción, explicación causal y una ruta simbólica completa accesible. Laboratorio solo si aporta comprensión; no construir simulación redundante. No introducir gráficas de funciones como prerrequisito de M3; M5–M9 permanecen posteriores.

## Contrato de oráculos exactos

- Entrada acotada y gramática permitida, proceso aislado; reutilizar normalizador Q[x], pares racionales, dominio original y verificación radical de M1/M2 tras inspección. Distinguir REJECTED de INCONCLUSIVE. No evaluar por muestreo ni usar flotantes. Respuesta de conjunto solución sin orden ni multiplicidad; conjunto vacío e identidad explícitos.
- F14: ecuaciones afines en una variable sobre R, coeficientes racionales; resolver ax+b=0 y separar a=0,b=0 (R) de a=0,b distinto de 0 (vacío). Verificar equivalencia de pasos admitidos y resultado.
- F15/F16: cuadráticas con coeficientes racionales, discriminante exacto; D<0 vacío en R, D=0 una raíz, D>0 dos raíces reales exactas, racionales o a+b*sqrt(d) con d entero positivo libre de cuadrados. No aceptar aproximaciones como igualdad. Verificar conjunto completo, no solo candidatos individuales. Pedir método cuando sea objetivo y comprobar evidencia de ese método; no inferirlo del resultado.
- F17: dominio de ambas expresiones racionales, diferencia en Q[x], conjunto solución de numerador compatible con exclusiones; identidad restringida representa R menos conjunto finito. Primer corte denominadores totalmente factorizables en lineales racionales, numerador grado <=2 o factorización exacta comprobable. Sin demostración de totalidad de raíces, INCONCLUSIVE.
- F18: polinomios acotados con factorización completa en factores lineales racionales o cuadráticos exactos; bicuadráticas mediante u=x² con raíces u racionales y u>=0. Cero como raíz si corresponde, multiplicidad no duplica respuesta. Fuera de alcance raíces de grado arbitrario y radicales anidados.
- F19: sqrt(P(x))=Q(x), P de grado <=2 y Q afín; resolver P−Q²=0, comprobar P>=0 y Q>=0 exactamente, incluyendo candidato extráneo. Primer corte candidatos racionales, identidad tras cuadrar con condiciones no resueltas INCONCLUSIVE. No afirmar cubrir dos radicales ni índices generales.
- F20: abs(ax+b)=c racional, a no nulo; c negativo vacío, cero una raíz, positivo dos ramas. Casos constantes explícitos o INCONCLUSIVE si no implementados.
- F21: modelo lineal/cuadrático de una variable, parámetros racionales, dominio contextual declarado, unidades compatibles y solución exacta. El oráculo no infiere unidades ni ecuación de texto libre: validar campos estructurados y comprobar modelo y solución contra una especificación independiente.

## Casos originales de aceptación (no son banco operativo)

F14: 5(2x−3)=3x+6 -> {3}; 2(x+1)=2x+2 -> R; 2(x+1)=2x+3 -> vacío.
F15: (x−2)(x+7)=0 -> {-7,2}; (x−5)²=9 -> {2,8}.
F16: x²−4x+1=0 -> {2−sqrt(3),2+sqrt(3)}; 3x²+2x+4=0 -> vacío real.
F17: (x²−49)/(x−7)=14 -> candidato 7 excluido, vacío; (x²−16)/(x−4)=x+4 -> R menos {4}.
F18: x⁴−13x²+36=0 -> {-3,-2,2,3}; x(x−4)(x+2)=0 -> {-2,0,4}.
F19: sqrt(3x+10)=x -> candidatos -2 y 5, solo 5; sqrt(x+3)=-2 -> vacío.
F20: |2x−6|=8 -> {-1,7}; |x+2|=-1 -> vacío.
F21: presupuesto 135, cargo fijo 15 y 8 por unidad -> 15 unidades; rectángulo de ancho x>0 y largo x+3, área 40 -> ancho 5, no -8. Casos sintéticos, no copiados.

## Evaluación, evidencia y salida

A/B asistidos y repaso libre sin crédito; C1/C2 dos operaciones cognitivas distintas más T transferencia inédita, respuesta matemática y justificación, evaluación independiente por oráculo. Examen separado por familia y acumulativo, corrección diferida, registro de exposición e idempotencia; diagnóstico complementario por subhabilidad distinto del dominio. Definir al menos dos variantes inéditas por subhabilidad registrada y banco de examen independiente; no imponer número total curricular ficticio. Añadir oportunidades cuando se agota un banco sin conceder dominio. Mantener identidad y acceso monotónico del piloto integrado; no transferir evidencia de otros módulos. Añadir casos negativos, límites de cómputo, persistencia, teclado y móvil, axe, prueba E2E de prerrequisitos y aislamiento. G-SOURCE parcial, G-DESIGN exige aprobación exacta, G-ORACLE/G-PEDAGOGY/G-REGRESSION por ejecución real; revisión manual, docente, empírica y publicación independientes pendientes. No declarar DONE_TECHNICAL sin despliegue. M0–M2 siguen en desarrollo y M3 no se incorpora al manifiesto hasta autorización. Alcance de M4–M9, catálogo universitario y denominador total de competencias por definir.
