# Playbook de vendas da oferta sob medida (premium) — o diagnóstico gratuito

> **Status:** rascunho para revisão do owner · 11/12/2026 · autor: agente `product-manager` (recomenda; quem decide é o owner).
> **Par deste arquivo:** `roteiro-reuniao-diagnostico.md` (o roteiro que o owner usa ao vivo, mesma pasta).
> **Base:** `modelo-de-negocio-v0.md` e `cenarios-margem-ia.md` (mesma pasta); `perguntas-para-o-owner.md` (P4, P9, P10, P17, P18, P28).
> **Como ler:** 🟢 confirmado (arquivo citado ou "owner disse") · 🟡 inferido ou proposta minha · 🔴 lacuna (o owner ou uma medição responde).
> **Contagem de marcas (fora desta legenda):** 31 confirmadas · 29 inferidas/propostas · 11 lacunas (contagem da revisão 4; a §0.1 é da revisão 5).
> **Revisão 5 (11/12/2026):** o diagnóstico passa a ser **problema → tarefa → métrica** e termina num **piloto curto medido nos leads reais** da imobiliária (§0.1). A proposta só vem depois do piloto, com o antes e depois medido. Par: `operacao-gerenciada.md`.

---

## 0. Decisões do owner que este playbook segue (11/12/2026)

| # | Decisão | Marca |
|---|---|---|
| D1 | O diagnóstico é **gratuito**. Diagnosticamos e esboçamos um plano sem custo; o cliente só paga se quiser a solução. O plano é o argumento de venda. | 🟢 owner disse |
| D2 | Funil: anúncio Meta → agendamento → reunião de diagnóstico roteirizada e transcrita → análise pelos nossos agentes → apresentação do projeto na data prometida na reunião. | 🟢 owner disse |
| D3 | A proposta só "molha o bico": resultado, valor, antes/depois, escopo em alto nível, preço e prazo. Método, mapas e plano real ficam internos. | 🟢 owner disse |
| D4 | Sob medida: **sem preço** em anúncio, página, reunião e piloto (revisão 5). Preço por cliente = estrutura que ele precisa + capacidade de pagar. Grande paga mais em valor absoluto, com margem menor; pequeno paga menos, com margem proporcional maior. | 🟢 owner disse |
| D5 | White label (planos Assistant e SW de autoatendimento) mantém preço público. | 🟢 owner disse |
| D6 | Primeiro mercado: imobiliárias. Posicionamento: "produtora de sistemas de gestão", "a empresa vira um produto". **Não vendemos IA.** | 🟢 owner disse; `modelo-de-negocio-v0.md` §0 |
| D7 | Jurídico: o diagnóstico é pré-venda, nunca "consultoria de gestão" (risco CRA). Software, configurações e prompts são da NoctusAI; o cliente recebe licença. Gravar exige consentimento (LGPD). Dado de cliente nunca vai ao repositório público; vai a `~/.noctusai/private/`. | 🟢 owner disse; `plano-abertura-cnpj.md` Parte B §1 |
| D8 | O diagnóstico é um **ativo de conhecimento** e porta de entrada para um mercado inteiro (seção 9). | 🟢 owner disse (adendo) |

**Como isso convive com o `modelo-de-negocio-v0.md`.** Lá está "o diagnóstico só é vendido dentro da implantação" (§0) e "premium sob medida" estava fora da v0 (§2). As duas coisas continuam valendo, com esta divisão:

| | Diagnóstico gratuito (este playbook) | Descoberta completa (paga, dentro da implantação) |
|---|---|---|
| O que é | 1 reunião de 45–60 min + análise interna + proposta | Fases 0–2 do `consultor-de-erp` com a equipe toda: catálogo de processos, AS-IS, TO-BE, fit-gap fechado, migração de dados |
| Quem paga | ninguém (custo de venda da NoctusAI) | o cliente, no preço da implantação |
| Profundidade | o suficiente para dar preço e prazo com segurança | o suficiente para configurar e entrar em produção |

Registro de mudança de escopo: a oferta premium sob medida entra agora (antes era roadmap). Troca nomeada: cada diagnóstico custa horas do owner e uso de IA sem receita garantida; por isso a taxa de comparecimento e a qualificação (§3) passam a ser métricas de primeira linha (§7). 🟡

### 0.1 Revisão 5: problema → tarefa → métrica, terminando num piloto medido

O diagnóstico deixa de produzir um "plano" genérico e passa a produzir uma **linha de base** e um **número de depois**. Três passos, na reunião:

| Passo | Pergunta que responde | Saída |
|---|---|---|
| **Problema** | O que dói, e de que tipo é? (os quatro tipos da §8 continuam: a, b, c, d) | 1 problema escolhido, nas palavras do cliente |
| **Tarefa** | Que tarefa concreta da operação resolve esse problema? (ex.: responder todo lead em até 5 min, qualificar pelo critério da imobiliária, agendar visita) | 1 tarefa que a plataforma executa hoje, sem construção |
| **Métrica** | Como saberemos que melhorou? | 1–3 métricas com valor de hoje (linha de base) e meta: `tempo_primeira_resposta`, `lead_qualificado`, `visita_confirmada` |

**O piloto curto.** A reunião termina com um convite: rodar essa tarefa **por ~14 dias nos leads reais** da imobiliária (Q9), medindo as métricas combinadas. Depois do piloto, apresentamos o antes e depois **medido** e a proposta: implantação, operação gerenciada ou o self-serve, conforme o número (`operacao-gerenciada.md` §1).

