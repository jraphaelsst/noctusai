"""Runs ONE tick of social-wiring's lead intake: the very coroutine the scheduler's `pre_venda_entrada` cron job runs every minute
(app/modules/pre_venda/scheduler.py `entrada`), against the stack's database, in the app's own environment. This is how the journeys
trigger intake promptly; ONE journey still waits on the real schedule."""
import asyncio
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
for p in (REPO / "products" / "social-wiring" / "backend", REPO / "seed" / "lib" / "backend", REPO / "seed" / "framework" / "backend"):
    sys.path.insert(0, str(p))
os.environ.setdefault("NOCTUS_SETTINGS_NO_ENV_FILE", "1")

from app.modules.pre_venda.scheduler import entrada  # noqa: E402

asyncio.run(entrada())
print("intake tick done")
