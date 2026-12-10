/* UNI §9.2 — structured interval and integer-set entry for M4.
 * Each bound and delimiter is authored separately. The adapter assembles
 * the existing wire grammar, without solving, ordering, merging, or grading.
 */
(()=>{
 const byId=id=>document.getElementById(id),question=byId("question"),form=byId("answer")||byId("form");
 if(!question||!form)return;
 const style=document.createElement("style");
 style.textContent=".uni-set{margin:.4rem 0 .8rem;border:1px solid #617389;border-radius:.4rem;padding:.55rem;min-width:0}.uni-set select,.uni-set input{font:inherit;color:#142438;border:1px solid #617389;border-radius:.25rem;padding:.35rem;max-width:100%;min-width:0}.uni-set select{background:white}.uni-set fieldset{margin:.4rem 0;min-width:0}.set-endpoints{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:.45rem}.set-bound{min-width:0}.set-bound input{width:100%;margin:.25rem 0}.set-frac{display:grid;gap:.2rem}.set-frac input:first-child{border-bottom:2px solid #142438}.set-join{text-align:center;font-size:1.3rem;margin:.2rem}.uni-set button{min-height:44px;margin:.25rem 0;max-width:100%;white-space:normal}.uni-set p{overflow-wrap:anywhere}.uni-set [hidden]{display:none!important}.set-row-preview{font-size:1.1rem;overflow-wrap:anywhere}.set-mode{width:100%}";
 document.head.append(style);
 const make=(tag,cls,value)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(value!==undefined)e.textContent=value;return e};
 function select(label,opts,cls){
  const e=make("select",cls);e.setAttribute("aria-label",label);
  for(const [v,t] of opts){const o=make("option",null,t);o.value=v;e.append(o)}return e
 }
 function input(label,cls){
  const e=make("input",cls);e.type="text";e.inputMode="text";e.autocomplete="off";e.maxLength=13;e.setAttribute("aria-label",label);return e
 }
 function button(label,cls,fn){const e=make("button",cls,label);e.type="button";e.addEventListener("click",fn);return e}
 const normal=s=>s.trim().replace(/−/g,"-");
 function signed(s){s=normal(s);if(!/^[+-]?\d{1,12}$/.test(s))throw Error("Completa el número de la casilla.");return s}
 function fraction(n,d){
  const a=signed(n),b=signed(d);
  return ((a.startsWith("-")!==b.startsWith("-"))?"-":"")+a.replace(/^[+-]/,"")+"/"+b.replace(/^[+-]/,"");
 }
 function serializeSet(mode,rows,domain=false){
  if(mode==="empty")return "vacio";
  if(mode==="all")return "R";
  if(mode!=="interval"&&mode!=="integer")throw Error("Selecciona el tipo de conjunto.");
  if(!rows.length||rows.length>16||domain&&rows.length!==1)throw Error("Completa el conjunto.");
  const endpoint=b=>{
   if(b.kind==="integer")return signed(b.n);
   if(b.kind==="fraction")return fraction(b.n,b.d);
   if(b.kind==="minusInfinity")return "-inf";
   if(b.kind==="plusInfinity")return "inf";
   throw Error("Selecciona el tipo de extremo.");
  };
  return rows.map(r=>mode==="integer"?signed(r.lo.n)+":"+signed(r.hi.n):r.left+endpoint(r.lo)+","+endpoint(r.hi)+r.right).join(mode==="integer"?";":" union ");
 }
 // F24/F27 use the identical set composer for each independent branch.
 const step=byId("step"),stepLabel=byId("step-label"),stepField=byId("step-field");
 const family=()=>location.pathname.match(/\/m4-(f2[2-8])$/i)?.[1]?.toUpperCase()||byId("heading")?.textContent.match(/\bF2[2-8]\b/)?.[0]||"";
 let branchHost,branchMode,branchBody,branchStatus,branchInputs=[],procedureActive=false,procedureFamily="";
 if(step&&stepField){
  branchHost=make("div","uni-set");branchHost.id="natural-branches";branchHost.hidden=true;
  branchHost.append(make("h3",null,"Conjuntos de las ramas"));
  branchMode=select("Caso del umbral",[["","Selecciona el caso"],["branches","Resolver las dos ramas"],["negative","Umbral negativo"]],"branch-mode");branchMode.id="branch-mode";
  branchBody=make("div","branch-body");branchStatus=make("p",null,"");branchStatus.setAttribute("role","status");
  for(const [id,caption] of [["branch-one","Conjunto de la primera rama"],["branch-two","Conjunto de la segunda rama"]]){
   const group=make("div","branch-group"),lab=make("label",null,caption),raw=make("input");raw.id=id;raw.type="text";raw.maxLength=256;lab.htmlFor=id;group.append(lab,raw);branchBody.append(group);branchInputs.push(raw);
  }
  branchHost.append(branchMode,branchBody,branchStatus);step.before(branchHost);
  branchMode.addEventListener("change",()=>{branchBody.hidden=branchMode.value!=="branches";branchStatus.textContent="";step.value="";refresh()});
 }
 function updateProcedure(force=false){
  if(!step)return;
  const f=family(),active=["F24","F27"].includes(f)&&!step.disabled&&!stepField.closest("[hidden]");
  if(active!==procedureActive||active&&f!==procedureFamily||force&&active){
   procedureActive=active;procedureFamily=f;branchHost.hidden=!active;
   step.type=active?"hidden":"text";if(stepLabel)stepLabel.hidden=active;
   if(active){
    branchMode.hidden=f==="F24";branchMode.value=f==="F24"?"branches":"";
    branchBody.hidden=branchMode.value!=="branches";branchStatus.textContent="";step.value="";
   }
  }
 }
 function validateProcedure(){
  if(!procedureActive)return true;
  try{
   const value=branchMode.value==="negative"?"negativo":branchMode.value==="branches"&&branchInputs.every(r=>r.value.trim())?branchInputs.map(r=>r.value.trim()).join(";"):"";
   if(!value||value.length>step.maxLength)throw Error("Completa las ramas o selecciona el caso del umbral.");
   step.value=value;branchStatus.textContent="";return true;
  }catch(e){branchStatus.textContent=e.message+" No se ha registrado ni consumido el intento.";if(!branchMode.hidden)branchMode.focus();return false}
 }

 // F25/F26: separate factor entries preserve order, multiplicity and original domain.
 const factorHost=make("div","uni-set");factorHost.id="natural-factors";factorHost.hidden=true;
 let factorGroups=[],factorActive=false,factorText=false;
 const factorStatus=make("p",null,"");factorStatus.setAttribute("role","status");
 const factorAlt=button("Entrada textual accesible","factor-alt",()=>{
  factorText=!factorText;step.type=factorText?"text":"hidden";stepLabel.hidden=!factorText;
  factorAlt.setAttribute("aria-expanded",String(factorText));
  factorGroups.forEach(g=>g.host.hidden=factorText);
  factorAlt.textContent=factorText?"Volver a las casillas":"Entrada textual accesible";
  if(factorText)step.focus();else (factorGroups[0]?.rows[0]||factorGroups[0]?.host.querySelector("button"))?.focus();
 });
 if(step)step.before(factorHost);
 function factorGroup(caption,optional=false){
  const host=make("fieldset"),list=make("div"),rows=[];
  host.append(make("legend",null,caption),list);
  function add(){
   if(rows.length>=16)return;
   const row=make("div"),field=make("input");field.type="text";field.maxLength=80;field.autocomplete="off";
   field.setAttribute("aria-label",caption+" · valor "+(rows.length+1));
   rows.push(field);row.append(field,button("Quitar","factor-remove",()=>{rows.splice(rows.indexOf(field),1);row.remove();addButton.focus()}));list.append(row);
  }
  const addButton=button("Añadir","factor-add",()=>{add();rows[rows.length-1]?.focus()});
  host.append(addButton);if(!optional)add();
  factorHost.append(host);return {host,rows,optional};
 }
 function refreshFactors(force=false){
  if(!step)return;
  const f=family(),active=["F25","F26"].includes(f)&&!step.disabled&&!stepField.closest("[hidden]");
  if(active!==factorActive||active&&force){
   factorActive=active;factorHost.hidden=!active;factorText=false;
   if(active){
    step.type="hidden";stepLabel.hidden=true;step.value="";factorHost.replaceChildren();
    factorGroups=f==="F25"?[factorGroup("Factores completos")]:[factorGroup("Exclusiones originales",true),factorGroup("Factores del numerador"),factorGroup("Factores del denominador")];
    factorHost.append(factorStatus,factorAlt);factorStatus.textContent="";factorAlt.textContent="Entrada textual accesible";factorAlt.setAttribute("aria-expanded","false");
   }else if(!procedureActive){step.type="text";stepLabel.hidden=false}
  }
 }
 function validateFactors(){
  if(!factorActive||factorText)return true;
  try{
   const groups=factorGroups.map(g=>{
    const values=g.rows.map(r=>r.value.trim().replace(/−/g,"-").replace(/×|·/g,"*").replace(/²/g,"^2").replace(/³/g,"^3"));
    if((!g.optional&&!values.length)||values.some(v=>!v||/[;|]/.test(v)))throw Error("Completa cada casilla por separado.");
    return values.join(";");
   });
   const value=groups.join("|");if(value.length>step.maxLength)throw Error("La respuesta supera la longitud admitida.");
   step.value=value;factorStatus.textContent="";return true;
  }catch(e){factorStatus.textContent=e.message+" No se ha registrado ni consumido el intento.";return false}
 }

 // Explicit relation keys preserve the learner's chosen direction.
 for(const id of ["step","constraint1","constraint2"]){
  const raw=byId(id);if(!raw)continue;
  const host=make("div","uni-set relation-keys");host.hidden=true;
  host.setAttribute("role","group");host.setAttribute("aria-label","Símbolos de relación para "+({step:"el paso reversible",constraint1:"la primera restricción",constraint2:"la segunda restricción"}[id]));
  for(const [symbol,wire] of [["<","<"],["≤","<="],[">",">"],["≥",">="],["−","-"]]){
   const key=button(symbol,"relation-key",()=>{
    const a=raw.selectionStart??raw.value.length,b=raw.selectionEnd??a;
    if(raw.value.length-(b-a)+wire.length>raw.maxLength)return;
    raw.setRangeText(wire,a,b,"end");raw.dispatchEvent(new Event("input",{bubbles:true}));raw.focus();
   });host.append(key);
  }
  raw.after(host);
  const update=()=>{const hide=raw.disabled||raw.type==="hidden"||!!raw.parentElement.closest("[hidden]")||(id==="step"&&family()!=="F23");if(host.hidden!==hide)host.hidden=hide};
  new MutationObserver(update).observe(question,{subtree:true,attributes:true,attributeFilter:["hidden","disabled","type"]});
  update();
 }

 // F28: optional structured relation composer, retaining the existing text entry.
 for(const id of ["constraint1","constraint2"]){
  const raw=byId(id);if(!raw)continue;
  const panel=make("fieldset","uni-set");panel.id="relation-builder-"+id;
  panel.append(make("legend",null,id==="constraint1"?"Construir primera restricción":"Construir segunda restricción"));
  const left=make("input"),right=make("input");
  for(const [field,label] of [[left,"Expresión izquierda"],[right,"Expresión derecha"]]){
   field.type="text";field.maxLength=80;field.setAttribute("aria-label",label);
  }
  const rel=select("Relación",[["","Selecciona"],["<","<"],["<=","≤"],[">",">"],[">=","≥"]],"relation-operator");
  const status=make("p",null,"");status.setAttribute("role","status");
  panel.append(left,rel,right,button("Insertar restricción","relation-apply",()=>{
   if(!left.value.trim()||!right.value.trim()||!rel.value){status.textContent="Completa las dos expresiones y la relación.";return}
   const value=normal(left.value)+rel.value+normal(right.value);
   if(value.length>raw.maxLength){status.textContent="La restricción supera la longitud admitida.";return}
   raw.value=value;raw.dispatchEvent(new Event("input",{bubbles:true}));status.textContent="Restricción insertada.";raw.focus();
  }),status);
  (raw.nextElementSibling?.classList.contains('relation-keys')?raw.nextElementSibling:raw).after(panel);
  const reset=()=>{left.value=right.value=rel.value="";status.textContent=""};
  const choices=byId("choices");if(choices)new MutationObserver(reset).observe(choices,{childList:true});
 }
 const controllers=[];
 for(const id of ["solution","context-domain","branch-one","branch-two"]){
  const raw=byId(id);if(!raw)continue;
  const domain=id==="context-domain",branch=id.startsWith("branch-"),label=document.querySelector('label[for="'+id+'"]');
  const caption=branch?(id==="branch-one"?"Conjunto de la primera rama":"Conjunto de la segunda rama"):"Conjunto solución exacto";
  const panel=make("div","uni-set");panel.id="natural-set-"+id;
  const mode=select(domain?"Tipo de dominio":branch?caption:"Tipo de conjunto solución",[],"set-mode");mode.id="set-mode-"+id;
  const list=make("div","set-list"),status=make("p","set-message","");status.setAttribute("role","status");
  const note=make("p",null,"Elige el conjunto y completa sus extremos. Tú decides qué valores se incluyen; no se calcula la solución.");
  const alt=button("Entrada textual accesible","set-alt",toggle);
  const add=button("Añadir intervalo","set-add",()=>addRow());
  panel.append(mode,note,list,add,status,alt);raw.before(panel);
  let rows=[],integer=false,usingText=false,lastVisible=false,lastValue="",originalLabel=label?.textContent||"";
  const visible=()=>!raw.disabled&&!raw.hidden&&!raw.parentElement.closest("[hidden]");
  const integerNow=()=>id==="solution"&&!byId("context-kind")?.disabled&&byId("context-kind")?.value==="integer";
  function snapshot(){return rows.map(r=>({left:r.left?.value,right:r.right?.value,lo:r.lo.read(),hi:r.hi.read()}))}
  function sync(){
   for(const r of rows)drawNotation(r);
   try{const v=serializeSet(mode.value,snapshot(),domain);if(v.length>raw.maxLength)throw Error("La respuesta supera la longitud admitida.");raw.value=lastValue=v;status.textContent="";return true}
   catch(e){raw.value=lastValue="";return false}
  }
  function drawNotation(r){
   const ns="http://www.w3.org/1998/Math/MathML";
   const m=(tag,t)=>{const e=document.createElementNS(ns,tag);if(t!==undefined)e.textContent=t;return e};
   const math=m("math"),line=m("mrow");math.append(line);
   function endpoint(b){
    const q=b.read();
    if(q.kind==="fraction"){const e=m("mfrac");e.append(m("mn",q.n||"□"),m("mn",q.d||"□"));return e}
    if(q.kind==="minusInfinity"||q.kind==="plusInfinity")return m("mo",q.kind==="minusInfinity"?"−∞":"+∞");
    return m("mn",q.n||"□");
   }
   if(integer){line.append(endpoint(r.lo),m("mo","≤"),m("mi","x"),m("mo","≤"),endpoint(r.hi),m("mo",","),m("mi","x"),m("mo","∈"),m("mi","ℤ"))}
   else line.append(m("mo",r.left.value),endpoint(r.lo),m("mo",","),endpoint(r.hi),m("mo",r.right.value));
   r.preview.replaceChildren(math);
  }
  function bound(side){
   const host=make("div","set-bound"),kind=select(side+" · tipo de extremo",[["integer","Número entero"],["fraction","Fracción"],["minusInfinity","−∞"],["plusInfinity","+∞"]],"set-kind");
   const n=input(side+(integer?" · entero":" · valor o numerador"),"set-num"),d=input(side+" · denominador","set-den");
   const frac=make("div","set-frac");frac.append(n,d);host.append(make("span",null,side),kind,frac);
   kind.hidden=integer;d.hidden=true;
   function change(){const k=integer?"integer":kind.value;frac.hidden=k==="minusInfinity"||k==="plusInfinity";d.hidden=k!=="fraction";sync()}
   kind.addEventListener("change",change);n.addEventListener("input",sync);d.addEventListener("input",sync);
   return {host,read:()=>({kind:integer?"integer":kind.value,n:n.value,d:d.value})};
  }
  function addRow(){
   if(rows.length>=16||domain&&rows.length)return;
   const field=make("fieldset","set-row"),legend=make("legend",null,integer?"Rango de enteros":"Intervalo");
   const left=select("Extremo izquierdo",[["(","(  No incluido"],["[","[  Incluido"]],"set-left");
   const right=select("Extremo derecho",[[")",")  No incluido"],["]","]  Incluido"]],"set-right");
   const lo=bound("Inferior"),hi=bound("Superior"),grid=make("div","set-endpoints");grid.append(lo.host,hi.host);
   if(!integer){lo.host.prepend(left);hi.host.prepend(right);left.addEventListener("change",sync);right.addEventListener("change",sync)}
   else field.append(make("p",null,"x ∈ ℤ · desde el entero inferior hasta el superior, ambos incluidos."));
   field.prepend(legend);field.append(grid);
   const preview=make("p","set-row-preview");preview.setAttribute("aria-hidden","true");field.append(preview);
   const row={field,left,right,lo,hi,preview};
   if(!domain)field.append(button("Quitar "+(integer?"rango":"intervalo"),"set-remove",()=>{rows=rows.filter(r=>r!==row);layout();sync();add.focus()}));
   rows.push(row);layout();sync();
  }
  function layout(){
   list.replaceChildren();rows.forEach((r,i)=>{if(i)list.append(make("p","set-join","∪"));list.append(r.field)});
   add.hidden=mode.value!==(integer?"integer":"interval")||domain||rows.length>=16;
  }
  function choose(){rows=[];if(mode.value==="interval"||mode.value==="integer")addRow();else layout();sync()}
  mode.addEventListener("change",choose);
  function configure(reset=true){
   integer=integerNow();mode.replaceChildren();
   const opts=[["","Elige una representación"],[integer?"integer":"interval",integer?"Rangos de enteros":"Intervalos"]];
   if(!domain){opts.push(["empty","∅  Conjunto vacío"]);if(!integer)opts.push(["all","ℝ  Todos los reales"])}
   for(const [v,t] of opts){const o=make("option",null,t);o.value=v;mode.append(o)}
   add.textContent=integer?"Añadir rango":"Añadir intervalo";rows=[];layout();raw.value=lastValue="";status.textContent="";
   if(domain){mode.value="interval";addRow()}
  }
  function showNatural(){
   usingText=false;raw.type="hidden";mode.hidden=note.hidden=list.hidden=false;alt.textContent="Entrada textual accesible";alt.setAttribute("aria-expanded","false");
   if(label){label.htmlFor=mode.id;label.textContent=domain?"Dominio contextual":integer?"Conjunto factible de enteros":caption}
   configure();
  }
  function toggle(){
   if(!usingText){
    sync();usingText=true;raw.type="text";if(label){label.htmlFor=id;label.textContent=originalLabel}
    mode.hidden=note.hidden=list.hidden=add.hidden=true;alt.textContent="Volver al editor natural (nuevo conjunto)";alt.setAttribute("aria-expanded","true");raw.focus();
   }else{if(raw.value&&!window.confirm("¿Comenzar un nuevo conjunto?"))return;showNatural();mode.focus()}
  }
  function update(force=false){
   const v=visible();if(panel.hidden===v)panel.hidden=!v;
   if(!v){lastVisible=false;return}
   if(force||!lastVisible){
    if(label&&(label.htmlFor===id||!["Dominio contextual","Conjunto factible de enteros","Conjunto solución exacto"].includes(label.textContent)))originalLabel=label.textContent;
    showNatural();
   }else if(integerNow()!==integer&&!usingText){
    configure();if(label)label.textContent=integer?"Conjunto factible de enteros":"Conjunto solución exacto";
    status.textContent="Tipo de variable cambiado. Construye el conjunto en la nueva representación.";
   }
   lastVisible=true;
  }
  function validate(){
   if(!visible()||usingText)return true;
   try{const v=serializeSet(mode.value,snapshot(),domain);if(v.length>raw.maxLength)throw Error("La respuesta supera la longitud admitida.");raw.value=v;status.textContent="";return true}
   catch(e){status.textContent=e.message+" No se ha registrado ni consumido el intento.";mode.focus();return false}
  }
  controllers.push({update,validate});
 }
 form.addEventListener("submit",e=>{for(const c of controllers)if(!c.validate()){e.preventDefault();e.stopImmediatePropagation();return}if(!validateProcedure()||!validateFactors()){e.preventDefault();e.stopImmediatePropagation()}},true);
 const refresh=(force=false)=>{updateProcedure(force);refreshFactors(force);controllers.forEach(c=>c.update(force))};
 byId("context-kind")?.addEventListener("change",()=>refresh());
 const observer=new MutationObserver(()=>refresh());
 observer.observe(question,{subtree:true,attributes:true,attributeFilter:["hidden","disabled"]});
 const choices=byId("choices");
 if(choices)new MutationObserver(()=>refresh(true)).observe(choices,{childList:true});
 refresh();
})();
