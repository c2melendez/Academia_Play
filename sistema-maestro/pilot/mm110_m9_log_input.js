/* Write exact logarithmic answers without exposing the transport grammar. */
const m9LogInput = (() => {
  const fields = new Map();
  const forms = {
    integer: "Número entero",
    fraction: "Fracción",
    natural: "Logaritmo natural",
    base: "Logaritmo con base",
    ratio: "Cociente de logaritmos naturales"
  };
  const style = document.createElement("style");
  style.textContent = `
    .m9-log-input { min-width:0; margin:.5rem 0; padding:.65rem }
    .m9-log-input select { max-width:100%; min-height:44px; font:inherit }
    .m9-log-input input { margin:0; min-width:0 }
    .m9-log-input .log-fraction { border-top:1px solid currentColor; padding-top:.25rem }
    .m9-log-input button { min-height:44px }
    .m9-log-input [hidden] { display:none!important }
  `;
  document.head.append(style);
  let equation;

  function createEquationFields() {
    const step = document.getElementById("step");
    const solution = document.getElementById("solution");
    const rawFields = [step, solution];
    const labels = rawFields.map(raw => document.querySelector('label[for="' + raw.id + '"]'));
    const panel = document.createElement("fieldset");
    panel.className = "m9-log-input";
    const legend = document.createElement("legend");
    legend.textContent = "Resolución de la ecuación";
    const editor = document.createElement("div");
    panel.append(legend, editor);

    function field(id, caption) {
      const label = document.createElement("label");
      const input = document.createElement("input");
      input.id = "log-equation-" + id;
      input.type = "text";
      input.maxLength = 96;
      input.autocomplete = "off";
      input.spellcheck = false;
      input.setAttribute("aria-describedby", "prompt");
      label.htmlFor = input.id;
      label.textContent = caption;
      editor.append(label, input);
      return input;
    }

    const domain = field("domain", "Dominio original en notación de intervalos");
    const polynomial = field("polynomial", "Polinomio del lado izquierdo al igualar a cero");
    const candidates = field("candidates", "Candidatos algebraicos, separados por comas");
    const solutions = field("solutions", "Soluciones en el dominio original, separadas por comas");
    const message = document.createElement("p");
    message.id = "log-equation-status";
    message.setAttribute("role", "status");
    const toggle = document.createElement("button");
    toggle.type = "button";
    const help = document.createElement("p");
    panel.append(message, toggle, help);
    step.before(panel);
    let active = false;
    let textual = false;
    let invalidField;
    let describedBy = "prompt";
    const inputs = [domain, polynomial, candidates, solutions];
    const normalize = input => input.value.trim().replaceAll("−", "-");

    function clearError() {
      if (invalidField) {
        invalidField.removeAttribute("aria-invalid");
        invalidField.setAttribute("aria-describedby", describedBy);
        invalidField = undefined;
      }
      message.textContent = "";
    }

    function showError(input, description) {
      invalidField = input;
      input.setAttribute("aria-invalid", "true");
      input.setAttribute("aria-describedby", "prompt log-equation-status");
      message.textContent = description + " El intento sigue abierto.";
      input.focus();
      return false;
    }

    editor.addEventListener("input", event => {
      if (event.target !== invalidField) return;
      const value = normalize(invalidField);
      if (value && !value.includes("|")) clearError();
    });

    function setTextual(useText) {
      textual = useText;
      editor.hidden = useText;
      help.hidden = !useText;
      toggle.textContent = useText ? "Volver a las casillas" : "Usar entrada textual";
      toggle.setAttribute("aria-expanded", String(useText));
      rawFields.forEach((raw, index) => {
        raw.type = useText ? "text" : "hidden";
        raw.required = useText;
        labels[index].hidden = !useText;
      });
      clearError();
    }

    toggle.addEventListener("click", () => {
      setTextual(!textual);
      (textual ? step : domain).focus();
    });

    return {
      reset(enabled, prompt, describeRetry) {
        panel.hidden = !enabled;
        if (enabled) {
          describedBy = describeRetry ? "prompt feedback" : "prompt";
          for (const input of inputs) input.setAttribute("aria-describedby", describedBy);
          editor.querySelectorAll("input").forEach(input => { input.value = ""; });
          help.textContent = prompt;
          setTextual(false);
        } else if (active) {
          setTextual(true);
        }
        active = enabled;
      },
      validate() {
        if (!active || textual) return true;
        clearError();
        const values = inputs.map(normalize);
        const invalid = values.findIndex(value => !value || value.includes("|"));
        if (invalid !== -1) {
          const description = values[invalid] ? "Escribe el contenido de una sola casilla." : "Completa esta casilla.";
          return showError(inputs[invalid], description);
        }
        const setNotation = value => value.replace(/^(?:∅|vac[ií]o)$/iu, "vacio");
        const interval = setNotation(values[0])
          .replaceAll("ℝ", "R").replaceAll("∞", "inf").replaceAll("+inf", "inf");
        const expression = values[1].replaceAll("²", "^2").replace(/[·×]/g, "*");
        const procedure = [interval, expression, setNotation(values[2])].join("|");
        if (procedure.length > step.maxLength) {
          return showError(polynomial, "El procedimiento supera la longitud admitida.");
        }
        step.value = procedure;
        solution.value = setNotation(values[3]);
        return true;
      }
    };
  }

  function createField(raw) {
    const label = document.querySelector('label[for="' + raw.id + '"]');
    const panel = document.createElement("fieldset");
    panel.className = "m9-log-input";
    panel.hidden = true;
    const legend = document.createElement("legend");
    legend.textContent = raw.id === "step" ? "Paso exacto" : "Resultado exacto";
    const choiceLabel = document.createElement("label");
    const choice = document.createElement("select");
    choice.id = raw.id + "-exact-form";
    choiceLabel.htmlFor = choice.id;
    choiceLabel.textContent = "Forma de la respuesta";
    choice.add(new Option("Elige una forma", ""));
    for (const [value, title] of Object.entries(forms)) choice.add(new Option(title, value));
    const editor = document.createElement("div");
    const message = document.createElement("p");
    message.setAttribute("role", "status");
    const help = document.createElement("p");
    help.textContent = "En texto puedes escribir un entero, una fracción, ln(argumento) o los argumentos del cociente separados por una barra vertical.";
    help.hidden = true;
    const toggle = document.createElement("button");
    toggle.type = "button";
    panel.append(legend, choiceLabel, choice, editor, message, toggle, help);
    raw.before(panel);
    let active = false;
    let textual = false;

    function input(name, fractionAllowed = false, divided = false) {
      const fieldLabel = document.createElement("label");
      fieldLabel.textContent = name;
      fieldLabel.htmlFor = raw.id + "-exact-" + editor.children.length;
      if (divided) fieldLabel.className = "log-fraction";
      const field = document.createElement("input");
      field.id = fieldLabel.htmlFor;
      field.type = "text";
      field.autocomplete = "off";
      field.spellcheck = false;
      field.maxLength = 32;
      field.dataset.fractionAllowed = String(fractionAllowed);
      field.setAttribute("inputmode", fractionAllowed ? "text" : "decimal");
      editor.append(fieldLabel, field);
    }

    function render() {
      editor.replaceChildren();
      message.textContent = "";
      if (choice.value === "integer") input("Valor");
      if (choice.value === "fraction") {
        input("Numerador");
        input("Denominador", false, true);
      }
      if (choice.value === "natural") input("Argumento de ln", true);
      if (choice.value === "base") {
        input("Base del logaritmo", true);
        input("Argumento del logaritmo", true);
      }
      if (choice.value === "ratio") {
        input("Argumento de ln en el numerador", true);
        input("Argumento de ln en el denominador", true, true);
      }
    }

    function setTextual(useText) {
      textual = useText;
      for (const control of [choiceLabel, choice, editor]) control.hidden = useText;
      help.hidden = !useText;
      label.hidden = !useText;
      raw.type = useText ? "text" : "hidden";
      toggle.textContent = useText ? "Volver a las casillas" : "Usar entrada textual";
      toggle.setAttribute("aria-expanded", String(useText));
      message.textContent = "";
    }

    function serialize() {
      if (!choice.value) {
        choice.focus();
        return null;
      }
      const values = [];
      for (const field of editor.querySelectorAll("input")) {
        const value = field.value.trim().replaceAll("−", "-");
        const pattern = field.dataset.fractionAllowed === "true" ? /^[+-]?\d+(?:\/[+-]?\d+)?$/ : /^[+-]?\d+$/;
        if (!pattern.test(value)) {
          field.focus();
          return null;
        }
        values.push(value);
      }
      const [first, second] = values;
      switch (choice.value) {
        case "fraction":
          return (first.startsWith("-") !== second.startsWith("-") ? "-" : "")
            + first.replace(/^[+-]/, "") + "/" + second.replace(/^[+-]/, "");
        case "natural": return "ln(" + first + ")";
        case "base": return second + "|" + first;
        case "ratio": return first + "|" + second;
        default: return first;
      }
    }

    choice.addEventListener("change", render);
    toggle.addEventListener("click", () => {
      setTextual(!textual);
      (textual ? raw : choice).focus();
    });

    return {
      reset(enabled) {
        active = enabled;
        panel.hidden = !enabled;
        choice.value = "";
        render();
        raw.value = "";
        raw.required = !active;
        if (active) setTextual(false);
        else {
          textual = false;
          raw.type = "text";
          label.hidden = false;
        }
      },
      validate() {
        if (!active) return true;
        if (textual) {
          if (raw.value.trim()) return true;
          raw.focus();
        } else {
          const value = serialize();
          if (value !== null) {
            raw.value = value;
            message.textContent = "";
            return true;
          }
        }
        message.textContent = "Completa la forma de la respuesta. El intento sigue abierto.";
        return false;
      }
    };
  }

  function reset(item, { describeRetry = false } = {}) {
    const operation = item.operation;
    if (operation !== "log_eq") equation?.reset(false);
    for (const id of ["step", "solution"]) {
      const enabled = operation === "log_value" || (id === "step" && operation === "log_rounded");
      if (enabled && !fields.has(id)) fields.set(id, createField(document.getElementById(id)));
      fields.get(id)?.reset(enabled);
    }
    if (operation === "log_eq") {
      equation ??= createEquationFields();
      equation.reset(true, item.prompt, describeRetry);
      return "Determina el dominio original, escribe el polinomio igualado a cero y distingue los candidatos de las soluciones válidas. Escribe ∅ si un conjunto está vacío.";
    }
    if (operation === "log_value") {
      return "Escribe el exponente que satisface la potencia equivalente y luego el valor exacto del logaritmo.";
    }
    if (operation === "log_rounded") {
      const rounding = item.prompt.match(/Luego redondea a \d+ decimales\./)?.[0];
      if (rounding) return "Escribe la forma exacta del logaritmo. " + rounding;
    }
    return item.prompt;
  }

  const form = document.getElementById("step").form;
  form.addEventListener("submit", event => {
    for (const field of [...fields.values(), ...(equation ? [equation] : [])]) {
      if (!field.validate()) {
        event.preventDefault();
        event.stopImmediatePropagation();
        return;
      }
    }
  }, true);

  return {reset};
})();
