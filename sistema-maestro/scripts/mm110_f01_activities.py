"""Original F01 activities; separate content, exact oracle, and reasoning checks.
No learner identity or persistence. Expected expressions must remain server-side.
"""
from dataclasses import dataclass
from mm110_f01_oracle_worker import compare_isolated as compare

@dataclass(frozen=True)
class Item:
    item_id: str
    mode: str
    family: str
    prompt: str
    expected: str
    reasoning_prompt: str
    choices: tuple
    correct_reason: int
    hints: tuple
    explanation: str
    errors: tuple = ()
    required_form: str = "equivalent"
    retired_from_new_attempts: bool = False

ITEMS = (
    Item("f01-a-sign-positive","learning_path","foundation-sign",
         "Calcula (-3)*(-5). Escribe el resultado como número entero.","15",
         "¿Por qué el resultado tiene ese signo?",
         ("Dos factores negativos producen un positivo","Todo producto es negativo","Se suman los factores"),0,
         ("Compara los signos de ambos factores.","Multiplica sus valores absolutos; signos iguales dan positivo."),
         "Los signos son iguales y 3*5=15; el producto es positivo.",
         (("-15","f01-sign"),),"number"),
    Item("f01-a-fraction-negative","learning_path","foundation-fraction",
         "Calcula (-2/3)*(9/4). Escribe una fracción equivalente al resultado.","-3/2",
         "¿Cómo se determina el producto?",
         ("Se suman numeradores y denominadores","Se multiplican numeradores y denominadores; signos distintos dan negativo","Se cambia el signo a positivo"),1,
         ("Determina primero el signo.","Multiplica 2 por 9 y 3 por 4; simplifica."),
         "El producto es -18/12=-3/2, porque los factores tienen signos distintos.",
         (("3/2","f01-sign"),),"number"),
    Item("f01-b-predict","learning_path","foundation-prediction",
         "Antes de ver el resultado, predice la suma que representa 4 grupos de x+3 unidades.","4x+12",
         "¿Qué productos representan los dos grupos de términos?",
         ("4*x y 3","x y 4*3","4*x y 4*3"),2,
         ("Identifica las dos cantidades dentro de cada grupo.","Multiplica cada cantidad por 4."),
         "Cada uno de los cuatro grupos aporta x y 3 unidades: 4x+12.",
         (("4x+3","f01-omit"),),"expanded"),
    Item("f01-b-group","learning_path","foundation-grouping",
         "Calcula 4(2+5) y escribe su valor entero.","28",
         "¿Cuál es una descomposición equivalente?",
         ("4*2+5","4*2+4*5","4+2+5"),1,
         ("Cuenta los elementos en cuatro grupos de siete.","Distribuye 4 sobre 2 y sobre 5."),
         "Cuatro grupos de siete contienen 28 elementos; 8+20=28.",
         (("13","f01-omit"),),"number"),
    Item("f01-route-expand","learning_path","expansion",
         "Desarrolla 7(2x-3). Escribe el polinomio sin paréntesis.","14x-21",
         "¿Qué operación justifica tu resultado?",
         ("Multiplicar únicamente 2x por 7","Multiplicar ambos términos por 7","Sumar 7 a cada término"),1,
         ("Identifica el factor exterior.","Aplica a(b+c)=ab+ac."),
         "El factor 7 multiplica 2x y -3: los productos son 14x y -21.",
         (("14x-3","f01-omit"),("14x+21","f01-sign")),"expanded"),
    Item("f01-route-repair","learning_path","repair",
         "Corrige la expresión 5x-4 para que sea equivalente a 5(x-4).","5x-20",
         "¿Cuál era el error?",
         ("Se omitió multiplicar el término -4 por 5","Se debía sumar 5 a x","La expresión era válida para todo x"),0,
         ("Compara los términos constantes.","Distribuye 5 también sobre -4."),
         "El término constante correcto es -20, porque 5 multiplica ambos sumandos.",
         (("5x-4","f01-omit"),("5x+20","f01-sign")),"expanded"),
    Item("f01-route-transfer","learning_path","contextual",
         "Se cobra 8 lempiras por unidad de un pedido de x unidades y por 6 unidades adicionales. Escribe el costo total como suma de dos términos.","8x+48",
         "¿Cómo se aplica la tarifa a las unidades del pedido?",
         ("Las unidades adicionales se suman directamente al precio unitario","La misma tarifa se aplica a cada grupo de unidades","Las unidades adicionales no tienen costo"),1,
         ("Separa los dos grupos de unidades.","Calcula cada costo con la tarifa común."),
         "El costo de x unidades es 8x y el de seis unidades es 48; ambos se suman.",
         (("8x+6","f01-omit"),("8x-48","f01-sign")),"expanded"),
    Item("f01-transfer-perimeter","learning_path","contextual",
         "Un rectángulo mide x+5 metros de largo y 3 metros de ancho. Escribe su perímetro como suma de dos términos.","2x+16",
         "¿Qué longitudes deben contarse para obtener el perímetro?",
         ("Porque hay dos lados de cada longitud","Porque se calcula el área","Porque solo se cuentan los lados largos"),0,
         ("Recuerda qué mide el perímetro.","Suma las cuatro longitudes y agrupa términos."),
         "El perímetro es 2(x+5)+2(3)=2x+16 metros.",
         (("2x+8","f01-omit"),("2x+10","f01-omit")),"expanded"),
    Item("f01-transfer-discount","learning_path","contextual",
         "Una tienda aplica un descuento de la cuarta parte al precio de un paquete de x lempiras más un accesorio de 12 lempiras. Escribe el importe final como suma de dos términos.","3/4x+9",
         "¿Cómo se obtiene el importe final después del descuento?",
         ("Se paga únicamente la parte descontada","Se aplica la fracción que queda por pagar a todo el precio original","El descuento solo modifica el precio del paquete"),1,
         ("Si se descuenta 1/4, ¿qué fracción permanece?","Aplica esa fracción al precio total."),
         "Se paga 3/4 del total: (3/4)(x+12)=3/4x+9.",
         (("3/4x+12","f01-omit"),("1/4x+3","f01-identity")),"expanded"),
    Item("f01-transfer-balance","learning_path","contextual",
         "Una cuenta recibe tres cargos idénticos de x+4 lempiras. Representa el cambio de saldo como expresión desarrollada, usando signo negativo para los cargos.","-3x-12",
         "¿Cómo se representa una disminución repetida del saldo?",
         ("Se suma tres veces el importe positivo","Se resta solamente el importe variable","Se representa el total de los cargos con signo de disminución, aplicándolo al importe completo"),2,
         ("Un cargo disminuye el saldo.","Representa tres disminuciones iguales y distribuye el factor."),
         "Los cargos reducen el saldo en -3(x+4)=-3x-12 lempiras.",
         (("-3x+12","f01-sign"),("-3x-4","f01-omit")),"expanded"),
    Item("f01-transfer-reserve-fuel","learning_path","contextual",
         "Un motor consume 2 litros por hora. Funciona x horas por la mañana y media hora por la tarde. Escribe el consumo total como suma de dos términos.","2x+1",
         "¿Qué representa el término constante?",
         ("El consumo de media hora","El consumo de dos horas","El número de horas de la mañana"),0,
         ("La tasa se aplica a ambos tiempos.","Multiplica 2 por 1/2."),
         "El consumo total es 2(x+1/2)=2x+1 litros.",
         (("2x+2","f01-omit"),),"expanded"),
    Item("f01-transfer-reserve-temperature","learning_path","contextual",
         "Durante cada uno de cuatro intervalos, la temperatura baja x+2 grados. Escribe la variación total de temperatura como suma de dos términos.","-4x-8",
         "¿Por qué el factor exterior es negativo?",
         ("Porque x siempre es negativo","Porque una disminución se representa con signo negativo","Porque la temperatura final siempre es negativa"),1,
         ("Distingue la variación de la temperatura final.","Multiplica ambos sumandos por -4."),
         "La variación es -4(x+2)=-4x-8 grados.",
         (("-4x+8","f01-sign"),),"expanded"),
    Item("f01-transfer-reserve-scale","learning_path","contextual",
         "Una maqueta representa a escala 1/5 una longitud real de 10x+15 centímetros. Escribe la longitud de la maqueta como suma de dos términos.","2x+3",
         "¿Cómo se aplica la escala a la longitud?",
         ("Solo al término constante","Solo al término variable","A la longitud completa"),2,
         ("La escala divide toda la longitud entre cinco.","Divide cada término entre cinco."),
         "La longitud de la maqueta es (10x+15)/5=2x+3 centímetros.",
         (("2x+15","f01-omit"),),"expanded"),
    Item("f01-transfer-reserve-sharing","learning_path","contextual",
         "Tres grupos reciben cantidades iguales de material. En total hay 6x-9 unidades, con x entero mayor o igual que 2. Escribe la cantidad de cada grupo como suma de dos términos.","2x-3",
         "¿Qué operación corresponde al reparto equitativo?",
         ("Dividir ambos términos entre tres","Restar tres al total","Dividir únicamente el término variable"),0,
         ("La cantidad total se reparte entre tres grupos.","Divide cada término entre tres."),
         "Cada grupo recibe (6x-9)/3=2x-3 unidades.",
         (("2x-9","f01-omit"),("2x+3","f01-sign")),"expanded"),
    Item("f01-transfer-reserve-bundles","learning_path","contextual",
         "Se preparan seis lotes iguales de material. El total disponible es 54x−66 unidades, con x entero mayor o igual que 2. Escribe el total como seis veces la cantidad por lote, en la forma 6(...).","6(9x-11)",
         "¿Cómo compruebas que la nueva representación conserva el total?",
         ("Al multiplicar seis por ambos términos del paréntesis se recupera el total.","Solo se divide el término variable entre seis.","La constante del total debe quedar sin modificar."),0,
         ("El número de lotes es el factor exterior.","Divide ambos términos entre seis y comprueba distribuyendo."),
         "54x/6=9x y −66/6=−11; seis lotes de 9x−11 unidades reconstruyen el total.",
         (("6(9x-66)","f01-omit"),),"factor6"),
    Item("f01-transfer-reserve-net","learning_path","contextual",
         "Un taller recibe cinco paquetes de 4x+13 piezas y devuelve tres paquetes de 2x+9 piezas, con x entero no negativo. Escribe el cambio neto de inventario como suma de dos términos.","14x+38",
         "¿Cómo se aplica el signo de la devolución?",
         ("Solo se resta el término variable de la devolución.","Cada devolución resta el paquete completo; el signo afecta a todos sus términos.","Las cantidades devueltas se suman a las recibidas."),1,
         ("Representa la entrada y la salida con signos opuestos.","Distribuye 5 y −3 por separado y reúne términos semejantes."),
         "5(4x+13)−3(2x+9)=20x+65−6x−27=14x+38 piezas.",
         (("14x+92","f01-sign"),),"expanded"),
    Item("f01-tutor-inverse","practice_tutor","inverse",
         "Factoriza 18x-12 extrayendo el factor común 6. Usa la forma 6(...).","6(3x-2)",
         "¿Cómo obtienes los términos dentro del paréntesis?",
         ("Divides ambos términos entre 6","Divides solo el término con x","Cambias ambos signos"),0,
         ("Identifica el factor común indicado.","Divide cada término entre 6."),
         "18x/6=3x y -12/6=-2. Al distribuir 6 recuperas el polinomio inicial.",
         (("6(3x-12)","f01-omit"),("6(3x+2)","f01-sign")),"factor6"),
    Item("f01-c-expand-negative","learning_path","expansion",
         "Desarrolla -4(3x-5). Escribe el polinomio sin paréntesis.","-12x+20",
         "¿Por qué la constante es positiva?",
         ("El factor negativo solo afecta a x","El producto (-4)(-5) es positivo","Se suma 4 a 5"),1,
         ("Identifica los signos de cada producto.","Multiplica -4 por 3x y por -5."),
         "(-4)(3x)=-12x y (-4)(-5)=20; ambos productos forman -12x+20.",
         (("-12x-20","f01-sign"),("-12x-5","f01-omit")),"expanded"),
    Item("f01-c-expand-rational","learning_path","expansion",
         "Desarrolla (2/3)(9x+6). Escribe el polinomio sin paréntesis.","6x+4",
         "¿Cómo se aplica el factor fraccionario?",
         ("Solo se divide el término variable","Se multiplica solo la constante","Se multiplica cada sumando por 2/3"),2,
         ("Divide cada sumando entre tres y multiplica por dos.","Calcula (2/3)*9 y (2/3)*6."),
         "(2/3)*9=6 y (2/3)*6=4; el resultado es 6x+4.",
         (("6x+6","f01-omit"),("6x-4","f01-sign")),"expanded"),
    Item("f01-c-repair-sign","learning_path","repair",
         "Un estudiante afirma que -3(2x-7)=-6x-21. Corrige el polinomio desarrollado.","-6x+21",
         "¿Cuál es el error de la propuesta?",
         ("El producto de los dos factores negativos debe ser positivo","El coeficiente de x debe ser positivo","La constante no debe multiplicarse"),0,
         ("Revisa el signo del producto (-3)(-7).","Dos factores negativos dan un producto positivo."),
         "El primer producto es -6x y el segundo es +21; la igualdad propuesta pierde el signo.",
         (("-6x-21","f01-sign"),("-6x-7","f01-omit")),"expanded"),
    Item("f01-c-repair-rational","learning_path","repair",
         "Corrige 4x+8 para que sea equivalente a (1/2)(8x+8). Escribe el polinomio desarrollado.","4x+4",
         "¿Qué paso falta en el desarrollo propuesto?",
         ("Multiplicar 8x por 2","Dividir también la constante entre 2","Cambiar el signo de ambos términos"),1,
         ("El factor 1/2 afecta a toda la suma.","Calcula la mitad de 8."),
         "La mitad de 8x es 4x y la mitad de 8 es 4; el resultado es 4x+4.",
         (("4x+8","f01-omit"),("4x-4","f01-sign")),"expanded"),
    Item("f01-c-inverse-negative","practice_tutor","inverse",
         "Factoriza -24x+18 extrayendo el factor común 6. Usa la forma 6(...).","6(-4x+3)",
         "¿Cómo se comprueba la factorización?",
         ("Se suma 6 a los términos interiores","Se multiplica únicamente el término variable","Se distribuye 6 sobre ambos términos"),2,
         ("Divide -24x y 18 entre 6.","Comprueba multiplicando cada cociente por 6."),
         "-24x/6=-4x y 18/6=3; distribuir 6 recupera -24x+18.",
         (("6(-4x+18)","f01-omit"),("6(4x+3)","f01-sign")),"factor6"),
    Item("f01-c-inverse-rational","practice_tutor","inverse",
         "Factoriza 9x-3 extrayendo el factor indicado 6, permitiendo fracciones dentro del paréntesis. Usa 6(...).","6(3/2x-1/2)",
         "¿Qué operación conserva la expresión original?",
         ("Dividir ambos términos entre 6, aunque resulten fracciones","Dividir solo el término constante","Redondear los cocientes a enteros"),0,
         ("El factor indicado no exige cocientes enteros.","Simplifica 9/6 y -3/6."),
         "9x/6=3/2x y -3/6=-1/2. Al distribuir 6 se recuperan ambos términos.",
         (("6(3/2x-3)","f01-omit"),("6(3/2x+1/2)","f01-sign")),"factor6"),
    Item("f01-c-expand-trinomial","learning_path","expansion",
         "Desarrolla -2(3x+5-8). Escribe el polinomio reducido sin paréntesis.","-6x+6",
         "¿Qué propiedad permite reducir primero los términos constantes?",
         ("La suma de constantes conserva la expresión","El factor solo afecta a x","Los signos negativos se eliminan"),0,
         ("Agrupa 5 y -8.","Distribuye -2 sobre 3x y -3."),
         "5-8=-3; entonces -2(3x-3)=-6x+6.",
         (("-6x-6","f01-sign"),("-6x-3","f01-omit")),"expanded"),
    Item("f01-c-repair-nested","learning_path","repair",
         "Corrige 2(3x-4)-5=6x-3. Escribe el miembro izquierdo desarrollado y reducido.","6x-13",
         "¿Qué ocurre con el término -5 exterior?",
         ("Se multiplica por 2","Se suma al término constante -8","Se cancela con -4"),1,
         ("Distribuye solo dentro del paréntesis.","Combina -8 y -5."),
         "2(3x-4)-5=6x-8-5=6x-13.",
         (("6x-3","f01-sign"),("6x-9","f01-omit")),"expanded"),
    Item("f01-c-inverse-combine","practice_tutor","inverse",
         "Reduce 12x-18+6x y extrae el factor indicado 6. Usa 6(...).","6(3x-3)",
         "¿Qué debes hacer con los términos semejantes?",
         ("Dividir solo 12x entre 6","Sumar 12x y 6x sin conservar -18","Reducir los términos semejantes y dividir ambos términos entre 6"),2,
         ("Combina 12x y 6x.","Divide 18x y -18 entre 6."),
         "12x+6x=18x; 18x-18=6(3x-3).",
         (("6(2x-3)","f01-omit"),("6(3x+3)","f01-sign")),"factor6"),
    Item("f01-exam-rational","exam_preparation","rational-identity",
         "Desarrolla (-3/4)(8x-12). Escribe el polinomio sin paréntesis.","-6x+9",
         "¿Cómo determinas el signo del término constante?",
         ("El producto de dos negativos es positivo","Todo producto con fracciones es positivo","El signo de -12 se elimina sin multiplicar"),0,
         (),
         "(-3/4)(8x)=-6x y (-3/4)(-12)=9.",
         (("-6x-9","f01-sign"),("-6x-12","f01-omit")),"expanded"),
    Item("f01-exam-repair","exam_preparation","exam-repair",
         "Verifica si 3(4x-7)+2=12x-19 es una identidad. Escribe el miembro izquierdo desarrollado y reducido.","12x-19",
         "¿Es correcta la igualdad dada?",
         ("Sí: se distribuye dentro del paréntesis y se combina después el término exterior","No: el 2 también se multiplica por 3","No: el término exterior debe restarse en lugar de sumarse"),0,(),
         "La igualdad dada es válida: 3(4x-7)+2=12x-21+2=12x-19.",
         (("12x-15","f01-omit"),("12x-23","f01-sign")),"expanded"),
    Item("f01-exam-inverse","exam_preparation","exam-inverse",
         "Extrae el factor indicado 6 de 30x-42. Usa 6(...).","6(5x-7)",
         "¿Qué comprueba que la factorización es válida?",
         ("Sumar 6 a ambos términos","Multiplicar 6 por cada término interior","Dividir únicamente el coeficiente variable"),1,(),
         "30x/6=5x y -42/6=-7; la distribución recupera 30x-42.",
         (("6(5x-42)","f01-omit"),("6(5x+7)","f01-sign")),"factor6"),
    Item("f01-exam-context","exam_preparation","exam-context",
         "Una máquina produce 5 piezas por minuto. Funciona x minutos y luego 8 minutos adicionales. Escribe el total como suma de dos términos.","5x+40",
         "¿Qué representa el término constante de tu expresión?",
         ("Es el tiempo total","Es la cantidad producida durante x minutos","Es el producto de la tasa por los ocho minutos adicionales"),2,(),
         "La producción de ambos intervalos es 5x+5(8)=5x+40 piezas.",
         (("5x+8","f01-omit"),("5x-40","f01-sign")),"expanded"),
    Item("f01-exam-combined","exam_preparation","exam-combined",
         "Desarrolla y reduce -5(2x-3)-4. Escribe el polinomio sin paréntesis.","-10x+11",
         "¿Qué ocurre con el término -4 exterior?",
         ("Se resta del término constante obtenido después de distribuir","Se multiplica por -5","Se suma a -3 antes de distribuir"),0,(),
         "Al distribuir resulta -10x+15; después se resta 4, obteniendo -10x+11.",
         (("-10x-19","f01-sign"),("-10x+35","f01-omit")),"expanded"),
    Item("f01-exam-rational-b","exam_preparation","rational-identity",
         "Desarrolla (5/6)(12x-18). Escribe el polinomio sin paréntesis.","10x-15",
         "¿Cómo se obtiene la constante?",
         ("Se conserva -18","Se multiplica -18 por 5/6","Se cambia el signo de -18"),1,(),
         "El factor 5/6 multiplica ambos términos: 10x-15.",
         (("10x-18","f01-omit"),("10x+15","f01-sign")),"expanded"),
    Item("f01-exam-repair-b","exam_preparation","exam-repair",
         "Corrige -2(5x+4)+3=-10x+11. Escribe el miembro izquierdo desarrollado.","-10x-5",
         "¿Cuál es el error en la constante propuesta?",
         ("Se debe multiplicar 3 por -2","Se debe conservar +4","El factor exterior multiplica cada término interior; después se suma el término que está fuera del paréntesis"),2,(),
         "Distribuir da -10x-8; sumar 3 produce -10x-5.",
         (("-10x+11","f01-sign"),("-10x+7","f01-omit")),"expanded"),
    Item("f01-exam-inverse-b","exam_preparation","exam-inverse",
         "Extrae el factor indicado 6 de -42x+24. Usa 6(...).","6(-7x+4)",
         "¿Qué operación debes aplicar a los dos términos?",
         ("Dividir ambos entre 6 conservando los signos","Dividir solo la constante","Multiplicar ambos por 6"),0,(),
         "Los cocientes son -7x y 4; distribuir 6 recupera -42x+24.",
         (("6(7x+4)","f01-sign"),("6(-7x+24)","f01-omit")),"factor6"),
    Item("f01-exam-context-b","exam_preparation","exam-context",
         "Un depósito pierde 3 litros por minuto durante x minutos y otros 4 minutos. Escribe la variación total como suma de dos términos.","-3x-12",
         "¿Por qué ambos términos representan pérdidas?",
         ("Porque el tiempo es negativo","Porque la tasa de variación es -3 en ambos intervalos","Porque el depósito termina vacío"),1,(),
         "La variación es -3(x+4)=-3x-12 litros.",
         (("-3x+12","f01-sign"),("-3x-4","f01-omit")),"expanded",True),
    Item("f01-exam-context-c","exam_preparation","exam-context",
         "Un depósito pierde 7 litros por minuto durante x minutos y otros 5 minutos. Escribe la variación total como suma de dos términos.","-7x-35",
         "¿Por qué ambos términos representan pérdidas?",
         ("Porque el tiempo es negativo","Porque la tasa de variación es -7 en ambos intervalos","Porque el depósito termina vacío"),1,(),
         "La variación es -7(x+5)=-7x-35 litros.",
         (("-7x+35","f01-sign"),("-7x-5","f01-omit")),"expanded"),
    Item("f01-exam-combined-b","exam_preparation","exam-combined",
         "Desarrolla y reduce 4(2x-7)+9. Escribe el polinomio sin paréntesis.","8x-19",
         "¿Qué sucede con el 9 exterior?",
         ("Se multiplica por 4","Se añade dentro del paréntesis antes de distribuir","Se suma al término constante obtenido después de distribuir"),2,(),
         "4(2x-7)+9=8x-28+9=8x-19.",
         (("8x+8","f01-sign"),("8x+1","f01-omit")),"expanded"),
    Item("f01-a-sign-recovery","learning_path","foundation-sign",
         "Calcula (-4)*(-6). Escribe un entero y justifica el signo del producto.","24",
         "¿Qué determina el signo del producto?",
         ("El producto de dos factores negativos es positivo.","Solo el segundo signo determina el resultado.","La multiplicación conserva siempre el signo negativo."),0,
         ("Compara los signos de los dos factores.","Multiplica 4 por 6 y aplica la regla de signos."),
         "(-4)(-6)=24: ambos factores son negativos.",(("-24","f01-sign"),),"number"),
    Item("f01-a-fraction-recovery","learning_path","foundation-fraction",
         "Calcula (5/6)*(-9/10). Escribe una fracción equivalente al producto.","-3/4",
         "¿Qué procedimiento conserva el valor exacto?",
         ("Multiplicar numeradores y denominadores con sus signos y simplificar.","Sumar los numeradores y los denominadores.","Multiplicar solo los numeradores."),0,
         ("Determina el signo antes de calcular.","Reduce 5/10 y 9/6 o multiplica y simplifica."),
         "El producto es -45/60=-3/4; los signos son distintos.",(("3/4","f01-sign"),),"number"),
    Item("f01-b-group-recovery","learning_path","foundation-grouping",
         "Hay 6 cajas, cada una con 3 piezas rojas y 4 azules. Calcula el total de piezas.","42",
         "¿Qué descomposición representa el total?",
         ("6*3+6*4","6*3+4","6+3+4"),0,
         ("Identifica las dos cantidades presentes en cada caja.","Cada cantidad se repite seis veces."),
         "6(3+4)=18+24=42; el 6 multiplica a ambos grupos.",(("22","f01-omit"),),"number"),
    Item("f01-b-predict-recovery","learning_path","foundation-prediction",
         "Predice la expresión desarrollada para 3 grupos que contienen 2x+5 unidades cada uno.","6x+15",
         "¿Qué productos representan las cantidades?",
         ("3*2x y 3*5","3*2x y 5","2x y 3*5"),0,
         ("Distingue las dos cantidades de cada grupo.","Distribuye 3 en ambos sumandos."),
         "3(2x+5)=6x+15. Cada grupo aporta 2x y 5.",(("6x+5","f01-omit"),),"expanded"),
)
INDEX = {i.item_id:i for i in ITEMS}

