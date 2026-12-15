"""Independent exact fixtures; guided evidence cannot promote curricular mastery."""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_guided_bridges import (GROUPS,SUPPLEMENTS,ALL_GROUPS,Store,exact,answer_text,check,
    BUILD_REVIEW_HINTS,BUILD_REVIEW_OVERRIDES,WITHDRAWAL_REVISIONS,WITHDRAWAL_REVISION,build_review_hint)
REVISED_WITHDRAWAL_ANSWERS={
    "F11":"[-4,-4] union [-1,-1] union [7,7]",
    "F26":"(-inf,-3] union (2,7) union (7,inf)",
    "F37":"[-8,-8] union [2,2]",
    "F40":"[-2,4)",
    "F45":"2",
    "F50":"[-4,-4] union [1,1]",
    "F55":"[-6,-6] union [2,2]",
    "F58":"53",
    "F64":"(8,inf)",
}
FIXTURES={
  "F01": {
    "prediction": "21",
    "rows": [
      "6",
      "15",
      "21"
    ],
    "withdrawal": "20"
  },
  "F02": {
    "prediction": "2",
    "rows": [
      "0",
      "4",
      "0",
      "-5"
    ],
    "withdrawal": "1"
  },
  "F03": {
    "prediction": "-8",
    "rows": [
      "2",
      "-8",
      "9"
    ],
    "withdrawal": "5"
  },
  "F04": {
    "prediction": "5",
    "rows": [
      "2",
      "8",
      "-3",
      "-12"
    ],
    "withdrawal": "-13"
  },
  "F05": {
    "prediction": "6",
    "rows": [
      "1",
      "3",
      "3",
      "9"
    ],
    "withdrawal": "-14"
  },
  "F06": {
    "prediction": "2",
    "rows": [
      "2",
      "3",
      "6",
      "9"
    ],
    "withdrawal": "-3"
  },
  "F07": {
    "prediction": "9",
    "rows": [
      "2",
      "4",
      "7",
      "14",
      "9"
    ],
    "withdrawal": "2"
  },
  "F08": {
    "prediction": "2",
    "rows": [
      "3",
      "-2",
      "1"
    ],
    "withdrawal": "7"
  },
  "F09": {
    "prediction": "1",
    "rows": [
      "2",
      "-5",
      "3",
      "5"
    ],
    "withdrawal": "6"
  },
  "F10": {
    "prediction": "2",
    "rows": [
      "2",
      "3",
      "2",
      "1"
    ],
    "withdrawal": "4"
  },
  "F11": {
    "prediction": "10/3",
    "rows": [
      "5/6",
      "1/4",
      "4",
      "10/3"
    ],
    "withdrawal": "4/5"
  },
  "F12": {
    "prediction": "6",
    "rows": [
      "-6",
      "36",
      "6"
    ],
    "withdrawal": "11"
  },
  "F13": {
    "prediction": "6",
    "rows": [
      "7",
      "-1",
      "1",
      "0",
      "-1",
      "6"
    ],
    "withdrawal": "9"
  },
  "F14": {
    "prediction": "4",
    "rows": [
      "0",
      "12",
      "1",
      "4",
      "17"
    ],
    "withdrawal": "6"
  },
  "F15": {
    "prediction": "2",
    "rows": [
      "4",
      "-2",
      "0",
      "0"
    ],
    "withdrawal": "[-7,-7] union [7,7]"
  },
  "F16": {
    "prediction": "9",
    "rows": [
      "3",
      "9",
      "16",
      "64",
      "-7",
      "1"
    ],
    "withdrawal": "[-1,-1] union [5,5]"
  },
  "F17": {
    "prediction": "0",
    "rows": [
      "3",
      "3",
      "0"
    ],
    "withdrawal": "vacio"
  },
  "F18": {
    "prediction": "3",
    "rows": [
      "0",
      "9",
      "-3",
      "3"
    ],
    "withdrawal": "[-4,-4] union [0,0] union [4,4]"
  },
  "F19": {
    "prediction": "1",
    "rows": [
      "-1",
      "2",
      "-1",
      "4",
      "2"
    ],
    "withdrawal": "[3,3]"
  },
  "F20": {
    "prediction": "2",
    "rows": [
      "3",
      "5",
      "-2",
      "8",
      "5"
    ],
    "withdrawal": "[-8,-8] union [4,4]"
  },
  "F21": {
    "prediction": "8",
    "rows": [
      "18",
      "7",
      "56",
      "8",
      "74"
    ],
    "withdrawal": "6"
  },
  "F22": {
    "prediction": "2",
    "rows": [
      "-3",
      "2",
      "0",
      "4",
      "(0,2)"
    ],
    "withdrawal": "[1,1]"
  },
  "F23": {
    "prediction": "2",
    "rows": [
      "-6",
      "-3",
      "2",
      "[2,inf)"
    ],
    "withdrawal": "(-inf,4)"
  },
  "F24": {
    "prediction": "3",
    "rows": [
      "(-1,inf)",
      "(-inf,3]",
      "(-1,3]"
    ],
    "withdrawal": "(-inf,-2) union [5,inf)"
  },
  "F25": {
    "prediction": "2",
    "rows": [
      "-2",
      "1",
      "-1",
      "1",
      "1",
      "[-2,inf)"
    ],
    "withdrawal": "(-inf,-3)"
  },
  "F26": {
    "prediction": "2",
    "rows": [
      "1",
      "-2",
      "3",
      "1",
      "-1",
      "-1",
      "1",
      "(-2,1) union (1,3]"
    ],
    "withdrawal": "(-inf,-1) union (4,inf)"
  },
  "F27": {
    "prediction": "-1",
    "rows": [
      "2",
      "3",
      "-1",
      "5",
      "(-1,5)"
    ],
    "withdrawal": "(-inf,-5] union [3,inf)"
  },
  "F28": {
    "prediction": "9",
    "rows": [
      "84",
      "28/3",
      "9",
      "97",
      "106"
    ],
    "withdrawal": "8"
  }
}
FIXTURES.update({
  "F29": {
    "prediction": "3",
    "rows": [
      "-3",
      "2",
      "3",
      "2"
    ],
    "withdrawal": "7"
  },
  "F30": {
    "prediction": "6",
    "rows": [
      "6",
      "8",
      "36",
      "64",
      "10"
    ],
    "withdrawal": "13"
  },
  "F31": {
    "prediction": "-1",
    "rows": [
      "-1",
      "1",
      "4",
      "-3"
    ],
    "withdrawal": "-3"
  },
  "F32": {
    "prediction": "-2",
    "rows": [
      "4",
      "-8",
      "-2",
      "-4",
      "8",
      "-2"
    ],
    "withdrawal": "-1/2"
  },
  "F33": {
    "prediction": "6",
    "rows": [
      "6",
      "4",
      "-2/3",
      "2"
    ],
    "withdrawal": "3"
  },
  "F34": {
    "prediction": "0",
    "rows": [
      "4",
      "2",
      "3/2",
      "-3",
      "0"
    ],
    "withdrawal": "0"
  },
  "F35": {
    "prediction": "4",
    "rows": [
      "4",
      "10",
      "42",
      "[0,8]"
    ],
    "withdrawal": "12"
  }
})
FIXTURES.update({
  "F36": {
    "prediction": "2",
    "rows": [
      "1",
      "1",
      "2",
      "0"
    ],
    "withdrawal": "2"
  },
  "F37": {
    "prediction": "8",
    "rows": [
      "8",
      "0",
      "3",
      "8",
      "4"
    ],
    "withdrawal": "5"
  },
  "F38": {
    "prediction": "-3",
    "rows": [
      "[-3,inf)",
      "(-inf,2) union (2,inf)",
      "[-3,2) union (2,inf)"
    ],
    "withdrawal": "(-inf,-1) union (-1,5]"
  },
  "F39": {
    "prediction": "-2",
    "rows": [
      "(-4,3]",
      "[-2,2)",
      "-2",
      "[-2,-2] union [2,2]"
    ],
    "withdrawal": "[-1,5)"
  },
  "F40": {
    "prediction": "-2",
    "rows": [
      "-2",
      "3/2",
      "1",
      "-4",
      "(-3,1)",
      "(1,5)"
    ],
    "withdrawal": "-3/2"
  },
  "F41": {
    "prediction": "3",
    "rows": [
      "3",
      "1",
      "0",
      "1",
      "3",
      "[0,inf)"
    ],
    "withdrawal": "0"
  },
  "F42": {
    "prediction": "-1",
    "rows": [
      "-1",
      "-1",
      "2",
      "5"
    ],
    "withdrawal": "0"
  },
  "F43": {
    "prediction": "23",
    "rows": [
      "12",
      "16",
      "18",
      "23",
      "26",
      "[0,3)",
      "[3,6]"
    ],
    "withdrawal": "23"
  }
})
FIXTURES.update({
  "F44": {
    "prediction": "1",
    "rows": [
      "1",
      "8",
      "0",
      "-10",
      "[-10,8]"
    ],
    "withdrawal": "12"
  },
  "F45": {
    "prediction": "-1",
    "rows": [
      "5",
      "-3",
      "1",
      "-1",
      "4"
    ],
    "withdrawal": "7"
  },
  "F46": {
    "prediction": "2",
    "rows": [
      "-2",
      "2",
      "3",
      "1",
      "-18",
      "[-2,-2] union [3,3]"
    ],
    "withdrawal": "3"
  },
  "F47": {
    "prediction": "1",
    "rows": [
      "-1",
      "1",
      "-1",
      "1",
      "(-3,1) union (4,inf)"
    ],
    "withdrawal": "(-inf,-1) union (-1,2)"
  },
  "F48": {
    "prediction": "2",
    "rows": [
      "2",
      "-3/2",
      "4",
      "-1",
      "(-inf,2) union (2,4) union (4,inf)"
    ],
    "withdrawal": "(-inf,-3) union (-3,1) union (1,inf)"
  },
  "F49": {
    "prediction": "2",
    "rows": [
      "2",
      "1",
      "-5",
      "9",
      "-1",
      "1"
    ],
    "withdrawal": "3/2"
  },
  "F50": {
    "prediction": "-2",
    "rows": [
      "-2",
      "2",
      "1",
      "-1",
      "-3",
      "5",
      "(-inf,-2) union (2,inf)"
    ],
    "withdrawal": "(-inf,-3) union (1,inf)"
  },
  "F51": {
    "prediction": "6",
    "rows": [
      "6",
      "12",
      "72",
      "64",
      "(0,12)"
    ],
    "withdrawal": "200"
  }
})
FIXTURES.update({
  "F52": {
    "prediction": "7",
    "rows": [
      "7",
      "13",
      "5",
      "9"
    ],
    "withdrawal": "9"
  },
  "F53": {
    "prediction": "9",
    "rows": [
      "9",
      "-12",
      "5",
      "26"
    ],
    "withdrawal": "20"
  },
  "F54": {
    "prediction": "2",
    "rows": [
      "[2,inf)",
      "(-inf,4) union (4,inf)",
      "[2,4) union (4,inf)"
    ],
    "withdrawal": "(-inf,-1) union (-1,7/3]"
  },
  "F55": {
    "prediction": "4",
    "rows": [
      "4",
      "0",
      "4",
      "2",
      "[-1,-1] union [3,3]"
    ],
    "withdrawal": "[3,3]"
  },
  "F56": {
    "prediction": "2",
    "rows": [
      "2",
      "-3",
      "5",
      "4"
    ],
    "withdrawal": "7"
  },
  "F57": {
    "prediction": "1/5",
    "rows": [
      "1/5",
      "8/5",
      "4",
      "12"
    ],
    "withdrawal": "-3"
  },
  "F58": {
    "prediction": "1",
    "rows": [
      "1",
      "0",
      "1",
      "0",
      "-9"
    ],
    "withdrawal": "0"
  },
  "F59": {
    "prediction": "26",
    "rows": [
      "50",
      "146",
      "30",
      "10",
      "[26,266]"
    ],
    "withdrawal": "15"
  }
})
FIXTURES.update({
  "F60": {
    "prediction": "8",
    "rows": [
      "8",
      "12",
      "18",
      "27",
      "3/2",
      "4"
    ],
    "withdrawal": "108"
  },
  "F61": {
    "prediction": "3",
    "rows": [
      "13/3",
      "3",
      "-1",
      "5",
      "(-inf,5)"
    ],
    "withdrawal": "(-7,inf)"
  },
  "F62": {
    "prediction": "-3",
    "rows": [
      "-3",
      "0",
      "2",
      "4",
      "-3"
    ],
    "withdrawal": "-4"
  },
  "F63": {
    "prediction": "3",
    "rows": [
      "(-inf,3)",
      "3",
      "2",
      "1",
      "5/2"
    ],
    "withdrawal": "(-3,inf)"
  },
  "F64": {
    "prediction": "5",
    "rows": [
      "2",
      "3",
      "5",
      "-1",
      "4"
    ],
    "withdrawal": "3"
  },
  "F65": {
    "prediction": "3",
    "rows": [
      "8",
      "3",
      "4",
      "4/3",
      "40"
    ],
    "withdrawal": "1"
  },
  "F66": {
    "prediction": "1",
    "rows": [
      "(1,inf)",
      "[-4,-4] union [3,3]",
      "[3,3]",
      "10"
    ],
    "withdrawal": "[4,4]"
  },
  "F67": {
    "prediction": "80",
    "rows": [
      "160",
      "80",
      "40",
      "20",
      "4",
      "12"
    ],
    "withdrawal": "15"
  }
})
SUPPLEMENT_FIXTURES={
  "F02-cancelacion": {
    "prediction": "0",
    "rows": [
      "0",
      "0",
      "0",
      "49",
      "1"
    ],
    "withdrawal": "0"
  },
  "F03-resta-racional": {
    "prediction": "1",
    "rows": [
      "1",
      "-1/2",
      "-7/4",
      "5"
    ],
    "withdrawal": "-5/6"
  },
  "F04-producto-racional": {
    "prediction": "3",
    "rows": [
      "3",
      "21/8",
      "-10/3",
      "-35/12",
      "-17/24"
    ],
    "withdrawal": "-23/40"
  },
  "F05-conjugados": {
    "prediction": "0",
    "rows": [
      "49",
      "42",
      "-42",
      "-36",
      "0"
    ],
    "withdrawal": "-49/9"
  },
  "F05-cubo": {
    "prediction": "-84",
    "rows": [
      "8",
      "-84",
      "294",
      "-343"
    ],
    "withdrawal": "18"
  },
  "F06-agrupacion": {
    "prediction": "2",
    "rows": [
      "2",
      "2",
      "7",
      "-3",
      "0"
    ],
    "withdrawal": "4"
  },
  "F06-trinomio": {
    "prediction": "-15",
    "rows": [
      "-90",
      "-1",
      "-90",
      "3",
      "0"
    ],
    "withdrawal": "5"
  },
  "F07-division-larga": {
    "prediction": "3",
    "rows": [
      "3",
      "0",
      "1",
      "-6",
      "7"
    ],
    "withdrawal": "-4"
  }
}

