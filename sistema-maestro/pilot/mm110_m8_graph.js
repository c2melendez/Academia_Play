/* M8 equal-scale graphic; illustrative only, not used for acceptance. */
function drawM8(g,{curves=[],points=[],segments=[],horizontal=null,reflection=false,span=6}={}){
 g.replaceChildren();const X=x=>160+x*100/span,Y=y=>130-y*100/span;
 function el(tag,a,t){let e=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(a))e.setAttribute(k,v);if(t!==undefined)e.textContent=t;g.append(e);return e}
 function line(x,y,u,v,c,w=1,dash){el("line",{x1:X(x),y1:Y(y),x2:X(u),y2:Y(v),stroke:c,"stroke-width":w,...(dash?{"stroke-dasharray":dash}:{})})}
 for(let i=-3;i<=3;i++){let x=i*span/3;line(x,-span,x,span,"#d4dce5");line(-span,x,span,x,"#d4dce5");if(i){el("text",{x:X(x),y:246,fill:"#142438","font-size":10,"text-anchor":"middle"},Number(x.toPrecision(4)));el("text",{x:52,y:Y(x)+4,fill:"#142438","font-size":10,"text-anchor":"end"},Number(x.toPrecision(4)))}}
 line(-span,0,span,0,"#142438",1.5);line(0,-span,0,span,"#142438",1.5);
 el("text",{x:270,y:125,fill:"#142438","font-size":12},"x");el("text",{x:166,y:20,fill:"#142438","font-size":12},"y");
 if(reflection)line(-span,-span,span,span,"#64748b",1.5,"5 4");
 if(horizontal!==null&&Math.abs(horizontal)<=span)line(-span,horizontal,span,horizontal,"#a14200",1.5,"4 4");
 for(const {fn,lo=-span,hi=span,excluded=[],color="#174c7c"} of curves){
   let cuts=[Math.max(lo,-span),...excluded.filter(x=>x>Math.max(lo,-span)&&x<Math.min(hi,span)).sort((a,b)=>a-b),Math.min(hi,span)];
   for(let k=0;k<cuts.length-1;k++){let d="",active=false;for(let j=0;j<=200;j++){let x=cuts[k]+(cuts[k+1]-cuts[k])*j/200,y=fn(x);if(excluded.includes(x)||!Number.isFinite(y)||Math.abs(y)>span){active=false;continue}d+=(active?"L":"M")+X(x)+" "+Y(y)+" ";active=true}if(d)el("path",{d,fill:"none",stroke:color,"stroke-width":2.5})}
 }
 for(const s of segments)if(s.x1!==s.x2||s.y1!==s.y2)line(s.x1,s.y1,s.x2,s.y2,"#174c7c",2.5);
 for(const [x,y,c="#174c7c",closed=true] of points)if(Math.abs(x)<=span&&Math.abs(y)<=span)el("circle",{cx:X(x),cy:Y(y),r:4.5,fill:closed?c:"#fff",stroke:c,"stroke-width":2});
}
function renderM8Graph(spec,source){
 const fig=document.getElementById("assessment-graph"),g=document.getElementById("assessment-marks");
 fig.hidden=!spec&&!source;g.replaceChildren();if(fig.hidden)return;
 const num=s=>{let [a,b="1"]=String(s).split("/");return Number(a)/Number(b)};
 const segments=(source||[]).map(s=>({...s,x1:num(s.x1),y1:num(s.y1),x2:num(s.x2),y2:num(s.y2)}));
 const pts=source?segments.flatMap(s=>[[s.x1,s.y1,"#174c7c",s.lc],[s.x2,s.y2,"#174c7c",s.hc]]).sort((a,b)=>Number(a[3])-Number(b[3])):spec.map(p=>p.map(num));
 drawM8(g,{points:pts,segments,reflection:true,span:Math.max(6,...pts.flatMap(p=>p.slice(0,2)).map(Math.abs))})
}
