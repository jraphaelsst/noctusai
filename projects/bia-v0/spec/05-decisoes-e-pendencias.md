# Bia v0 — decisões travadas e pendências

## 1. Decisões travadas (BD = Bia Decisão; texto escrito para este repositório)

| Id | Decisão | Efeito |
|---|---|---|
| BD-01 | Abrir a bolinha mostra sempre conversa vazia; a 1ª mensagem cria a conversa no servidor | AC-11, AC-12 |
| BD-02 | Cada conversa é um registro: nome editável, arquivamento, busca por nome, assunto de origem; continuar conversa antiga pela página (a bolinha só tem "ver conversas"); sem exclusão na v0 | AC-15..20 |
| BD-03 | Sem WhatsApp na v0; fase própria depois | escopo |
| BD-04 | Bia responde sobre todas as telas do assistant; lê dados só de Processos | AC-10 |
| BD-05 | Solto volta a anexar ao abrir outra tela de processo | AC-06 |
| BD-06 | Cartão de confirmação vale 15 min | AC-37 |
| BD-07 | Nota = `comentario_adicionado` visível só à equipe, marcada "registrado pela Bia a pedido de X" | AC-40, AC-41 |
| BD-08 | Lembrete é novo e avisa só dentro do assistant | AC-46 (ver P-01) |
| BD-09 | Só o dono aprova propostas; a usuária da equipe não as vê | AC-51 |
| BD-10 | Propostas não servem para avaliar desempenho de pessoas | AC-54 |
| BD-11 | Ritmo: resumo diário às 20:00 + consolidação semanal domingo 06:00 + aviso imediato para sinal forte | AC-56, AC-57 |
| BD-12 | Aviso imediato: **sem limite diário**, só ao dono; proteções contra manipulação (dedupe, anti-loop, tipagem) mantidas | AC-57 |
| BD-13 | Resposta em **streaming** já na v0, de ponta a ponta, inclusive entre chamadas de ferramenta | AC-24 |
| BD-14 | Teto de gasto **por agente**: US$ 20/mês para a Bia, separado do orçamento da Julia | AC-60 |
| BD-15 | Conversas da Bia não são apagadas pela retenção automática; só a pedido | AC-22 |
| BD-16 | Texto de fora é dado, nunca ordem; links nas respostas só da lista permitida (a mesma regra será aplicada à Julia em projeto próprio) | AC-29, AC-32 |
| BD-17 | A Bia é nova agente do canal `app`; a pasta antiga de agente de mesmo nome em produto dormente **não** é reaproveitada nem tocada | S7 |
| BD-18 | Meta de uso: ≥ 10 conversas por semana da usuária da equipe em 30 dias | `03` |
| BD-19 | O "corretor participante" de um processo é conta ativa da própria organização; ninguém de fora da organização acessa processos | contrato §4.3 |

## 2. Pendências (nada abaixo foi decidido por este slice)

| Id | Pendência | Quem decide | Impacto se ficar sem resposta |
|---|---|---|---|
| P-01 | **Lembrete (`propor_lembrete`) entra na v0?** O contrato o descreve por herdar do desenho de arquitetura e do spec de produto, mas o pedido de S0 listou só a nota. | tech-lead / dono | se fora: remover `propor_lembrete`, AC-46, §7.4 e o uso de timers (S9 encolhe) |
| P-02 | **Onde mora o registro das conversas:** desenho de arquitetura prevê reaproveitar `agents.conversations`; a análise de segurança sugere tabela do lado do assistant com defesa em profundidade. O contrato exige o mesmo resultado nas duas (dono em toda linha, predicado em todo método, REVOKE) e **assume agents como sistema de registro**. | architect (S6) | muda S6/S12, não o contrato externo |
| P-03 | **Teto de US$ 20/mês é menor que a estimativa** (cerca de US$ 40-45 com o modelo de nível médio no uso previsto). O contrato para em 429 ao atingir e avisa aos 80%. Confirmar: manter 20, subir, ou usar modelo menor no chat após passar na suíte de avaliação. | dono | a Bia pode parar no meio do mês |
| P-04 | **Compensação de transparência** (aviso escrito + propostas sobre processo + proibição de avaliar) é suficiente sem a usuária ver propostas? | assessor jurídico | portão de lançamento AC-69..71 |
| P-05 | **Prazo e base legal da guarda sem prazo**, e destino das conversas se a usuária sair; data de revisão da regra. | dono + assessor jurídico | portão de lançamento |
| P-06 | **Valor de `AVISO_RAJADA_POR_MIN`** (proposto 10) e se o dono quer, em algum momento, um disjuntor de segurança diário (a análise de segurança recomenda; a decisão atual é sem teto). | dono | volume de avisos |
| P-07 | **Lista inicial de hosts permitidos** nos links (além das rotas internas): apenas o site público da imobiliária? Quem revisa mensalmente? | dono / devops | links externos ficam todos como texto |
| P-08 | **Inclusão de `primeiro_nome`** na lista fechada de campos (necessário para "esse cara"); a orientação de privacidade a permite, mas é escolha de produto. | dono | AC-09 depende |
| P-09 | **Valores de ritmo por usuário** (`limite_ritmo`) e limite de turnos simultâneos. | tech-lead | rajadas de um usuário |
| P-10 | **Conjunto final de `TELA_TIPOS`**: a lista do contrato é derivada das rotas atuais; deve ser gerada da tabela de rotas na S14 para não derivar. | frontend (S14) | desvio entre rota e conhecimento de tela |
| P-11 | **Transporte do stream entre agents e BFF**: o contrato define rota nova `POST /api/channels/bia/turnos` (SSE) em vez de alterar a resposta JSON de `/api/channels/turns`. Confirmar na S7/S8. | architect | S7/S8 |
| P-12 | **Campos exatos do corpo do SW** em `comentario_adicionado` além de `texto` e `visibilidade`, e o formato do parâmetro `origem/confirmacao` ficam a confirmar na S13 (a rota genérica hoje aceita `texto`, `visibilidade` e `trilha` opcional). | SW (S13) | S13 |
| P-13 | **Dimensão e idempotência de `Idempotency-Key`** da rota de comandos do SW (se amarra ao corpo e ao usuário como a criação de processo) não foi verificada. | SW (S13) | AC-38 |