SUPPLEMENT_FIXTURES.update({
  "F08-dominio-original": {
    "prediction": "[8,8]",
    "rows": [
      "[8,8]",
      "(-inf,8) union (8,inf)",
      "(-inf,inf)",
      "8"
    ],
    "withdrawal": "(-inf,-37) union (-37,inf)"
  },
  "F09-producto": {
    "prediction": "[-4,-4] union [2,2]",
    "rows": [
      "[-4,-4]",
      "[2,2]",
      "-11",
      "-2",
      "(-inf,-4) union (-4,2) union (2,inf)"
    ],
    "withdrawal": "[-1,-1] union [3,3]"
  },
  "F09-division": {
    "prediction": "[-7,-7] union [-2,-2] union [5,5]",
    "rows": [
      "[5,5]",
      "[-2,-2]",
      "[-7,-7]",
      "2",
      "[-7,-7] union [-2,-2] union [5,5]"
    ],
    "withdrawal": "[-8,-8] union [1,1] union [4,4]"
  },
  "F10-resta": {
    "prediction": "2",
    "rows": [
      "12",
      "-18",
      "1",
      "30",
      "[-4,-4] union [9,9]"
    ],
    "withdrawal": "-58"
  },
  "F11-compleja-variable": {
    "prediction": "[-3,-3] union [10,10]",
    "rows": [
      "[10,10]",
      "[-3,-3]",
      "1",
      "-27",
      "[-3,-3] union [10,10]"
    ],
    "withdrawal": "[-5,-5] union [12,12]"
  },
  "F12-radicales-semejantes": {
    "prediction": "6",
    "rows": [
      "6",
      "-6",
      "6",
      "6"
    ],
    "withdrawal": "5"
  },
  "F12-potencias-racionales": {
    "prediction": "0",
    "rows": [
      "49",
      "0",
      "9/4"
    ],
    "withdrawal": "1/64"
  },
  "F12-dominio-radical": {
    "prediction": "(-inf,17/4]",
    "rows": [
      "17/4",
      "1",
      "-3",
      "(-inf,17/4]"
    ],
    "withdrawal": "[-13/6,inf)"
  },
  "F13-monomio": {
    "prediction": "38",
    "rows": [
      "19",
      "11",
      "38",
      "11/38"
    ],
    "withdrawal": "5/69"
  },
  "F13-dos-radicales": {
    "prediction": "24",
    "rows": [
      "31",
      "7",
      "24",
      "1/3",
      "1/3"
    ],
    "withdrawal": "-1"
  }
})

SUPPLEMENT_FIXTURES.update({
  "F14-casos-lineales": {
    "prediction": "(-inf,inf)",
    "rows": [
      "0",
      "-1",
      "(-inf,inf)",
      "vacio",
      "[5,5]"
    ],
    "withdrawal": "vacio"
  },
  "F15-raiz-dos-signos": {
    "prediction": "36",
    "rows": [
      "36",
      "6",
      "-2",
      "10",
      "[-2,-2] union [10,10]"
    ],
    "withdrawal": "[-12,-12] union [2,2]"
  },
  "F16-discriminante": {
    "prediction": "0",
    "rows": [
      "144",
      "144",
      "-56",
      "[3,3]",
      "vacio"
    ],
    "withdrawal": "[5/2,5/2]"
  },
  "F17-identidad-restringida": {
    "prediction": "(-inf,10) union (10,inf)",
    "rows": [
      "[10,10]",
      "(-inf,10) union (10,inf)",
      "[8,8]",
      "[8,8]",
      "vacio"
    ],
    "withdrawal": "(-inf,-11) union (-11,inf)"
  },
  "F17-mcd-ecuacion": {
    "prediction": "[-1,-1] union [6,6]",
    "rows": [
      "2",
      "3",
      "-4",
      "[4/3,4/3]"
    ],
    "withdrawal": "[2,2]"
  },
  "F18-sustitucion-bicuadrada": {
    "prediction": "[-4,-4] union [9,9]",
    "rows": [
      "[-4,-4] union [9,9]",
      "[9,9]",
      "3",
      "[-3,-3] union [3,3]"
    ],
    "withdrawal": "[-3,-3] union [-2,-2] union [2,2] union [3,3]"
  },
  "F19-filtro-signo": {
    "prediction": "[-3,-3] union [2,2]",
    "rows": [
      "[-10/3,inf)",
      "[-2,inf)",
      "[-3,-3] union [2,2]",
      "[2,2]"
    ],
    "withdrawal": "[0,0] union [1,1]"
  },
  "F20-cero-imposible": {
    "prediction": "vacio",
    "rows": [
      "4",
      "[4,4]",
      "vacio",
      "[2,2] union [6,6]"
    ],
    "withdrawal": "[-3,-3]"
  },
  "F21-area-rectangulo": {
    "prediction": "[-12,-12] union [5,5]",
    "rows": [
      "[-12,-12] union [5,5]",
      "[5,5]",
      "12",
      "60"
    ],
    "withdrawal": "[6,6]"
  }
})

SUPPLEMENT_FIXTURES.update({
  "F22-diferencia-complemento": {
    "prediction": "[-6,-2]",
    "rows": [
      "(-2,3]",
      "[-6,8)",
      "[-6,-2]",
      "(-inf,-6) union (3,inf)"
    ],
    "withdrawal": "[-9,-3)"
  },
  "F23-degeneradas": {
    "prediction": "(-inf,inf)",
    "rows": [
      "(-inf,inf)",
      "vacio",
      "3",
      "(-inf,3)"
    ],
    "withdrawal": "vacio"
  },
  "F24-doble": {
    "prediction": "(-3,5]",
    "rows": [
      "(-3,inf)",
      "(-inf,5]",
      "(-3,5]",
      "vacio"
    ],
    "withdrawal": "[-5,3)"
  },
  "F25-multiplicidades": {
    "prediction": "(-inf,-4) union (-4,6)",
    "rows": [
      "1",
      "1",
      "-1",
      "(-inf,-4) union (-4,6)",
      "(-inf,6]"
    ],
    "withdrawal": "(-inf,8]"
  },
  "F26-diferencia-racional": {
    "prediction": "[-4,-4] union [7,7]",
    "rows": [
      "[-4,-4] union [7,7]",
      "2",
      "19",
      "[-19/2,-19/2]",
      "[-19/2,-4) union (7,inf)"
    ],
    "withdrawal": "(-17,-6) union (5,inf)"
  },
  "F26-hueco-identidad": {
    "prediction": "(-inf,9) union (9,inf)",
    "rows": [
      "[9,9]",
      "0",
      "(-inf,9) union (9,inf)",
      "vacio"
    ],
    "withdrawal": "(-inf,-7) union (-7,inf)"
  },
  "F27-umbrales": {
    "prediction": "(-inf,inf)",
    "rows": [
      "[5,5]",
      "vacio",
      "(-inf,inf)",
      "(-inf,2] union [8,inf)"
    ],
    "withdrawal": "(-inf,-4) union (-4,inf)"
  },
  "F28-presupuesto-estricto": {
    "prediction": "6",
    "rows": [
      "77",
      "7",
      "6",
      "89",
      "100"
    ],
    "withdrawal": "8"
  },
  "F28-tolerancia": {
    "prediction": "[81/2,87/2]",
    "rows": [
      "81/2",
      "87/2",
      "[81/2,87/2]",
      "2"
    ],
    "withdrawal": "(107/4,117/4)"
  }
})

SUPPLEMENT_FIXTURES.update({
  "F29-ejes-pertenencia": {
    "prediction": "4",
    "rows": [
      "4",
      "-3",
      "2",
      "0",
      "0"
    ],
    "withdrawal": "0"
  },
  "F30-distancia-irracional": {
    "prediction": "74",
    "rows": [
      "5",
      "7",
      "25",
      "49",
      "74"
    ],
    "withdrawal": "61"
  },
  "F31-extremo": {
    "prediction": "7",
    "rows": [
      "7",
      "-5",
      "61",
      "61"
    ],
    "withdrawal": "8"
  },
  "F32-vertical-horizontal": {
    "prediction": "1",
    "rows": [
      "0",
      "10",
      "1",
      "0",
      "0"
    ],
    "withdrawal": "1"
  },
  "F33-formas": {
    "prediction": "-1",
    "rows": [
      "-1",
      "3",
      "3",
      "3",
      "0"
    ],
    "withdrawal": "3"
  },
  "F33-rectas-ejes": {
    "prediction": "-3",
    "rows": [
      "-3",
      "-4",
      "0",
      "0"
    ],
    "withdrawal": "-3"
  },
  "F34-relaciones": {
    "prediction": "0",
    "rows": [
      "0",
      "0",
      "1",
      "0",
      "2"
    ],
    "withdrawal": "2"
  },
  "F34-perpendicular": {
    "prediction": "17",
    "rows": [
      "0",
      "17",
      "0",
      "17/4",
      "-17/3"
    ],
    "withdrawal": "-13"
  },
  "F35-modelo-decreciente": {
    "prediction": "-6",
    "rows": [
      "-6",
      "50",
      "25/3",
      "[0,25/3]",
      "14"
    ],
    "withdrawal": "48"
  }
})

SUPPLEMENT_FIXTURES.update({
  "F36-unicidad": {
    "prediction": "1",
    "rows": [
      "1",
      "2",
      "0",
      "1",
      "0"
    ],
    "withdrawal": "1"
  },
  "F37-preimagen": {
    "prediction": "[-3,-3] union [3,3]",
    "rows": [
      "10",
      "10",
      "[-3,-3] union [3,3]",
      "vacio"
    ],
    "withdrawal": "[-3,-3] union [3,3]"
  },
  "F38-raiz-denominador": {
    "prediction": "(-inf,4)",
    "rows": [
      "(-inf,4]",
      "(-inf,4)",
      "4",
      "[1,4)"
    ],
    "withdrawal": "(-4,inf)"
  },
  "F39-proyeccion-huecos": {
    "prediction": "(-5,2) union [3,5]",
    "rows": [
      "(-5,2) union [3,5]",
      "(-2,4]",
      "3",
      "5/2"
    ],
    "withdrawal": "[6,6]"
  },
  "F40-meseta-extremo": {
    "prediction": "[-2,1]",
    "rows": [
      "1",
      "0",
      "-2",
      "[-2,1]",
      "vacio"
    ],
    "withdrawal": "(-4,2]"
  },
  "F41-generatrices": {
    "prediction": "(-inf,0) union (0,inf)",
    "rows": [
      "[0,inf)",
      "[0,inf)",
      "(-inf,0) union (0,inf)",
      "(-inf,0) union (0,inf)",
      "1",
      "2"
    ],
    "withdrawal": "2"
  },
  "F42-escala-reflexion": {
    "prediction": "(0,3]",
    "rows": [
      "3",
      "0",
      "(0,3]",
      "[-11,7)"
    ],
    "withdrawal": "(-3,0]"
  },
  "F43-frontera-salto": {
    "prediction": "18",
    "rows": [
      "14",
      "18",
      "13",
      "[0,9]",
      "4"
    ],
    "withdrawal": "15"
  },
  "F43-huecos-solapamientos": {
    "prediction": "[-3,0) union (0,4]",
    "rows": [
      "[-3,0) union (0,4]",
      "0",
      "2",
      "0"
    ],
    "withdrawal": "1"
  }
})

