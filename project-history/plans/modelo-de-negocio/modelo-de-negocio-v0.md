# Modelo de negócio da NoctusAI — v0 (o modelo que a plataforma vai codificar)

> **Status:** rascunho para revisão do owner · escrito em 11/12/2026 · autor: agente `product-manager` (recomenda; quem decide é o owner).
> **Entrega:** critério 1 do plano de abertura do CNPJ ("modelo de negócio definido") e a entrada do critério 2 ("modelo codificado") — `project-history/plans/abertura-cnpj/plano-abertura-cnpj.md`, seção "Condição para abrir".
> **Como ler:** 🟢 confirmado (arquivo citado ou "owner disse") · 🟡 inferido (lido no código/README, não provado ao vivo, ou fonte de terceiros) · 🔴 lacuna (falta dado; o owner ou uma medição precisa responder). Nenhum número de preço está fixado: são faixas para o owner escolher.
> **Contagem de marcas:** 🟢 41 · 🟡 37 · 🔴 14.
> **Perguntas do owner:** `perguntas-para-o-owner.md` (mesma pasta).
> **Revisão 5 (11/12/2026):** escada da oferta em 4 degraus e a linha de receita **operação gerenciada** (§2.1, §2.2); detalhe em `operacao-gerenciada.md` e `piloto-one-operacao-gerenciada.md`. Marcas da revisão 5 fora da contagem acima.

---

## 0. Posicionamento (adendo do owner, 11/12/2026)

**A NoctusAI é uma produtora de sistemas de gestão de empresas, um por mercado.** A ideia que guia tudo: **"a empresa vira um produto"** — a empresa inteira (vendas, gestão, financeiro e impostos) passa a rodar dentro de um app, com agentes de IA fazendo parte do trabalho. 🟢 owner disse

Duas categorias de produto:

| Categoria | O que é | Hoje | Depois |
|---|---|---|---|
| **1. Gestão de empresas, um produto por mercado** | O sistema que roda a operação de uma empresa de um mercado | **Imobiliário:** Assistant (porta de entrada) → Social Wiring (operação completa) | Agências de marketing digital, clínicas de terapia (roadmap, não v0) |
| **2. Outros produtos digitais (não são gestão)** | Produtos vendidos a qualquer pessoa ou empresa, fora da gestão | — | Algo como o CoreStudio vendendo roteiros; chatbot de atendimento (roadmap, não v0) |

**O Core** é ao mesmo tempo a casca da plataforma (login, organização, cobrança, créditos) e o painel da própria NoctusAI como empresa — a NoctusAI é o primeiro cliente do seu próprio modelo. 🟢 owner disse

**Limite jurídico (não muda com o posicionamento):**
- O objeto social e os CNAEs continuam de **tecnologia/software** (principal 6203-1/00; ver plano do CNPJ, Parte B §1). Nunca "consultoria em gestão empresarial" (CNAE 7020-4/00, risco de registro no CRA). 🟢 `plano-abertura-cnpj.md` Parte B §1
- "Produtora de **sistemas** de gestão" descreve software; "consultoria de gestão" descreve serviço regulado. Na comunicação, a palavra que carrega o peso é **sistema/software**. A redação final da tagline vai ao `legal-advisor` (pergunta P18 do questionário).
- O diagnóstico só é vendido **dentro da implantação** (instalação e configuração do software), nunca sozinho. 🟢 owner disse

**O que a NoctusAI não vende:** "IA" como produto. Vende processo otimizado: **Diagnóstico → Implantação → Operação com agentes**. 🟢 owner disse

---

## 1. Problema e job

**Situação.** O dono de uma imobiliária pequena ou média opera com WhatsApp pessoal, planilhas, um CRM de anúncios (Vista, Jetimob, Kenlo) e muito trabalho manual entre lead, visita, proposta, documentos, certidões e contrato.
**Motivação.** Responder todo lead na hora, não perder venda por demora, e fechar o contrato sem retrabalho de papelada.
**Resultado esperado.** "Minha imobiliária roda num app só: os leads são atendidos sozinhos, eu vejo onde cada venda está e o contrato sai pronto." 🟡 inferido da operação da One (única prova) — a validar com 2–3 imobiliárias de fora antes de escalar.

**Prova hoje:** a One Consultoria (imobiliária do owner) é o único cliente e a única evidência de uso real. 🟢 owner disse

---

## 2. A oferta em uma tabela

| O que é vendido | Para quem | Como se compra | Como se cobra | Existe no código? |
|---|---|---|---|---|
| **Assinatura Assistant** | Corretor ou imobiliária pequena que quer o primeiro passo: WhatsApp atendido + leads + processos de venda | **No site, sozinho** (cadastro → plano → pagamento) | Mensal (anual opcional), recorrente no gateway | 🟢 assinatura self-service: `products/core/backend/app/services/billing_subscriptions.py` `start_checkout` · 🔴 o onboarding do WhatsApp não é self-service (§6.1) |
| **Assinatura Social Wiring (SW)** | Imobiliária que quer a operação inteira (Julia SDR, funil, contratos, certidões, imóveis) | No site, sozinho — **ou** vendida pelo owner junto com a implantação | Mensal (anual opcional), recorrente | 🟢 mesmo fluxo; 🟢 venda manual pelo admin: `billing_subscriptions.onboard_manual` |
| **Implantação** (diagnóstico incluso) | Quem assina SW (recomendado obrigatória — P4) ou Assistant (opcional) | Vendida pelo owner (proposta + contrato) | **Uma vez**, cobrança avulsa | 🔴 não existe cobrança avulsa de serviço (`plan_prices.billing_cycle` só aceita `monthly`/`yearly`: `products/core/backend/migrations/050_billing_gateways.sql:88`) |
| **Uso de IA** | Todo assinante | Franquia mensal incluída no plano + recarga pré-paga no app (recomendação, §5) | Créditos; recarga por Pix/boleto/cartão | 🟢 carteira, débito por uso, recarga e alertas: `products/core/backend/migrations/093_credit_wallets.sql`, `app/services/credits/` · 🔴 franquia mensal não existe |
| **Operação gerenciada** (revisão 5) | Imobiliária que quer a pré-venda funcionando sem operar o agente | Vendida pelo owner (SOW + SLA + DPA), depois de piloto medido | Mensal, fixo por faixa de volume ou SLA; IA inclusa até um teto | 🟡 piloto na One (`piloto-one-operacao-gerenciada.md`) · 🔴 sem cobrança com parte variável; sem evento de horas |
| **Suporte no app** (agente "Suporte" + ticket) | Todo assinante | Incluso | Incluso no plano | 🔴 não existe (há só o balão de ajuda do seed: `seed/lib/frontend/src/components/help-chat/HelpChatBubble.tsx`; nenhuma tabela de ticket) |

