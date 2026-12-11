# Plano de abertura do CNPJ da NoctusAI — 10/01/2027

> **Status:** plano vivo · montado em 11/12/2026 · dono: o owner · lembrete ativo até o CNPJ sair.
> **Autores:** agente jurídico interno (`legal-advisor`, não é advogado) + agente contábil (`accountant`, não é contador). Tudo marcado "CRC" ou "OAB" precisa de um profissional habilitado.
> **Regra do owner (corrigida em 11/12/2026):** o CNPJ só abre quando **a NoctusAI estiver pronta como produto**. Validar o pagamento é uma das etapas, não a condição inteira. Os critérios estão na seção "Condição para abrir".

## Condição para abrir: NoctusAI pronta

| # | Critério | Como se prova |
|---|---|---|
| 1 | **Modelo de negócio definido** | Oferta, planos, o que cada plano inclui, preço, implantação e margem da IA, escritos e aprovados pelo owner. |
| 2 | **Modelo de negócio codificado** | Planos e direitos (o que cada plano libera) existem na plataforma, e a assinatura liga e desliga o acesso. |
| 3 | **Ciclo dos produtos fechado** | Core (a empresa) e Assistant funcionam de ponta a ponta com dados reais: cada tela mostra dados reais e faz o próprio cadastro, sem botão morto. As promessas do Social Wiring foram testadas e consertadas. |
| 4 | **Padrão de telas aplicado** | Os passos 1 a 3 do padrão de entrega de telas entraram, com os gates ligados. |
| 5 | **Landing de vendas pronta** | Página de vendas com a oferta, a área "em teste / planejado" e o caminho até a assinatura. |
| 6 | **Pagamento validado** | Sandbox completo (recorrência, falha, suspensão, cancelamento, estorno). A primeira cobrança real é feita conforme a decisão da §2. |
| 7 | **Suporte no app** | Agente "Suporte" separado (não é a Bia), no balão de conversa, abrindo ticket no banco com notificação. |
| 8 | **Empresa estruturada** | Rotinas, KPIs, servidor e banco dimensionados (§5). |

## 0. Resumo em uma tela

| Item | Decisão proposta |
|---|---|
| Tipo | **SLU** (sociedade limitada unipessoal). MEI não serve. |
| CNAE principal | **6203-1/00** (software não customizável). Secundárias: 6204-0/00, 6209-1/00, 6311-9/00. **Evitar** 7020-4/00 (CRA) e 6920-6/01 (CRC). |
| Regime | **Simples Nacional, Anexo III pelo Fator R** (pró-labore ≥ 28% da receita). 6% contra 15,5% no Anexo V. |
| Gateway | **Asaas** como padrão sugerido (Pix/boleto nativos, emite NFS-e). Stripe só se precisar de cartão internacional. |
| Nota fiscal | NFS-e padrão nacional, uma por cobrança. Item da LC 116 a confirmar com o município. |
| Profissionais | 1 contador (CRC) para abertura, Fator R e folha · 1 advogado (OAB) para revisar objeto social e contratos. |

## 1. Prioridades até 10/01 (decisão do owner, 11/12/2026)

1. **Noctus como empresa digital centralizada no app** — o próprio Core vira o painel de controle da empresa (dinheiro, vendas, saúde, processos, KPIs). Foco principal.
2. **Assistant, em paralelo** — a parte mais fácil do Social Wiring, já em uso com pessoas reais; é por onde a operação muda passo a passo.
3. **Social Wiring** — logo atrás na fila, tão importante quanto: é a versão final do que o Assistant começa.
4. **Fora do escopo agora:** produtos dormentes, incluindo a fusão IgIg → Orbity. Sem data; volta quando a base estiver mais madura.

## 2. Conflito a decidir: teste com dinheiro real antes ou depois do CNPJ

- **Plano do owner:** a One paga R$ 5–10/mês no cartão do owner antes do CNPJ, para provar o dinheiro caindo.
- **Os dois agentes recomendam:** **não receber pelo CPF**. Vira renda de pessoa física (carnê-leão), sem nota, e mistura pessoa física com empresa.
- **Proposta que atende os dois:**
  - Dezembro: validar **tudo** no sandbox do gateway (cobrança recorrente, webhooks, falha de cartão, suspensão, cancelamento, estorno).
  - 10/01: a cobrança real de R$ 5–10 da One vira a **primeira cobrança do CNPJ**, já com NFS-e.
  - O critério "dinheiro real caindo" passa a ser a última etapa da abertura, e não a condição para abrir.
- **Decisão do owner pendente.**