| Regra do piloto | Por quê |
|---|---|
| Só tarefa que já existe e está comprovada em produção (Assistant: atender, qualificar, agendar) | piloto não é construção; nada sob medida |
| Critério de "qualificado" escrito pela imobiliária | ela é a controladora; a métrica é dela (`operacao-gerenciada.md` §5) |
| Termo de piloto com as cláusulas mínimas de operador (instrução, sigilo, eliminação no fim) | tratamos dados reais de leads; o `legal-advisor` revisa o modelo |
| WhatsApp não oficial: dito por escrito, sem SLA; preferir número de teste ou Cloud API (Q10) | risco de banimento pelos termos do WhatsApp |
| **Molhar o bico, não entregar o ouro:** o cliente vê o número de depois, nunca a configuração, os prompts ou o mapa; no fim do piloto a configuração é desligada se ele não contratar | a licença e o método são da NoctusAI (D3, D7) |
| Sem preço para o sob medida durante a reunião e o piloto; o preço só aparece na proposta, depois do número medido | D4 |
| Custo do piloto (horas + IA) entra no custo do diagnóstico (§7.2) | é custo de venda; o comparecimento e a conversão do piloto viram métricas |

---

## 1. O que reaproveitamos (sem bifurcar)

| Peça existente | Papel neste playbook | Fonte |
|---|---|---|
| Procedimento `noc-operation-discovery` (v0.2.0: cliente, One e interno; inclui o antigo `noc-client-discovery`) | A reunião é uma **fase 1 enxuta**: mapa AS-IS, lista de valor e perguntas. As fases 2–4 (conjunto rotulado, menor fatia, adoção) só acontecem depois de fechado. Regras herdadas: nenhum agente contata o cliente; nunca inferir um passo do processo; persuasão honesta. | `.claude/skills/noc-operation-discovery/SKILL.md`; `KNOWLEDGE-BASE/CONTEXT/PATTERNS/product/operation-discovery.md` · 🟢 (commits `627969c7d`, `fc399a319` no histórico local) |
| Agente `consultor-de-erp` | **Toda análise pós-reunião passa por ele:** ficha do achado, impacto × esforço, linha de base, fit-gap (só "comprovado" conta como "atende"), farejar oportunidades. | `.claude/worktrees/consultor-de-erp-agent/.claude/agents/consultor-de-erp.md` · 🟡 lido numa worktree; não confirmei que já está em `origin/dev` |
| Agente `implantador` | Rascunha a proposta e as mensagens na voz do owner; prepara o mapa de pessoas leve e as respostas às objeções. Nunca envia. | `.claude/worktrees/consultor-de-erp-agent/.claude/agents/implantador.md` · 🟡 idem |
| Transcrição `noctus.transcription.*` | `noctus.transcription.transcribe` (arquivo local → texto, com segmentos); `noctus.transcription.batch` para vários arquivos. É o caminho padrão da plataforma. | ferramentas MCP do toolkit · 🟢 |
| Funil de vendas do Core | Cada etapa do funil comercial é um card em `website_leads`; ganhar e perder já registram movimento. | `products/core/backend/app/noc_funnel.py`; `products/core/backend/migrations/107_noc_funnel.sql` · 🟢 |
| Registro de oportunidades | A biblioteca de soluções por mercado (seção 9). Não criamos outro registro. | `project-history/consultoria/oportunidades.md` · 🟡 existe na worktree `noctus-audit-2026-12`; não confirmei em `origin/dev` |

---

## 2. O funil, ponta a ponta, com a mensagem de cada etapa

Regra de alinhamento: **a promessa do anúncio é a promessa da página, que é a abertura da reunião, que é a primeira linha da proposta.** Se um elo promete algo que o seguinte não entrega, o comparecimento e o fechamento caem.

| # | Etapa | Mensagem (o que a pessoa ouve) | O que **não** dizer | Evento (§7) |
|---|---|---|---|---|
| 1 | **Anúncio Meta** | Dor + promessa: "Quantos leads da sua imobiliária ficaram sem resposta ontem? A gente mapeia a sua operação de graça e mede, nos seus leads reais, quanto isso muda." CTA: "Agendar diagnóstico gratuito". | Preço; "IA" como herói; "consultoria"; resultado que não foi medido | `lead_captado` |
| 2 | **Página de agendamento** | Três passos: (1) conversa de 45–60 min sobre a sua operação; (2) um piloto curto, medido nos seus leads reais; (3) você vê o antes e depois e decide, sem compromisso. Formulário curto (qualificação, §3) + escolha do horário. | "Grátis por tempo limitado" ou urgência falsa (CDC, `sales-page-anatomy.md` §3); promessa de economia sem medida | `reuniao_agendada` |
| 3 | **Confirmação (WhatsApp)** | "Sua conversa está marcada para [data]. Para aproveitar melhor, traga três números: leads por mês, vendas por mês e quantas pessoas atendem. Quem decide sobre sistemas na imobiliária vai participar?" | Pressão; pedir documento ou dado de cliente final | `reuniao_confirmada` |
| 4 | **Reunião de diagnóstico** | "Hoje eu quero entender como a sua imobiliária funciona. Eu não vou te vender nada nesta conversa." Sai com **problema → tarefa → métrica** (§0.1) e a data de início do piloto. Ideia central: **a sua empresa vira um produto**. | Solução detalhada na hora; qualquer preço; "IA faz tudo" | `reuniao_realizada` / `no_show` |
| 5 | **Piloto curto (~14 dias)** | "Vamos rodar só essa tarefa nos seus leads reais e medir." Relatório curto no fim: linha de base × depois. | Configuração, prompts, mapa; promessa de resultado de vendas | `piloto_iniciado`, `piloto_concluido` |
| 6 | **Proposta** (apresentada ao vivo, PDF depois) | "Isto é o que medimos, isto é o que muda, e isto é o que custa." Primeiro a dor que ele trouxe, depois o que ele não sabia (§8). | Mapa de processo, configuração, prompts, plano de implantação (ficam internos, §5) | `proposta_apresentada` |
| 7 | **Fechamento** | Contrato de licença + implantação (e, se for o caso, operação gerenciada); datas de início e de go-live. | Desconto como reflexo; promessa fora do "comprovado" | `ganho` / `perdido` (motivo) |
| 8 | **Implantação** | "A partir de agora a gente trabalha com a sua equipe para pôr o sistema no ar até [data]." Começa a descoberta completa (paga). | — | `implantacao_iniciada`, `go_live` |

