"""Supplement axe SVG text contrast; not full WCAG evidence."""
def assert_svg_label_contrast(self,page):
    labels=page.evaluate(r"""() => [...document.querySelectorAll('svg text')].filter(t=>t.getBoundingClientRect().width>0&&t.getBoundingClientRect().height>0).map(t=>{
        const s=getComputedStyle(t),f=s.fill.match(/^rgb\((\d+),\s*(\d+),\s*(\d+)\)$/);
        const lum=f?f.slice(1).map(Number).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0):null;
        return {text:t.textContent,ratio:lum===null?null:1.05/(lum+.05),halo:s.stroke==='rgb(255, 255, 255)'&&parseFloat(s.strokeWidth)>=3&&s.paintOrder.startsWith('stroke')};
    })""")
    self.assertTrue(labels)
    for label in labels:
        self.assertTrue(label["halo"],label)
        self.assertIsNotNone(label["ratio"],label)
        self.assertGreaterEqual(label["ratio"],4.5,label)
    print("MM110_SVG_LABEL_CONTRAST",len(labels),min(t["ratio"] for t in labels),flush=True)
