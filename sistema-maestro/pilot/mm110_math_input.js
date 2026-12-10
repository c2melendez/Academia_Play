/* UNI §9.2 first cut: presentation and literal insertion only.
 * Reference patterns: Precision Lab Plus NaturalMathField/NaturalMathKeyboard
 * at 32bf9554f27e2ec2b31275289351a4f8735ac990; Lite KeyboardDock/MathKeyboard
 * at 17aac53d01fd9e30888f825192488defa3fc1544.
 * No solver, LaTeX converter, external resources, grading or input normalization.
 * Native MM110 contracts: rational endpoints a/b, inf, union, R, vacio;
 * contextual integer min:max and ;, affine comparison <=/>=.
 */
(()=>{
 const byId=id=>document.getElementById(id),question=byId("question");
 if(!question)return;
 const style=document.createElement("style");
 style.textContent=".uni-math{margin:.35rem 0 .7rem;padding:.45rem;border:1px solid #bfcbd9;border-radius:.35rem;min-width:0}.uni-math summary{cursor:pointer;color:#174c7c}.uni-math-keys{display:grid;grid-template-columns:repeat(auto-fit,minmax(48px,1fr));gap:.3rem;margin:.45rem 0}.uni-math-keys button{min-height:44px;min-width:0;padding:.3rem;font:inherit;overflow-wrap:anywhere}.uni-math-preview{overflow-x:auto;min-height:2rem;padding:.3rem;background:#eef3f8}.uni-math-preview math{font-size:1.2rem}.uni-math summary:focus-visible{outline:3px solid #8e4200;outline-offset:3px}";
 document.head.append(style);
 const polynomialKeys=[["x","x","Variable x"],["+","+","Más"],["−","-","Menos"],["×","*","Multiplicación"],["a/b","/","Barra de fracción"],["xⁿ","^","Potencia"],["(","(","Paréntesis izquierdo"],[")",")","Paréntesis derecho"]];
 const radicalKeys=[...polynomialKeys,["√","sqrt(","Raíz cuadrada",")"]];
 const keys={
  exclusions:[["−","-","Signo menos"],["a/b","/","Barra de fracción"],[";",";","Separar exclusiones"]],
  polynomial:polynomialKeys,
  radical:radicalKeys,
  realRadical:[...radicalKeys,["∛","cbrt(","Raíz cúbica real",")"],["|x|","abs(","Valor absoluto",")"],["≤","<=","Menor o igual"],["≥",">=","Mayor o igual"],["No real","no real","No existe valor real"]],
  interval:[["(","(","Extremo abierto izquierdo"],[")",")","Extremo abierto derecho"],["[","[","Extremo cerrado izquierdo"],["]","]","Extremo cerrado derecho"],[",",",","Separador de extremos"],["a/b","/","Barra de fracción"],["−","-","Signo menos"],["∞","inf","Infinito"],["∪","union","Unión"],["ℝ","R","Reales"],["∅","vacio","Conjunto vacío"]],
  integer:[["−","-","Signo menos"],[":",":","Separador de límites enteros"],[";",";","Separador de rangos"],["∅","vacio","Conjunto vacío"]],
  relation:[["x","x","Variable x"],["+","+","Más"],["−","-","Menos"],["×","*","Multiplicación"],["a/b","/","Barra de fracción"],["(","(","Paréntesis izquierdo"],[")",")","Paréntesis derecho"],["<","<","Menor que"],["≤","<=","Menor o igual"],[">",">","Mayor que"],["≥",">=","Mayor o igual"]],
 };
 const ns="http://www.w3.org/1998/Math/MathML";
 function node(tag,value){const n=document.createElementNS(ns,tag);if(value!==undefined)n.textContent=value;return n}
 // Conservative presentation of explicitly delimited syntax, no evaluation.
 // Ambiguous or unsupported syntax remains visible verbatim.
 function matchingClose(text,start){
  let depth=0;
  for(let i=start;i<text.length;i++){
   if(text[i]==="(")depth++;
   if(text[i]===")"&&--depth===0)return i;
  }
  return -1;
 }
 function mathExpression(text,depth=0){
  const raw=()=>node("mtext",text);
  if(depth>8||!text||text.length>256)return raw();
  if(/^[+-]?\d+$/.test(text))return node("mn",text);
  if(text==="x")return node("mi",text);
  const f=text.match(/^(sqrt|cbrt|abs)\(/);
  if(f&&matchingClose(text,f[1].length)===text.length-1){
   const inner=text.slice(f[1].length+1,-1);
   if(!inner)return raw();
   const body=mathExpression(inner,depth+1);
   if(f[1]==="sqrt"){const n=node("msqrt");n.append(body);return n}
   if(f[1]==="cbrt"){const n=node("mroot");n.append(body,node("mn","3"));return n}
   const n=node("mrow");n.append(node("mo","|"),body,node("mo","|"));return n
  }
  if(text[0]==="("&&matchingClose(text,0)===text.length-1){
   const n=node("mrow");n.append(node("mo","("),mathExpression(text.slice(1,-1),depth+1),node("mo",")"));return n
  }
  const atom=s=>/^[+-]?\d+$|^x$/.test(s)||(s[0]==="("&&matchingClose(s,0)===s.length-1);
  let level=0,ops=[];
  for(let i=0;i<text.length;i++){
   if(text[i]==="(")level++;
   else if(text[i]===")")level--;
   else if(level===0&&"/^".includes(text[i]))ops.push(i);
   if(level<0)return raw();
  }
  if(level===0&&ops.length===1){
   const i=ops[0],left=text.slice(0,i),right=text.slice(i+1);
   if(atom(left)&&atom(right)&&!(text[i]==="^"&&/^[+-]/.test(left))){
    const n=node(text[i]==="/"?"mfrac":"msup");n.append(mathExpression(left,depth+1),mathExpression(right,depth+1));return n
   }
  }
  return raw();
 }
 // Render only literal rational tokens in an interval; no semantic rewrite.
 function preview(host,value,kind){
  const math=node("math"),row=node("mrow");math.append(row);
  if(kind==="interval"){
   const tokens=value.split(/((?:^|(?<=[[(,;\s]))[+-]?\d+\/\d+(?=$|[\]),;\s])|(?:^|(?<=[[(,;\s]))(?:-?inf)(?=$|[\]),;\s])|(?:^|(?<=\s|[)\]]))union(?=$|\s|[[(]))/g);
   for(const token of tokens){
    const m=token.match(/^([+-]?\d+)\/(\d+)$/);
    if(m){const frac=node("mfrac");frac.append(node("mn",m[1]),node("mn",m[2]));row.append(frac)}
    else if(token==="inf"||token==="-inf")row.append(node("mo",token==="inf"?"∞":"−∞"));
    else if(token==="union")row.append(node("mo","∪"));
    else if(token)row.append(node("mtext",token));
   }
  }else if(["polynomial","radical","realRadical"].includes(kind))row.append(mathExpression(value));
  else row.append(node("mtext",value));
  host.replaceChildren(math);
 }
 const title=byId("question-title")||byId("heading");
 const m2Family=()=>title?.textContent.match(/\bF(?:0[89]|1[0-3])\b/)?.[0];
 const m2Profile=()=>m2Family()==="F12"?"realRadical":m2Family()==="F13"?"radical":"polynomial";
 const fields=[["solution",()=>!byId("context-kind")?.disabled&&byId("context-kind").value==="integer"?"integer":"interval"],["context-domain",()=>"interval"],["constraint1",()=>"relation"],["constraint2",()=>"relation"],
 ["excluded",()=>"exclusions"],["exclusions",()=>"exclusions"],["numerator",m2Profile],["denominator",m2Profile],["lcd",()=>"polynomial"]];
 const views=[];
 function available(input){return input.type!=="hidden"&&!input.disabled&&!input.readOnly&&!input.closest("[hidden]")}
 for(const [id,profile] of fields){
  const input=byId(id);if(!input)continue;
  const panel=document.createElement("details"),summary=document.createElement("summary"),keybox=document.createElement("div"),visual=document.createElement("div"),note=document.createElement("p");
  panel.className="uni-math";panel.id="math-"+id;summary.textContent="Teclado matemático · "+({solution:"respuesta","context-domain":"dominio",constraint1:"restricción 1",constraint2:"restricción 2",excluded:"exclusiones",exclusions:"exclusiones",numerator:"numerador o respuesta",denominator:"denominador",lcd:"denominador común"})[id];
  keybox.className="uni-math-keys";visual.className="uni-math-preview";visual.setAttribute("aria-hidden","true");
  note.textContent="Vista de escritura, sin corrección. También puedes escribir con el teclado físico.";
  panel.append(summary,keybox,note,visual);input.after(panel);
  let lastKind=null;
  function sync(){
   const visible=available(input);
   if(panel.hidden===visible)panel.hidden=!visible;
   if(!visible){if(panel.open)panel.open=false;visual.replaceChildren();return}
   const kind=profile();
   if(kind!==lastKind){
    lastKind=kind;keybox.replaceChildren();
    for(const [glyph,literal,label,suffix=""] of keys[kind]){
     const b=document.createElement("button");b.type="button";b.textContent=glyph;b.setAttribute("aria-label",label);b.dataset.literal=literal;
     b.addEventListener("click",()=>{
      if(!available(input)||b.disabled)return;
      const start=input.selectionStart??input.value.length,end=input.selectionEnd??start;
      const selection=input.value.slice(start,end),insert=suffix?literal+selection+suffix:literal;
      if(input.maxLength>=0&&input.value.length-(end-start)+insert.length>input.maxLength)return;
      input.setRangeText(insert,start,end,"end");input.focus();if(suffix&&!selection)input.setSelectionRange(start+literal.length,start+literal.length);input.dispatchEvent(new Event("input",{bubbles:true}));
     });keybox.append(b);
    }
   }
   if(panel.open)preview(visual,input.value,kind);
  }
  input.addEventListener("input",sync);panel.addEventListener("toggle",sync);views.push(sync);
 }
 const refresh=()=>views.forEach(fn=>fn());
 byId("context-kind")?.addEventListener("change",refresh);
 // Reset stale display when the native form changes question/visibility.
 const observer=new MutationObserver(refresh);observer.observe(question,{subtree:true,attributes:true,attributeFilter:["hidden","disabled","type"]});
 if(title)observer.observe(title,{childList:true,subtree:true,characterData:true});
 refresh();
})();
