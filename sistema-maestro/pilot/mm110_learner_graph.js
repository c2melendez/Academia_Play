/* Learner-authored Cartesian marks. Tutor only; no access or mastery authority. */
function createLearnerGraph(host, attempt) {
  host.replaceChildren();host.hidden=true;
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
    const msg=valid?marks.map(m=>m[0]==="segment"?"Segmento de ("+m[1]+","+m[2]+") a ("+m[3]+","+m[4]+")":m[0]==="vertical"?"Recta x="+m[1]:m[0]==="horizontal"?"Recta y="+m[1]:["open","endpoint-open"].includes(m[0])?"Punto abierto ("+m[1]+","+m[2]+")":"Punto incluido ("+m[1]+","+m[2]+")").join("; "):"Completa todos los campos con el formato indicado.";
    desc.textContent=msg;status.textContent=msg;apply.dataset.learnerInvalid=String(!valid);apply.disabled=!valid;
    return valid?cfg.format(vals):null;
  }
  const targets=(cfg.target==="both"?["step","solution"]:[cfg.target]).map(id=>document.getElementById(id));
  for(const e of inputs)e.addEventListener("input",()=>{targets.forEach(t=>t.value="");draw()});
  apply.addEventListener("click",()=>{const v=draw();if(v!==null){const values=Array.isArray(v)?v:[v];targets.forEach((t,i)=>t.value=values[i]);status.textContent+=". Datos trasladados; completa los otros campos y la justificación.";targets[0].focus()}});
  draw();
}
