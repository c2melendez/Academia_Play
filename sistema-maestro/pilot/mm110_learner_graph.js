/* Learner-authored Cartesian marks. Tutor only; no access or mastery authority. */
// Distinguish imported geometry from the independent typed response.
// One delegated listener per page; no per-attempt listeners on reused inputs.
const learnerGraphImports=new WeakMap();
document.addEventListener("input",event=>learnerGraphImports.delete(event.target));
function importLearnerGraphAnswer(target,value){
  target.value=value;learnerGraphImports.set(target,value);
}
function invalidateLearnerGraphAnswer(target){
  if(learnerGraphImports.has(target)&&target.value===learnerGraphImports.get(target))target.value="";
  learnerGraphImports.delete(target);
}
function createLearnerGraph(host, attempt) {
  for(const id of ["step","solution"]){const target=document.getElementById(id);if(target)learnerGraphImports.delete(target);}

  host.replaceChildren();host.hidden=true;
  // Full construction is also the unassisted T assessment. Never reveal a solved graph.
  const constructAllowed=!attempt.recorded&&(attempt.mode==="coverage"||(attempt.mode==="route"&&attempt.stage==="T"));
  const inverseConstruction=["construct_inverse","construct_inverse_relation"].includes(attempt.operation);
  if((inverseConstruction||["construct_piecewise","construct_transform"].includes(attempt.operation))&&constructAllowed){createPiecewiseConstruction(host,inverseConstruction);return}
  if(["construct_exp","construct_log"].includes(attempt.operation)&&constructAllowed){createExpLogConstruction(host,attempt.operation==="construct_log");return}
  if(["construct_poly","construct_rational"].includes(attempt.operation)&&constructAllowed){createPolyRationalConstruction(host,attempt.operation==="construct_rational");return}
  if(attempt.operation==="construct_quadratic"&&constructAllowed){createQuadraticConstruction(host);return}
  const configs={
    locate:{title:"Sitúa el punto en el plano",fields:[["x","Abscisa x"],["y","Ordenada y"]],target:"step",format:v=>v.join(","),marks:v=>[["point",v[0],v[1]]]},
    projection:{title:"Construye el segmento y sus extremos",fields:[["x1","Abscisa inicial"],["y1","Ordenada inicial"],["lc","Extremo inicial","endpoint"],["x2","Abscisa final"],["y2","Ordenada final"],["hc","Extremo final","endpoint"]],target:"both",
      validate:v=>rational(v[0])<rational(v[3]),
      format:v=>{const interval=(a,b,l,h)=>(l==="closed"?"[":"(")+a+","+b+(h==="closed"?"]":")");const d=interval(v[0],v[3],v[2],v[5]);const y=rational(v[1]),z=rational(v[4]);return [d,y===z?"["+v[1]+","+v[1]+"]":y<z?interval(v[1],v[4],v[2],v[5]):interval(v[4],v[1],v[5],v[2])]},
      marks:v=>[["segment",v[0],v[1],v[3],v[4]],["endpoint-"+v[2],v[0],v[1]],["endpoint-"+v[5],v[3],v[4]]]},
    rational_structure:{title:"Marca hueco, polo, ceros y corte vertical",fields:[["hole","Hueco (x,y o vacio)","hole"],["pole","Polo (abscisa o vacio)","maybe"],["zero","Cero (abscisa o vacio)","maybe"],["intercept","Corte vertical (ordenada o fuera)","intercept"]],target:"solution",format:v=>v.join("|"),
      marks:v=>[...(v[0]==="vacio"?[]:[["open",...v[0].split(",").map(x=>x.trim())]]),...(v[1]==="vacio"?[]:[["vertical",v[1]]]),...(v[2]==="vacio"?[]:[["point",v[2],"0"]]),...(v[3]==="fuera"?[]:[["point","0",v[3]]])]},
    transform_point:{title:"Construye el punto transformado",fields:[["x","Abscisa del punto"],["y","Ordenada del punto"]],target:"solution",format:v=>v.join(","),marks:v=>[["point",v[0],v[1]]]},
    vertex:{title:"Localiza el vértice y el eje de simetría",fields:[["h","Abscisa del vértice"],["k","Ordenada del vértice"],["axis","Abscisa del eje de simetría"],["range","Rango en intervalos","text"]],target:"solution",format:v=>v[0]+","+v[1]+"|"+v[2]+"|"+v[3],marks:v=>[["point",v[0],v[1]],["vertical",v[2]]]},
    inverse_pairs:{title:"Construye los pares de la relación inversa",target:"step"},
    exp_graph:{title:"Marca la asíntota horizontal y el valor de referencia",fields:[["direction","Variación","direction"],["asym","Ordenada de la asíntota"],["anchor","Ordenada f(h)"]],target:"solution",format:v=>v.join("|")},
    log_graph:{title:"Marca la asíntota vertical y el corte con x",fields:[["direction","Variación","direction"],["asym","Abscisa de la asíntota"],["root","Abscisa del cero"]],target:"solution",format:v=>v.join("|"),marks:v=>[["vertical",v[1]],["point",v[2],"0"]]},
  };
  if(attempt.mode!=="tutor"||attempt.recorded||!Object.hasOwn(configs,attempt.operation))return;
  const cfg=configs[attempt.operation];
  if(attempt.operation==="projection"&&attempt.graph_segments?.length!==1)return;
  if(attempt.operation==="rational_structure"&&!["m7-f48-a-1","m7-f48-b-1"].includes(attempt.id))return;
  if(attempt.operation==="inverse_pairs"){
    const n=attempt.point_spec?.length;
    if(!Number.isInteger(n)||n<1||n>6)return;
    cfg.fields=Array.from({length:n},(_,i)=>[["x"+i,"Punto "+(i+1)+": abscisa"],["y"+i,"Punto "+(i+1)+": ordenada"]]).flat();
    cfg.format=v=>Array.from({length:n},(_,i)=>v.slice(2*i,2*i+2).join(",")).join(";");
    cfg.marks=v=>Array.from({length:n},(_,i)=>["point",v[2*i],v[2*i+1]]);
  }
  if(attempt.operation==="exp_graph"){
    // The public stimulus specifies h; the learner supplies only the ordinate.
    const h=String(attempt.exp_log_spec?.params?.[1]??"");
    if(!h||!Number.isFinite(rational(h)))return;
    cfg.marks=v=>[["horizontal",v[1]],["point",h,v[2]]];
  }
  function rational(s){
    if(!/^[+-]?\d{1,6}(?:\/[1-9]\d{0,5})?$/.test(s))return NaN;
    const [a,b="1"]=s.split("/");const v=Number(a)/Number(b);
    return Math.abs(v)<=10000?v:NaN;
  }
  const make=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
  host.hidden=false;
  const legend=make("legend",cfg.title);host.append(legend);
  host.append(make("p","Introduce tus propias coordenadas exactas (enteros o fracciones). La vista muestra únicamente tus marcas; no genera la curva completa ni determina si son correctas. La comprobación de la respuesta se realiza en el servidor. Repaso sin crédito de dominio."));
  if(attempt.operation==="projection")host.append(make("p","El dominio y rango se derivan de tus extremos. Distintos segmentos pueden compartir dominio y rango: la comprobación no certifica una gráfica única."));
  if(attempt.operation==="rational_structure")host.append(make("p","En estos ejemplos se admite un hueco, un polo y un cero como máximo. Escribe vacio si no existe; usa fuera si el corte vertical no pertenece al dominio."));
  const inputs=cfg.fields.map(([key,label,kind])=>{
    const l=make("label",label);l.htmlFor="learner-graph-"+key;
    const e=make(["direction","endpoint"].includes(kind)?"select":"input");e.id=l.htmlFor;
    if(kind==="direction"){for(const [value,name] of [["","Selecciona"],["crece","Crece"],["decrece","Decrece"]]){const o=make("option",name);o.value=value;e.append(o)}}
    else if(kind==="endpoint"){for(const [value,name] of [["","Selecciona"],["open","Abierto"],["closed","Cerrado"]]){const o=make("option",name);o.value=value;e.append(o)}}
    else {e.type="text";e.autocomplete="off";e.maxLength=kind==="text"?120:20;e.style.width="100%"}
    host.append(l,e);return e;
  });
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
  function el(parent,tag,attrs,txt){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(txt!==undefined)e.textContent=txt;parent.append(e);return e}
  svg.setAttribute("viewBox","0 0 320 260");svg.setAttribute("role","img");svg.setAttribute("aria-labelledby","learner-graph-title learner-graph-desc");
  el(svg,"title",{id:"learner-graph-title"},"Marcas cartesianas del estudiante");
  const desc=el(svg,"desc",{id:"learner-graph-desc"},"Sin marcas.");
  const g=el(svg,"g",{});host.append(svg);
  const status=make("p","Introduce tus datos.");status.id="learner-graph-status";status.setAttribute("role","status");host.append(status);
  const apply=make("button","Usar mis datos en la respuesta");apply.type="button";apply.id="learner-graph-apply";host.append(apply);
  function draw(){
    g.replaceChildren();
    const vals=inputs.map(e=>e.value.trim());
    const valid=vals.every((v,i)=>{
      const kind=cfg.fields[i][2];
      if(kind==="text")return v.length>0;
      if(kind==="direction")return ["crece","decrece"].includes(v);
      if(kind==="endpoint")return ["open","closed"].includes(v);
      if(kind==="hole"){const pair=v.split(",").map(x=>x.trim());return v==="vacio"||pair.length===2&&pair.every(x=>Number.isFinite(rational(x)))}
      if(kind==="maybe")return v==="vacio"||Number.isFinite(rational(v));
      if(kind==="intercept")return v==="fuera"||Number.isFinite(rational(v));
      return Number.isFinite(rational(v));
    })&&(!cfg.validate||cfg.validate(vals));
    const marks=valid?cfg.marks(vals):[];
    const numbers=marks.flatMap(m=>m.slice(1).map(rational));
    const extent=Math.max(5,...numbers.map(Math.abs))*1.15;
    const X=x=>160+100*x/extent,Y=y=>130-100*y/extent;
    el(g,"rect",{x:60,y:30,width:200,height:200,fill:"white",stroke:"#617389"});
    el(g,"line",{x1:60,y1:Y(0),x2:260,y2:Y(0),stroke:"#142438"});
    el(g,"line",{x1:X(0),y1:30,x2:X(0),y2:230,stroke:"#142438"});
    for(const k of [-1,1]){const t=Number((k*extent).toFixed(3));el(g,"text",{x:X(k*extent),y:246,fill:"#142438","font-size":11,"text-anchor":"middle"},String(t));el(g,"text",{x:54,y:Y(k*extent)+4,fill:"#142438","font-size":11,"text-anchor":"end"},String(t))}
    el(g,"text",{x:274,y:134,fill:"#142438"},"x");el(g,"text",{x:166,y:19,fill:"#142438"},"y");
    if(attempt.operation==="inverse_pairs")el(g,"line",{x1:60,y1:230,x2:260,y2:30,stroke:"#617389","stroke-dasharray":"4 3"});
    for(const [kind,a,b,c,d] of marks){
      const x=rational(a),y=rational(b??"0");
      if(kind==="segment")el(g,"line",{x1:X(x),y1:Y(y),x2:X(rational(c)),y2:Y(rational(d)),stroke:"#174c7c","stroke-width":2.5,"data-learner-mark":"segment"});
      else if(["point","open","endpoint-open","endpoint-closed"].includes(kind))el(g,"circle",{cx:X(x),cy:Y(y),r:5,fill:["open","endpoint-open"].includes(kind)?"white":"#17613b",stroke:"#17613b","stroke-width":2,"data-learner-mark":kind});
      else if(kind==="vertical")el(g,"line",{x1:X(x),y1:30,x2:X(x),y2:230,stroke:"#a14200","stroke-width":2,"stroke-dasharray":"5 4","data-learner-mark":"vertical"});
      else el(g,"line",{x1:60,y1:Y(x),x2:260,y2:Y(x),stroke:"#a14200","stroke-width":2,"stroke-dasharray":"5 4","data-learner-mark":"horizontal"});
    }
    const drawn=valid?marks.map(m=>m[0]==="segment"?"Segmento de ("+m[1]+","+m[2]+") a ("+m[3]+","+m[4]+")":m[0]==="vertical"?"Recta x="+m[1]:m[0]==="horizontal"?"Recta y="+m[1]:["open","endpoint-open"].includes(m[0])?"Punto abierto ("+m[1]+","+m[2]+")":"Punto incluido ("+m[1]+","+m[2]+")").join("; "):"";
    // Text and graphic convey the learner's own claims, not a correction.
    // A missing mark is meaningful when the learner explicitly chose absence.
    let msg="Completa todos los campos con el formato indicado.";
    if(valid){
      const details=[];
      if(attempt.operation==="exp_graph"||attempt.operation==="log_graph")details.push("Variación indicada: "+vals[0]);
      if(attempt.operation==="vertex")details.push("Rango indicado: "+vals[3]);
      if(attempt.operation==="rational_structure"){
        if(vals[0]==="vacio")details.push("Sin hueco indicado");
        if(vals[1]==="vacio")details.push("Sin polo indicado");
        if(vals[2]==="vacio")details.push("Sin cero indicado");
        if(vals[3]==="fuera")details.push("Corte vertical fuera del dominio indicado");
      }
      msg=[drawn||"Sin marcas cartesianas",...details].join("; ")+". Datos del estudiante, sin corrección.";
    }
    desc.textContent=msg;status.textContent=msg;apply.dataset.learnerInvalid=String(!valid);apply.disabled=!valid;
    return valid?cfg.format(vals):null;
  }
  const targets=(cfg.target==="both"?["step","solution"]:[cfg.target]).map(id=>document.getElementById(id));
  for(const e of inputs)e.addEventListener("input",()=>{targets.forEach(invalidateLearnerGraphAnswer);draw()});
  apply.addEventListener("click",()=>{const v=draw();if(v!==null){const values=Array.isArray(v)?v:[v];targets.forEach((t,i)=>importLearnerGraphAnswer(t,values[i]));status.textContent+=". Datos trasladados; completa los otros campos y la justificación.";targets[0].focus()}});
  draw();
}