**Licença, não propriedade.** O software, as configurações e os prompts são da NoctusAI; o cliente recebe uma licença de uso enquanto a assinatura vale. Isso precisa estar nos termos de uso (`legal-advisor`). 🟢 owner disse

### 2.1 A escada da oferta (revisão 5)

| # | Degrau | O cliente compra | Cobrança | Estado |
|---|---|---|---|---|
| 1 | Assinatura self-serve | licença; o cliente opera | mensalidade + créditos de IA | 🟢 existe |
| 2 | Implantação | o sistema no ar | valor único | 🟢 vendida pelo owner · 🔴 cobrança avulsa (E-16) |
| 3 | **Operação gerenciada** | pré-venda funcionando: a NoctusAI opera, monitora, trata exceções, evolui em escopo fechado e relata | mensal por volume ou SLA | 🟡 piloto One, 2–3 meses (P29) |
| 4 | Por resultado (depois) | etapas medidas (lead qualificado, visita confirmada) | valor fixo por evento, com teto; **nunca % da venda** (risco CRECI) | 🔴 só com base medida + parecer OAB (P31) |

Cada degrau inclui o anterior; o self-serve continua bom sozinho. O diagnóstico gratuito termina num piloto medido e a proposta oferece o degrau que o número justifica (`playbook-diagnostico-gratuito.md` §0.1). SLA só sobre o que controlamos; o WhatsApp não oficial (WAHA) nunca entra em SLA. 🟡

### 2.2 Contas de receita (do `accountant`)

O plano de contas mínimo (`plano-abertura-cnpj.md`, Parte B) ganha duas contas:

| Conta | Nome | Reconhecimento |
|---|---|---|
| 3.1.4 | Operação gerenciada, fixo | mês de competência da mensalidade |
| 3.1.5 | Operação gerenciada, por resultado | mês em que o resultado ocorre e é medido; NFS-e após o aceite do relatório de medição |

As horas do owner na operação **não** são custo contábil (o pró-labore é despesa administrativa), mas são custo gerencial na planilha por org (`operacao-gerenciada.md` §7). Tributação igual à da assinatura (Anexo III com Fator R ≥ 28%); o pró-labore precisa acompanhar a receita extra. 🟢 parecer do `accountant`, 11/12/2026

**Fora da v0 (roadmap, sem trabalho agora):**
- Produto premium sob medida por empresa (ex.: `one.noctusai.com`), como upsell.
- White label para o mercado de massa, com um implantador que mapeia a operação do cliente.
- Outros nichos: agências de marketing digital (Orbity — dormente), clínicas de terapia (dormente), criação de conteúdo tipo CoreStudio, chatbot de atendimento.
- Produtos dormentes (Orbity, IgIg, Monica e os demais com `ativo=false`) recebem zero trabalho; só aparecem nesta linha.

---

## 3. O que cada plano inclui (do que existe hoje)

Produtos no catálogo: `assistant`, `social-wiring`, `agents` (hospeda os agentes) e `core` estão vivos em produção. 🟢 `deploy/fleet/build-scope.txt:32-37`
**Atenção:** o README do Assistant ainda diz `deploy_scope='dev'` (`products/assistant/README.md:12`), mas o build-scope gerado do catálogo já o lista como `live` — o README está desatualizado. 🟡

### 3.1 Assistant

| Recurso | Status | Evidência |
|---|---|---|
| Conectar a linha de WhatsApp por QR (parear, status, reiniciar) | **parcial** — funciona para uma linha já provisionada; cada número novo exige um container WAHA declarado e chaves no servidor (passo de ops) | 🟢 `products/assistant/frontend/src/pages/Conexao.tsx`; `README.md:16`; 🟢 "um WAHA por número" é um passo manual (`deploy/fleet/waha-instances.yml`, ferramenta `noctus.dev.waha_instance`) |
| Conversas: ler e responder o WhatsApp no app, pausar o agente por conversa, apagar dados de uma conversa (LGPD) | funciona | 🟢 `pages/Conversas.tsx`, `backend/app/services/inbox_mirror.py`, `services/conversa_apagar.py`; `README.md:47-61` |
| Resposta automática pelo agente (o assistente responde no WhatsApp) | **parcial** — desligada por padrão (`ASSISTANT_REPLY_ENABLED=false`); exige uma "concessão de plataforma" feita pelo admin no Agent Studio para cada organização | 🟢 `backend/app/live/resposta.py`, `services/agents_grant.py`; `README.md:96-126` |
| Classificar mensagens de agendamento (modo sombra) + tela de rotulagem | parcial — ferramenta de avaliação interna, não é recurso de cliente | 🟢 `backend/app/shadow/`, `pages/avaliacao/` |
| Conectar Google (agenda e Drive) | parcial — conecta e prova a conexão; o uso pelo agente não foi verificado | 🟢 `pages/GoogleTab.tsx`, `routers/google_router.py`; 🟡 uso |
| Leads (pré-venda): Minhas tarefas, Todos, Painel, Encerrados, ficha do lead | funciona — só depois que a organização publica uma configuração de pré-venda | 🟢 `pages/leads/*`, `routers/pre_venda_router.py`; `README.md:63-70` |
| Processos de venda: lista, ficha, novo, arquivar | funciona (MVP: sem exportar zip, sem painel de IA, sem checklist) | 🟢 `pages/processos/*`, `routers/processos_router.py`; `README.md:35-45`, `:182` |
| Configurações de leads e processos (responsáveis, motivos de encerramento) | funciona; "Modo implantação" não existe | 🟢 `pages/Configuracoes.tsx`; `README.md:132-141` |
| Equipe (convidar e gerenciar membros) | funciona (organ do seed) | 🟢 `pages/Equipe.tsx`, `pages/AcceptInvite.tsx` |
| Agente "Suporte" com ticket | não existe | 🔴 |
| Limite de usuários por plano | não existe na prática (o limite está no plano, mas o convite não o verifica) | 🟢 `products/core/backend/app/services/entitlements.py:43` só é chamado pelo endpoint de consulta, não pelo convite |

**Dependência escondida:** os módulos Leads e Processos do Assistant guardam os dados no backend do SW (o Assistant é uma porta, `README.md:37-44`). Um cliente só-Assistant usa o SW por baixo. 🟢 — consequência: o "Assistant leva ao SW" já é verdade na arquitetura; o upgrade não migra dados.

