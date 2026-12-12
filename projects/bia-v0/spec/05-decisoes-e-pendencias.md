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
| BD-08 | Lembrete é novo e avisa só dentro do assistant | AC-46 |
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
| BD-20 | **Lembretes entram na v0** (incondicional): são novos e avisam só dentro do assistant. Fecha P-01. | AC-46, contrato §4.4/§7.4 |
| BD-21 | **Teto da Bia US$ 20/mês: aviso ao dono aos 80%; aos 100% a Bia para até o mês virar.** Fecha P-03. | AC-60, contrato §8.4 |
| BD-22 | **Quem sai da organização:** acesso à Bia termina no dia da saída; as conversas são mantidas e visíveis só ao dono. O prazo final de guarda segue pendente com o assessor jurídico (P-05 reduzida a isso). | AC-72, contrato §8.2 |
| BD-23 | **Links permitidos:** telas internas do assistant e o site `oneconsultoriaimobiliaria.com.br`; todo outro link é removido. Fecha P-07. | AC-29, contrato §11.1 |
| BD-24 | **Primeiro nome do cliente pode ir ao modelo;** sobrenome, CPF/RG, telefone, e-mail, endereço e valores continuam fora. Fecha P-08. | AC-30, contrato §11.2 |
| BD-25 | **Aviso imediato sem teto diário** já decidido (BD-12); o agrupamento de rajadas fica como anti-loop. Fecha P-06 (o valor numérico do limiar de rajada é técnico e segue com a S9). | AC-57 |

## 2. Pendências

### 2.1 Fechadas pelo dono

| Pendência | Fechada por |
|---|---|
| P-01 lembrete na v0 | BD-20 |
| P-03 teto e aviso aos 80% | BD-21 |
| P-06 teto diário de avisos | BD-12 / BD-25 (sem teto; rajada agrupada) |
| P-07 lista de links | BD-23 |
| P-08 primeiro nome | BD-24 |

### 2.2 Abertas

| Id | Pendência | Quem decide | Impacto se ficar sem resposta |
|---|---|---|---|
| P-02 | **Onde mora o registro das conversas** (reaproveitar `agents.conversations` vs tabela do lado do assistant). O contrato exige o mesmo resultado nas duas (dono em toda linha, predicado em todo método, `REVOKE`) e assume agents. | S6 (técnica) | muda S6/S12, não a interface externa |
| P-04 | **Validação jurídica** de que a compensação de transparência (aviso escrito + propostas sobre processo + proibição de avaliar) basta sem a usuária ver propostas. Decisão do dono (propostas só do dono) mantida; **pendente com o advogado** antes de ligar. | assessor jurídico | portão de lançamento AC-69..71 |
| P-05 | **Prazo final de guarda** das conversas e base legal. Regra provisória: mantidas, só o dono vê após a saída da pessoa (BD-22). Prazo a confirmar com o advogado. | assessor jurídico + dono | portão de lançamento |
| P-09 | Valores de `limite_ritmo` por usuário, limite de turnos simultâneos e `AVISO_RAJADA_POR_MIN` (proposto 10). | S9/S12 (técnica) | rajadas |
| P-10 | Conjunto final de `TELA_TIPOS`, gerado da tabela de rotas na S14. | S14 (técnica) | deriva entre rota e conhecimento de tela |
| P-11 | Transporte do stream entre agents e BFF: rota nova `POST /api/channels/bia/turnos` (SSE) em vez de alterar `/api/channels/turns`. | S7/S8 (técnica) | S7/S8 |
| P-12 | Campos exatos do corpo do SW em `comentario_adicionado` além de `texto` e `visibilidade`, e formato de `origem`/`confirmacao`. | S13 (técnica) | S13 |
| P-13 | Se a `Idempotency-Key` da rota de comandos do SW amarra corpo e usuário (como a criação de processo). | S13 (técnica) | AC-38 |
