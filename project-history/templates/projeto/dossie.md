# Dossiê <projeto_id> — <operação>

> Modelo v0.1 · copie para a pasta do projeto (veja `README.md` §1). Apague as linhas em _itálico_ depois de preencher.
> Marcas: 🟢 confirmado · 🟡 proposta ou inferência · 🔴 lacuna.

## Cabeçalho

| Campo | Valor |
|---|---|
| id | _`<ORG>-P<nn>`, sequencial por organização_ |
| nome | _nome curto do projeto, em palavras do negócio_ |
| cliente / operação | _NoctusAI · One · cliente (no repositório, só o papel ou o código da org)_ |
| mercado | _imobiliário, interno, …_ |
| etapa atual | _E0–E12 e o status dela_ |
| patrocinador · decisor | _papéis, nunca nomes_ |
| produtos envolvidos | _só produtos ativos (`deploy/fleet/active-scope.txt`)_ |
| aberto em · go-live alvo | _datas dd/mm/aaaa_ |
| pasta | _caminho do dossiê e dos artefatos_ |
| links | _spec, registro de achados, roadmap, branches, cards do funil; enquanto a fonte não estiver no `dev`, caminho **e** branch (ou commit)_ |
| depende de · destrava | _outros projetos ou construções que este precisa, e os que ele libera_ |

## Etapas

_Status: não iniciada · em andamento · em andamento (retroativa) · saída aprovada · pulada (com motivo). Uma etapa só começa com a anterior em "saída aprovada" ou "pulada". "Falta para o portão": os itens do portão ainda não marcados._

| Etapa | Status | Data da saída | Quem aprovou | Artefatos (caminhos) | Falta para o portão |
|---|---|---|---|---|---|
| E0 Entrada e qualificação | | | | | |
| E1 Diagnóstico | | | | | |
| E2 Análise e números | | | | | |
| E3 Proposta e fechamento | | | | | |
| E4 Abertura | | | | | |
| E5 Descoberta e requisitos | | | | | |
| E6 Entidades, estados e eventos | | | | | |
| E7 Contrato | | | | | |
| E8 Desenho técnico | | | | | |
| E9 Construção | | | | | |
| E10 Testes e homologação | | | | | |
| E11 Go-live e adoção | | | | | |
| E12 Medição | | | | | |

## Decisões (só acréscimo)

_Uma linha por decisão. Revisão = linha nova que cita a anterior (`revê D-nn`). Fonte = arquivo, ata ou "owner disse em dd/mm", com marca: 🟢 decidido item a item; 🟡 repassado por outro agente ou aprovado em bloco, até o owner confirmar o item._

| # | Data | Decisão (a pergunta) | Escolhido | Quem | Fonte |
|---|---|---|---|---|---|
| D-01 | | | | | |

## Perguntas abertas

_Numeradas, com opções e a recomendação marcada. Respondida → vira decisão e a linha fica com "→ D-nn"._

| # | Pergunta | Opções (rec.) | Para quem | Bloqueia qual etapa | Status |
|---|---|---|---|---|---|
| Q-01 | | | | | |

## Registro de mudança

_Todo "ah, e também…" depois de E4. Detalhe no `mudanca-de-escopo.md` do pedido._

| # | Data | Pedido (resumo) | Trade-off escolhido (escopo menor · prazo maior · aditivo pago) | Decisão | Arquivo |
|---|---|---|---|---|---|
| M-01 | | | | | |

## Rastreio

_Do requisito até a métrica em produção. Uma linha por critério de aceite. `noctus.dev.ac_matrix` preenche CA → teste → commit; o dossiê completa as pontas. RNF entra com o número (até a tabela RNF existir no modelo de spec). Antes de E5 fechar, use linhas provisórias por fase (`RF-P<n>`, com o "pronto quando" como CA candidato) e troque-as pelos RF de E5._

| RF/RNF | Número (só RNF) | CA | Teste | Commit | Fatia em produção | Métrica (→ E5/E12) |
|---|---|---|---|---|---|---|
| RF-01 | — | CA-01 | | | | |
| RNF-01 | | CA-.. | | | | |

## Lições do piloto

_O que o modelo não tinha e fez falta ao preencher. Cada linha é uma correção proposta para `project-history/templates/projeto/`._

| # | Onde | O que faltou | Correção proposta |
|---|---|---|---|
| L-01 | | | |

---

## Portão do dossiê (confira a cada etapa fechada)

- [ ] a linha da etapa tem status, data, quem aprovou e o caminho do artefato
- [ ] toda decisão tomada na etapa está em "Decisões"
- [ ] toda dúvida sem resposta está em "Perguntas abertas", com para quem e o que bloqueia
- [ ] todo pedido novo está no "Registro de mudança" com trade-off
- [ ] nenhum dado pessoal nem nome de cliente no repositório