def _form_ok(item, answer):
    import re
    s = answer.strip().replace("−","-")
    if item.required_form == "number":
        return bool(re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+)?",s))
    if item.required_form == "expanded":
        # F01 linear expanded form: signed integer/rational monomials and constant.
        return bool(re.fullmatch(r"[+-]?\s*(?:[0-9]+(?:/[0-9]+)?\s*)?x\s*[+-]\s*[0-9]+(?:/[0-9]+)?",s)
                    or re.fullmatch(r"[+-]?\s*[0-9]+(?:/[0-9]+)?\s*[+-]\s*(?:[0-9]+(?:/[0-9]+)?\s*)?x",s))
    if item.required_form == "factor6":
        return bool(re.fullmatch(r"6\s*\([^()]+\)",s))
    return True

def public_item(item_id):
    i = INDEX[item_id]
    return {"item_id":i.item_id,"mode":i.mode,"family":i.family,
            "prompt":i.prompt,"reasoning_prompt":i.reasoning_prompt,"choices":list(i.choices)}

def hint(item_id, index):
    i = INDEX[item_id]
    if i.mode == "exam_preparation":
        raise ValueError("No hints in exam")
    if type(index) is not int or not 0 <= index < len(i.hints):
        raise ValueError("Invalid hint index")
    return {"text":i.hints[index],"assisted":True}

