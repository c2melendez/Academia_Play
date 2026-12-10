/* UNI §9.2 — explicit factor products for F25/F26.
 * Each factor is a polynomial written as a sum of independently authored
 * terms. A multiplicity repeats that factor in the existing oracle proof.
 * No factoring, cancellation, root inference, reduction, or grading here.
 */
(()=>{
 const byId=id=>document.getElementById(id),step=byId("step"),field=byId("step-field"),label=byId("step-label"),question=byId("question"),form=byId("answer")||byId("form");
 if(!step||!field||!question||!form)return;
 const family=()=>location.pathname.match(/\/m4-(f2[2-8])$/i)?.[1]?.toUpperCase()||byId("heading")?.textContent.match(/\bF2[2-8]\b/)?.[0]||"";
 const css=document.createElement("style");
 css.textContent=".uni-factors{border:1px solid #617389;border-radius:.4rem;padding:.55rem;margin:.45rem 0;min-width:0}.uni-factors fieldset{min-width:0;margin:.4rem 0}.uni-factors input,.uni-factors select{font:inherit;color:#142438;border:1px solid #617389;border-radius:.25rem;padding:.35rem;max-width:100%;min-width:0;background:white}.uni-factors input{width:100%;margin:.15rem 0}.uni-factors button{min-height:44px;margin:.25rem 0;white-space:normal;max-width:100%}.uni-factors p{overflow-wrap:anywhere}.uni-factors [hidden]{display:none!important}.factor-term-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:.4rem;align-items:center}.factor-coef{min-width:0}.factor-coef:has(.factor-d:not([hidden])) .factor-n{border-bottom:2px solid #142438}.factor-notation{overflow-x:auto;padding:.4rem;background:#eef3f8;min-height:2rem}.factor-notation math{font-size:1.2rem}.factor-term{border-top:1px solid #c6d0dc;padding:.35rem 0}.factor-repeat{display:block}.factor-action{display:flex;gap:.3rem;flex-wrap:wrap}.factor-power{font-size:1.15rem}.factor-section{margin:.5rem 0}.factor-ex-row{margin:.35rem 0}";
 document.head.append(css);
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
 const btn=(text,cls,fn)=>{const b=make("button",cls,text);b.type="button";b.addEventListener("click",fn);return b};
 const select=(label,opts,cls)=>{const e=make("select",cls);e.setAttribute("aria-label",label);for(const [v,t] of opts){const o=make("option",null,t);o.value=v;e.append(o)}return e};
 const input=(label,cls)=>{const e=make("input",cls);e.type="text";e.maxLength=13;e.autocomplete="off";e.setAttribute("aria-label",label);return e};
 function signed(s){s=s.trim().replace(/−/g,"-");if(!/^[+-]?\d{1,12}$/.test(s))throw Error("Completa el número de la casilla.");return s}
 function rational(r){
  const n=signed(r.n);if(r.kind==="integer")return n.replace(/^\+/,"");
  if(r.kind!=="fraction")throw Error("Forma de coeficiente no disponible.");
  const d=signed(r.d);if(/^0+$/.test(d.replace(/^[+-]/,"")))throw Error("El denominador no puede ser cero.");return (n.startsWith("-")!==d.startsWith("-")?"-":"")+n.replace(/^[+-]/,"")+"/"+d.replace(/^[+-]/,"");
 }
 function factorText(terms){
  if(!terms.length||terms.length>9)throw Error("Completa los términos del factor.");
  return terms.map((t,i)=>{
   const c=rational(t),neg=c.startsWith("-"),mag=c.replace(/^-/,"");
   if(!/^[0-8]$/.test(t.power))throw Error("Selecciona el exponente.");
   const p=Number(t.power),variable=p===0?"":p===1?"x":"x^"+p;
   // A rational coefficient must be grouped before multiplication.
   // Do not reduce coefficients or combine like terms.
   const coefficient=variable&&mag==="1"?"":variable&&mag.includes("/")?"("+mag+")*":mag;
   return (neg?"-":i?"+":"")+coefficient+variable;
  }).join("");
 }
 function productProof(factors){
  if(!factors.length)throw Error("Añade al menos un factor.");
  const list=[];
  for(const f of factors){
   if(!/^[1-9]$/.test(f.repeat))throw Error("Selecciona la multiplicidad.");
   const text=factorText(f.terms);
   for(let i=0;i<Number(f.repeat);i++)list.push(text);
   if(list.length>9)throw Error("El procedimiento admite hasta nueve factores contando repeticiones.");
  }
  return list.join(";");
 }
 function exclusionProof(mode,values){
  if(mode==="none")return "ninguno";
  if(mode!=="values"||!values.length||values.length>16)throw Error("Indica los valores excluidos o su ausencia.");
  return values.map(rational).join(";");
 }
 const panel=make("div","uni-factors");panel.id="natural-factors";panel.hidden=true;
 const title=make("h3",null,"Construye la factorización"),note=make("p",null,"Escribe los términos de cada factor y su multiplicidad. Puedes añadir o quitar factores; no se calculan raíces ni se cancelan expresiones.");
 const body=make("div"),status=make("p",null,"");status.setAttribute("role","status");
 const alternate=btn("Entrada textual accesible","factor-alt",toggle);alternate.setAttribute("aria-expanded","false");
 panel.append(title,note,body,status,alternate);step.before(panel);
 let active=false,usingText=false,currentFamily="",textDraft=null,numerator=null,denominator=null,exclusions=null;
 const ns="http://www.w3.org/1998/Math/MathML";
 const m=(tag,text)=>{const e=document.createElementNS(ns,tag);if(text!==undefined)e.textContent=text;return e};
 function coefficientNode(magnitude){
  if(magnitude.includes("/")){
   const [n,d]=magnitude.split("/"),fraction=m("mfrac");
   fraction.append(m("mn",n),m("mn",d));
   return fraction;
  }
  return m("mn",magnitude);
 }
 function polynomialNode(terms){
  const row=m("mrow");
  terms.forEach((t,i)=>{
   let coefficient;
   try{coefficient=rational(t)}catch{coefficient="□"}
   const negative=coefficient.startsWith("-"),magnitude=coefficient.replace(/^-/,"");
   if(negative||i)row.append(m("mo",negative?"−":"+"));
   if(t.power==="0"||magnitude!=="1")row.append(coefficientNode(magnitude));
   if(t.power!=="0"){if(t.power==="1")row.append(m("mi","x"));else{const e=m("msup");e.append(m("mi","x"),m("mn",t.power));row.append(e)}}
  });return row;
 }
 function productNode(factors){
  const row=m("mrow");
  factors.forEach((f,i)=>{
   if(i)row.append(m("mo","·"));
   const group=m("mrow");group.append(m("mo","("),polynomialNode(f.terms),m("mo",")"));
   if(f.repeat==="1")row.append(group);else{const e=m("msup");e.append(group,m("mn",f.repeat));row.append(e)}
  });return row;
 }
 function rationalControl(caption,change){
  const wrap=make("div","factor-coef"),kind=select(caption+" · forma",[["integer","Entero"],["fraction","Fracción"]],"factor-kind"),n=input(caption+" · valor o numerador","factor-n"),d=input(caption+" · denominador","factor-d");
  d.hidden=true;wrap.append(kind,n,d);
  kind.addEventListener("change",()=>{d.hidden=kind.value!=="fraction";change()});n.addEventListener("input",change);d.addEventListener("input",change);
  return {wrap,read:()=>({kind:kind.value,n:n.value,d:d.value})};
 }
 function productEditor(caption,ident){
  const host=make("section","factor-section");host.id=ident;
  const heading=make("h4",null,caption);heading.id=ident+"-heading";host.setAttribute("aria-labelledby",heading.id);
  const list=make("div","factor-list"),preview=make("div","factor-notation");preview.setAttribute("aria-hidden","true");
  let factors=[];
  const add=btn("Añadir factor","factor-add",addFactor);
  host.append(heading,list,add,preview);
  function read(){return factors.map(f=>({repeat:f.repeat.value,terms:f.terms.map(t=>({...t.coef.read(),power:t.power.value}))}))}
  function redraw(){const math=m("math");math.append(productNode(read()));preview.replaceChildren(math);sync()}
  function layout(){list.replaceChildren();factors.forEach((f,i)=>{f.legend.textContent="Factor "+(i+1);list.append(f.box)});add.hidden=factors.length>=9;redraw()}
  function addFactor(){
   if(factors.length>=9)return;
   const box=make("fieldset","factor-row"),legend=make("legend",null,"Factor"),termsHost=make("div","factor-terms"),repeat=select("Multiplicidad del factor",Array.from({length:9},(_,i)=>[String(i+1),String(i+1)]),"factor-repeat");
   const f={box,legend,repeat,terms:[]};
   const addTerm=btn("Añadir término","term-add",()=>newTerm());
   function termLayout(){termsHost.replaceChildren();f.terms.forEach((t,i)=>{t.caption.textContent="Término "+(i+1);termsHost.append(t.host)});addTerm.hidden=f.terms.length>=9;redraw()}
   function newTerm(){
    if(f.terms.length>=9)return;
    const host=make("div","factor-term"),caption=make("p",null,"Término"),grid=make("div","factor-term-grid"),coef=rationalControl("Coeficiente",redraw),power=select("Exponente de x",Array.from({length:9},(_,i)=>[String(i),i===0?"Constante":i===1?"x":"x"+["⁰","¹","²","³","⁴","⁵","⁶","⁷","⁸"][i]]),"term-power");
    const t={host,caption,coef,power};power.addEventListener("change",redraw);grid.append(coef.wrap,power);host.append(caption,grid,btn("Quitar término","term-remove",()=>{f.terms=f.terms.filter(x=>x!==t);termLayout();addTerm.focus()}));f.terms.push(t);termLayout();
   }
   repeat.addEventListener("change",redraw);
   box.append(legend,termsHost,addTerm,make("p",null,"Multiplicidad (exponente del factor)"),repeat,btn("Quitar factor","factor-remove",()=>{factors=factors.filter(x=>x!==f);layout();add.focus()}));
   factors.push(f);newTerm();layout();
  }
  addFactor();return {host,read};
 }
 function exclusionEditor(){
  const host=make("section","factor-section");host.id="factor-exclusions";
  const heading=make("h4",null,"Valores excluidos del dominio original");heading.id="factor-exclusions-heading";host.setAttribute("aria-labelledby",heading.id);
  const mode=select("Exclusiones originales",[["","Elige una opción"],["values","Indicar valores"],["none","No hay exclusiones"]],"factor-ex-mode"),list=make("div");let rows=[];
  const add=btn("Añadir valor excluido","factor-ex-add",newRow);
  function layout(){list.replaceChildren();rows.forEach(r=>list.append(r.host));add.hidden=mode.value!=="values"||rows.length>=16;sync()}
  function newRow(){if(rows.length>=16)return;const host=make("fieldset","factor-ex-row"),coef=rationalControl("Valor excluido",sync),r={host,coef};host.append(make("legend",null,"Valor excluido"),coef.wrap,btn("Quitar valor","factor-ex-remove",()=>{rows=rows.filter(x=>x!==r);layout();add.focus()}));rows.push(r);layout()}
  mode.addEventListener("change",()=>{rows=[];if(mode.value==="values")newRow();else layout()});host.append(heading,mode,list,add);add.hidden=true;
  return {host,read:()=>({mode:mode.value,values:rows.map(r=>r.coef.read())})};
 }
 function value(){
  const n=productProof(numerator.read());
  if(currentFamily==="F25")return n;
  const e=exclusions.read();return exclusionProof(e.mode,e.values)+"|"+n+"|"+productProof(denominator.read());
 }
 function sync(){
  if(!active||usingText||!numerator||currentFamily==="F26"&&(!denominator||!exclusions))return;
  try{const v=value();if(v.length>step.maxLength)throw Error("El procedimiento supera la longitud admitida.");step.value=v;status.textContent=""}
  catch(e){step.value="";status.textContent=e.message==="El denominador no puede ser cero."?e.message:""}
 }
 function build(){
  usingText=false;textDraft=null;step.type="hidden";if(label)label.hidden=true;
  body.replaceChildren();body.hidden=note.hidden=false;status.textContent="";step.value="";
  numerator=denominator=exclusions=null;
  if(currentFamily==="F26"){exclusions=exclusionEditor();body.append(exclusions.host)}
  numerator=productEditor(currentFamily==="F26"?"Factores del numerador":"Factores de la expresión","factor-numerator");body.append(numerator.host);
  if(currentFamily==="F26"){denominator=productEditor("Factores del denominador","factor-denominator");body.append(denominator.host)}
  alternate.textContent="Entrada textual accesible";alternate.setAttribute("aria-expanded","false");sync();
 }
 function focusEditor(invalidDenominator=false){
  if(invalidDenominator){
   const bad=Array.from(body.querySelectorAll(".factor-coef")).find(w=>
    w.querySelector(".factor-kind")?.value==="fraction" &&
    /^[+-]?0+$/.test(w.querySelector(".factor-d")?.value.trim()||""));
   if(bad){bad.querySelector(".factor-d").focus();return}
  }
  const first=currentFamily==="F26"?".factor-ex-mode":".factor-n";
  body.querySelector(first)?.focus();
 }
 function toggle(){
  if(!usingText){
   sync();
   step.value=textDraft??step.value;
  }else{
   textDraft=step.value;
  }
  usingText=!usingText;
  step.type=usingText?"text":"hidden";
  if(label)label.hidden=!usingText;
  body.hidden=note.hidden=usingText;
  alternate.textContent=usingText?"Volver a las casillas":"Entrada textual accesible";
  alternate.setAttribute("aria-expanded",String(usingText));
  status.textContent="";
  if(usingText)step.focus();
  else{sync();focusEditor()}
 }
 function update(force=false){
  const f=family(),v=["F25","F26"].includes(f)&&!step.disabled&&!field.closest("[hidden]");
  if(v===active&&(!v||!force&&f===currentFamily))return;
  const was=active;active=v;currentFamily=f;panel.hidden=!v;
  if(v)build();
  else if(was&&!["F24","F27"].includes(f)){step.type="text";if(label)label.hidden=false}
 }
 form.addEventListener("submit",e=>{
  if(!active||usingText)return;
  try{const v=value();if(v.length>step.maxLength)throw Error("El procedimiento supera la longitud admitida.");step.value=v;status.textContent=""}
  catch(err){status.textContent=err.message+" No se ha registrado ni consumido el intento.";e.preventDefault();e.stopImmediatePropagation();focusEditor(err.message==="El denominador no puede ser cero.")}
 },true);
 new MutationObserver(()=>update()).observe(question,{subtree:true,attributes:true,attributeFilter:["hidden","disabled"]});
 const choices=byId("choices");if(choices)new MutationObserver(()=>update(true)).observe(choices,{childList:true});
 update();
})();