/* Coverage-only: serialize the student's geometry, never derive a mathematical answer
   from the stimulus or offer a solution check on the client. */
function createPiecewiseConstruction(host,reflection=false){
  host.hidden=false;
  const make=(tag,txt)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;return e};
  host.append(make("legend","Construye la gráfica completa por tramos"));
  host.append(make("p","Elige entre uno y seis tramos. Escribe coordenadas racionales y selecciona si cada extremo está incluido. Para un punto aislado repite el par ordenado y cierra ambos extremos. No se calculan respuestas ni se muestran pistas. Puedes introducir la representación exacta directamente en el campo Resultado."));
  const l=make("label","Número de tramos o puntos");l.htmlFor="piece-count";
  const count=make("select");count.id=l.htmlFor;
  for(let n=1;n<=6;n++){const o=make("option",String(n));o.value=n;count.append(o)}
  const rows=make("div");host.append(l,count,rows);
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
  function el(p,tag,attrs,txt){const e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));if(txt!==undefined)e.textContent=txt;p.append(e);return e}
  svg.setAttribute("viewBox","0 0 320 270");svg.setAttribute("role","img");svg.setAttribute("aria-labelledby","piece-title piece-desc");
  el(svg,"title",{id:"piece-title"},"Gráfica construida por el estudiante");
  const desc=el(svg,"desc",{id:"piece-desc"},"Sin tramos.");
  const g=el(svg,"g",{});host.append(svg);
  const status=make("p");status.id="piece-status";status.setAttribute("role","status");host.append(status);
  const apply=make("button","Usar mi gráfica en la respuesta");apply.type="button";apply.id="piece-apply";host.append(apply);
  const target=document.getElementById("solution");
  let inputs=[];
  function rational(v){if(!/^[+-]?\d{1,6}(?:\/[1-9]\d{0,5})?$/.test(v))return NaN;let [a,b="1"]=v.split("/");let x=Number(a)/Number(b);return Math.abs(x)<=10000?x:NaN}
  function draw(){
    const values=inputs.map(row=>row.map(e=>e.value.trim()));
    const valid=values.every(row=>row.slice(0,4).every(v=>Number.isFinite(rational(v)))&&row.slice(4).every(v=>["open","closed"].includes(v)));
    const pieces=valid?values:[];
    const extent=Math.max(5,...pieces.flatMap(row=>row.slice(0,4).map(v=>Math.abs(rational(v)))))*1.15;
    const X=x=>160+100*x/extent,Y=y=>130-100*y/extent;
    g.replaceChildren();
    el(g,"rect",{x:60,y:30,width:200,height:200,fill:"white",stroke:"#617389"});
    el(g,"line",{x1:60,y1:130,x2:260,y2:130,stroke:"#142438"});el(g,"line",{x1:160,y1:30,x2:160,y2:230,stroke:"#142438"});
    for(const k of [-1,1]){const t=Number((k*extent).toFixed(3));el(g,"text",{x:X(k*extent),y:246,"text-anchor":"middle","font-size":11,fill:"#142438"},String(t));el(g,"text",{x:54,y:Y(k*extent)+4,"text-anchor":"end","font-size":11,fill:"#142438"},String(t))}
    el(g,"text",{x:274,y:134,fill:"#142438"},"x");el(g,"text",{x:166,y:19,fill:"#142438"},"y");
    if(reflection)el(g,"line",{x1:60,y1:230,x2:260,y2:30,stroke:"#64748b","stroke-dasharray":"5 4","data-piece-reflection":"true"});
    const endpoints=[];
    for(const row of pieces){const [x,y,z,w]=row.slice(0,4).map(rational);
      if(x!==z||y!==w)el(g,"line",{x1:X(x),y1:Y(y),x2:X(z),y2:Y(w),stroke:"#174c7c","stroke-width":2.5,"data-piece-segment":"true"});
      endpoints.push([x,y,row[4]],[z,w,row[5]]);
    }
    // Filled points remain visible at a shared position regardless of rule order.
    for(const [x,y,state] of endpoints.sort((a,b)=>Number(a[2]==="closed")-Number(b[2]==="closed")))el(g,"circle",{cx:X(x),cy:Y(y),r:5,fill:state==="closed"?"#17613b":"white",stroke:"#17613b","stroke-width":2,"data-piece-endpoint":state});
    const msg=valid?pieces.map((v,i)=>"Tramo "+(i+1)+": ("+v[0]+","+v[1]+") "+(v[4]==="closed"?"incluido":"excluido")+" a ("+v[2]+","+v[3]+") "+(v[5]==="closed"?"incluido":"excluido")).join("; "):"Completa las coordenadas y el estado de todos los extremos.";
    desc.textContent=msg;status.textContent=msg;apply.dataset.learnerInvalid=String(!valid);apply.disabled=!valid;
    return valid?pieces.map(v=>v.join(",")).join(";"):null;
  }
  function rebuild(){
    const previous=inputs.map(row=>row.map(e=>e.value));rows.replaceChildren();inputs=[];
    for(let i=0;i<Number(count.value);i++){
      const group=make("fieldset"),legend=make("legend","Tramo o punto "+(i+1));group.append(legend);
      const row=[];
      for(const [key,label] of [["x1","Abscisa inicial"],["y1","Ordenada inicial"],["x2","Abscisa final"],["y2","Ordenada final"],["lc","Extremo inicial"],["hc","Extremo final"]]){
        const isEnd=key==="lc"||key==="hc",e=make(isEnd?"select":"input"),labelEl=make("label",label);
        e.id="piece-"+i+"-"+key;labelEl.htmlFor=e.id;
        if(isEnd){for(const [v,name] of [["","Selecciona"],["open","Abierto"],["closed","Cerrado"]]){const o=make("option",name);o.value=v;e.append(o)}}else{e.type="text";e.maxLength=20;e.autocomplete="off";e.style.width="100%"}
        e.value=previous[i]?.[row.length]??"";
        e.addEventListener("input",()=>{invalidateLearnerGraphAnswer(target);draw()});row.push(e);group.append(labelEl,e);
      }
      inputs.push(row);rows.append(group);
    }
    invalidateLearnerGraphAnswer(target);draw();
  }
  count.addEventListener("change",rebuild);
  apply.addEventListener("click",()=>{const value=draw();if(value!==null){if(value.length>256){status.textContent="La representación excede el límite de 256 caracteres. Usa fracciones reducidas o menos tramos equivalentes.";return}importLearnerGraphAnswer(target,value);target.focus()}});
  rebuild();
}