## 3. Perguntas abertas para o owner

1. Teste real antes do CNPJ pelo CPF, ou sandbox agora e a primeira cobrança real já no CNPJ? (§2)
2. Cidade/estado da sede, e se o endereço é residencial.
3. Nome empresarial: "NoctusAI Tecnologia Ltda."?
4. Capital social.
5. Desde quando "Noctus/NoctusAI" é usado publicamente (marca no INPI).
6. Treinamento será vendido separado?
7. Vai vender online para pessoa física (CDC)?
8. Valor e mês de início do pró-labore (decidir com o contador).

## 4. Roteiro até 10/01/2027

Durações são estimativas; o plano se adapta.

| Semana | Empresa (CNPJ) | Produto (foco: Core como empresa + Assistant) |
|---|---|---|
| **S1 · 11–17/12** | Fechar CNAE, município, endereço; consulta de viabilidade. Escolher contador (CRC). Abrir conta sandbox no gateway. | Cobrança em modo teste ligada no Core. Área "em teste / planejado" no site. Ganhos rápidos da auditoria (Sentry DSN, 2 achados de acesso). Padrão de tela passo 1 entra. |
| **S2 · 18–24/12** | Sandbox completo: recorrência, falha, suspensão, cancelamento, estorno. | Noctus como org real dentro do Core + painel de dinheiro. Chat de suporte no app com abertura de ticket (Core e Assistant). Testar na prática as promessas do Social Wiring e consertar. |
| **S3 · 25–31/12** | Ato constitutivo da SLU com o advogado; certificado e-CPF. | Card ganho no funil vira assinatura. Painel de saúde. Dimensionar servidor e banco. |
| **S4 · 01–09/01** | 04–08/01: protocolo REDESIM (DBE + Junta). | Oferta, contrato e página. Rotinas e KPIs da empresa. Ensaio geral do fluxo de cobrança. |
| **10/01** | CNPJ emitido. Pedir o Simples na inscrição. Inscrição municipal, NFS-e, e-CNPJ, conta PJ, KYC no gateway. | Primeira cobrança real da One + primeira NFS-e. |
| **Jan–mar** | 15–20/02: primeira DCTFWeb e PGDAS-D/DAS. 01–31/03: decidir sobre o "Simples híbrido". | — |

## 5. Definição de "Noctus 100% estruturada como empresa" em 10/01

- **Dinheiro:** gateway em produção, recorrência e cancelamento provados, conciliação gateway × livro-caixa.
- **Vendas:** oferta, preço, proposta, contrato e funil → assinatura funcionando.
- **Rotinas:** rotina diária/semanal do dono, calendário fiscal (§ contábil 3), follow-up de clientes.
- **Métricas:** MRR, churn, CAC, margem da IA ≥ 50%, custo por cliente — lidos de tabelas agregadas, não de eventos crus.
- **Suporte:** chat do agente no app abrindo ticket salvo no banco, com notificação.
- **Infra:** servidor e banco dimensionados para mais tráfego; retenção de eventos (13 meses) e agregados (para sempre).

---

# Parte A — Jurídica

## Abertura do CNPJ da NoctusAI: a parte jurídica

Este plano foi feito pelo agente jurídico interno, que não é advogado. Situação em 11/12/2026, com base no Código Civil, na LC 123, na Lei 9.279 e na Lei 8.906.

Fontes usadas:
- `KNOWLEDGE-BASE/CONTEXT/PATTERNS/legal/company-counsel-canon.md` (§2, §3, §4, §5, §9, §10, §11)
- `project-history/juridico/pendencias-oab.md` (J-001 a J-010)

O que não está nessas fontes vem da minha memória e está marcado como "conferir".

### 1. Tipo de empresa

**Recomendação: SLU (sociedade limitada unipessoal).**
- Um só sócio, responsabilidade limitada ao capital, sem capital mínimo. [norma] CC art. 1.052 §§1–2 (Lei 13.874/2019).
- A EIRELI não existe mais: a Lei 14.195/2021 art. 41 converteu todas em SLU. [norma] Lei 14.195/2021; [órgão oficial] DREI, Ofício Circular 4856/2022.
- Contrato social de ME ou EPP não precisa do visto de advogado. [norma] LC 123 art. 9 §2. Mesmo assim, recomendo um advogado revisar o objeto e as cláusulas de administração.

**Por que MEI está fora:** desenvolvimento, licenciamento de software e consultoria de TI não estão na lista do MEI, e essa lista é fechada. [órgão oficial] gov.br, "Atividades permitidas MEI" (CGSN Res. 140/2018, Anexo XI). Ainda falta conferir no site do CGSN. O teto de faturamento do MEI também não comporta o plano.