**Nome da oferta (para o `legal-advisor`):** recomendo **"Diagnóstico gratuito do sistema da sua imobiliária"** ou "Mapeamento gratuito da operação para o seu sistema". A palavra que carrega o peso é *sistema*. Nunca "consultoria", "assessoria de gestão" ou "plano de gestão". 🟡 (pergunta Q5)

---

## 3. Qualificação (antes de gastar uma reunião)

O diagnóstico gratuito custa horas do owner e uso de IA. Só agenda quem tem chance real de virar cliente sob medida. Quem não passa recebe o **white label** com preço público (Assistant ou SW), sem reunião.

| Critério | Pergunta no formulário | Passa | Não passa → |
|---|---|---|---|
| Mercado | "Sua empresa é uma imobiliária?" | sim | lista de espera de outros mercados |
| Tamanho | "Quantas pessoas atendem clientes?" · "Quantos leads por mês, mais ou menos?" | ≥ 3 pessoas **ou** ≥ 50 leads/mês 🟡 (Q2) | Assistant/SW autoatendimento |
| Decisor | "Quem decide sobre sistemas vai participar?" | sim | reagendar com o decisor |
| Ferramenta de imóveis | "Que sistema vocês usam para os imóveis?" | qualquer resposta (registra; P17 define se Vista é obrigatório) | — |

O formulário grava o consentimento de marketing que o Core já guarda (`website_leads.consent`, `products/core/backend/app/noc_funnel.py:163`). 🟢

---

## 4. Do encontro à proposta: SLA e checklist interno

### 4.1 SLA (proposta)

| Dia | O que acontece | Quem |
|---|---|---|
| D0 (dia da reunião) | Áudio transcrito (`noctus.transcription.transcribe`, `segmentos=True`), conferido e salvo na pasta privada; problema → tarefa → métrica registrado; card movido para "Diagnóstico feito"; datas do piloto e da apresentação gravadas no card | owner (sobe o áudio) + agente |
| D1–D2 | Termo de piloto assinado; WhatsApp conectado; agente configurado com o critério de qualificado da imobiliária; linha de base anotada; análise pelo `consultor-de-erp` (checklist 4.2, itens 3–9) | owner + agente |
| D3–D16 | **Piloto** (~14 dias): eventos medidos; exceções tratadas; horas registradas | owner + agente |
| D17 | Relatório do piloto (antes × depois); custo-para-servir e preço (§6); `implantador` rascunha a proposta | agente; owner revisa os números |
| D18 | Owner revisa e ajusta a proposta | owner |
| **D19–D20** | **Apresentação ao vivo** (30 min) na data marcada na reunião; PDF depois; configuração do piloto desligada se não fechar | owner |

Recomendação: na reunião, marcar já o início do piloto e a apresentação do resultado no calendário. Uma data marcada vale mais que "te mando por e-mail". 🟡 (Q1, Q9)

### 4.2 Checklist da análise pós-reunião

Pasta de trabalho do cliente: `~/.noctusai/private/consultor-de-erp/<org-slug>/diagnostico/<AAAA-MM-DD>/` (repositório privado, regra "Onde ficam os resultados" do `consultor-de-erp`). 🟡 **Conflito de caminho:** o procedimento `noc-operation-discovery` usa `~/.noctusai/private/discovery/<org-slug>/`. Recomendo um só caminho, o do `consultor-de-erp` (Q6).

| # | Item | Saída (artefato interno) | Feito por |
|---|---|---|---|
| 1 | Consentimento de gravação registrado (quem, quando, em que minuto do áudio) | linha no topo de `transcricao.md` | owner |
| 2 | Transcrição conferida: nomes de clientes finais e CPFs que apareceram ficam mascarados | `transcricao.md` | agente |
| 3 | Classificar **o caso da operação**: estruturada · parcial · inexistente (roteiro, bloco 2B) | `caso-e-necessidades.md` | `consultor-de-erp` |
| 4 | Classificar cada necessidade nos **quatro tipos** (a, b, c, d) e, no tipo c, a objeção | `caso-e-necessidades.md` | `consultor-de-erp` + `implantador` (objeções) |
| 5 | Fichas de achado (campos do agente: tipo, evidência, impacto medido ou estimado, causa, solução, impacto × esforço, linha de base, oportunidade) | `achados.md` (registro só-acréscimo da organização) | `consultor-de-erp` |
| 6 | Mapa AS-IS em papéis (nunca nomes) | `as-is.md` | `consultor-de-erp` |
| 7 | Lista de valor ordenada pelos quadrantes (ganho rápido → projeto → depois → fora) | `lista-de-valor.md` | `consultor-de-erp` |
| 8 | Fit-gap: atende (só "comprovado") · configuração · mudança de processo · construção · fora | `fit-gap.md` | `consultor-de-erp` |
| 9 | Linha de base (o "antes") com data e fonte de cada número; o que é relato fica marcado "relatado" | `linha-de-base.md` | `consultor-de-erp` |
| 10 | Entradas de preço completas (§6.1); faltou uma? vira pergunta ao cliente, nunca chute | `preco.md` | agente; owner aprova |
| 11 | Plano interno de implantação: fases, horas, riscos, dados a migrar | `plano-implantacao.md` | `consultor-de-erp` |
| 12 | Mapa de pessoas leve (quem vai resistir, por quê, por papel) | `pessoas.md` | `implantador` |
| 13 | Oportunidades: achado comum ao mercado vai, **anonimizado**, para `project-history/consultoria/oportunidades.md` | linha no registro público | `consultor-de-erp` |
| 14 | Rascunho da proposta (§5.2) na voz do owner, marcado RASCUNHO | `proposta-rascunho.md` | `implantador` |
| 15 | Conferência final: a proposta não promete nada fora do "comprovado"; nenhum número de ganho aparece como medido se foi estimado | nota no rascunho | owner |
| 16 | Card atualizado: oferta tipo `projeto`, `valor_unico` (implantação) e `valor_mensal` separados; card vai para "Proposta" | card no Core | owner |

