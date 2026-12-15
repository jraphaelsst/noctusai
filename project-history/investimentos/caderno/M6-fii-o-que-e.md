# M6 · FII I: o que é um fundo imobiliário

> Caderno do curso, escrito **para quem nunca investiu**. Fundos reais aparecem como **caso de estudo, não recomendação**. Fonte técnica: `project-history/plans/escola-investimentos/02-metodo-de-analise-fii.md` e `06-tributacao-pf.md`.
>
> **Regra da escola:** só se cobra o que foi ensinado (`escola/METODOLOGIA.md` §2). Toda pergunta aponta a seção que a ensina.

## Objetivo da aula
Ao final, você sabe **o que você compra quando compra um FII**, de onde vem a renda, como ela chega até você, quanto de imposto paga e **por que um FII não é renda fixa**.

## Pré-requisitos
M3 (a régua: CDI líquido, Tesouro, marcação a mercado). O que esta aula usa de M5 (fundos) é explicado aqui, no §0.

## 0. O que é um fundo
- **Fundo** é uma "vaquinha" organizada: muitas pessoas juntam dinheiro e um profissional investe por todas.
- **Cota** é o seu pedaço da vaquinha. Quem tem 1% das cotas é dono de 1% de tudo o que o fundo tem e recebe 1% do que ele distribui.
- **Gestor** decide onde investir. **Administrador** cuida da parte legal e burocrática. Os dois cobram uma **taxa** anual sobre o patrimônio (no MXRF11, 0,90% ao ano).
- **Assembleia** é onde os cotistas votam as decisões grandes: mudar regras, aprovar conflito de interesses, emitir cotas novas.
- **Regulamento** é o "contrato" do fundo: o que ele pode comprar, as taxas e as regras de distribuição.

## 1. O que é um FII
- **Fundo de Investimento Imobiliário:** um fundo que investe em **imóveis** ou em **papéis ligados a imóveis** (Lei 8.668/1993).
- **É fechado:** você **não pode pedir o dinheiro de volta ao fundo** (não existe resgate). Para sair, **vende a cota na bolsa (B3)** para outra pessoa, pelo preço do dia.
- **Código na bolsa:** termina em **11** (MXRF11, HGLG11, KNRI11).
- **Por que existe:** com algumas dezenas de reais você vira sócio de galpões, shoppings e prédios de escritório que sozinho não conseguiria comprar, com gente profissional cuidando.

## 2. De onde vem a renda: os tipos de FII

| Tipo | O fundo é dono de… | A renda vem de… | O que pode dar errado |
|---|---|---|---|
| **Tijolo** | imóveis: galpões logísticos, lajes de escritório, shoppings, agências, hospitais | **aluguel** | imóvel vazio (vacância), inquilino que não paga, aluguel renegociado para baixo |
| **Papel** | títulos de dívida imobiliária, principalmente **CRIs** | **juros** que os devedores pagam | devedor que não paga (calote); juros e inflação mudando a renda |
| **FoF** (fundo de fundos) | cotas de outros FIIs | os proventos dos outros fundos e o lucro ao vender cotas | taxa sobre taxa; depende da gestão de terceiros |
| **Híbrido** | uma mistura dos tipos acima | aluguel e juros | o mais difícil de analisar: é preciso olhar cada parte |
| **Desenvolvimento** | imóveis em construção | venda ou aluguel **no futuro** | obra atrasar, estourar o custo, não vender |

- **CRI (Certificado de Recebíveis Imobiliários):** é um empréstimo para alguém do setor imobiliário (uma incorporadora, uma empresa que aluga imóveis) transformado em título. O fundo de papel compra esses títulos e recebe os juros.
- **Caso real, MXRF11 (relatório de out/2026):** 73,5% em CRIs, 13,3% em cotas de outros FIIs, 5,8% em permutas (participação em obras de incorporação) e 7,3% em caixa. Classificação: **papel**, com um pedaço **híbrido**. A maior parte da renda vem de juros de CRIs.

## 3. Como o dinheiro chega até você
- **Regra da lei:** o fundo distribui no mínimo **95% do lucro em caixa**, apurado por semestre (Lei 8.668 art. 10). A maioria paga **todo mês**, por costume. A M7 §2 mostra o que acontece quando o fundo paga mais do que ganha.
- **Data-com (data-base):** quem tem a cota no fechamento desse dia recebe o provento. O fundo anuncia o valor nesse dia ou antes.
- **Ex-data:** o primeiro pregão depois da data-com. Quem compra a partir daí **não recebe** aquele provento. Por isso a cota costuma abrir mais barata, mais ou menos no valor do provento. **Não é perda:** o dinheiro foi para quem tinha a cota na data-com.
- **Data de pagamento:** o dinheiro cai na sua conta da corretora, em geral de alguns dias a duas semanas depois.
- **Caso real, MXRF11:** data-com 30/10/2026, R$ 0,095 por cota, pagos em 16/11. Ex-data: 03/11.

