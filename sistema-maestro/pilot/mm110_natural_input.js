/* UNI §9.2: native structured expression composer (M2 first cut).
 * The visible representation is the editable tree, not a preview of ASCII.
 * No parsing of LaTeX, calculation, simplification or oracle calls here.
 * Serialize only explicit structure; unsupported textual notation has an
 * optional, separately identified accessible entry. All grading remains native.
 */
(()=>{
 const byId=id=>document.getElementById(id);
 const f01=!!byId("exercise")&&!!byId("form")&&byId("answer")?.tagName==="INPUT";
 const question=f01?byId("exercise"):byId("question"),form=f01?byId("form"):byId("answer");
 if(!question||!form)return;
 const css=document.createElement("style");
 css.textContent=".uni-natural{border:1px solid #617389;border-radius:.5rem;padding:.5rem;margin:.45rem 0 .8rem;min-width:0}.uni-natural h3{font-size:1rem;margin:.2rem 0}.uni-natural-tree{min-height:64px;padding:.4rem;background:#fff;border:1px solid #bfcbd9;border-radius:.3rem;overflow-x:auto}.uni-row{display:inline-flex;align-items:center;gap:.1rem;min-width:0;white-space:nowrap}.uni-natural .uni-slot{font:inherit;font-size:1.12rem;width:3ch;min-width:2.5ch;max-width:256ch;padding:.18rem .22rem;margin:0;border:1px solid #71859b;border-radius:.2rem;background:#f7faff;color:#142438;text-align:center;box-sizing:content-box}.uni-natural .uni-slot:focus{outline:3px solid #8e4200;outline-offset:1px}.uni-frac{display:inline-grid;text-align:center;vertical-align:middle;gap:.12rem}.uni-frac>span:first-child{border-bottom:1.5px solid currentColor;padding:0 .15rem .15rem}.uni-power{display:inline-flex;align-items:flex-start}.uni-power>span:last-child{font-size:.8em;margin-top:-.5rem}.uni-rad{display:inline-flex;align-items:center}.uni-rad>span:last-child{border-top:1.5px solid currentColor;padding:.1rem .1rem 0}.uni-keys{display:grid;grid-template-columns:repeat(auto-fit,minmax(55px,1fr));gap:.3rem;margin:.4rem 0}.uni-natural button{min-height:44px;padding:.35rem;min-width:0;overflow-wrap:anywhere}.uni-natural .uni-alt{margin:.4rem 0}.uni-natural p{margin:.35rem 0;overflow-wrap:anywhere}.uni-natural [hidden]{display:none!important}";
 document.head.append(css);
 const make=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n};
 const leaf=(value="")=>({kind:"text",value}),sequence=(value="")=>[leaf(value)];
 const names={frac:["Numerador","Denominador"],power:["Base","Exponente"],sqrt:["Radicando"],cbrt:["Radicando"],abs:["Interior del valor absoluto"],group:["Interior del grupo"]};
 const buttons=[["frac","a/b","Fracción"],["power","aⁿ","Potencia"],["group","(□)","Agrupación"],["sqrt","√","Raíz cuadrada"],["cbrt","∛","Raíz cúbica real"],["abs","|□|","Valor absoluto"]];
 const title=f01?byId("prompt"):byId("question-title")||byId("heading"),stage=byId("stage");
 const family=()=>f01?"F01":title?.textContent.match(/\bF(?:0[89]|1[0-3])\b/)?.[0];
 const normal=s=>s.replace(/−/g,"-").replace(/×|·/g,"*").replace(/≤/g,"<=").replace(/≥/g,">=").replace(/\s+/g,"");
 const visual=s=>s.replace(/\*/g,"×").replace(/-/g,"−");
 // Serialize a sequence without evaluating it. Adjacency to a structured
 // operand is implicit multiplication; an explicit multiplication is emitted.
 function serialize(row,level=0,allowEmpty=false){
  if(level>8)throw Error("La expresión es demasiado profunda.");
  if(row.length===1&&row[0].kind==="text"&&row[0].value==="No existe en ℝ")return "no real";
  let out="",prevStructure=false;
  for(const part of row){
   let v,structured=part.kind!=="text";
   if(!structured){
    if(/\d\s+\d/.test(part.value))throw Error("Separa los números con una operación matemática.");
    v=normal(part.value);
    if(!/^[0-9x.+*<>=-]*$/.test(v))throw Error("Usa las casillas y las herramientas matemáticas para esa expresión.");
   }else{
    if(!names[part.kind]||part.args.length!==names[part.kind].length)throw Error("Estructura incompleta.");
    const x=part.args.map(r=>serialize(r,level+1));
    if(x.some(s=>s==="no real"))throw Error("Selecciona la respuesta no real por separado.");
    if(part.kind==="frac"){
     // Simple rational coefficients use the existing exact rational
     // grammar. Relocate signs across the bar; never reduce or evaluate.
     const n=x[0].match(/^([+-]?)(\d+)$/),d=x[1].match(/^([+-]?)(\d+)$/);
     if(n&&d)v=((n[1]==="-")!==(d[1]==="-")?"-":"")+n[2]+"/"+d[2];
     else v="(("+x[0]+")/("+x[1]+"))";
    }
    else if(part.kind==="power"){
     if(f01){if(!/^\d+$/.test(x[1]))throw Error("Escribe un exponente entero no negativo.");v=(/^(?:\d+|x)$/.test(x[0])?x[0]:"("+x[0]+")")+"^"+x[1];}
     else v="(("+x[0]+")^("+x[1]+"))";
    }
    else if(part.kind==="group")v="("+x[0]+")";
    else v=part.kind+"("+x[0]+")";
   }
   if(!v)continue;
   if(out&&(structured||prevStructure)&&/[0-9x)]$/.test(out)){
    if(structured&&v.startsWith("-"))v="("+v+")";
    // F01 admits literal juxtaposition of a coefficient and x, or a group.
    // Preserve its requested expanded/factored spelling, not just equivalence.
    if(/^[0-9x(a-z]/.test(v)&&!(f01&&/^[x(]/.test(v)))out+="*";
   }
   out+=v;prevStructure=structured;
  }
  if(!out&&!allowEmpty)throw Error("Completa las casillas de la expresión.");
  if(out.length>256)throw Error("La expresión supera la longitud admitida.");
  return out;
 }
 // Adapt only equivalent notational juxtaposition required by F01 forms.
 function transport(value){return f01?value.replace(/(\d)\*x/g,"$1x").replace(/^([0-9]+)\*\(/,"$1("):value}
 // Structural syntax check only: no value, domain, or correctness judgment.
 function syntaxReady(s){
  if(s==="no real")return true;
  const t=s.match(/sqrt|cbrt|abs|(?:\d+(?:\.\d+)?|\.\d+)|x|<=|>=|[+\-*/^()=<>]/g)||[];
  if(t.join("")!==s||t.length>256)return false;
  let i=0,depth=0;
  const operand=()=>/^(?:\d|\.\d|x$|sqrt$|cbrt$|abs$|\($)/.test(t[i]||"");
  function atom(){
   if(++depth>32)throw Error("depth");
   const q=t[i++];
   if(q==="("){sum();if(t[i++]!==")")throw Error("group")}
   else if(["sqrt","cbrt","abs"].includes(q)){if(t[i++]!=="(")throw Error("function");sum();if(t[i++]!==")")throw Error("group")}
   else if(!/^(?:\d+(?:\.\d+)?|\.\d+|x)$/.test(q||""))throw Error("operand");
   depth--;
  }
  function power(){atom();if(t[i]==="^"){i++;unary()}}
  function unary(){let n=0;while(t[i]==="+"||t[i]==="-"){i++;if(++n>8)throw Error("sign")}power()}
  function product(){unary();while(t[i]==="*"||t[i]==="/"||operand()){if(t[i]==="*"||t[i]==="/")i++;unary()}}
  function sum(){product();while(t[i]==="+"||t[i]==="-"){i++;product()}}
  try{sum();if(["<",">","<=",">=","="].includes(t[i])){i++;sum()}return i===t.length}catch(e){return false}
 }
 const controllers=[];
 for(const id of f01?["answer"]:["numerator","denominator","lcd"]){
  const raw=byId(id);if(!raw)continue;
  const label=document.querySelector('label[for="'+id+'"]');
  const panel=make("div","uni-natural");panel.id="natural-"+id;
  const heading=make("h3",null,id==="answer"||id==="numerator"?"Escribe tu expresión":id==="denominator"?"Escribe el denominador":"Escribe el denominador común");
  const tree=make("div","uni-natural-tree"),tools=make("div","uni-keys"),symbols=make("div","uni-keys"),message=make("p",null,""),alternate=make("button","uni-alt","Entrada textual accesible"),hint=make("p",null,"Elige una estructura y escribe en sus casillas. Usa Tab para pasar de una casilla a otra.");
  message.setAttribute("role","status");alternate.type="button";alternate.setAttribute("aria-expanded","false");
  panel.append(heading,hint,tree,tools,symbols,message,alternate);
  raw.before(panel);
  let model=sequence(),active=null,usingText=false,lastValue="",lastVisible=false,lastFamily="",lastQuestion="",serial=0,first=null,originalLabel=label?.textContent||"";
  function naturalLabel(){const f=family();return f01?"Respuesta matemática":id==="numerator"?(f==="F12"?"Respuesta exacta":f==="F13"?"Numerador simplificado":"Numerador reducido"):id==="denominator"?(f==="F13"?"Denominador racional (1 si no hay denominador)":"Denominador reducido (1 si no hay denominador)"):"Mínimo común denominador mónico"}
  function nativeVisible(){return (f01||!raw.disabled)&&!raw.readOnly&&!raw.hidden&&!raw.parentElement.closest("[hidden]")}
  function syncControls(){
   if(!f01)return;
   for(const el of panel.querySelectorAll("input,button"))if(el.disabled!==raw.disabled)el.disabled=raw.disabled;
   const invalid=raw.getAttribute("aria-invalid")==="true",target=active&&tree.contains(active.field)?active.field:first;
   for(const el of tree.querySelectorAll("input")){
    if(invalid&&el===target){el.setAttribute("aria-invalid","true");el.setAttribute("aria-describedby","feedback");}
    else {el.removeAttribute("aria-invalid");el.removeAttribute("aria-describedby");}
   }
  }
  function reset(){model=sequence();active=null;lastValue="";message.textContent="";raw.value="";if(f01)raw.dispatchEvent(new Event("input",{bubbles:true}));}
  function syncValue(){
   if(f01)raw.dispatchEvent(new Event("input",{bubbles:true}));
   try{lastValue=transport(serialize(model,0,true));raw.value=lastValue;message.textContent="";return true}
   catch(e){lastValue="";raw.value="";return false}
  }
  function focusPart(part){const field=tree.querySelector('[data-slot="'+part.uid+'"]');if(field){field.focus();field.setSelectionRange(field.value.length,field.value.length)}}
  function render(){
   first=null;serial=0;tree.replaceChildren();
   function rowView(row,context,parent=null,depth=0){
    const r=make("span","uni-row");r.setAttribute("role","group");r.setAttribute("aria-label",context);
    for(const part of row){
     if(part.kind==="text"){
      const field=make("input","uni-slot");field.type="text";field.maxLength=256;field.autocomplete="off";field.spellcheck=false;
      part.uid=++serial;field.dataset.slot=String(part.uid);field.id="natural-"+id+"-slot-"+part.uid;field.setAttribute("aria-label",context+" · casilla "+part.uid);
      field.value=part.value;
      const size=()=>field.style.width=Math.max(2.5,Math.min(256,field.value.length+1))+"ch";size();
      if(!first)first=field;
      field.addEventListener("focus",()=>{active={row,part,parent,field,depth};syncControls()});
      field.addEventListener("input",()=>{
       part.value=visual(field.value);if(field.value!==part.value){const pos=field.selectionStart;field.value=part.value;field.setSelectionRange(pos,pos)}
       size();syncValue();
      });
      field.addEventListener("keydown",e=>{
       const kind={"/":"frac","^":"power","(":"group"}[e.key];
       if(kind&&!e.ctrlKey&&!e.altKey&&!e.metaKey){e.preventDefault();insert(kind,true)}
      });
      r.append(field);
     }else{
      const wrap=make("span","uni-"+(part.kind==="sqrt"||part.kind==="cbrt"?"rad":part.kind));wrap.setAttribute("role","group");wrap.setAttribute("aria-label",({frac:"Fracción",power:"Potencia",sqrt:"Raíz cuadrada",cbrt:"Raíz cúbica",abs:"Valor absoluto",group:"Agrupación"})[part.kind]);
      if(part.kind==="sqrt"||part.kind==="cbrt")wrap.append(make("span",null,part.kind==="sqrt"?"√":"∛"));
      if(part.kind==="abs"||part.kind==="group")wrap.append(make("span",null,part.kind==="abs"?"|":"("));
      part.args.forEach((sub,i)=>{
       const child=rowView(sub,names[part.kind][i],{row,part},depth+1);
       if(part.kind==="power"&&i===0){const base=make("span",null);base.append(make("span",null,"("),child,make("span",null,")"));wrap.append(base)}else wrap.append(child);
      });
      if(part.kind==="abs"||part.kind==="group")wrap.append(make("span",null,part.kind==="abs"?"|":")"));
      r.append(wrap);
     }
    }
    return r;
   }
   tree.append(rowView(model,heading.textContent));
   if(label&&first&&!usingText){label.htmlFor=first.id;label.textContent=naturalLabel()}
   syncControls();
  }
  function current(){
   if(active&&tree.contains(active.field))return active;
   if(first){first.focus();return active}
   return null;
  }
  function insert(kind,fromKey=false){
   const at=current();if(!at||at.depth>=8)return;
   const {row,part,field}=at,idx=row.indexOf(part);
   let start=field.selectionStart??part.value.length,end=field.selectionEnd??start;
   // On a physical / or ^ after a simple atom, move only that atom.
   // Never guess the grouping of a sum or an already signed base.
   if(fromKey&&start===end&&(kind==="frac"||kind==="power")){
    const m=part.value.slice(0,start).match(/(?:\d+(?:\.\d+)?|x)$/);if(m)start-=m[0].length;
   }
   const chosen=part.value.slice(start,end);
   const n={kind,args:names[kind].map((_,i)=>sequence(i===0?chosen:""))};
   const left=leaf(part.value.slice(0,start)),right=leaf(part.value.slice(end));
   row.splice(idx,1,left,n,right);active=null;render();syncValue();focusPart(n.args[chosen&&n.args.length===2?1:0][0]);
  }
  function symbol(text){
   const at=current();if(!at)return;
   at.field.setRangeText(text,at.field.selectionStart,at.field.selectionEnd,"end");
   at.field.dispatchEvent(new Event("input",{bubbles:true}));at.field.focus();
  }
  function rebuildTools(){
   tools.replaceChildren();symbols.replaceChildren();
   const f=family(),radical=["F12","F13"].includes(f);
   for(const [kind,glyph,name] of buttons){
    if((kind==="sqrt"&&!radical)||(["cbrt","abs"].includes(kind)&&f!=="F12"))continue;
    const b=make("button",null,glyph);b.type="button";b.dataset.structure=kind;b.setAttribute("aria-label","Insertar "+name);b.addEventListener("click",()=>insert(kind));tools.append(b);
   }
   const chars=[["x","x"],["+","+"],["−","−"],["×","×"]];
   if(f==="F12")chars.push(["≤","≤"],["≥","≥"]);
   for(const [glyph,value] of chars){const b=make("button",null,glyph);b.type="button";b.addEventListener("click",()=>symbol(value));symbols.append(b)}
   if(f==="F12"&&id==="numerator"){
    const b=make("button",null,"No existe en ℝ");b.type="button";b.dataset.structure="no-real";b.addEventListener("click",()=>{model=sequence("No existe en ℝ");active=null;render();syncValue();focusPart(model[0])});symbols.append(b);
   }
   const remove=make("button",null,"Quitar estructura");remove.type="button";remove.addEventListener("click",()=>{
    const at=current(),p=at?.parent;if(!p)return;
    // Explicit deletion; do not silently regroup any neighbouring operand.
    const i=p.row.indexOf(p.part);p.row.splice(i,1,leaf());active=null;render();syncValue();focusPart(p.row[i]);
   });tools.append(remove);
   const clear=make("button",null,"Limpiar");clear.type="button";clear.addEventListener("click",()=>{reset();render();first?.focus()});tools.append(clear);
  }
  alternate.addEventListener("click",()=>{
   if(!usingText){
    syncValue();usingText=true;raw.type="text";if(label){label.htmlFor=id;label.textContent=originalLabel}
    tree.hidden=tools.hidden=symbols.hidden=hint.hidden=true;alternate.textContent="Volver al editor natural (nueva expresión)";alternate.setAttribute("aria-expanded","true");raw.focus();
   }else{
    // Never parse or reinterpret arbitrary textual input when switching.
    if(raw.value&&!window.confirm("¿Comenzar una nueva expresión en el editor natural?"))return;
    usingText=false;reset();raw.type="hidden";tree.hidden=tools.hidden=symbols.hidden=hint.hidden=false;alternate.textContent="Entrada textual accesible";alternate.setAttribute("aria-expanded","false");render();first?.focus();
   }
  });
  function update(){
   const visible=nativeVisible(),f=family()||"",key=f01?raw.dataset.naturalRevision||"":(title?.textContent||"")+"|"+(stage?.textContent||"");
   if(panel.hidden===visible)panel.hidden=!visible;
   if(!visible){lastVisible=false;return}
   const newQuestion=!lastVisible||f!==lastFamily||key!==lastQuestion||(!f01&&raw.value===""&&lastValue!=="");
   if(newQuestion){
    if(label&&label.textContent!==naturalLabel())originalLabel=label.textContent;
    usingText=false;raw.type="hidden";reset();tree.hidden=tools.hidden=symbols.hidden=hint.hidden=false;alternate.textContent="Entrada textual accesible";alternate.setAttribute("aria-expanded","false");render();rebuildTools();
   }
   lastVisible=true;lastFamily=f;lastQuestion=key;
   syncControls();
  }
  function validate(){
   if(!nativeVisible()||usingText)return true;
   try{const value=transport(serialize(model));if(!syntaxReady(value))throw Error("Completa la estructura o el operador pendiente.");raw.value=value;lastValue=raw.value;message.textContent="";return true}
   catch(e){message.textContent=e.message+" No se ha registrado ni consumido el intento.";current()?.field.focus();return false}
  }
  if(f01)raw.addEventListener("uni-focus-answer",()=>{if(usingText){raw.focus();return}syncControls();(active&&tree.contains(active.field)?active.field:first)?.focus()});
  controllers.push({update,validate});
 }
 form.addEventListener("submit",e=>{for(const c of controllers){if(!c.validate()){e.preventDefault();e.stopImmediatePropagation();return}}},true);
 const refresh=()=>controllers.forEach(c=>c.update());
 const observer=new MutationObserver(records=>{
  if(records.some(r=>!r.target.closest?.(".uni-natural")&&!r.target.closest?.(".uni-math")))refresh();
 });
 observer.observe(question,{subtree:true,attributes:true,attributeFilter:["hidden","disabled","data-natural-revision","aria-invalid","aria-describedby"]});
 if(title)observer.observe(title,{childList:true,subtree:true,characterData:true});
 if(stage)observer.observe(stage,{childList:true,subtree:true,characterData:true});
 refresh();
})();
