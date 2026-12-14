# Cenários de margem da IA — créditos de IA da NoctusAI

> Autor: agente `accountant` (somente leitura no código) · 2026-12-11 · rascunho para o owner.
> **Vale para:** 2026–2027, Simples Nacional Anexo III (Fator R ≥ 28%), primeira faixa (RBT12 ≤ R$ 180 mil), gateway Asaas, provedores de IA pagos no cartão em US$.
> Legenda: 🟢 verificado no código · 🟡 premissa declarada · 🔴 aberto (precisa de confirmação; CRC onde indicado).

## 0. Resumo para o owner

- **O medo de "IA cara" não se confirma com o uso real de hoje.** Com margem de 50%, a One pagaria cerca de **R$ 25 por mês** de IA somando SW e Julia. Isso é 1,9% do plano SW (R$ 990). Mesmo um cliente que use 5 vezes mais pagaria cerca de R$ 127.
- **"50% sobre o custo" é exatamente o que a fórmula entrega.** Com `margin = 0,5`, sobram R$ 30 de cada R$ 100 de IA vendidos depois de pagar DAS, gateway, IOF e câmbio. Esses R$ 30 são 50% do custo real (R$ 61). Como margem sobre a receita, são 30%.
- **A aba "Margem" do Core vai mostrar um número maior que o real**, cerca de 42% em vez de 30%. Ela calcula o custo sem IOF, sem o colchão de câmbio, sem DAS e sem gateway (§5).
- **Recomendação:** manter margem 0,5 na recarga e incluir uma franquia no plano: **R$ 20/mês no Assistente e R$ 50/mês no SW**. Revisar no dia 60 com o uso medido.

## 1. Entradas verificadas

### 1.1 Fórmula de preço 🟢

`products/core/backend/app/services/credits/pricing.py:1-14, 92-105`

```
preço_R$ = custo_US$ × (PTAX + fx_buffer) × (1 + IOF + imposto_importação)
           ÷ (1 − simples − taxa_gateway) × (1 + margem)
créditos = preço_R$ ÷ 0,01
```

A versão 1 foi semeada em `migrations/093_credit_wallets.sql:56-63` com estes valores:

| Parâmetro | Valor |
|---|---|
| margem | 1,0 |
| fx_buffer | R$ 0,10 |
| IOF | 3,5% |
| imposto_importação | 0 |
| simples | 6% |
| taxa_gateway | 3,99% (Stripe) |

Este estudo usa taxa de gateway de **2,99% (Asaas, cartão)**, que exige uma versão nova da tabela. Pix custa R$ 1,99 fixo, cerca de 2% numa recarga de R$ 100. A diferença entre as duas taxas muda o resultado em menos de R$ 0,40 por R$ 100.

### 1.2 Custo por token 🟢

O custo por token vem de `seed/lib/backend/noctusai_lib/integrations/llm/models.py`, e o cálculo é feito em `usage.py:340-375`.

| Modelo | US$ por 1M tokens de entrada | US$ por 1M tokens de saída |
|---|---|---|
| claude-sonnet-5 / 5-5 | 2 | 10 |
| claude-haiku-4-5 | 1 | 5 |
| claude-opus-5 | 5 | 25 |
| gpt-4o-mini | 0,15 | 0,60 |

### 1.3 Premissa de modelo e divisão de tokens 🟡

Os totais de tokens recebidos não separam entrada de saída nem informam o modelo. Este estudo assume **85% entrada / 15% saída**, típico de extração, classificação e chat com histórico, sem cache.

| Cenário | Modelo | US$ por 1M tokens |
|---|---|---|
| Base | Sonnet 5 | 3,20 |
| Barato | Haiku 4.5 | 1,60 (metade da base) |
| Caro | Opus 5 | 8,00 (2,5× a base) |

Os modelos mais citados no código de `agents` e `social-wiring` são haiku-4-5, sonnet-5 e sonnet-5-5. O custo real em US$ já existe por linha em `ai_usage.cost_usd`, que substitui esta premissa no teste de 30 dias.

### 1.4 Uso real em produção, últimos 30 dias (dado fornecido; não consultei produção de novo)

