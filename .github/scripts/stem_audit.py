#!/usr/bin/env python3
"""Auditoría STEM horaria — independiente de lo que reporte el agente.

Cuenta, para una ventana [INICIO, FIN] en UTC, solo lo que GitHub registra:
  - commits nuevos (committer.date dentro de la ventana) en cualquier rama
  - runs de Actions creados en la ventana (excluye esta auditoría y los cron)
  - PR integrados (merged_at dentro de la ventana)
  - comentarios publicados en issues/PR (trazabilidad, no cuenta como trabajo)

Y calcula un veredicto mecánico. No modifica código, ramas ni PR.

Variables de entorno:
  GITHUB_REPOSITORY  owner/repo (lo pone Actions)
  AUDIT_SINCE/AUDIT_UNTIL  ISO-8601 UTC opcionales; si faltan, se usa la
                     última ventana cerrada de 60 min que termina en :55
  AUDIT_POST         "1" para comentar en el issue de auditoría
  GITHUB_STEP_SUMMARY  ruta del resumen del job (lo pone Actions)
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

REPO = os.environ["GITHUB_REPOSITORY"]
SELF_WORKFLOW = ".github/workflows/stem-audit.yml"
ISSUE_TITLE = "Auditoría STEM horaria"
BOT_LOGINS = {"github-actions[bot]"}
TGU = timezone(timedelta(hours=-6))
PASS = "✅ EJECUCIÓN TÉCNICA VERIFICABLE"
FAILED = "🔴 BLOQUEADO: CI fallido o interrumpido"
PENDING = "🟠 CAMBIO CON VALIDACIÓN PENDIENTE"
UNVERIFIED = "🟠 REVIEW: actividad sin CI satisfactorio verificable"
OLD_RUNS = "🟡 SOLO RUNS SOBRE SHA PREVIOS (no cuenta como avance)"
TRACE = "⚠️ SOLO TRAZABILIDAD: comentarios sin commits, runs ni integraciones"
IDLE = "⚪ SIN ACTIVIDAD"
FAILED_CONCLUSIONS = {"failure", "cancelled", "timed_out", "action_required",
                      "startup_failure", "stale"}


def gh_output(*args):
    out = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"gh api {' '.join(args)}: {out.stderr.strip()}")
    return out.stdout.strip()


def gh(*args):
    return json.loads(gh_output(*args))


def collection(path, key=None, *, count_key=None, identity="id", older_than=None):
    """Follow GitHub's next links and verify reported totals when available."""
    separator = "&" if "?" in path else "?"
    endpoint = f"{path}{separator}per_page=100"
    rows, totals = [], set()
    seen = set()
    while endpoint:
        if endpoint in seen:
            raise ValueError(f"Paginación circular para {path}")
        seen.add(endpoint)
        headers, separator, body = gh_output("--include", endpoint).partition("\n\n")
        if not separator:
            raise ValueError(f"Respuesta sin cabeceras y cuerpo para {path}")
        page = json.loads(body)
        items = page if key is None else page[key]
        if not isinstance(items, list):
            raise ValueError(f"Página inválida para {path}")
        rows.extend(items)
        if count_key is not None:
            totals.add(page[count_key])
        if older_than is not None and items and older_than(items[-1]):
            break
        link = next((line for line in headers.splitlines() if line.lower().startswith("link:")), "")
        target = re.search(r'<([^>]+)>;\s*rel="next"', link)
        if not target:
            break
        next_url = urlsplit(target[1])
        if (next_url.scheme, next_url.netloc) != ("https", "api.github.com"):
            raise ValueError(f"Enlace de paginación inesperado para {path}")
        endpoint = next_url.path.lstrip("/") + ("?" + next_url.query if next_url.query else "")
    if len({row[identity] for row in rows}) != len(rows) or (
        count_key is not None and totals != {len(rows)}
    ):
        raise ValueError(f"Inventario incompleto o duplicado para {path}")
    return rows


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def window():
    s, u = os.environ.get("AUDIT_SINCE"), os.environ.get("AUDIT_UNTIL")
    if s and u:
        return parse(s), parse(u)
    now = datetime.now(timezone.utc)
    end = now.replace(minute=55, second=0, microsecond=0)
    if end > now:
        end -= timedelta(hours=1)
    return end - timedelta(hours=1), end


ZERO = "0" * 40


def activity_timestamp(activity):
    return activity.get("timestamp") or activity["pushed_at"]