Construção que outro cliente também usaria vai para o seed ou um órgão compartilhado, nunca cópia por cliente (`consultor-de-erp`, fit-gap passo 4). A proposta só promete construção com prazo se o tech-lead já aceitou a fatia. 🟢

---

## 5. O que o cliente vê e o que fica interno

### 5.1 Onde vai cada artefato

| Artefato | Cliente vê? | Onde fica |
|---|---|---|
| Áudio da reunião | não | privado; apagado depois da transcrição conferida (Q7) |
| Transcrição | não | privado |
| Caso da operação e tipos de necessidade | não (vira o tom da proposta) | privado |
| Fichas de achado, impacto × esforço | não | privado |
| Mapa AS-IS, TO-BE, catálogo de processos | **não** | privado |
| Matriz fit-gap | não | privado |
| Linha de base | **sim, só os 3–5 números do antes/depois** | privado (completa); a proposta mostra o resumo |
| Custo-para-servir, margem, faixa | **não, nunca** | privado |
| Plano de implantação (horas, configurações, prompts, agentes) | **não**; o cliente vê só as fases e as datas | privado |
| Mapa de pessoas | não, nunca | privado |
| Oportunidade de mercado (sem nome) | não | `project-history/consultoria/oportunidades.md` (público, anonimizado) |
| **Proposta** | **sim** | privado (cópia enviada) |
| Contrato de licença + implantação | sim | privado; modelo do `legal-advisor` |

### 5.2 Modelo da proposta (8–10 páginas ou uma página web privada)

1. **Capa:** "O sistema da [Imobiliária]" · data · validade (15 dias, Q8).
2. **O que ouvimos:** 3–5 frases nas palavras do cliente. Primeiro a dor que ele trouxe (tipo d).
3. **O que encontramos:** 2–3 achados que ele não via (tipo a), cada um com o custo em horas ou reais, marcado "estimado" quando for estimativa.
4. **Antes e depois:** tabela com a linha de base e o número **medido no piloto** (ex.: tempo da primeira resposta ao lead; leads qualificados; visitas confirmadas), mais a meta para os números que o piloto não cobriu, marcada "estimado".
5. **Como a sua empresa vai funcionar:** o dia a dia depois, em alto nível, por área (atendimento, funil, contratos, financeiro). Diz *o quê*, nunca *como*.
6. **O que está incluído:** módulos e integrações em uma lista; o que fica fora, dito com clareza.
7. **Por que agora / por que dá certo:** resposta às objeções do tipo c (§8): tempo, dinheiro, pessoas, confiança, prioridade, fracasso anterior.
8. **Prazo:** fases com datas (início, go-live, acompanhamento).
9. **Investimento:** implantação (valor único, forma de pagamento) e mensalidade, **separados**; o que a IA inclui (§6.4); reajuste.
10. **Licença e próximos passos:** "o software e as configurações são da NoctusAI; você recebe a licença de uso enquanto a assinatura vale"; o que acontece ao aceitar.

---

## 6. Preço por cliente (método)

### 6.1 Entradas que a reunião precisa colher

| Grupo | Entrada | Bloco do roteiro |
|---|---|---|
| Tamanho | pessoas que atendem; corretores; administrativo | 2 |
| Volume | leads/mês por canal; conversas de WhatsApp/dia; vendas e locações/mês; contratos/mês | 1, 3, 4, 6 |
| Carteira | imóveis ativos; sistema de imóveis | 5, 8 |
| Integrações | Vista ou outro CRM; portais; Meta; Google; banco/financeiro | 8 |
| Linhas de WhatsApp | quantos números a empresa usa | 4 |
| Esforço de implantação | caso da operação (estruturada/parcial/inexistente); dados a migrar; nº de processos | 2B, 5, 6, 7 |
| Capacidade de pagar | comissão ou faturamento mensal (faixa); quanto paga hoje em ferramentas | 7, 8, 12 |
| Valor | horas perdidas por semana; vendas perdidas por demora | 3, 6, 9 |

### 6.2 Custo-para-servir (por mês)

| Componente | Como calcular | Valor unitário hoje | Marca |
|---|---|---|---|
| IA da Julia | leads/mês × turnos por lead × custo por turno | ≈ R$ 0,07 por turno (US$ 0,012 × (PTAX 5,50 + 0,10) × 1,035) | 🟡 `cenarios-margem-ia.md` §3.1 |
| IA do SW (extrações, resumos) | chamadas/mês × custo por chamada | ≈ R$ 0,024 por chamada (US$ 1,95 ÷ 469 chamadas da One) | 🟡 idem §1.4 |
| Certidões | contratos/mês × certidões por contrato × custo | R$ 0,24–0,28 por consulta | 🟢 `modules/certidoes/cost_ledger.py:11-15` |
| Infraestrutura | base por cliente + linhas de WhatsApp (1 container WAHA por número) | cenário R$ 80 + R$ 25 por linha | 🔴 sem medida (`modelo-de-negocio-v0.md` §4.3) |
| Manutenção e suporte humano | horas/mês × valor-hora | valor-hora do owner | 🔴 (Q3) |
| Integrações | horas/mês de manutenção por integração | idem | 🔴 |