| Perfil | Origem | Tokens/mês | Custo base (Sonnet) |
|---|---|---:|---:|
| Leve | Nós no Limiar: SW, 7 chamadas | 17.891 | US$ 0,06 |
| Típico | One: SW 609.728 (469 chamadas) + agents/Julia 219.182 (59 chamadas) | 828.910 | US$ 2,65 (SW 1,95 · Julia 0,70) |
| Pesado | 5× a One | 4.144.550 | US$ 13,26 |

A org NoctusAI (19,7M tokens em `agents`) é uso interno e de avaliações. Ela não entra como cliente.

Câmbio nominal usado: PTAX R$ 5,50, o mesmo de `gross_margin()` no código.

## 2. Quatro margens: o que o cliente paga e o que sobra para nós

**Multiplicador** = quantos reais o cliente paga por US$ 1 de custo do provedor (gateway 2,99%). As colunas "Conta" estão em R$ por mês, modelo base.

| Margem | Multiplicador (R$ por US$) | Conta leve | Conta típica | Conta típica: SW / Julia | Conta pesada |
|---|---:|---:|---:|---:|---:|
| 0,3 | 8,28 | 0,47 | 21,96 | 16,15 / 5,81 | 109,80 |
| **0,5** | **9,55** | **0,55** | **25,34** | **18,64 / 6,70** | **126,69** |
| 1,0 (versão 1 atual) | 12,74 | 0,73 | 33,79 | 24,85 / 8,93 | 168,93 |
| 1,5 | 15,92 | 0,91 | 42,23 | 31,06 / 11,17 | 211,16 |

Sensibilidade ao modelo: com Opus, as contas ficam 2,5 vezes maiores (típico a 0,5 ≈ R$ 63). Com Haiku, caem pela metade (≈ R$ 12,70).

### 2.1 O que sobra de cada R$ 100 de IA vendidos

O custo do provedor inclui IOF e o câmbio a PTAX + R$ 0,10.

| Margem | DAS 6% | Gateway 2,99% | Custo provedor + IOF + câmbio | **Líquido** | Líquido com câmbio do cartão a PTAX +5% | Aba "Margem" mostraria |
|---|---:|---:|---:|---:|---:|---:|
| 0,3 | 6,00 | 2,99 | 70,01 | **21,00** | 18,81 | 33,6% |
| **0,5** | 6,00 | 2,99 | 60,67 | **30,34** | 28,44 | 42,4% |
| 1,0 | 6,00 | 2,99 | 45,50 | **45,51** | 44,08 | 56,8% |
| 1,5 | 6,00 | 2,99 | 36,40 | **54,61** | 53,47 | 65,5% |

Como ler a tabela:

- Margem 0,5 entrega **lucro = 50% do custo real** (30,34 ÷ 60,67). Margem 1,0 entrega 100% do custo real. A fórmula gera margem sobre o custo já depois dos impostos, como o owner pediu.
- **Risco do câmbio** 🟡: o colchão de R$ 0,10 cobre só cerca de 1,8% de spread. O spread real do cartão PJ não foi verificado (§6). Com spread de 5%, a margem 0,5 cai de R$ 30 para R$ 28. Ainda dá lucro.
- **Risco tributário na importação do serviço de IA** 🔴: hoje a tabela usa `import_tax_rate = 0`, e o código e o plano do CNPJ já dizem que o contador precisa confirmar. O pagamento a Anthropic/OpenAI é importação de serviço. Podem incidir PIS/Cofins-Importação, que ficam fora do DAS (LC 123 art. 13 §1º XII), ISS na importação (LC 116 art. 1º §1º) e, conforme o enquadramento, IRRF e CIDE.
  - Com preço **não** atualizado e margem 0,5: se esses tributos somarem 10% do custo, o líquido cai de R$ 30,34 para R$ 24,47. Se somarem 20%, cai para R$ 18,61.
  - Margem 0,5 aguenta esse choque. Margem 0,3 quase zera.
  - Quando o contador fixar o número, basta uma versão nova da tabela.

## 3. IA como % do preço do plano: quando começa a assustar

