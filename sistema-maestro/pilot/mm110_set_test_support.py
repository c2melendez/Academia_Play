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
        fill_factor_proof(page,family,value);return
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

def fill_rational(control,value):
    if "/" in value:
        n,d=value.split("/")
        control.locator(".factor-kind").select_option("fraction")
        control.locator(".factor-n").fill(n);control.locator(".factor-d").fill(d)
    else:
        control.locator(".factor-kind").select_option("integer")
        control.locator(".factor-n").fill(value)

def fill_factor_product(page,ident,proof):
    panel=page.locator("#"+ident)
    # Fixtures use signed rational coefficients and polynomial terms.
    # Enter through visible controls, not through the hidden wire field.
    for i,f in enumerate(proof.split(";")):
        if i:panel.locator(".factor-add").click()
        row=panel.locator(".factor-row").nth(i)
        terms=re.findall(r"[+-]?[^+-]+",f)
        assert "".join(terms)==f,f
        for j,t in enumerate(terms):
            if j:row.locator(".term-add").click()
            term=row.locator(".factor-term").nth(j)
            if "x" in t:
                c,p=t.split("x")
                c={"":"1","+":"1","-":"-1"}.get(c,c)
                power=p.removeprefix("^") if p else "1"
            else:c,power=t,"0"
            fill_rational(term,c)
            term.locator(".term-power").select_option(power)

def fill_factor_proof(page,family,proof):
    expect(page.locator("#natural-factors")).to_be_visible()
    if family=="F25":
        fill_factor_product(page,"factor-numerator",proof);return
    ex,n,d=proof.split("|")
    panel=page.locator("#factor-exclusions")
    if ex in ("ninguno","vacio","vacío"):
        panel.locator(".factor-ex-mode").select_option("none")
    else:
        panel.locator(".factor-ex-mode").select_option("values")
        for i,v in enumerate(ex.split(";")):
            if i:panel.locator(".factor-ex-add").click()
            fill_rational(panel.locator(".factor-ex-row").nth(i),v)
    fill_factor_product(page,"factor-numerator",n)
    fill_factor_product(page,"factor-denominator",d)