Impostos e gateway incidem sobre o preço: DAS 6% (15,5% sem Fator R) + Asaas cartão 2,99% ⇒ **8,99%**. 🟡 `modelo-de-negocio-v0.md` §4.3

### 6.3 Faixas de cliente, margem-alvo e piso

A faixa é a **maior** das três medidas. Margem-alvo = contribuição ÷ preço, depois de DAS, gateway, IA, infra e horas.

| Faixa | Pessoas que atendem | Leads/mês | Comissão/faturamento mensal | Margem-alvo |
|---|---|---|---|---|
| P | até 5 | até 80 | até R$ 50 mil | 70% |
| M | 6–20 | 80–400 | R$ 50–250 mil | 60% |
| G | 21–60 | 400–1.500 | R$ 250 mil–1 mi | 50% |
| XG | > 60 | > 1.500 | > R$ 1 mi | 40% |

🟡 limites e margens são proposta minha; o owner fixa (Q2). Assim o grande paga mais em reais com margem menor, e o pequeno paga menos com margem maior, como pede D4.

**Fórmulas**

- Mensalidade de custo: `M_custo = custo_para_servir ÷ (1 − 0,0899 − margem_alvo)`
- Teto de valor: `M_valor = 25% × ganho mensal quantificado` (horas economizadas × custo da hora + vendas a mais × comissão média), só com ganho marcado como estimado ou medido 🟡
- Piso mensal: **R$ 1.490** (topo da faixa do SW público; o sob medida nunca sai mais barato que o autoatendimento) 🟡 (Q3)
- **Mensalidade = max(piso, M_custo)**, conferida contra `M_valor`:
  - se `M_custo ≤ M_valor`: propor entre os dois, mais perto de `M_custo` na faixa G/XG e mais perto de `M_valor` na P/M;
  - se `M_custo > M_valor`: o escopo está grande para o ganho. Cortar escopo, faseá-lo, ou oferecer o white label. Não vender com prejuízo.
- Implantação: `I = horas × valor_hora × (1 + reserva) ÷ (1 − 0,0899)`, com reserva de 20% (operação estruturada ou parcial) ou 40% (operação inexistente, há processo a desenhar, ou há construção). Piso **R$ 5.000** 🟡 (acima dos R$ 4.000 recomendados para a implantação do SW público, `modelo-de-negocio-v0.md` §4.2).
- Pagamento da implantação: 50% na assinatura do contrato, 50% no go-live. Mensalidade começa no go-live. 🟡 (Q4)

**Exemplo (faixa M, números ilustrativos 🟡):** 12 pessoas, 300 leads/mês, 8 contratos/mês, 2 linhas de WhatsApp, valor-hora R$ 150.

| Item | Conta | R$/mês |
|---|---|---:|
| IA Julia | 300 × 12 turnos × 0,07 | 252 |
| IA SW | 2.000 chamadas × 0,024 | 48 |
| Certidões | 8 × 25 × 0,26 | 52 |
| Infra | 80 + 1 linha extra × 25 | 105 |
| Manutenção | 3 h × 150 | 450 |
| **Custo-para-servir** | | **907** |
| `M_custo` (margem 60%) | 907 ÷ 0,3101 | **2.925** |
| Implantação | 30 h × 150 × 1,2 ÷ 0,9101 | **5.933** |

Se a reunião mostrou ~1 venda a mais por mês por resposta rápida (comissão média R$ 15 mil), `M_valor` ≈ R$ 3.750 e a mensalidade de ~R$ 2.900 se sustenta. Sem esse ganho, só com horas poupadas, o teto cai e o método manda fasear.

### 6.4 Como a IA entra (P28)

| Opção | Na proposta | Recomendação |
|---|---|---|
| **IA inclusa com uso justo** (P28-B) | "IA inclusa até ~X atendimentos/mês". O limite é 3× o volume estimado na reunião; o custo estimado já está no custo-para-servir. Acima disso, a NoctusAI avisa e conversa. | **Recomendada para o sob medida:** o cliente premium compra resultado e não quer conta variável. O uso é medido por organização em `ai_usage`. 🟡 |
| Franquia + créditos (P28-A) | mensalidade + franquia em reais + recarga com margem 0,5 | Fica para o white label (`cenarios-margem-ia.md` §5.1). |

A IA roda com a chave da NoctusAI, nunca com a do cliente (`modelo-de-negocio-v0.md`, adendo). Revisão do uso no dia 60 e a cada renovação; a cláusula de reajuste por uso vai no contrato (`legal-advisor`). 🟢

---

## 7. Métricas por etapa (cada etapa é um evento)

### 7.1 Etapas no funil do Core

O funil do Core tem etapas que são linhas editáveis (`novo`, `contatado`, `qualificado`, `proposta`) e os resultados `ganho` e `perdido` com motivo. Cada movimento grava uma linha em `pipeline_movimentos`. 🟢 `107_noc_funnel.sql:140-147`; `noc_funnel.py:60-152`

