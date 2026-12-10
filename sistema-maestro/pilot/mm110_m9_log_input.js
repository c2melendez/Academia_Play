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

  function reset(item) {
    const operation = item.operation;
    for (const id of ["step", "solution"]) {
      const enabled = operation === "log_value" || (id === "step" && operation === "log_rounded");
      if (enabled && !fields.has(id)) fields.set(id, createField(document.getElementById(id)));
      fields.get(id)?.reset(enabled);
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
    for (const field of fields.values()) {
      if (!field.validate()) {
        event.preventDefault();
        event.stopImmediatePropagation();
        return;
      }
    }
  }, true);

  return {reset};
})();
