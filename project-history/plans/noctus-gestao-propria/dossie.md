# Dossiê NOC-P01 — Noctus gestão própria

> Primeiro piloto dos modelos de projeto (`project-history/templates/projeto/`, v0.1), conforme a recomendação §5 da metodologia: começar por um projeto interno, sem dado de cliente.
> Preenchido em 11/12/2026 pelo tech-lead (agente), a partir das fontes citadas. Produção não foi consultada.
> Marcas: 🟢 confirmado (arquivo citado ou "owner disse") · 🟡 proposta ou inferência · 🔴 lacuna.

## Cabeçalho

| Campo | Valor |
|---|---|
| id | `NOC-P01` 🟡 (primeiro id emitido; a numeração começa aqui) |
| nome | Noctus gestão própria: o Core inteiro vira o painel de controle da empresa |
| cliente / operação | NoctusAI (operação interna) |
| mercado | interno; o resultado é vendável como "sistema inteiro da empresa" (spec §1.3) 🟢 |
| etapa atual | **E5 em andamento**, com E6 começada em paralelo; E4 nunca foi fechada formalmente (ver Etapas) |
| patrocinador · decisor | owner · owner |
| usuários-chave | owner (hoje é o único executor de todos os processos de negócio, NOC-2026-030) 🟢 |
| produtos envolvidos | `core` (host do painel e dos setores) e `seed` (órgãos). Ativos em `deploy/fleet/active-scope.txt` 🟢 |
| aberto em · go-live alvo | 10/12/2026 (spec e auditoria) · 🔴 sem data alvo |
| pasta | `project-history/plans/noctus-gestao-propria/` |
| links | spec: `project-history/plans/noctus-gestao-propria/spec.md` (branch `origin/feat/noctus-self-management-spec`, commit `b587d2dac`) · achados: `project-history/consultoria/2026-12/registro-de-achados-noctus.md` (branch `origin/feat/noctus-audit-2026-12`, NOC-2026-001..041) · ciclos: `project-history/plans/modelo-de-negocio/auditoria-ciclos-produto.md` §2 e §5 (branch `origin/feat/business-model-v0`) · margem: `project-history/plans/modelo-de-negocio/cenarios-margem-ia.md` (mesma branch) |
| depende de · destrava | depende das construções 8 (eventos de assinatura e licença) e 10 (ponte "ganho" → assinatura) da `auditoria-ciclos-produto.md` §5, e da ponte `NOC-REMEDIATE[core-finance-billing-bridge]` · destrava o "painel da Noctus útil para gerir" (mesma §5) e prova os órgãos que a oferta "sistema inteiro da empresa" vende (spec §1.3) |

## Etapas

| Etapa | Status | Data da saída | Quem aprovou | Artefatos (caminhos) | Falta para o portão |
|---|---|---|---|---|---|
| E0 Entrada e qualificação | pulada | — | — | — | projeto interno (metodologia §1) |
| E1 Diagnóstico | pulada | — | — | — | idem; o papel do diagnóstico foi feito pela auditoria (E2) |
| E2 Análise e números | saída aprovada 🟡 | 10/12/2026 | consultor-de-erp (auditoria fase 1); aceite do owner não registrado | registro de achados NOC-2026-001..041; `auditoria-ciclos-produto.md` §2 | linha de base existe por achado; falta o bloco `volumes` (lacuna L3) |
| E3 Proposta e fechamento | pulada | — | — | — | projeto interno |
| E4 Abertura | **em andamento (retroativa)** | | | este dossiê, Cabeçalho e Decisões | termo `E4-abertura.md`: escopo dentro/fora assinado, linha de base escolhida (5 números abaixo), calendário com go-live alvo, riscos |
| E5 Descoberta e requisitos | **em andamento** | | | spec §2 (45 funções: 14 provadas, 24 parciais, 7 faltando), §5 (fases P0–P6 com "pronto quando") | RF/CA numerados por fase (`product-manager`); RNF com número; "o difícil" nomeado; conjunto rotulado; métrica de sucesso por fase (spec §6 encaminhou ao `product-manager`) |
| E6 Entidades, estados e eventos | **em andamento** | | | spec §2 (alocação, camadas L0–CP), §2.8 (3 peças novas), §3.3 (seams), §4 (variantes) | modelo E6: entidades, estados e eventos; ratificação do `architect` (spec §6) |
| E7 Contrato | não iniciada | | | | |
| E8 Desenho técnico | não iniciada (provável) 🟡 | | | | candidatos a "difícil": base histórica agregada (NOC-2026-039) e ponte cobrança → financeiro (dinheiro, EOA §4) |
| E9 Construção | não iniciada | | | | começa por P0 (a Noctus vira org) |
| E10 Testes e homologação | não iniciada | | | | |
| E11 Go-live e adoção | não iniciada | | | | |
| E12 Medição | não iniciada | | | | linha de base abaixo |