| Etapa do playbook | Card no Core | Regra que o Core já aplica | Lacuna |
|---|---|---|---|
| Lead do anúncio | `novo` (entrada automática por gatilho) | — | 🔴 `website_leads.source` só aceita `waitlist`, `brief`, `contact`, `signup_intent` (`052_website.sql:71`); falta uma origem "anúncio/agendamento". O `utm` já é gravado. |
| Reunião agendada | `contatado` | exige WhatsApp ou e-mail | 🟡 recomendo uma etapa "Reunião agendada" (linha nova, sem código) |
| Diagnóstico feito | `qualificado` | exige responsável | 🟡 etapa "Diagnóstico feito"; data prometida em `proxima_acao_em` |
| Piloto em curso (revisão 5) | linha nova "Piloto" | — | 🟡 etapa nova, sem código; fim do piloto em `proxima_acao_em` |
| Proposta apresentada | `proposta` | exige oferta com tipo e valor | `oferta_tipo='projeto'`, `valor_unico` e `valor_mensal` separados 🟢 `107_noc_funnel.sql:130-135` |
| Fechado | ação `ganhar` | grava `ganho` no histórico | 🔴 a ponte ganho → assinatura não existe (`NOC-REMEDIATE[core-funnel-ganho-bridge]`, `noc_funnel.py:125-132`) |
| Não comparecimento / perda | `perdido` com motivo | motivos: caro, sem orçamento, outra solução, parou de responder, fora do perfil… | 🟡 falta o motivo "não compareceu" |

**Do card ganho à assinatura, hoje:** o owner registra a venda pelo admin com `onboard_manual` (`billing_subscriptions`, rotas em `routers/billing_admin.py:313-350`). 🟢 A mensalidade sob medida exige um plano por cliente ou um preço próprio na assinatura; 🔴 não confirmei se `onboard_manual` aceita preço por organização. A **implantação não tem como ser cobrada pela plataforma** (sem cobrança avulsa, E-16, `050_billing_gateways.sql:88`) 🔴. Enquanto isso, a cobrança da implantação é uma decisão do owner com o `accountant` (Q4).

### 7.2 Métricas

| Métrica | Definição | Fonte |
|---|---|---|
| Custo por lead | gasto Meta ÷ leads captados | relatório de conta Meta Ads 🔴 (a conta de anúncios da própria NoctusAI ainda não está ligada) + cards `novo` |
| Taxa de agendamento | reuniões agendadas ÷ leads | movimentos para "Reunião agendada" |
| **Custo por reunião agendada** | gasto Meta ÷ reuniões agendadas | idem |
| **Comparecimento** | reuniões realizadas ÷ agendadas | movimentos + motivo "não compareceu" |
| Custo do diagnóstico | horas do owner × valor-hora + custo de IA da análise **e do piloto**, por reunião | 🔴 sem registro de horas (`modelo-de-negocio-v0.md` §8) |
| **Conversão para piloto** | pilotos iniciados ÷ reuniões realizadas | movimentos `piloto_iniciado` 🔴 (etapa nova) |
| **Piloto com ganho medido** | pilotos em que a métrica combinada melhorou ÷ pilotos concluídos | relatório do piloto; eventos de valor do Assistant 🟡 em construção |
| **Taxa de proposta** | propostas apresentadas ÷ reuniões realizadas | movimentos para `proposta` |
| SLA cumprido | propostas apresentadas até a data prometida ÷ propostas | `proxima_acao_em` × data do movimento |
| **Fechamento** | ganhos ÷ propostas | ação `ganhar` |
| **Ticket médio** | implantação média e mensalidade média, **nunca somadas** | `valor_unico`, `valor_mensal` dos ganhos |
| Ciclo de venda | dias do lead ao ganho | `entrada` → `ganho` |
| CAC | (gasto Meta + custo dos diagnósticos) ÷ ganhos | acima |
| Payback | CAC ÷ contribuição mensal do cliente | `preco.md` |
| Motivos de perda | distribuição | `motivo_perda_codigo` |
| Do ganho ao go-live | dias | 🔴 evento não existe |

Alvos (proposta 🟡, o owner fixa depois de 10 reuniões): comparecimento ≥ 70%; proposta ≥ 80% das realizadas; fechamento ≥ 25%; SLA ≥ 90%.

---

## 8. Os quatro tipos de necessidade e como a proposta responde

O roteiro faz aparecer cada tipo (blocos 9–10). Eles casam com os tipos de achado do `consultor-de-erp`.

| Tipo | O que é | Tipo de achado | Como surge na reunião | Como a proposta responde |
|---|---|---|---|---|
| **(a)** Precisa e não sabe | o problema existe e ninguém viu | escondido | números que não fecham: leads × respostas, contratos × retrabalho, tempo da primeira resposta | seção "O que encontramos": o problema com o custo dele, nas palavras e números do próprio cliente |
| **(b)** Sabe e não sabe como | conhece o gargalo, não tem saída | conhecido sem solução | "a gente sabe que demora, mas não tem jeito" | seção "Como a sua empresa vai funcionar": o resultado e o antes/depois, sem o método |
| **(c)** Sabe, sabe como, e não faz | há uma objeção escondida | conhecido com solução | "a gente já tentou…", "um dia a gente vai…" | seção "Por que agora / por que dá certo", uma resposta por objeção (abaixo) |
| **(d)** A dor explícita | o motivo de ter clicado no anúncio | qualquer | a primeira resposta do bloco 9 | primeira linha da proposta e primeiro ganho rápido da implantação |