**Proposta de plano Assistant (v0):**
- Unidade de preço: **1 linha de WhatsApp** (recomendado; alternativa por usuário — P1).
- Inclui: 1 linha, até 3 usuários, Conversas, resposta automática do agente, Leads, Processos, Google, Suporte no app, franquia mensal de IA.
- Não inclui: Julia (SDR da empresa), contratos, certidões, imóveis, marketing.

### 3.2 Social Wiring

Status lido em `products/social-wiring/README.md` e na lista de módulos `backend/app/modules/`. **Nenhuma promessa do SW foi testada de ponta a ponta para esta spec** — o critério 3 do CNPJ exige esse teste. Por isso "funciona" aqui quer dizer "código e README descrevem uso real na One", marcado 🟡 até a prova.

| Recurso (módulo) | Status | Evidência |
|---|---|---|
| Julia, SDR no WhatsApp da empresa (o cérebro roda no produto `agents`) | funciona na One | 🟡 `README.md:3-10`, `:20`; `backend/app/routers/julia_*` |
| Leads, funil e cards (`leads`, `pipeline`, `card_hub`) | funciona na One | 🟡 `backend/app/modules/{leads,pipeline,card_hub}` |
| Pré-venda e Processos de venda (os mesmos que o Assistant usa) | funciona | 🟡 `modules/pre_venda`, `modules/processos` |
| Agenda + Tarefas | funciona | 🟡 `README.md:88` |
| Imóveis espelhados do Vista (`imovel_hub`), condomínios | **parcial** — depende de o cliente ter conta no Vista; cadastro manual existe | 🟡 `README.md:194`, `:100` |
| Geração de contrato (especificações, partes pela matrícula) | funciona na One | 🟡 `README.md:89`, `:97`, `:216` |
| Certidões (InfoSimples, custo por consulta R$ 0,24–0,28) | funciona; o custo cai na NoctusAI hoje | 🟢 preço lido nas respostas: `modules/certidoes/cost_ledger.py:11-15` |
| Matrículas, empresas, agentes financeiros | funciona | 🟡 `modules/{matriculas,empresas,agentes_financeiros}` |
| Permutas (matching de troca) | funciona | 🟡 `README.md:90` |
| Leads de portais + ROI, Meta Ads, Instagram, YouTube | funciona (leitura/relatórios) | 🟡 `modules/{portal_leads,meta_ads,instagram,youtube}` |
| Criação de mídia (CoreStudio), edição de fotos, ImobShotAI, transcrições | parcial — "biblioteca" usa fonte transitória até verificação da Meta | 🟡 `README.md:86`, `:248` |
| E-mail marketing, Mailchimp, n8n, notificações, supervisão | parcial / não verificado | 🟡 módulos existem |
| Custos por organização (tela) | funciona | 🟢 `frontend/src/pages/Custos.tsx`, `routers/custos_router.py` |
| Agente "Suporte" com ticket | não existe | 🔴 |
| Liberar módulos diferentes por plano | não existe | 🔴 nenhum produto lê `plans.features` (§6) |

**Proposta de plano SW (v0):**
- Unidade de preço: **imobiliária, com 5 usuários inclusos + usuário extra** (P6, P7).
- Inclui: tudo do Assistant + Julia + funil/cards + contratos + certidões + imóveis + permutas + portais/Meta/Instagram/YouTube + agenda + Suporte + franquia mensal de IA maior.
- Recomendação: **criação de mídia (CoreStudio) fica fora da v0** (P16) — é a categoria 2 do posicionamento e ainda é parcial.
- Recomendação: **v0 só para imobiliárias que usam Vista** (P17), porque os imóveis vêm do Vista.

---

## 4. Proposta de preço (faixas — o owner fixa os números)

### 4.1 Pesquisa de mercado (acesso em 11/12/2026)

| Concorrente | Preço citado | Usuários | Implantação | IA | Fonte · confiabilidade |
|---|---|---|---|---|---|
| Kenlo Imob — Prime / K / K² | R$ 317 / 627 / 1.497 por mês (mensal); R$ 247 / 497 / 1.197 (anual) | 2 / 7 / 15; extra R$ 57 | sob orçamento | LYA SDR vendida à parte, sem preço público | Hackceleration 2026 (blog comparativo) · 🟡 |
| Loft/CRM (antigo Vista) | R$ 129,90/mês 1 usuário; R$ 65/usuário (2–30) | — | não informado | — | Hackceleration 2026 · 🟡; GetApp cita R$ 179/usuário sem data · 🟡 |
| Jetimob — Essential a Corporate | sob consulta (G2, B2BStack) | 2 a 25 | sob consulta | 50–500 créditos de IA/mês por plano; Jet.ia SDR à parte | Hackceleration 2026; SoftwareWorld cita R$ 179/usuário sem data · 🟡 |
| Tecimob | R$ 129,90/mês (site + CRM, 1 usuário); +R$ 19,90/corretor | 1 + extras | R$ 499,90 avulso no mensal; grátis no anual | — | Hackceleration 2026; App Store confirma R$ 129,90 · 🟡 |
| Imobzi — Select / Prime / Infinite | R$ 1.190 / 1.490 / 2.090 mensal; R$ 990 / 1.290 / 1.790 anual | 3 / 7 / 15; extra R$ 59 | não informado | R$ 150 em créditos de IA no Select; 1–2 integrações de WhatsApp | Hackceleration 2026 · 🟡 |
| ImobiBrasil | a partir de R$ 74,99 | varia por plano | — | — | Capterra/B2BStack · 🟡 |
| "CRM + agente de IA no WhatsApp" de terceiros | R$ 197 e R$ 497/mês | — | — | agente SDR | páginas de cobrança Asaas de terceiros · 🟡 baixa |

**Leitura:** CRM imobiliário com site custa de R$ 75 a R$ 320/mês para 1–2 usuários; operação com equipe (7–15 usuários), de R$ 500 a R$ 2.100. Ninguém publica o preço do SDR de IA; ele é vendido à parte. Implantação costuma ser "sob orçamento" ou ~R$ 500 nos planos baratos. 🟡 (fontes de terceiros; confirmar 2 delas por cotação antes de publicar o preço)

### 4.2 Faixas propostas

