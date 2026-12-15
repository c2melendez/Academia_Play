"""Shared native M5-M9 formative visual projection, not an assessment endpoint."""
import html
import json
import re
from mm110_guided_bridges import ALL_GROUPS
from mm110_pilot_page import render_pilot_page

LAB_MODULES = {5: (29,35), 6: (36,43), 7: (44,51), 8: (52,59), 9: (60,67)}
TITLES = {5:"Geometría analítica",6:"Funciones",7:"Funciones polinómicas y racionales",
          8:"Composición e inversas",9:"Exponenciales y logaritmos"}


def adapt_visual_lab(source, m, family, *, teacher):
    """Reuse the original manipulation code in both teacher and live formative views."""
    if m not in LAB_MODULES or family not in {f"F{i:02}" for i in range(LAB_MODULES[m][0],LAB_MODULES[m][1]+1)}:
        raise ValueError("visual family")
    marker='location.pathname.split("-").pop().toUpperCase()'
    if source.count(marker)!=1 or source.count("<main>")!=1:
        raise ValueError("native visual template")
    page = source.replace(marker, json.dumps(family), 1)
    if teacher:
        page = re.sub(r'href="/(m[5-9]-f\d\d)"', r'href="\1.html"', page)
        page = re.sub(r'<a\b[^>]*href="/m[5-9]-exam"[^>]*>.*?</a>', '<span>Simulacro no disponible en vista docente</span>', page)
        page = page.replace('href="/puentes', 'href="puentes.html').replace('href="/puentes#"+family', 'href="puentes.html#"+family')
        page = page.replace('href="/"', 'href="index.html"')
        page = page.replace('<head>', '<head><meta name="robots" content="noindex,nofollow"><style>#controls,#question{display:none!important}</style>', 1)
        page = page.replace('<main>', '<main><p><a href="index.html">Volver a UNI</a> · <a href="vista-visual.html">Índice de revisión visual</a></p><p>Vista previa docente del laboratorio original. Sin progreso, exámenes ni servidor. Los gráficos se abren directamente para inspección.</p><button id="visual-review-open" type="button">Mostrar gráfico sin responder</button>', 1)
        status="Laboratorio original · vista docente"
        error="Solo laboratorio docente; evaluación no disponible"
    else:
        page = re.sub(r'href="/(m[5-9]-f\d\d)"', r'href="/laboratorio-visual/\1"', page)
        page = re.sub(r'<a\b[^>]*href="/m[5-9]-exam"[^>]*>.*?</a>', '<span>Simulacro no disponible en exploración formativa</span>', page)
        page = page.replace('href="/"', 'href="/#laboratorios"')
        page = page.replace('<head>', '<head><style>#controls,#question,#free-practice-notice,#progress,label[for="progress"]{display:none!important}</style>', 1)
        page = re.sub(r'<title>[^<]*</title>', '<title>UNI · Laboratorio visual '+family+'</title>',page,count=1)
        page = page.replace('id="bridge-link" href="/puentes"', 'id="bridge-link" href="/puentes#'+family+'"',1)
        group="geometria" if m==5 else "funciones"
        page = page.replace('<main>', '<main data-lab-authority="FORMATIVE_ONLY_NO_CREDIT"><p><a href="/#laboratorios">Volver a laboratorios UNI</a> · <a href="/laboratorio-visual/'+group+'">Elegir otro modelo</a></p><p>Laboratorio formativo de '+html.escape(family+' · '+ALL_GROUPS[family]["title"])+'. Manipula los controles, formula predicciones y compara las representaciones. Sin progreso ni evaluación. Los dibujos son modelos visuales; usa las tablas y expresiones para los valores exactos.</p><button id="visual-review-open" type="button">Mostrar modelo</button>', 1)
        status="Exploración libre · sin crédito de dominio"
        error="Solo laboratorio formativo; evaluación no disponible"
    pattern = r'action\(async\(\)=>\{await api\("session",\{\}\);await refresh\(\)\}\);'
    init = ('$("lab").hidden=false; $("status").textContent='+json.dumps(status,ensure_ascii=False)+';'
            '$("visual-review-open").onclick=()=>{$("manipulation").hidden=false;'
            + ('demo()' if m == 5 else 'draw()') + '};'
            '$("visual-review-open").click();')
    page,n = re.subn(pattern,lambda _:init,page)
    if n!=1:raise ValueError("native visual initialization")
    page,n = re.subn(r'async function api\(path,data\)\{[^\n]+\}',lambda _:'async function api(){throw Error('+json.dumps(error,ensure_ascii=False)+')}',page)
    if n!=1:raise ValueError("native API boundary")
    return page


def live_visual_index(group):
    modules=(5,) if group=="geometria" else (6,7,8,9) if group=="funciones" else ()
    if not modules:return None
    title=TITLES[5] if group=="geometria" else "Funciones"
    cards=[]
    for m in modules:
        lo,hi=LAB_MODULES[m]
        links="".join(f'<li><a href="/laboratorio-visual/m{m}-f{i:02}">F{i:02} · {html.escape(ALL_GROUPS[f"F{i:02}"]["title"])}</a></li>' for i in range(lo,hi+1))
        cards.append(f'<section><h2>M{m} · {html.escape(TITLES[m])}</h2><ul>{links}</ul></section>')
    return ('''<!doctype html><html lang="es-HN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>UNI · Laboratorio visual</title><style>body{font:1rem/1.6 system-ui;color:#142438;background:#f4f6fa;margin:0}main{max-width:52rem;margin:auto;padding:1rem}section{background:#fff;border:1px solid #bfcbd9;border-radius:.6rem;padding:1rem;margin:1rem 0}a{color:#174c7c}a:focus-visible{outline:3px solid #8e4200;outline-offset:2px}li{margin:.5rem 0;overflow-wrap:anywhere}</style></head><body><main data-lab-authority="FORMATIVE_ONLY_NO_CREDIT"><a href="/#laboratorios">Volver a laboratorios UNI</a><h1>Laboratorio general · '''+html.escape(title)+'''</h1><p>Reutiliza los modelos nativos del curso en exploración formativa independiente. Selecciona la competencia, modifica los controles, contrasta tu predicción y consulta la representación textual. No sustituye la evaluación ni acredita dominio.</p>'''+ "".join(cards)+"</main></body></html>").encode("utf8")


def live_visual_page(slug):
    if slug in ("geometria","funciones"):
        return live_visual_index(slug)
    match=re.fullmatch(r"m([5-9])-f(\d{2})",slug)
    if not match:return None
    m,i=map(int,match.groups());lo,hi=LAB_MODULES[m]
    if not lo<=i<=hi:return None
    source=render_pilot_page(f"mm110_m{m}.html").decode("utf8")
    return adapt_visual_lab(source,m,f"F{i:02}",teacher=False).encode("utf8")