**Linha de base proposta para E4/E12** (todas do registro de achados, 10/12/2026, pelo código; produção não verificada) 🟢:

| Métrica | Valor | Fonte |
|---|---|---|
| telas que juntam custo × receita por produto e por cliente | 0 (números espalhados em 5 telas) | NOC-2026-032 |
| custos fixos de infraestrutura registrados | 0 | NOC-2026-033 |
| relatórios de caixa (receita recebida, não calculada) | 0 | NOC-2026-038 |
| projeções de KPI por produto no Core | 0 | NOC-2026-039 |
| erros de produção coletados automaticamente | 0 | NOC-2026-035 |

## Decisões (só acréscimo)

| # | Data | Decisão (a pergunta) | Escolhido | Quem | Fonte |
|---|---|---|---|---|---|
| D-01 | 10/12/2026 | Onde vive o painel de controle da Noctus? | **O Core inteiro vira o painel.** Não é módulo nem área dentro do Core; a tela inicial é o painel de números e as seções são os setores da empresa. Revê a §1.3 e a decisão 1 da §7 da spec. | owner | spec, "Correção do dono (10/12/2026)" 🟢 |
| D-02 | 10/12/2026 | Modelo de tenant | (b) a Noctus-empresa é uma org como qualquer cliente, usando os mesmos órgãos do seed; tudo que for feito para a Noctus é vendável. Sem `if org == noctus`. | owner (mantido na correção D-01) | spec §1.2 e "Correção do dono" 🟢 |
| D-03 | 10/12/2026 | A rota `/empresa/*` é o destino? | Não. `architect` e `product-designer` redesenham a navegação do Core em torno do painel. Lado público e do cliente no Core continuam. | owner | spec, "Correção do dono" 🟢 |
| D-04 | 10/12/2026 | Ordem do marketing | Marketing (P5) espera e é desenhado junto com o comercial, com o owner. | owner ("decisão da rodada 6") | spec §5 🟢 |
| D-05 | 11/12/2026 | Unidade da carteira de créditos | **Créditos por org**, não por produto (`credit_wallets.org_id` é a chave primária). | owner | brief do tech-lead 11/12; código citado em `cenarios-margem-ia.md` §6 item 1 🟢 |
| D-06 | 11/12/2026 | Com que chave de IA rodam os agentes? | **Chave da plataforma (NoctusAI).** O cliente não conecta conta de IA; carteira de cliente pagante nunca em `byok`. | owner | `modelo-de-negocio-v0.md`, "Adendo do owner (11/12/2026, noite)" 🟢 |
| D-07 | 11/12/2026 | Margem sobre o custo de IA | **Margem 0,5** (50% sobre o custo real), com **colchão de câmbio R$ 0,25/US$**: `credit_pricing` v3 em produção. | owner | brief do tech-lead 11/12 🟢; `cenarios-margem-ia.md` (margem 0,5). ⚠ o código tem `fx_buffer_brl` com padrão 0,10 (`products/core/backend/app/schemas/credits.py:49`); o valor 0,25 é da linha v3 em produção, não verificado nesta sessão |
| D-08 | 11/12/2026 | O diagnóstico do cliente é pago? | **Gratuito**; o cliente só paga se quiser a solução. | owner | `playbook-diagnostico-gratuito.md` §0 D1 🟢 |
| D-09 | 11/12/2026 | Metodologia de especificação | Aprovada: modelos agora, skill no segundo projeto (M1 a); primeiro piloto é um projeto interno da NoctusAI (M2 a) — este dossiê. | owner | brief do tech-lead 11/12; metodologia §5–§6 🟢 |
| D-10 | 11/12/2026 | Dossiê de cliente e evento `go_live` | Dossiê de cliente na pasta privada (M3 a); `go_live` entra no funil do Core (M4 a). | owner (aprovou as recomendações) | metodologia §6 🟡 (aprovação em bloco; confirmar M3 e M4 uma a uma) |

## Perguntas abertas

