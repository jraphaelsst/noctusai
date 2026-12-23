"""Boot smoke for a freshly built product image — run INSIDE the image, before push.

Piped on stdin by `scripts/infra/build-and-push.sh` (`docker run -i --network none
... python - < image_boot_smoke.py`), with the product backend dir as the working
directory. Exit 0 ⇒ the image can import its app and answer `/api/health`.

WHY (2026-10-10 prod rollback). The core image crash-looped on boot:
`routers/transcriptions.py` uses `Form`/`File`, and core's requirements.txt lacked
`python-multipart`. FastAPI raises while REGISTERING such a route, i.e. at import.
Every gate (pytest, predeploy, CI) passed because they all run in the shared
venv, which carries the package transitively — only the image's OWN dependency
set is missing it. So the check has to run in the image itself.

Scope, deliberately: import + `GET /api/health` WITHOUT the lifespan (no
`with TestClient(...)`). Startup hooks reach for Redis/Supabase/schedulers that a
build runner does not have (`--network none`); those are covered by the deploy's
health probe + auto-rollback. This catches the class the shared venv hides:
a missing or broken runtime dependency, and an app that cannot be constructed.

An image may carry a SECOND web app (`app/<name>_main.py`, run by a companion container, e.g. nosnolimiar's
`portal_main`). Each entry found is smoked in its own process; a second app must also answer `/`, which proves that its
own bundle was baked (a missing bundle only shows on the first page request).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

MAIN = "app.main"

_ONE_ENTRY = """
import importlib, sys, traceback
sys.path.insert(0, ".")
entry, paths = sys.argv[1], sys.argv[2:]
try:
    from fastapi.testclient import TestClient
    client = TestClient(importlib.import_module(entry).app)
    answers = [(path, client.get(path)) for path in paths]
except BaseException:  # any failure to boot IS the finding
    traceback.print_exc()
    print(f"IMAGE BOOT SMOKE: FAILED — {entry}: the app does not import/construct in this image.", file=sys.stderr)
    sys.exit(1)
for path, response in answers:
    if response.status_code != 200:
        print(f"IMAGE BOOT SMOKE: FAILED — {entry}: GET {path} returned {response.status_code}: {response.text[:300]}",
              file=sys.stderr)
        sys.exit(1)
print(f"IMAGE BOOT SMOKE: ok — {entry} imported, {' '.join(paths)} 200 ({answers[0][1].text[:120]})")
"""


def entries() -> list[tuple[str, list[str]]]:
    second = sorted(p.stem for p in Path("app").glob("*_main.py"))
    return [(MAIN, ["/api/health"]), *((f"app.{name}", ["/api/health", "/"]) for name in second)]


def main() -> int:
    for entry, paths in entries():
        if subprocess.run([sys.executable, "-c", _ONE_ENTRY, entry, *paths]).returncode:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