**Inova Simples (LC 123 art. 65-A) também não serve.** As vendas são limitadas ao teto do MEI, o que não combina com SaaS B2B em escala comercial. [norma]

**Quando entrar um sócio ou investidor:**
- **Sócio:** a SLU vira Ltda. por alteração contratual, registrada na Junta em até 30 dias para valer desde a assinatura. [norma] Lei 8.934 art. 36. Antes disso, é preciso um acordo de quotistas com vesting, e as cláusulas principais (restrição de cessão, exclusão por justa causa, recompra) entram também no contrato social. [norma] CC arts. 1.057 e 1.085; [publicação profissional] Migalhas.
- **Investidor:** mútuo conversível ou investimento-anjo não tornam o investidor sócio. [norma] LC 182/2021 arts. 5 e 8; LC 123 art. 61-A. Uma rodada com preço costuma exigir a passagem para S/A ([publicação profissional]). Investimento é a pendência J-006 e sempre passa por advogado.

### 2. Objeto social (rascunho para o advogado revisar, item J-001)

> "A sociedade tem por objeto: (i) o desenvolvimento e o licenciamento de uso de programas de computador próprios, inclusive na modalidade de software como serviço (SaaS); (ii) a implantação, parametrização e integração da sua plataforma de tecnologia nos sistemas dos clientes, incluindo o diagnóstico de processos e de tecnologia necessário a essa implantação; (iii) a operação e o suporte técnico da plataforma, inclusive por meio de agentes de inteligência artificial; (iv) o tratamento de dados, provedores de serviços de aplicação e hospedagem; (v) o treinamento de usuários na plataforma."

Este texto é um rascunho. O advogado revisa a redação antes do registro.

O que justifica essa redação:
- O conselho profissional olha a **atividade básica** da empresa, não só o CNAE. [norma] Lei 6.839/80 art. 1; [órgão oficial] STJ, Jurisprudência em Teses ed. 136.
- Por isso o objeto, o site e os contratos precisam falar a mesma língua: tecnologia.

**Atividades que não podem ser a principal:**

| Família de CNAE | Conselho | Por quê |
|---|---|---|
| 7020-4/00 (consultoria em gestão empresarial) | CRA | Registro obrigatório da empresa no CRA. [norma] Lei 4.769/65 arts. 2, 15. A jurisprudência é dividida. Evitar também como atividade secundária. |
| 6821/6822 (corretagem e intermediação imobiliária) | CRECI | Exige registro e um corretor como sócio-gerente. [norma] Lei 6.530/78 arts. 3, 6. Nunca cobrar comissão nem percentual sobre vendas (J-004). |
| 6911 (serviços jurídicos) | OAB | A Junta não registra empresa comercial que tenha advocacia no objeto. [norma] Lei 8.906 art. 16 §3 (J-002 adiado). |
| 6920 (contabilidade) | CRC | Atividade privativa de contador. [norma] DL 9.295/46 arts. 25–26. O módulo financeiro é "DRE gerencial". |

**Restrições jurídicas para o contador escolher o CNAE:**
- A atividade principal deve vir da família 62/63, por exemplo 6203-1/00, 6202-3/00 ou 6311-9/00. A escolha é dele (anexo do Simples, Fator R, ISS).
- Cada CNAE precisa caber no texto do objeto.
- Nenhum CNAE das quatro famílias acima.

### 3. Checklist de abertura

Legenda: **D** = dono, **C** = contador, **A** = advogado, **Ag** = agente. Os itens marcados "município" variam com a cidade e precisam ser confirmados lá.

1. **Busca de nome e marca no INPI** ("Noctus" e "NoctusAI", classes 9, 42 e 35). Feita por Ag e D; pode ser feita já, sem documentos. Uma marca registrada por terceiro para serviço afim impede o uso. [norma] Lei 9.279 art. 124 XIX.
2. **Consulta de viabilidade** de nome e endereço na Prefeitura, pela Redesim. Feita por C. Documentos: IPTU ou endereço do imóvel e CPF. Município. Se a sede for a residência, confirmar se a lei de zoneamento permite. [órgão oficial] Redesim.
3. **DBE (Documento Básico de Entrada) na Receita Federal.** Feito por C. Documentos: dados do titular, endereço, CNAEs.
4. **Contrato social da SLU.** Redigido por C, revisado por A; o objeto e as cláusulas de administração são o item J-001. D assina com certificado gov.br ou ICP-Brasil, conforme a Junta (conferir no estado). O documento deve trazer:
   - administrador
   - capital e forma de integralização
   - foro ligado à sede ([norma] CPC art. 63)
   - sucessão em caso de morte
   - deliberação por escrito do sócio único
