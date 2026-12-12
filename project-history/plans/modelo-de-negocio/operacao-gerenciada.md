# Operação gerenciada da pré-venda — o 3º degrau da oferta (revisão 5)

> **Status:** rascunho para decisão do owner · 11/12/2026 · revisão 5 do modelo de negócio.
> **Base:** parecer do agente jurídico interno e parecer do `accountant` sobre a operação gerenciada (11/12/2026, nenhum dos dois é advogado ou contador); `modelo-de-negocio-v0.md`; `cenarios-margem-ia.md`; `plano-abertura-cnpj.md`.
> **Par:** `piloto-one-operacao-gerenciada.md` (o primeiro contrato, com a One) · perguntas P29–P31 em `perguntas-para-o-owner.md`.
> **Marcas:** 🟢 confirmado (arquivo ou norma citada) · 🟡 proposta ou inferência · 🔴 lacuna.

---

## 0. Decisão pedida em uma frase

Adotar a **operação gerenciada** como camada opcional acima da assinatura: a NoctusAI **roda a pré-venda da imobiliária** (atender, qualificar, agendar visita, tratar exceções, ajustar o agente e relatar) por uma **mensalidade por volume ou SLA**. Primeiro com a One, medido por 2–3 meses, antes de oferecer a qualquer outra imobiliária (P29). 🟡

Por que agora: é o que já fazemos para a One à mão e de graça. Hoje é custo escondido; com contrato, vira receita com margem medida. Não pede produto novo; pede métrica, contrato, horas medidas e um painel de exceções. 🟡

---

## 1. A escada da oferta (4 degraus)

O cliente sobe quando quer. Cada degrau inclui o anterior; o self-serve continua bom sozinho (a operação gerenciada não pode virar a desculpa para o self-serve piorar).

| # | Degrau | O cliente compra | Quem opera | Como se cobra | Estado |
|---|---|---|---|---|---|
| 1 | **Assinatura self-serve** | licença do software (Assistant ou SW) | o cliente | mensalidade + créditos de IA (P28) | 🟢 existe (`modelo-de-negocio-v0.md` §2) |
| 2 | **Implantação** | o sistema configurado e no ar | o cliente, depois do go-live | valor único (diagnóstico dentro) | 🟢 vendida pelo owner · 🔴 sem cobrança avulsa (E-16) |
| 3 | **Operação gerenciada** | **pré-venda funcionando** | a NoctusAI, sob instruções do cliente | mensalidade por faixa de volume ou com SLA, IA inclusa até um teto | 🟡 este documento; piloto na One |
| 4 | **Por resultado** (depois) | etapas medidas da pré-venda | a NoctusAI | valor fixo por evento, com teto mensal, **nunca** sobre a venda | 🔴 só após 2–3 meses de base medida **e** parecer OAB (P31) |

Ordem de venda: o diagnóstico gratuito termina num piloto medido (playbook §0.1) e a proposta oferece o degrau que o número justifica.

---

## 2. O que está incluso

Ciclo mensal: **Operar → Monitorar → Tratar exceções → Evoluir**.

| Parte | Incluso | Fora (vira ordem de mudança ou SOW nova, com preço) |
|---|---|---|
| **Operar** | agente atende o lead em nome da imobiliária (nome e CRECI dela), responde fatos do anúncio a partir do cadastro do cliente, qualifica pelos critérios **do cliente**, agenda visita na agenda do corretor | atender fora do canal contratado |
| **Monitorar** | leitura diária das métricas e alertas; amostragem de conversas | auditoria completa de todas as conversas |
| **Tratar exceções** | lead travado, resposta errada, pedido de humano: passar ao corretor no prazo do SLA, em horário comercial | atendimento humano no lugar do corretor |
| **Evoluir** (escopo fechado) | ajuste de regras, roteiros, base de conhecimento e prompts **até N horas ou N pedidos por mês** (N na proposta; sugestão 4 h ou 6 pedidos 🟡) | integração nova, canal novo, funcionalidade nova |
| **Relatar** | relatório mensal de valor: volume, leads qualificados, visitas confirmadas, tempo da 1ª resposta, exceções, SLA | consultoria sobre a operação comercial |
| **IA** | créditos inclusos até um teto de uso justo (modelo P28-B) | uso acima do teto: aviso e conversa |

**Nunca fazemos** (linha de corretagem, parecer §1): negociar preço, prazo ou condições; opinar sobre preço ou "se vale a pena"; avaliar imóvel; assessorar garantia ou fiador de aluguel; acompanhar visita; ter procuração no negócio; captar leads para várias imobiliárias e distribuí-los. 🟢 Lei 6.530/78 arts. 3 e 6; Decreto 81.871/78 art. 2

---

## 3. SLA: só o que controlamos

| Coberto pelo SLA | Fora do SLA |
|---|---|
| disponibilidade da plataforma | falhas da Meta/WhatsApp |
| tempo da 1ª resposta do agente | resposta do corretor |
| prazo para tratar exceção e passar ao humano, em horário comercial | qualidade dos leads |
| entrega do relatório mensal | conversão e vendas |

