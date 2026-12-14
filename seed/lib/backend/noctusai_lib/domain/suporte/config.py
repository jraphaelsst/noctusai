"""Suporte -- the owner's open decisions, each ONE constant (spec S1-S6; contract
`project-history/plans/suporte/CONTRACT-suporte-chamados.md`). Change the value here, nowhere else."""
from __future__ import annotations

from typing import Optional

#: S1 -- the response deadline shown to the customer ("respondemos em ate N dias uteis"); None = none shown.
PRAZO_RESPOSTA_EXIBIDO: Optional[str] = None
#: S2 -- notify EVERY platform admin when a ticket opens / the customer replies (True), or only the assignee.
NOTIFICAR_TODOS_ADMINS_PLATAFORMA = True
#: S3 -- months a ticket and its messages are kept (the purge job is a follow-up; the value is the policy).
RETENCAO_MESES = 13
#: S4 -- with no AI credit the bot is off but a ticket can still be opened. Opening a ticket never calls AI.
ABRIR_CHAMADO_SEM_CREDITO = True
#: S5 -- may an org admin reply / change state on a colleague's ticket (False = view only).
ADMIN_ORG_PODE_RESPONDER = False
#: Days after `resolvido` the author may still reopen the ticket.
PRAZO_REABERTURA_DIAS = 7

#: The feature tag the help chat stamps on `public.ai_usage` (so the org admin sees Suporte spend apart).
FEATURE_USO_IA = "suporte.chat"

TITULO_MIN, TITULO_MAX = 3, 200
DESCRICAO_MAX = 4000
MENSAGEM_MAX = 4000
COMENTARIO_AVALIACAO_MAX = 1000
LISTA_LIMITE_PADRAO, LISTA_LIMITE_MAX = 50, 200