5. **Registro na Junta Comercial.** Feito por C. Resultado: NIRE e CNPJ.
6. **Inscrição municipal, alvará ou dispensa por baixo risco, e TFE.** Feito por C. Município (abertura automática para baixo risco: conferir).
7. **Inscrição estadual.** Em princípio não é necessária para serviços. C confirma.
8. **Certificado e-CNPJ ICP-Brasil (A1 ou A3).** D contrata, presencialmente ou por videoconferência na certificadora. É necessário para NFS-e, INPI (registro de software) e atos na Junta. [órgão oficial] INPI.
9. **Conta bancária PJ.** Feita por D. Documentos: contrato social, cartão CNPJ, documento do administrador.
10. **Conta no gateway de pagamento em nome do CNPJ**, com KYC da empresa. D faz; Ag confere os termos do gateway (tratamento de dados, chargeback). **Os recebimentos nunca devem cair no CPF.**
11. **Depósito da marca no INPI (classes 42, 9 e 35)** logo após o CNPJ, antes do lançamento público. Feito por D, com A opcional.
    - Pessoa física só pode pedir marca para atividade que exerce lícita e efetivamente. [norma] Lei 9.279 art. 128 §1, de memória: conferir. Depositar em nome do CNPJ evita uma cessão depois.
    - Cerca de R$ 880 por classe, com desconto possível para ME. [órgão oficial] tabela do INPI de dez/2025; o PDF veio ilegível, então os valores estão em aberto.
    - Acompanhar a RPI toda semana durante o prazo de oposição de 60 dias. [norma] art. 158.
12. **Domínios .br transferidos ao CNPJ**, com renovação automática e variações óbvias registradas. Feito por D. O titular do domínio é o dono. [órgão oficial] CGI.br Res. 2008/008.
13. **Cadastro de pendências e calendário** (pendências-oab, calendário do canon §10). Feito por Ag.

### 4. O que precisa estar pronto no dia 1 para vender

**Kit de contratos** (redigido por Ag, texto final revisado por A: J-003 e J-007):
- MSA ou Termos de Uso SaaS, com:
  - PI: plataforma, configurações e prompts são da NoctusAI; o cliente recebe licença de uso. Sem essa cláusula, a regra padrão favorece o cliente ([norma] Lei 9.609 art. 4).
  - "licença de uso", nunca "venda" ([norma] art. 9)
  - teto de responsabilidade
  - aceite de assinatura eletrônica ([norma] MP 2.200-2 art. 10 §2)
- Order Form
- SOW de implantação, com o diagnóstico como parte dela e como obrigação de meio
- SLA
- DPA (NoctusAI como operador)
- Anexo de IA e AUP: o agente se identifica como IA, há transferência para um humano, e nada é prometido sem "sujeito a confirmação do corretor" ([norma] CDC arts. 14, 25 §2, 34: a NoctusAI pode responder solidariamente perante o cliente final)
- NDA

**Política de privacidade e termos:**
- A política diz que a NoctusAI é **controladora** dos dados dos seus usuários e da própria cobrança, e **operadora** dos leads e clientes das imobiliárias.
- Usar o mecanismo `/consent/*` do seed, sem criar um paralelo.
- Incluir a identificação do fornecedor: razão social e CNPJ ([norma] Decreto 7.962 art. 2, se houver venda online a consumidor).

**Resolver com advogado ANTES de abrir:** apenas **J-001** (objeto e CNAEs, exposição ao CRA).

**Resolver com advogado ANTES do primeiro cliente pagante:**
- **J-003** (texto final do MSA, SLA, DPA e teto de responsabilidade)
- **J-007** (foro ou arbitragem)
- **J-010** (seguro E&O/cyber: no mínimo, decidir se contrata)
- **J-004**, se algum plano tiver cobrança atrelada a resultado
- **J-009**, se alguma dependência for AGPL

**Pendências que dependem de gatilho:**
- J-005: antes do primeiro prestador PJ
- J-006: antes de investidor ou sócio
- J-008: ao receber qualquer notificação

**Sobre a One:** é um cliente parte relacionada (o dono está dos dois lados). Mesmo assim, o contrato com a One deve ser o kit real assinado, para testar o fluxo. Ele não valida o risco jurídico com um cliente independente.

### 5. Cronograma de trás para frente a partir de 10/01/2027

