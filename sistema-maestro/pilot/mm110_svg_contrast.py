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

def assert_sign_table_contrast(self,page,selector,expected_count):
    """Require actual visible cells; a missing table cannot silently pass."""
    table=page.locator(selector)
    self.assertEqual(1,table.count())
    self.assertTrue(table.is_visible(),selector)
    rows=table.evaluate(r"""table => {
        const rgb=s=>{const m=s.match(/^rgb\((\d+),\s*(\d+),\s*(\d+)\)$/);return m?m.slice(1).map(Number):null};
        const luminance=c=>c.map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((a,x,i)=>a+x*[.2126,.7152,.0722][i],0);
        return [...table.querySelectorAll('caption, th, td')].map(e=>{
            const s=getComputedStyle(e),fg=rgb(s.color),bg=rgb(s.backgroundColor),b=e.getBoundingClientRect();
            const ratio=fg&&bg?(Math.max(luminance(fg),luminance(bg))+.05)/(Math.min(luminance(fg),luminance(bg))+.05):null;
            return {text:e.textContent.trim(),visible:b.width>0&&b.height>0&&s.visibility==='visible'&&s.display!=='none',ratio};
        });
    }""")
    self.assertEqual(expected_count,len(rows),selector)
    for row in rows:
        self.assertTrue(row["visible"] and row["text"],row)
        self.assertIsNotNone(row["ratio"],row)
        self.assertGreaterEqual(row["ratio"],4.5,row)
    print("MM110_SIGN_TABLE_CONTRAST",selector,len(rows),min(r["ratio"] for r in rows),flush=True)
