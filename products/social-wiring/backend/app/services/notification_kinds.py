"""Every notification Social Wiring sends — declared, so core's "Notificações" page lists it and the owner can
switch it off (`noctusai_lib.domain.notification_catalog`).

Adding a send = adding a kind HERE in the same change. `NotificationService._dispatch` refuses an undeclared kind.
Texts are pt-BR and shown verbatim to the owner: say what arrives and exactly what triggers it.
"""
from __future__ import annotations

from noctusai_lib.domain.notification_catalog import AUDIENCIA_CLIENTE, NotificationKind, declare_kinds

PRODUCT = "social-wiring"

KINDS: tuple[NotificationKind, ...] = (
    NotificationKind(
        kind="upload",
        titulo="Vídeo publicado",
        descricao="Aviso de que um vídeo agendado foi publicado, com o link, para quem foi marcado no envio.",
        gatilho="Um envio (upload_jobs) termina com status publicado e tem destinatários marcados.",
        canais=("whatsapp", "email"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="lead",
        titulo="Novo lead de anúncio",
        descricao="Nome, telefone, formulário e campanha de um lead que acabou de chegar pelo Meta Ads.",
        gatilho="O webhook de leadgen do Meta grava um lead novo.",
        canais=("whatsapp", "email"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="conflito",
        titulo="Conflito de campo em lead",
        descricao="Um dado do lead chegou diferente do que já estava salvo; a mensagem mostra o valor antigo e o novo.",
        gatilho="A sincronização de um lead encontra um campo divergente que não sobrescreve sozinha.",
        canais=("whatsapp", "email"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="conflito_imovel",
        titulo="Conflito de campo em imóvel",
        descricao="Um dado do imóvel no Vista diverge do que está no Social Wiring; mostra os dois valores.",
        gatilho="A sincronização de imóveis com o Vista encontra um campo divergente.",
        canais=("whatsapp", "email"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="conflito_empresa",
        titulo="Conflito de campo em empresa",
        descricao="Um dado de empresa diverge entre a origem e o que está salvo; mostra os dois valores.",
        gatilho="A sincronização de empresas encontra um campo divergente.",
        canais=("whatsapp", "email"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="visita_feedback",
        titulo="Visita aconteceu?",
        descricao="Pergunta diária aos corretores do card (ou à lista da organização) se a visita marcada aconteceu.",
        gatilho="Rotina diária encontra roteiros com data de visita passada e sem resposta.",
        canais=("whatsapp", "email"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="vista_divergencias",
        titulo="Divergências com o Vista",
        descricao="Resumo das aprovações pendentes: valores confirmados pelo proprietário que divergem do Vista (o Vista "
                  "prevaleceu), com link para decidir. Vai para o usuário destino configurado em Imóveis → Divergências.",
        gatilho="Uma sincronização de imóveis abre aprovações novas (no máximo 4 resumos por hora).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="imoveis_delistados",
        titulo="Imóveis saíram do Vista",
        descricao="Lista os códigos que a sincronização marcou como fora do Vista, destacando os exclusivos e os "
                  "imóveis PAUSADOS no site à espera da sua decisão (restaurar ou confirmar que saíram). Nada é apagado.",
        gatilho="Uma sincronização de imóveis termina tendo delistado ou pausado 1 ou mais imóveis nesta execução — "
                "uma mensagem por execução, só com códigos novos.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="imoveis_novos_vista",
        titulo="Imóveis novos no Vista",
        descricao="Códigos que apareceram no Vista e foram criados do nosso lado (aviso informativo).",
        gatilho="Uma sincronização de imóveis encontra 1 ou mais códigos que não tínhamos — uma mensagem por execução.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="imoveis_sync_falhou",
        titulo="Sincronização de imóveis falhou",
        descricao="A sincronização com o Vista terminou com erro ou incompleta; mostra o motivo resumido.",
        gatilho="Uma execução de imoveis_sync termina com status diferente de ok (exceto listar_vazio) e a execução anterior "
                "não tinha esse mesmo status — avisa na mudança, não a cada 2h.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_youtube_vista_falhou",
        titulo="Vídeo do imóvel não chegou ao Vista",
        descricao="O link do vídeo do YouTube de um imóvel ficou salvo no NoctusAI, mas o Vista recusou a alteração; mostra o "
                  "código do imóvel e o motivo dado pelo Vista (ex.: imóvel não publicado, duplicidade de cadastro).",
        gatilho="O envio do vídeo do YouTube ao Vista falha de forma definitiva: o Vista recusou (4xx), o imóvel não está "
                "publicado, ou o Vista seguiu indisponível depois de todas as novas tentativas automáticas.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="imoveis_vista_listar_vazio",
        titulo="Vista não está listando imóveis",
        descricao="O Vista parou de responder à listagem; a atualização segue imóvel a imóvel e imóveis novos só "
                  "aparecem se a sonda de códigos os encontrar.",
        gatilho="Uma sincronização automática recebe a listagem vazia do Vista — no máximo 1 aviso a cada 24h.",
        canais=("whatsapp", "email", "in_app"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="julia_alerta",
        titulo="Alerta da Julia",
        descricao="A Julia sinalizou algo na conversa: lead insatisfeito, erro dela, pedido fora do escopo ou outra "
                  "deriva. Vai para o destino de relatórios da Julia, com o link da conversa.",
        gatilho="O agente emite a ação 'alerta' durante um turno com um lead.",
        canais=("whatsapp", "in_app"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="julia_opt_out",
        titulo="Lead pediu para parar de receber mensagens",
        descricao="Nome e telefone mascarados do lead, o motivo (as palavras do agente sobre por que o lead quis parar; se o "
                  "agente não deu, como foi detectado) e o trecho do pedido.",
        gatilho="O agente registra um opt-out do lead.",
        canais=("whatsapp", "in_app"),
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="julia_handoff",
        titulo="Relatório de passagem para humano",
        descricao="Resumo do lead quando a Julia passa a conversa para a equipe.",
        gatilho="A Julia faz handoff de uma conversa.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="julia_linha_desconectada",
        titulo="WhatsApp da Julia desconectado",
        descricao="Aviso de que o número de WhatsApp da linha caiu (o celular removeu o aparelho) e precisa de um novo QR; "
                  "diz se a Julia deixou de responder leads.",
        gatilho="A sessão do WhatsApp da linha passa a FAILED (ou STOPPED depois de funcionar). Um aviso por queda.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="julia_conclusao",
        titulo="Relatório de lead pronto",
        descricao="Resumo do lead (perfil, imóveis oferecidos, próximos passos) quando a Julia conclui a qualificação.",
        gatilho="O agente marca o lead como pronto (ação 'lead_pronto' com relatório).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    # Julia's "Vídeos Prontos" group intake (julia_videos_prontos_service): one kind per outcome, so the owner can
    # keep the problems on and switch the success notices off. Sent to the org's notification recipients.
    NotificationKind(
        kind="video_pronto_concluido",
        titulo="Vídeos do grupo publicados no YouTube",
        descricao="Código do imóvel e os links do YouTube de todos os vídeos de uma pasta enviada no grupo Vídeos "
                  "Prontos (indica se é vídeo normal ou Shorts); numa refação, quais vídeos antigos do imóvel ficaram "
                  "privados e os arquivos idênticos que não foram enviados de novo.",
        gatilho="Todos os vídeos da pasta postada no grupo foram enviados ao YouTube (também após a nova tentativa).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_pronto_parcial",
        titulo="Vídeos do grupo: parte falhou",
        descricao="Código do imóvel, os links dos vídeos que subiram e quantos falharam; diz se a Julia ainda vai "
                  "tentar de novo sozinha.",
        gatilho="Parte dos vídeos da pasta postada no grupo não subiu ao YouTube (1ª tentativa ou após a nova tentativa).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_pronto_falhou",
        titulo="Vídeos do grupo: envio falhou",
        descricao="Código do imóvel e o motivo resumido (pasta inacessível, imóvel fora do catálogo, YouTube "
                  "desconectado); diz se a Julia ainda vai tentar de novo sozinha.",
        gatilho="Nenhum vídeo da pasta postada no grupo subiu ao YouTube (1ª tentativa ou após a nova tentativa).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_pronto_sem_videos",
        titulo="Vídeos do grupo: pasta sem vídeos",
        descricao="Código do imóvel e o aviso de que a pasta do Drive não tem vídeos (ou não está compartilhada).",
        gatilho="A pasta postada no grupo Vídeos Prontos não trouxe nenhum vídeo aceito.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_pronto_incompleto",
        titulo="Vídeos do grupo: faltou código ou link",
        descricao="O que chegou (só o código ou só o link da pasta) e que nada foi enviado ao YouTube.",
        gatilho="Uma postagem no grupo Vídeos Prontos ficou sem o par código + link depois da espera.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_pronto_ja_publicado",
        titulo="Vídeos do grupo: já publicados, nada novo",
        descricao="Código do imóvel e os links dos vídeos que já estavam no YouTube: todos os arquivos da pasta já "
                  "tinham sido publicados para esse imóvel, nada foi enviado de novo.",
        gatilho="Uma pasta postada no grupo Vídeos Prontos só tinha arquivos já publicados para o imóvel.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="video_pronto_corrigido",
        titulo="Vídeos do grupo: submissão corrigida",
        descricao="Código do imóvel, quais vídeos foram apagados do YouTube (ou só ficaram privados, e por quê -- por "
                  "exemplo a conexão do YouTube sem permissão para apagar) e o que aconteceu com o campo de vídeo do "
                  "imóvel (voltou ao vídeo anterior ou foi limpo).",
        gatilho="Uma submissão do grupo Vídeos Prontos com vídeos de outro imóvel foi corrigida (POST .../corrigir).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="julia_linha_nao_religou",
        titulo="WhatsApp da linha: não religou sozinho",
        descricao="A linha de WhatsApp caiu e a tentativa automática de religar (iniciar e reiniciar a sessão, nunca "
                  "desconectar) não funcionou; diz se é preciso escanear o QR code no celular. Chega por e-mail mesmo "
                  "com o WhatsApp fora.",
        gatilho="Depois de tentar religar a linha sozinha, ela continua fora (ou pede QR). Um aviso por queda, com "
                "lembrete a cada 6 h.",
        audiencia=AUDIENCIA_CLIENTE,
    ),
    NotificationKind(
        kind="orcamento_extracao",
        titulo="Leitura de documentos: orçamento mensal",
        descricao="Quanto do orçamento mensal de leitura de documentos já foi usado (valores em reais e o percentual) e, "
                  "ao chegar em 100%, o aviso de que as leituras pagas foram pausadas até o próximo mês ou até o limite subir.",
        gatilho="O gasto do mês com a leitura de documentos cruza 80%, 90%, 95% e 100% do limite da organização (um aviso "
                "por limiar por mês, só para o dono).",
        audiencia=AUDIENCIA_CLIENTE,
    ),
)

declare_kinds(PRODUCT, KINDS)

# The notifications agent's own tipos (`agenda.lembrete`, `tarefa.lembrete`, `demanda.*`) are declared by its catalog,
# which is DATA in `app.modules.notificacoes.catalogo`; importing it here keeps "every SW send is declared at import".
import app.modules.notificacoes.catalogo  # noqa: E402,F401
