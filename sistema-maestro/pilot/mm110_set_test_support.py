"""Browser-only helper: enter independent fixtures through visible set controls."""
import re
from playwright.sync_api import expect

def fill_set(page,ident,value):
    panel=page.locator("#natural-set-"+ident)
    expect(panel).to_be_visible()
    mode=panel.locator(".set-mode")
    v=value.strip().lower()
    if v in ("r","ℝ"):
        mode.select_option("all");return
    if v in ("vacio","vacío","∅"):
        mode.select_option("empty");return
    integer=bool(re.fullmatch(r"[+-]?\d+:[+-]?\d+(?:;[+-]?\d+:[+-]?\d+)*",v))
    mode.select_option("integer" if integer else "interval")
    parts=v.split(";") if integer else re.split(r"\s*(?:union|unión|∪)\s*",v)
    for i,p in enumerate(parts):
        if i:panel.locator(".set-add").click()
        row=panel.locator(".set-row").nth(i)
        if integer:
            lo,hi=p.split(":")
        else:
            m=re.fullmatch(r"([\[(])([^,]+),([^,]+)([\])])",p.strip())
            assert m,p
            left,lo,hi,right=m.groups()
            row.locator(".set-left").select_option(left)
            row.locator(".set-right").select_option(right)
        for side,x in zip(row.locator(".set-bound").all(),(lo.strip(),hi.strip())):
            if x in ("-inf","inf"):
                side.locator(".set-kind").select_option("minusInfinity" if x=="-inf" else "plusInfinity")
            elif "/" in x:
                n,d=x.split("/")
                side.locator(".set-kind").select_option("fraction")
                side.locator(".set-num").fill(n);side.locator(".set-den").fill(d)
            else:
                if not integer:side.locator(".set-kind").select_option("integer")
                side.locator(".set-num").fill(x)

def fill_step(page,family,value):
    if family in ("F25","F26"):
        panel=page.locator("#natural-factors")
        expect(panel).to_be_visible()
        for i,group in enumerate(value.split("|")):
            fieldset=panel.locator("fieldset").nth(i)
            for j,item in enumerate(group.split(";") if group else []):
                if fieldset.locator("input").count()<=j:
                    fieldset.get_by_role("button",name="Añadir",exact=True).click()
                fieldset.locator("input").nth(j).fill(item)
        return
    if family not in ("F24","F27"):
        page.locator("#step").fill(value);return
    panel=page.locator("#natural-branches")
    expect(panel).to_be_visible()
    if family=="F27":
        panel.locator(".branch-mode").select_option("negative" if value=="negativo" else "branches")
        if value=="negativo":return
    first,second=value.split(";")
    fill_set(page,"branch-one",first)
    fill_set(page,"branch-two",second)