SUPPLEMENT_FIXTURES.update({
  "F44-extremo-frontera": {
    "prediction": "3",
    "rows": [
      "3",
      "-3",
      "27",
      "-3",
      "[-3,27]"
    ],
    "withdrawal": "3"
  },
  "F44-raiz-doble": {
    "prediction": "0",
    "rows": [
      "-3",
      "0",
      "[-3,-3]",
      "3",
      "3"
    ],
    "withdrawal": "[5,5]"
  },
  "F45-grado-cancelado": {
    "prediction": "4",
    "rows": [
      "0",
      "4",
      "-1",
      "-1",
      "-1"
    ],
    "withdrawal": "2"
  },
  "F46-multiplicidad-residuo": {
    "prediction": "3",
    "rows": [
      "5",
      "3",
      "1",
      "0",
      "[-4,-4] union [1/2,1/2]"
    ],
    "withdrawal": "4"
  },
  "F47-signo-contacto": {
    "prediction": "-1",
    "rows": [
      "-1",
      "-1",
      "1",
      "-1",
      "[-2,-2] union [1,3]"
    ],
    "withdrawal": "(-inf,-1] union [4,4]"
  },
  "F48-hueco-cero-excluido": {
    "prediction": "1",
    "rows": [
      "2",
      "1",
      "0",
      "2",
      "(-inf,-3) union (-3,1) union (1,inf)"
    ],
    "withdrawal": "0"
  },
  "F49-asintota-oblicua": {
    "prediction": "1",
    "rows": [
      "1",
      "3",
      "8",
      "-1",
      "1"
    ],
    "withdrawal": "-2"
  },
  "F50-cruce-asintota": {
    "prediction": "[-11/3,-11/3]",
    "rows": [
      "[-3,-3] union [3,3]",
      "[-2,-2] union [-1,-1]",
      "[-11/3,-11/3]",
      "-1",
      "(-inf,-3) union (-2,-1) union (3,inf)"
    ],
    "withdrawal": "[-2,-2]"
  },
  "F51-costo-medio": {
    "prediction": "26",
    "rows": [
      "312",
      "26",
      "[24,inf)",
      "24",
      "6"
    ],
    "withdrawal": "15"
  }
})

SUPPLEMENT_FIXTURES.update({
  "F52-cadena-finita": {
    "prediction": "1",
    "rows": [
      "2",
      "1",
      "6",
      "0",
      "[0,0] union [1,1]"
    ],
    "withdrawal": "[2,2]"
  },
  "F53-descomposicion-doble": {
    "prediction": "8",
    "rows": [
      "1",
      "8",
      "12",
      "12",
      "1"
    ],
    "withdrawal": "2"
  },
  "F54-preimagen-rama": {
    "prediction": "[0,inf)",
    "rows": [
      "(-inf,4]",
      "[2,2]",
      "[0,inf)",
      "[0,2) union (2,4]"
    ],
    "withdrawal": "[1,3) union (3,5]"
  },
  "F55-rama-inyectiva": {
    "prediction": "[-5,-5] union [1,1]",
    "rows": [
      "9",
      "9",
      "[-5,-5] union [1,1]",
      "[-5,-5]"
    ],
    "withdrawal": "[-3,-3]"
  },
  "F56-inversa-extremos": {
    "prediction": "-1",
    "rows": [
      "7",
      "-1",
      "[-1,7)",
      "[-1,7)",
      "(-1,3]"
    ],
    "withdrawal": "[-2,4)"
  },
  "F57-inversa-fraccional": {
    "prediction": "4",
    "rows": [
      "-14",
      "4",
      "3",
      "11",
      "(-inf,3) union (3,inf)"
    ],
    "withdrawal": "-13/2"
  },
  "F58-identidad-restringida": {
    "prediction": "3",
    "rows": [
      "16",
      "5",
      "3",
      "[0,inf)"
    ],
    "withdrawal": "-7"
  },
  "F59-calibracion-invalida": {
    "prediction": "19",
    "rows": [
      "79",
      "[19,79]",
      "8",
      "0"
    ],
    "withdrawal": "0"
  },
  "F60-exponente-racional": {
    "prediction": "3",
    "rows": [
      "9",
      "27",
      "1/3",
      "27/8"
    ],
    "withdrawal": "8/125"
  },
  "F61-orientacion-doble": {
    "prediction": "1",
    "rows": [
      "-2",
      "5/2",
      "4",
      "(-inf,4)",
      "1"
    ],
    "withdrawal": "-1"
  },
  "F62-log-racional": {
    "prediction": "3/2",
    "rows": [
      "2",
      "3",
      "3/2",
      "-3/2",
      "8"
    ],
    "withdrawal": "3/2"
  },
  "F63-argumento-factorizado": {
    "prediction": "(-inf,-1) union (3,inf)",
    "rows": [
      "-3",
      "5",
      "5",
      "(-inf,-1) union (3,inf)"
    ],
    "withdrawal": "(-inf,-4) union (2,inf)"
  },
  "F64-dominio-identidad": {
    "prediction": "(-inf,2) union (2,inf)",
    "rows": [
      "(-inf,2) union (2,inf)",
      "(2,inf)",
      "2",
      "0",
      "(2,inf)"
    ],
    "withdrawal": "(-inf,-3) union (-3,inf)"
  },
  "F65-bases-comunes-casos": {
    "prediction": "2",
    "rows": [
      "-2",
      "6",
      "3",
      "[-5/4,-5/4]",
      "(-inf,inf)",
      "vacio"
    ],
    "withdrawal": "[5,5]"
  },
  "F66-cociente-filtro": {
    "prediction": "(1,inf)",
    "rows": [
      "(-inf,-1) union (1,inf)",
      "(1,inf)",
      "[3,3]",
      "[3,3]",
      "vacio"
    ],
    "withdrawal": "vacio"
  },
  "F67-comparacion-modelos": {
    "prediction": "625/2",
    "rows": [
      "300",
      "625/2",
      "5/4",
      "25/2",
      "625/8"
    ],
    "withdrawal": "180"
  },
  "F01-distributividad-inversa": {
    "prediction": "-2",
    "rows": [
      "-6",
      "15",
      "-2",
      "2",
      "19"
    ],
    "withdrawal": "23"
  }
})

SUPPLEMENT_FIXTURES.update({"F09-division-desarrollada":{"prediction":"[-6,-6] union [-5,-5] union [2,2] union [3,3] union [4,4]","rows":["[-6,-6] union [4,4]","[3,3] union [4,4]","[-6,-6] union [2,2]","[-6,-6] union [-5,-5]","11","30","-5","6","[-6,-6] union [-5,-5] union [2,2] union [3,3] union [4,4]"],"withdrawal":"[-4,-4] union [-3,-3] union [1,1] union [4,4] union [5,5]"}})

SUPPLEMENT_FIXTURES.update({"F30-recorrido-directo":{"prediction":"10","rows":["15","-20","15","20","35","25","25","15","20","10"],"withdrawal":"18"}})

SUPPLEMENT_FIXTURES.update({"F24-doble-negativa":{"prediction":"[-7,8)","rows":["(-inf,8)","[-7,inf)","[-7,8)","(-inf,inf)","(-inf,-17/3)","[43/5,inf)","(-inf,-17/3) union [43/5,inf)"],"withdrawal":"(-21/2,19/2]"}})

SUPPLEMENT_FIXTURES.update({"F03-reconstruccion-modelo":{"prediction":"0","rows":["0","0","-11/9","-17/13","42/11","0"],"withdrawal":"-7/3"}})

SUPPLEMENT_FIXTURES.update({"F04-productos-trinomios":{"prediction":"0","rows":["98","42","-91","-42","-18","39","154","66","-143","0"],"withdrawal":"483"}})

SUPPLEMENT_FIXTURES.update({"F05-identidad-residuo":{"prediction":"-374","rows":["11","17","-374","0","-289","0","-374","-374"],"withdrawal":"988"}})

SUPPLEMENT_FIXTURES.update({"F08-cancelacion-parcial":{"prediction":"[-19,-19] union [23,23]","rows":["[-19,-19] union [23,23]","[-19,-19]","[23,23]","(-inf,-19) union (-19,23) union (23,inf)","38","-391","0","0"],"withdrawal":"[-29,-29] union [31,31]"}})

SUPPLEMENT_FIXTURES.update({"F11-doble-metodo":{"prediction":"[-23,-23] union [-3,-3] union [17,17]","rows":["6","-391","3","-11","2","6","-3","[-23,-23] union [-3,-3] union [17,17]","3/2","-11/2"],"withdrawal":"[-31,-31] union [-1,-1] union [29,29]"}})

SUPPLEMENT_FIXTURES.update({"F13-semejantes-conjugado":{"prediction":"11","rows":["2","9","11","473","1/43","4","-461","-52/461","-65/461","0"],"withdrawal":"-17/188"}})

SUPPLEMENT_FIXTURES.update({"F14-denominadores-constantes":{"prediction":"24","rows":["14","38","15","-9","[47,47]","0","(-inf,inf)","-8","vacio","29","29"],"withdrawal":"[-23/17,-23/17]"}})

SUPPLEMENT_FIXTURES.update({"F15-producto-cero-eleccion":{"prediction":"[0,0] union [29/7,29/7]","rows":["-29","0","29/7","[0,0] union [29/7,29/7]","121","11","10","21","[10,10] union [21,21]","[-17/3,-17/3]","vacio","0","0"],"withdrawal":"[-37/11,-37/11] union [0,0]"}})

SUPPLEMENT_FIXTURES.update({"F20-aislar-distancia":{"prediction":"11","rows":["-33","11","31/7","11/7","20/7","6","[20/7,20/7] union [6,6]","0","[31/7,31/7]","-1","vacio","-14","-14"],"withdrawal":"[-54/5,-54/5] union [-28/5,-28/5]"}})

SUPPLEMENT_FIXTURES.update({"F22-componentes-extremos":{"prediction":"[-13/4,-13/4]","rows":["[-13/4,-13/4]","(-inf,inf)","(-inf,-13/4) union (17/3,29/4)","(-13/4,17/3] union [29/4,inf)","(-13/4,17/3] union [29/4,inf)","(-inf,-13/4) union (17/3,29/4)","(-inf,-13/4) union (-13/4,inf)","vacio"],"withdrawal":"[-19/5,-19/5] union [23/7,23/7]"}})

SUPPLEMENT_FIXTURES.update({"F23-dos-miembros":{"prediction":"-5","rows":["-5","43","-43/5","(-inf,-43/5]","7","-29/7","(-inf,-29/7)","(-inf,inf)","vacio"],"withdrawal":"(-inf,41/11)"}})

SUPPLEMENT_FIXTURES.update({"F27-ramas-coeficiente-negativo":{"prediction":"34/11","rows":["34/11","15/11","[19/11,inf)","(-inf,49/11]","[19/11,49/11]","(-inf,19/11)","(49/11,inf)","(-inf,19/11) union (49/11,inf)"],"withdrawal":"(-inf,-30/7] union [-8/7,inf)"}})

