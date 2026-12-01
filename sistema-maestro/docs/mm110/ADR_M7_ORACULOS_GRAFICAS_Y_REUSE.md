# ADR M7 — oráculos, representaciones y reutilización

Estado: implementación inicial del diseño M7 r1 aprobado; no constituye cierre de gates.

REUSE: gramática polinómica normalizada, división sintética y candidatos racionales M1/M2, raíz cuadrática exacta M3, factor proof y regiones de signo M4, álgebra de intervalos, racionales y pares M5/M6, worker aislado, ruta SQLite y política de exposición/examen acumulativo. Sin transferencia de PASS.

EXTEND: oráculo de graficación exacto M7 para grado hasta 8, forma de cuadrado completado, raíces racionales completas cuando se prueba el producto, factores cuadráticos de discriminante negativo, órdenes de polo y hueco, cociente/resto, signos y optimización acotada. Los casos de completitud no demostrada son INCONCLUSIVE. Para cruce de asíntota se comprueba el resto y dominio; se admite recta coincidente en el dominio si el resto es cero. No se infieren raíces o giros por muestreo.

CREATE acotado: ocho organizadores de predicción/manipulación con tablas equivalentes. Renderizador SVG ilustrativo para F47/F50, separa caminos en todas las exclusiones, marca huecos; no expone claves de examen. Ventana y escala no son prueba de conducta final. F44 muestra vértice y puntos simétricos; F49 cambia cociente horizontal/oblicuo; F51 contrasta área continua con dominio restringido (máximo no alcanzado) y lotes discretos. No se agrega un CAS general.

Inventario: 104 ítems, 24 subhabilidades con dos variantes autónomas por subhabilidad, 16 transferencias y 24 E reservados. Los estímulos siguen contrato limitado y no acreditan diversidad semántica total. G-LAB: revisar pertinencia del organizador como experiencia integrada, no declarar PASS o N/A sin autoridad; no se ofrece laboratorio certificado independiente. Accesibilidad manual, revisión docente y empírica siguen separadas.

Fuente: diseño M7 aprobado 4b2bcf754fba5c9c42770349a25fa3bcc697d388a6a43fb1c00e38d39a36bd06. Cotejo visual completo de fuentes y vigencia institucional pendientes. SQLite conservado; no cambios de Supabase, Render, credenciales ni recursos pagos.