/* Parameterized full quadratic; exact parameters, approximate viewport only. */
function createQuadraticConstruction(host){
  host.hidden=false;
  const make=(tag,txt)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;return e};
  host.append(make("legend","Construye tu parábola"));
  host.append(make("p","Introduce a, h y k en y=a(x−h)²+k; a debe ser distinto de cero. La ventana gráfica es ilustrativa y la igualdad exacta se comprueba en el servidor. Escribe el dominio y rango por tu cuenta; no hay pistas ni corrección previa."));
  const inputs=[["a","Factor de apertura a"],["h","Abscisa del vértice h"],["k","Ordenada del vértice k"]].map(([key,label])=>{
    const l=make("label",label),e=make("input");e.id="quad-"+key;l.htmlFor=e.id;e.type="text";e.maxLength=20;e.autocomplete="off";e.style.width="100%";host.append(l,e);return e
  });
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
  function el(p,tag,attrs,txt){const e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));if(txt!==undefined)e.textContent=txt;p.append(e);return e}
  svg.setAttribute("viewBox","0 0 320 270");svg.setAttribute("role","img");svg.setAttribute("aria-labelledby","quad-title quad-desc");
  el(svg,"title",{id:"quad-title"},"Parábola construida por el estudiante");
  const desc=el(svg,"desc",{id:"quad-desc"},"Sin curva.");
  const defs=el(svg,"defs",{}),clip=el(defs,"clipPath",{id:"quad-clip"});el(clip,"rect",{x:60,y:30,width:200,height:200});
  const g=el(svg,"g",{});host.append(svg);
  const status=make("p");status.id="quad-status";status.setAttribute("role","status");host.append(status);
  const apply=make("button","Usar mi parábola en la respuesta");apply.type="button";apply.id="quad-apply";host.append(apply);
  const target=document.getElementById("solution");
  function q(v){if(!/^[+-]?\d{1,6}(?:\/[1-9]\d{0,5})?$/.test(v))return NaN;const [a,b="1"]=v.split("/");const n=Number(a)/Number(b);return Math.abs(n)<=10000?n:NaN}
  function draw(){
    g.replaceChildren();const vals=inputs.map(e=>e.value.trim()),[a,h,k]=vals.map(q),valid=[a,h,k].every(Number.isFinite)&&a!==0;
    const extent=valid?Math.max(6,Math.abs(h)+2,Math.abs(k)+2):6;
    const X=x=>160+100*x/extent,Y=y=>130-100*y/extent;
    el(g,"rect",{x:60,y:30,width:200,height:200,fill:"white",stroke:"#617389"});
    el(g,"line",{x1:60,y1:130,x2:260,y2:130,stroke:"#142438"});el(g,"line",{x1:160,y1:30,x2:160,y2:230,stroke:"#142438"});
    for(const s of [-1,1]){const t=Number((s*extent).toFixed(3));el(g,"text",{x:X(s*extent),y:246,"text-anchor":"middle","font-size":11,fill:"#142438"},String(t));el(g,"text",{x:54,y:Y(s*extent)+4,"text-anchor":"end","font-size":11,fill:"#142438"},String(t))}
    el(g,"text",{x:274,y:134,fill:"#142438"},"x");el(g,"text",{x:166,y:19,fill:"#142438"},"y");
    if(valid){
      // Quadratic Bézier is exact in this affine screen projection. Clip to window.
      const curve=el(g,"g",{"clip-path":"url(#quad-clip)"});
      const x0=-extent,x2=extent,y0=a*(x0-h)**2+k,y2=a*(x2-h)**2+k;
      const yc=y0+a*(x0-h)*(x2-x0);
      el(curve,"path",{d:"M "+X(x0)+" "+Y(y0)+" Q "+X(0)+" "+Y(yc)+" "+X(x2)+" "+Y(y2),fill:"none",stroke:"#174c7c","stroke-width":2.5,"data-quad-curve":"true"});
      el(curve,"circle",{cx:X(h),cy:Y(k),r:5,fill:"#17613b","data-quad-vertex":"true"});
      el(curve,"line",{x1:X(h),y1:30,x2:X(h),y2:230,stroke:"#a14200","stroke-dasharray":"4 3"});
    }
    const msg=valid?"Parábola con a="+vals[0]+", h="+vals[1]+", k="+vals[2]+". Vista de la curva en una ventana finita.":"Introduce tres racionales válidos y a distinto de cero.";
    desc.textContent=msg;status.textContent=msg;apply.dataset.learnerInvalid=String(!valid);apply.disabled=!valid;return valid?vals.join(","):null;
  }
  inputs.forEach(e=>e.addEventListener("input",()=>{invalidateLearnerGraphAnswer(target);draw()}));
  apply.addEventListener("click",()=>{const v=draw();if(v!==null){importLearnerGraphAnswer(target,v);target.focus()}});
  draw();
}