- **Obrigação de meio**, nunca de resultado de vendas. O remédio exclusivo são créditos de SLA, com teto (percentual em aberto). 🟢 parecer jurídico §3
- 🔴 **O canal não oficial de WhatsApp (WAHA) nunca entra em SLA.** Ele tem risco de banimento pelos termos do WhatsApp. Uma org no WAHA pode ter operação gerenciada, mas o contrato diz que o canal está fora do SLA; ou a org migra para a Cloud API antes de contratar SLA de resposta.
- Conta e número de WhatsApp são **do cliente**, em nome dele; ele garante o opt-in na captação. Nós aplicamos STOP, templates aprovados e a janela de 24 h. O custo da Meta é repassado. 🟢 parecer jurídico §3

---

## 4. Preço

### 4.1 Fórmula (do `accountant`)

```
custo direto = horas × custo/hora + IA (custo real, com IOF e câmbio) + ferramentas (WhatsApp, fatia de VPS/Supabase, números)
mensalidade  = custo direto ÷ (1 − DAS − gateway − margem_alvo)
```

- DAS e gateway incidem sobre o preço cheio; a margem-alvo é sobre a receita. 🟢 parecer contábil §2
- **Custo/hora:** gerencial, decisão do owner (P29). Ponto de partida: (pró-labore-alvo + INSS) ÷ horas produtivas do mês. Na DRE estatutária a hora não vira custo; o pró-labore é despesa administrativa.
- **Exemplo ilustrativo** 🟡 (trocar pelos números medidos no piloto): 10 h × R$ 150 + IA R$ 25 + ferramentas R$ 80 = R$ 1.605 de custo direto. Com DAS 6% + gateway 2% + margem 30%: 1.605 ÷ 0,62 ≈ **R$ 2.590/mês**. Se o Fator R falhar (DAS 15,5%), o mesmo preço deixa ~20,5% de margem.
- **Estrutura:** piso fixo por faixa de volume ou SLA (ex.: até N conversas/mês, 1ª resposta < X min) + excedente por faixa. 🟡

### 4.2 Zona jurídica segura das formas de preço

| Forma | Risco | Regra |
|---|---|---|
| Mensalidade fixa, por faixa de volume, ou com SLA | **baixo** | paga a operação, não o negócio. É a forma do piloto. |
| Por lead qualificado (critério objetivo **do cliente**, contado por evento) | **baixo a médio** | só depois de 2–3 meses de base; critério escrito pela imobiliária e desligado do fechamento |
| Por visita agendada e confirmada (valor fixo, teto mensal) | **médio** | **parecer OAB antes de lançar** (P31) |
| % da venda ou da comissão; por proposta assinada ou negócio fechado; bônus por fechamento | **alto: PROIBIDO** | é a remuneração da corretagem (CC arts. 722 e 725); exige CRECI |

Regras fixas: quem paga é sempre a imobiliária (nunca comprador, vendedor ou locatário); nada é cobrado "da comissão"; NFS-e, proposta e site nunca dizem "comissão", "intermediação" ou "corretagem". A própria imobiliária corre risco ao facilitar exercício da profissão por não inscrito (Lei 6.530 art. 20 II), então um contrato com cara de divisão de comissão será recusado por um cliente bem assessorado. 🟢 parecer jurídico §1

### 4.3 Tributação, em uma linha

Mesma regra da assinatura: Anexo III com Fator R ≥ 28%, Anexo V abaixo. A operação aumenta a receita, então o pró-labore precisa acompanhar (0,28 × receita total). CNAEs já previstos (6209-1/00, 6311-9/00) cobrem; **nunca** 8220-2/00, 7020-4/00 ou 6821/6822. ISS: item 1.07 ou 1.03 da LC 116; evitar texto que pareça 10.05 (corretagem) ou 17.02 (secretaria). O CRC confirma. 🟢 parecer contábil §1

**Contas de receita novas:** 3.1.4 "Operação gerenciada, fixo" e 3.1.5 "Operação gerenciada, por resultado" (ver `modelo-de-negocio-v0.md` §2.2).

---

## 5. LGPD: continuamos operador

