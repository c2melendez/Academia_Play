/* Bounded graphical representation only. No scoring and no bank keys. */
function plotM7(g,fn,{excluded=[],holes=[],asym=null,span=5,vertical=8,points=null,domain=null,marks=[],openBoundary=[]}={}){
  g.replaceChildren();const X=x=>160+130*x/span,Y=y=>130-100*y/vertical;
  function el(tag,attrs,label){let e=document.createElementNS("http://www.w3.org/2000/svg",tag);for(let [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(label!==undefined)e.textContent=label;g.append(e);return e}
  function line(x1,y1,x2,y2,c,w=1,dash){return el("line",{x1:X(x1),x2:X(x2),y1:Y(y1),y2:Y(y2),stroke:c,"stroke-width":w,...(dash?{"stroke-dasharray":dash}:{})})}
  function mark(x,y,closed=true,c="#174c7c"){if(Math.abs(x)<=span&&Math.abs(y)<=vertical)el("circle",{cx:X(x),cy:Y(y),r:4.5,stroke:c,"stroke-width":2,fill:closed?c:"#fff"})}
  for(let i=-4;i<=4;i++){let x=i*span/5,y=i*vertical/5;line(x,-vertical,x,vertical,"#d4dce5");line(-span,y,span,y,"#d4dce5");
  if(i){el("text",{x:X(x),y:246,fill:"#142438","font-size":11,"text-anchor":"middle"},Number(x.toPrecision(4)));el("text",{x:26,y:Y(y)+4,fill:"#142438","font-size":11,"text-anchor":"end"},Number(y.toPrecision(4)))}}
  line(-span,0,span,0,"#142438",1.5);line(0,-vertical,0,vertical,"#142438",1.5);
  el("text",{x:300,y:125,fill:"#142438","font-size":12},"x");el("text",{x:166,y:20,fill:"#142438","font-size":12},"y");
  if(asym){const [m,b]=asym;let x0=-span,x1=span;if(m){x0=Math.max(x0,Math.min((-vertical-b)/m,(vertical-b)/m));x1=Math.min(x1,Math.max((-vertical-b)/m,(vertical-b)/m))}if(x0<=x1&&Math.abs(m*x0+b)<=vertical+1e-8&&Math.abs(m*x1+b)<=vertical+1e-8)line(x0,m*x0+b,x1,m*x1+b,"#a14200",1.7,"5 4")}
  const holesX=new Set(holes.map(p=>p[0]));
  for(const x of excluded)if(Math.abs(x)<=span&&!holesX.has(x))line(x,-vertical,x,vertical,"#a14200",1.5,"5 4");
  if(points){for(const [x,y] of points)mark(x,y);return}
  const lo=Math.max(-span,domain?domain[0]:-span),hi=Math.min(span,domain?domain[1]:span);
  const cuts=[lo,...[...new Set(excluded)].filter(x=>x>lo&&x<hi).sort((a,b)=>a-b),hi];
  for(let i=0;i<cuts.length-1;i++){
    const left=cuts[i],right=cuts[i+1];if(right<=left)continue;
    let d="",active=false;
    for(let j=0;j<=240;j++){let x=left+(right-left)*j/240;if(excluded.includes(x)||openBoundary.includes(x)){active=false;continue}let y=fn(x);
      if(!Number.isFinite(y)||Math.abs(y)>vertical){active=false;continue}
      d+=(active?"L":"M")+X(x)+" "+Y(y)+" ";active=true}
    if(d)el("path",{d,fill:"none",stroke:"#174c7c","stroke-width":2.5,"data-interval":i});
  }
  for(const [x,y] of holes)mark(x,y,false);
  for(const [x,y,closed=true] of marks)mark(x,y,closed,"#17613b");
}
function renderM7Graph(spec){
  const figure=document.getElementById("assessment-graph"),g=document.getElementById("assessment-marks");
  figure.hidden=!spec;g.replaceChildren();if(!spec)return;
  const num=s=>{const [a,b="1"]=String(s).split("/");return Number(a)/Number(b)};
  const p=spec.numerator.map(num),d=spec.denominator.map(num),excluded=spec.excluded.map(num),holes=spec.open_points.map(pair=>pair.map(num));
  const at=(cs,x)=>cs.reduceRight((a,c)=>a*x+c,0),span=Math.max(5,...excluded.map(x=>Math.abs(x)+1));
  plotM7(g,x=>at(p,x)/at(d,x),{excluded,holes,span});
}