| # | Pergunta | Opções (rec.) | Para quem | Bloqueia | Status |
|---|---|---|---|---|---|
| Q-01 | A Noctus paga plano e créditos como um cliente? | a) sim, preço zero e uso medido **(rec.)** · b) isenta | owner | E5 (P1 margem), E6 | aberta (spec §7.2) |
| Q-02 | DRE antes do CNPJ | a) lançar como pessoa física/projeto, categoria "pré-CNPJ", reclassificar depois **(rec.)** · b) livro só no CNPJ | owner + `accountant` | P1 | aberta (spec §7.3; NOC-2026-008) |
| Q-03 | Prazo de guarda dos eventos crus | a) 13 meses **(rec.)** · b) 25 meses; agregados para sempre | owner | E6, RNF de retenção | aberta (spec §7.4) |
| Q-04 | Leads do site viram dado da org Noctus? | a) sim, o funil é da empresa, acesso restrito **(rec.)** · b) dado de plataforma | owner | P0, P2 | aberta (spec §7.5) |
| Q-05 | A ordem P0→P6 (com P4 jurídico e processos antes de P5 marketing) está confirmada? | a) sim **(rec.)** · b) outra ordem | owner | E4 calendário | aberta (spec §5, "ajuste que fiz na sua ordem") |
| Q-06 | Navegação do Core em torno do painel: quais setores na primeira tela e como convivem com o lado público e do cliente? | proposta do `architect` + `product-designer` | `architect`, `product-designer` | E6, E7 | aberta (D-03) |
| Q-07 | Órgão de registros (riscos, pendências OAB, achados, oportunidades): extensão de `decisions` por seam ou órgão novo? | a) extensão · b) órgão novo | `architect` | E6, P4 | aberta (spec §2.8) |
| Q-08 | Franquia de IA por produto (R$ 20 Assistant + R$ 50 SW) numa carteira única por org (D-05): o consumo de um produto pode gastar a franquia do outro? | a) aceitar saldo único **(rec. 🟡)** · b) separar a franquia por produto dentro da carteira | owner | P1 margem por produto | aberta (`cenarios-margem-ia.md` §6 item 1) |
| Q-09 | O valor de `fx_buffer_brl` em produção é 0,25 (v3)? | conferir a linha ativa de `credit_pricing` | tech-lead | D-07 (registro fiel) | aberta |
| Q-10 | O Sentry tem DSN em produção? | conferir | tech-lead | P3 saúde | aberta (spec "não verificado"; NOC-2026-035) |
| Q-11 | Qual é a data alvo do go-live de P0 e P1? | owner define | owner | E4 | aberta |
| Q-12 | Métrica de sucesso de cada fase (P0–P6), além do "pronto quando" | proposta do `product-manager` | `product-manager` | E5 | aberta (spec §6) |

## Registro de mudança

| # | Data | Pedido (resumo) | Trade-off escolhido | Decisão | Arquivo |
|---|---|---|---|---|---|
| M-01 | 10/12/2026 | Auditoria: o owner acrescentou o escopo F "Painel da Noctus" (NOC-2026-032..041) | não registrado (projeto interno, antes deste dossiê) | aceito; virou a base de P1, P3 e P6 | registro de achados §F |
| M-02 | 10/12/2026 | "O Core inteiro vira o painel" em vez de uma área `/empresa/*` | não registrado; efeito provável: prazo maior em E6/E7 (redesenho da navegação) 🟡 | aceito (D-01) | spec, "Correção do dono" |
| M-03 | 10/12/2026 | Marketing (P5) só depois de desenhado com o comercial | d) não entra agora | aceito (D-04) | spec §5 |

## Rastreio

Ainda não há RF/CA numerados (E5 aberta). Linhas provisórias, uma por fase da spec, com o "pronto quando" como critério de aceite candidato. Os ids são provisórios até o `product-manager` fechar E5.

| RF/RNF | Número (só RNF) | CA (candidato) | Teste | Commit | Fatia em produção | Métrica (→ E12) |
|---|---|---|---|---|---|---|
| RF-P0 a Noctus vira org real | — | funil e financeiro leem o mesmo org id; um teste falha se outro id for usado | 🔴 | | | — (habilita todas) |
| RF-P1 dinheiro | — | DRE do último mês bate com os extratos Stripe/Asaas e as faturas, diferença declarada; margem por org para todos os clientes ativos | 🔴 | | | relatórios de caixa: 0 → 1/mês; custos fixos registrados: 0 → todos |
| RF-P2 vendas e carteira | — | um caso real: proposta aceita gera contrato e recebíveis sem digitação | 🔴 | | | — 🔴 |
| RF-P3 saúde e base histórica | — | 30 dias de agregados por produto ativo | 🔴 | | | projeções de KPI: 0 → 1 por produto ativo; erros coletados: 0 → automático |
| RF-P4 processos e jurídico | — | 100% dos itens do markdown jurídico migrados (contagem antes = depois); todo prazo com lembrete | 🔴 | | | — 🔴 |
| RF-P5 marketing e comercial | — | definido no plano de marketing + comercial (D-04) | | | | |
| RF-P6 painel de KPIs | — | resumo diário e painel mostram os mesmos números da mesma fonte | 🔴 | | | telas custo × receita por produto: 0 → 1 |
| RNF-01 latência dos painéis | 🔴 sem número ("dentro do orçamento de latência") | páginas do admin leem só agregados | | | | p95 por página 🔴 |
| RNF-02 retenção dos eventos crus | 13 ou 25 meses (Q-03) | | | | | |
| RNF-03 reconciliação do DRE | 🔴 tolerância não definida ("diferença declarada") | | | | | |