def assess(item_id, answer, reason_choice, assisted=False):
    i = INDEX[item_id]
    if type(assisted) is not bool:
        raise ValueError("assisted must be boolean")
    verdict = compare(answer,i.expected)
    reason_ok = type(reason_choice) is int and reason_choice == i.correct_reason
    diagnostic = None
    accepted = False
    if verdict.status == "INCONCLUSIVE":
        feedback = "No se pudo comprobar la respuesta. Intenta nuevamente; no se registra un error conceptual."
    elif verdict.reason == "INVALID_FORMAT_OR_DOMAIN":
        feedback = "Revisa el formato: usa x, enteros o fracciones con denominador distinto de cero y operaciones admitidas."
    elif verdict.status == "VERIFIED":
        if not _form_ok(i,answer):
            feedback = "La expresión es equivalente, pero aún no tiene la forma solicitada."
        elif not reason_ok:
            feedback = "La expresión es equivalente. Revisa la justificación de la operación."
        else:
            feedback = i.explanation
            accepted = True
    else:
        for wrong, code in i.errors:
            if compare(answer,wrong).status == "VERIFIED":
                diagnostic = code
                break
        feedback = {"f01-omit":"Revisa si multiplicaste cada sumando por el factor exterior.",
                    "f01-sign":"Revisa la regla de signos de cada producto."}.get(diagnostic,"Revisa los productos y las operaciones indicadas.")
    # Exam feedback must be deferred by the future exam controller. This
    # function is internal only, not a public HTTP endpoint.
    return {"oracle_status":verdict.status,"oracle_reason":verdict.reason,
            "accepted":accepted,"reasoning_correct":reason_ok,"assisted":assisted,
            "eligible_evidence":accepted and not assisted and i.mode!="exam_preparation" and not i.family.startswith("foundation-"),
            "diagnostic_hypothesis":diagnostic,"feedback":feedback}
