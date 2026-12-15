# Guia do Social Wiring NoctusAI

> Este guia é TODO o conhecimento do Assistente de ajuda do Social Wiring. Quando uma tela ou regra do produto muda, este arquivo muda no mesmo commit. O que não estiver aqui, o assistente diz que não está coberto e oferece abrir um chamado para a equipe NoctusAI.

## O que é o Social Wiring

É o produto de operação imobiliária da NoctusAI: reúne a criação de conteúdo para redes sociais, o relacionamento com leads e contatos, as campanhas, os processos de venda, a edição de fotos de imóveis e o atendimento por WhatsApp. Cada imobiliária é uma **organização** e só enxerga os próprios dados. As telas visíveis dependem do seu papel e da disponibilidade de cada página; uma página em desenvolvimento só aparece para quem a equipe liberou.

## Onde encontrar o quê

- **Dashboard** (`/`): visão geral da operação.
- **Criação de mídia** (`/media-creation`): pesquisa, cérebros (bases de conhecimento da sua marca), roteiros e headlines, biblioteca, carrosséis, esteira de produção e branding.
- **Contatos** (`/contatos`) e **Leads** (`/leads`): as pessoas e os interessados; a ficha de cada um reúne histórico e vínculos.
- **Campanhas** (`/campanhas`) e **E-mail marketing** (`/email-marketing`): disparos e acompanhamento.
- **Funil** (`/funil`) e **Processos de venda** (`/processos-venda`): o andamento comercial até o contrato.
- **Portal ROI** (`/portal-roi`): resultados por imóvel e por anúncio.
- **Edição de fotos** (`/edicao-fotos/...`): envio de lotes de fotos, guias de estilo, revisão e aprovação das imagens editadas.
- **Atendimento por blocos** e **Supervisão**: respostas guiadas e acompanhamento das conversas.
- **Conversas por linha de WhatsApp**: uma caixa de entrada por setor (jurídico, administrativo, marketing).
- **Planilha de leads e relatórios** (no Assistant, em Leads): o banco substitui a planilha "CONTROLE LEADS". O histórico dela pode ser importado (2025 e 2026 por padrão; primeiro mostra quantos leads entram, quantos se juntam a um lead que já chegou pelo Meta ou portal e quantos pedem revisão). Cada lead guarda o canal (por exemplo "Tráfego pago") e quem atendeu. Há relatório semanal (segunda às 07:00, da semana anterior) e mensal (dia 1, o fechamento do mês), enviados por WhatsApp para a equipe e por e-mail; vêm desligados e só o dono liga. Um relatório gerado fica congelado e não pode ser editado.
- **Contrato da venda** (no Assistant, na ficha do processo): cada venda pode ser ligada ao **atendimento** da mesma negociação, e "Gerar minuta" lê de lá o que a venda não tem (condições do negócio, matrícula, intermediação, imobiliária que assina, testemunhas e dados das partes). O sistema liga sozinho só quando há um único atendimento daquele lead sobre aquele imóvel; nos outros casos a equipe escolhe, e pode trocar ou tirar depois. Preço e forma de pagamento são sempre os da proposta aceita, e o que a equipe confirmou na venda vale para as partes; quando a venda e o atendimento dizem coisas diferentes, a tela mostra as duas. O contrato só sai com os dados e os documentos completos: os documentos pedidos até a etapa Contrato precisam estar no sistema, enviados na venda ou já guardados no atendimento ligado a ela (estes aparecem como "no card do atendimento" e não precisam ser enviados de novo). Só contam os documentos das pessoas desta venda: o de outro cliente do mesmo atendimento não conta, e se os dados confirmados de um lado não batem com o atendimento, os arquivos daquele lado precisam ser enviados na venda. Marcar como recebido sem o arquivo não basta; "não se aplica" e os opcionais não impedem. A mesma regra vale para um contrato feito fora do sistema e enviado como arquivo; corrigir o texto de uma versão que já existe continua livre.
- **Reengajamento da Julia** (`/julia/reengajamento`): réguas de follow-up para leads que pararam de responder. Cada tentativa tem uma espera em minutos, horas, dias ou "dia útil seguinte às…" (um horário do próximo dia útil), contada a partir da tentativa anterior ou da primeira mensagem, e o texto que a Julia envia.
- **Guia de documentos**: quais documentos cada tipo de negócio exige.
- **Meus chamados** (`/chamados`): os chamados que você abriu para a equipe NoctusAI. Administradores da organização veem também os dos colegas, só para consulta.

## Pedir ajuda a uma pessoa

Toque em "Abrir chamado" no balão de ajuda, descreva o que aconteceu e envie. Estados: Aberto, Em atendimento, Aguardando você, Resolvido e Fechado. Um chamado Aberto pode ser cancelado; um Resolvido pode ser reaberto em até 7 dias. Não há promessa de prazo de resposta.

## O que o assistente não faz

Não vê nem altera dados da organização, não promete preço, reembolso nem prazo, não dá orientação jurídica ou contábil e nunca pede senha ou cartão.