def pushes(start, end):
    """Empujes a ramas registrados por GitHub en la ventana (API de actividad, tiempo real)."""
    out = []
    for a in collection(f"repos/{REPO}/activity?direction=desc",
                        older_than=lambda row: parse(activity_timestamp(row)) < start):
        t = parse(activity_timestamp(a))
        if start <= t <= end and a["activity_type"] in ("push", "branch_creation", "force_push") \
                and a["ref"].startswith("refs/heads/") and a["after"] != ZERO:
            out.append(a)
    return out


def inside(value, start, end):
    return start <= parse(value) <= end


def comments_in_window(start, end):
    comments = []
    for endpoint in ("issues/comments", "pulls/comments"):
        comments.extend(
            c for c in collection(f"repos/{REPO}/{endpoint}?since={iso(start)}")
            if inside(c["created_at"], start, end) and c["user"]["login"] not in BOT_LOGINS
        )
    return comments


def ci_state(run, end):
    if run["run_attempt"] > 1:
        original = gh(f"repos/{REPO}/actions/runs/{run['id']}/attempts/1")
        if original["run_attempt"] != 1 or any(
            original[key] != run[key] for key in ("id", "head_sha", "created_at")
        ):
            raise ValueError(f"Identidad del primer intento inconsistente: run {run['id']}")
        run = original
    if run["status"] != "completed" or parse(run["updated_at"]) > end:
        return "pending"
    if run["conclusion"] in FAILED_CONCLUSIONS:
        return "failed"
    if run["conclusion"] != "success":
        return "unverified"
    jobs = collection(
        f"repos/{REPO}/actions/runs/{run['id']}/attempts/1/jobs",
        "jobs", count_key="total_count",
    )
    if any(j["run_id"] != run["id"] or j["run_attempt"] != 1 for j in jobs):
        raise ValueError(f"Jobs de otro run o intento: run {run['id']}")
    completed = [
        j for j in jobs if j["status"] == "completed"
        and j.get("started_at") and j.get("completed_at")
        and parse(run["created_at"]) <= parse(j["started_at"]) <= parse(j["completed_at"]) <= end
    ]
    if any(j["conclusion"] in FAILED_CONCLUSIONS for j in completed):
        return "failed"
    if any(j["conclusion"] == "success" for j in completed):
        return "success"
    return "unverified"


def window_verdict(shas, runs, comments, end):
    if not shas:
        return OLD_RUNS if runs else TRACE if comments else IDLE
    checked = {sha: [] for sha in shas}
    for run in runs:
        if run["head_sha"] in checked:
            checked[run["head_sha"]].append(ci_state(run, end))
    if any("failed" in states for states in checked.values()):
        return FAILED
    if any("pending" in states for states in checked.values()):
        return PENDING
    if all("success" in states for states in checked.values()):
        return PASS
    return UNVERIFIED


