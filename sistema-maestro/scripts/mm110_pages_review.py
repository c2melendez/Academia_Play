"""Static formative teacher review. No DB, server, exam keys, or gate mutation."""
import argparse
import html
import json
import re
from pathlib import Path

from mm110_guided_bridges import ALL_GROUPS, exact, answer_text, build_review_hint

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/mm110"
PILOT = ROOT / "pilot"
TITLES = ["Fundamentos", "Polinomios", "Expresiones racionales y radicales",
          "Ecuaciones", "Inecuaciones", "Plano cartesiano", "Funciones",
          "Funciones polinómicas y racionales", "Composición e inversas",
          "Exponenciales y logaritmos"]
def result(expr):
    v = exact(expr)
    return {"value": answer_text(v), "kind": "interval" if isinstance(v, tuple) else "rational"}

def export(out, revision):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("exact Git revision required")
    out.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((DOCS / "MM110_MANIFEST.json").read_text(encoding="utf8"))
    modules = sorted(manifest["modules"], key=lambda m: int(m["module_id"][1:]))
    assert [m["module_id"] for m in modules] == [f"M{i}" for i in range(10)]
    objectives = {o["objective_id"]: o["description"] for o in manifest["objectives"]}
    assert len(objectives) == 67
    groups = []
    for family, g in ALL_GROUPS.items():
        assert g["objective"] in objectives and len(g["choices"]) == 3
        # Only formative material; no whole manifest, source dossiers, reserved
        # examination banks, user state, or server-side oracle code in artifact.
        entry = dict(family=family, title=g["title"], objective=g["objective"],
                     stimulus=g["stimulus"], organizer=g["organizer"],
                     prediction=dict(prompt=g["prediction"]["prompt"], **result(g["prediction"]["expr"])),
                     rows=[dict(label=r["label"], **result(r["expr"])) for r in g["rows"]],
                     choices=g["choices"], explanation=g["explanation"],
                     withdrawal=dict(prompt=g["withdrawal"]["prompt"], feedback=g["withdrawal"].get("feedback", g["explanation"]),
                                     **result(g["withdrawal"]["expr"])),
                     hint=build_review_hint(family))
        for key in ("visual", "visual_spec"):
            if key in g:
                entry[key] = g[key]
        groups.append(entry)
    assert {g["family"] for g in groups if re.fullmatch(r"F[0-9]{2}", g["family"])} == {f"F{i:02}" for i in range(1,68)}
    assert len({g["family"] for g in groups}) == len(groups)
    (out / "review-data.json").write_text(json.dumps(groups, ensure_ascii=False, allow_nan=False), encoding="utf8")
    esc = html.escape
    cards = []
    for m, title in zip(modules, TITLES):
        links = []
        for objective in m["objective_ids"]:
            f = objective.split("-")[-1].upper()
            g = ALL_GROUPS[f]
            links.append(f'<li><a href="puentes.html#{esc(f)}">{esc(f)} · {esc(g["title"])}</a><p>{esc(objectives[objective])}</p></li>')
        cards.append(f'<section><h2>{esc(m["module_id"])} · {esc(title)}</h2><ul>{"".join(links)}</ul></section>')
    page = '''<!doctype html><html lang="es-HN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>UNI · MM-110 · Revisión docente</title>
<style>*{box-sizing:border-box}body{margin:0;background:#f4f6fa;color:#142438;font:1rem/1.55 system-ui,sans-serif}main{max-width:58rem;margin:auto;padding:1rem}section{background:white;border:1px solid #bfcbd9;border-radius:.6rem;padding:1rem;margin:1rem 0}a{color:#174c7c}a:focus-visible{outline:3px solid #8e4200;outline-offset:3px}li p{margin:.2rem 0 1rem}code{overflow-wrap:anywhere}</style></head><body><main><h1>Academia Play · UNI · MM-110</h1><p>Revisión docente pública, sin cuenta ni base de datos. No constituye certificación ni versión completa del motor de evaluación.</p><p>Explora los organizadores originales: predicción, construcción, justificación y transferencia. Las respuestas formativas de referencia se incluyen en la compilación y no son secretas. Los simulacros reservados, diagnóstico persistente y evaluación autónoma del servidor no se publican aquí.</p>'''
    page += f'<p>{len(modules)} módulos · {len(objectives)} familias · {len(groups)} puentes formativos.</p><p><a href="puentes.html">Abrir todos los puentes</a></p>' + "".join(cards)
    page += f'<footer>Revisión: <code>{revision}</code></footer></main></body></html>'
    (out / "index.html").write_text(page, encoding="utf8")
    template = (PILOT / "mm110_guided_bridges.html").read_text(encoding="utf8")
    template, n = re.subn(r'async function api\(path,data\)\{[^\n]+\}', 'async function api(path,data){return window.teacherReviewApi(path,data)}', template)
    assert n == 1, "native API boundary changed"
    template = template.replace('<head>', '<head><meta name="robots" content="noindex,nofollow">', 1)
    template = template.replace('<main><a href="/">', '<main><a href="index.html">', 1)
    template = template.replace('<h1>Descubrimiento guiado</h1>', '<h1>Descubrimiento guiado · revisión docente</h1><p>Sin servidor ni base de datos. Comparación de respuestas formativas de referencia; no es el oráculo de certificación. Los intervalos se comparan en la notación canónica indicada. No hay registro de dominio.</p><button type="button" id="teacher-reset">Reiniciar la revisión</button>')
    template = template.replace('Tu fase se conserva entre sesiones.', 'La fase solo se conserva en esta pestaña hasta recargar.')
    template = template.replace('Continúa en la ruta curricular para practicar y comprobar dominio.', 'Vuelve al índice para revisar otra competencia.')
    template = template.replace('Ir a la ruta de la competencia', 'Volver al índice docente')
    template = template.replace('</main><script>', '</main><script src="teacher-review.js"></script><script>', 1)
    assert 'src="teacher-review.js"' in template and "window.teacherReviewApi" in template
    (out / "puentes.html").write_text(template, encoding="utf8")
    (out / "teacher-review.js").write_bytes((PILOT / "mm110_teacher_review.js").read_bytes())
    (out / "revision-docente.txt").write_text(revision + "\n", encoding="ascii")
    (out / "robots.txt").write_text("User-agent: *\nDisallow: /\n", encoding="ascii")
    (out / ".nojekyll").touch()
    print(f"MM110_TEACHER_STATIC modules={len(modules)} families={len(objectives)} bridges={len(groups)} revision={revision}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--revision", required=True)
    a = p.parse_args()
    export(a.output, a.revision)