| Item | Faixa | Recomendação inicial | Por quê |
|---|---|---|---|
| **Assistant** (por linha de WhatsApp, até 3 usuários) | R$ 97 – 197/mês | R$ 147 | Acima de um CRM básico (R$ 130) porque inclui o agente respondendo; abaixo dos "CRM + IA" de R$ 197–497 para ser a porta de entrada |
| **SW** (imobiliária, 5 usuários) | R$ 690 – 1.490/mês | R$ 990 | Na faixa Kenlo K / Imobzi Select–Prime, com SDR (Julia), contrato e certidões que eles vendem à parte ou não têm |
| Usuário extra SW | R$ 39 – 69/mês | R$ 59 | Alinhado a Kenlo (R$ 57) e Imobzi (R$ 59) |
| Anual | 0% – 17% de desconto | 2 meses grátis (~17%) | Caixa adiantado; prática comum (Kenlo, Imobzi) |
| **Implantação Assistant** (opcional) | R$ 300 – 1.200 | R$ 497 | 2–4 h de configuração; referência Tecimob R$ 499,90 |
| **Implantação SW** (diagnóstico incluso) | R$ 2.500 – 9.000 | R$ 4.000 | 12–30 h do owner: diagnóstico, funil, Julia, pré-venda, processos, Vista, importação. 🔴 o valor da hora do owner define a faixa |

### 4.3 Conta por plano (custos unitários)

Premissas: DAS 6% (Anexo III pelo Fator R; **15,5% se o Fator R falhar**) · gateway Asaas cartão 2,99% + R$ 0,49 (pior caso; Pix R$ 0,99–1,99) · IOF 3,5% sobre IA em dólar (já está na fórmula dos créditos). 🟢 `plano-abertura-cnpj.md` Parte B §2–4; 🟡 taxas do Asaas (confirmar na conta).
**Infraestrutura por cliente é 🔴:** o custo do servidor e do Supabase não está registrado no repositório. Os valores abaixo são cenários, não medidas. Cada linha de WhatsApp é um container WAHA próprio (memória no servidor) — é o custo que cresce por cliente.

| | Assistant a R$ 147 | SW a R$ 990 |
|---|---|---|
| (−) DAS 6% | 8,82 | 59,40 |
| (−) Gateway (cartão) | 4,89 | 30,09 |
| (−) Infra por cliente (cenário 🔴) | 25,00 | 80,00 |
| (−) Custo da franquia de IA incluída (cenário: franquia de R$ 20 / R$ 100 a preço de venda ⇒ ~45% disso em custo) | 9,00 | 45,00 |
| (−) Certidões (se repassadas por créditos, zero aqui) | — | 0 |
| **= Contribuição** | **≈ 99 (68%)** | **≈ 775 (78%)** |
| Se o DAS for 15,5% (sem Fator R) | ≈ 85 (58%) | ≈ 681 (69%) |

Fora da conta: tempo de suporte humano e o pró-labore. A implantação de R$ 4.000 deixa R$ 3.760 depois de DAS e Pix, e custa ~20 h do owner.

### 4.4 IA: o que "50% de margem" vira em preço

A fórmula já está codificada, com os números como dados versionados (`products/core/backend/app/services/credits/pricing.py:1-14`; tabela `credit_pricing`):

`preço R$ = custo US$ × (PTAX + R$ 0,10) × (1 + IOF) ÷ (1 − Simples − gateway) × (1 + margem)`

Exemplo com custo de **US$ 1,00**, PTAX 5,40 (🟡 suposta), IOF 3,5%, Simples 6%, gateway 3,99%:

| `margem` | Preço ao cliente | Sobra depois de IA, IOF, DAS e gateway | Margem bruta sobre o preço |
|---|---|---|---|
| 0,5 (= "50% sobre o custo") | R$ 9,48 | R$ 2,84 | ≈ 30% |
| **1,0 (hoje no banco)** | **R$ 12,65** | **R$ 5,70** | **≈ 45%** (50% sobre a receita líquida) |

- 🟢 O banco foi semeado com `margem = 1,0` em 29/10/2026 (`migrations/093_credit_wallets.sql:56-63`), e o plano do CNPJ lista "margem da IA ≥ 50%" como KPI (`plano-abertura-cnpj.md` §5).
- **CONFLITO a decidir (P9):** o owner disse "50% de margem sobre o custo" (= `margem 0,5`, ~30% de margem bruta), mas o código e o KPI usam ~50% de margem (= `margem 1,0`). A diferença é 33% no preço da IA. Recomendação: **ficar com 1,0** e reavaliar com dados no dia 60 (§5.4).
- Ajuste necessário: a tabela usa taxa de gateway 3,99% (Stripe); com o Asaas o certo é ~2,99%. Uma nova versão da tabela, sem mudar código. 🟢 `093_credit_wallets.sql:60`

---

## 5. Modelo de uso de IA

### 5.1 Opções

| Opção | Como funciona | A favor | Contra | Já existe |
|---|---|---|---|---|
| A. Só créditos pré-pagos | Cliente compra saldo; cada uso desconta | Zero inadimplência; caixa antes | Todo cliente precisa recarregar antes de usar; a IA para de surpresa; crédito não usado é passivo contábil até o consumo | 🟢 quase tudo: carteira, débito por minuto, recarga, alertas 50/80/100%, bloqueio no zero |
| B. Franquia incluída + excedente pós-pago | Plano traz X de IA; o que passar vem na próxima fatura | Simples de entender; a IA nunca para | Risco de calote no excedente; conta-surpresa; precisa de cobrança pós-paga | 🔴 cobrança de excedente não existe |
| **C. Franquia incluída + recarga pré-paga (recomendada)** | Cada mês pago credita a franquia do plano na carteira; se acabar, o cliente recarrega (ou liga a recarga automática) | "IA inclusa" responde ao medo de ser caro; sem risco de calote; reaproveita a carteira que existe; a maioria nunca recarrega | Precisa de regra para a franquia não acumular | 🟡 metade: o lançamento `grant` existe; a franquia por ciclo e o vencimento dela não |

**Recomendação: C.** A franquia faz parte da mensalidade (não é crédito vendido à parte, então não vira passivo além do mês), e só a recarga é crédito pré-pago, tratada como passivo até o consumo (`plano-abertura-cnpj.md` Parte B §3).

### 5.2 Regras da opção C

1. Pagamento confirmado da mensalidade ⇒ a franquia do plano entra na carteira, com a origem "franquia".
2. O consumo gasta primeiro a franquia, depois a recarga.
3. Na renovação, a franquia que sobrou do ciclo anterior expira (não acumula). A recarga não expira enquanto a assinatura estiver ativa (prazo após o cancelamento: P14 + `legal-advisor`, CDC).
4. Uma organização assinante **sempre tem carteira**. Hoje uma organização sem carteira usa IA de graça e ninguém cobra (`app/services/credits/debit.py:3-6`) — isso precisa acabar para clientes pagantes.

### 5.3 Como o cliente vê e o que acontece no zero

