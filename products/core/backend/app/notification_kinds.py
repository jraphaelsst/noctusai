"""Every owner notification Core itself sends — declared, so the "Notificações" page lists it and the owner can switch it
off (`noctusai_lib.domain.notification_catalog`).

Adding a send = adding a kind HERE in the same change. Texts are pt-BR and shown verbatim to the owner: say what arrives and
exactly what triggers it. Imported by ``app/main.py`` at boot so the kinds register with the seed gate (seed ``app.py`` §3c).
"""
from __future__ import annotations

from noctusai_lib.domain.notification_catalog import AUDIENCIA_INTERNO, NotificationKind, declare_kinds

PRODUCT = "core"

KIND_SKILL_SCOUT_NOVO_SKILL = "skill_scout_novo_skill"
KIND_VIGIA_PLATAFORMA = "vigia_plataforma"

KINDS: tuple[NotificationKind, ...] = (
    NotificationKind(
        kind=KIND_SKILL_SCOUT_NOVO_SKILL,
        titulo="Skill nova encontrada pelo skill-scout",
        descricao="Aviso de que o skill-scout achou uma skill externa que pode servir à plataforma: nome, resumo de uma "
                  "linha e o link da fonte. Aviso interno da NoctusAI: só por e-mail, do remetente noreply da "
                  "plataforma — nunca por WhatsApp nem pelo sino.",
        gatilho="O skill-scout termina uma busca e recomenda uma skill nova (uma mensagem por skill recomendada).",
        canais=("email",),
        audiencia=AUDIENCIA_INTERNO,
    ),
    NotificationKind(
        kind=KIND_VIGIA_PLATAFORMA,
        titulo="Vigia da plataforma: rotina com falha",
        descricao="Aviso de que uma rotina da plataforma falhou ou deixou de rodar e não voltou sozinha depois de uma espera "
                  "de 15 minutos: qual rotina, de qual produto e desde quando. Aviso interno da NoctusAI: só por e-mail, ao "
                  "dono, do remetente noreply da plataforma — nunca por WhatsApp nem pelo sino. No máximo 5 por dia.",
        gatilho="O vigia da plataforma confirma, 15 minutos depois, que a falha continua (e só quando o dono ligou o envio).",
        canais=("email",),
        audiencia=AUDIENCIA_INTERNO,
    ),
)

declare_kinds(PRODUCT, KINDS)
