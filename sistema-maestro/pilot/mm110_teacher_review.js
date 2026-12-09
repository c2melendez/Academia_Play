/* Browser-only formative review; no storage, credentials or production oracle. */
(() => {
  "use strict";
  const states = new Map();
  const data = fetch("./review-data.json", {credentials:"omit"}).then(r => {
    if (!r.ok) throw Error("No se pudo cargar el contenido docente.");
    return r.json();
  }).then(rows => new Map(rows.map(g => [g.family,g])));
  function rational(raw) {
    const s = String(raw).trim().replace(/−/g,"-");
    if(s.length>160) return null;
    const m = /^([+-]?\d+)\/([+-]?\d+)$/.exec(s);
    if(m) { const a=BigInt(m[1]), b=BigInt(m[2]); return b===0n?null:[a,b]; }
    const d = /^([+-]?)(\d*)(?:\.(\d+))?$/.exec(s);
    if(!d || !(d[2]||d[3]))return null;
    const frac=d[3]||"";
    return [BigInt((d[2]||"0")+frac)*(d[1]==="-"?-1n:1n),10n**BigInt(frac.length)];
  }
  function compare(raw,target) {
    if(target.kind==="rational"){
      const a=rational(raw),b=rational(target.value);
      if(!a||!b)return "FORMAT";
      return a[0]*b[1]===b[0]*a[1]?"CORRECT":"REVISE";
    }
    const norm=s=>String(s).toLowerCase().replace(/−/g,"-").replace(/\s+/g,"");
    return norm(raw)===norm(target.value)?"CORRECT":"REVISE";
  }
  function view(g,s) {
    const v={family:g.family,title:g.title,phase:s.phase,training_only:true,eligible_evidence:false};
    if(s.phase==="PREDICT")Object.assign(v,{stimulus:g.stimulus,prompt:g.prediction.prompt,answer_kind:g.prediction.kind});
    if(s.phase==="BUILD"||s.phase==="EXPLAIN"){
      Object.assign(v,{stimulus:g.stimulus,organizer:g.organizer,rows:g.rows.map(r=>r.label),row_kinds:g.rows.map(r=>r.kind),prediction_accepted:s.prediction_accepted});
      for(const k of ["visual","visual_spec"])if(k in g)v[k]=g[k];
      if(s.phase==="EXPLAIN")Object.assign(v,{values:g.rows.map(r=>r.value),choices:s.order.map(i=>g.choices[i])});
    }
    if(s.phase==="REFLECT")v.explanation=g.explanation;
    if(s.phase==="WITHDRAW")Object.assign(v,{prompt:g.withdrawal.prompt,answer_kind:g.withdrawal.kind});
    if(s.phase==="DONE")Object.assign(v,{withdrawal_accepted:s.withdrawal_accepted,withdrawal_feedback:g.withdrawal.feedback+" Referencia: "+g.withdrawal.value+".",explanation:g.explanation,route:"index.html"});
    return v;
  }
  function order(){const a=[0,1,2];for(let i=2;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
  window.teacherReviewApi=async(path,payload)=>{
    const groups=await data;
    if(path==="session")return {review_only:true};
    if(path==="bridges")return [...groups.values()].map(g=>({family:g.family,title:g.title,phase:states.get(g.family)?.phase||"NOT_STARTED"}));
    const g=groups.get(payload?.family);
    if(!g)throw Error("Puente no disponible.");
    if(path==="bridges/preview"){
      states.set(g.family,{phase:"BUILD",order:order(),prediction_accepted:false});
      return {...view(g,states.get(g.family)),feedback:"Inspección docente: predicción omitida expresamente; no registra evidencia."};
    }
    if(path==="bridges/start"){
      if(!states.has(g.family))states.set(g.family,{phase:"PREDICT",order:order()});
      return view(g,states.get(g.family));
    }
    const s=states.get(g.family);
    if(path!=="bridges/submit"||!s||s.phase!==payload.phase)throw Error("Fase no disponible.");
    const d=payload.data;
    switch(s.phase){
      case "PREDICT":s.prediction_accepted=compare(d.answer,g.prediction)==="CORRECT";s.phase="BUILD";break;
      case "BUILD":{
        if(!Array.isArray(d.values)||d.values.length!==g.rows.length)throw Error("Completa todas las celdas.");
        const statuses=g.rows.map((r,i)=>compare(d.values[i],r));
        if(statuses.some(x=>x!=="CORRECT"))return {...view(g,s),row_correct:statuses.map(x=>x==="CORRECT"),row_status:statuses,feedback:"Revisa la notación de referencia y la operación. "+g.hint};
        s.phase="EXPLAIN";break;
      }
      case "EXPLAIN":
        if(s.order[d.reason]!==0)return {...view(g,s),feedback:"Revisa la justificación de la regla."};
        s.phase="REFLECT";break;
      case "REFLECT":s.phase="WITHDRAW";break;
      case "WITHDRAW":s.withdrawal_accepted=compare(d.answer,g.withdrawal)==="CORRECT";s.phase="DONE";break;
      default:throw Error("Reinicia para volver a revisar.");
    }
    return view(g,s);
  };
  document.getElementById("teacher-reset").addEventListener("click",()=>location.reload());
})();