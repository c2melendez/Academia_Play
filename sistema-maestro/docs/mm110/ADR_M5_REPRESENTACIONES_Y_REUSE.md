# ADR M5 — representaciones, laboratorio y exposición

**Estado:** decisión implementada; certificación separada. Aprobación de diseño M5 r1: b50c85191d685307aa2383399d085fb4ec4c3da1a22d8b24f8ddd5e12af8d563. No constituye revisión académica ni empírica.

## Necesidad
F29–F35 requieren traducir entre pares, figuras, razones, ecuaciones y tablas. Una gráfica estática no permite probar desplazamientos ni comparar las propiedades invariantes. No se necesita un motor numérico general, instrumentación externa ni datos estudiantiles de terceros. El modelo lineal es un ejemplo matemático, no un laboratorio físico.

## Decisión
- REUSE: Store de rutas M4, coordinador M3 de examen balanceado, aislamiento del worker polinómico, Fraction y política de progreso. Conservar revisión, bancos y tablas SQLite separados por módulo. No transferir certificaciones.
- EXTEND: organizador HTML/SVG accesible mediante teclado, valores textuales, tablas equivalentes y predicción previa con estímulo explícito; gráfico independiente del reactivo y oculto en práctica autónoma/examen. No usar posición de píxeles como oráculo.
- CREATE: contratos de geometría exacta en mm110_cartesian_checks.py y banco original de M5. No incorporar librería gráfica remota ni duplicar el motor de progreso.

Alternativas: ejercicios textuales solos (alternativa accesible completa, menor carga), gráficas dinámicas sin verificador (no justifican aceptación), motor externo de álgebra/gráfica (costo y superficie adicionales sin necesidad del primer corte). El uso combinado A+B y C permanece dentro de la revisión aprobada.

## Pruebas de escenario
- F29: coordenadas, reflexión, pertenencia; tabla de componentes.
- F30: desplazamientos, hipotenusa y suma de catetos; caso coincidente.
- F31: simetría del segmento y desplazamientos iguales; extremos coincidentes.
- F32: razón firmada, vertical, horizontal y coincidencia.
- F33: ecuación general, puntos tabulados y recta vertical.
- F34: normales, determinante y producto escalar; ejes perpendiculares y clasificación sin clave previa.
- F35: tasa y unidades, dominio acotado; tabla de valores, consulta fuera del dominio.

Pruebas: test_m5_organizers_browser, test_m5_cumulative_browser, test_mm110_m5_oracle, test_mm110_m5_route, test_mm110_course, test_mm110_manifest. La evidencia de ejecución debe vincularse al commit; este ADR no crea PASS. La alternativa sin simulación utiliza los mismos estímulos y contratos; tablas y descripciones apoyan la exploración. Revisión humana de lector de pantalla, zoom, contraste y pedagogía sigue pendiente. Los 21 reactivos E se preservan; ampliación de C2 no cambia sus claves, exposición ni autoridad de dominio. No publicar ni activar Supabase.

## Falsación
Comparar A+B contra B+C con problemas equivalentes, tiempo equiparable, transferencia inédita y retención diferida. Si empeora la comprensión, escala, acceso o transferencia, revisar el organizador. No atribuir eficacia al CI.