def main():
    start, end = window()
    s, e = iso(start), iso(end)

    # Commits llevados a GitHub en la ventana. Solo cuentan como nuevos los fechados
    # dentro de la ventana; los anteriores se listan aparte (empuje de trabajo viejo).
    commits, stale = {}, {}
    for p in pushes(start, end):
        branch = p["ref"][len("refs/heads/"):]
        if p["before"] == ZERO:
            got = [gh(f"repos/{REPO}/commits/{p['after']}")]
        else:
            got = collection(f"repos/{REPO}/compare/{p['before']}...{p['after']}",
                             "commits", count_key="total_commits", identity="sha")
        for c in got:
            d = c["commit"]["committer"]["date"]
            bucket = commits if start <= parse(d) <= end else stale
            entry = bucket.setdefault(c["sha"], {"date": d, "branches": [],
                                                 "msg": c["commit"]["message"].splitlines()[0][:80]})
            if branch not in entry["branches"]:
                entry["branches"].append(branch)
        if p["activity_type"] == "force_push":
            stale.setdefault(p["after"], {"date": activity_timestamp(p), "branches": [branch],
                                          "msg": "FORCE-PUSH detectado"})

    runs_raw = collection(f"repos/{REPO}/actions/runs?created={s}..{e}",
                          "workflow_runs", count_key="total_count")
    # A GitHub search cannot return more than 1,000 runs for one filter.
    if len(runs_raw) >= 1000:
        raise ValueError("Límite de búsqueda de Actions: acortar la ventana")
    runs = [r for r in runs_raw if inside(r["created_at"], start, end)
            and r.get("path", "").split("@")[0] != SELF_WORKFLOW and r["event"] != "schedule"]
    merges = [p for p in collection(f"repos/{REPO}/pulls?state=closed&sort=updated&direction=desc",
                                    older_than=lambda row: parse(row["updated_at"]) < start)
              if p.get("merged_at") and inside(p["merged_at"], start, end)]
    merge_shas = {p["merge_commit_sha"] for p in merges}
    new_shas = commits.keys() | merge_shas
    for r in runs:
        r["_new_sha"] = r["head_sha"] in new_shas
        r["name"] = (r.get("name") or "").splitlines()[0][:70]

    comments = comments_in_window(start, end)

    runs_new = [r for r in runs if r["_new_sha"]]
    runs_old = [r for r in runs if not r["_new_sha"]]

    verdict = window_verdict(new_shas, runs, comments, end)

    tg = lambda d: d.astimezone(TGU).strftime("%Y-%m-%d %H:%M")
    L = [f"### {verdict}",
         f"Ventana **{s} → {e}** UTC ({tg(start)} → {tg(end)} Tegucigalpa) · `{REPO}`",
         "",
         "| Commits nuevos | Runs sobre SHA nuevo | Runs sobre SHA previo | Integraciones | Comentarios |",
         "|---|---|---|---|---|",
         f"| {len(commits)} | {len(runs_new)} | {len(runs_old)} | {len(merges)} | {len(comments)} |",
         ""]
    if commits:
        L.append("**Commits**")
        for sha, c in sorted(commits.items(), key=lambda kv: kv[1]["date"]):
            L.append(f"- `{sha[:7]}` {c['date']} · {', '.join(c['branches'][:3])} · {c['msg']}")
    if stale:
        L.append("**Empujados en la ventana pero fechados antes (no cuentan)**")
        for sha, c in sorted(stale.items(), key=lambda kv: kv[1]["date"]):
            L.append(f"- `{sha[:7]}` {c['date']} · {', '.join(c['branches'][:3])} · {c['msg']}")
    if runs:
        L.append("**Runs**")
        for r in runs:
            tag = "SHA nuevo" if r["_new_sha"] else "SHA previo"
        L.append(f"- [{r['name']} #{r['id']}]({r['html_url']}) · {r['event']} · `{r['head_sha'][:7]}` ({tag}) · "
                 f"último intento {r['run_attempt']} · {r['status']}/{r['conclusion'] or '—'}")
    if any(r["run_attempt"] > 1 for r in runs_new):
        L.append("El veredicto usa el primer intento de los runs sobre SHA nuevos.")
    if merges:
        L.append("**Integraciones**")
        for p in merges:
            L.append(f"- [#{p['number']}]({p['html_url']}) {p['merged_at']} · {p['title'][:70]}")
    if comments:
        L.append("**Comentarios (trazabilidad)**")
        for c in comments:
            L.append(f"- {c['created_at']} · {c['user']['login']} · {c['html_url']}")
    L += ["", "_Generado por `.github/workflows/stem-audit.yml`. Solo cuenta lo que GitHub registra en la ventana; "
          "pruebas locales del agente y recibos anteriores no aparecen aquí por diseño._"]
    body = "\n".join(L)

    print(body)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(body + "\n")

    if os.environ.get("AUDIT_POST") == "1" and verdict != IDLE:
        issues = collection(f"repos/{REPO}/issues?state=open&labels=auditoria-stem")
        num = next((i["number"] for i in issues if i["title"] == ISSUE_TITLE), None)
        if num is None:
            subprocess.run(["gh", "label", "create", "auditoria-stem", "--color", "5319e7",
                            "--description", "Auditoría STEM horaria", "-R", REPO], capture_output=True)
            num = gh(f"repos/{REPO}/issues", "-X", "POST", "-f", f"title={ISSUE_TITLE}",
                     "-f", "labels[]=auditoria-stem",
                     "-f", "body=Registro horario de lo que GitHub acredita en cada ventana STEM. "
                           "Lo escribe un workflow; no lo edita el agente.")["number"]
        gh(f"repos/{REPO}/issues/{num}/comments", "-X", "POST", "-f", f"body={body}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # una auditoría que falla debe verse en rojo
        print(f"ERROR de auditoría: {exc}", file=sys.stderr)
        sys.exit(1)