class GuidedBridges(unittest.TestCase):
    def test_composition_exponential_supplement_mutants(self):
        self.assertFalse(check('[0,1]',['composition_exact','finite_domain',[[1,4],[2,1],[4,6]],[[0,2],[1,4],[3,7]]]))
        with self.assertRaises(ValueError):exact(['composition_exact','finite_value',[[1,4]],[[0,2]],0])
        with self.assertRaises(ValueError):exact(['composition_exact','finite_domain',[[1,4],[1,5]],[[0,1]]])
        self.assertEqual(1,exact(['composition_exact','equal','x^2+4*x','x+2','x^2-4','x+4']))
        self.assertEqual(0,exact(['composition_exact','equal','x^2+4*x','x+2','x^2-5','x+4']))
        with self.assertRaises(ValueError):exact(['composition_exact','mobius_inverse_value',3,2,1,-4,3])
        with self.assertRaises(ValueError):exact(['composition_exact','mobius_det',2,4,1,2])
        self.assertEqual('8/125',answer_text(exact(['rational_power','25/4','-3/2'])))
        for b,e in [(2,'1/2'),(-8,'1/3'),(0,-1),(4,'1/13')]:
            with self.assertRaises(ValueError):exact(['rational_power',b,e])
        self.assertFalse(check('[-7,inf)',['exp_log_shape','exp_range',4,'1/2',-7]))
        self.assertEqual(1,exact(['exp_log_shape','exp_direction',-3,'1/2',4]))

    def test_polynomial_supplement_mutants(self):
        self.assertEqual(-3,exact(['polynomial_exact','extreme',2,-12,13,4,7,'min']))
        self.assertFalse(check('-5',['polynomial_exact','extreme',2,-12,13,4,7,'min']))
        with self.assertRaises(ValueError):exact(['polynomial_exact','degree','x-x'])
        self.assertEqual(0,exact(['polynomial_exact','multiplicity','x^2+1',2]))
        self.assertEqual(2,exact(['rational_point','kind','x-1','(x-1)^2',1]))
        with self.assertRaises(ValueError):exact(['rational_point','hole','x-1','(x-1)^2',1])
        self.assertFalse(check('(-inf,-3) union (-3,inf)',['difference','R',['rational_exclusions','((x-1)^2*(x+3))/((x-1)*(x+3)^2)']]))
        self.assertFalse(check('[1,3]',['rational_inequality','-(x+2)^2*(x-1)*(x-3)','>=']))

    def test_function_supplement_mutants(self):
        self.assertEqual(1,exact(["function_exact","is_function",[1,2],[[1,7],[2,7],[2,7]]]))
        self.assertEqual(0,exact(["function_exact","is_function",[1,2],[[1,7],[1,8]]]))
        self.assertEqual(0,exact(["function_exact","is_function",[1],[[1,7],[2,7]]]))
        self.assertFalse(check("[3,3]",["function_exact","preimage","x^2",9]))
        self.assertTrue(check("[-3,-3] union [3,3]",["function_exact","preimage","x^2",9]))
        self.assertTrue(check("[6,6]",["function_exact","projection",[[0,6,3,6,False,False]],1]))
        self.assertTrue(check("vacio",["function_exact","extrema_places",[[0,1,3,5,True,False]],"max"]))
        self.assertTrue(check("(-inf,2]",["function_exact","affine_set","[0,inf)",-2,2]))
        self.assertFalse(check("[0,3)",["function_exact","affine_set","[-4,2)","-1/2",1]))
        with self.assertRaises(ValueError):exact(["function_exact","piecewise_value",[["[-2,2]",1,1],["[1,4]",-1,5]],1])
        with self.assertRaises(ValueError):exact(["function_exact","piecewise_value",[["[-2,0)",1,1],["(0,4]",-1,5]],0])

    def test_geometry_supplement_mutants(self):
        self.assertEqual(0,exact(["geometry","quadrant",[0,2]]))
        self.assertEqual(1,exact(["geometry","slope_class",[2,1],[2,3]]))
        self.assertEqual(0,exact(["geometry","slope_class",[2,1],[5,1]]))
        self.assertEqual(exact(["geometry","slope",[1,3],[5,-1]]),exact(["geometry","slope",[5,-1],[1,3]]))
        with self.assertRaises(ValueError):exact(["geometry","slope",[2,1],[2,3]])
        with self.assertRaises(ValueError):exact(["geometry","slope_class",[2,1],[2,1]])
        self.assertEqual(0,exact(["line_geometry","relation",[1,2,3],[-2,-4,-6]]))
        self.assertEqual(1,exact(["line_geometry","relation",[1,2,3],[-2,-4,-7]]))
        self.assertEqual(2,exact(["line_geometry","relation",[1,0,3],[0,1,2]]))
        self.assertEqual(3,exact(["line_geometry","relation",[1,0,3],[1,1,2]]))
        self.assertFalse(check("[0,9]",["geometry","model_domain",[2,38],[5,20]]))
        with self.assertRaises(ValueError):exact(["line_geometry","intercept",[0,1,2],0])

    def test_inequality_supplement_mutants(self):
        self.assertTrue(check("R",["affine",0,1,">"]))
        self.assertTrue(check("vacio",["affine",0,0,"<"]))
        self.assertTrue(check("(-inf,4) union (4,inf)",["rational_inequality","(x-4)/(x-4)-1",">="]))
        self.assertFalse(check("R",["rational_inequality","(x-4)/(x-4)-1",">="]))
        self.assertTrue(check("vacio",["rational_inequality","(x-4)/(x-4)-1",">"]))
        self.assertTrue(check("(-inf,0) union (0,3)",["rational_inequality","-x^2*(x-3)",">"]))
        self.assertTrue(check("(-inf,3]",["rational_inequality","-x^2*(x-3)",">="]))
        self.assertTrue(check("(-inf,2) union (2,inf)",["absolute_inequality",1,-2,0,">"]))
        self.assertTrue(check("[2,2]",["absolute_inequality",1,-2,0,"<="]))
        self.assertTrue(check("R",["absolute_inequality",1,-2,-1,">"]))
        self.assertTrue(check("vacio",["absolute_inequality",1,-2,-1,"<="]))
        self.assertEqual(6,exact(["integer_capacity",100,23,11,True]))
        self.assertEqual(7,exact(["integer_capacity",100,23,11,False]))
        with self.assertRaises(ValueError):exact(["rational_sign","(x-4)/(x-4)",4])

    def test_equation_supplement_mutants(self):
        self.assertTrue(check("R",["linear_solutions",2,3,2,3]))
        self.assertTrue(check("vacio",["linear_solutions",2,3,2,4]))
        self.assertTrue(check("(-inf,4) union (4,inf)",["rational_solutions","(x-4)/(x-4)","1"]))
        self.assertFalse(check("R",["rational_solutions","(x-4)/(x-4)","1"]))
        self.assertTrue(check("vacio",["rational_solutions","(x-4)/(x-4)","x-3"]))
        self.assertFalse(check("[-3,-3] union [2,2]",["radical_solutions",3,10,1,2]))
        self.assertTrue(check("[2,2]",["radical_solutions",3,10,1,2]))
        self.assertTrue(check("[0,0]",["biquadratic_solutions",1,0,0]))
        self.assertTrue(check("vacio",["absolute_solutions",2,1,-1]))
        self.assertTrue(check("[-1/2,-1/2]",["absolute_solutions",2,1,0]))

    def test_rational_and_radical_supplement_mutants(self):
        self.assertTrue(check("[2,2] union [3,3]",["rational_exclusions","((x-2)/(x-3))/((x-2)/(x-3))"]))
        self.assertFalse(check("[3,3]",["rational_exclusions","((x-2)/(x-3))/((x-2)/(x-3))"]))
        self.assertEqual(0,exact(["radical_real","(-16)^(1/4)"]))
        self.assertEqual(1,exact(["radical_real","(-8)^(1/3)"]))
        self.assertEqual(2,exact(["radical_coef","sqrt(8)","sqrt(2)"]))
        self.assertEqual(8,exact(["radical_rational","sqrt(64)"]))
        with self.assertRaises(ValueError):exact(["radical_rational","sqrt(2)+1"])
        self.assertEqual(4,exact(["lcd_degree","(x-1)^3","(x-1)^2*(x+2)"]))
        self.assertFalse(check("(-inf,17/4)",["affine",-4,17,">="]))
        with self.assertRaises(ValueError):exact(["radical_coef","sqrt(8)","sqrt(2)+1"])

    def test_supplement_exact_design_and_mutants(self):
        self.assertEqual(95,len(SUPPLEMENTS))
        self.assertEqual(set(SUPPLEMENT_FIXTURES),set(SUPPLEMENTS))
        for f,g in SUPPLEMENTS.items():
            with self.subTest(f=f):
                self.assertEqual(g['anchor'],GROUPS[g['parent_family']]['anchor'])
                k=SUPPLEMENT_FIXTURES[f]
                self.assertEqual(k['prediction'],answer_text(exact(g['prediction']['expr'])))
                self.assertEqual(k['rows'],[answer_text(exact(r['expr'])) for r in g['rows']])
                self.assertEqual(k['withdrawal'],answer_text(exact(g['withdrawal']['expr'])))
        self.assertEqual(0,exact(['poly_count','x-x']))
        self.assertEqual(1,exact(['poly_count','x-x+2']))
        self.assertEqual(3,exact(['poly_coef','(x+1)^3',2]))
        self.assertEqual(-1,exact(['division_coef','x^2+2*x+1','x^2+2','r',0]))
        with self.assertRaises(ValueError):exact(['division_coef','x','x-x','q',0])

    def test_exact_contracts_and_design_anchors(self):
        trace=json.loads((ROOT/"docs/mm110/MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        rows={f["objective_id"]:f for f in trace["families"]}
        self.assertEqual(set(FIXTURES),set(GROUPS))
        self.assertEqual(67,len(GROUPS))
        for f,g in GROUPS.items():
            with self.subTest(f=f):
                k=FIXTURES[f]
                self.assertIn(g["anchor"],rows[g["objective"]]["design_requirements"])
                self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
                self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
                self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
    def test_exact_sets_reject_lost_roots_holes_and_endpoint_errors(self):
        cases=[
            ("F15","[7,7]"),("F18","[-4,-4] union [4,4]"),("F19","[-2,-2] union [3,3]"),
            ("F22","vacio"),("F23","(-inf,4]"),("F24","(-inf,-2] union [5,inf)"),
            ("F25","(-inf,-3]"),("F26","(-inf,-1] union (4,inf)"),
            ("F27","[-5,3]"),
        ]
        for family,wrong in cases:
            with self.subTest(family=family):
                expr=GROUPS[family]["withdrawal"]["expr"]
                self.assertFalse(check(wrong,expr))
                self.assertTrue(check(FIXTURES[family]["withdrawal"],expr))
        self.assertFalse(check("(-2,3]",GROUPS["F26"]["rows"][-1]["expr"]))
        self.assertTrue(check("(1,3] union (-2,1)",GROUPS["F26"]["rows"][-1]["expr"]))
        self.assertTrue(check("[7,7] union [-7,-7]",GROUPS["F15"]["withdrawal"]["expr"]))
        self.assertTrue(check("(-inf,1) union (1,inf)",["sign_regions",[[1,1,1]],1,">"]))
        self.assertTrue(check("[2,2]",["sign_regions",[[2,2,0]],1,"<="]))
        self.assertTrue(check("(-inf,3)",["affine",-2,6,">"]))
        self.assertTrue(check("[3,inf)",["affine",2,-6,">="]))
        self.assertTrue(check("vacio",["quadratic",1,0,1]))

    def test_cartesian_exact_roots_and_signed_slopes(self):
        self.assertTrue(check("13",GROUPS["F30"]["withdrawal"]["expr"]))
        self.assertFalse(check("17",GROUPS["F30"]["withdrawal"]["expr"]))
        self.assertTrue(check("-0.5",GROUPS["F32"]["withdrawal"]["expr"]))
        self.assertFalse(check("1/2",GROUPS["F32"]["withdrawal"]["expr"]))
        self.assertFalse(check("(0,8]",GROUPS["F35"]["rows"][3]["expr"]))
        self.assertEqual("3/2",answer_text(exact(["sqrt","9/4"])))
        for expr in (["sqrt",2],["sqrt",-1]):
            with self.assertRaises(ValueError):exact(expr)

    def test_function_images_domains_and_boundaries(self):
        self.assertEqual("1",answer_text(exact(["images",[[1,2],[1,2],[3,2]],1])))
        self.assertEqual("0",answer_text(exact(["images",[[1,2]],0])))
        self.assertFalse(check("1",GROUPS["F36"]["withdrawal"]["expr"]))
        self.assertFalse(check("4",GROUPS["F37"]["rows"][3]["expr"]))
        self.assertFalse(check("(-3,2) union (2,inf)",GROUPS["F38"]["rows"][2]["expr"]))
        self.assertFalse(check("[-3,inf)",GROUPS["F38"]["rows"][2]["expr"]))
        self.assertFalse(check("[-2,2]",GROUPS["F39"]["rows"][1]["expr"]))
        self.assertTrue(check("[2,2] union [-2,-2]",GROUPS["F39"]["rows"][3]["expr"]))
        self.assertFalse(check("1",GROUPS["F40"]["rows"][3]["expr"]))
        self.assertFalse(check("(-inf,inf)",GROUPS["F41"]["rows"][5]["expr"]))
        self.assertFalse(check("-7",GROUPS["F42"]["rows"][0]["expr"]))
        self.assertFalse(check("20",GROUPS["F43"]["withdrawal"]["expr"]))
        self.assertFalse(check("[0,3]",GROUPS["F43"]["rows"][5]["expr"]))

    def test_polynomial_rational_exclusions_and_extrema(self):
        self.assertFalse(check("1",GROUPS["F44"]["withdrawal"]["expr"]))
        self.assertFalse(check("8",GROUPS["F45"]["withdrawal"]["expr"]))
        self.assertFalse(check("1",GROUPS["F46"]["rows"][1]["expr"]))
        self.assertFalse(check("[-3,1] union (4,inf)",GROUPS["F47"]["rows"][4]["expr"]))
        self.assertFalse(check("(-inf,4) union (4,inf)",GROUPS["F48"]["rows"][4]["expr"]))
        self.assertFalse(check("2/3",GROUPS["F49"]["withdrawal"]["expr"]))
        self.assertFalse(check("(-inf,-2) union [2,inf)",GROUPS["F50"]["rows"][6]["expr"]))
        self.assertFalse(check("[0,12]",GROUPS["F51"]["rows"][4]["expr"]))

    def test_composition_order_domain_and_inverse(self):
        self.assertFalse(check("9",GROUPS["F52"]["rows"][1]["expr"]))
        self.assertFalse(check("0",GROUPS["F53"]["rows"][1]["expr"]))
        self.assertFalse(check("[2,inf)",GROUPS["F54"]["rows"][2]["expr"]))
        self.assertTrue(check("(-inf,-1) union (-1,7/3]",GROUPS["F54"]["withdrawal"]["expr"]))
        self.assertFalse(check("[-3,-3] union [3,3]",GROUPS["F55"]["withdrawal"]["expr"]))
        self.assertFalse(check("-2",GROUPS["F56"]["withdrawal"]["expr"]))
        self.assertFalse(check("5",GROUPS["F57"]["rows"][0]["expr"]))
        self.assertFalse(check("1",GROUPS["F58"]["withdrawal"]["expr"]))
        self.assertFalse(check("43/3",GROUPS["F59"]["rows"][3]["expr"]))

    def test_exponential_log_exact_domain_and_roots(self):
        self.assertEqual("-3",answer_text(exact(["log_power","1/2",8])))
        self.assertEqual("0",answer_text(exact(["log_power",3,1])))
        for args in ([1,8],[0,8],[-2,8],[2,0],[2,-3],[2,3],[2,8192]):
            with self.assertRaises(ValueError):exact(["log_power",*args])
        self.assertFalse(check("-108",GROUPS["F60"]["withdrawal"]["expr"]))
        self.assertFalse(check("[-7,inf)",GROUPS["F61"]["withdrawal"]["expr"]))
        self.assertFalse(check("4",GROUPS["F62"]["withdrawal"]["expr"]))
        self.assertFalse(check("[-3,inf)",GROUPS["F63"]["withdrawal"]["expr"]))
        self.assertFalse(check("5/2",GROUPS["F64"]["withdrawal"]["expr"]))
        self.assertFalse(check("3",GROUPS["F65"]["withdrawal"]["expr"]))
        self.assertFalse(check("[-2,-2] union [4,4]",GROUPS["F66"]["withdrawal"]["expr"]))
        self.assertFalse(check("3",GROUPS["F67"]["withdrawal"]["expr"]))

    def test_all_phases_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bridge.sqlite"
            for f,g in ALL_GROUPS.items():
                with self.subTest(f=f):
                    s=Store(path);k=(FIXTURES if f in GROUPS else SUPPLEMENT_FIXTURES)[f]
                    p=s.start("u",f)
                    self.assertEqual("PREDICT",p["phase"]);self.assertNotIn("rows",p)
                    self.assertNotIn("choices",p);self.assertNotIn("explanation",p)
                    with self.assertRaises(ValueError):s.submit("u",f,"BUILD",{"values":k["rows"]})
                    malformed_prediction=s.submit("u",f,"PREDICT",{"answer":"1/0"})
                    self.assertEqual("PREDICT",malformed_prediction["phase"])
                    self.assertEqual("FORMAT",malformed_prediction["answer_status"])
                    self.assertFalse(malformed_prediction["eligible_evidence"])
                    self.assertEqual(p,Store(path).start("u",f))
                    wrong="[999,999]" if p["answer_kind"]=="interval" else "999"
                    b=s.submit("u",f,"PREDICT",{"answer":wrong})
                    self.assertFalse(b["prediction_accepted"]);self.assertNotIn("values",b)
                    self.assertEqual(b,Store(path).start("u",f))
                    bad=s.submit("u",f,"BUILD",{"values":["[999,999]" if isinstance(exact(r["expr"]),tuple) else "999" for r in g["rows"]]})
                    self.assertEqual("BUILD",bad["phase"]);self.assertFalse(any(bad["row_correct"]))
                    self.assertNotIn("values",bad)
                    self.assertEqual(["REVISE"]*len(k["rows"]),bad["row_status"])
                    self.assertEqual("Revisa las celdas marcadas. Pista: "+build_review_hint(f),bad["feedback"])
                    for private in ("values","choices","explanation","expected","withdrawal_feedback"):
                        self.assertNotIn(private,bad)
                    self.assertFalse(bad["eligible_evidence"])
                    self.assertNotIn("recovery",bad)
                    self.assertNotIn("feedback",Store(path).start("u",f))
                    repeated=s.submit("u",f,"BUILD",{"values":["[998,998]" if isinstance(exact(r["expr"]),tuple) else "998" for r in g["rows"]]})
                    self.assertEqual({"authority":"ADVISORY_ONLY","kind":"REPEATED_VALID_MISMATCH",
                                      "cells":list(range(len(k["rows"]))),"probe_group":f[:3]},repeated["recovery"])
                    self.assertFalse(repeated["eligible_evidence"])
                    self.assertNotIn("values",repeated)
                    self.assertNotIn("recovery",Store(path).start("u",f))
                    # Exercise the format correction path for every registered
                    # scenario without constructing a second suite or revealing keys.
                    malformed=list(k["rows"]);malformed[0]="1/0"
                    invalid=s.submit("u",f,"BUILD",{"values":malformed})
                    self.assertEqual("BUILD",invalid["phase"])
                    self.assertEqual(["FORMAT"]+["CORRECT"]*(len(malformed)-1),invalid["row_status"])
                    self.assertIn("Corrige primero el formato",invalid["feedback"])
                    self.assertNotIn(build_review_hint(f),invalid["feedback"])
                    self.assertNotIn("recovery",invalid)
                    self.assertEqual([False]+[True]*(len(malformed)-1),invalid["row_correct"])
                    for private in ("values","choices","explanation","expected"):
                        self.assertNotIn(private,invalid)
                    self.assertEqual("BUILD",Store(path).start("u",f)["phase"])
                    with self.assertRaises(ValueError):
                        s.submit("u",f,"BUILD",{"values":[None]+malformed[1:]})
                    with self.assertRaises(ValueError):
                        s.submit("u",f,"BUILD",{"values":["9"*1025]+malformed[1:]})
                    e=s.submit("u",f,"BUILD",{"values":k["rows"]})
                    self.assertEqual("EXPLAIN",e["phase"]);self.assertNotIn("explanation",e)
                    self.assertNotIn("feedback",e)
                    self.assertNotIn("recovery",e)
                    self.assertEqual("EXPLAIN",s.submit("u",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][1])})["phase"])
                    reflection=s.submit("u",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
                    self.assertEqual("REFLECT",reflection["phase"]);self.assertTrue(reflection["explanation"])
                    w=s.submit("u",f,"REFLECT",{})
                    self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("rows",w)
                    self.assertNotIn("choices",w);self.assertNotIn("stimulus",w);self.assertNotIn("explanation",w)
                    self.assertNotIn("withdrawal_feedback",w)
                    invalid_answer="[0,1/0]" if w["answer_kind"]=="interval" else "1/0"
                    malformed_transfer=s.submit("u",f,"WITHDRAW",{"answer":invalid_answer})
                    self.assertEqual("WITHDRAW",malformed_transfer["phase"])
                    self.assertEqual("FORMAT",malformed_transfer["answer_status"])
                    self.assertNotIn("withdrawal_feedback",malformed_transfer)
                    self.assertNotIn("explanation",malformed_transfer)
                    self.assertFalse(malformed_transfer["eligible_evidence"])
                    self.assertEqual(w,Store(path).start("u",f))
                    answer=REVISED_WITHDRAWAL_ANSWERS.get(f,k["withdrawal"])
                    exercise=WITHDRAWAL_REVISIONS.get(f,g["withdrawal"])
                    exercise=exercise.get("successor",exercise)
                    d=s.submit("u",f,"WITHDRAW",{"answer":answer})
                    self.assertEqual("DONE",d["phase"]);self.assertTrue(d["withdrawal_accepted"])
                    self.assertTrue(exercise["feedback"].strip())
                    self.assertEqual(exercise["feedback"],d["withdrawal_feedback"])
                    self.assertFalse(d["eligible_evidence"]);self.assertTrue(d["training_only"])
                    self.assertEqual(d,Store(path).start("u",f))
                    self.assertEqual("PREDICT",s.start("other",f)["phase"])
                    with self.assertRaises(ValueError):s.submit("u",f,"WITHDRAW",{"answer":answer})

    def test_revised_withdrawals_reject_missing_exclusions_preimages_and_wrong_branch(self):
        cases=(
            ("F11",("[-4,-4] union [7,7]", "[-1,-1] union [7,7]"),
             ("exclusiones","1−3/(x+4)"),"vale cero en −2","−1"),
            ("F26",("(-inf,-3] union (2,inf)", "(-inf,-3) union (2,7) union (7,inf)"),
             ("(x−7)(x+3)","≥ 0"),"sigue excluido","hueco 7"),
            ("F37",("[2,2]", "[-8,-8] union [2,2] union [5,5]"),
             ("todas las entradas","[−8,2]"),"f(x)=8","−8 y 2"),
            ("F40",("[6,6]", "[-2,4]"),
             ("entradas donde se alcanza","(4,6) excluido"),"altura extrema","entrada 4 está excluida"),
            ("F45",("5","3"),("−8x⁴","cota máxima"),"término de cuarto grado se cancela","dos giros"),
            ("F50",("[1,1]", "[-4,-4] union [1,1] union [7,7]"),
             ("corta o toca","(x−7)(x−5)"),"3 sigue siendo un hueco","7 queda excluido"),
            ("F55",("[2,2]", "[-6,2]"),
             ("conjunto completo","[−8,−4] ∪ [1,5]"),"dos preimágenes distintas","refuta la inyectividad"),
            ("F58",("32","80"),("en todo [5,b]","en todo [−2,2]"),"fuera de la rama","b≤53"),
            ("F64",("(-inf,-6) union (8,inf)", "[8,inf)"),
             ("ambos lados","log₃(x−8)+log₃(x+6)"),"dos factores negativos","no existen los logaritmos separados"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"withdrawal.sqlite"
            for f,wrong_answers,required,reason,feedback in cases:
                with self.subTest(family=f):
                    store=Store(path)
                    store._run("fresh",lambda groups:groups.update({f:{"phase":"REFLECT"}}))
                    self.assertIn(reason,store.start("fresh",f)["explanation"])
                    w=store.submit("fresh",f,"REFLECT",{})
                    for fragment in required:
                        self.assertIn(fragment,w["prompt"])
                    self.assertTrue({"organizer","rows","choices","explanation","withdrawal_feedback"}.isdisjoint(w))
                    exercise=WITHDRAWAL_REVISIONS[f]
                    exercise=exercise.get("successor",exercise)
                    for wrong in wrong_answers:
                        self.assertFalse(check(wrong,exercise["expr"]))
                    store=Store(path)
                    self.assertEqual(w,store.start("fresh",f))
                    d=store.submit("fresh",f,"WITHDRAW",{"answer":wrong_answers[0]})
                    self.assertFalse(d["withdrawal_accepted"])
                    self.assertFalse(d["eligible_evidence"])
                    self.assertIn(feedback,d["withdrawal_feedback"])

                    store._run("legacy",lambda groups:groups.update({f:{"phase":"WITHDRAW"}}))
                    original=GROUPS[f]["withdrawal"]
                    self.assertEqual(original["prompt"],store.start("legacy",f)["prompt"])
                    done=store.submit("legacy",f,"WITHDRAW",{"answer":FIXTURES[f]["withdrawal"]})
                    self.assertTrue(done["withdrawal_accepted"])
                    self.assertEqual(original["feedback"],Store(path).start("legacy",f)["withdrawal_feedback"])

    def test_f58_successor_preserves_already_issued_branch_case(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"f58.sqlite"
            store=Store(path)
            legacy=WITHDRAWAL_REVISIONS["F58"]
            store._run("legacy",lambda groups:groups.update({
                "F58":{"phase":"WITHDRAW","withdrawal_revision":WITHDRAWAL_REVISION}
            }))
            view=Store(path).start("legacy","F58")
            self.assertEqual(legacy["prompt"],view["prompt"])
            reply=Store(path).submit("legacy","F58","WITHDRAW",{"answer":"9/2"})
            self.assertTrue(reply["withdrawal_accepted"])
            self.assertEqual(legacy["feedback"],reply["withdrawal_feedback"])
            self.assertFalse(reply["eligible_evidence"])

    def test_foundational_withdrawal_feedback_after_rejected_answer(self):
        # Distinct transfer stimulus and error; never award curricular credit.
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bridge.sqlite"
            store=Store(path)
            for number in range(1,14):
                f=f"F{number:02d}"
                with self.subTest(family=f):
                    g=GROUPS[f]
                    k=FIXTURES[f]
                    store.start("rejected",f)
                    store.submit("rejected",f,"PREDICT",{"answer":k["prediction"]})
                    e=store.submit("rejected",f,"BUILD",{"values":k["rows"]})
                    store.submit("rejected",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
                    w=store.submit("rejected",f,"REFLECT",{})
                    self.assertEqual("WITHDRAW",w["phase"])
                    self.assertNotIn("withdrawal_feedback",w)
                    wrong="[999,999]" if w["answer_kind"]=="interval" else "999"
                    exercise=WITHDRAWAL_REVISIONS.get(f,g["withdrawal"])
                    self.assertFalse(check(wrong,exercise["expr"]))
                    done=store.submit("rejected",f,"WITHDRAW",{"answer":wrong})
                    self.assertEqual("DONE",done["phase"])
                    self.assertFalse(done["withdrawal_accepted"])
                    self.assertIs(done["training_only"],True)
                    self.assertIs(done["eligible_evidence"],False)
                    self.assertEqual(exercise["feedback"],done["withdrawal_feedback"])
                    self.assertNotEqual(g["explanation"],done["withdrawal_feedback"])
                    self.assertEqual(done,Store(path).start("rejected",f))
            self.assertIn("mínimo común denominador",GROUPS["F10"]["withdrawal"]["prompt"])
            self.assertIn("mínimo común denominador",SUPPLEMENTS["F10-resta"]["prediction"]["prompt"])

    def test_withdrawal_codes_are_self_contained(self):
        # WITHDRAW omits the original stimulus: an encoding convention is
        # not a mathematical skill and must not depend on remembering it.
        cases=(
            ("F32-vertical-horizontal",("0 si es horizontal","1 si es vertical","2 si es oblicua"),"1","0"),
            ("F34-relaciones",("0 si son coincidentes","1 si son paralelas distintas","2 si son perpendiculares","3 si son otras secantes"),"2","1"),
            ("F36-unicidad",("1 si es función","0 si no es función"),"1","0"),
            ("F41-generatrices",("0 si no es par ni impar","1 si es par","2 si es impar"),"2","1"),
            ("F59-calibracion-invalida",("1 si es válida","0 si no es válida"),"0","1"),
            ("F61-orientacion-doble",("1 si es creciente","−1 si es decreciente"),"-1","1"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            for family,legend,correct,incorrect in cases:
                with self.subTest(family=family):
                    g=SUPPLEMENTS[family]
                    k=SUPPLEMENT_FIXTURES[family]
                    self.assertEqual(correct,k["withdrawal"])
                    self.assertTrue(check(correct,g["withdrawal"]["expr"]))
                    self.assertFalse(check(incorrect,g["withdrawal"]["expr"]))
                    store.start("encoding",family)
                    store.submit("encoding",family,"PREDICT",{"answer":k["prediction"]})
                    e=store.submit("encoding",family,"BUILD",{"values":k["rows"]})
                    store.submit("encoding",family,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
                    w=store.submit("encoding",family,"REFLECT",{})
                    self.assertEqual("WITHDRAW",w["phase"])
                    self.assertNotIn("stimulus",w)
                    self.assertNotIn("withdrawal_feedback",w)
                    for entry in legend:
                        self.assertIn(entry,w["prompt"])
                    done=store.submit("encoding",family,"WITHDRAW",{"answer":incorrect})
                    self.assertFalse(done["withdrawal_accepted"])
                    self.assertFalse(done["eligible_evidence"])
                    self.assertEqual(g["withdrawal"]["feedback"],done["withdrawal_feedback"])

    def test_contextual_withdrawal_prompts_and_exact_models(self):
        cases=(
            ("F31",("punto medio","segmento AB","ordenada"),"-3","3"),
            ("F49",("valor de y","asíntota horizontal"),"3/2","-2"),
            ("F51",("tres lados","muro","40 m","m²"),"200","100"),
            ("F59",("temperatura T en °C","R=87"),"15","87/5"),
            ("F28-tolerancia",("medida nominal","estrictamente menor","intervalo"),"(107/4,117/4)","[107/4,117/4]"),
            ("F40-meseta-extremo",("abscisas x","valor máximo de y"),"(-4,2]","[8,8]"),
        )
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            for family,required,correct,wrong in cases:
                with self.subTest(family=family):
                    g=ALL_GROUPS[family]
                    k=(FIXTURES if family in GROUPS else SUPPLEMENT_FIXTURES)[family]
                    self.assertTrue(check(correct,g["withdrawal"]["expr"]))
                    self.assertTrue(check(k["withdrawal"],g["withdrawal"]["expr"]))
                    self.assertFalse(check(wrong,g["withdrawal"]["expr"]))
                    store.start("context",family)
                    store.submit("context",family,"PREDICT",{"answer":k["prediction"]})
                    e=store.submit("context",family,"BUILD",{"values":k["rows"]})
                    store.submit("context",family,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
                    w=store.submit("context",family,"REFLECT",{})
                    self.assertEqual("WITHDRAW",w["phase"])
                    self.assertNotIn("stimulus",w)
                    self.assertNotIn("withdrawal_feedback",w)
                    for fragment in required:
                        self.assertIn(fragment,w["prompt"])
                    done=store.submit("context",family,"WITHDRAW",{"answer":wrong})
                    self.assertFalse(done["withdrawal_accepted"])
                    self.assertFalse(done["eligible_evidence"])
                    self.assertEqual(g["withdrawal"]["feedback"],done["withdrawal_feedback"])

    def test_review_hints_cover_families_without_fixture_literals(self):
        self.assertEqual(set(GROUPS),set(BUILD_REVIEW_HINTS))
        self.assertEqual(67,len(set(BUILD_REVIEW_HINTS.values())))
        self.assertTrue(set(BUILD_REVIEW_OVERRIDES)<=set(SUPPLEMENTS))
        for family,g in ALL_GROUPS.items():
            with self.subTest(family=family):
                hint=build_review_hint(family)
                self.assertTrue(hint.strip())
                self.assertNotEqual(g["explanation"],hint)
                self.assertNotEqual(g["choices"][0],hint)
                self.assertNotEqual(g["withdrawal"]["feedback"],hint)
        # Independent semantic anchors for common failure mechanisms.
        for family,fragment in (("F01","cada sumando"),("F19","signo y dominio"),
                ("F26","exclusiones originales"),("F40","lugares donde se alcanza"),
                ("F54","preimágenes"),("F66","positividad"),
                ("F58-identidad-restringida","rama"),("F51-costo-medio","cantidad entera")):
            self.assertIn(fragment,build_review_hint(family))

    def test_repeated_mismatches_are_observations_not_diagnoses(self):
        from mm110_direct_probes import GROUPS as PROBE_GROUPS
        self.assertEqual(set(GROUPS),set(PROBE_GROUPS))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bridge.sqlite"
            s=Store(path)
            def begin(learner):
                s.start(learner,"F01")
                s.submit(learner,"F01","PREDICT",{"answer":"21"})
            def submit(learner,values):
                return Store(path).submit(learner,"F01","BUILD",{"values":values})
            begin("u")
            self.assertNotIn("recovery",submit("u",["999","15","21"]))
            # A different cell does not establish recurrence.
            self.assertNotIn("recovery",submit("u",["6","999","21"]))
            # The same cell remains incorrect after reopening the database.
            again=submit("u",["6","998","21"])
            self.assertEqual([1],again["recovery"]["cells"])
            self.assertEqual("F01",again["recovery"]["probe_group"])
            self.assertFalse(again["eligible_evidence"])
            # Format errors, including mixed format/math errors, break history.
            self.assertNotIn("recovery",submit("u",["1/0","999","21"]))
            self.assertNotIn("recovery",submit("u",["6","999","21"]))
            begin("other")
            self.assertNotIn("recovery",submit("other",["6","999","21"]))
            self.assertIn("recovery",submit("u",["6","998","21"]))
            done=submit("u",["6","15","21"])
            self.assertEqual("EXPLAIN",done["phase"])
            self.assertNotIn("recovery",done)
            self.assertNotIn("recovery",Store(path).start("u","F01"))

    def test_recovery_transfer_observations_are_ordered_and_not_credit(self):
        from mm110_direct_probes import Store as ProbeStore, INDEX, exact as probe_exact
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bridge.sqlite"
            s=Store(path); probes=ProbeStore(path)
            g=GROUPS["F01"]; k=FIXTURES["F01"]
            def build(learner,values):
                return s.submit(learner,"F01","BUILD",{"values":values},
                                probe_accepted_count=probes.accepted_count(learner,"F01"))
            def accept_probe(learner):
                p=probes.start(learner,"F01")
                item=INDEX[p["id"]]
                value=probe_exact(item)
                answer=answer_text(value) if not isinstance(value,str) else value
                reason=p["choices"].index(item["choices"][0])
                result=probes.submit(learner,p["attempt_id"],answer,reason)
                self.assertTrue(result["accepted"])
                self.assertEqual(result,probes.submit(learner,p["attempt_id"],answer,reason))
            for learner,new_probe,prior_probe,transfer in (
                    ("after_ok",True,False,True),("after_wrong",True,False,False),
                    ("prior_only",False,True,True),("no_probe",False,False,True)):
                with self.subTest(learner=learner):
                    if prior_probe:accept_probe(learner)
                    s.start(learner,"F01")
                    s.submit(learner,"F01","PREDICT",{"answer":k["prediction"]})
                    wrong=["999"]+k["rows"][1:]
                    self.assertNotIn("recovery",build(learner,wrong))
                    self.assertIn("recovery",build(learner,wrong))
                    if new_probe:accept_probe(learner)
                    self.assertEqual(int(prior_probe or new_probe),probes.accepted_count(learner,"F01"))
                    e=build(learner,k["rows"])
                    self.assertEqual("EXPLAIN",e["phase"])
                    self.assertNotIn("recovery_observation",e)
                    s.submit(learner,"F01","EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
                    w=s.submit(learner,"F01","REFLECT",{})
                    self.assertNotIn("recovery_observation",w)
                    done=s.submit(learner,"F01","WITHDRAW",{"answer":k["withdrawal"] if transfer else "999"})
                    self.assertEqual({"authority":"FORMATIVE_ONLY",
                        "probe":"NEW_ACCEPTED_PROBE" if new_probe else "NO_NEW_ACCEPTED_PROBE",
                        "construction_corrected":True,"transfer":"ACCEPTED" if transfer else "NOT_ACCEPTED"},
                        done["recovery_observation"])
                    self.assertFalse(done["eligible_evidence"])
                    self.assertEqual(done,Store(path).start(learner,"F01"))
            self.assertEqual(0,probes.accepted_count("another","F01"))
            self.assertEqual(0,probes.accepted_count("after_ok","F02"))

    def test_p20_expanded_rational_division_preserves_all_exclusions(self):
        f="F09-division-desarrollada";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertTrue(check(k["prediction"],g["prediction"]["expr"]))
        for row,value in zip(g["rows"],k["rows"]):
            self.assertTrue(check(value,row["expr"]),(row["label"],value))
        # The reduced expression alone excludes only 2 and 3; cancellation
        # cannot restore -6, -5 or 4 to the original domain.
        for wrong in ("[2,2] union [3,3]","[-5,-5] union [2,2] union [3,3] union [4,4]"):
            self.assertFalse(check(wrong,g["rows"][-1]["expr"]))
        self.assertFalse(check("[-3,-3] union [1,1] union [5,5]",g["withdrawal"]["expr"]))
        self.assertTrue(check(k["withdrawal"],g["withdrawal"]["expr"]))
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"bridge.sqlite")
            s.start("p20",f);s.submit("p20",f,"PREDICT",{"answer":k["prediction"]})
            bad=k["rows"][:];bad[-1]="[2,2] union [3,3]"
            result=s.submit("p20",f,"BUILD",{"values":bad})
            self.assertEqual("BUILD",result["phase"]);self.assertFalse(result["eligible_evidence"])
            e=s.submit("p20",f,"BUILD",{"values":k["rows"]})
            self.assertEqual("EXPLAIN",e["phase"])
            s.submit("p20",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=s.submit("p20",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=s.submit("p20",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P20_F09 four expanded polynomial factorizations; exact reduced coefficients; five original exclusions; independent withdrawal; no credit",flush=True)

    def test_p202_direct_distance_and_walk(self):
        f="F30-recorrido-directo";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        for row,value in zip(g["rows"],k["rows"]):
            self.assertTrue(check(value,row["expr"]),(row["label"],value))
        for idx,wrong in ((1,"20"),(3,"-20"),(4,"25"),(5,"35"),(6,"-25"),(9,"0")):
            self.assertFalse(check(wrong,g["rows"][idx]["expr"]))
        self.assertFalse(check(k["prediction"],g["withdrawal"]["expr"]))
        self.assertTrue(check(k["withdrawal"],g["withdrawal"]["expr"]))
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"bridge.sqlite")
            s.start("p202",f);s.submit("p202",f,"PREDICT",{"answer":k["prediction"]})
            bad=k["rows"][:];bad[3]="-20"
            result=s.submit("p202",f,"BUILD",{"values":bad})
            self.assertEqual("BUILD",result["phase"]);self.assertFalse(result["eligible_evidence"])
            e=s.submit("p202",f,"BUILD",{"values":k["rows"]})
            s.submit("p202",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=s.submit("p202",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=s.submit("p202",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P202_F30 signed displacements versus length; direct and orthogonal paths; reversal and axis limits; independent withdrawal; no credit",flush=True)

    def test_p204_compound_negative_and_connectives(self):
        f="F24-doble-negativa";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        for row,value in zip(g["rows"],k["rows"]):
            self.assertTrue(check(value,row["expr"]),(row["label"],value))
        # Keep canonical serialization distinct from valid learner notation.
        union_expr=g["rows"][3]["expr"]
        self.assertEqual("(-inf,inf)",answer_text(exact(union_expr)))
        self.assertTrue(check("R",union_expr))
        self.assertTrue(check("(-inf,inf)",union_expr))
        self.assertFalse(check("(-inf,0) union (0,inf)",union_expr))
        for idx,bad in ((0,"(8,inf)"),(1,"(-inf,-7]"),(2,"(-7,8]"),
                        (3,"[-7,8)"),(5,"(-inf,43/5]"),(6,"(-inf,-17/3] union (43/5,inf)")):
            self.assertFalse(check(bad,g["rows"][idx]["expr"]))
        self.assertFalse(check("[-21/2,19/2)",g["withdrawal"]["expr"]))
        self.assertTrue(check(k["withdrawal"],g["withdrawal"]["expr"]))
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p204",f);store.submit("p204",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[3]="[-7,8)"
            bad=store.submit("p204",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p204",f,"BUILD",{"values":k["rows"]})
            store.submit("p204",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=store.submit("p204",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=store.submit("p204",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P204_F24 two reversed comparisons; intersection versus union; disjoint union; exact independent withdrawal; no credit",flush=True)

    def test_p206_inverse_model_and_exposure(self):
        from mm110_guided_bridges import normalize
        f="F03-reconstruccion-modelo";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"26/7"),(2,"11/9"),(3,"17/13"),(4,"4/11"),(5,"1")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("8",g["withdrawal"]["expr"]))
        # Compare full normalized operands and results, never only a single scalar.
        import re
        formative=["(13/7)x^4-(11/9)x^2+23/11","(13/7)x^4+(17/13)x-19/11","-(11/9)x^2-(17/13)x+42/11","-(19/7)x^3+(23/8)x-31/6","(19/7)x^3-(11/8)x+17/6","(3/2)x-7/3"]
        stimuli=[normalize(x) for x in formative]
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m1-f03-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for name in ("MM110_M1_BANK.json","MM110_M1_RESERVED.json")
               for i in json.loads((docs/name).read_text(encoding="utf8"))["items"]
               if i["family"]=="F03" and i["id"] in active and i["stage"] in ("C","T","E")]
        self.assertEqual(22,len(items))
        for item in items:
            with self.subTest(item=item["id"]):
                self.assertEqual("equivalent",item["operation"])
                source=item["arguments"][0]
                parts=re.fullmatch(r"\(([^()]+)\)[+-]\(([^()]+)\)",source)
                self.assertIsNotNone(parts)
                for operand in (*parts.groups(),item["expected"]):
                    self.assertNotIn(normalize(operand),stimuli)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p206",f);store.submit("p206",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[4]="4/11"
            bad=store.submit("p206",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p206",f,"BUILD",{"values":k["rows"]})
            store.submit("p206",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=store.submit("p206",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=store.submit("p206",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P206_F03 inverse coefficients, zero residual, 22 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p207_trinomial_products_and_exposure(self):
        from mm110_guided_bridges import normalize
        f="F04-productos-trinomios";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"21"),(2,"91"),(4,"18"),(5,"-39"),(7,"0"),(9,"84")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("426",g["withdrawal"]["expr"]))
        # Independent expected whole polynomials, not just the requested coefficient.
        self.assertEqual(normalize("98x^4+45x^2+105x-143"),normalize("(7x^2-3x+11)(14x^2+6x-13)"))
        self.assertEqual(normalize("-51x^4+104x^3+483x^2-18x-437"),normalize("(17x^2+5x-19)(-3x^2+7x+23)"))
        import re
        stimuli=[normalize(x) for x in ["7x^2-3x+11","14x^2+6x-13","98x^4+45x^2+105x-143","17x^2+5x-19","-3x^2+7x+23","-51x^4+104x^3+483x^2-18x-437"]]
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m1-f04-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for name in ("MM110_M1_BANK.json","MM110_M1_RESERVED.json")
               for i in json.loads((docs/name).read_text(encoding="utf8"))["items"]
               if i["family"]=="F04" and i["id"] in active and i["stage"] in ("C","T","E")]
        self.assertEqual(25,len(items))
        for item in items:
            with self.subTest(item=item["id"]):
                self.assertEqual("equivalent",item["operation"])
                source=item["arguments"][0]
                parts=re.findall(r"\(([^()]+)\)",source)
                prefix=source.split("(",1)[0]
                self.assertTrue(parts)
                operands=([prefix] if prefix else [])+parts
                self.assertGreaterEqual(len(operands),2)
                self.assertEqual(source,prefix+"".join("("+part+")" for part in parts))
                for operand in (*operands,item["expected"]):
                    self.assertNotIn(normalize(operand),stimuli)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p207",f);store.submit("p207",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[5]="-39"
            bad=store.submit("p207",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p207",f,"BUILD",{"values":k["rows"]})
            store.submit("p207",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=store.submit("p207",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=store.submit("p207",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P207_F04 nine products, cancellation, 25 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p208_false_identity_and_exposure(self):
        from mm110_guided_bridges import normalize
        f="F05-identidad-residuo";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"121"),(1,"289"),(2,"0"),(3,"-374"),(4,"289"),(5,"1"),(6,"0"),(7,"0")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("494",g["withdrawal"]["expr"]))
        self.assertEqual(normalize("121x^2-374x+289"),normalize("(11x-17)^2"))
        self.assertEqual(normalize("121x^2-289"),normalize("(11x-17)(11x+17)"))
        self.assertEqual(normalize("-374x"),normalize("(11x-17)^2-(121x^2+289)"))
        self.assertEqual(normalize("988x"),normalize("(13x+19)^2-(13x-19)^2"))
        import re
        stimuli=[normalize(x) for x in ["11x-17","11x+17","121x^2-374x+289","121x^2+289","121x^2-289","13x+19","13x-19","169x^2+494x+361","169x^2-494x+361","988x","-374x"]]
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m1-f05-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for name in ("MM110_M1_BANK.json","MM110_M1_RESERVED.json")
               for i in json.loads((docs/name).read_text(encoding="utf8"))["items"]
               if i["family"]=="F05" and i["id"] in active and i["stage"] in ("C","T","E")]
        self.assertEqual(29,len(items))
        for item in items:
            with self.subTest(item=item["id"]):
                self.assertEqual("equivalent",item["operation"])
                source=item["arguments"][0]
                parts=re.findall(r"\(([^()]+)\)(?:\^([23]))?",source)
                self.assertTrue(parts)
                self.assertRegex(source,r"^\([^()]+\)(?:\^[23](?:-(?:\([^()]+\)\^[23]|x\^2))?|\([^()]+\))$")
                candidates=[item["expected"],source]
                for base,power in parts:
                    candidates.append(base)
                    if power:candidates.append("("+base+")^"+power)
                if source.endswith("-x^2"):candidates.append("x^2")
                for operand in candidates:
                    self.assertNotIn(normalize(operand),stimuli)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p208",f);store.submit("p208",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[6]="0"
            bad=store.submit("p208",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p208",f,"BUILD",{"values":k["rows"]})
            store.submit("p208",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=store.submit("p208",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=store.submit("p208",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P208_F05 exact identity residual, 29 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p209_original_domain_and_exposure(self):
        from mm110_guided_bridges import rational_key, rational_normalize
        from fractions import Fraction
        f="F08-cancelacion-parcial";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"[-19,-19]"),(1,"[-19,-19] union [23,23]"),(2,"∅"),(3,"(-inf,-19) union (-19,inf)"),(4,"19"),(5,"391"),(6,"1"),(7,"-1")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        # Wrong but well-formed sets are false; malformed syntax is an error.
        for empty_alias in ("∅","vacio","vacío"):
            self.assertFalse(check(empty_alias,g["rows"][2]["expr"]))
        with self.assertRaisesRegex(ValueError,"interval syntax"):
            check("empty",g["rows"][2]["expr"])
        self.assertFalse(check("[31,31]",g["withdrawal"]["expr"]))
        a,b=rational_key("((x-23)^2*(x+17))/((x-23)*(x+19)^2)"),rational_key("((x-23)*(x+17))/(x+19)^2")
        self.assertEqual(a[:2],b[:2]);self.assertNotEqual(a[2],b[2])
        self.assertEqual((Fraction(-19),Fraction(23)),a[2])
        self.assertEqual((Fraction(-19),),b[2])
        with self.assertRaises(ValueError):exact(["rational_sign","((x-23)^2*(x+17))/((x-23)*(x+19)^2)",23])
        with self.assertRaises(ValueError):exact(["rational_sign","((x-23)^2*(x+17))/((x-23)*(x+19)^2)",-19])
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m2-f08-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for name in ("MM110_M2_F08_BANK.json","MM110_M2_F08_EXAM.json","MM110_M2_RECOVERY.json")
               for i in json.loads((docs/name).read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E")]
        self.assertEqual(16,len(items))
        formative=[rational_key(x) for x in ["((x-23)^2*(x+17))/((x-23)*(x+19)^2)","((x-23)*(x+17))/(x+19)^2","(x+29)^2/((x+29)*(x-31))","(x^2-1369)/(x+37)"]]
        legacy=next(i for i in items if i["id"]=="m2-f08-t-1-reserve")
        self.assertEqual(rational_key("(x^2-36)/(x+6)"),rational_key(legacy["expression"]))
        self.assertEqual(["difference","R",["rational_exclusions","(x^2-1369)/(x+37)"]],SUPPLEMENTS["F08-dominio-original"]["withdrawal"]["expr"])
        for item in items:
            with self.subTest(item=item["id"]):
                scored=rational_key(item["expression"])
                self.assertEqual(tuple(sorted(map(Fraction,item["expected"]))),scored[2])
                self.assertNotIn(scored,formative)
                self.assertNotIn(scored[2],[x[2] for x in formative])
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p209",f);store.submit("p209",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[0]="[-19,-19]"
            bad=store.submit("p209",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p209",f,"BUILD",{"values":k["rows"]})
            store.submit("p209",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            w=store.submit("p209",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("stimulus",w)
            done=store.submit("p209",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P209_F08 exact original domains, 16 assessed items, prior withdrawal collision repaired, independent withdrawal; no credit",flush=True)

    def test_p2011_complex_fraction_two_methods_and_exposure(self):
        from mm110_guided_bridges import rational_key
        from fractions import Fraction
        f="F11-doble-metodo";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"-6"),(1,"391"),(2,"2"),(3,"11"),(4,"1"),(5,"-6"),(6,"3"),(7,"[-23,-23] union [17,17]"),(8,"3"),(9,"-11")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("[-31,-31] union [29,29]",g["withdrawal"]["expr"]))
        a=rational_key("(1/(x-17)+2/(x+23))/(1/(x-17)+1/(x+23))")
        w=rational_key("(1/(x-29)+3/(x+31))/(1/(x-29)+1/(x+31))")
        self.assertEqual(a[:2],rational_key("(3x-11)/(2x+6)")[:2])
        self.assertEqual(w[:2],rational_key("(2x-28)/(x+1)")[:2])
        self.assertEqual(a[2],tuple(map(Fraction,(-23,-3,17))))
        self.assertEqual(w[2],tuple(map(Fraction,(-31,-1,29))))
        self.assertNotEqual(a,rational_key("(3x-11)/(2x+6)"))
        with self.assertRaises(ValueError):exact(["rational_sign","(1/(x-17)+2/(x+23))/(1/(x-17)+1/(x+23))",-3])
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m2-f11-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for name in ("MM110_M2_F11_BANK.json","MM110_M2_RECOVERY.json")
               for i in json.loads((docs/name).read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E")]
        self.assertEqual(16,len(items))
        for item in items:
            with self.subTest(item=item["id"]):
                scored=rational_key(item["expression"])
                n,d,excluded=item["expected"]
                self.assertEqual(scored[:2],rational_key("("+n+")/("+d+")")[:2])
                self.assertEqual(tuple(sorted(map(Fraction,excluded))),scored[2])
                self.assertNotIn(scored[:2],[a[:2],w[:2]])
                self.assertNotIn(scored[2],[a[2],w[2]])
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2011",f);store.submit("p2011",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[7]="[-23,-23] union [17,17]"
            bad=store.submit("p2011",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2011",f,"BUILD",{"values":k["rows"]})
            store.submit("p2011",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2011",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2011",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2011_F11 two methods, 16 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p2012_choose_radical_multiplier_and_exposure(self):
        from mm110_guided_bridges import parse_radical
        f="F13-semejantes-conjugado";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"4"),(1,"3"),(2,"5"),(3,"43"),(4,"11/43"),(5,"2"),(6,"461"),(7,"52/461"),(8,"65/461"),(9,"13")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("17/188",g["withdrawal"]["expr"]))
        cases=[("sqrt(172)+3*sqrt(387)","sqrt(43)/43",11),("2*sqrt(116)-5*sqrt(37)","(-52*sqrt(29)-65*sqrt(37))/461",13),("sqrt(188)-2*sqrt(423)","-17*sqrt(47)/188",17)]
        for den,result,num in cases:
            self.assertEqual(parse_radical(str(num)),parse_radical("("+den+")*("+result+")"))
        self.assertEqual(parse_radical("11*sqrt(43)"),parse_radical("sqrt(172)+3*sqrt(387)"))
        self.assertEqual(parse_radical("-4*sqrt(47)"),parse_radical("sqrt(188)-2*sqrt(423)"))
        self.assertEqual(parse_radical("-461"),parse_radical("(2*sqrt(116)-5*sqrt(37))*(4*sqrt(29)+5*sqrt(37))"))
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m2-f13-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for name in ("MM110_M2_F13_BANK.json","MM110_M2_RECOVERY.json")
               for i in json.loads((docs/name).read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E")]
        self.assertEqual(16,len(items))
        values=[parse_radical(r) for _,r,_ in cases]
        denominators=[parse_radical(d) for d,_,_ in cases]
        for item in items:
            with self.subTest(item=item["id"]):
                self.assertEqual("rationalized",item["operation"])
                num,den=item["oracle_args"];n,d,excluded=item["expected"]
                self.assertEqual([],excluded)
                result="("+n+")/("+d+")"
                self.assertEqual(parse_radical(num),parse_radical("("+den+")*("+result+")"))
                self.assertNotIn(parse_radical(result),values)
                self.assertNotIn(parse_radical(den),denominators)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2012",f);store.submit("p2012",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[6]="461"
            bad=store.submit("p2012",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2012",f,"BUILD",{"values":k["rows"]})
            store.submit("p2012",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2012",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2012",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2012_F13 appropriate multiplier, signed conjugate, 16 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p2013_constant_denominator_equivalence_and_exposure(self):
        from mm110_guided_bridges import rational_key
        from fractions import Fraction
        f="F14-denominadores-constantes";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"18"),(1,"94"),(2,"5"),(3,"37"),(4,"[7,7]"),(5,"14"),(6,"[0,0]"),(7,"8"),(8,"R"),(9,"696"),(10,"696")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("[23/17,23/17]",g["withdrawal"]["expr"]))
        cases=[["(3x+11)/4-(x+7)/6","(5x+13)/8-2"],["(3x+11)/4-(x+7)/6","(7x+19)/12"],["(3x+11)/4-(x+7)/6","(7x+23)/12"],["(5x-13)/6+(x+9)/4","(3x-7)/8"]]
        def key(s):
            n,d,ex=rational_key(s)
            self.assertEqual((),ex)
            self.assertEqual({0:Fraction(1)},dict(d))
            return n
        def pair(l,r):return frozenset((key(l),key(r)))
        pairs=[pair(l,r) for l,r in cases]
        cleared=[pair("24*("+l+")","24*("+r+")") for l,r in cases]
        for l,r in cases:
            self.assertEqual(exact(["rational_solutions",l,r]),
                             exact(["rational_solutions","24*("+l+")","24*("+r+")"]))
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m3-f14-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for i in json.loads((docs/"MM110_M3_F14_BANK.json").read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E")]
        self.assertEqual(13,len(items))
        for item in items:
            with self.subTest(item=item["id"]):
                l,r=item["expression"].split("=")
                self.assertNotIn(pair(l,r),pairs+cleared)
                target=exact(["rational_solutions",l,r])
                if item["expected"][1] not in ("R","vacio"):
                    self.assertTrue(check("["+item["expected"][1]+","+item["expected"][1]+"]",["rational_solutions",l,r]))
                    self.assertNotIn(target,[exact(["rational_solutions",*cases[0]]),exact(["rational_solutions",*cases[3]])])
                else:
                    self.assertTrue(check(item["expected"][1],["rational_solutions",l,r]))
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2013",f);store.submit("p2013",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[3]="37"
            bad=store.submit("p2013",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2013",f,"BUILD",{"values":k["rows"]})
            store.submit("p2013",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2013",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2013",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2013_F14 reversible constant denominator clearing, 13 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_negative_discriminant_rational_equation_has_no_real_roots(self):
        from mm110_f01_oracle import Budget
        self.assertEqual((),exact(["rational_solutions","5*(3x+17)^2","-20"]))
        self.assertTrue(check("vacio",["rational_solutions","x^2+1","0"]))
        self.assertTrue(check("vacio",["rational_solutions","-x^2-1","0"]))
        self.assertTrue(check("[-17/3,-17/3]",["rational_solutions","5*(3x+17)^2","0"]))
        self.assertTrue(check("[-2,-2] union [2,2]",["rational_solutions","x^2","4"]))
        with self.assertRaises(Budget):
            exact(["rational_solutions","x^2","2"])

    def test_p2015_zero_factor_and_square_root_choice(self):
        from mm110_guided_bridges import rational_key
        f="F15-producto-cero-eleccion";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"29"),(1,"1"),(2,"-29/7"),(3,"[29/7,29/7]"),(4,"363"),(5,"-11"),(6,"21"),(7,"10"),(8,"[21,21]"),(9,"vacio"),(10,"[0,0]"),(11,"29"),(12,"363")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("[-37/11,-37/11]",g["withdrawal"]["expr"]))
        cases=[["7x^2","29x"],["3*(2x-31)^2","363"],["5*(3x+17)^2","0"],["5*(3x+17)^2","-20"],["11x^2","-37x"]]
        def monic(l,r):
            n,d,excluded=rational_key("("+l+")-("+r+")")
            self.assertEqual((),excluded)
            p=dict(n)
            return tuple(sorted((i,c/p[2]) for i,c in p.items()))
        keys=[monic(l,r) for l,r in cases]
        targets=[exact(["rational_solutions",l,r]) for l,r in cases]
        self.assertEqual(len(cases),len(set(keys)))
        self.assertEqual(monic(*cases[0]),monic("x*(7x-29)","0"))
        self.assertEqual(monic(*cases[4]),monic("x*(11x+37)","0"))
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m3-f15-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for i in json.loads((docs/"MM110_M3_F15_BANK.json").read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E")]
        self.assertEqual(13,len(items))
        for item in items:
            with self.subTest(item=item["id"]):
                l,r=item["expression"].split("=")
                self.assertNotIn(monic(l,r),keys)
                roots=item["expected"][1].split(";")
                answer=" union ".join("["+v+","+v+"]" for v in roots)
                self.assertTrue(check(answer,["rational_solutions",l,r]))
                self.assertNotIn(exact(["rational_solutions",l,r]),targets)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2015",f);store.submit("p2015",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[3]="[29/7,29/7]"
            bad=store.submit("p2015",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2015",f,"BUILD",{"values":k["rows"]})
            store.submit("p2015",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2015",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2015",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2015_F15 zero factor and square-root branches, 13 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p2016_isolate_absolute_distance_and_exposure(self):
        from fractions import Fraction
        from mm110_guided_bridges import rational_key
        f="F20-aislar-distancia";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"-14"),(1,"-11"),(2,"-31/7"),(3,"11"),(4,"6"),(5,"20/7"),(6,"[6,6]"),(7,"19"),(8,"vacio"),(9,"1"),(10,"[31/7,31/7]"),(11,"14"),(12,"14")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("[-28/5,-28/5]",g["withdrawal"]["expr"]))
        cases=[[-7,31,11],[-7,31,0],[-7,31,-1],[5,41,13]]
        def key(a,b,t):
            a,b,t=map(Fraction,(a,b,t))
            return (-b/a,t/abs(a))
        keys=[key(*c) for c in cases]
        targets=[exact(["absolute_solutions",*c]) for c in cases]
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m3-f20-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for i in json.loads((docs/"MM110_M3_F20_BANK.json").read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E") and not i.get("retired_from_new_attempts")]
        self.assertEqual(18,len(items))
        self.assertIn("m3-f20-t-5",{i["id"] for i in items})
        for item in items:
            with self.subTest(item=item["id"]):
                l,r=item["expression"].split("=")
                self.assertTrue(l.startswith("abs(") and l.endswith(")"))
                n,d,ex=rational_key(l[4:-1])
                self.assertEqual((),ex)
                coeff=dict(n);a,b,t=coeff[1],coeff.get(0,Fraction(0)),Fraction(r)
                self.assertNotIn(key(a,b,t),keys)
                target=exact(["absolute_solutions",a,b,t])
                if item["expected"][1]=="vacio":
                    self.assertEqual((),target)
                else:
                    self.assertTrue(check(" union ".join("["+v+","+v+"]" for v in item["expected"][1].split(";")),["absolute_solutions",a,b,t]))
                    self.assertNotIn(target,[v for v in targets if v])
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2016",f);store.submit("p2016",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[1]="-11"
            bad=store.submit("p2016",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2016",f,"BUILD",{"values":k["rows"]})
            store.submit("p2016",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2016",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2016",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2016_F20 isolate distance, 18 active assessed items screened, independent withdrawal; no credit",flush=True)

    def test_p2017_multi_component_interval_endpoints(self):
        from mm110_interval_checks import parse as parse_interval
        f="F22-componentes-extremos";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        for i,bad in ((0,"vacio"),(1,"(-inf,-13/4) union (-13/4,inf)"),(2,"(-inf,-13/4] union (17/3,29/4)"),(3,"[-13/4,17/3] union [29/4,inf)"),(4,"[-13/4,17/3] union [29/4,inf)"),(5,"(-inf,-13/4] union (17/3,29/4)"),(6,"R"),(7,"[-13/4,-13/4]")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("[-19/5,23/7]",g["withdrawal"]["expr"]))
        self.assertFalse(check("[-19/5,-19/5]",g["withdrawal"]["expr"]))
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m4-f22-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for i in json.loads((docs/"MM110_M4_F22_BANK.json").read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E") and not i.get("retired_from_new_attempts")]
        self.assertEqual(15,len(items))
        novel_operands=[parse_interval(v) for v in ("(-inf,-13/4] union (17/3,29/4)","[-13/4,17/3] union [29/4,inf)","[-19/5,23/7]","(-inf,-19/5] union [23/7,31/6)")]
        novel_targets=[parse_interval(v) for v in k["rows"]+[k["withdrawal"]] if v not in ("vacio","(-inf,inf)")]
        for item in items:
            with self.subTest(item=item["id"]):
                self.assertNotIn(parse_interval(item["left"]),novel_operands)
                if item["right"]:
                    self.assertNotIn(parse_interval(item["right"]),novel_operands)
                target=parse_interval(item["expected"])
                op=item["operation"]
                expr=(["difference","R",item["left"]] if op=="complement" else
                      ["union",item["left"],"vacio"] if op=="equivalence" else
                      [op,item["left"],item["right"]])
                self.assertTrue(check(item["expected"],expr))
                if target and target!=parse_interval("R"):
                    self.assertNotIn(target,novel_targets)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2017",f);store.submit("p2017",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[0]="vacio"
            bad=store.submit("p2017",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2017",f,"BUILD",{"values":k["rows"]})
            store.submit("p2017",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2017",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2017",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2017_F22 multi-component endpoint sets, 15 assessed records screened, independent withdrawal; no credit",flush=True)

    def test_p2018_affine_two_member_order(self):
        from fractions import Fraction
        from mm110_interval_checks import parse as parse_interval
        f="F23-dos-miembros";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        # Direct substitution in original two-member inequalities, not the guided evaluator.
        for a,b,c,d,relation,edge,include in (
            (7,-19,12,24,lambda l,r:l>=r,Fraction(-43,5),True),
            (4,17,-3,-12,lambda l,r:l<r,Fraction(-29,7),False),
            (3,26,14,-15,lambda l,r:l>r,Fraction(41,11),False)):
            self.assertTrue(relation(a*(edge-1)+b,c*(edge-1)+d))
            self.assertEqual(include,relation(a*edge+b,c*edge+d))
            self.assertFalse(relation(a*(edge+1)+b,c*(edge+1)+d))
        for x in (Fraction(-17,9),Fraction(0),Fraction(101,7)):
            self.assertTrue(11*x-17<=11*x-17)
            self.assertFalse(11*x-17<11*x-17)
        for i,bad in ((0,"5"),(1,"-43"),(2,"43/5"),(3,"[-43/5,inf)"),(4,"-7"),(5,"29/7"),(6,"(-inf,-29/7]"),(7,"vacio"),(8,"R")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("[41/11,inf)",g["withdrawal"]["expr"]))
        self.assertFalse(check("(-inf,41/11]",g["withdrawal"]["expr"]))
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m4-f23-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for i in json.loads((docs/"MM110_M4_F23_BANK.json").read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E") and not i.get("retired_from_new_attempts")]
        self.assertTrue(items)
        self.assertTrue({"C1","C2","T","E"}<=set(i["stage"] for i in items))
        nontrivial=[parse_interval(k["rows"][i]) for i in (3,6)]+[parse_interval(k["withdrawal"])]
        for item in items:
            self.assertNotIn(parse_interval(item["expected"][1]),nontrivial)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2018",f);store.submit("p2018",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[3]="[-43/5,inf)"
            bad=store.submit("p2018",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2018",f,"BUILD",{"values":k["rows"]})
            store.submit("p2018",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2018",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2018",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2018_F23 direct original inequalities, nontrivial result screen, independent withdrawal; no credit",flush=True)

    def test_p2019_absolute_negative_coefficient_branches(self):
        from fractions import Fraction
        from mm110_interval_checks import parse as parse_interval
        f="F27-ramas-coeficiente-negativo";g=SUPPLEMENTS[f];k=SUPPLEMENT_FIXTURES[f]
        self.assertEqual(k["prediction"],answer_text(exact(g["prediction"]["expr"])))
        self.assertEqual(k["rows"],[answer_text(exact(r["expr"])) for r in g["rows"]])
        self.assertEqual(k["withdrawal"],answer_text(exact(g["withdrawal"]["expr"])))
        # Independently evaluate the original absolute constraints at endpoints and on each region.
        for a,b,c,l,h in ((-11,34,15,Fraction(19,11),Fraction(49,11)),(-7,-19,11,Fraction(-30,7),Fraction(-8,7))):
            for x in (l-1,l,l+Fraction(1,100),(l+h)/2,h-Fraction(1,100),h,h+1):
                p=a*x+b
                self.assertEqual(l<=x<=h,abs(p)<=c)
                self.assertEqual(x<l or x>h,abs(p)>c)
                self.assertEqual(x<=l or x>=h,abs(p)>=c)
                self.assertEqual(l<=x<=h,p<=c and -p<=c)
                self.assertEqual(x<l or x>h,p>c or -p>c)
        for i,bad in ((0,"-34/11"),(1,"-15/11"),(2,"(-inf,19/11]"),(3,"[49/11,inf)"),(4,"R"),(5,"[19/11,inf)"),(6,"(-inf,49/11)"),(7,"(19/11,49/11)")):
            self.assertFalse(check(bad,g["rows"][i]["expr"]))
        self.assertFalse(check("(-inf,-30/7) union (-8/7,inf)",g["withdrawal"]["expr"]))
        docs=ROOT/"docs/mm110"
        manifest=json.loads((docs/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        activity=next(a for a in manifest["activities"] if a["activity_id"]=="m4-f27-pilot")
        active=set().union(*map(set,activity["mode_item_ids"].values()))
        items=[i for i in json.loads((docs/"MM110_M4_F27_BANK.json").read_text(encoding="utf8"))["items"]
               if i["id"] in active and i["stage"] in ("C1","C2","T","E") and not i.get("retired_from_new_attempts")]
        self.assertTrue({"C1","C2","T","E"}<=set(i["stage"] for i in items))
        nontrivial=[parse_interval(k["rows"][i]) for i in (4,7)]+[parse_interval(k["withdrawal"])]
        for item in items:
            self.assertNotIn(parse_interval(item["expected"][1]),nontrivial)
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"bridge.sqlite")
            store.start("p2019",f);store.submit("p2019",f,"PREDICT",{"answer":k["prediction"]})
            wrong=k["rows"][:];wrong[2]="(-inf,19/11]"
            bad=store.submit("p2019",f,"BUILD",{"values":wrong})
            self.assertEqual("BUILD",bad["phase"]);self.assertFalse(bad["eligible_evidence"])
            e=store.submit("p2019",f,"BUILD",{"values":k["rows"]})
            store.submit("p2019",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
            v=store.submit("p2019",f,"REFLECT",{})
            self.assertEqual("WITHDRAW",v["phase"]);self.assertNotIn("stimulus",v)
            done=store.submit("p2019",f,"WITHDRAW",{"answer":k["withdrawal"]})
            self.assertTrue(done["withdrawal_accepted"]);self.assertFalse(done["eligible_evidence"])
        print("MM110_P2019_F27 independent absolute branches, assessed result screen, withdrawal; no credit",flush=True)
