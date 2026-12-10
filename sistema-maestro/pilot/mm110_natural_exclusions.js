/* UNI: explicit rational domain exclusions, never inferred from the exercise. */
(()=>{
 const byId=id=>document.getElementById(id),raw=byId("excluded")||byId("exclusions"),form=byId("answer"),question=byId("question");
 if(!raw||!form||!question)return;
 const label=document.querySelector('label[for="'+raw.id+'"]'),format=byId("format");
 const css=document.createElement("style");css.textContent=".uni-ex{margin:.4rem 0 .8rem;border:1px solid #617389;border-radius:.4rem;padding:.55rem;min-width:0}.uni-ex select,.uni-ex input{font:inherit;max-width:100%;min-width:0;color:#142438;border:1px solid #617389;border-radius:.25rem;padding:.35rem;background:white}.uni-ex input{width:100%;margin:.15rem 0}.uni-ex .ex-frac{display:grid;gap:.15rem;max-width:11rem}.uni-ex .ex-frac:has(.ex-d:not([hidden])) .ex-n{border-bottom:2px solid #142438}.uni-ex fieldset{min-width:0;margin:.4rem 0}.uni-ex button{min-height:44px;max-width:100%;white-space:normal;margin:.25rem 0}.uni-ex [hidden]{display:none!important}.uni-ex p{overflow-wrap:anywhere}";document.head.append(css);
 const make=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e};
 function select(label,opts,cls){const e=make("select",cls);e.setAttribute("aria-label",label);for(const [v,t] of opts){const o=make("option",null,t);o.value=v;e.append(o)}return e}
 function input(label,cls){const e=make("input",cls);e.type="text";e.maxLength=13;e.autocomplete="off";e.setAttribute("aria-label",label);return e}
 function button(label,cls,fn){const e=make("button",cls,label);e.type="button";e.addEventListener("click",fn);return e}
 function signed(s){s=s.trim().replace(/−/g,"-");if(!/^[+-]?\d{1,12}$/.test(s))throw Error("Completa cada valor excluido.");return s}
 function serializeExclusions(mode,rows){
  if(mode==="none")return "";
  if(mode!=="values"||!rows.length||rows.length>16)throw Error("Indica los valores excluidos o elige que no hay exclusiones.");
  return rows.map(r=>{const n=signed(r.n);if(r.kind==="integer")return n;if(r.kind!=="fraction")throw Error("Tipo de valor no disponible.");const d=signed(r.d);if(/^0+$/.test(d.replace(/^[+-]/,"")))throw Error("El denominador no puede ser cero.");return (n.startsWith("-")!==d.startsWith("-")?"-":"")+n.replace(/^[+-]/,"")+"/"+d.replace(/^[+-]/,"")}).join(";");
 }
 const panel=make("div","uni-ex");panel.id="natural-exclusions";
 const mode=select("Valores excluidos",[["","Elige una opción"],["values","Indicar valores excluidos"],["none","No hay valores excluidos"]],"ex-mode");mode.id="ex-mode";
 const list=make("div","ex-list"),status=make("p",null,"");status.setAttribute("role","status");
 const add=button("Añadir valor","ex-add",addRow),alt=button("Entrada textual accesible","ex-alt",toggle);
 const originalLabel=label?.textContent||"",originalDescription=raw.getAttribute("aria-describedby");
 panel.append(mode,list,add,status,alt);raw.before(panel);
 let rows=[],usingText=false,lastVisible=false;
 const visible=()=>!raw.hidden&&!raw.disabled&&!raw.parentElement.closest("[hidden]");
 function snapshot(){return rows.map(r=>({kind:r.kind.value,n:r.n.value,d:r.d.value}))}
 function sync(){try{const v=serializeExclusions(mode.value,snapshot());if(v.length>raw.maxLength)throw Error("La respuesta supera la longitud admitida.");raw.value=v;status.textContent="";return true}catch(e){raw.value="";status.textContent=e.message==="El denominador no puede ser cero."?e.message:"";return false}}
 function layout(){list.replaceChildren();rows.forEach(r=>list.append(r.field));add.hidden=mode.value!=="values"||rows.length>=16}
 function addRow(){
  if(rows.length>=16)return;
  const field=make("fieldset","ex-row"),legend=make("legend",null,"Valor excluido"),kind=select("Forma del valor",[["integer","Entero"],["fraction","Fracción"]],"ex-kind"),n=input("Valor o numerador","ex-n"),d=input("Denominador","ex-d"),frac=make("div","ex-frac");
  d.hidden=true;frac.append(n,d);field.append(legend,kind,frac);
  const r={field,kind,n,d};
  field.append(button("Quitar valor","ex-remove",()=>{rows=rows.filter(x=>x!==r);layout();sync();add.focus()}));
  kind.addEventListener("change",()=>{d.hidden=kind.value!=="fraction";sync()});n.addEventListener("input",sync);d.addEventListener("input",sync);
  rows.push(r);layout();sync();
 }
 mode.addEventListener("change",()=>{rows=[];if(mode.value==="values")addRow();else layout();sync()});
 function natural(){usingText=false;raw.type="hidden";if(label){label.htmlFor=mode.id;label.textContent="Valores excluidos"}if(format)format.hidden=true;raw.removeAttribute("aria-describedby");mode.hidden=list.hidden=false;alt.textContent="Entrada textual accesible";alt.setAttribute("aria-expanded","false");mode.value="";rows=[];layout();raw.value="";status.textContent=""}
 function toggle(){
  if(!usingText){sync();usingText=true;raw.type="text";if(label){label.htmlFor=raw.id;label.textContent=originalLabel}if(format)format.hidden=false;if(originalDescription)raw.setAttribute("aria-describedby",originalDescription);mode.hidden=list.hidden=add.hidden=true;alt.textContent="Volver al editor natural (nueva lista)";alt.setAttribute("aria-expanded","true");raw.focus()}
  else{if(raw.value&&!window.confirm("¿Comenzar una nueva lista de exclusiones?"))return;natural();mode.focus()}
 }
 function update(force=false){const v=visible();if(panel.hidden===v)panel.hidden=!v;if(!v){lastVisible=false;return}if(force||!lastVisible)natural();lastVisible=true}
 form.addEventListener("submit",e=>{if(!visible()||usingText)return;try{const v=serializeExclusions(mode.value,snapshot());if(v.length>raw.maxLength)throw Error("La respuesta supera la longitud admitida.");raw.value=v;status.textContent=""}catch(err){status.textContent=err.message+" No se ha registrado ni consumido el intento.";const invalid=err.message==="El denominador no puede ser cero."&&rows.find(r=>r.kind.value==="fraction"&&/^[+-]?0+$/.test(r.d.value.trim()));(invalid?invalid.d:mode).focus();e.preventDefault();e.stopImmediatePropagation()}},true);
 new MutationObserver(()=>update()).observe(question,{subtree:true,attributes:true,attributeFilter:["hidden","disabled"]});
 const choices=byId("choices");if(choices)new MutationObserver(()=>update(true)).observe(choices,{childList:true});
 update();
})();
