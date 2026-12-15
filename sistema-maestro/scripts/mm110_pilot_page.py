"""Load one of the two trusted local pilot templates with the shared area renderer."""
from pathlib import Path

PILOT = Path(__file__).resolve().parents[1] / "pilot"
MARKER = "/* STEM_AREA_GRID */"

def render_pilot_page(name):
    if name in ("mm110_m4_f22.html", "mm110_m4_exam.html", "mm110_m2_f08.html", "mm110_m2_exam.html"):
        template=(PILOT/name).read_text(encoding="utf-8")
        script=(PILOT/"mm110_math_input.js").read_text(encoding="utf-8")
        if name in ("mm110_m2_f08.html", "mm110_m2_exam.html"):
            script+="\n"+(PILOT/"mm110_natural_input.js").read_text(encoding="utf-8")+"\n"+(PILOT/"mm110_natural_exclusions.js").read_text(encoding="utf-8")
        else:
            script+="\n"+(PILOT/"mm110_natural_sets.js").read_text(encoding="utf-8")+"\n"+(PILOT/"mm110_natural_factors.js").read_text(encoding="utf-8")
        marker="</body>"
        if template.count(marker)!=1 or "</script" in script.lower():
            raise ValueError("invalid trusted mathematical input template")
        return template.replace(marker,"<script>"+script+"</script>"+marker).encode("utf-8")
    def add_learner_graph(template):
        marker="/* LEARNER_GRAPH */"
        if marker not in template:
            return template
        script=(PILOT/"mm110_learner_graph.js").read_text(encoding="utf-8")
        if template.count(marker)!=1 or "</script" in script.lower():
            raise ValueError("invalid learner graph template")
        return template.replace(marker,script)
    if name=="mm110_m5.html":
        return add_learner_graph((PILOT/name).read_text(encoding="utf-8")).encode("utf-8")
    if name in ("mm110_m9.html","mm110_m9_exam.html"):
        template=(PILOT/name).read_text(encoding="utf-8")
        script=(PILOT/"mm110_m9_graph.js").read_text(encoding="utf-8")
        script+="\n"+(PILOT/"mm110_m9_log_input.js").read_text(encoding="utf-8")
        marker="/* M9_GRAPH_STIMULUS */"
        if template.count(marker)!=1 or "</script" in script.lower():raise ValueError("invalid M9 graph template")
        return add_learner_graph(template.replace(marker,script)).encode("utf-8")
    if name in ("mm110_m8.html","mm110_m8_exam.html"):
        template=(PILOT/name).read_text(encoding="utf-8")
        script=(PILOT/"mm110_m8_graph.js").read_text(encoding="utf-8")
        marker="/* M8_GRAPH_STIMULUS */"
        if template.count(marker)!=1 or "</script" in script.lower():raise ValueError("invalid M8 graph template")
        return add_learner_graph(template.replace(marker,script)).encode("utf-8")
    if name in ("mm110_m7.html","mm110_m7_exam.html"):
        template=(PILOT/name).read_text(encoding="utf-8")
        script=(PILOT/"mm110_m7_graph.js").read_text(encoding="utf-8")
        marker="/* M7_GRAPH_STIMULUS */"
        if template.count(marker)!=1 or "</script" in script.lower():raise ValueError("invalid M7 graph template")
        return add_learner_graph(template.replace(marker,script)).encode("utf-8")
    if name in ("mm110_m6.html","mm110_m6_exam.html"):
        template=(PILOT/name).read_text(encoding="utf-8")
        script=(PILOT/"mm110_m6_graph.js").read_text(encoding="utf-8")
        marker="/* M6_GRAPH_STIMULUS */"
        if template.count(marker)!=1 or "</script" in script.lower():raise ValueError("invalid M6 graph template")
        return add_learner_graph(template.replace(marker,script)).encode("utf-8")
    if name not in ("mm110_f01.html", "mm110_m1.html"):
        raise ValueError("unknown pilot")
    template = (PILOT / name).read_text(encoding="utf-8")
    script = (PILOT / "stem_area_grid.js").read_text(encoding="utf-8")
    if template.count(MARKER) != 1 or "</script" in script.lower():
        raise ValueError("invalid trusted area renderer template")
    template=template.replace(MARKER, script)
    if name=="mm110_f01.html":
        editor=(PILOT/"mm110_natural_input.js").read_text(encoding="utf-8")
        if template.count("</body>")!=1 or "</script" in editor.lower():
            raise ValueError("invalid trusted F01 mathematical input template")
        template=template.replace("</body>","<script>"+editor+"</script></body>")
    return template.encode("utf-8")