## 4. Imposto para a pessoa física
- **O provento mensal é isento de IR** para a pessoa física (Lei 11.033 art. 3, III), desde que:
  1. as cotas sejam negociadas na bolsa;
  2. o fundo tenha **pelo menos 100 cotistas**;
  3. você tenha **menos de 10%** das cotas e receba menos de 10% dos rendimentos;
  4. o grupo de pessoas ligadas a você tenha menos de 30%.

  Para quem investe valores comuns num fundo grande, as quatro condições estão sempre atendidas.
- **Vender com lucro paga 20%** sobre o ganho, por **DARF código 6015**, até o último dia útil do mês seguinte à venda. Não existe a isenção de R$ 20 mil por mês que vale para ações: **qualquer** lucro na venda de FII é tributado. Prejuízo com FII só compensa lucro com FII.
- **Isento só na pessoa física:** numa empresa ou holding, o provento é tributado.
- ⚠️ **Mudança em andamento:** o PL 6.155/2026, aprovado em dezembro e aguardando sanção, cria 5% de IR sobre LCI, LCA e outros títulos emitidos a partir de 2027, inclusive os que ficam dentro dos FIIs. O provento continua isento, mas a renda do fundo pode diminuir um pouco. Detalhes em `06-tributacao-pf.md`.
- Na hora de declarar ou vender, confirme com um contador: as regras mudam.

## 5. Por que FII é renda variável
🔴 **Crença errada:** "FII é renda fixa, porque paga todo mês".

| | Tesouro / CDB (renda fixa) | FII (renda variável) |
|---|---|---|
| O valor do que você aplicou | combinado na compra; levando até o vencimento, você recebe a taxa (M3 §5) | **não tem vencimento**; vale o que alguém pagar na bolsa naquele dia |
| A renda | taxa combinada | depende de aluguéis e juros **que podem cair** |
| Garantia | Tesouro Nacional; CDB pelo FGC até R$ 250 mil (M3 §3) | **nenhuma** |
| Sair | Tesouro: vende ao próprio Tesouro, todo dia útil | precisa de **comprador** na bolsa |

**Casos reais de 2026:**
- **A cota cai:** em 26/10, um dia depois da eleição, o índice de FIIs (IFIX) caiu **5,68% num único dia**, e nenhum dos 97 fundos do índice subiu. O MXRF11 caiu 9,5% entre 26/10 e 14/12 (M7 §7).
- **A renda cai:** o MXRF11 cortou o provento de R$ 0,10 para R$ 0,095 em out/2026.

**O que separa os dois:** o FII paga renda **parecida** com a de renda fixa, mas o capital e a renda **variam**. Por isso ele precisa pagar **mais** que a régua do M3. Essa diferença é o **prêmio** (M7 §4).

## 6. Onde achar os dados e como classificar um fundo
- **Fundos.NET** (https://fnet.bmfbovespa.com.br): os documentos oficiais de todos os FIIs. Busque pelo nome do fundo e filtre pelo tipo:
  - **Relatório Gerencial** (mensal, da gestora): resultado, distribuição, reserva, **composição da carteira** (quanto em imóveis, CRIs, cotas de FIIs e caixa) e maiores devedores ou inquilinos.
  - **Informe Mensal** (padrão da CVM): patrimônio, valor patrimonial por cota, número de cotistas, **segmento e mandato** declarados.
  - **Aviso aos Cotistas, Rendimentos e Amortizações:** valor do provento, data-com e data de pagamento.
  - **Regulamento:** o que o fundo pode comprar e as taxas.
- **Preço da cota:** no app da sua corretora ou no site da B3.
- **Como classificar:** abra a **composição da carteira** no relatório gerencial. Mais da metade em imóveis = **tijolo**; mais da metade em CRIs = **papel**; mais da metade em cotas de outros FIIs = **FoF**; partes grandes de mais de um tipo = **híbrido**. Confira com o segmento do informe mensal.
- 🔴 **Crença errada:** "site de ranking basta". Sites de ranking copiam esses documentos e às vezes erram ou atrasam. Na dúvida, vale o documento oficial.

## Exercício
Escolha 10 FIIs (por exemplo, os 10 com mais cotistas). Para cada um, abra o último relatório gerencial no Fundos.NET (→ §6) e classifique como tijolo, papel, FoF, híbrido ou desenvolvimento (→ §2, §6). Para cada um, escreva também de onde vem a renda (→ §2).

## Checagem (≥ 80%)
1. Por que você não pode pedir seu dinheiro de volta ao fundo, e como faz para sair? (→ §1)
2. Um fundo tem 80% em CRIs e 20% em caixa. Que tipo é, e de onde vem a renda? (→ §2)
3. Você comprou a cota na ex-data. Recebe o provento daquele mês? Por que a cota abriu mais barata? (→ §3)
4. Você vendeu cotas com R$ 500 de lucro. Paga imposto? Quanto, e como? (→ §4)
5. Refute por escrito, com um caso real: "FII é renda fixa, porque paga todo mês". (→ §5; M3 §5)

## Decisões do dono que esta aula registrou
- Carteira na **pessoa física** (isenção do provento); nada em holding (`06-tributacao-pf.md`).
- Primeira carteira **só de FIIs**, com foco em renda mensal; o MXRF11 (papel) é o primeiro fundo.