| Objeção (tipo c) | Resposta honesta na proposta |
|---|---|
| Tempo | a implantação é feita por nós; o que se pede da equipe, em horas por semana |
| Dinheiro | payback calculado com os números dele; implantação em parcelas; fases |
| Pessoas | o que os agentes e as automações passam a fazer; ninguém novo para contratar |
| Confiança | o que é comprovado em produção (só isso); acompanhamento pós go-live; a licença pode ser cancelada no fim do período |
| Prioridade | o custo de esperar: o número da linha de base × meses |
| Fracasso anterior | o que foi diferente daquela vez (sistema, implantação, adoção) e como o plano cobre cada ponto |

Regra: nenhuma resposta promete o que os dados não sustentam; sem pressão e sem urgência falsa (`noc-operation-discovery`, guardrails). 🟢

### 8.1 O caso da operação

| Caso | Sinal no roteiro (bloco 2B) | O que a proposta vende |
|---|---|---|
| **Estruturada** | existe passo a passo, responsáveis e um sistema | otimizar a operação que existe (fit-gap sobre o que roda hoje) |
| **Parcial** | cada um faz do seu jeito; planilhas paralelas | padronizar e levar para o sistema |
| **Inexistente** | não há etapas definidas; tudo depende do dono | **desenhar e estruturar a operação dentro do sistema**, como configuração da plataforma, a partir do modelo padrão do mercado (seção 9) |

Cuidado jurídico: "estruturar a operação" fica perto de consultoria de gestão. Na proposta, sempre "**configuração do sistema com o processo padrão para imobiliárias**". O `legal-advisor` revisa a frase (Q5). 🟡

---

## 9. O diagnóstico como ativo de conhecimento

### 9.1 Por que o diagnóstico é gratuito

Cada diagnóstico produz conhecimento, **mesmo quando não fechamos**: achamos um problema e planejamos uma solução que serve a outras empresas do mesmo mercado, inclusive ao concorrente de quem não fechou. Cada diagnóstico é uma porta de entrada para um mercado. 🟢 owner disse

### 9.2 A biblioteca de soluções por mercado

- **É o registro de oportunidades do `consultor-de-erp`**: `project-history/consultoria/oportunidades.md`. Não existe outro registro. 🟢 owner disse
- Regras do registro (do agente): sem nome de cliente nem dado pessoal; a dor em uma frase; onde apareceu, anonimizado; a solução que viraria produto; a evidência; o status. **Uma oportunidade só é confirmada no 2º cliente**; até lá é "possível" e nunca aparece fora como produto pronto.
- Proposta de acréscimo ao formato (para o tech-lead rotear ao dono do agente): dois campos, **`mercado`** (ex.: imobiliárias) e **`solução padrão`** (o processo ou módulo que resolve). Com eles, o registro vira a biblioteca por mercado sem um arquivo novo. 🟡
- Item 13 do checklist (§4.2) alimenta o registro depois de **toda** reunião, fechada ou não.
- O processo padrão do mercado, montado a partir das oportunidades confirmadas, é o que se vende ao cliente sem operação (§8.1).

### 9.3 Mapa de mercado: o que o próximo agente precisa entregar

Objetivo: vender a solução de um mercado ao mercado inteiro, não só ao lead que veio do anúncio. Esta é a especificação de entrada para um agente de pesquisa de mercado **que será criado depois** (não criado aqui).

| Entrega | Conteúdo | Onde fica |
|---|---|---|
| Mapa do mercado | tamanho (número de empresas por cidade/região), como o mercado se organiza, quem são os fornecedores de sistema (Kenlo, Jetimob, Vista/Loft, Imobzi…) e com que preço público | repositório (dado público, sem pessoa) |
| Segmentos | ex.: venda × locação × lançamentos; boutique × rede; por número de corretores | repositório |
| Empresas (players) | razão social e nome fantasia, cidade, tamanho estimado (corretores, imóveis anunciados nos portais), sistema provável, se anuncia na Meta (Biblioteca de Anúncios), presença digital | **privado** se tiver contato de pessoa; repositório só com dado de empresa |
| Operação e dores prováveis por segmento | hipóteses tiradas das oportunidades do registro (9.2), cada uma marcada 🟡 até ser confirmada em diagnóstico | repositório |
| Lista de abordagem | empresa, segmento, gancho (a dor provável), canal público, prioridade | privado |

Regras para o agente futuro: só fonte pública e citada; dado de pessoa (nome, telefone de corretor) só contato profissional público, com base legal confirmada pelo `legal-advisor` (prospecção B2B, opção de sair); nenhuma abordagem é enviada por agente: o owner aprova o texto e envia; produtos dormentes ficam fora. 🟡

---

## 10. Jurídico e LGPD (resumo; o `legal-advisor` revisa)

- O diagnóstico é **pré-venda gratuita** de software; sem contrato, sem cobrança, sem "consultoria". 🟢
- **Gravação:** consentimento falado no início, repetido com o gravador ligado, de **cada** participante (roteiro, bloco 0). Quem recusa: o owner anota à mão. 🟢 owner disse
- **Finalidade:** preparar a proposta e, de forma anonimizada, melhorar a solução para o mercado (9.2). Dizer as duas na frase de consentimento. 🟡
- **Armazenamento:** áudio e transcrição em `~/.noctusai/private/consultor-de-erp/<org-slug>/diagnostico/` (repositório privado). Nunca no repositório público, em commit, em mensagem entre sessões ou em card do Core. 🟢
- A transcrição passa pelo servidor de transcrição da própria plataforma; 🔴 não verifiquei por quanto tempo o serviço guarda o arquivo enviado.
- **Retenção:** apagar o áudio depois de conferida a transcrição; transcrição de quem não fechou apagada em 90 dias (o que foi aprendido fica só anonimizado no registro). 🟡 (Q7)
- Pedir que não citem nome ou CPF de clientes finais na reunião; se aparecer, mascarar na transcrição (checklist item 2).
- Licença: software, configurações e prompts são da NoctusAI; o cliente recebe licença de uso. Vai no contrato e na proposta. 🟢
- **Piloto (revisão 5):** tratamos dados reais de leads como **operador**; o termo de piloto traz instrução documentada, sigilo, proibição de uso próprio e eliminação no fim. Nenhum lead de um piloto é usado em outro cliente. 🟡 base: `operacao-gerenciada.md` §5

