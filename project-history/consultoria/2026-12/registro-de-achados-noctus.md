# Registro de achados — NoctusAI

> Registro de achados da operação **NoctusAI**. Formato da ficha: agente `consultor-de-erp`, "Ficha do achado".
>
> **Regras do registro**
> - Só se acrescenta: nada é apagado. Achado recusado fica no registro, com o motivo.
> - O relatório mensal (fase 8) sai daqui.
> - Aberto em 10/12/2026, na auditoria de fase 1 do plano 2027.
> - Escopo: produtos ativos (core com admin, painel, site, área do cliente, cobrança e funil NOC; assistant; social-wiring; agents). Fora do escopo desta rodada: o nosnolimiar, que está ativo mas não foi pedido no escopo.
> - Caminhos são relativos à raiz do repositório, branch `dev`, em 10/12/2026. Sem dado pessoal: pessoas aparecem pelo papel.
> - Produção não foi consultada (regra da auditoria). Cada valor de produção que não foi verificado vem marcado assim.
>
> **Notas**
> - **Impacto** (1 a 3): 3 bloqueia o uso real ou a venda; 2 atrapalha ou custa caro; 1 é melhoria.
> - **Esforço** (1 a 3), pelo tamanho real numa empresa de uma pessoa com agentes: 1 = horas (texto, configuração, decisão); 2 = dias (mudança de processo ou construção pequena); 3 = semanas (construção).
> - **Quadrante:**
>   - ganho rápido = impacto ≥ 2 e esforço 1;
>   - projeto = impacto ≥ 2 e esforço ≥ 2;
>   - depois = impacto 1 e esforço 1;
>   - fora = impacto 1 e esforço ≥ 2.
> - **Status:** todos `aberto`. A ordem de execução é decisão do dono.

---

## A. O que o site e as telas afirmam (regra: nada público afirma o que não foi comprovado)

### NOC-2026-001
- **tipo:** escondido
- **achado:** o site vende "Agentes" como **Disponível** ("Agentes de IA que atendem e qualificam os seus leads no WhatsApp"), mas não há prova de que o agente SDR atenda leads reais em produção.
- **evidência:**
  - noctusai.com (home e /produtos/social-wiring), lida em 10/12/2026; selos "Disponível" e "Lista de espera".
  - `project-history/roadmaps/meta-ads-analytics-2026-11.md:95-98`, em 26/11/2026: "0 Julia contacts in prod", contra 490 leads de Meta em 30 dias.
  - `project-history/roadmaps/owner-kept-ideas-2026-11.md:31`: modo avaliação ligado, com 1 avaliador.
  - A porta fecha para quem está fora da lista de avaliação (`products/social-wiring/backend/app/routers/whatsapp_router.py:579-605`).
- **impacto:** 3 (propaganda que não se sustenta; risco de reputação no primeiro cliente) — estimado.
- **causa:** o selo do catálogo marca "produto publicado", não "capacidade comprovada em produção". Não existe uma ligação entre o que o site diz e a evidência.
- **solução:** mudança de processo. A afirmação passa a "em teste" na área de próximos passos até haver atendimento real medido. Junto com a NOC-2026-002.
- **impacto × esforço:** 3 × 1 → **ganho rápido**
- **linha de base:** 0 contatos do agente em produção contra 490 leads/30 dias (26/11/2026; fonte acima). O estado atual de produção não foi verificado.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono (texto) · aberto

### NOC-2026-002
- **tipo:** conhecido sem solução
- **achado:** o site não tem uma área separada de "próximos passos". Produtos que não estão em trabalho aparecem misturados aos ativos: cartões "Lista de espera", "Ver todos os produtos (16)", páginas no sitemap e uma landing antiga.
- **evidência:**
  - noctusai.com e https://noctusai.com/sitemap.xml (10/12/2026).
  - Conteúdo dos capítulos de produto em `products/core/frontend/src/website/content/products.ts:105`.
  - Landing antiga `products/core/frontend/src/pages/Landing.tsx:19-45`.
  - Na tela, a separação existe só como selo por produto.