- **Mostrar em reais**, não em créditos: "R$ 37,20 de IA disponíveis este mês". O código já calcula os dois (`wallets.wallet_view`, 1 crédito = R$ 0,01) — a tela de uso existe: `products/core/frontend/src/pages/credits/CreditosUso.tsx`. 🟢 (P12)
- Mostrar o uso por produto e por recurso ("Julia: R$ 18,40 · resumos: R$ 2,10"). 🟢 os dados existem por produto e recurso (`ai_usage.product`, `feature`).
- Avisos em 50%, 80% e 100% para os donos e admins da organização. 🟢 `wallets.py:1-7`
- **No zero (recomendação):** só os recursos de IA param; o resto do app continua. Um agente que deixaria de responder passa a conversa para um humano e avisa o dono — nunca silêncio para o contato do cliente. Uma pequena tolerância (`overdraft_limit_credits`, já existe) evita cortar no meio de uma conversa. 🟢 hoje a chamada de IA é recusada antes do provedor com erro 402 (`seed/lib/backend/noctusai_lib/integrations/llm/budget.py:43-48`) · 🔴 a passagem para humano e o aviso visível não existem.
- Recarga automática no cartão: recomendada para o SW, opcional. 🔴 não existe.

### 5.4 O que medir para decidir a margem de novo (métricas da IA)

Todas saem de `public.ai_usage` (uma linha por chamada, com organização, produto, recurso, agente, modelo, custo em US$ e R$ na PTAX; `migrations/091_ai_usage.sql`) e de `public.credit_entries`. O relatório de margem já existe para o admin: `app/services/credits/reports.py` `margin_report`. 🟢

| Métrica | Definição | Para decidir o quê |
|---|---|---|
| Custo de IA por cliente/mês | soma de `cost_brl` + IOF por organização e mês; mostrar p50 e p90 | se a franquia cobre o cliente típico |
| Custo de IA por recurso | por `product` + `feature` + `agent_key` | qual recurso precisa de modelo mais barato ou preço próprio |
| Custo por unidade de trabalho | custo ÷ conversas atendidas (Julia, Assistant) e ÷ contratos gerados | preço por resultado no futuro |
| Margem realizada da IA | receita de créditos cobrados ÷ custo do provedor (com IOF) | ajustar `margem` |
| Uso da franquia | % da franquia usada por cliente no ciclo | tamanho da franquia por plano |
| Recargas | % de clientes que recarregam; valor médio | se a franquia está pequena ou se a IA virou fonte de receita |
| Eventos de saldo zero | quantos, quanto tempo parados | se o zero machuca o cliente |
| Cancelamento depois de recarga ou zero | churn em até 30 dias após esses eventos | se o preço da IA espanta |

**Regra de revisão proposta:** no dia 60 depois do primeiro cliente pagante de fora, o owner lê a tabela. Se o p90 do custo de IA passar de 25% da mensalidade, aumentar a franquia ou o preço do plano; se a margem realizada ficar acima de 50% e houver reclamação de preço, testar `margem 0,7`. 🟡 limites propostos, o owner decide.

**Atenção de medição:** os turnos da Julia e do assistente rodam no produto `agents`. A conta por produto precisa juntar o custo do `agents` ao produto que o cliente assinou (pelo `agent_key` ou pela origem). 🟡 não verifiquei como o `agents` grava `product` em `ai_usage` — a confirmar com o `architect`.

---

## 6. Direitos a codificar (critério 2)

A colocação de cada regra (qual órgão do seed ou do Core) é do `product-architect`. Aqui ficam as regras e as lacunas.

### 6.1 O que existe hoje

| Peça | Status | Evidência |
|---|---|---|
| Cadastro com plano escolhido → checkout (Stripe ou Asaas; Pix/boleto/cartão) | funciona (modo teste) | 🟢 `routers/auth.py:36-80`, `routers/billing.py:215`, `billing_subscriptions.start_checkout` |
| Estados da assinatura: incomplete, trial, active, past_due, grace, canceled, expired, com máquina de estados do seed | funciona | 🟢 `billing_subscriptions.py:38-51`, `:140-202` |
| Licença do produto liga em trial/active/past_due/grace e é revogada em canceled/expired | funciona | 🟢 `billing_subscriptions.py:49-50`, `:196-201` |
| Bloqueio do produto sem licença, em toda chamada autenticada (403 `org_sem_licenca`, tela `/sem-acesso`) | funciona, sem código por produto | 🟢 `KNOWLEDGE-BASE/CONTEXT/PATTERNS/backend/tenancy-license-gate.md:7-48` |
| Webhooks: pago, vencido, estornado, assinatura cancelada (Asaas e Stripe) | funciona | 🟢 `services/billing_webhooks.py` (eventos `PAYMENT_OVERDUE`, `PAYMENT_REFUNDED`, `SUBSCRIPTION_DELETED`, `invoice.payment_failed`…) |
| Rotinas de relógio: trial vencido → past_due → grace → expired; conciliação com o gateway | funciona, **desligada por padrão** | 🟢 `services/billing_automations.py:1-27` |
| Cancelar agora ou no fim do período | funciona | 🟢 `billing_subscriptions.cancel` |
| Venda manual pelo admin (trial, renovação manual) | funciona | 🟢 `onboard_manual`, `renew_manual`; rotas em `routers/billing_admin.py:313-350` |
| Planos e preços editáveis no admin | funciona | 🟢 `routers/billing_admin.py:97-183`, `pages/admin/AdminPlans.tsx` |
| Taxa do gateway registrada como custo por cobrança | funciona | 🟢 `billing_subscriptions.book_fee` |
| Carteira de IA, débito, recarga, bloqueio no zero | funciona | 🟢 §5 |

### 6.2 Regras (o que liga e desliga)

