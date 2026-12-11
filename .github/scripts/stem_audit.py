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
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = os.environ["GITHUB_REPOSITORY"]
OWNER, NAME = REPO.split("/")
SELF_WORKFLOW = ".github/workflows/stem-audit.yml"
ISSUE_TITLE = "Auditoría STEM horaria"
BOT_LOGINS = {"github-actions[bot]"}
TGU = timezone(timedelta(hours=-6))


def gh(*args):
    out = subprocess.run(["gh", "api", *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"gh api {' '.join(args)}: {out.stderr.strip()}")
    txt = out.stdout.strip()
    return json.loads(txt) if txt else []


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


def pushes(start, end):
    """Empujes a ramas registrados por GitHub en la ventana (API de actividad, tiempo real)."""
    out = []
    for page in range(1, 11):
        acts = gh(f"repos/{REPO}/activity?time_period=week&per_page=100&page={page}")
        if not acts:
            break
        for a in acts:
            t = parse(a["timestamp"])
            if start <= t <= end and a["activity_type"] in ("push", "branch_creation", "force_push") \
                    and a["ref"].startswith("refs/heads/") and a["after"] != ZERO:
                out.append(a)
        if parse(acts[-1]["timestamp"]) < start:
            break
    return out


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
            got = gh(f"repos/{REPO}/compare/{p['before']}...{p['after']}").get("commits", [])
        for c in got:
            d = c["commit"]["committer"]["date"]
            bucket = commits if start <= parse(d) <= end else stale
            entry = bucket.setdefault(c["sha"], {"date": d, "branches": [],
                                                 "msg": c["commit"]["message"].splitlines()[0][:80]})
            if branch not in entry["branches"]:
                entry["branches"].append(branch)
        if p["activity_type"] == "force_push":
            stale.setdefault(p["after"], {"date": p["timestamp"], "branches": [branch],
                                          "msg": "FORCE-PUSH detectado"})

    runs_raw = gh(f"repos/{REPO}/actions/runs?created={s}..{e}&per_page=100").get("workflow_runs", [])
    runs = [r for r in runs_raw if r.get("path", "").split("@")[0] != SELF_WORKFLOW and r["event"] != "schedule"]
    merges = [p for p in gh(f"repos/{REPO}/pulls?state=closed&sort=updated&direction=desc&per_page=50")
              if p.get("merged_at") and start <= parse(p["merged_at"]) <= end]
    merge_shas = {p.get("merge_commit_sha") for p in merges}
    for r in runs:
        r["_new_sha"] = r["head_sha"] in commits or r["head_sha"] in merge_shas
        r["name"] = (r.get("name") or "").splitlines()[0][:70]

    comments = [c for c in gh(f"repos/{REPO}/issues/comments?since={s}&per_page=100")
                if parse(c["created_at"]) <= end and c["user"]["login"] not in BOT_LOGINS]
    comments += [c for c in gh(f"repos/{REPO}/pulls/comments?since={s}&per_page=100")
                 if parse(c["created_at"]) >= start and parse(c["created_at"]) <= end]

    runs_new = [r for r in runs if r["_new_sha"]]
    runs_old = [r for r in runs if not r["_new_sha"]]

    if commits or merges:
        verdict = "✅ EJECUCIÓN TÉCNICA VERIFICABLE"
    elif runs_old:
        verdict = "🟡 SOLO RE-EJECUCIÓN sobre SHA anteriores a la ventana (no cuenta como avance)"
    elif comments:
        verdict = "⚠️ SOLO TRAZABILIDAD: comentarios sin commits, runs ni integraciones"
    else:
        verdict = "⚪ SIN ACTIVIDAD"

    tg = lambda d: d.astimezone(TGU).strftime("%Y-%m-%d %H:%M")
    L = [f"### {verdict}",
         f"Ventana **{s} → {e}** UTC ({tg(start)} → {tg(end)} Tegucigalpa) · `{REPO}`",
         "",
         "| Commits nuevos | Runs sobre SHA nuevo | Re-ejecuciones sobre SHA previo | Integraciones | Comentarios |",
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
                     f"{r['status']}/{r['conclusion'] or '—'}")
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

    if os.environ.get("AUDIT_POST") == "1" and verdict != "⚪ SIN ACTIVIDAD":
        issues = gh(f"repos/{REPO}/issues?state=open&labels=auditoria-stem&per_page=10")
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
