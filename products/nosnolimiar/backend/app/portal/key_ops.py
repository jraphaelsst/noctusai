"""The key of Entre Sessões, by hand: create it with its copies, check the copies, bring it back from them.

Run by the operator in a one-off container (the commands are in `projects/entre-sessoes/RELEASE.md`), never by the apps:
they mount the key read-only. No command prints key material. Needs migration 028 (the record of where each copy is).

    python -m app.portal.key_ops criar     --arquivo /chave/keys.json
    python -m app.portal.key_ops conferir  --arquivo /chave/keys.json
    python -m app.portal.key_ops recuperar --arquivo /chave/keys.json

The places of the copies come from NOCTUS_FIELD_CRYPTO_SHARE_DIR_A / _B / _OWNER_EXPORT_DIR (seed `share_stores_do_ambiente`).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, Sequence

from noctusai_lib.security.field_crypto import (
    ChavesMestras, Custodia, KeyStore, carregar_chaves_mestras, gerar_arquivo_chaves, gravar_arquivo_chaves, make_key_store,
    share_stores_do_ambiente,
)


class KeyOpsError(Exception):
    """Refused; the message is for the operator."""


def _must_not_exist(path: Path) -> None:
    if path.exists():
        raise KeyOpsError(f"{path} já existe. Nada foi alterado: trocar a chave no lugar tornaria ilegível tudo o que já foi escrito.")


def create(custody: Custodia, path: Path) -> dict:
    """The copies first and proved, the file last: a stop halfway leaves a key that `recuperar` can bring back."""
    _must_not_exist(path)
    if any(c.aposentada_em is None for c in custody.store.listar_custodias()):
        raise KeyOpsError("já existe uma chave com cópias registradas. Use `recuperar`: uma chave nova não abre os textos antigos.")
    value = gerar_arquivo_chaves()
    keys = ChavesMestras.from_value(value)
    custody.custodiar_pendentes(keys)
    gravar_arquivo_chaves(str(path), value)
    return check(custody, path)


def check(custody: Custodia, path: Path) -> dict:
    """The drill: every copy is where the record says, any two of them rebuild the key, and it is the key in use."""
    in_use = carregar_chaves_mestras(str(path))
    report = custody.verificar(in_use).resumo()
    same = False
    if report["ok"]:
        rebuilt, now = ChavesMestras.from_value(custody.recuperar_arquivo_chaves()), datetime.now(timezone.utc)
        same = all(rebuilt.segredo(role, version) == in_use.segredo(role, version)
                   for role in ("mk", "indice") for version in in_use.versoes(role, now))
    return {**report, "ok": report["ok"] and same, "igual_a_chave_em_uso": same}


def recover(custody: Custodia, path: Path) -> dict:
    _must_not_exist(path)
    gravar_arquivo_chaves(str(path), custody.recuperar_arquivo_chaves())
    return {"ok": True, "arquivo": str(path)}


COMMANDS = {"criar": create, "conferir": check, "recuperar": recover}


def _database() -> KeyStore:
    from app.dependencies import get_admin_client

    return make_key_store(client=get_admin_client())


def main(argv: Optional[Sequence[str]] = None, *, store: Callable[[], KeyStore] = _database, env: Optional[dict] = None) -> int:
    parser = argparse.ArgumentParser(prog="key_ops")
    parser.add_argument("comando", choices=sorted(COMMANDS))
    parser.add_argument("--arquivo", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = COMMANDS[args.comando](Custodia(store(), share_stores_do_ambiente(dict(os.environ) if env is None else env)), args.arquivo)
    except Exception as exc:  # noqa: BLE001 - the operator needs the reason, and a traceback could carry a value
        print(f"RECUSADO ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
