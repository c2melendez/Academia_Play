"""Local teacher review launcher. Reuse the native MM110 server without changing gates."""
import argparse
import os
import sys
import webbrowser
from pathlib import Path

from mm110_course_http import Server


def default_db():
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return base / "AcademiaPlay" / "MM110-docente" / "mm110.sqlite"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=default_db())
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")
    db = args.db.expanduser().resolve()
    db.parent.mkdir(parents=True, exist_ok=True)
    try:
        with Server(("127.0.0.1", args.port), db) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"Revision docente local: {url}", flush=True)
            print(f"Progreso local: {db}", flush=True)
            print("Piloto sin certificacion institucional. Ctrl+C para cerrar.", flush=True)
            if not args.no_browser:
                try:
                    webbrowser.open(url)
                except Exception as error:
                    print(f"Abra la direccion manualmente: {error}", file=sys.stderr)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    except OSError as error:
        print(f"No se pudo iniciar el servidor local: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
