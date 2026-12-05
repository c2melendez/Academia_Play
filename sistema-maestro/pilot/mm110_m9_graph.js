/* M9 illustrations, never score approximate samples. */
function plotM9(g,{curves=[],points=[],horizontal=null,vertical=null,reflection=false,span=6,yrange=null}={}){
 g.replaceChildren();const ys=yrange||span,X=x=>160+x*100/span,Y=y=>130-y*100/ys;
 function el(tag,a,t){let e=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const [k,v] of Object.entries(a))e.setAttribute(k,v);if(t!==undefined)e.textContent=t;g.append(e);return e}
 function line(x,y,u,v,c,w=1,dash){el("line",{x1:X(x),y1:Y(y),x2:X(u),y2:Y(v),stroke:c,"stroke-width":w,...(dash?{"stroke-dasharray":dash}:{})})}
 for(let i=-3;i<=3;i++){let x=i*span/3,y=i*ys/3;line(x,-ys,x,ys,"#d4dce5");line(-span,y,span,y,"#d4dce5");if(i){el("text",{x:X(x),y:246,fill:"#142438","font-size":10,"text-anchor":"middle"},Number(x.toPrecision(3)));el("text",{x:52,y:Y(y)+4,fill:"#142438","font-size":10,"text-anchor":"end"},Number(y.toPrecision(3)))}}
 line(-span,0,span,0,"#142438",1.5);line(0,-ys,0,ys,"#142438",1.5);el("text",{x:270,y:125,fill:"#142438","font-size":12},"x");el("text",{x:166,y:20,fill:"#142438","font-size":12},"y");
 if(reflection)line(-span,-span,span,span,"#64748b",1.5,"5 4");
 if(horizontal!==null&&Math.abs(horizontal)<=ys)line(-span,horizontal,span,horizontal,"#a14200",1.5,"4 4");
 if(vertical!==null&&Math.abs(vertical)<=span)line(vertical,-ys,vertical,ys,"#a14200",1.5,"4 4");
 for(const {fn,lo=-span,hi=span,color="#174c7c"} of curves){let l=Math.max(lo,-span),h=Math.min(hi,span);if(l>h)continue;let d="",active=false;for(let j=0;j<=240;j++){let x=l+(h-l)*j/240,y=fn(x);if(!Number.isFinite(y)||Math.abs(y)>ys){active=false;continue}d+=(active?"L":"M")+X(x)+" "+Y(y)+" ";active=true}if(d)el("path",{d,fill:"none",stroke:color,"stroke-width":2.5})}
 for(const [x,y,c="#174c7c"] of points)if(Number.isFinite(y)&&Math.abs(x)<=span&&Math.abs(y)<=ys)el("circle",{cx:X(x),cy:Y(y),r:4.5,fill:c,stroke:c,"stroke-width":2});
}
function renderM9Graph(spec){const fig=document.getElementById("assessment-graph"),g=document.getElementById("assessment-marks");fig.hidden=!spec;g.replaceChildren();if(!spec)return;const num=s=>{if(s==="e")return Math.E;let [a,b="1"]=String(s).split("/");return Number(a)/Number(b)};let a=num(spec.base),p=spec.params.map(num);if(spec.kind==="exp_graph"){let [A,h,k]=p;plotM9(g,{curves:[{fn:x=>A*a**(x-h)+k}],span:Math.max(6,Math.abs(h)+2),yrange:Math.max(8,Math.abs(k)+Math.abs(A)+2)})}else{let [A,B,h,k]=p;plotM9(g,{curves:[{fn:x=>B*(x-h)>0?A*Math.log(B*(x-h))/Math.log(a)+k:NaN,lo:B>0?h:undefined,hi:B<0?h:undefined}],span:Math.max(6,Math.abs(h)+2),yrange:Math.max(8,Math.abs(k)+4)})}}