| # | Regra | Hoje |
|---|---|---|
| E-01 | Um plano libera **um ou mais produtos** (o SW libera SW + Assistant). | 🔴 um plano licencia um só produto (`plans.product_id`, `050_billing_gateways.sql:66`; `ensure_license`) |
| E-02 | Um plano libera **módulos** dentro do produto (ex.: Assistant não tem contratos; SW v0 sem criação de mídia). A navegação e a API respeitam o plano. | 🔴 `plans.features` existe mas nenhum produto o lê |
| E-03 | Limite de usuários do plano é checado no convite; o que passar é cobrado como usuário extra ou recusado com mensagem. | 🔴 `check_user_limit` existe e não é chamado no convite |
| E-04 | Limite de linhas de WhatsApp do plano (Assistant 1; SW conforme plano). | 🔴 não existe |
| E-05 | `incomplete` (checkout aberto, não pago): sem acesso ao produto; o app mostra "concluir pagamento". | 🟢 sem licença em `incomplete` |
| E-06 | `trial`: acesso completo pelo número de dias do plano, sem cartão (P3). | 🟡 trial existe só no Stripe; no Asaas `trial_days` vira 0 (`billing_subscriptions.py:310`) |
| E-07 | `active`: acesso completo + franquia de IA creditada a cada pagamento. | 🟡 acesso sim; franquia não (🔴) |
| E-08 | `past_due` (dias 1–7 após o vencimento, recomendado): acesso completo, faixa de aviso no app e e-mails com o link de pagamento. | 🟡 acesso completo sim; aviso no app não verificado |
| E-09 | `grace` (dias 8–15, recomendado): **só leitura e exportação**; agentes pausados com passagem para humano; link de pagamento em destaque. | 🔴 hoje `grace` mantém acesso completo (`LICENSED_STATUSES`) — não existe modo só leitura |
| E-10 | `canceled`/`expired`: licença revogada; login leva a `/sem-acesso` com "reativar assinatura"; dados guardados por N dias (P14) e depois apagados, com exportação antes. | 🟢 revogação · 🔴 caminho "reativar" e prazo de retenção |
| E-11 | Cancelamento pelo cliente, no app, com efeito no fim do período pago. | 🟢 `routers/billing.py:396` (`/cancel`) |
| E-12 | Organização assinante tem carteira de IA desde o primeiro pagamento. | 🔴 carteira só nasce por ação do admin ou compra (`ensure_wallet` só em `wallets.py`) |
| E-13 | Saldo de IA zerado: recursos de IA param, o resto continua, agente passa para humano, dono é avisado. | 🟡 bloqueio sim; passagem e aviso não |
| E-14 | A organização da NoctusAI (plataforma) tem tudo, sempre. | 🟢 `tenancy-license-gate.md:23-37` |
| E-15 | Organização de teste passa em todos os limites. | 🟢 `entitlements.py:34-40` |
| E-16 | Implantação é uma cobrança avulsa ligada à organização, com nota fiscal; não liga nem desliga acesso. | 🔴 cobrança avulsa de serviço não existe |
| E-17 | Uma NFS-e por cobrança paga (mensalidade, recarga, implantação); estorno cancela a nota. | 🔴 não está ligado (o seed tem um adaptador de NFS-e, `noctusai_lib/integrations/invoices/`, usado só pelo produto dormente commerce; o Asaas também emite) |
| E-18 | Custos de terceiros por uso (certidões InfoSimples) entram nos créditos com margem (P15). | 🔴 hoje vão só para `cost_ledger` (custo da NoctusAI), sem cobrança |

### 6.3 Lacunas além das regras

| Lacuna | Evidência |
|---|---|
| A consulta de direitos só enxerga assinaturas `active`: uma organização em trial, past_due ou grace aparece "sem plano" e com limite de usuários 0. | 🟢 `entitlements.py:21-31` (`.eq("status", "active")`) |
| Duas fontes de preço: o site lê as colunas antigas `price_monthly`/`price_yearly`, o checkout lê `plan_prices`. | 🟢 `routers/website_public.py:96-108` vs `routers/billing.py:167-204` |
| Planos antigos Free/Pro/Enterprise semeados sem produto; a página de preços promete "toda organização começa grátis". | 🟢 `migrations/001_noctusai_core.sql:463-468`; `pages/Pricing.tsx:13-14` · 🟡 estado vivo dos planos não conferido |
| Cadastro confirma o e-mail automaticamente (`email_confirm: True`): sem verificação de e-mail no self-service. | 🟢 `routers/auth.py:84-88` |
| Onboarding do Assistant não é self-service: o número de WhatsApp pede um container WAHA provisionado por ops e a concessão do agente feita pelo admin no Agent Studio. | 🟢 `products/assistant/README.md:119-126`; ferramenta `noctus.dev.waha_instance` |
| A configuração de pré-venda precisa ser publicada por organização antes de Leads funcionar. | 🟢 `products/social-wiring/README.md:86` |
| Pagamento está em modo teste e as rotinas de cobrança estão desligadas. | 🟢 `050_billing_gateways.sql:41` (padrões: automações OFF, gateways OFF, modo teste) |

---

## 7. O ciclo fechado por produto (jornada mínima de um cliente pagante)

Critérios de aceite numerados para os testes citarem. Camada de teste entre colchetes.

### 7.1 Assistant (self-service)

1. **Cadastro** — **AC-A01** Dado um visitante na página de preços, quando ele escolhe o plano Assistant, então vê o mesmo preço que será cobrado (uma única fonte de preço). [e2e]
2. **AC-A02** Dado um cadastro novo, quando o formulário é enviado, então a conta só fica utilizável depois de confirmar o e-mail. [e2e]
3. **Assinatura** — **AC-A03** Dada a conta confirmada, quando o pagamento por Pix, boleto ou cartão é confirmado pelo gateway, então em até 60 s a assinatura fica `active`, a licença do Assistant é concedida e a carteira recebe a franquia do plano. [contrato + e2e no sandbox]
4. **AC-A04** Dado um pagamento confirmado, quando a cobrança é liquidada, então existe uma NFS-e emitida para ela. [contrato no sandbox]
5. **Onboarding** — **AC-A05** Dado um assinante novo, quando ele abre "Conexão", então consegue parear o WhatsApp por QR sem intervenção do time NoctusAI; se o provisionamento for manual na v0, o app mostra o prazo prometido e o time é notificado na hora. [e2e · owner decide o prazo]
6. **AC-A06** Dado o WhatsApp pareado, quando um contato manda a primeira mensagem, então o agente responde (resposta automática ligada para o plano) e a conversa aparece em "Conversas". [e2e]
7. **Uso diário** — **AC-A07** Dado um assinante ativo, quando ele usa Leads e Processos, então cada tela mostra dados reais da organização e cria/edita/encerra seus próprios registros (sem botão morto). [e2e, auditoria de wiring]
8. **AC-A08** Dado consumo de IA, quando o uso atinge 50%, 80% e 100% da franquia, então o dono recebe um aviso no app em cada limite. [unidade + contrato]
9. **AC-A09** Dado saldo zero sem tolerância, quando chega uma mensagem, então o agente não responde, a conversa é marcada para humano e o dono é avisado; o contato não fica sem registro. [contrato]
10. **Pagamento** — **AC-A10** Dada uma renovação que falha, quando o gateway avisa o vencimento, então a assinatura vai para `past_due`, o app mostra a faixa com o link de pagamento e o acesso continua. [contrato no sandbox]
11. **AC-A11** Dada uma assinatura em `grace`, quando o usuário tenta criar ou editar um registro, então recebe "assinatura em atraso — somente leitura" e consegue exportar seus dados. [e2e]
12. **AC-A12** Dado o pagamento do atraso, quando o gateway confirma, então a assinatura volta para `active` e o acesso completo volta em até 60 s. [contrato]
13. **Cancelamento** — **AC-A13** Dado um dono, quando ele cancela no app, então o acesso continua até o fim do período pago, nenhuma cobrança nova é gerada, e no dia seguinte ao fim a licença é revogada. [contrato no sandbox]
14. **AC-A14** Dada uma organização cancelada, quando alguém faz login, então vê `/sem-acesso` com "reativar assinatura" e a data em que os dados serão apagados. [e2e]
15. **Suporte** — **AC-A15** Dado um usuário com dúvida, quando ele pergunta ao agente "Suporte" no balão e pede ajuda humana, então um ticket é gravado e o time NoctusAI é notificado. [e2e]

