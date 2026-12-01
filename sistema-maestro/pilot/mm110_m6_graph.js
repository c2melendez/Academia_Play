/* Trusted M6 stimulus renderer; never computes scores or answer sets. */
function renderM6Graph(segments) {
  const figure=document.getElementById("assessment-graph"), svg=document.getElementById("assessment-svg"), g=document.getElementById("assessment-marks");
  g.replaceChildren();figure.hidden=!Array.isArray(segments)||!segments.length;
  if(figure.hidden)return;
  const num=s=>{const [a,b="1"]=String(s).split("/");return Number(a)/Number(b)};
  const data=segments.map(s=>({x1:num(s.x1),x2:num(s.x2),y1:num(s.y1),y2:num(s.y2),lc:s.lc,hc:s.hc}));
  if(!data.every(s=>[s.x1,s.x2,s.y1,s.y2].every(Number.isFinite))){figure.hidden=true;return}
  const xs=data.flatMap(s=>[s.x1,s.x2]),ys=data.flatMap(s=>[s.y1,s.y2]);
  let loX=Math.min(0,...xs),hiX=Math.max(0,...xs),loY=Math.min(0,...ys),hiY=Math.max(0,...ys);
  let dx=Math.max(1,hiX-loX),dy=Math.max(1,hiY-loY);
  loX-=dx*.14;hiX+=dx*.14;loY-=dy*.14;hiY+=dy*.14;
  const X=x=>42+248*(x-loX)/(hiX-loX),Y=y=>218-184*(y-loY)/(hiY-loY);
  const el=(tag,attrs,label)=>{let e=document.createElementNS("http://www.w3.org/2000/svg",tag);for(let [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(label!==undefined)e.textContent=label;g.append(e)};
  const line=(x1,y1,x2,y2,stroke,width)=>el("line",{x1,y1,x2,y2,stroke,"stroke-width":width});
  function ticks(lo,hi){const raw=(hi-lo)/5,p=10**Math.floor(Math.log10(raw)),step=[1,2,5,10].find(v=>v*p>=raw)*p,arr=[];for(let k=Math.ceil(lo/step);k<=Math.floor(hi/step);k++)arr.push(k*step);return arr}
  for(const x of ticks(loX,hiX)){line(X(x),34,X(x),218,"#d4dce5",1);el("text",{x:X(x),y:235,fill:"#142438","font-size":11,"text-anchor":"middle"},Number(x.toPrecision(5)))}
  for(const y of ticks(loY,hiY)){line(42,Y(y),290,Y(y),"#d4dce5",1);el("text",{x:35,y:Y(y)+4,fill:"#142438","font-size":11,"text-anchor":"end"},Number(y.toPrecision(5)))}
  line(X(0),34,X(0),218,"#142438",1.5);line(42,Y(0),290,Y(0),"#142438",1.5);
  el("text",{x:302,y:Y(0)+4,fill:"#142438","font-size":12},"x");el("text",{x:X(0)+4,y:24,fill:"#142438","font-size":12},"y");
  for(const s of data)line(X(s.x1),Y(s.y1),X(s.x2),Y(s.y2),"#174c7c",3);
  // Draw open endpoints first; a coincident included point takes precedence.
  const ends=data.flatMap(s=>[[s.x1,s.y1,s.lc],[s.x2,s.y2,s.hc]]).sort((a,b)=>Number(a[2])-Number(b[2]));
  for(const [x,y,closed] of ends)el("circle",{cx:X(x),cy:Y(y),r:4.5,fill:closed?"#174c7c":"#fff",stroke:"#174c7c","stroke-width":2});
}
