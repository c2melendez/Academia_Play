"""Exact bounded interval algebra for MM110 F22; no sampling or eval."""
from dataclasses import dataclass
from fractions import Fraction
import re

@dataclass(frozen=True)
class Interval:
    lo: Fraction | None
    hi: Fraction | None
    lc: bool = False
    hc: bool = False
    def __post_init__(self):
        if (self.lo is None and self.lc) or (self.hi is None and self.hc):
            raise ValueError("closed infinity")
        if self.lo is not None and self.hi is not None:
            if self.lo > self.hi or (self.lo == self.hi and not (self.lc and self.hc)):
                raise ValueError("invalid interval")

def canonical(parts):
    ordered = sorted(parts, key=lambda i: (i.lo is not None, i.lo or 0, not i.lc))
    out = []
    for b in ordered:
        if not out:
            out.append(b); continue
        a = out[-1]
        if a.hi is not None and b.lo is not None and (a.hi < b.lo or (a.hi == b.lo and not (a.hc or b.lc))):
            out.append(b); continue
        if a.hi is None:
            continue
        if b.hi is None or b.hi > a.hi:
            out[-1] = Interval(a.lo,b.hi,a.lc,b.hc)
        elif b.hi == a.hi:
            out[-1] = Interval(a.lo,a.hi,a.lc,a.hc or b.hc)
    return tuple(out)

def intersection(a,b):
    out=[]
    for x in a:
        for y in b:
            if x.lo is None: lo,lc=y.lo,y.lc
            elif y.lo is None or x.lo>y.lo: lo,lc=x.lo,x.lc
            elif x.lo<y.lo: lo,lc=y.lo,y.lc
            else: lo,lc=x.lo,x.lc and y.lc
            if x.hi is None: hi,hc=y.hi,y.hc
            elif y.hi is None or x.hi<y.hi: hi,hc=x.hi,x.hc
            elif x.hi>y.hi: hi,hc=y.hi,y.hc
            else: hi,hc=x.hi,x.hc and y.hc
            if lo is None or hi is None or lo<hi or (lo==hi and lc and hc):
                out.append(Interval(lo,hi,lc,hc))
    return canonical(out)

def complement(a):
    out=[]; lo=None; lc=False
    for i in canonical(a):
        if i.lo is not None:
            out.append(Interval(lo,i.lo,lc,not i.lc))
        if i.hi is None: return tuple(out)
        lo,lc=i.hi,not i.hc
    out.append(Interval(lo,None,lc,False))
    return tuple(out)

def parse(text):
    if not isinstance(text,str) or len(text)>1024: raise ValueError("bounded input")
    t=text.strip().lower()
    if t in ("r","ℝ"): return (Interval(None,None),)
    if t in ("vacio","vacío","∅"): return ()
    def endpoint(s, infinity):
        s=s.strip()
        if s==infinity: return None
        if not re.fullmatch(r"[+-]?[0-9]{1,12}(?:/[0-9]{1,12})?",s): raise ValueError("rational endpoint required")
        return Fraction(s)
    parts=re.split(r"\s*(?:∪|union|unión)\s*",t)
    if len(parts)>16: raise ValueError("interval limit")
    out=[]
    for p in parts:
        m=re.fullmatch(r"([\[(])([^,]+),([^,]+)([\])])",p.strip())
        if not m: raise ValueError("interval syntax")
        l,a,b,r=m.groups()
        out.append(Interval(endpoint(a,"-inf"),endpoint(b,"inf"),l=="[",r=="]"))
    return canonical(out)

def verify(operation,left,right,answer):
    """Independent exact set comparison; malformed answers cannot pass."""
    try:
        a=parse(left)
        if operation=="complement": target=complement(a)
        elif operation=="equivalence": target=a
        elif operation=="union": target=canonical(a+parse(right))
        elif operation=="intersection": target=intersection(a,parse(right))
        else: return False
        return target==parse(answer)
    except (ValueError,ZeroDivisionError,TypeError):
        return False
