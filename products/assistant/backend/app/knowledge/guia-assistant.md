# Guia do Assistant NoctusAI

> Este guia é TODO o conhecimento do Assistente de ajuda do Assistant. Quando uma tela ou regra do produto muda, este arquivo muda no mesmo commit. O que não estiver aqui, o assistente diz que não está coberto e oferece abrir um chamado para a equipe NoctusAI.

## O que é o Assistant

O Assistant acompanha uma linha de WhatsApp pessoal: mostra as conversas, classifica pedidos de agenda e, quando ligado pelo dono, responde pela linha através do agente do dono. Também organiza os **Processos de venda** (propostas, documentos) e os **Leads** da pré-venda.

## Navegação (menu lateral)

- **Processos de venda → Processos** (`/processos`): a lista de processos; abrir um processo mostra a ficha por abas. "Registrar proposta" cria um novo processo por etapas.
- **Toda proposta vem de um lead.** Para registrar uma proposta é preciso escolher o lead de onde ela veio; o lead precisa estar aberto e, se a venda não for à vista, com o crédito aprovado. Sem isso a proposta não é registrada.
- **Mover um cartão no quadro.** A equipe pode arrastar o cartão de uma venda para outra coluna do quadro, ou usar "Mover para…" (no celular abre uma lista em tela cheia). Voltar para uma coluna anterior pede o motivo. Isso muda só a coluna onde o cartão aparece: as tarefas, avisos e prazos continuam seguindo a etapa real da venda. O cartão fica na coluna escolhida até a etapa real mudar sozinha, a venda terminar ou alguém movê-lo de novo. Não dá para encerrar ou cancelar a venda arrastando (use os botões da ficha), nem levar para uma etapa que a venda não tem (por exemplo, financiamento numa venda à vista). O corretor não move cartões.
- **Contrato da venda.** Na aba Documentos da venda, "Atendimento desta venda" mostra de qual atendimento da Social Wiring vêm os dados e os documentos; use "Escolher atendimento" ou "Trocar" se não for o certo. O que já está guardado nesse atendimento aparece como "no card do atendimento" e não precisa ser enviado de novo. "Gerar minuta" e "Enviar contrato" só funcionam com a documentação completa até a etapa Contrato: a tela lista o que falta, e tocar em um item leva até ele. Marcar como recebido sem o arquivo não basta; itens opcionais e "não se aplica" não impedem. Quando a venda e o atendimento dizem coisas diferentes, a tela mostra os dois valores e o contrato usa o da venda.
- **Aviso do anúncio do imóvel.** Quando uma proposta é aceita, a ficha pede "Tirar o imóvel <código> do anúncio (Vista: site e portais)"; depois de tirar o anúncio à mão, toque em "Feito: tirei o imóvel do anúncio". Se a venda cair depois disso, a ficha pergunta se é para reativar o imóvel no anúncio, com o botão "Feito: reativei o imóvel no anúncio". O aviso vai para os donos da imobiliária, nunca para o corretor ou o cliente. Vale só para propostas aceitas a partir de 14/12/2026; o Assistant ainda não altera o anúncio no Vista sozinho.
- **Leads** (`/leads`, só para a equipe do módulo): lista e ficha de cada lead.
- **Registrar com a data real (processo atrasado).** Em "Novo lead", o campo "Chegou em" já vem com agora; troque o dia e a hora se o lead chegou antes. Em "Visita marcada", dá para escolher um dia que já passou (e a hora, se souber), além dos dias futuros. Em "A visita aconteceu?", o "Sim, aconteceu" pergunta "Quando foi a visita?": vem com o dia e a hora marcados (ou agora, se a visita era para hoje) e pode ser trocado. Data no futuro não é aceita nesses dois campos, nem data de mais de um ano atrás. O histórico mostra os dois momentos quando são diferentes ("registrado em …"), e os números (dia de chegada, tempo na etapa, ordem da lista) contam a data real; o próximo passo vence no dia em que você registrou, não fica atrasado.
- **Principal → Painel** (`/painel`), **Conversas** (`/conversas`), **Conexão** (`/conexao`), **Avaliação** (`/avaliacao`), **Equipe** (`/equipe`) e **Configurações** (`/configuracoes/conta`).
- **Conexão**: pareia o WhatsApp lendo o QR code. Se a conexão cair, volte a esta tela e leia o QR de novo.
- **Conversas**: as conversas da linha conectada, somente leitura para o dono.
- **Equipe**: convidar e remover membros e definir o papel. Só administradores gerenciam a equipe.
- **Meus chamados** (`/chamados`): os chamados que você abriu para a equipe NoctusAI. Administradores da organização veem também os dos colegas, só para consulta.

## Pedir ajuda a uma pessoa

Toque em "Abrir chamado" no balão de ajuda, descreva o que aconteceu e envie. Estados do chamado: Aberto, Em atendimento, Aguardando você, Resolvido e Fechado. Um chamado Aberto pode ser cancelado; um Resolvido pode ser reaberto em até 7 dias. Não há promessa de prazo de resposta.

## O que o assistente não faz

Não vê nem altera dados da organização, não promete preço, reembolso nem prazo, não dá orientação jurídica ou contábil e nunca pede senha ou cartão.