| Data | Tarefa |
|---|---|
| até 15/12/2026 | D escolhe contador e advogado. Ag faz a busca no INPI e prepara o rascunho do objeto. D responde as perguntas da seção 6. |
| 15–22/12 | A revisa J-001. C faz a consulta de viabilidade (o recesso de fim de ano na Prefeitura e na Junta pode atrasar: confirmar no município). |
| 22/12–05/01/2027 | DBE, contrato social assinado e registro na Junta. Na mesma janela, Ag fecha os rascunhos do kit de contratos e da política. |
| 05–09/01 | CNPJ emitido, inscrição municipal e alvará, e-CNPJ, conta PJ, KYC no gateway. A revisa J-003 e J-007. |
| 10/01 (meta) | Empresa aberta. Contrato com a One assinado pelo kit. Pagamento de teste no gateway da PJ. |
| até 20/01 | Depósito da marca no INPI. Domínios transferidos para o CNPJ. Política publicada. |
| antes do primeiro cliente externo | J-010 decidida. Registro do software no INPI (opcional). |

**Risco de prazo:** 30 dias atravessando o recesso é apertado. As etapas da Junta e da Prefeitura são estimativas em aberto.

### 6. Perguntas para o dono

1. **Pagamento antes do CNPJ.** O teste com a One antes da abertura seria em sandbox ou recebendo no seu CPF? Recebimento no CPF tem efeito fiscal (decisão do contador) e contradiz o item 10 do checklist. Sugiro usar sandbox e fazer a primeira cobrança real já com o CNPJ.
2. **Cidade e estado da sede, e se será residencial.** Falta preencher.
3. **Nome empresarial e nome fantasia:** "NoctusAI Tecnologia Ltda."?
4. **Capital social:** valor e forma de integralização.
5. **Você já usa publicamente "Noctus" ou "NoctusAI"?** Desde quando? Isso pesa na busca e na prioridade da marca.
6. **Treinamento:** será vendido separadamente? Se sim, entra o CNAE 8599-6/04 e a classe 41.
7. **Venda online a pessoa física** (corretor autônomo como cliente)? Se sim, o CDC se aplica: arrependimento em 7 dias e cláusulas abusivas.

**Precisa de advogado inscrito na OAB:**
- texto do objeto e dos CNAEs
- texto final de todo o kit de contratos e da política
- decisão sobre seguro
- qualquer instrumento de investimento
- qualquer resposta a CRA, CRECI, OAB, CRC, ANPD ou Procon

**Proposta de atualização da pendências-oab** (o tech-lead aplica): em J-001, o prazo passa a ser "até 22/12/2026, para manter a abertura em 10/01/2027".
---

# Parte B — Contábil e tributária

## Plano de abertura do CNPJ da NoctusAI: parte contábil e tributária

**Data-base:** 11/12/2026. Valores do Simples, janelas e obrigações vêm do registro `seed/lib/backend/noctusai_lib/domain/finance/params/` (simples.yaml, reforma_tributaria.yaml, obrigacoes.yaml, nfse.yaml), verificado em 07/11/2026.
**Vale para:** uma SLU de serviços de TI aberta em jan/2027, no Simples Nacional, com as regras de 2027.

### 1. CNAE

| | CNAE | Por quê |
|---|---|---|
| **Principal** | **6203-1/00**: desenvolvimento e licenciamento de programas não customizáveis | O SaaS é uma licença padronizada. Encaixa na LC 123 art. 18 §5-D IV/V [norma]. |
| Secundária | 6311-9/00: tratamento de dados, provedores de aplicação e hospedagem | Cobre a operação dos agentes de IA e a hospedagem. **O Anexo deste CNAE não foi verificado.** |
| Secundária | 6204-0/00: consultoria em TI | Cobre diagnóstico e implantação (§5-I IX) [norma]. |
| Secundária | 6209-1/00: suporte técnico e configuração | Cobre a configuração (§5-I VI, "suporte e análises técnicas e tecnológicas") [norma]. |
| Opcional | 6202-3/00: software customizável | Só se a implantação incluir customização. |

- **Todos esses códigos dependem do Fator R.** Ficam no Anexo III com Fator R ≥ 28% e no Anexo V abaixo disso (§§5-J e 5-M) [norma]. Nenhum CNAE de TI escapa do Fator R, então ele é a alavanca principal.
- **CNAEs a evitar:**
  - 7020-4/00 (consultoria em gestão): risco de registro obrigatório no CRA (Lei 4.769/1965).
  - 6920-6/01 (contabilidade): exige CRC (DL 9.295/1946 art. 15).
  - O objeto social deve ser só de tecnologia.