---

## Portão do dossiê

- [x] linhas E0–E3 com motivo de "pulada"
- [ ] E4 fechada (falta o termo de abertura)
- [x] decisões tomadas até 11/12 registradas, com fonte
- [x] perguntas abertas com para quem e o que bloqueiam
- [x] pedidos de mudança registrados (sem trade-off formal, ver L-05)
- [x] nenhum dado pessoal; pessoas por papel

---

## Lições do piloto

O que o modelo não tinha e fez falta ao preencher. "Aplicada" = já corrigida nos modelos v0.1 deste diretório; "proposta" = espera decisão.

| # | Onde | O que faltou | Correção | Situação |
|---|---|---|---|---|
| L-01 | dossiê, Etapas | a tabela dizia o status, mas não **o que falta para fechar o portão**; num projeto com três etapas em andamento, isso é o que importa | coluna "Falta para o portão" | aplicada no `dossie.md` |
| L-02 | README §1 | o projeto já existia (spec e auditoria) quando o dossiê foi aberto; o modelo supunha começar do zero, e E5/E6 começaram antes de E4 fechar | passo "abertura retroativa": abrir o dossiê, marcar E4 como "em andamento (retroativa)", fechar E4 antes de E7 | aplicada no `README.md` |
| L-03 | dossiê, Cabeçalho | as fontes estão em branches que ainda não entraram no `dev`; um link sem branch não abre | o campo "links" pede caminho **e** branch (ou commit) enquanto não estiver no `dev` | aplicada no `dossie.md` |
| L-04 | dossiê, Decisões | decisões passadas pelo tech-lead "em nome do owner" e aprovações em bloco (M1–M4) não tinham como ser marcadas | coluna "Fonte" com marca 🟢/🟡; aprovação em bloco fica 🟡 até ser confirmada item a item | aplicada (a coluna já existia; a regra entrou no modelo) |
| L-05 | `mudanca-de-escopo.md` | em projeto interno não há aditivo pago nem cliente para assinar; as três mudanças do owner entraram sem trade-off | regra para projeto interno: as opções são a), b) e d); o owner é quem pede e quem decide; o trade-off continua obrigatório | aplicada no `mudanca-de-escopo.md` |
| L-06 | dossiê, Rastreio | sem RF/CA ainda, o rastreio ficava vazio; o "pronto quando" de cada fase era o melhor candidato | permitir linhas provisórias por fase (`RF-P<n>`), substituídas pelos RF de E5 | aplicada (instrução no `dossie.md`) |
| L-07 | E2 → E4 | a linha de base de projeto interno vem do registro de achados (um número por ficha), não de E2 de cliente; nenhum modelo dizia de onde tirar | E4 §3 aceita "ficha NOC-…" como fonte | aplicada no `E4-abertura.md` |
| L-08 | E5 (modelos existentes) | os RNF desta spec são adjetivos ("dentro do orçamento de latência", "diferença declarada"); sem a tabela RNF da lacuna L3, não há onde exigir o número | criar a tabela RNF no modelo de spec do `product-manager` e o bloco `volumes` em E2 | proposta (destino: README §5, L3) |
| L-09 | E4 | projeto interno com uma pessoa só: "usuário-chave por área" vira sempre o owner, e o portão "um usuário-chave por área" passa sem informar nada | em operação de uma pessoa, nomear também o agente que prepara cada área (ex.: `accountant` para dinheiro) | proposta |
| L-10 | dossiê | não havia lugar para "o que o projeto destrava em outros"; aqui, P0+P1 são o "painel útil" da `auditoria-ciclos-produto.md` §5 e dependem das construções 8 e 10 de lá | campo "depende de · destrava" no cabeçalho | aplicada no `dossie.md` |