/* The student chooses all canonical parameters. Rendering is illustrative;
   no server answer or mathematical acceptance is computed in this widget. */
function createExpLogConstruction(host,isLog){
  host.hidden=false;
  const make=(tag,txt)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;return e};
  host.append(make("legend",isLog?"Construye tu curva logarítmica":"Construye tu curva exponencial"));
  host.append(make("p",isLog?"Elige a,A,B,h,k en A·log_a(B(x−h))+k. B debe ser 1 o −1.":"Elige a,A,k en A·a^x+k. Puedes escribir enteros o fracciones."));
  host.append(make("p","Solo se dibuja tu modelo en una ventana finita. Escribe dominio y rango por tu cuenta. La corrección exacta se realiza en el servidor."));
  const fields=isLog?[["base","Base a"],["scale","Escala A"],["side","Signo B (1 o −1)"],["h","Traslación horizontal h"],["k","Traslación vertical k"]]:[["base","Base a"],["scale","Escala A"],["k","Traslación vertical k"]];
  const inputs=fields.map(([key,label])=>{const l=make("label",label),e=make("input");e.id="curve-"+key;l.htmlFor=e.id;e.type="text";e.maxLength=20;e.autocomplete="off";e.style.width="100%";host.append(l,e);return e});
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
  function el(parent,tag,attrs,txt){const e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));if(txt!==undefined)e.textContent=txt;parent.append(e);return e}
  svg.setAttribute("viewBox","0 0 320 260");svg.setAttribute("role","img");svg.setAttribute("aria-labelledby","curve-title curve-desc");
  el(svg,"title",{id:"curve-title"},"Curva construida por el estudiante");
  const desc=el(svg,"desc",{id:"curve-desc"},"Sin curva."),g=el(svg,"g",{});host.append(svg);
  const status=make("p");status.id="curve-status";status.setAttribute("role","status");host.append(status);
  const apply=make("button","Usar mi curva en la respuesta");apply.type="button";apply.id="curve-apply";apply.dataset.learnerInvalid="true";apply.disabled=true;host.append(apply);
  const target=document.getElementById("solution");
  function q(s){if(!/^[+-]?\d{1,6}(?:\/[1-9]\d{0,5})?$/.test(s))return NaN;const [a,b="1"]=s.split("/");const n=Number(a)/Number(b);return Math.abs(n)<=10000?n:NaN}
  function draw(){
    const entered=inputs.map(e=>e.value.trim());
    const vals=entered.map(value=>value.replaceAll("−","-"));
    const v=vals.map(q),[a,A]=v;
    const valid=v.every(Number.isFinite)&&a>0&&a!==1&&A!==0&&(!isLog||[1,-1].includes(v[2]));
    const opts={};
    if(valid){
      if(isLog){const [, ,B,h,k]=v;opts.curves=[{fn:x=>B*(x-h)>0?A*Math.log(B*(x-h))/Math.log(a)+k:NaN,lo:B>0?h:undefined,hi:B<0?h:undefined}];opts.span=Math.max(6,Math.abs(h)+2);opts.yrange=Math.max(8,Math.abs(k)+Math.abs(A)+2);opts.vertical=h;}
      else{const k=v[2];opts.curves=[{fn:x=>A*a**x+k}];opts.span=6;opts.yrange=Math.max(8,Math.abs(k)+Math.abs(A)+2);opts.horizontal=k;}
    }
    // Set the accessible control state before any optional visual work.
    apply.dataset.learnerInvalid=String(!valid);apply.disabled=!valid;
    const msg=valid?"Modelo introducido: "+fields.map((f,i)=>f[1]+": "+entered[i]).join("; ")+". Curva ilustrativa, no corregida.":"Completa parámetros racionales válidos, base positiva distinta de 1 y escala no nula.";
    status.textContent=msg;desc.textContent=msg;
    plotM9(g,opts);
    return valid?vals.join(","):null;
  }
  inputs.forEach(e=>e.addEventListener("input",()=>{invalidateLearnerGraphAnswer(target);draw()}));
  apply.addEventListener("click",()=>{const v=draw();if(v!==null){importLearnerGraphAnswer(target,v);target.focus()}});
  draw();
}

