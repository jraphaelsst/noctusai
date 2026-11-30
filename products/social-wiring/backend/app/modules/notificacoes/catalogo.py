"""Every notification Social Wiring's NOTIFICATIONS AGENT (`notificacoes-sw`) sends to the org's staff -- as DATA.

Adding a tipo = adding it HERE (the scheduler refuses an unknown tipo). Each tipo is also a kind on core's owner catalog
(`agenda.lembrete` -> `agenda_lembrete`), so the platform owner can switch it off and every send lands on core's ledger.
Templates are pt-BR, one per channel, `{campo}` placeholders filled from the `contexto` the caller passes at scheduling
time -- a missing field fails the delivery named (`composicao:campo_ausente:<campo>`), never a half-filled message.
The agent (wave 3) may later compose instead of the template (`DelegatingComposer`); the template stays the fallback.
"""
from __future__ import annotations

from noctusai_lib.domain.notification_dispatch import CatalogoNotificacoes, Template, TipoNotificacao

PRODUCT = "social-wiring"
SENDER_AGENT_KEY = "notificacoes-sw"
SCHEMA = "social_wiring"

AGENDA_LEMBRETE = "agenda.lembrete"
TAREFA_LEMBRETE = "tarefa.lembrete"
DEMANDA_PRAZO_VENCENDO = "demanda.prazo_vencendo"
DEMANDA_ATRIBUIDA = "demanda.atribuida"

TIPOS: tuple[TipoNotificacao, ...] = (
    TipoNotificacao(
        tipo=AGENDA_LEMBRETE,
        titulo="Lembrete de compromisso da agenda",
        descricao="Lembra você de um compromisso da sua agenda (título e horário) pelo WhatsApp e/ou e-mail.",
        gatilho="O horário de lembrete escolhido no compromisso chega (ex.: 30 minutos antes do início).",
        canais_permitidos=("whatsapp", "email"),
        templates={
            "whatsapp": Template("*Lembrete da agenda*\n{titulo}\n{quando}"),
            "email": Template("Lembrete da sua agenda:\n\n{titulo}\n{quando}", assunto="Lembrete: {titulo}"),
        },
    ),
    TipoNotificacao(
        tipo=TAREFA_LEMBRETE,
        titulo="Lembrete de tarefa",
        descricao="Lembra você de uma tarefa com prazo (título e prazo) pelo WhatsApp e/ou e-mail.",
        gatilho="O horário de lembrete escolhido na tarefa chega.",
        canais_permitidos=("whatsapp", "email"),
        templates={
            "whatsapp": Template("*Lembrete de tarefa*\n{titulo}\nPrazo: {prazo}"),
            "email": Template("Lembrete de tarefa:\n\n{titulo}\nPrazo: {prazo}", assunto="Tarefa: {titulo}"),
        },
    ),
    # Placeholders: declared so the owner sees them, OFF by default until the demandas slice schedules them.
    TipoNotificacao(
        tipo=DEMANDA_PRAZO_VENCENDO,
        titulo="Prazo de demanda vencendo",
        descricao="Avisa que o prazo de uma demanda sob sua responsabilidade está perto de vencer.",
        gatilho="Uma demanda aberta atinge a antecedência configurada antes do prazo.",
        canais_permitidos=("whatsapp", "email"),
        templates={
            "whatsapp": Template("*Prazo vencendo*\n{titulo}\nPrazo: {prazo}"),
            "email": Template("O prazo desta demanda está vencendo:\n\n{titulo}\nPrazo: {prazo}",
                              assunto="Prazo vencendo: {titulo}"),
        },
        ativo_padrao=False,
    ),
    TipoNotificacao(
        tipo=DEMANDA_ATRIBUIDA,
        titulo="Demanda atribuída a você",
        descricao="Avisa que uma demanda foi atribuída a você, com quem atribuiu.",
        gatilho="Alguém atribui uma demanda a você.",
        canais_permitidos=("whatsapp", "email"),
        templates={
            "whatsapp": Template("*Nova demanda para você*\n{titulo}\nAtribuída por: {atribuido_por}"),
            "email": Template("Uma demanda foi atribuída a você:\n\n{titulo}\nAtribuída por: {atribuido_por}",
                              assunto="Nova demanda: {titulo}"),
        },
        ativo_padrao=False,
    ),
)

CATALOGO = CatalogoNotificacoes(PRODUCT, TIPOS)
# Declared at import (like `app.services.notification_kinds`), before the app's lifespan registers core's catalog.
CATALOGO.declarar_no_core()

__all__ = [
    "AGENDA_LEMBRETE", "CATALOGO", "DEMANDA_ATRIBUIDA", "DEMANDA_PRAZO_VENCENDO", "PRODUCT", "SCHEMA", "SENDER_AGENT_KEY",
    "TAREFA_LEMBRETE", "TIPOS",
]