- **Para o CRC confirmar:** a lista final de CNAEs e o Anexo do 6311-9/00.

### 2. Regime em 2027

**Recomendação:** Simples Nacional, buscando o Anexo III pelo Fator R.

**Alíquotas da faixa 1 (receita de 12 meses até R$ 180 mil)** [norma, LC 123 Anexos]:
- Anexo III: **6%**.
- Anexo V: **15,5%**.
- A faixa 2 (até R$ 360 mil) tem alíquota nominal de 11,2% no III e 18% no V, com parcela a deduzir.

**Como funciona o Fator R** [norma]:
- Fator R = folha de 12 meses ÷ receita bruta de 12 meses.
- A folha inclui pró-labore e CPP paga. Distribuição de lucros não entra (art. 18 §24).
- A CPP já está dentro do DAS nos Anexos III e V. Por isso a folha que conta é basicamente o pró-labore.
- O sócio recolhe 11% de INSS, com base mínima de um salário mínimo (Lei 8.212 art. 28 §3).
- Empresa com menos de 14 meses de atividade usa regra própria, com anualização (Res. CGSN 140 art. 26, na redação da Res. 190/2026). O registro traz 0,28 para os dois primeiros meses. **O CRC precisa confirmar a condição exata.**

**Pró-labore necessário para Fator R ≥ 28%** (a conta é 0,28 × receita mensal):

| Receita/mês | Pró-labore | DAS Anexo III | DAS Anexo V | Economia | INSS 11% |
|---|---|---|---|---|---|
| R$ 2.000 | o piso de 1 salário mínimo é maior que os R$ 560 calculados | 120 | 310 | 190 | cerca de 11% de 1 SM |
| R$ 10.000 | R$ 2.800 | 600 | 1.550 | **950** | 308 |
| R$ 15.000 | R$ 4.200 | 900 | 2.325 | 1.425 | 462 |
| R$ 25.000 (faixa 2) | R$ 7.000 | ~2.020 (8,08%) | ~4.125 (16,5%) | ~2.105 | 770 |

- A partir de cerca de R$ 1.900/mês de receita, a economia no DAS já paga o INSS sobre um salário mínimo.
- No IRPF do pró-labore, usar a tabela vigente. A Lei 15.270/2025 isenta até R$ 5 mil/mês [norma, re-verificar].
- **Decisão do CRC:** o valor do pró-labore e o mês de início.

**Lucro Presumido não compensa.** Estimativa sobre a receita de serviços:
- IRPJ 4,8% (15% × presunção de 32%).
- CSLL 2,88%.
- ISS de 2% a 5%.
- CBS cheia em 2027, cuja alíquota de referência ainda está pendente no Senado.
- Total de cerca de 18–21%, contra 6% no Anexo III. Também dá mais trabalho de cumprir. [norma: EC 132 art. 22 I; ADCT art. 126]

**Reforma Tributária em 2027:**
- **2026 foi o ano-teste, e o teste não se aplicou ao Simples** (LC 214 art. 348 III c) [norma].
- **De 01/01/2027:**
  - A CBS e o IBS entram dentro do DAS. A repartição do DAS troca PIS/Cofins por CBS/IBS (Res. CGSN 190/2026) [norma].
  - No regime regular, o IBS de 2027 é 0,05% estadual + 0,05% municipal (ADCT art. 127).
  - A base do Simples passa a ser "faturamento, entrega ou execução, o que primeiro ocorrer", e o regime de caixa acaba (Res. CGSN 140 art. 2 §8, na redação da Res. 190) [norma].
- **"Simples híbrido"** (pagar IBS/CBS por fora do DAS, LC 214 art. 41 §3):
  - A janela de janeiro de 2026 não vale para CNPJ registrado de 31/10 a 31/12/2026. Ela também não serve para um CNPJ de 2027.
  - A próxima janela é **01–31/03/2027, com efeito em 01/07/2027** (Res. CGSN 140 art. 40-D II) [norma].
  - Por fora do DAS, o cliente no regime regular aproveita crédito (art. 47 §9) [norma].
  - **Recomendação:** ficar dentro do DAS no 1º semestre e reavaliar em março, conforme o regime dos clientes. Se a One for do Simples, o crédito é irrelevante.
- **Ponto aberto para o CRC (§12):** se existe regra própria de opção pelo regime regular para empresa em início de atividade.

### 3. Configuração fiscal do primeiro dia