- **A imobiliária é a controladora.** Ela decide quais leads, o critério de qualificação, o roteiro e os limites do agente, a retenção. A NoctusAI decide meios não essenciais (modelo, prompts, ferramentas) dentro de **instruções documentadas**: o **Manual de Operação**, aprovado por escrito; mudanças nele também. 🟢 LGPD arts. 5 VI–VII e 39
- **Nunca misturar leads entre clientes.** Sem base de leads compartilhada, sem roteamento de lead de um cliente para outro, sem treinar ou avaliar o agente de um cliente com conversas de outro, sem benchmark entre clientes, sem enriquecimento com outras fontes. Qualquer um desses nos torna controladores (ou co-controladores, com responsabilidade solidária, art. 42 §1 II), e o roteamento entre clientes ainda é o cenário de corretagem. 🟢 parecer jurídico §2
- Qualificação automática que exclua ou rebaixe lead cai no art. 20 (revisão). Pré-análise de crédito: **fora**.
- **Cláusulas do DPA** (parecer jurídico §2): (1) controladora + Manual de Operação como instrução; (2) o que nossa equipe humana faz nas conversas, com acesso mínimo, sigilo e logs; (3) proibição de uso próprio, com exceção expressa para métricas agregadas e anonimizadas da plataforma, método descrito; (4) suboperadores (LLM, Meta, hospedagem), aviso de troca, cláusulas-padrão da Res. CD/ANPD 19/2024; (5) incidente avisado em 24 h; (6) pedido de titular repassado em 2 dias úteis; (7) ajuda com ROPA e RIPD; (8) auditoria; (9) devolução e eliminação no fim; (10) responsabilidade nos arts. 42–45, com regresso.
- Peças do contrato: MSA, Order Form, **SOW de Operação Gerenciada**, SLA, DPA, Anexo de IA/AUP e Manual de Operação. Teto de responsabilidade de 12 meses de mensalidade (fora do teto: dolo, sigilo, LGPD, PI). PI da plataforma, agentes, prompts e melhorias é da NoctusAI; configurações do cliente são licença; dados são do cliente. Agente se identifica como IA; preço e disponibilidade sempre "sujeito a confirmação do corretor". 🟢 parecer jurídico §3

---

## 6. Risco de capacidade (o owner trabalha sozinho)

É o maior risco do degrau: cada org soma horas do owner, e a sustentação pode comer o tempo de construir.

| Controle | Regra 🟡 |
|---|---|
| Limite de orgs | no máximo **2–3** orgs em operação gerenciada até existir uma 2ª pessoa |
| Medição | horas por org e por tipo (monitorar, exceção, ajuste, relatório) desde o 1º dia (evento `horas_operacao`, a construir; até lá, registro manual) |
| Gatilho de parada | se a média passar de **15 h/org/mês** por 2 meses, não vender a org seguinte até repreçar ou automatizar |
| Exceções fora do horário | o SLA de exceção vale só em horário comercial; fora dele o agente passa ao corretor |
| Ausência do owner | plano escrito de quem cobre (ou suspensão do SLA com aviso) antes de vender fora da One |
| Escala | cada ajuste repetido em 2 orgs vira configuração padrão do mercado (seed/órgão), não trabalho por org |

---

## 7. KPIs e planilha mensal por org (do `accountant`)

Todos por org e por mês, lidos de eventos datados. A definição de "lead qualificado" vem antes de tudo.

| KPI | Fórmula | Fonte |
|---|---|---|
| Horas por org | horas registradas por tipo | 🔴 evento `horas_operacao` (não existe) |
| Volume | conversas, leads novos, leads qualificados, visitas agendadas, visitas confirmadas | eventos de valor do Assistant (🟡 em construção, `metrica-de-valor-assistant.md`) |
| Custo por lead qualificado | custo direto ÷ leads qualificados | planilha |
| Custo por visita confirmada | custo direto ÷ visitas confirmadas | planilha |
| Margem bruta | (receita − custo direto) ÷ receita | planilha |
| Margem líquida de contribuição | (receita − DAS − gateway − custo direto) ÷ receita | planilha |
| Hora efetiva vendida | (receita − DAS − gateway − IA − ferramentas) ÷ horas | planilha; comparar com o custo/hora-alvo |
| SLA cumprido | % de conversas com 1ª resposta no prazo; exceções abertas e fechadas | eventos |

**Planilha mensal** (uma linha por mês e org; guardada em `~/.noctusai/private/`, nunca no repositório):

`mês | org | parte relacionada (s/n) | receita fixa | receita excedente | receita por resultado | NFS-e nº | (−) DAS (alíquota efetiva) | (−) gateway | receita líquida | IA US$ | câmbio da fatura | IOF | IA R$ | ferramentas | horas | custo/hora | custo horas | custo direto | margem bruta % | margem líquida % | conversas | leads | leads qualif. | visitas agend. | visitas confirm. | custo/lead qualif. | custo/visita confirm. | SLA % | notas`

Receita por resultado (degrau 4) é reconhecida no mês em que o resultado ocorre e é medido; a NFS-e sai no fechamento do mês, depois do aceite do relatório de medição. 🟢 parecer contábil §3

---

## 8. O que falta antes de vender a quem não é a One

1. Eventos de valor em produção (`lead_qualificado`, `visita_confirmada`, `tempo_primeira_resposta`) e o evento `horas_operacao`.
2. Painel de exceções e margem por org no Core (painel da NoctusAI).
3. Kit de contrato revisado por advogado (OAB): MSA, SOW, SLA, DPA, Anexo de IA, Manual de Operação.
4. Decisão sobre o WhatsApp: Cloud API para quem quer SLA de resposta, ou o canal fora do SLA por escrito.
5. Cobrança mensal com parte variável e NFS-e por cobrança (hoje só `monthly`/`yearly` fixo; E-16/E-17).
6. Piloto da One encerrado com os critérios de saída cumpridos (`piloto-one-operacao-gerenciada.md` §4).
7. Plano de capacidade (§6) aprovado pelo owner.

Pendências de CRC e OAB: lista curta em `perguntas-para-o-owner.md`, bloco da revisão 5.