### 7.2 Social Wiring (com implantação)

**AC-S01** Dada uma proposta aceita, quando o owner registra a venda no admin, então a organização recebe a assinatura SW (manual ou checkout) e a cobrança avulsa da implantação, cada uma com sua NFS-e. [contrato]
**AC-S02** Dada a assinatura SW ativa, então a organização tem licença de SW **e** de Assistant, e os módulos do plano aparecem na navegação; módulos fora do plano não aparecem e a API recusa com 403. [contrato + e2e]
**AC-S03** Dada a implantação, quando ela termina, então existe um registro do diagnóstico (operação atual, lista de valor) e da configuração entregue (funil, Julia, pré-venda, processos, Vista conectado), com as horas gastas. [owner revisa]
**AC-S04** Dado o primeiro lead real, quando ele chega pelo WhatsApp da imobiliária, então a Julia responde e o lead aparece no funil com origem. [e2e]
**AC-S05** Dado um card com partes e imóvel, quando o usuário gera o contrato, então o contrato sai sem lacunas ou com as lacunas listadas, nunca com dado inventado. [teste do gerador de contrato existente]
**AC-S06** Dadas as consultas de certidão de um mês, então o custo delas aparece no uso de créditos da organização (se P15 = b). [contrato]
**AC-S07** Pagamento, atraso, só leitura, cancelamento e suporte: os mesmos AC-A08 a AC-A15, aplicados ao SW.

### 7.3 NoctusAI (o Core como painel da empresa)

**AC-N01** O owner vê no Core, para o mês corrente: MRR, assinaturas por plano e estado, receitas de implantação e de créditos, custo de IA e margem da IA, taxas do gateway — lidos de tabelas agregadas. [e2e · 🟢 base existe: `routers/billing_admin.py:74` `/summary`, `services/billing_metrics.py`, `credits/reports.margin_report`]

---

## 8. Métricas de sucesso (alvos são proposta; o owner fixa)

| Métrica | Definição | Base | Alvo proposto | Leitura |
|---|---|---|---|---|
| Clientes pagantes de fora | organizações ≠ One com assinatura `active` | 0 🟢 | 3 | 90 dias após o CNPJ |
| Conversão do teste | trials que viram `active` ÷ trials iniciados | sem base 🔴 | ≥ 30% | a cada 30 dias |
| Tempo até o primeiro valor | cadastro → primeira mensagem respondida pelo agente | sem base 🔴 | ≤ 24 h (Assistant) | por cliente |
| MRR | soma das mensalidades ativas (anual ÷ 12) | 0 🟢 | definido pelo owner | mensal |
| Churn | cancelamentos no mês ÷ ativos no início | sem base 🔴 | < 5%/mês | mensal |
| Margem bruta por cliente | (mensalidade + créditos − IA − infra − DAS − gateway) ÷ receita | sem base 🔴 | ≥ 60% | dia 60 |
| Margem da IA | §5.4 | ≈45% no código 🟢 | ≥ 45% sobre o preço | dia 60 |
| Horas por implantação | horas registradas ÷ implantações | sem base 🔴 | ≤ 20 h (SW) | por implantação |
| Horas de operação por org (revisão 5) | horas registradas por org e tipo ÷ mês | sem base 🔴 | ≤ 10 h/mês | mensal |
| Margem líquida da operação gerenciada | (receita − DAS − gateway − custo direto) ÷ receita | sem base 🔴 | ≥ 30% a preço de tabela | mensal |

Os dados de assinatura, pagamento, licença, uso e crédito já são registrados como linhas e eventos datados (máquina de estados, `payment_events`, `billing_payments`, `credit_entries` só-acréscimo, `ai_usage` só-acréscimo). Faltam eventos para: franquia concedida/expirada, entrada e saída do modo só leitura, horas de implantação, **horas de operação por org** (`horas_operacao`, revisão 5), tickets. Os eventos de valor do Assistant (`lead_qualificado`, `visita_confirmada`, `tempo_primeira_resposta`) estão em construção (`metrica-de-valor-assistant.md`). O lado dos dados é do `architect` (`measurement-by-design.md` §2).

---

## 9. Dados pessoais tocados (LGPD)

Só as categorias; o tratamento é do `security` e do `legal-advisor` (`KNOWLEDGE-BASE/CONTEXT/PATTERNS/security/lgpd.md` §3).

- **Cliente pagante:** nome, e-mail, CPF/CNPJ (exigido pelo Asaas), endereço de cobrança, identificadores do cliente no gateway. Dados de cartão ficam no gateway.
- **Uso:** metadados de IA por usuário e conversa (`ai_usage`: ids, contagens, preços; sem texto de prompt), lançamentos de crédito.
- **Clientes do cliente** (a NoctusAI como operadora): conversas de WhatsApp (Assistant, Julia), leads, partes do contrato, documentos (matrícula, certidões com CPF, RG, data de nascimento), dados de imóveis e proprietários.
- **Credenciais do cliente:** tokens do Google, login GOV.BR do escritório para certidões, chave do Vista.
- **Suporte:** texto dos tickets (novo).
- **Diagnóstico da implantação:** descrição da operação da imobiliária (pode citar pessoas da equipe).

Pontos para o `legal-advisor`: contrato de operador (DPA) no kit de contratos; prazo de retenção depois do cancelamento (P14); se o Assistant for vendido a corretor pessoa física, o CDC vale (direito de arrependimento em 7 dias — P25).

---

## 10. Escopo

**Dentro da v0:** posicionamento; oferta (Assistant, SW, implantação, IA, suporte); planos e o que incluem; faixas de preço; modelo de IA; regras de direito E-01 a E-18; ciclo fechado e AC; métricas.
**Fora da v0:** números finais de preço (owner); onde cada regra mora no código (`product-architect`); textos legais (`legal-advisor`); conta contábil (`accountant`); premium sob medida, white label, outros nichos e produtos dormentes (roadmap).