Preços recomendados de `modelo-de-negocio-v0.md`: Assistente R$ 147, SW R$ 990. Valores com margem 0,5 e modelo base.

| Perfil | SW: IA/mês | % de R$ 990 | Assistente (Julia): IA/mês | % de R$ 147 |
|---|---:|---:|---:|---:|
| Leve | R$ 0,55 | 0,1% | ≈ R$ 0,20 (estimado) | 0,1% |
| Típico (One) | R$ 18,64 | 1,9% | R$ 6,70 | 4,6% |
| Pesado (5×) | R$ 93,20 | 9,4% | R$ 33,50 | 22,8% |
| Pesado em Opus | R$ 233 | 23,5% | R$ 84 | 57% |

Faixas de percepção (🟡 julgamento meu, não norma; não achei benchmark brasileiro publicado com essa métrica):

| IA como % do plano | Percepção provável |
|---|---|
| Até ~10% | "Incluso, detalhe" |
| 10–25% | "Percebo, mas vale" |
| Acima de ~25% | "Assusta" |

Nessas faixas:

- **O risco real é o Assistente pesado.** O plano barato (R$ 147) torna qualquer volume de Julia visível. O SW só assusta com modelo caro e uso pesado.
- **A escolha do modelo pesa mais que a margem.** Ir de 0,5 para 1,0 multiplica a conta por 1,33. Ir de Sonnet para Opus multiplica por 2,5.

### 3.1 Comparação por unidade

O custo médio de uma chamada da Julia da One é de cerca de 3.700 tokens, ou US$ 0,012.