/* Reuse the M7 plotter, but render only the learner's chosen canonical model. */
function createPolyRationalConstruction(host,isRational){
  host.hidden=false;
  const make=(tag,txt)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;return e};
  host.append(make("legend",isRational?"Construye tu función racional":"Construye tu polinomio"));
  host.append(make("p",isRational?"Elige A,z,p,h para A(x−z)(x−h)/[(x−p)(x−h)].":"Elige A,r,m,s,n para A(x−r)^m(x−s)^n, con r<s y multiplicidades enteras positivas."));
  host.append(make("p","El dibujo solo representa los datos introducidos. Completa el procedimiento exacto por tu cuenta; no se comprueba por muestreo."));
  const fields=isRational?[["a","Escala A"],["z","Cero z"],["p","Polo p"],["h","Hueco h"]]:[["a","Escala A"],["r","Primera raíz r"],["m","Multiplicidad m"],["s","Segunda raíz s"],["n","Multiplicidad n"]];
  const inputs=fields.map(([key,label])=>{const l=make("label",label),e=make("input");e.id="polycurve-"+key;l.htmlFor=e.id;e.type="text";e.maxLength=20;e.autocomplete="off";e.style.width="100%";host.append(l,e);return e});
  const ns="http://www.w3.org/2000/svg",svg=document.createElementNS(ns,"svg");
  function el(parent,tag,attrs,txt){const e=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>e.setAttribute(k,v));if(txt!==undefined)e.textContent=txt;parent.append(e);return e}
  svg.setAttribute("viewBox","0 0 320 260");svg.setAttribute("role","img");svg.setAttribute("aria-labelledby","polycurve-title polycurve-desc");
  el(svg,"title",{id:"polycurve-title"},"Gráfica construida por el estudiante");
  const desc=el(svg,"desc",{id:"polycurve-desc"},"Sin curva."),g=el(svg,"g",{});host.append(svg);
  const status=make("p");status.id="polycurve-status";status.setAttribute("role","status");host.append(status);
  const apply=make("button","Usar mi curva en la respuesta");apply.type="button";apply.id="polycurve-apply";apply.dataset.learnerInvalid="true";apply.disabled=true;host.append(apply);
  const target=document.getElementById("solution");
  function q(s){if(!/^[+-]?\d{1,6}(?:\/[1-9]\d{0,5})?$/.test(s))return NaN;const [a,b="1"]=s.split("/");const n=Number(a)/Number(b);return Math.abs(n)<=10000?n:NaN}
  function draw(){
    const vals=inputs.map(e=>e.value.trim()),v=vals.map(q),[A,r,m,s,n]=v;
    const valid=v.every(Number.isFinite)&&A!==0&&(isRational?new Set(v.slice(1)).size===3:r<s&&Number.isInteger(m)&&Number.isInteger(n)&&m>0&&n>0&&m+n<=8);
    apply.dataset.learnerInvalid=String(!valid);apply.disabled=!valid;
    const msg=valid?"Modelo introducido: "+fields.map((f,i)=>f[1]+": "+vals[i]).join("; ")+". Gráfica ilustrativa, no corregida.":"Completa parámetros racionales válidos y respeta las restricciones de la forma.";
    status.textContent=msg;desc.textContent=msg;
    if(!valid)plotM7(g,()=>NaN);
    else if(isRational){
      const [,z,p,h]=v,hy=A*(h-z)/(h-p),span=Math.max(5,Math.abs(z)+1,Math.abs(p)+1,Math.abs(h)+1),vertical=Math.max(8,Math.abs(A)+2,Math.abs(hy)+1);
      plotM7(g,x=>A*(x-z)/(x-p),{excluded:[p,h],holes:[[h,hy]],asym:[0,A],span,vertical,marks:[[z,0]]});
    }else plotM7(g,x=>A*(x-r)**m*(x-s)**n,{span:Math.max(5,Math.abs(r)+1,Math.abs(s)+1),marks:[[r,0],[s,0]]});
    return valid?vals.join(","):null;
  }
  inputs.forEach(e=>e.addEventListener("input",()=>{invalidateLearnerGraphAnswer(target);draw()}));
  apply.addEventListener("click",()=>{const v=draw();if(v!==null){importLearnerGraphAnswer(target,v);target.focus()}});
  draw();
}
