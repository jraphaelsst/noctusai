# Piloto da operação gerenciada na One Consultoria

> **Status:** rascunho para decisão do owner · 11/12/2026 · revisão 5 do modelo de negócio.
> **Par:** `operacao-gerenciada.md` (o degrau 3 da oferta). Decisões do owner (11/12/2026): P29 = adotar, valor-hora a definir depois; P30 = One é parte relacionada, tratada como cliente normal; P31 = sem parecer OAB agora, logo sem preço por resultado.
> **Marcas:** 🟢 confirmado · 🟡 proposta · 🔴 lacuna.

---

## 1. Objetivo

Provar, com números de uma org real, se a operação gerenciada da pré-venda **se paga** e **cabe no tempo do owner**, antes de oferecê-la a imobiliárias de fora. O piloto responde três perguntas:

1. Quantas horas por mês uma org consome, por tipo de trabalho?
2. Qual a margem líquida a preço de tabela?
3. A operação move as métricas de valor (lead qualificado, visita confirmada, tempo da 1ª resposta)?

---

## 2. Desenho

| Item | Definição |
|---|---|
| Duração | **2–3 meses** de cobrança, depois de um **mês 0** de linha de base 🟡 |
| Escopo | pré-venda do Assistant na One: Operar, Monitorar, Tratar exceções, Evoluir (escopo fechado), relatório mensal (`operacao-gerenciada.md` §2) |
| Forma de preço | **mensalidade fixa** (risco jurídico baixo). Nada por resultado no piloto. |
| Preço | **preço de tabela**, sem condição especial de preço (P30). Só muda a **condição de pagamento de parceira**, escrita e datada no contrato, e a prioridade de atendimento ✅ |
| Contrato | SOW de Operação Gerenciada + DPA + Manual de Operação aprovado pela One. A One escreve o critério de "lead qualificado". |
| Canal | o WhatsApp da One (WAHA hoje): **fora do SLA**, dito por escrito (`operacao-gerenciada.md` §3) |
| Medição | por org, por mês: horas, custo direto, margem, métricas de valor, SLA (planilha do `operacao-gerenciada.md` §7) |

**Cuidado com parte relacionada.** A One é registrada como "imobiliária do owner" (`modelo-de-negocio-v0.md` §1). Se o owner for sócio dela, um preço muito abaixo do mercado distorce os KPIs e pode ser lido como transferência de resultado entre empresas do mesmo dono. Por isso: preço de tabela, nenhum fluxo de comissão, coluna "parte relacionada" na planilha. P30 confirmou o vínculo (a One é do owner): cliente normal a preço de tabela, com prioridade e condição de pagamento de parceira por escrito; o CRC revisa a documentação. 🟢 pareceres jurídico §1 e contábil §2

**Cobrança e CNPJ.** O mês 0 e qualquer mês antes do CNPJ são só medição, sem cobrança. Nada é recebido pelo CPF. A primeira NFS-e do CNPJ pode ser esta mensalidade (sugestão do `accountant`). 🟢 parecer contábil §4 item 6

---

## 3. Métricas de valor

| Evento | O que mede | Estado |
|---|---|---|
| `lead_qualificado` | lead que cumpre o critério escrito pela One | 🟡 em construção na branch `feat/assistant-value-metric-events` |
| `visita_confirmada` | visita agendada e confirmada pelo lead | 🟡 idem |
| `tempo_primeira_resposta` | do 1º contato do lead à 1ª resposta do agente | 🟡 idem |
| `horas_operacao` | horas do owner por org, por tipo (monitorar, exceção, ajuste, relatório) | 🔴 **não existe** (follow-up F-1) |

Especificação dos três primeiros: `metrica-de-valor-assistant.md` (**em construção**, mesma branch).

**F-1 (follow-up, a abrir):** evento só-acréscimo `horas_operacao` por org, com tipo, minutos, data e autor, e a soma mensal na planilha. Dono sugerido: `architect` (desenho do evento) + `backend-engineer`. Até existir, o owner registra horas à mão na planilha privada, todo dia; o piloto não começa sem esse registro.

---

## 4. Critérios

### Entrada (todos, antes do 1º mês cobrado)

1. ✅ P29 e P30 respondidas (11/12/2026). Falta o valor-hora (P29, definir depois de aprofundar).
2. Critério de "lead qualificado" escrito pela One e aprovado no Manual de Operação.
3. Os três eventos de valor gravando em produção para a One, com pelo menos 2 semanas de linha de base (mês 0).
4. Registro de horas funcionando (evento ou planilha manual).
5. SOW + DPA + Manual assinados; condição de pagamento de parceira escrita; preço de tabela definido pela fórmula.
6. CNPJ aberto para emitir NFS-e (senão o piloto segue só como medição).

### Saída: sucesso (ao fim do mês 2 ou 3) 🟡

| Medida | Alvo |
|---|---|
| Horas por org | ≤ **10 h/mês** na média dos meses cobrados, caindo mês a mês |
| Margem líquida de contribuição, a preço de tabela | ≥ **30%** |
| SLA cumprido (no que controlamos) | ≥ **95%** |
| Cobertura dos eventos | ≥ 95% das conversas com os três eventos gravados |
| Métricas de valor | tempo da 1ª resposta e leads qualificados iguais ou melhores que o mês 0 |
| Cliente | a One continuaria pagando o preço de tabela |

### Saída: parar ou repreçar

- Horas acima de 2× o alvo por 2 meses seguidos, ou margem a preço de tabela abaixo de 15%: repreçar, cortar escopo do "Evoluir" ou desistir do degrau.
- Eventos incompletos: o piloto não conclui nada; prorrogar a medição, sem abrir a oferta.

---

## 5. Antes de oferecer a imobiliárias de fora

1. Piloto encerrado com os critérios de sucesso.
2. Tudo do `operacao-gerenciada.md` §8 (painel de exceções, kit de contrato com OAB, decisão do WhatsApp, cobrança variável, plano de capacidade).
3. Validar o preço com **1–2 imobiliárias de fora** a preço de tabela, antes de publicar.
4. Nenhum preço por resultado até o parecer OAB (P31).

---

## 6. Calendário sugerido 🟡

| Quando | O quê |
|---|---|
| Mês 0 | eventos de valor no ar; critério de qualificado escrito; registro de horas; linha de base |
| Mês 1 | 1º mês de operação (cobrado se o CNPJ existir); relatório mensal |
| Mês 2 | 2º mês; revisão de horas e margem; decidir se estende para o mês 3 |
| Mês 3 (opcional) | 3º mês; decisão final: abrir a oferta, repreçar ou parar |