| Oferta | Preço por unidade | Fonte |
|---|---|---|
| **Julia (nossa), margem 0,5** | ≈ **R$ 0,11 por turno** (R$ 0,15 com margem 1,0) | cálculo acima |
| Chamada SW (nossa), margem 0,5 | ≈ R$ 0,04 | cálculo acima |
| RD Station, Criador de Agentes de IA | 1.000 execuções grátis/mês; depois **R$ 0,08 por execução**, cobrado após o uso; sem acumular para o mês seguinte | [RD Station](https://www.rdstation.com/produtos/solucoes-integradas/criador-de-agentes-de-ia/), acesso 2026-12-11 · [órgão oficial: página do fornecedor] |
| Kommo | Plano Pro US$ 45/usuário com 2.250 créditos/usuário; ≈ 15 créditos por resposta do agente de IA; pacote Starter de créditos US$ 29/mês (≈ 64% do preço do assento) | [Kommo](https://www.kommo.com/br/blog/preco-kommo-ia/), página de 2026-06-01, acesso 2026-12-11 · [página do fornecedor] |
| Intercom Fin | US$ 0,99 por resolução (≈ R$ 5,40), além do assento | [Sacra](https://sacra.com/chat/h/7f39c72f-ad40-412b-a772-5f09037931c9) · [Kommunicate](https://www.kommunicate.io/blog/ai-customer-service-pricing-models/), acesso 2026-12-11 · [publicação técnica; não confirmei na página da Intercom] |
| HubSpot | Créditos: blocos de 1.000 créditos/mês por US$ 10 | [HubSpot](https://blog.hubspot.com/website/ai-credits-buyers-guide), acesso 2026-12-11 · [fornecedor] |
| Faixa de mercado | Add-ons de IA tipo copiloto custavam **30–110% acima** do preço base do assento (dados de julho de 2024) | [L.E.K.](https://www.lek.com/sites/default/files/insights/pdf-attachments/future-role-ai-pricing.pdf) · [publicação de consultoria] |

Blip e Zenvia não publicam preço; só por proposta comercial.

**Leitura:** mesmo com margem 1,0, nossa IA custa ao cliente uma fração do que o mercado cobra. O turno da Julia sai na ordem da RD, e muito abaixo da Intercom. Os add-ons de mercado ficam em 30–110% do assento; nós ficamos em 2–5% no uso típico. Há espaço para margem maior. Pelo medo do owner, a vantagem pode ser usada para **parecer "IA inclusa"**, em vez de cobrar mais.

## 4. Franquia: quanto incluir para ~80% nunca recarregar

**Limite dos dados:** temos 2 clientes, então não dá para medir o percentil 80. Até haver dados, a regra provisória é **franquia ≈ 2,5–3× o uso típico** (🟡). O uso de IA por cliente costuma ser assimétrico: poucos usam muito. A regra deve ser substituída pelo P80 real no dia 60.

Proposta, com margem 0,5:

| Plano | Franquia (R$ de IA/mês) | Equivale a | Custo se usada toda (IOF e câmbio incl.) | Custo no uso típico | % do plano (uso total) |
|---|---:|---|---:|---:|---:|
| Assistente (R$ 147) | **R$ 20** | ~650 mil tokens Sonnet ≈ 175 turnos da Julia (3× a One) | R$ 12,13 | ≈ R$ 4,05 | 8,3% |
| SW (R$ 990) | **R$ 50** | ~1,6M tokens ≈ 1.250 chamadas SW (2,7× a One) | R$ 30,34 | ≈ R$ 11,30 | 3,1% |

Regras da franquia:

- **Franquia não acumula de um mês para o outro**, como na RD. O que não é usado vira margem.
- Mostrar a franquia em reais, não em créditos ("R$ 20 de IA inclusos").
- DAS e gateway já incidem sobre o preço do plano, então não há custo extra na franquia além do provedor.
- 🔴 A franquia por ciclo ainda não existe no código (`modelo-de-negocio-v0.md` linhas 50 e 192). Hoje só existe o lançamento `grant` manual.

## 5. Recomendação e o teste de 30 dias

### 5.1 Recomendação

1. **Margem 0,5 na recarga**, como o owner decidiu. Ela cobre o choque de câmbio e um choque tributário de até ~20% no custo e ainda dá lucro. Gravar como **versão 2** da `credit_pricing`, com gateway 0,0299. Não mexer na versão 1: ela é só-acréscimo.
2. **Franquia incluída no plano:** R$ 20 no Assistente, R$ 50 no SW. O cliente percebe a IA como inclusa, e a margem real vem da franquia não usada e das recargas.
3. **O controle de preço que importa é o modelo, não a margem.** Fixar Sonnet/Haiku como padrão no Assistente. Opus só com recarga explícita.
4. **Revisar no dia 60:** P80 do uso por plano, margem líquida real e versão do Simples por faixa. `simples_rate` precisa subir quando o RBT12 passar de R$ 180 mil (Anexo III, 2ª faixa) — CRC confirma.

### 5.2 O teste de 30 dias (concessão de ~100 em créditos para SW e Assistente da One)

| Unidade da concessão | Créditos | Custo coberto com margem 0,5 | Em uso típico da One |
|---|---:|---:|---|
| US$ 100 | R$ 550 = 55.000 créditos (`credits_for_usd_grant` converte a PTAX, preço de varejo, sem margem) | US$ 57,6 | ≈ 22 meses |
| R$ 100 | 10.000 créditos | ≈ US$ 10,5 | ≈ 4 meses |

**Nos dois casos o saldo não acaba em 30 dias.** O teste mede margem e padrão de uso, não esgotamento. Para testar a recarga, conceder o valor da franquia proposta (R$ 20 + R$ 50).

O que medir:

| # | Métrica | Fonte |
|---|---|---|
| 1 | Custo real em US$ e tokens por produto, recurso e modelo | `ai_usage.cost_usd`, `model`, `input_tokens`/`output_tokens` (substitui a premissa 85/15 e Sonnet) |
| 2 | Créditos debitados × custo, por produto | `credit_entries` / aba Margem |
| 3 | **Margem líquida recalculada à mão:** receita − custo × (1 + IOF) × (câmbio da fatura do cartão ÷ PTAX) − 6% − 2,99% | aba Margem não mostra; ver §6 |
| 4 | Câmbio efetivo da fatura do cartão PJ × PTAX do dia | fatura do cartão |
| 5 | Custo por turno da Julia e por chamada SW, distribuição diária e picos | `ai_usage` |
| 6 | Dias até a franquia simulada (R$ 20 / R$ 50) acabar | `ai_usage` |
| 7 | Chamadas recusadas por saldo (402) | logs |

## 6. Lacunas e o que precisa mudar

1. **A carteira é por org, não por produto** 🟢 (`credit_wallets.org_id` é a chave primária). Uma franquia "R$ 20 do Assistente + R$ 50 do SW" cai num saldo só. O SW pode consumir a franquia do Assistente, e a conta por plano fica cega.
   - **Precisa:** sub-saldo ou "bolso" por produto na mesma carteira (`credit_entries.product` + saldo por produto), ou franquia marcada por produto com ordem de consumo definida.
2. **O uso da Julia é atribuído ao produto `agents`, não ao produto assinado** 🟢.
   - `ai_usage.product` vem do produto do *processo* (`seed/.../llm/attribution.py:14-16, 74-77`, `set_default_product` em `create_product_app`).
   - O classificador do Assistente (`products/assistant/backend/app/shadow/classificador.py:3-5`, via `chamar_ia` na costura do seed) roda no processo do Assistente e é gravado como `assistant`.
   - A resposta ao vivo, por outro lado, chama um turno do `agents` (`products/assistant/backend/app/live/resposta.py:1-14`). Esses tokens caem em `agents`.
   - Para a One, `agents` junta a Julia/SDR do SW e a do Assistente, e não há como separar a receita por plano.
   - **Precisa:** o chamador (Assistente ou SW) mandar o produto cobrado no pedido do turno, e o `agents` gravar com `llm_usage_context(product=<produto cobrado>)`. A alternativa é um mapa `agent_key → produto dono` derivado do catálogo, sem lista manual.
3. **A aba "Margem" superestima a margem** 🟢. `reports.margin_report` calcula `(receita − cost_usd × PTAX) ÷ receita`, sem IOF, sem colchão de câmbio, sem DAS e sem gateway. Com margem 0,5 ela mostra ~42%; o real é ~30% da receita.
   - Os débitos pagos com créditos **concedidos** (grant) entram como receita, mas não são caixa.
   - **Precisa:** uma coluna "margem líquida" usando a versão de preço da linha (IOF, simples, gateway) e a separação receita-caixa × receita-concessão.
4. **Tributos sobre a importação do serviço de IA** 🔴 CRC. `import_tax_rate = 0` é premissa, não regra. Pode haver PIS/Cofins-Importação, ISS-importação e, conforme o enquadramento, IRRF/CIDE.
5. **Momento da receita dos créditos pré-pagos** 🔴 CRC. A receita do Simples nasce na venda do crédito ou no consumo? Isso depende de caixa × competência.
   - A partir de 2027, a base do Simples passa a seguir a nota fiscal (Res. CGSN 190/2026). A NFS-e da recarga define o mês do DAS.
   - O teste com concessão não gera receita nem nota.
6. **Câmbio real do cartão PJ e IOF em cartão PJ** 🔴. O IOF de 3,5% vem do Decreto 12.499/2025. A aplicação a cartão PJ e a vigência estão abertas (plano do CNPJ, linha 321). O colchão de R$ 0,10 precisa ser comparado com a fatura.
7. **Franquia por ciclo e vencimento** 🔴 não implementados (ver §4).

## Pendências que exigem CRC

- Tributos na importação de serviço de IA (item 6.4).
- Momento da receita dos créditos (item 6.5).
- Alíquota efetiva do Simples por faixa quando o RBT12 crescer.
- Classificação do IOF e do câmbio no DRE: no custo do serviço, em subconta própria — `dre-structure.md`.

## Delta proposto (para o tech-lead rotear; nada foi alterado)

- Nova versão `credit_pricing` v2: `margin 0.5`, `gateway_fee_rate 0.0299`, demais valores iguais. Notas: "owner 50% sobre custo; import_tax_rate pendente de CRC".
- `margin_report`: margem líquida + separação caixa × concessão. Responsável: `backend-engineer`.
- Atribuição de produto nos turnos do `agents`. Responsável: `architect` → `ai-engineer`.
- Bolso por produto na carteira + franquia por ciclo. Responsável: `architect`.