**NFS-e:**
- O padrão nacional é obrigatório para ME/EPP do Simples desde 01/11/2026 (Res. CGSN 191/2026) [norma].
- Emissão pelo emissor web ou pela API. A API exige certificado ICP-Brasil (e-CNPJ).
- O ISS é devido no município do estabelecimento (LC 116 art. 3) e é pago dentro do DAS.
- **Item da lista do ISS** (LC 116) [norma]:
  - Mensalidade: 1.05 (licenciamento) ou 1.03 (processamento e hospedagem de sistemas).
  - Implantação: 1.07 (instalação e configuração) ou 1.06 (consultoria).
  - **O CRC confirma o item com o município.**
- Emitir **uma NFS-e por cobrança**.
- **Créditos de IA:**
  - Emitir a NFS-e na venda. Em 2027 a tributação ocorre no faturamento.
  - Na contabilidade, lançar como passivo "créditos pré-pagos a consumir" e reconhecer a receita conforme o consumo.
  - Vencimento de créditos não usados (breakage) e o texto dos termos: **aberto**.
  - O preço com margem ≥ 50% tem de cobrir o DAS (6–15,5% sobre o preço cheio), a taxa do gateway e o IOF.

**Custos de IA em dólar:**
- IOF de 3,5% em compras internacionais no cartão, pelo Decreto 12.499/2025 [norma]. A aplicação a cartão de pessoa jurídica e a vigência depois do conflito no Congresso e no STF estão **abertas**.
- No DRE, o IOF e o spread de câmbio entram no **custo do serviço (IA)**, em subconta própria.
- **Ponto aberto para o CRC:** importação de serviços. Os tributos de importação ficam fora do DAS (LC 123 art. 13 §1 XII/XIV) [norma]. A partir de 2027, a CBS/IBS-importação substitui o PIS/Cofins-importação.

**Taxa do gateway:** vai para despesas com vendas. Antecipação de recebíveis vai para o resultado financeiro (`dre-structure.md` §5).

**Plano de contas mínimo:**
- **Receita bruta:**
  - 3.1.1 Implantação (com o diagnóstico incluído)
  - 3.1.2 Mensalidade SaaS
  - 3.1.3 Créditos de IA consumidos
- **(−) Deduções:**
  - DAS
  - Cancelamentos e estornos
- **(−) Custo do serviço:**
  - IA, provedores
  - IA, IOF e câmbio
  - Infraestrutura (VPS, Supabase)
  - Domínios
- **(−) Despesas com vendas:**
  - Gateway/MDR
  - Taxa de chargeback
- **Despesas administrativas:**
  - Pró-labore
  - INSS
  - Contador
  - Certificado digital
- **Resultado financeiro:**
  - Antecipação
  - Tarifas bancárias
- **Passivo:**
  - Créditos de IA a consumir
  - Adiantamento de clientes

**Calendário de obrigações:**

| Quando | Obrigação | Fonte |
|---|---|---|
| Mensal, dia 20 | PGDAS-D e DAS. A declaração é obrigatória mesmo sem receita. | Res. CGSN 140 arts. 38 e 40 [norma] |
| Mensal | eSocial S-1200 e DCTFWeb do pró-labore; DARF do INSS retido até o dia 20 | Prazo da DCTFWeb **a verificar** |
| Contínuo | Livro-caixa | LC 123 art. 26 §2 [norma] |
| Jan–mar/2028 | Informações socioeconômicas de 2027, dentro do PGDAS-D. Substituem a DEFIS a partir de 2027. | Res. 140 art. 38-B [norma] |
| Anual | IRPF do sócio; taxa municipal de funcionamento | Prática; o valor depende do município |

### 4. Checklist da validação de pagamento

**Ordem recomendada:**
- **Não receber dinheiro de cliente pelo CPF antes do CNPJ.** Seria renda de pessoa física (carnê-leão), sem nota fiscal, e misturaria pessoa física e empresa.
- Em dezembro, validar tudo no sandbox: cobrança recorrente, webhooks, falha de pagamento e cancelamento.
- A cobrança real de R$ 5–10 da One passa a ser a **primeira cobrança do CNPJ**, já com NFS-e.

**O que o teste precisa provar e registrar:**
- Data da cobrança, data de liquidação (D+N), valor bruto, taxa e valor líquido.
- Conciliação: o valor bruto entra na receita e a taxa entra em despesas com vendas.
- Reembolso, para testar o estorno e o cancelamento da NFS-e.
- Falha de cartão até a suspensão.
- Cancelamento sem cobrança seguinte.
- O CSV de extrato bate com o livro-caixa.

