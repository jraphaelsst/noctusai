"""How the clinic hears about what a patient did: the bell of "Nós no Limiar" and a WhatsApp message (contract §8).

Neither says who the patient is or what she wrote: the bell names the kind of news and opens the right page, the WhatsApp
text is the same for everything. The message leaves from the clinic's own line to `NOSNOLIMIAR_NOTICE_PHONE`; without a
number, or with the line disconnected (its state today), the notice is recorded as failed with that reason.
"""
from __future__ import annotations

from typing import Any, Callable, Mapping, Optional
from uuid import UUID

from noctusai_lib.domain.client_portal import NoticeUndeliverable
from noctusai_lib.domain.notifications import operational_metadata, resolve_org_admin_user_ids, write_in_app
from noctusai_lib.integrations.whatsapp import LineWriteRefused, get_whatsapp_client
from noctusai_lib.integrations.whatsapp.client import WahaNumberNotOnWhatsApp
from noctusai_lib.primitives.tasks import run_coro_sync

PRODUCT = "nosnolimiar"
WHATSAPP_TEXT = "Há uma novidade no Nós no Limiar. Entre no sistema para ver."
_REQUESTS = "/pacientes/remarcacoes"
_READERS = "/configuracoes/leitura"
_ACCESS, _DIARY = "/pacientes/{client_id}?aba=acesso", "/pacientes/{client_id}?aba=anotacoes"
#: kind -> (title, message, page)
KINDS: dict[str, tuple[str, str, str]] = {
    "anotacao_concluida": ("Nova anotação", "Uma paciente concluiu uma anotação.", _DIARY),
    "anotacao_editada": ("Anotação alterada", "Uma paciente alterou uma anotação concluída.", _DIARY),
    "anotacao_apagada": ("Anotação apagada", "Uma paciente apagou uma anotação concluída.", _DIARY),
    "remarcacao_pedida": ("Pedido de remarcação", "Uma paciente pediu para remarcar uma sessão.", _REQUESTS),
    "remarcacao_respondida": ("Resposta sobre remarcação", "Uma paciente respondeu à sua proposta de horário.", _REQUESTS),
    "remarcacao_aceita": ("Remarcação aceita", "Uma paciente aceitou o horário proposto.", _REQUESTS),
    "remarcacao_cancelada": ("Pedido de remarcação cancelado", "Uma paciente desistiu de remarcar.", _REQUESTS),
    "conta_aguardando": ("Acesso para confirmar", "Uma conta foi criada pelo convite. Confirme se é mesmo a paciente.", _ACCESS),
    "perfil_alterado": ("Cadastro alterado", "Uma paciente atualizou os próprios dados.", _ACCESS),
    "leitura_autorizada": ("Leitura autorizada", "Alguém foi autorizado a ler as anotações das pacientes. Confira se está certo.", _READERS),
    "encerramento_pedido": ("Pedido de encerramento de conta", "Uma paciente pediu para encerrar a conta dela.", _ACCESS),
}


def bell_channel(get_core_client: Callable[[], Any]) -> Callable[[Mapping[str, Any]], None]:
    """In-app notice to the clinic's owners and admins."""

    def ring(row: Mapping[str, Any]) -> None:
        if row["kind"] not in KINDS:
            raise NoticeUndeliverable("tipo_desconhecido")
        title, message, page = KINDS[row["kind"]]
        core, org_id = get_core_client(), str(row["org_id"])
        users = resolve_org_admin_user_ids(core, org_id)
        if not users:
            raise NoticeUndeliverable("sem_destinatario")
        write_in_app(core, user_ids=users, kind=f"{PRODUCT}_{row['kind']}", title=title, message=message, org_id=org_id,
                     metadata=operational_metadata(produto=PRODUCT, link=page.format(client_id=row["client_id"])))

    return ring


def whatsapp_channel(
    connection_store: Callable[[], Any], phone: str, *, client_factory: Callable[..., Any] = get_whatsapp_client,
) -> Callable[[Mapping[str, Any]], None]:
    def send(row: Mapping[str, Any]) -> None:
        if not phone:
            raise NoticeUndeliverable("sem_numero")
        client = _line(connection_store(), UUID(str(row["org_id"])), client_factory)
        if client is None or (run_coro_sync(client.get_session) or {}).get("status") != "WORKING":
            raise NoticeUndeliverable("linha_desconectada")
        try:
            client.send_text_to_phone_sync(phone, WHATSAPP_TEXT)
        except WahaNumberNotOnWhatsApp as exc:
            raise NoticeUndeliverable("numero_sem_whatsapp") from exc
        except LineWriteRefused as exc:
            raise NoticeUndeliverable("linha_sem_envio") from exc

    return send


def _line(store: Any, org_id: UUID, client_factory: Callable[..., Any]) -> Optional[Any]:
    """The clinic's own line, or None when there is none switched on (never the fake client: no address, no line)."""
    record = next((r for r in store.list_connections(org_id=org_id) if r.app_enabled and r.base_url), None)
    full = record and store.get_connection(connection_id=record.id, org_id=org_id, decrypt=True)
    return client_factory(base_url=full.base_url, api_key=full.api_key, session=full.session_name) if full else None


__all__ = ["KINDS", "WHATSAPP_TEXT", "bell_channel", "whatsapp_channel"]
