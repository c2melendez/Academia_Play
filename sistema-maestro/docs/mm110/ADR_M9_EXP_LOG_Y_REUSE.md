# ADR M9 — funciones exponenciales, logaritmos y reutilización

Estado: implementación inicial de la revisión M9 r1 autorizada. No acredita aceptación curricular ni cierre de MM-110.

REUSE: normalización polinómica, radicales exactos M1–M3, intervalos/signos M4, representaciones gráficas M5–M8, worker limitado, SQLite por familia, exposición E y examen balanceado, sesión y acceso monotónico. No transferir PASS de otra familia ni de SCI.

EXTEND: oráculo independiente del banco para potencias racionales positivas, razones/diferencias, gráficas transformadas, logaritmos como inversas, dominio de argumentos, expansión/condensación, cambio de base, ecuaciones y modelos. Para bases racionales se representan logaritmos por vectores de valoraciones primas; una combinación nula se prueba por factorización. Una razón no racional se escribe n|d para ln(n)/ln(d), con equivalencia por proporcionalidad de vectores, no CAS general. e permanece simbólico. Raíces de ecuaciones logarítmicas: se exige prueba de completitud del conjunto racional o discriminante negativo y filtro original. Casos no soportados devuelven INCONCLUSIVE, no aceptación aproximada. Redondeo certificado de trascendentes no está implementado ni solicitado por los ítems actuales: no habilitarlo antes de pruebas con cotas demostrables. Expresiones con e, radicales y cocientes logarítmicos se limitan a la gramática anunciada. Recuperación continua con tiempo irracional fuera del contrato de intervalos racionales queda INCONCLUSIVE.

CREATE acotado: ocho organizadores de predicción, comparación de razón y diferencia, gráficas de exponencial/logaritmo, reflexión con escalas iguales, recta de dominio estricto, leyes con argumentos originales, nivel de ecuaciones, filtrado de raíces, modelos discretos/continuos y recuperación de salida. Gráficas y aproximaciones son solo exploración visual, no oráculo ni evidencia de dominio. F61/F63 exponen únicamente parámetros originales para estímulos de examen. No claves ni anotaciones de respuesta. Accesibilidad manual pendiente.

Inventario: 122 ítems originales, 98 de aprendizaje, 24 E, 33 subhabilidades con dos variantes autónomas, 16 T. Comprobación matemática independiente JS sobre blob 27f7f4d3d500c63b3f32c7842d25d0d51f3b0114: 122/122 claves, racionales BigInt, potencias verificadas por elevar ambos lados, raíces cuadráticas exactas, partición en todos los cortes, identidades logarítmicas por factores primos. No equivale a CI Python/HTTP/navegador ni revisión de diversidad semántica. G-LAB requiere decisión de pertinencia; sin PASS automático. 

Fuente: M9 r1 exacta b58fe6d2467013ea2aece28d4647daac7e29700f01dd4cacd9f018354ff28157. Consulta selectiva Larson/Swokowski/Sullivan y cotejo visual parcial documentados. Vigencia, cobertura definitiva y evaluación docente/empírica pendientes. SQLite conservado; sin cambios de BD remota, despliegue, credenciales ni costos.

Macro: 10/10 módulos propuestos iniciados; 67 objetivos/rutas, 1120 variantes registradas. El denominador aprobado y las competencias aceptadas siguen UNKNOWN. Próxima unidad de trabajo: verificación correctiva M9 y auditoría integral M0–M9 por evidencia, no promoción automática por volumen.

## Extensión F67 — comparación controlada de modelos

EXTEND sobre el organizador existente, sin nuevo motor ni autoridad de dominio: mismo valor inicial, tasa y horizonte. Aditivo y multiplicativo en días enteros; capitalización periódica (solo fechas de saldo) frente a continua, con tabla equivalente y etiquetas textuales. Los números redondeados son exploración; el oráculo exacto existente sigue gobernando los reactivos independientes F67. Regresión móvil nueva verifica coincidencia inicial, divergencia posterior, frecuencia, tasas efectivas, teclado, tabla, ausencia de avance en dominio y axe. Pendiente CI del cambio y revisión manual/docente/empírica. No implica G-LAB PASS.

Corrección de reflujo F67: el selector de modelos con opciones largas no puede exceder el ancho disponible. Se conserva la comprobación anterior y se añade la de 320 px, sin ocultar desbordamientos ni cambiar fórmulas. Pendiente CI.