### Registro de mudança de escopo

| Data | Pedido | Efeito | Troca nomeada | Decisão |
|---|---|---|---|---|
| 11/12/2026 | Seção "Posicionamento" (produtora de sistemas de gestão, duas categorias) | +1 seção e +1 pergunta (tagline) | sem custo de código; risco jurídico de redação → `legal-advisor` | aplicado (owner) |
| 11/12/2026 | Agente "Suporte" com ticket faz parte da oferta | +1 recurso que não existe em nenhum plano (AC-A15) | entra no critério 7 do CNPJ; se atrasar, a v0 sai com suporte por WhatsApp humano e o agente vira a próxima fatia | aplicado (owner); prazo a confirmar |
| 11/12/2026 | Implantação "opcional" para todos | Para o SW, sem implantação o cliente não tem funil, Julia nem pré-venda configurados | **CONFLITO:** recomendação é implantação obrigatória no SW (P4) | aberto |
| 11/12/2026 | Revisão 5: operação gerenciada como degrau 3 e escada de 4 degraus | +1 linha de receita (3.1.4, 3.1.5), +1 evento (`horas_operacao`), +1 contrato (SOW/SLA/DPA) | horas do owner (risco de capacidade, máx. 2–3 orgs); preço por resultado só após OAB | aberto (P29–P31) |
| 11/12/2026 | "50% de margem sobre o custo" na IA | O código está em ~50% de margem bruta (markup 100%) | **CONFLITO:** escolher a definição (P9) | aberto |

---

## 11. Ordem sugerida para codificar (rascunho de backlog; o owner ordena)

1. **Uma fonte de preço + planos reais** (Assistant, SW) com produto(s) e módulos — desbloqueia site, checkout e direitos (E-01, E-02, lacuna das duas fontes).
2. **Carteira e franquia ligadas à assinatura** (E-07, E-12) — sem isso, cliente pagante usa IA sem cobrança.
3. **Estados de atraso com só leitura** + correção da consulta de direitos (E-08 a E-10).
4. **Cobrança avulsa de implantação + NFS-e por cobrança** (E-16, E-17) — exigência fiscal do dia 1.
5. **Onboarding do WhatsApp sem ops** (ou prazo prometido na v0) + concessão do agente automática.
6. Limite de usuários e linhas (E-03, E-04); repasse de certidões (E-18); agente Suporte (critério 7); verificação de e-mail.

Motivo da ordem: 1–4 são o mínimo para cobrar certo e com nota; 5 é o que separa "self-service" de "vendido pelo owner"; 6 protege a margem e a experiência.

---

## Fontes (acesso em 11/12/2026)

- Hackceleration, "Qual o melhor CRM para imobiliária em 2026?" — https://hackceleration.com/pt/labs/melhor/crm-para-imobiliarias (lido; blog comparativo, "atualizado em 2026", sem dia) 🟡
- G2, Jetimob pricing — https://www.g2.com/products/jetimob/pricing (snippet: preço não divulgado) 🟡
- B2BStack, Jetimob — https://www.b2bstack.com.br/product/jetimob (snippet: sob consulta) 🟡
- SoftwareWorld, Jetimob reviews — https://www.softwareworld.co/software/jetimob-reviews/ (snippet: R$ 179/usuário, sem data) 🟡
- GetApp, Vista CRM — https://www.getapp.com/real-estate-property-software/a/vista-crm/ (snippet: R$ 179/usuário) 🟡
- Vista (site oficial) — https://vistasoft.com.br/crm-mercado-imobiliario (snippet: preço sob orçamento) 🟡
- App Store, Tecimob — https://apps.apple.com/us/app/tecimob/id1486403299 (snippet: R$ 129,90/mês) 🟡
- Capterra, ImobiBrasil — https://www.capterra.com/p/10033618/ImobiBrasil/ (snippet: a partir de R$ 74,99) 🟡
- Páginas de cobrança Asaas de terceiros ("CRM + IA no WhatsApp" R$ 197 e R$ 497) — https://www.asaas.com/c/n1rqid2xclti7aaj , https://www.asaas.com/c/xcdv6y9y9myxidcg (snippet; baixa confiabilidade) 🟡
- Asaas, preços e taxas — https://www.asaas.com/precos-e-taxas (lido parcialmente: Pix/boleto R$ 0,99–1,99; cartão e NFS-e não apareceram) 🟡
- Plano de abertura do CNPJ (Partes A e B) — `project-history/plans/abertura-cnpj/plano-abertura-cnpj.md` 🟢

**Não verificado:** preços oficiais de Kenlo, Jetimob, Vista/Loft e Imobzi (nenhuma tabela oficial encontrada; pedir cotação de 2 deles); taxa de cartão e de NFS-e do Asaas (confirmar na conta); custo mensal do servidor e do Supabase; custo real de IA da One por mês (rodar a soma de `ai_usage` dos últimos 30 dias por produto e recurso — base para a franquia); estado vivo da tabela `plans`.

## Adendo do owner (11/12/2026, noite): IA roda com a chave da Noctus

**Decisão:** os agentes da plataforma rodam com a **chave de API da NoctusAI**. O cliente não conecta a própria conta de IA.

Isso tem três vantagens:
- O custo da IA fica na nossa conta, e a gente cobra em cima dele (margem da §5).
- A gente controla qual modelo opera na plataforma, e com isso garante a qualidade.
- O cliente tem menos atrito para começar, porque não precisa configurar nada.

**O que o código já tem:**
- A credencial é resolvida em cadeia: `org_settings` → `platform_settings` → env (`noctusai_lib.config.credentials.resolve_credential`, usada por `seed/lib/backend/noctusai_lib/integrations/llm/provider_choice.py`). Sem chave da organização, a chave da plataforma já é usada.
- A carteira tem o modo `byok`: o uso é lançado com 0 crédito (`products/core/backend/app/services/credits/debit.py`).

**O que muda (para codificar):**
1. Cliente pagante: a chave da plataforma é obrigatória. Uma chave de LLM em `org_settings` deixa de ser aceita para organizações cliente, com uma exceção explícita, se um dia existir, no plano premium ou enterprise.
2. A carteira de um cliente pagante nunca fica em `byok`. Com isso, todo uso é precificado com a margem.
3. As telas de "conectar sua chave de IA" (social-wiring `api_keys_store` / `noctusai_seed.api_keys_router`) saem do alcance do cliente e ficam só para o admin da plataforma.
4. A escolha do modelo por capacidade passa a ser só do operador da Noctus (`llm_*_provider` em `platform_settings`).
5. Medir o custo por organização, produto e modelo (`ai_usage`) para revisar a margem no dia 60.