**Perguntas para o gateway:**
- Taxas por meio (cartão, Pix, boleto) e tarifa de chargeback.
- Prazo D+N e custo da antecipação.
- Regras de nova tentativa no cartão recorrente.
- Split.
- **Como vão tratar o split payment de IBS/CBS** (LC 214 arts. 31–35). A data de início ainda está pendente.
- Emissão de NFS-e no padrão nacional.
- Exportação de dados.

**Asaas × Stripe** (preço de tabela, confirmar na conta):

| | Asaas | Stripe Brasil |
|---|---|---|
| Cartão | 2,99% + R$ 0,49; liberação 32 dias após confirmação | Cerca de 3,99% + R$ 0,39 (fonte terciária); liberação em 30 dias |
| Pix e boleto | R$ 1,99 (boleto em D+1) | Liberação em 2 dias |
| Ponto forte | Brasileiro, Pix e boleto nativos, emite NFS-e | Cartão internacional |

Para uma SLU pequena que vende no Brasil, o **Asaas** é o padrão sugerido.

### 5. Cronograma e pendências que exigem CRC

**Cronograma:**
- **11–20/12/2026:**
  - Fechar CNAE, município e endereço, com consulta de viabilidade.
  - Contratar um CRC para abertura, Fator R e folha. Critérios: CRC ativo, escopo definido, procuração no e-CAC, preço claro, exportação de dados e cláusula de LGPD.
  - Testar no sandbox.
- **21/12–03/01:** ato constitutivo da SLU (com o advogado) e certificado e-CPF.
- **04–08/01/2027:** protocolo na REDESIM (DBE e Junta).
- **10/01:**
  - CNPJ emitido.
  - **Pedir o Simples na própria inscrição.** Limite: 30 dias da última inscrição municipal, sem passar de 60 dias do CNPJ (SEFAZ-SP, citando a Res. 140) [órgão oficial].
  - Inscrição municipal, credenciamento na NFS-e, e-CNPJ, conta PJ e cadastro (KYC) no gateway.
- **Jan:** cobrança real da One e primeira NFS-e. Definir o pró-labore.
- **15–20/02:** primeira DCTFWeb e primeiro PGDAS-D/DAS (competência de janeiro).
- **01–31/03:** decidir sobre o "Simples híbrido".

**Pendências que exigem CRC por lei:**
1. **Escrituração contábil** sob responsabilidade de contabilista habilitado (Código Civil art. 1.182) [norma]. É também a condição para distribuir lucro isento acima da presunção (LC 123 art. 14 §§1–2) [norma, re-verificar].
2. **Balanço e DRE assinados** (Res. CFC 1.640 arts. 3 XII–XVII e 4) [norma].
3. **Responsabilidade pela escrituração fiscal** (Res. CFC 1.640 art. 3 X) [norma].

**Não são reservadas a CRC** (o dono pode fazer): REDESIM, opção pelo Simples, NFS-e, PGDAS-D, eSocial e DCTFWeb. Mesmo assim, recomendo um CRC para a escolha do CNAE e do Fator R.

**Fontes:**
- [LC 123](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm), acesso em 11/12/2026
- [LC 116](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp116.htm), acesso em 11/12/2026
- [LC 214](https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm)
- [Res. CGSN 190/2026](https://www.in.gov.br/web/dou/-/resolucao-cgsn-n-190-de-4-de-agosto-de-2026-724454118)
- [SEFAZ-SP: opção pelo Simples](https://portal.fazenda.sp.gov.br/servicos/simples/Paginas/Op%c3%a7%c3%a3o-do-Simples-Nacional.aspx)
- [Decreto 12.499/2025](https://planalto.gov.br/ccivil_03/_ato2023-2026/2025/decreto/d12499.htm)
- [Asaas: preços](https://www.asaas.com/precos-e-taxas)
- [Stripe: repasses no Brasil](https://support.stripe.com/questions/brazil-specific-payout-schedule-and-payment-availability?locale=pt-BR)
- [Contabeis: CNAE 6202-3/00](https://www.contabeis.com.br/ferramentas/simples-nacional/6202300/) [prática, só como referência]

**Mudanças propostas para o tech-lead commitar:**
- `br-tax-advisor-canon.md` §14: marcar como pesquisados os itens de CNAE, Simples na inscrição e pró-labore.
- `br-tax-advisor-canon.md` §12: adicionar como itens abertos o IOF no cartão PJ, a importação de serviços de IA, o item de ISS do SaaS e o Anexo do 6311-9/00.
- Novas linhas no registro: `simples.opcao.inicio_atividade.prazo` (30/60 dias) e `obrigacoes.dctfweb.prazo_dia`, as duas pendentes de verificação na fonte primária.