---

## 11. Perguntas para o owner (curtas, com opções)

**Lote 1 — o funil**

**Q1. Prazo da proposta prometido na reunião?**
a) 5 dias úteis, apresentação ao vivo marcada na hora **(rec.)** · b) 3 dias úteis · c) 7 dias úteis, por e-mail
→ Muda: a carga de trabalho por semana e a taxa de SLA cumprido.

**Q2. Quem ganha reunião, e as faixas P/M/G/XG?**
a) ≥ 3 pessoas ou ≥ 50 leads/mês; faixas e margens da §6.3 **(rec.)** · b) só faixa M para cima · c) qualquer imobiliária
→ Muda: o custo por cliente ganho e quantas horas suas o diagnóstico consome.

**Q3. Valor-hora e pisos?**
a) informar o valor-hora; piso mensal R$ 1.490 e implantação R$ 5.000 **(rec.)** · b) piso mensal R$ 990 (igual ao SW público)
→ Muda: todos os preços; sem valor-hora a manutenção e a implantação não têm base.

**Q4. Cobrança da implantação e início da mensalidade?**
a) 50% no contrato + 50% no go-live; mensalidade no go-live **(rec.)** · b) 100% no contrato · c) em 3 parcelas
→ Muda: o caixa; e enquanto não houver cobrança avulsa na plataforma (E-16), como emitir a cobrança e a nota (com o `accountant`).

**Lote 2 — jurídico e dados**

**Q5. Nome da oferta e frase do caso "sem operação"?**
a) "Diagnóstico gratuito do sistema da sua imobiliária" + "configuração do sistema com o processo padrão para imobiliárias" **(rec.)** · b) "Mapeamento gratuito da operação"
→ `legal-advisor` revisa a escolhida.

**Q6. Uma pasta privada por cliente?**
a) `~/.noctusai/private/consultor-de-erp/<org>/` para tudo **(rec.)** · b) `~/.noctusai/private/discovery/<org>/` (caminho do `noc-operation-discovery`)
→ Muda: um dos dois documentos é corrigido para apontar para o outro.

**Q7. Retenção do que foi gravado?**
a) áudio apagado após a transcrição; transcrição de quem não fechou apagada em 90 dias **(rec.)** · b) guardar tudo 12 meses
→ `legal-advisor` confirma.

**Q8. Validade da proposta e fidelidade?**
a) proposta vale 15 dias; contrato mínimo de 12 meses na mensalidade **(rec.)** · b) sem prazo mínimo
→ Muda: o contrato e a previsibilidade da receita.

**Lote 3 — o piloto (revisão 5)**

**Q9. Duração do piloto gratuito?**
a) 14 dias corridos **(rec.)** · b) 7 dias · c) 30 dias
→ Muda: o custo de venda por cliente e a força do número medido (poucos dias, poucos leads).
✅ **Resposta do owner (11/12/2026):** manter ~14 dias como estimativa até termos dados reais (One, a própria Noctus e outros projetos) medindo o trabalho de verdade. A duração muda conforme a metodologia melhora ou piora; revisar com os números medidos.

**Q10. Em que WhatsApp o piloto roda?**
a) no número da imobiliária, com o risco do canal não oficial dito por escrito **(rec. até haver Cloud API)** · b) só em número novo de teste · c) só pela Cloud API oficial
→ Muda: o realismo do número medido contra o risco de banimento do número do cliente.
✅ **Resposta do owner (11/12/2026):** (a) número da imobiliária. Hoje o número da One e o nosso são o mesmo, então não há outro número a providenciar agora: a conexão atual da Julia serve para teste, desenvolvimento e até o início de produção, validando na vida real. A troca de número/Cloud API fica para depois.

---

## Fontes

- `project-history/plans/modelo-de-negocio/modelo-de-negocio-v0.md` (§0, §2, §4.2–4.3, §8, adendo) 🟢
- `project-history/plans/modelo-de-negocio/cenarios-margem-ia.md` (§1.4, §3.1, §5.1) 🟢
- `project-history/plans/modelo-de-negocio/perguntas-para-o-owner.md` (P4, P17, P18, P28) 🟢
- `.claude/skills/noc-operation-discovery/SKILL.md`; `KNOWLEDGE-BASE/CONTEXT/PATTERNS/product/operation-discovery.md` 🟢
- `.claude/worktrees/consultor-de-erp-agent/.claude/agents/consultor-de-erp.md` e `implantador.md` 🟡 (worktree)
- `products/core/backend/app/noc_funnel.py`; `products/core/backend/migrations/107_noc_funnel.sql`; `052_website.sql:71` 🟢
- `KNOWLEDGE-BASE/CONTEXT/PATTERNS/product/sales-page-anatomy.md` §3 (limites do CDC) 🟢

**Não verificado:** se os agentes `consultor-de-erp` e `implantador` e o registro `oportunidades.md` já estão em `origin/dev` (li em worktrees); se `onboard_manual` aceita preço por organização; retenção do servidor de transcrição; custo real de infraestrutura por cliente; turnos por lead da Julia fora da One (usei 12, suposição); fontes externas: nenhuma nova foi buscada nesta rodada (os preços de mercado citados vêm do `modelo-de-negocio-v0.md` §4.1, todos 🟡).
