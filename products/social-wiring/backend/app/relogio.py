"""The test-only BUSINESS clock: one seam for the processos and pre_venda services and the pre_venda intake job.

Both modules already take a `clock` constructor argument (due dates, "overdue", the lead's due-day rollover are all computed from it);
production never passes one. This module is where the deployed process may be given one, for the campo de provas only:

* `SW_TEST_CLOCK_OFFSET_FILE` unset  -> `relogio_do_ambiente()` is None -> the services build their own real clock, unchanged.
* set -> a file holding a number of SECONDS added to the real clock, read on every call (a test moves "now" by rewriting the file;
  time keeps flowing, so event order stays natural). A missing/empty file is the real clock; a garbled one raises (never silent).
* production refuses it: `exigir_relogio_seguro()` runs when `app.main` is imported and raises unless debug is on (`is_production`
  is `not debug`), so a stray variable in a deployed environment stops the boot instead of moving every due date.

It moves business time only. Token / assertion / session expiry read their own clocks (`time.time`, GoTrue) and are not wired here.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional

VAR = "SW_TEST_CLOCK_OFFSET_FILE"


def exigir_relogio_seguro(*, em_producao: bool) -> None:
    """Boot guard: a test clock must never be set where `is_production`."""
    if os.environ.get(VAR) and em_producao:
        raise RuntimeError(f"{VAR} is set but this is a production environment (debug off): refusing to start with a test clock")


def relogio_do_ambiente() -> Optional[Callable[[], datetime]]:
    """The override for `ProcessoServico` / `PreVendaServico` / `IntakeServico` (`clock=`), or None = their real clock."""
    caminho = os.environ.get(VAR)
    if not caminho:
        return None
    arquivo = Path(caminho)

    def agora() -> datetime:
        texto = arquivo.read_text().strip() if arquivo.exists() else ""
        return datetime.now(timezone.utc) + timedelta(seconds=float(texto) if texto else 0.0)

    return agora