- **impacto:** 2 (dispersa o visitante, promete o que não está em construção) — estimado.
- **causa:** o site lê o catálogo inteiro. Não existe o conceito "comprovado / em teste / planejado" no conteúdo.
- **solução:** configuração e texto. Mostrar só o que é comprovado; o resto numa área "Próximos passos" claramente separada, ou fora do site; tirar do sitemap.
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** 2 produtos "Disponível" no site, nenhum com prova pública de resultado (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono decide; tech-lead executa · aberto

### NOC-2026-003
- **tipo:** escondido
- **achado:** as descrições que buscadores e prévias de link mostram estão desatualizadas e afirmam o que não existe.
- **evidência:**
  - A home serve `og:description` "Automação de WhatsApp, e-mail e redes com IA, o sistema operacional da sua agência".
  - /consent/* serve `description` "NoctusAI: ERP AI-first para gestão empresarial inteligente".
  - Lido com curl em 10/12/2026.
- **impacto:** 2 — estimado.
- **causa:** os metadados foram escritos para um posicionamento anterior, e o shell genérico do app não foi revisto.
- **solução:** texto e configuração.
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** 2 metadados com afirmação não comprovada (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-004
- **tipo:** escondido
- **achado:** o site afirma "em conformidade com a LGPD por construção" e "conformidade com a LGPD", mas o programa de privacidade da empresa não está de pé.
- **evidência:**
  - `products/core/frontend/src/website/pages/About.tsx:20`; FAQ em `website/content/defaults.ts:85-113`.
  - `LGPD-WARNINGS.md`: 66 itens, 56 abertos.
  - O controlador declarado é pessoa física, com e-mail pessoal (`seed/framework/frontend/src/content/consent.ts:20-26`).
  - Nenhum encarregado (DPO) nem contrato de operador de dados encontrado.
- **impacto:** 3 (afirmação jurídica pública sem lastro; o cliente B2B vai pedir contrato de operador) — estimado.
- **causa:** texto de marketing escrito a partir da arquitetura (isolamento por organização), não do programa de conformidade.
- **solução:** agora, texto: trocar por afirmações verificáveis ("dados separados por organização", "hospedados no Brasil"). Depois, projeto LGPD com o `legal-advisor` (NOC-2026-008).
- **impacto × esforço:** 3 × 1 → **ganho rápido** (o texto)
- **linha de base:** 56 alertas LGPD abertos; 0 encarregado; 0 contrato de operador (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-005
- **tipo:** escondido
- **achado:** o site e o app prometem atendimento humano que não existe.
- **evidência:**
  - "uma pessoa responde pelo WhatsApp em horário comercial" (`products/core/frontend/src/website/pages/Home.tsx:134`), mas o número de WhatsApp está nulo por padrão (`website/content/defaults.ts:31`).
  - O FAQ diz "quando o canal estiver ativo" (`defaults.ts:101`).
  - O painel do cliente promete "suporte prioritário" (`products/core/frontend/src/pages/Dashboard.tsx:201`).
  - Não há sistema de suporte em core.
  - O valor em produção (`website_settings`) não foi verificado.
- **impacto:** 3 — estimado.
- **causa:** o texto foi escrito antes do processo de atendimento (banco de processos 3.1).
- **solução:** mudança de processo. Definir o canal e o responsável, ou remover a promessa até existir (NOC-2026-017).
- **impacto × esforço:** 3 × 1 → **ganho rápido**
- **linha de base:** 0 canais de suporte definidos (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-006
- **tipo:** escondido
- **achado:** "Criar conta grátis" e "Comece grátis" levam a uma conta que não abre nenhum produto.
- **evidência:**
  - A conta grátis não recebe licença: os cartões aparecem trancados (`products/core/backend/app/routers/auth.py:276-281`; `pages/Dashboard.tsx:104`).
  - A licença só vem de assinatura ativa ou de um admin (`services/billing_subscriptions.py:50,197-205`).
  - O botão "Começar Grátis" do Pricing do app só volta para `/` (`pages/Pricing.tsx:212`).
- **impacto:** 2 (primeira impressão de quem chega pelo site) — estimado.
- **causa:** o plano grátis existe no texto, não no modelo de licenças.
- **solução:** decisão do dono e texto. Ou o plano grátis libera algo real (configuração de licença), ou o CTA vira "Fale com a gente".
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** produtos acessíveis por uma conta grátis nova = 0 (pelo código, 10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-007
- **tipo:** escondido
- **achado:** para quem lê sem JavaScript (buscadores simples, prévias de WhatsApp e LinkedIn), toda página do site é a home, e os termos e a política de privacidade são uma página vazia.
- **evidência:**
  - curl em 10/12/2026: /, /precos, /solucoes, /sobre, /contato, /produtos e /produtos/social-wiring devolvem o mesmo HTML (64.730 bytes, mesmo hash e mesmo `<title>`).
  - /consent/terms-of-use e /consent/privacy-policy devolvem 892 bytes com `<div id="root"></div>`.
  - Middleware de pré-renderização: `products/core/backend/app/routers/website_html.py:1-15`.
- **impacto:** 2 (páginas internas sem prévia própria; política de privacidade ilegível para leitores sem JS) — estimado.
- **causa:** a pré-renderização cobre só a home. As páginas de consentimento vêm do shell genérico do seed.
- **solução:** construção pequena.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 1 de 9 rotas com HTML próprio (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

## B. Vender e cobrar

### NOC-2026-008
- **tipo:** conhecido com solução
- **achado:** não há pessoa jurídica. Sem CNPJ, razão social e contador, a Noctus não emite nota, não assina contrato B2B como empresa e figura como controladora de dados em nome de pessoa física.
- **evidência:**
  - `products/core/frontend/src/website/content/legal.ts:1-20` (campos nulos, `NOC-REMEDIATE[content]`).
  - `seed/framework/frontend/src/content/consent.ts:20-22`.
  - Registro do agente `accountant` (07/11/2026): sem CNPJ, sem clientes, sem contador.
- **impacto:** 3 — **bloqueia vender**.
- **causa:** decisão adiada até haver cliente. Mas o cliente exige a empresa antes.
- **solução:** mudança de processo, fora do sistema. Abrir a empresa com o `accountant` (os pontos que exigem contador por lei) e o `legal-advisor`.
- **impacto × esforço:** 3 × 2 → **projeto**
- **linha de base:** 0 CNPJ (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-009
- **tipo:** conhecido com solução
- **achado:** a cobrança está construída e não está em uso. Os gateways começam desligados e em modo de teste, o card "ganho" do funil não vira assinatura nem recebível, e não há cliente pagante.
- **evidência:**
  - `products/core/backend/migrations/050_billing_gateways.sql:399-404`.
  - `NOC-REMEDIATE[core-funnel-ganho-bridge]` (`products/core/backend/app/noc_funnel.py`).
  - Se o modo real está ligado em produção não foi verificado.
- **impacto:** 3 — **bloqueia receber**.
- **causa:** sem empresa e sem cliente (NOC-2026-008), ninguém ligou a cobrança.
- **solução:** configuração (chaves e modo real em Admin > Faturamento) mais construção pequena (a ponte ganho → assinatura).
- **impacto × esforço:** 3 × 2 → **projeto**
- **linha de base:** receita registrada = R$ 0; assinaturas pagantes = não verificado (provavelmente 0).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono (chaves) e tech-lead (ponte) · aberto

### NOC-2026-010
- **tipo:** escondido
- **achado:** existem duas fontes de preço que podem divergir.
- **evidência:**
  - O site lê a tabela antiga `plans` (`products/core/backend/app/routers/website_public.py:96-108`), semeada com Free R$ 0, Pro R$ 99 e Enterprise R$ 299 (`migrations/001_noctusai_core.sql:463-467`).
  - O app lê `plan_prices` via `/api/billing/plans` (`routers/billing.py:167`).
  - O formulário de organização no admin tem os planos fixos no código (`pages/admin/AdminOrganizations.tsx:28`).
  - Valores em produção não verificados.
- **impacto:** 2 (preço anunciado diferente do cobrado é problema de consumidor) — estimado.
- **causa:** a cobrança nova (050) chegou sem migrar o site.
- **solução:** construção pequena: uma fonte só.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 2 fontes de preço mais 1 lista fixa (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-011
- **tipo:** escondido
- **achado:** depois de pagar créditos, o cliente volta para uma página que não existe.
- **evidência:**
  - O servidor usa `/creditos?compra=ok` como retorno padrão (`products/core/backend/app/routers/credits.py:106-107`).
  - O app não envia `success_url` (`products/core/frontend/src/lib/credits.ts:149-150`).
  - A rota real é `/org-settings/creditos` (`frontend/src/main.tsx:69`).
  - Não reproduzido em produção.
- **impacto:** 2 (o cliente paga e cai num "não encontrado") — estimado.
- **causa:** a rota mudou e o padrão do servidor ficou para trás.
- **solução:** construção mínima.
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** 1 caminho de retorno quebrado (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-012
- **tipo:** escondido
- **achado:** o assistente de primeiro uso (`/onboarding`) não tem link de lugar nenhum, e o servidor ignora os passos "convidar equipe" e "escolher produtos".
- **evidência:**
  - `products/core/frontend/src/main.tsx:72` (só a rota).
  - Depois do cadastro vai para `/` (`pages/Login.tsx:181-196`).
  - `pages/Onboarding.tsx:175-182` envia e-mails e slugs; `backend/app/routers/onboarding.py:101-136` só grava uma flag.
- **impacto:** 2 (o modelo de venda é implantação assistida, então o cliente não depende dele no início) — estimado.
- **causa:** fluxo construído pela metade e nunca ligado.
- **solução:** construção. Ligar o assistente e fazer os passos de verdade, ou removê-lo.
- **impacto × esforço:** 2 × 3 → **projeto**
- **linha de base:** 0 entradas para o assistente; 2 de 4 passos sem efeito.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-013
- **tipo:** escondido
- **achado:** o limite de usuários do plano não é aplicado.
- **evidência:** `check_user_limit` (`products/core/backend/app/services/entitlements.py:43`) só é chamado dentro do próprio arquivo (`:162`), nunca no convite (`routers/team.py:185`).
- **impacto:** 1 (sem clientes pagantes hoje) — estimado.
- **causa:** função criada sem ligação no fluxo de convite.
- **solução:** construção mínima.
- **impacto × esforço:** 1 × 1 → **depois**
- **linha de base:** 0 pontos de aplicação.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-014
- **tipo:** escondido
- **achado:** três dependências de configuração falham em silêncio quando a chave falta.
- **evidência:**
  - Sem `RESEND_API_KEY`, o convite e o e-mail só vão para o log (`products/core/backend/app/services/email_service.py:27-29,173-174`).
  - Sem `website_turnstile_secret`, a checagem anti-robô aceita qualquer token (`config.py:135-138`).
  - O e-mail do cadastro é dado como confirmado, sem verificação (`routers/auth.py:84`).
  - Estado em produção não verificado.
- **impacto:** 2 (convite que não chega parece defeito do produto; spam no funil) — estimado.
- **causa:** os padrões de desenvolvimento valem também para produção, e nada avisa.
- **solução:** configuração e verificação. Conferir as chaves em produção. Depois, um alerta quando faltarem.
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** não verificada (depende do ambiente de produção).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-015
- **tipo:** otimização
- **achado:** o lead que chega pelo site só gera aviso dentro do app. Não sai e-mail, e não há tempo-alvo de resposta.
- **evidência:**
  - `products/core/backend/app/services/website_lead_fanout.py:1-8`.
  - Os avisos por WhatsApp e webhook já existem como configuração, vazia por padrão (`config.py:124-133`).
  - O funil não atribui responsável sozinho (`noc_funnel.py:118-119`).
- **impacto:** 2 (lead B2B esfria em horas) — estimado.
- **causa:** o aviso foi pensado para quem já está no admin.
- **solução:** **atende por configuração**: ligar o aviso por WhatsApp para o dono e fixar um tempo-alvo.
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** tempo até o primeiro contato = não medido. Dá para medir em `website_leads.created_at` contra o primeiro `pipeline_movimentos`.
- **resultado:**
- **oportunidade:** possível (o mesmo problema de lead sem resposta aparece na One: NOC-2026-020)
- **responsável · status:** dono · aberto

### NOC-2026-016
- **tipo:** conhecido sem solução
- **achado:** não existe kit de venda do serviço que a Noctus quer vender (Diagnóstico → Implantação → Operação com agentes): sem preço, sem proposta, sem contrato de serviço. O site nem apresenta esse serviço: "Implantação" e "Operação com agentes" não aparecem em nenhuma página.
- **evidência:**
  - Busca em `.claude/skills/`, `project-history/` e `products/core` (10/12/2026): nada encontrado.
  - Site lido em 10/12/2026: o processo sob medida é "Diagnóstico, Protótipo, Produção, Evolução", sem preço nem prazo.
- **impacto:** 3 — **bloqueia vender**.
- **causa:** o posicionamento novo (12/2026) é mais recente que o site e o funil.
- **solução:** mudança de processo e texto: tabela de preço, proposta-modelo, contrato de serviço (`legal-advisor`), página do serviço com só o que está comprovado.
- **impacto × esforço:** 3 × 2 → **projeto**
- **linha de base:** 0 propostas-modelo; 0 contratos de serviço; 0 páginas do serviço.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-017
- **tipo:** conhecido sem solução
- **achado:** não existe processo de suporte ao cliente: sem canal, sem fila, sem tempo de resposta, sem registro de chamados.
- **evidência:** busca em `products/core` (10/12/2026); banco de processos 3.1.
- **impacto:** 3 — **bloqueia operar com cliente externo**.
- **causa:** até hoje o único usuário é a operação do próprio dono.
- **solução:** mudança de processo primeiro (canal único mais registro simples). Construção só se o volume pedir.
- **impacto × esforço:** 3 × 2 → **projeto**
- **linha de base:** 0 chamados registrados.
- **resultado:**
- **oportunidade:** possível (um agente de suporte de primeiro nível serviria a qualquer cliente da plataforma)
- **responsável · status:** dono · aberto

## C. Admin e operação da plataforma

### NOC-2026-018
- **tipo:** escondido
- **achado:** o painel e o Analytics do admin mostram **0** quando uma chamada falha. Plataforma quebrada e plataforma vazia ficam iguais, a mesma forma do incidente de 25/05/2026 ("tudo zero").
- **evidência:** `products/core/frontend/src/pages/admin/AdminDashboard.tsx:64-83` (`.catch(() => empty)`); `AdminAnalytics.tsx:118-122` (`?? 0`).
- **impacto:** 2 (decisão do dono em cima de número falso) — estimado.
- **causa:** a correção de 05/2026 separou as chamadas, mas manteve "vazio" no lugar de "erro".
- **solução:** construção mínima: mostrar o erro por cartão (regra "a refusal is never silent").
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** 6 + 5 contadores que mascaram erro.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-019
- **tipo:** otimização
- **achado:** o admin tem partes pela metade à vista.
  - Quatro grupos do menu desativados com "Em breve" (`products/core/frontend/src/admin/navConfig.ts:123-139`).
  - A tela Financeiro está vazia e mostra um marcador de código cru ao usuário (`pages/admin/FinanceiroLigacoes.tsx:12`).
  - Assinaturas e planos aparecem em duas telas cada (`/admin/subs` e Faturamento > Assinaturas; `/admin/plans` e Faturamento > Planos).
- **evidência:** acima.
- **impacto:** 1 — estimado.
- **causa:** as telas novas de cobrança entraram ao lado das antigas sem retirá-las.
- **solução:** configuração e construção pequena, em lote.
- **impacto × esforço:** 1 × 1 → **depois**
- **linha de base:** 4 grupos "Em breve"; 2 pares de telas duplicadas.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

## D. Produtos: assistant, social-wiring, agents

### NOC-2026-020
- **tipo:** escondido
- **achado:** na operação da One, os leads de anúncio não passam pelo agente SDR. Eram 490 leads de Meta em 30 dias e 0 contatos do agente (26/11/2026). O envio de conversões do agente para a Meta nunca foi ativado.
- **evidência:**
  - `project-history/roadmaps/meta-ads-analytics-2026-11.md:95-98`.
  - Modo avaliação: `project-history/roadmaps/owner-kept-ideas-2026-11.md:31`.
- **impacto:** 3. É o produto que a Noctus quer vender, sem prova de uso; e cada lead sem resposta rápida é venda perdida — estimado.
- **causa:** o agente ficou no modo avaliação (decisão de segurança) e não há critério escrito para sair dele.
- **solução:** mudança de processo. Critério de saída do modo avaliação (taxa de acerto nas avaliações e limite de custo), depois ligar para uma fatia dos leads e medir.
- **impacto × esforço:** 3 × 2 → **projeto**
- **linha de base:** 0 contatos do agente / 490 leads em 30 dias (26/11/2026). O tempo de primeira resposta humana não foi medido.
- **resultado:**
- **oportunidade:** possível (lead de anúncio sem resposta rápida é dor comum de imobiliária; confirmar no 2º cliente)
- **responsável · status:** dono · aberto

### NOC-2026-021
- **tipo:** conhecido sem solução
- **achado:** o cliente não consegue criar nem configurar o próprio agente.
  - Criar, editar e publicar exigem admin da plataforma: o dono da org recebe 403.
  - Quase todas as páginas do produto agents estão em `desenvolvimento`, visíveis só para o admin.
  - Os limites de custo de LLM são variáveis de ambiente, sem tela.
- **evidência:**
  - `products/agents/backend/app/dependencies.py:342-349,413-422`; `products/agents/frontend/src/pages/NovoAgente.tsx:2-3`.
  - Migrações do agents 008:25-27, 010:82.
  - `products/agents/backend/app/config.py:206,213`.
- **impacto:** 2 (no modelo "Operação com agentes" quem configura é a Noctus; isso só vira bloqueio para venda self-service) — estimado.
- **causa:** decisão de produto: o estúdio é interno.
- **solução:** mudança de processo: assumir no contrato que a Noctus opera o agente. Construção só quando houver cliente self-service.
- **impacto × esforço:** 2 × 3 → **projeto**
- **linha de base:** 0 ações de criação disponíveis ao cliente.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-022
- **tipo:** conhecido com solução
- **achado:** colocar um cliente novo em funcionamento ainda exige engenheiro.
  - 10 configurações do social-wiring têm API e não têm tela.
  - Dados de produção foram gravados à mão: a licença do assistant da One foi feita por SQL, sem registro de auditoria; as chaves do canal entre produtos foram instaladas só no servidor.
- **evidência:**
  - `mcp/noctusai/tests/config_sem_tela_baseline.json` (10 entradas social-wiring, entre elas `pre-venda/configuracao`, `leads/vista-clientes/config`, `notificacoes/envio/config` e `julia/onboarding/...`; a de pre-venda pode estar desatualizada).
  - `project-history/one-processos-venda/LOG.md:52,66-68`.
  - Keeper `check_config_sem_tela` em modo sombra no pre-commit.
- **impacto:** 3 (cada cliente novo custa horas de engenharia; sem rastro) — estimado.
- **causa:** as telas foram construídas para a operação do dono, que tinha engenheiro à mão.
- **solução:** construção, já mapeada pelo keeper. Tornar o keeper bloqueante e zerar a lista.
- **impacto × esforço:** 3 × 3 → **projeto**
- **linha de base:** 10 configurações sem tela; ≥ 2 escritas manuais em produção (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-023
- **tipo:** conhecido com solução
- **achado:** "Processos de venda", o módulo mais perto de vendável, nunca foi testado ao vivo da aprovação do contrato em diante (assinatura, registro, chaves, nota, encerramento). As 17 correções (L1–L17) estão em produção sem novo teste ao vivo.
- **evidência:**
  - `project-history/one-processos-venda/RESULTADOS-LIVE-2026-12-07.md:13-14`: a conta do dono não tinha autenticador ativo.
  - Correções: `products/social-wiring/projects/processos-venda-REV6.md:126-178`.
- **impacto:** 3. Sem isso não há caso comprovado para mostrar a uma imobiliária — medido (0 de 35 casos chegaram a "encerrado").
- **causa:** bloqueio de MFA na conta de teste.
- **solução:** mudança de processo: o dono ativa o autenticador e roda os casos restantes e o novo teste.
- **impacto × esforço:** 3 × 1 → **ganho rápido**
- **linha de base:** 0 de 35 casos encerrados ponta a ponta (07/12/2026).
- **resultado:**
- **oportunidade:** possível (o processo de venda de imóvel, da proposta à escritura, é igual em toda imobiliária)
- **responsável · status:** dono · aberto

### NOC-2026-024
- **tipo:** conhecido com solução
- **achado:** o módulo Leads do assistant está construído, mas fica desligado até existir uma linha de configuração. O menu usa emprestada a linha de status do módulo Processos.
- **evidência:** `products/assistant/frontend/src/App.tsx:60-69`; `pre-venda-CONTRACT.md:8` (`NOC-REMEDIATE`). Estado em produção não verificado.
- **impacto:** 2 — estimado.
- **causa:** módulo entregue antes da tela de configuração (que já existe em `pages/Configuracoes.tsx:51`).
- **solução:** configuração mais construção mínima (uma linha de status própria).
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** módulo desligado por padrão.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-025
- **tipo:** escondido
- **achado:** há resíduos da One e dados pessoais no código de um produto que vai para outros clientes.
  - Nomes de funcionários numa tabela semente de apelidos (`products/social-wiring/backend/app/modules/leads/seed_data.py:227,260`).
  - Um nome fixo em "Atualizado pelo …" na tela Financeiro (defeito L13 do teste ao vivo).
  - O nome do dono em comentários (`modules/processos/domain.py:79`, `identidade.py:4`).
  - Telefones com cara de reais em docstrings (`whatsapp_connections_router.py:920`, `pipeline/configs.py:279`).
- **evidência:** acima (10/12/2026).
- **impacto:** 2 (LGPD e aparência para o segundo cliente) — estimado.
- **causa:** o produto nasceu dentro da operação da One.
- **solução:** construção mínima: varredura e limpeza.
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** ≥ 6 ocorrências.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-026
- **tipo:** conhecido com solução
- **achado:** dois achados de acesso graves estão abertos.
  - AT-9076557f: a política em `record_access_participantes` deixa passar qualquer membro da org (migração social-wiring 395:75).
  - AT-1cadd7c5: `POST /api/public/ask/{app_slug}` do agents não declara nível de acesso.
- **evidência:** `project-history/access-tiers/FINDINGS.md:7-27`.
- **impacto:** 3 (isolamento entre papéis é o que se promete a um cliente B2B) — estimado.
- **causa:** os itens entraram antes do guard de níveis.
- **solução:** construção mínima, já com registro (`noctus.dev.findings_ledger`).
- **impacto × esforço:** 3 × 1 → **ganho rápido**
- **linha de base:** 1 alto + 1 sem nível (10/12/2026).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-027
- **tipo:** conhecido com solução
- **achado:** 230 concessões de acesso pelo navegador estão abertas no social-wiring. No total são 333 achados de nível de acesso abertos, quase todos nos produtos auditados.
- **evidência:** `project-history/access-tiers/FINDINGS.md` (10/12/2026).
- **impacto:** 2 — estimado.
- **causa:** o legado é anterior à regra de níveis de acesso.
- **solução:** construção em lote.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 333 abertos (233 no social-wiring).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-028
- **tipo:** conhecido com solução
- **achado:** só o assistant tem prova de que "uma pessoa consegue fazer o trabalho na tela". O campo de provas cobre Processos e Leads e não bloqueia. O agente SDR, o CoreStudio, o estúdio de agentes e o admin não têm jornada real.
- **evidência:**
  - `tests/campo_de_provas/e2e/journeys/` (23 jornadas, todas do assistant).
  - Social-wiring: 5 testes Playwright simulados, só de e-mail.
  - Inventário do padrão de tela (pesquisa de 10/12/2026, §1d e §4 G6).
- **impacto:** 2 — medido (contagem de jornadas).
- **causa:** a prova foi criada para o módulo mais recente.
- **solução:** construção (inventário, G5–G6). Já em trabalho na frente do padrão de entrega de telas.
- **impacto × esforço:** 2 × 3 → **projeto**
- **linha de base:** 23 jornadas; 1 de 4 produtos coberto.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-029
- **tipo:** otimização
- **achado:** a experiência muda de produto para produto. O kit de tela de trabalho aprovado pelo dono está só no assistant (Processos, Leads, Configurações). Social-wiring, agents e o admin não o usam.
- **evidência:** inventário do padrão de tela (§1d, G7); `products/social-wiring/frontend/src/App.tsx:195-345`.
- **impacto:** 2 (o cliente aprende cada tela de novo; mais suporte) — estimado.
- **causa:** o kit é de 12/2026; os outros produtos são anteriores.
- **solução:** construção gradual, começando pelas telas que o cliente imobiliário usa.
- **impacto × esforço:** 2 × 3 → **projeto**
- **linha de base:** 1 de 4 produtos no kit.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

## E. Processos internos

### NOC-2026-030
- **tipo:** escondido
- **achado:** os processos de engenharia estão escritos, medidos e com ferramenta. Os de negócio (vender, cobrar, atender, contratar, marketing da Noctus) não têm procedimento, responsável nem dado. Hoje o dono é o único executor de todos eles.
- **evidência:** `project-history/consultoria/2026-12/banco-de-processos.md` (mapa e §1, §3, §4, §6.2, §9).
- **impacto:** 3. A empresa não escala além das horas do dono, e não há o que medir na fase 8 — estimado.
- **causa:** a Noctus foi até aqui uma operação de construção, não de venda.
- **solução:** mudança de processo: escrever os 5 processos de negócio com dono, tempo-alvo e o dado que cada um grava.
- **impacto × esforço:** 3 × 2 → **projeto**
- **linha de base:** 0 de 5 processos de negócio escritos (10/12/2026).
- **resultado:**
- **oportunidade:** possível (o banco de processos é o mesmo instrumento que a Noctus vai vender)
- **responsável · status:** dono e consultor-de-erp · aberto

### NOC-2026-031
- **tipo:** conhecido sem solução
- **achado:** a Noctus não faz marketing de si mesma: sem plano, calendário, atribuição de origem do lead nem conteúdo próprio. As ferramentas de conteúdo e anúncios servem à One e a clientes.
- **evidência:** banco de processos 6.2; `website_events` só mede cliques no site.
- **impacto:** 2 — estimado.
- **causa:** prioridade foi construir; e não há o que mostrar como resultado antes da NOC-2026-023.
- **solução:** mudança de processo, depois do primeiro caso comprovado.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 0 peças de conteúdo da Noctus por mês (não medido formalmente).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

## F. Painel da Noctus (escopo acrescentado pelo dono em 10/12/2026)

### NOC-2026-032
- **tipo:** conhecido sem solução
- **achado:** não existe uma visão do dono que junte custo, receita e desempenho por produto e por cliente. Os números estão espalhados em 5 telas (Analytics, Faturamento, Créditos, Uso e custos, Operação > Custos), em APIs sem tela e em ferramentas só de linha de comando.
- **evidência:** seção "Painel da Noctus" da auditoria. Telas: `products/core/frontend/src/admin/routes.ts:32-55`.
- **impacto:** 3 (o dono não vê se a empresa ganha ou perde, nem por produto) — estimado.
- **causa:** cada tela nasceu de uma necessidade isolada. Não há camada de consolidação (NOC-2026-039).
- **solução:** construção. O desenho fica para `product-manager` e `product-architect`.
- **impacto × esforço:** 3 × 3 → **projeto**
- **linha de base:** 0 telas com custo × receita por produto.
- **resultado:**
- **oportunidade:** possível (um "painel do dono" com custo, receita e desempenho serve a qualquer PME cliente)
- **responsável · status:** dono decide; tech-lead · aberto

### NOC-2026-033
- **tipo:** escondido
- **achado:** os custos fixos de infraestrutura (VPS, plano do Supabase, WAHA) não são registrados em lugar nenhum. O custo total da Noctus no admin sai menor que o real.
- **evidência:** nenhuma tabela, ledger ou tela encontrada; `cost_ledger` só recebe o custo diário de armazenamento (`products/core/backend/app/services/storage_cost_service.py`).
- **impacto:** 2 — estimado.
- **causa:** só entram os custos que o código consegue medir sozinho.
- **solução:** mudança de processo: lançamento mensal manual em `cost_ledger` (a tabela já existe).
- **impacto × esforço:** 2 × 1 → **ganho rápido**
- **linha de base:** 0 custos fixos registrados.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** dono · aberto

### NOC-2026-034
- **tipo:** otimização
- **achado:** o uso e o custo da organização na Anthropic já são coletados por dia, mas não aparecem em nenhuma tela.
- **evidência:**
  - `/api/admin/usage/ai/*` (`products/core/backend/app/routers/admin_ai_usage.py:61-157`); tabelas `ai_anthropic_*_daily` (migração core 112).
  - Nenhuma chamada no frontend de core.
  - Também sem tela: o orçamento de LLM por org (`admin_llm_spend.py`) e os gastos por superfície (`ai_spend_24h_by_surface`, migração 116).
- **impacto:** 2 — estimado.
- **causa:** API entregue sem a tela.
- **solução:** construção pequena, dentro da NOC-2026-032.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 3 fontes de custo sem tela.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-035
- **tipo:** escondido
- **achado:** os erros dos produtos não são coletados.
  - O Sentry está no código do seed, mas só liga com `SENTRY_DSN`, e a variável não aparece em `deploy/` nem nos produtos ativos.
  - O frontend não tem o SDK.
- **evidência:** `seed/lib/backend/noctusai_lib/api/app_factory.py:168-190`; grep de `SENTRY_DSN` em `deploy/` e `products/{core,assistant,social-wiring,agents}` sem resultado (10/12/2026). Ambiente de produção não verificado.
- **impacto:** 3 (o cliente vê o erro antes da Noctus; o incidente do "Novo lead" de 09/12 foi achado pelo dono) — estimado.
- **causa:** integração pronta e nunca configurada.
- **solução:** **atende por configuração** no backend (DSN). O frontend é construção pequena.
- **impacto × esforço:** 3 × 1 → **ganho rápido**
- **linha de base:** 0 erros de produção coletados automaticamente.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-036
- **tipo:** conhecido sem solução
- **achado:** a lentidão por produto só aparece por ferramenta de linha de comando, lendo logs (`latency_report`). Não há tabela de requisições nem tela.
- **evidência:**
  - O middleware `req_timing` do seed só escreve linhas de log.
  - Orçamentos em `deploy/fleet/latency-budgets.json`.
  - A única tela de desempenho por produto é a de métricas do agents (`turn_metrics`, só admin, fora de core).
- **impacto:** 2 — estimado.
- **causa:** a medição foi pensada para o time de engenharia, não para o painel do dono.
- **solução:** construção, dentro da NOC-2026-032.
- **impacto × esforço:** 2 × 3 → **projeto**
- **linha de base:** 0 telas de latência por produto.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-037
- **tipo:** escondido
- **achado:** o retrato noturno de uso por produto (`product_usage`) só calcula números para produtos que não estão em trabalho. Para os produtos ativos ele não grava nada.
- **evidência:** `products/core/backend/migrations/110_decouple_erp_public_fns.sql:97-150` (os casos `WHEN` cobrem só slugs fora do escopo; o resto cai em `ELSE`); a leitura é só pela API (`routers/usage.py`).
- **impacto:** 2 (a base histórica de uso dos produtos ativos não existe) — estimado.
- **causa:** a função foi escrita para os primeiros produtos e nunca estendida.
- **solução:** construção. Medir pelos eventos de cada produto (measurement-by-design §3b), não por função central.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 0 linhas de uso para os 4 produtos ativos (pelo código).
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-038
- **tipo:** escondido
- **achado:** a receita do admin é calculada, não recebida.
  - O MRR do Analytics é reconstruído a partir das assinaturas, com meses de 30 dias (`products/core/backend/app/routers/analytics.py:91-146`, passo em `:113`).
  - Não existe relatório de dinheiro recebido por mês nem receita por produto.
  - Os livros (`/admin/financeiro`) estão vazios (`NOC-REMEDIATE[core-finance-billing-bridge]`).
- **evidência:** acima; pagamentos por cobrança existem em `billing_payments` (Faturamento > Pagamentos).
- **impacto:** 2 (vira 3 com o primeiro cliente) — estimado.
- **causa:** a cobrança nunca operou; a ponte para os livros ficou pendente.
- **solução:** construção pequena.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 0 relatórios de caixa.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-039
- **tipo:** conhecido sem solução
- **achado:** não há camada de consolidação (projeção ou rollup) para o histórico. As telas somam linhas cruas a cada acesso, e o histórico das rotinas é apagado (execuções boas depois de 14 dias, erros depois de 90).
- **evidência:**
  - `products/core/backend/app/scheduler.py:170-183`.
  - `KNOWLEDGE-BASE/CONTEXT/PATTERNS/architect/measurement-by-design.md` §2 regra 5 e §3b.
  - Os produtos já gravam eventos ricos (assistant `*_eventos`; social-wiring ~50 tabelas de evento/retrato; agents `turn_metrics`), mas nada os consolida.
- **impacto:** 2 (o dono pediu "base histórica refinada de cada produto"; o dado existe e não é lido) — estimado.
- **causa:** a regra de medição nasceu depois das telas.
- **solução:** construção.
- **impacto × esforço:** 2 × 3 → **projeto**
- **linha de base:** 0 projeções de KPI por produto em core.
- **resultado:**
- **oportunidade:** possível (o histórico por processo é a prova de resultado que a Noctus quer vender)
- **responsável · status:** tech-lead · aberto

### NOC-2026-040
- **tipo:** escondido
- **achado:** não se mede o caminho do cliente: cadastro → ativação → uso. O cadastro aparece só como linha em `audit_logs`, e não há eventos de ativação nem de primeiro uso.
- **evidência:** `products/core/backend/app/routers/auth.py:128-132`; nenhuma tabela de eventos de cadastro e ativação em core.
- **impacto:** 2 — estimado.
- **causa:** o ciclo do cliente não entrou na regra "measurable by design" de core.
- **solução:** construção pequena.
- **impacto × esforço:** 2 × 2 → **projeto**
- **linha de base:** 0 eventos de ativação.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

### NOC-2026-041
- **tipo:** otimização
- **achado:** a tela Uso e custos mistura o custo dos produtos com a telemetria do computador de desenvolvimento (CPU, memória, tarefas pesadas).
- **evidência:** `products/core/frontend/src/pages/admin/AdminUsoCustos.tsx:194-273` e seções `dev_telemetry_os`/`dev_telemetry_jobs`.
- **impacto:** 1 — estimado.
- **causa:** a tela nasceu para acompanhar o custo do desenvolvimento.
- **solução:** construção pequena, em lote.
- **impacto × esforço:** 1 × 1 → **depois**
- **linha de base:** 1 tela com dois assuntos.
- **resultado:**
- **oportunidade:** não
- **responsável · status:** tech-lead · aberto

---

## Contagem (10/12/2026)

| Quadrante | Fichas |
|---|---|
| Ganho rápido | 001, 002, 003, 004, 005, 006, 011, 014, 015, 018, 023, 024, 025, 026, 033, 035 (16) |
| Projeto | 007, 008, 009, 010, 012, 016, 017, 020, 021, 022, 027, 028, 029, 030, 031, 032, 034, 036, 037, 038, 039, 040 (22) |
| Depois | 013, 019, 041 (3) |
| Fora | — (0) |

| Tipo | Fichas |
|---|---|
| Escondido | 001, 003, 004, 005, 006, 007, 010, 011, 012, 013, 014, 018, 020, 025, 030, 033, 035, 037, 038, 040 (20) |
| Conhecido sem solução | 002, 016, 017, 021, 031, 032, 036, 039 (8) |
| Conhecido com solução | 008, 009, 022, 023, 024, 026, 027, 028 (8) |
| Otimização | 015, 019, 029, 034, 041 (5) |
