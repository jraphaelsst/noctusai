# M6 · FII I: o que é um fundo imobiliário

> Caderno do curso, escrito **para quem nunca investiu**. Fundos reais aparecem como **caso de estudo, não recomendação**. Fonte técnica: `project-history/plans/escola-investimentos/02-metodo-de-analise-fii.md`, `06-tributacao-pf.md` e `03-fontes-de-dados.md`.
>
> **Regra da escola:** só se cobra o que foi ensinado (`escola/METODOLOGIA.md` §2). Toda pergunta aponta a seção que a ensina.
>
> **Marcas:** **[análise]** = raciocínio nosso, não regra; **[não verificado]** = sem fonte primária conferida nesta revisão.

## Pergunta de abertura
"Com R$ 100, dá para ser dono de um pedaço de um galpão do tamanho de dez campos de futebol? E, se dá, isso é parecido com ter dinheiro no Tesouro?"

## Objetivo da aula
Ao final, você sabe **o que você compra quando compra um FII**, de onde vem a renda, como ela chega até você, quanto de imposto paga e **por que um FII não é renda fixa**. Os objetivos detalhados estão em "Objetivos", no fim.

## Pré-requisitos
M3 (a régua: CDI líquido, Tesouro, marcação a mercado). O que esta aula usa de M4 (bolsa e corretora) e de M5 (fundos) é explicado aqui, no §0 e no §7, numa versão curta; as aulas próprias aprofundam.

## 0. O que é um fundo
- **Fundo** é uma "vaquinha" organizada: muitas pessoas juntam dinheiro e um profissional investe por todas.
- **Cota** é o seu pedaço da vaquinha. Quem tem 1% das cotas é dono de 1% de tudo o que o fundo tem e recebe 1% do que ele distribui.
  - **A conta:** sua fatia = suas cotas ÷ total de cotas. Sua parte do provento = sua fatia × valor distribuído (ou, mais simples, suas cotas × provento por cota). Ex.: o fundo tem 1.000.000 de cotas e você tem 2.000 → 0,2%. Se ele distribui R$ 800.000 no mês (R$ 0,80 por cota), você recebe 2.000 × R$ 0,80 = R$ 1.600.
- **Gestor** decide onde investir. **Administrador** cuida da parte legal e burocrática. Os dois são pagos por **taxas** (§0.1).
- **Assembleia** é onde os cotistas votam as decisões grandes: mudar regras, aprovar conflito de interesses, emitir cotas novas (quando o regulamento não deixou isso com o administrador, §3.2).
- **Regulamento** é o "contrato" do fundo: o que ele pode comprar, as taxas e as regras de distribuição.

### 0.1 As taxas: quanto custa ter alguém cuidando
- **Taxa de administração** (às vezes chamada de taxa de gestão, quando vem separada para o gestor): um percentual **ao ano**, cobrado do fundo em parcelas. MXRF11: 0,90% ao ano.
  - A taxa **sai do caixa do fundo antes** de ele distribuir. Você não recebe boleto: ela aparece como provento um pouco menor.
  - **Sobre o que ela incide:** a regra da CVM permite cobrar sobre o **valor de mercado** do fundo (para fundos que estão num índice como o IFIX, §5.1) ou sobre o patrimônio, os rendimentos ou a receita, conforme o regulamento (Res. CVM 175, Anexo III, art. 33 §1º; https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf, lida em 15/12/2026).
  - **A conta (aproximada):** taxa anual × base. Ex.: fundo com patrimônio de R$ 300 milhões e taxa de 1,0% → R$ 3 milhões por ano, R$ 250 mil por mês saindo do caixa.
- **Taxa de performance:** um percentual cobrado **só sobre o que o fundo render acima de um índice** combinado (o *benchmark*, por exemplo o IFIX ou o CDI). Nem todo FII cobra. Quando cobra, o regulamento diz o índice e as regras (Anexo III, art. 33 §2º, mesma fonte). Uma regra comum é a **marca d'água**: o gestor só volta a cobrar depois de recuperar uma perda anterior (`02` §3).
- **Taxa sobre taxa:** num **FoF** (§2), você paga a taxa do FoF **e**, por dentro, a taxa de cada fundo que ele compra.
- **Onde achar:** no **regulamento** e no relatório gerencial (§6).
- 🔴 **Crença errada:** "taxa de 1% é pouco". Num fundo que distribui 10% ao ano, 1% de taxa é **um décimo** da renda. Compare sempre com fundos parecidos.

## 1. O que é um FII
- **Fundo de Investimento Imobiliário:** um fundo que investe em **imóveis** ou em **papéis ligados a imóveis** (Lei 8.668/1993).
- **É fechado:** você **não pode pedir o dinheiro de volta ao fundo** (não existe resgate; Lei 8.668 art. 2: "condomínio fechado, proibido o resgate de quotas", https://www.planalto.gov.br/ccivil_03/leis/l8668.htm, lida em 15/12/2026). Para sair, **vende a cota na bolsa (B3)** para outra pessoa, pelo preço do dia (§7).
  - **Por que fechado:** imóvel não vira dinheiro em um dia. Se todo mundo pudesse pedir o dinheiro de volta ao mesmo tempo, o fundo teria de vender imóveis às pressas e barato. Fechado, quem sai vende para quem entra, e o imóvel fica onde está. [análise]
- **Código na bolsa:** termina em **11** (MXRF11, HGLG11, KNRI11).
- **Por que existe:** com algumas dezenas de reais você vira sócio de galpões, shoppings e prédios de escritório que sozinho não conseguiria comprar, com gente profissional cuidando.

### 1.1 Fundo de tijolo × comprar um imóvel direto
- **O que a lei diz que você NÃO tem** (Lei 8.668 art. 13, mesma fonte):
  - **nenhum direito real** sobre os imóveis do fundo (inciso I): não pode usar, morar, visitar como dono, nem pedir "a sua parte" do galpão;
  - mas também **não responde pessoalmente** pelas dívidas e obrigações do fundo (inciso II): se o fundo for processado, seu patrimônio pessoal não entra.

| | Cota de FII de tijolo | Imóvel comprado direto |
|---|---|---|
| Quanto precisa para começar | o preço de uma cota | o imóvel inteiro (ou financiamento) |
| Quantos imóveis e inquilinos | em geral vários | um |
| Quem cuida (inquilino, reforma, cobrança) | o gestor, cobrando taxa (§0.1) | você |
| Quem decide | gestor e assembleia; você vota na proporção das suas cotas | você |
| Para sair | vende a cota na bolsa, se houver comprador (§7) | anúncio, negociação, escritura e cartório: semanas a meses [análise] |
| Preço | muda todo dia na bolsa (§5) | só se descobre quando vende (ou por avaliação) |
| Imposto sobre a renda | provento isento para a pessoa física, nas condições do §4 | aluguel recebido é rendimento **tributável** da pessoa física (Decreto 9.580/2018, art. 41); para o cálculo e a declaração, confirme com contador |
| Imposto na venda | 20% sobre qualquer lucro (§4) | regras de ganho de capital de imóvel; há isenção se o dinheiro for para outro imóvel **residencial** em 180 dias (Lei 11.196 art. 39, `06` §2) |
| Usar o imóvel | não | sim |

- **O que se abre mão:** o controle e o uso. **O que se ganha:** começar pequeno, espalhar o risco por vários imóveis e sair mais fácil.

## 2. De onde vem a renda: os tipos de FII

| Tipo | O fundo é dono de… | A renda vem de… | O que pode dar errado |
|---|---|---|---|
| **Tijolo** | imóveis: galpões logísticos, lajes de escritório, shoppings, agências, hospitais | **aluguel** | imóvel vazio (vacância), inquilino que não paga, aluguel renegociado para baixo |
| **Papel** | títulos de dívida imobiliária, principalmente **CRIs** | **juros** que os devedores pagam | devedor que não paga (calote); juros e inflação mudando a renda |
| **FoF** (fundo de fundos) | cotas de outros FIIs | os proventos dos outros fundos e o lucro ao vender cotas | taxa sobre taxa (§0.1); parte da renda vem de vender cotas com lucro, o que não se repete todo mês |
| **Híbrido** | uma mistura dos tipos acima | aluguel e juros | o mais difícil de analisar: é preciso olhar cada parte |
| **Desenvolvimento** | imóveis em construção | venda ou aluguel **no futuro** | obra atrasar, estourar o custo, não vender |

- **CRI (Certificado de Recebíveis Imobiliários):** é um empréstimo para alguém do setor imobiliário (uma incorporadora, uma empresa que aluga imóveis) transformado em título. O fundo de papel compra esses títulos e recebe os juros.
- **Vacância:** a parte do imóvel que está **vazia**, sem inquilino. Espaço vazio não paga aluguel. A M7 ensina a medir.
- **Caso real, MXRF11 (relatório de out/2026):** 73,5% em CRIs, 13,3% em cotas de outros FIIs, 5,8% em permutas (participação em obras de incorporação) e 7,3% em caixa. Classificação: **papel**, com um pedaço **híbrido**. A maior parte da renda vem de juros de CRIs.
- 🔴 **Crença errada:** "FoF é mais diversificado, então é mais seguro e não tem custo extra". É diversificado, mas paga **duas camadas de taxa** e parte da renda vem de **vender cotas com lucro**, o que não se repete todo mês.

### 2.1 Os segmentos de tijolo e o que move cada um
Os segmentos vêm da classificação de mercado (`02` §4; ANBIMA: mandato × segmento, `02` §2). O "o que move" é **[análise]**: o raciocínio para começar, não regra.

| Segmento | O que é | De onde vem o aluguel | O que costuma mover a renda e o preço [análise] |
|---|---|---|---|
| **Logística** | galpões de armazenagem e distribuição | empresas de comércio eletrônico, varejo e indústria | demanda de comércio e indústria; quantos galpões novos estão sendo construídos na região; saúde financeira dos inquilinos |
| **Lajes corporativas** | andares de prédios de escritório | empresas que alugam escritório | vacância da região (escritório vazio demora a alugar); preço do aluguel por m² no bairro |
| **Shoppings** | participações em shopping centers | lojistas | movimento e vendas das lojas; consumo das famílias (o contrato do lojista costuma juntar um **aluguel mínimo** com um **percentual sobre as vendas**; ex.: informe trimestral do Malls Brasil Plural FII, 1º tri/2020, item 1.1.2.1.4) |
| **Renda urbana** | imóveis de rua: supermercados, agências, escolas, lojas | varejistas, bancos, escolas | prazo e tipo dos contratos (§2.2); crédito do inquilino |
| **Hospitais / saúde** | hospitais, clínicas, laboratórios | operadores de saúde | poucos inquilinos e contratos longos: risco concentrado (§2.3) |
| **Agro** | terras, armazéns e imóveis rurais | produtores e empresas do agro | preço das safras e saúde do setor; parte desse mercado usa outro tipo de fundo, o **Fiagro** (não é o foco desta aula) |

- **O que move todos de tijolo:** os **juros**. Quando o Tesouro passa a pagar mais, a cota de tijolo tende a cair, porque o aluguel passa a "valer menos" comparado com a renda fixa (M3 §5; `02` §9). Quando os juros caem, o efeito é o contrário.
- **Indexador do aluguel:** os contratos são corrigidos por um índice de inflação (IPCA ou IGP-M). Os dois podem andar diferente (`02` §4).

### 2.2 Contrato típico × atípico (em termos simples)
Fonte: Lei do Inquilinato, Lei 8.245/1991, https://www.planalto.gov.br/ccivil_03/leis/l8245.htm (lida em 15/12/2026).

| | **Típico** (a regra geral da lei) | **Atípico** (feito sob medida: *built to suit*, *sale-leaseback*) |
|---|---|---|
| O que é | contrato padrão de aluguel | o dono compra, constrói ou reforma o imóvel **para aquele inquilino**, por prazo combinado (art. 54-A) |
| Revisão do aluguel | depois de **3 anos**, sem acordo, qualquer lado pode pedir na Justiça que o aluguel vá ao preço de mercado (art. 19) | as partes podem **renunciar** à revisão (art. 54-A §1º) |
| Inquilino sai antes | paga a multa combinada, **proporcional** ao tempo que faltava (art. 4) | a multa pode chegar à **soma dos aluguéis até o fim** do contrato (art. 54-A §2º) |
| Para o fundo | renda pode subir ou cair na revisão; inquilino sai com mais facilidade | renda mais **previsível**, mas presa àquele inquilino e àquele imóvel |

- **Sale-leaseback** = a empresa vende o imóvel que usa ao fundo e continua nele como inquilina. É um caso comum de contrato atípico. [análise]
- **Julgamento:** atípico **não é "sem risco"**. Se o inquilino quebrar, a multa só vale se ele tiver dinheiro para pagar, e o imóvel feito sob medida pode demorar a achar outro inquilino. [análise]

### 2.3 Risco de concentração
- **Concentração** = depender demais de **um** imóvel, **um** inquilino, **um** devedor ou **uma** região.
- **Fundo monoativo** (um imóvel só) ou **monoinquilino** (um inquilino só): se esse inquilino sair ou parar de pagar, a renda pode ir a zero de uma vez. A B3 dá o exemplo de um inquilino com ~80% da receita como fator de risco (`02` §4).
- **No papel**, a mesma ideia vale para devedores: olhe quanto o **maior CRI** pesa no patrimônio. MXRF11 (out/2026): o maior CRI é **4,86%** do patrimônio (`02` §6).
- **Onde achar:** lista de imóveis, inquilinos ou CRIs no **relatório gerencial** (§6).
- **O que se abre mão:** concentração às vezes vem junto com contrato atípico longo e renda previsível (§2.2). É uma troca, não um erro automático.

## 3. Como o dinheiro chega até você
- **Regra da lei:** o fundo distribui no mínimo **95% do lucro em caixa**, apurado por semestre (Lei 8.668 art. 10). A maioria paga **todo mês**, por costume. A lei proíbe o fundo de **adiantar rendas futuras** aos cotistas (art. 12, I). A M7 §2 mostra o que acontece quando o fundo paga mais do que ganha.
- **Data-com (data-base):** quem tem a cota no fechamento desse dia recebe o provento. O fundo anuncia o valor nesse dia ou antes.
- **Ex-data:** o primeiro pregão depois da data-com. Quem compra a partir daí **não recebe** aquele provento. Por isso a cota costuma abrir mais barata, mais ou menos no valor do provento. **Não é perda:** o dinheiro foi para quem tinha a cota na data-com.
  - **A conta:** preço de abertura esperado na ex-data ≈ fechamento da data-com − provento por cota (fora isso, o preço também se mexe com o mercado do dia). Ex.: fechou a R$ 50,00 com provento de R$ 0,40 → deve abrir perto de R$ 49,60.
- **Data de pagamento:** o dinheiro cai na sua conta da corretora, em geral de alguns dias a duas semanas depois.
- **Caso real, MXRF11:** data-com 30/10/2026, R$ 0,095 por cota, pagos em 16/11. Ex-data: 03/11.
- 🔴 **Crença errada:** "dá para comprar na véspera da data-com, receber o provento e vender no dia seguinte com lucro". A cota cai mais ou menos o valor do provento na ex-data; e a venda com lucro paga 20% (§4).

### 3.1 Rendimento × amortização: amortização não é renda
- **Rendimento** é a renda: aluguel ou juros que o fundo recebeu e repassou.
- **Amortização** é o fundo **devolvendo parte do dinheiro investido**, por exemplo depois de vender um imóvel ou de um CRI ser pago antes do prazo. O dinheiro cai na sua conta junto com o rendimento, mas **é o seu capital voltando**: o fundo fica menor e cada cota passa a valer menos patrimônio. [análise]
- **Onde ver:** o aviso **"Rendimentos e Amortizações"** no Fundos.NET separa os dois campos (`03` §2: o aviso traz um bloco *Rendimento* e outro *Amortização*).
- **A conta:** renda do mês = só o rendimento. Ex.: o aviso diz rendimento de R$ 0,08 e amortização de R$ 0,30 por cota. Para medir renda, conte **R$ 0,08**. Os R$ 0,30 são capital devolvido: se você gastar esse dinheiro achando que é renda, está comendo o próprio patrimônio.
- **Imposto:** guias tratam a amortização como devolução de capital, que reduz o custo da cota, mas **não há norma clara**; use o informe do administrador e confirme com contador (`06` §4, em aberto).
- 🔴 **Crença errada:** "esse mês o fundo pagou muito mais, então rendeu mais". Pode ser amortização. Confira o aviso antes de comemorar (e antes de calcular o DY da M7).

### 3.2 Emissão de cotas e direito de preferência
- **Emissão** é o fundo **criar cotas novas** e vendê-las para levantar dinheiro, em geral para comprar mais imóveis ou CRIs.
- **Quem decide:** o administrador, se o regulamento deixar e dentro dos limites dele (o chamado capital autorizado); senão, a **assembleia** (Res. CVM 175, Anexo III, art. 29, VI; parte geral, art. 48, § 2º, VII e art. 70, III; link no §0.1).
- **Direito de preferência:** é a prioridade de quem já é cotista para comprar as cotas novas, na proporção do que já tem. **A norma não garante esse direito:** o regulamento (se a emissão for decisão do administrador) ou a assembleia que aprova a emissão é que define se ele existe (Res. CVM 175, parte geral, art. 48, § 2º, VII e art. 70, III). Quando existe, a B3 marca uma **data de corte**: só tem o direito quem é cotista nessa data, e o direito pode ser exercido ou **cedido** (B3, Ofício DIE 482/2021). Prazo, preço e se dá para vender o direito na bolsa estão no comunicado de cada oferta, no Fundos.NET.
- **Diluição:** se você **não** compra a sua parte, sua fatia diminui. Ex.: você tem 1.000 de 100.000 cotas (1%). O fundo emite 25.000 novas e você não compra nenhuma → 1.000 ÷ 125.000 = **0,8%**.
- **Julgamento** [análise]:
  - emissão boa: o dinheiro novo compra ativos que rendem **pelo menos** o que o fundo já rende;
  - emissão ruim: cotas novas vendidas **abaixo** do valor patrimonial por cota (M7 §3) transferem valor de quem já estava para quem entrou; e mais cotas dividem a **mesma reserva** (M7 §2.2).
- **O que se abre mão:** exercer a preferência pede dinheiro novo naquele prazo; não exercer aceita a diluição.

## 4. Imposto para a pessoa física
- **O provento mensal é isento de IR** para a pessoa física (Lei 11.033 art. 3, III), desde que:
  1. as cotas sejam negociadas **só** em bolsa ou balcão organizado;
  2. o fundo tenha **pelo menos 100 cotistas**;
  3. você tenha **menos de 10%** das cotas e receba menos de 10% dos rendimentos;
  4. o grupo de pessoas ligadas a você tenha menos de 30%.

  Para quem investe valores comuns num fundo grande, as quatro condições estão sempre atendidas. Fundo novo tem 180 dias para chegar a 100 cotistas (`02` §7). **Onde conferir o número de cotistas:** informe mensal (§6).
- **Vender com lucro paga 20%** sobre o ganho, por **DARF código 6015**, até o último dia útil do mês seguinte à venda. Não existe a isenção de R$ 20 mil por mês que vale para ações: **qualquer** lucro na venda de FII é tributado. Prejuízo com FII só compensa lucro com FII (não compensa ações nem outra coisa), não vence e vai acumulando (`06` §1).
  - **Preço médio:** o custo da cota é a média das suas compras, **somando** corretagem e taxas da compra; as taxas da venda **reduzem** o valor de venda (`06` §1).
  - **A conta:** lucro = (valor de venda − custos da venda) − (preço médio × cotas vendidas). IR = 20% × (lucro do mês − prejuízo de FII acumulado).
  - **Exemplo:** você comprou 200 cotas a R$ 10,00, pagando R$ 4 de custos → custo total R$ 2.004. Vendeu as 200 a R$ 11,00, com R$ 4 de custos → recebe R$ 2.196. Lucro: R$ 192. IR: 20% × 192 = **R$ 38,40**, por DARF 6015.
  - **"Dedo-duro":** a corretora retém 0,005% do valor da venda; esse valor **abate** do DARF (`06` §1).
- 🔴 **Armadilha do day trade:** vender e recomprar **no mesmo dia, no mesmo fundo e na mesma corretora** vira day trade: a retenção passa a 1% e o prejuízo só compensa outro day trade. Se for vender e recomprar, faça em dias diferentes (`06` §2).
- **Isento só na pessoa física:** numa empresa ou holding, o provento é tributado (o fundo retém 20% na distribuição) e a venda também paga 20% (`06` §5).
- ⚠️ **Mudança em andamento:** o PL 6.155/2026, aprovado em dezembro e aguardando sanção (prazo até 04/01/2027), cria 5% de IR sobre LCI, LCA e outros títulos emitidos a partir de 2027, inclusive os que ficam dentro dos FIIs. O provento continua isento, mas a renda do fundo pode diminuir um pouco. **Contestado:** a imprensa diz que CRI e CRA também entram; as páginas da Câmara e do Senado citam só LCI, LCA, LIG, RCI e RCA. Só o texto sancionado resolve (`02` §7; `06-tributacao-pf.md`).
- Na hora de declarar ou vender, confirme com um contador: as regras mudam.

## 5. Por que FII é renda variável
🔴 **Crença errada:** "FII é renda fixa, porque paga todo mês".

| | Tesouro / CDB (renda fixa) | FII (renda variável) |
|---|---|---|
| O valor do que você aplicou | combinado na compra; levando até o vencimento, você recebe a taxa (M3 §5) | **não tem vencimento**; vale o que alguém pagar na bolsa naquele dia |
| A renda | taxa combinada | depende de aluguéis e juros **que podem cair** |
| Garantia | Tesouro Nacional; CDB pelo FGC até R$ 250 mil (M3 §3) | **nenhuma** |
| Sair | Tesouro: vende ao próprio Tesouro, todo dia útil | precisa de **comprador** na bolsa (§7) |

**Casos reais de 2026:**
- **A cota cai:** em 26/10, um dia depois da eleição, o índice de FIIs (IFIX, §5.1) caiu **5,68% num único dia**, e nenhum dos 97 fundos do índice subiu. O MXRF11 caiu 9,5% entre 26/10 e 14/12 (M7 §7).
- **A renda cai:** o MXRF11 cortou o provento de R$ 0,10 para R$ 0,095 em out/2026.

**O que separa os dois:** o FII paga renda **parecida** com a de renda fixa, mas o capital e a renda **variam**. Por isso ele precisa pagar **mais** que a régua do M3. Essa diferença é o **prêmio** (M7 §4).

- **Julgamento:** "o Tesouro também cai" (M3 §5) é verdade, mas o Tesouro levado até o vencimento paga o combinado. O FII **não tem vencimento** nem valor combinado: não existe uma data em que o preço "volta" garantido.

### 5.1 O IFIX: o termômetro dos FIIs
- **O que é:** o índice da B3 que mostra o **desempenho médio das cotas dos FIIs** negociados na bolsa. É uma **carteira teórica**, não um fundo que você compra (https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-de-segmentos-e-setoriais/indice-de-fundos-de-investimentos-imobiliarios-ifix.htm, lida em 15/12/2026).
- **Retorno total:** a B3 diz que o IFIX é um índice de **retorno total**, ou seja, conta a variação do preço **e** os proventos. Os detalhes (pesos, regras de entrada) estão no manual de índices da B3, que esta aula não abre.
- **Para que serve ao iniciante:**
  1. **Separar o fundo do mercado:** se o seu fundo caiu 3% num dia em que o IFIX caiu 5%, o problema não é só do seu fundo (M7 §7 ensina a fazer isso com cuidado);
  2. **comparar:** o IFIX é a régua de "quanto renderam os FIIs em média";
  3. **taxa de performance:** muitos fundos usam o IFIX como benchmark (§0.1).
- **Caso real:** a queda de 5,68% em 26/10/2026, com **todos** os 97 fundos no vermelho, mostra um movimento **de mercado**: quando todo mundo cai junto, a causa é algo que afeta todos (juros, eleição), não um fundo específico.

## 6. Onde achar os dados e como classificar um fundo
- **Fundos.NET** (https://fnet.bmfbovespa.com.br): os documentos oficiais de todos os FIIs, sem login. Busque pelo nome do fundo e filtre pelo tipo:
  - **Relatório Gerencial** (mensal, da gestora): resultado, distribuição, reserva, **composição da carteira** (quanto em imóveis, CRIs, cotas de FIIs e caixa), **lista de imóveis, inquilinos ou CRIs** e maiores devedores ou inquilinos.
  - **Informe Mensal** (padrão da CVM, até 15 dias depois do fim do mês): patrimônio, valor patrimonial por cota, **número de cotistas**, **segmento e mandato** declarados.
  - **Informe Trimestral** (padrão da CVM, até 45 dias depois do fim do trimestre): imóveis, vacância e prazo dos contratos. A M7 usa.
  - **Aviso aos Cotistas, Rendimentos e Amortizações:** valor do provento, **separado em rendimento e amortização** (§3.1), data-com e data de pagamento.
  - **Regulamento:** o que o fundo pode comprar, as **taxas** (§0.1) e as regras de emissão (§3.2).
  - Prazos dos informes: Res. CVM 175, Anexo III, art. 36 (link no §0.1).
- **Preço da cota:** no app da sua corretora ou no site da B3.
- **Como classificar:** abra a **composição da carteira** no relatório gerencial. Mais da metade em imóveis = **tijolo**; mais da metade em CRIs = **papel**; mais da metade em cotas de outros FIIs = **FoF**; partes grandes de mais de um tipo = **híbrido**; imóveis ainda em obra como foco = **desenvolvimento**. Confira com o segmento e o mandato do informe mensal. (A regra "mais da metade" é **[análise]**: uma convenção nossa para começar; a classificação oficial é a que o fundo declara.)
- **Passo a passo para um fundo:**
  1. no Fundos.NET, busque o fundo e abra o **último relatório gerencial**;
  2. ache a tabela ou o gráfico de **composição da carteira**;
  3. some as partes: imóveis, CRIs, cotas de FIIs, caixa;
  4. classifique pela regra acima;
  5. abra o **informe mensal** e confira o segmento declarado; se divergir, anote e leia o mandato no regulamento;
  6. escreva de onde vem a renda: aluguel, juros, proventos de outros fundos ou venda futura.
- 🔴 **Crença errada:** "site de ranking basta". Sites de ranking copiam esses documentos e às vezes erram ou atrasam. Na dúvida, vale o documento oficial.

## 7. Como comprar a primeira cota (o básico; a M4 aprofunda)
- **Conta numa corretora:** a corretora é quem leva a sua ordem até a bolsa (B3). As cotas ficam **em seu nome** numa conta de custódia; a M4 explica custódia e liquidação.
- **Home broker:** a tela (no site ou no app da corretora) onde você digita o código (ex.: MXRF11), a quantidade e o preço.
- **Livro de ofertas:** a lista de quem quer comprar e a que preço, e de quem quer vender e a que preço.
- **Spread de compra e venda:** a diferença entre o **menor preço de quem vende** e o **maior preço de quem compra**. Ex.: alguém vende a R$ 20,10 e alguém compra a R$ 20,00 → spread de R$ 0,10, 0,5% do preço. Se você comprar e vender na hora, perde mais ou menos esse spread.
- **Liquidez:** quanto dinheiro troca de mão naquela cota por dia. Muita liquidez = spread pequeno e fácil sair. Pouca liquidez = spread grande e você pode ter de baixar o preço para vender. Não existe número oficial: nenhuma norma da CVM ou da B3 fixa uma liquidez mínima. O "~R$ 1 milhão por dia" que circula no mercado é só um costume, sem fonte primária (`02` §3).
- **Dois tipos de ordem** (a M4 aprofunda):
  - **a mercado:** compra pelo melhor preço que estiver no livro naquela hora. Rápida, mas em fundo de pouca liquidez pode sair cara;
  - **limitada:** você diz o preço máximo que aceita pagar. Pode não ser executada, mas você não paga mais do que quer.
- **Custos:** corretagem (muitas corretoras cobram zero) e taxas da B3; os dois entram no preço médio (§4).
- **Quantidade mínima:** o lote-padrão das cotas de FII na bolsa costuma ser de **1 cota**, cotada em R$ por cota (ex.: B3 ao listar o SIGR11, 26/10/2022); confira no home broker do fundo que você quer.
- 🔴 **Crença errada:** "se está na bolsa, dá para vender na hora pelo preço da tela". Só se houver comprador naquele preço. Em fundo de pouca liquidez, o preço da tela é o do último negócio, não o que você vai conseguir.

## 8. Fechamento
### 8.1 O que você abre mão
Com o FII você **troca** a previsibilidade da renda fixa (valor combinado, garantia, vencimento) por **renda isenta, acesso a imóveis grandes com pouco dinheiro e gestão profissional**, aceitando que o preço da cota e a renda variam, que você não decide sobre os imóveis e que sair depende de ter comprador.

### 8.2 Da prática
[pendente: entra do banco de insights do curso (`escola/METODOLOGIA.md` §4), quando houver insight sobre FII.]

### 8.3 Com a IA
- **O que pedir:** "Leia este relatório gerencial e me diga a composição da carteira e de onde vem a renda, citando a página"; "Este aviso tem amortização?"
- **Erros típicos do assistente que você precisa pegar:**
  1. classificar o fundo pelo **nome** ou por um site de ranking, sem abrir o relatório;
  2. somar amortização ao rendimento e dizer que o fundo "pagou mais";
  3. dizer que FII é "renda fixa" ou "renda passiva garantida", ou esquecer que a venda paga 20% sem faixa isenta.

### 8.4 Frase-resumo
**FII é sociedade num conjunto de imóveis ou dívidas imobiliárias: a renda costuma ser mensal e isenta, mas preço e renda variam, por isso é renda variável.**

### 8.5 Glossário
- **Amortização:** devolução de parte do capital investido; não é renda (§3.1).
- **Benchmark:** índice usado como régua de comparação (§0.1, §5.1).
- **Cota:** sua fração do fundo (§0).
- **CRI:** título de dívida do setor imobiliário (§2).
- **Data-com / ex-data:** último dia para ter direito ao provento / primeiro dia sem direito (§3).
- **Diluição:** sua fatia diminui quando o fundo emite cotas e você não compra (§3.2).
- **Emissão:** criação de cotas novas (§3.2).
- **FoF:** fundo que compra cotas de outros fundos (§2).
- **IFIX:** índice de retorno total dos FIIs da B3 (§5.1).
- **Liquidez:** quanto se negocia por dia; facilidade de sair (§7).
- **Monoativo / monoinquilino:** fundo com um imóvel / um inquilino só (§2.3).
- **Spread:** diferença entre o melhor preço de venda e o melhor de compra (§7).
- **Típico / atípico:** contrato de aluguel padrão / sob medida, com revisão e saída diferentes (§2.2).
- **Vacância:** parte do imóvel sem inquilino (§2).

## Exercício
Classifique 10 FIIs reais. **Lista sugerida (caso de estudo, não recomendação):** MXRF11, HGLG11, KNRI11, KNIP11, XPML11, HGCR11, VISC11, BTLG11, KNCR11, HGRU11. Se algum código não aparecer no Fundos.NET ou não negociar mais, troque por outro fundo do IFIX.

Para cada um:
1. abra o último relatório gerencial no Fundos.NET e anote a composição da carteira (→ §6, passo a passo);
2. classifique como tijolo, papel, FoF, híbrido ou desenvolvimento (→ §2, §6);
3. se for tijolo, diga o segmento (→ §2.1); se for papel, anote o peso do maior CRI (→ §2.3);
4. escreva de onde vem a renda (→ §2);
5. abra o último aviso de rendimentos e diga se teve amortização (→ §3.1, §6);
6. confira no informe mensal o segmento declarado e o número de cotistas (≥ 100?) (→ §4, §6).

## Checagem (≥ 80%)
Pontos de pausa ao longo da aula (perguntas do banco abaixo):
1. Depois do §1: Q1 e Q3.
2. Depois do §2: Q6.
3. Depois do §3: Q11 e Q13.
4. Depois do §4: Q15.
5. Depois do §5: Q19 (refutar por escrito "FII é renda fixa", com caso real; → §5; M3 §5).

## Teste da aula (opcional, 3 perguntas)
Q10 (decidir, §2.2–2.3) · Q14 (decidir, §3.2) · Q20 (interpretar, §5–5.1).

## Mapa do assunto (15/12/2026)
Comparado com a linha M6 da trilha ("sai sabendo": classificar tijolo/papel/FoF/híbrido; origem da renda; tributação; por que é renda variável) e com a ANBIMA C-Pro I 2.6 (FII: tijolo, papel, FoF, IFIX, P/VP, vacância, inquilinos, contratos, alavancagem, taxas, high yield × high grade, liquidez diária, governança; `08-trilha-do-curso.md`).

| Camada | Itens | Seção | Situação antes desta revisão |
|---|---|---|---|
| **Conceitos** | fundo, cota, gestor, administrador, assembleia, regulamento | §0 | tinha |
| | taxas de administração, gestão e performance; taxa sobre taxa | §0.1 | faltava (só "taxa anual") |
| | condomínio fechado, sem resgate; por que fechado | §1 | parcial |
| | tijolo × imóvel direto; cotista sem direito real | §1.1 | faltava |
| | tipos tijolo/papel/FoF/híbrido/desenvolvimento; CRI; vacância | §2 | tinha (sem vacância) |
| | segmentos de tijolo | §2.1 | faltava |
| | contrato típico × atípico | §2.2 | faltava |
| | concentração (monoativo, monoinquilino, maior devedor) | §2.3 | faltava |
| | 95% semestral; vedado adiantar renda; data-com, ex-data, pagamento | §3 | parcial (sem art. 12) |
| | rendimento × amortização | §3.1 | faltava |
| | emissão, direito de preferência, diluição | §3.2 | faltava |
| | isenção PF e 4 condições; venda 20%; PJ | §4 | tinha |
| | renda fixa × variável | §5 | tinha |
| | IFIX | §5.1 | faltava (só citado) |
| | corretora, home broker, livro, spread, liquidez, ordens | §7 | faltava |
| **Números e fórmulas** | fatia = cotas ÷ total; provento = cotas × valor por cota | §0 | faltava |
| | taxa anual × base | §0.1 | faltava |
| | abertura na ex-data ≈ fechamento − provento | §3 | faltava a conta |
| | renda = só rendimento; diluição | §3.1, §3.2 | faltava |
| | preço médio com custos; lucro; IR 20% com prejuízo acumulado | §4 | faltava a conta |
| | spread em R$ e % | §7 | faltava |
| **Procedimentos** | achar composição, cotistas, segmento, aviso, regulamento no Fundos.NET; passo a passo de classificação | §6 | parcial (sem passo a passo, sem amortização, sem trimestral) |
| | onde achar taxas, concentração, número de cotistas | §0.1, §2.3, §4, §6 | faltava |
| | comprar a primeira cota | §7 | faltava |
| **Julgamento** | atípico não é sem risco; concentração é troca | §2.2, §2.3 | faltava |
| | emissão boa × ruim | §3.2 | faltava |
| | Tesouro também cai, mas tem vencimento | §5 | faltava |
| | regra "mais da metade" é convenção | §6 | faltava a ressalva |
| **Crenças erradas** | FII é renda fixa | §5 | tinha |
| | site de ranking basta | §6 | tinha |
| | taxa de 1% é pouco | §0.1 | faltava |
| | FoF é seguro e sem custo extra | §2 | faltava |
| | comprar na véspera da data-com dá lucro fácil | §3 | faltava |
| | mês com provento maior = rendeu mais (amortização) | §3.1 | faltava |
| | dá para vender na hora pelo preço da tela | §7 | faltava |
| | cotista pode usar o imóvel | §1.1 | faltava |
| **Casos reais** | MXRF11: composição, taxa, provento, datas, corte, maior CRI | §0.1, §2, §2.3, §3, §5 | tinha (sem maior CRI) |
| | IFIX −5,68% em 26/10/2026, 97 fundos no vermelho | §5, §5.1 | tinha |
| **Ligações** | vem de M3 (régua, marcação), M4 (corretora), M5 (fundos) | pré-requisitos, §0, §7 | parcial |
| | vai para M7 (resultado × distribuição, P/VP, vacância, prêmio, caso de out–dez), M8 (solidez) | §2, §3, §3.2, §5 | tinha |
| | confunde-se com: renda fixa, ações (isenção de R$ 20 mil), Fiagro, imóvel direto | §1.1, §2.1, §4, §5 | parcial |

**Fica para outras aulas (de propósito):** P/VP, vacância física × financeira, alavancagem, high yield × high grade, indexadores de CRI (M7); qualidade e localização dos imóveis, governança e gestão, tamanho do patrimônio (M8); diversificação de carteira (M9); custódia, liquidação e ordens em detalhe (M4); declaração anual (aula de IR ainda não escrita, `06` §4).

## Objetivos
Ao final, o aluno consegue:
- **O1 · explicar** o que compra ao comprar uma cota e o que não compra (fundo fechado, sem direito real, diferença para o imóvel direto). → §0, §1, §1.1
- **O2 · classificar** um FII como tijolo, papel, FoF, híbrido ou desenvolvimento a partir da composição da carteira, e dizer de onde vem a renda. → §2, §6
- **O3 · diferenciar** os segmentos de tijolo e os contratos típico × atípico, e **criticar** um fundo concentrado. → §2.1, §2.2, §2.3
- **O4 · calcular** o que chega até ele (fatia, provento, ex-data, rendimento × amortização, diluição) e **decidir** numa emissão. → §0, §3, §3.1, §3.2
- **O5 · calcular** o imposto na venda e **decidir** como evitar armadilhas (day trade, holding). → §4
- **O6 · refutar** "FII é renda fixa" com casos reais e **interpretar** o IFIX. → §5, §5.1
- **O7 · encontrar** nos documentos oficiais composição, cotistas, segmento, taxas e amortização. → §0.1, §6
- **O8 · decidir** uma compra simples considerando taxas, liquidez, spread e tipo de ordem. → §0.1, §7

## Banco de perguntas
Contagem por tipo: explicar 5 · calcular 7 · achar 4 · diferenciar 4 · decidir 6 · refutar 4 · interpretar 3 = **33**.

**Q1** · O1 · explicar · → §1
Explique com suas palavras por que você não pode pedir seu dinheiro de volta ao FII e como faz para sair.
*Gabarito:* o FII é condomínio fechado, sem resgate (Lei 8.668 art. 2), porque imóvel não vira dinheiro rápido; para sair, vende a cota na bolsa para outra pessoa, pelo preço do dia.
*Erro típico:* "pede o resgate na corretora, como num CDB". Confunde com fundo aberto e com renda fixa.

**Q2** · O1 · diferenciar · → §1.1
Qual a diferença entre ter R$ 300 mil num FII de tijolo e ter um apartamento de R$ 300 mil alugado? Dê duas diferenças de imposto e duas de controle.
*Gabarito:* imposto: provento isento para PF nas condições do §4 × aluguel tributável (Decreto 9.580/2018, art. 41); venda: 20% sobre qualquer lucro × regras de imóvel com isenção de reinvestimento residencial em 180 dias. Controle: no FII, gestor e assembleia decidem e você não usa o imóvel; no apartamento, você decide e cuida de tudo. Também: FII espalha por vários imóveis e se vende na bolsa.
*Erro típico:* "é igual, só muda o tamanho". Ignora direito real, imposto e liquidez.

**Q3** · O1 · refutar · → §1.1
Um amigo diz: "tenho cotas de um fundo de galpões, então posso usar um pedaço do galpão para guardar minhas coisas". Responda com a lei.
*Gabarito:* Lei 8.668 art. 13, I: o cotista não tem direito real sobre os imóveis do fundo. Ele é dono de cotas, não do galpão. Em troca, não responde pessoalmente pelas dívidas do fundo (inciso II).
*Erro típico:* "pode, se tiver muitas cotas". O número de cotas dá voto em assembleia, não uso do imóvel.

**Q4** · O4 · calcular · → §0
Um FII tem 4.000.000 de cotas e você tem 1.200. Ele anuncia R$ 0,65 por cota. Qual a sua fatia e quanto você recebe?
*Gabarito:* 1.200 ÷ 4.000.000 = 0,03%. Recebe 1.200 × R$ 0,65 = **R$ 780**.
*Erro típico:* multiplicar a fatia pelo provento por cota (0,03% × 0,65), misturando "por cota" com "total do fundo".

**Q5** · O2 · diferenciar · → §2
Qual a diferença entre um FII de tijolo e um de papel, em origem da renda e no principal risco? Dê um exemplo de cada risco.
*Gabarito:* tijolo: renda de aluguel; risco de vacância ou inquilino que não paga (ex.: galpão vazio). Papel: renda de juros de CRIs; risco de calote do devedor (ex.: incorporadora que não paga o CRI).
*Erro típico:* "papel não tem risco porque é dívida". Dívida pode não ser paga.

**Q6** · O2 · interpretar · → §2, §6
Classifique e diga de onde vem a renda:

| Fundo | Imóveis | CRIs | Cotas de FIIs | Caixa |
|---|---:|---:|---:|---:|
| A | 88% | 0% | 4% | 8% |
| B | 5% | 15% | 72% | 8% |
| C | 45% | 42% | 5% | 8% |

*Gabarito:* A = tijolo (aluguel); B = FoF (proventos de outros fundos e lucro na venda de cotas); C = híbrido (aluguel e juros; nenhuma parte passa da metade, duas são grandes).
*Erro típico:* chamar C de tijolo porque "imóveis é o maior número". A regra é mais da metade; com duas partes grandes, é híbrido.

**Q7** · O2 · interpretar · → §2
O MXRF11 tinha em out/2026 73,5% em CRIs, 13,3% em FIIs, 5,8% em permutas e 7,3% em caixa. Por que se diz "papel, com um pedaço híbrido", e de onde vem a maior parte da renda?
*Gabarito:* mais da metade em CRIs → papel; mas tem fatias de cotas de FIIs e de permutas (participação em obras), que não são CRI → pedaço híbrido. A maior parte da renda vem de juros de CRIs.
*Erro típico:* "é FoF porque tem cotas de FIIs". 13,3% não chega perto da metade.

**Q8** · O3 · explicar · → §2.3
Explique por que um fundo de logística com um galpão e um inquilino só é mais arriscado que um com 20 galpões e 40 inquilinos, mesmo que os dois paguem o mesmo provento hoje.
*Gabarito:* concentração: se o único inquilino sair ou parar de pagar, a renda pode ir a zero de uma vez; no fundo espalhado, a perda de um inquilino tira só uma parte.
*Erro típico:* "o risco é igual, porque o provento é igual". O provento de hoje não mostra o risco de amanhã.

**Q9** · O3 · diferenciar · → §2.2
Qual a diferença entre contrato típico e atípico na revisão do aluguel e na saída antecipada do inquilino? Dê um exemplo de contrato atípico.
*Gabarito:* típico: revisão judicial após 3 anos para o preço de mercado (Lei 8.245 art. 19); saída com multa proporcional (art. 4). Atípico (art. 54-A): pode renunciar à revisão; multa pode chegar à soma dos aluguéis até o fim. Exemplo: built to suit (galpão construído para uma empresa) ou sale-leaseback.
*Erro típico:* "atípico = contrato irregular". É um contrato previsto em lei, só que sob medida.

**Q10** · O3 · decidir · → §2.2, §2.3 · *teste da aula*
Você compara dois fundos de lajes com o mesmo provento. X: um prédio, um inquilino, contrato atípico de 12 anos. Y: 14 prédios, 70 inquilinos, contratos típicos. Que risco cada um tem, e o que você precisaria verificar antes de escolher?
*Gabarito:* X: renda previsível e protegida contra revisão, mas concentrada; se o inquilino quebrar, a multa pode não ser paga e o prédio demora a alugar → verificar a saúde financeira do inquilino. Y: renda espalhada, mas pode cair em revisões e saídas → verificar vacância e prazo dos contratos. Não há resposta única: é troca entre previsibilidade e concentração.
*Erro típico:* "X é sempre melhor porque o contrato é longo". Contrato longo não paga se o inquilino quebrar.

**Q11** · O4 · calcular · → §3
A cota fechou a R$ 105,00 na data-com, com provento de R$ 0,85. Por volta de quanto ela deve abrir na ex-data? Você perdeu dinheiro?
*Gabarito:* ≈ R$ 105,00 − 0,85 = **R$ 104,15** (fora o movimento do mercado). Não perdeu: quem tinha a cota na data-com recebe os R$ 0,85.
*Erro típico:* "caiu 0,8%, perdi". Trata a saída do provento como prejuízo.

**Q12** · O4 · decidir · → §3
Você quer receber o provento deste mês. A data-com é sexta. Você pode comprar na segunda seguinte? E vale a pena comprar na sexta só para receber e vender na segunda?
*Gabarito:* comprando na segunda (ex-data), não recebe. Comprar na sexta e vender na segunda não dá lucro fácil: a cota tende a cair o valor do provento na ex-data, e se houver lucro na venda paga 20%.
*Erro típico:* achar que o provento é um "bônus grátis" para quem compra na véspera.

**Q13** · O4 · calcular · → §3.1
O aviso do mês diz: rendimento R$ 0,06 por cota e amortização R$ 0,45 por cota. Você tem 500 cotas. Quanto caiu na conta, quanto é renda e quanto é capital devolvido?
*Gabarito:* caiu 500 × 0,51 = R$ 255. Renda: 500 × 0,06 = **R$ 30**. Capital devolvido: 500 × 0,45 = **R$ 225**.
*Erro típico:* tratar os R$ 255 como renda do mês e concluir que o fundo "rendeu 8 vezes mais".

**Q14** · O4 · decidir · → §3.2 · *teste da aula*
Você tem 2.000 de 400.000 cotas. O fundo anuncia emissão de 100.000 cotas novas, com direito de preferência, a um preço **abaixo** do valor patrimonial por cota. Você não tem dinheiro agora. O que acontece com a sua fatia e por que o preço abaixo do VP importa?
*Gabarito:* sem exercer, a fatia cai de 0,5% para 2.000 ÷ 500.000 = 0,4% (diluição). Vender cotas abaixo do VP passa valor de quem já estava para quem entra, e mais cotas dividem a mesma reserva. Opções: exercer (precisa de dinheiro no prazo), ou, se a oferta permitir, ceder (vender) o direito (B3, Ofício DIE 482/2021; regras no documento da oferta).
*Erro típico:* "não muda nada, continuo com as mesmas 2.000 cotas". O número de cotas é o mesmo, mas a fatia e o valor por cota mudam.

**Q15** · O5 · calcular · → §4
Você comprou 150 cotas a R$ 80,00 pagando R$ 6 de custos e vendeu as 150 a R$ 86,00 com R$ 6 de custos. Não tem prejuízo anterior. Quanto paga de IR, com que código e até quando?
*Gabarito:* custo = 12.000 + 6 = 12.006; venda líquida = 12.900 − 6 = 12.894; lucro = R$ 888; IR = 20% × 888 = **R$ 177,60**, DARF 6015, até o último dia útil do mês seguinte (o dedo-duro retido abate).
*Erro típico:* "isento, vendi menos de R$ 20 mil". A isenção de R$ 20 mil é de ações, não de FII.

**Q16** · O5 · calcular · → §4
Em março você teve R$ 400 de prejuízo vendendo um FII e R$ 300 de prejuízo em ações. Em maio teve R$ 1.000 de lucro vendendo outro FII. Quanto paga de IR em maio?
*Gabarito:* só o prejuízo de FII compensa: base = 1.000 − 400 = 600; IR = **R$ 120**. O prejuízo de ações não entra.
*Erro típico:* abater os R$ 700 de prejuízo e pagar R$ 60.

**Q17** · O5 · decidir · → §4
Você quer vender cotas com prejuízo para compensar um lucro futuro e recomprar o mesmo fundo. Plano: vender às 11h e recomprar às 15h, na mesma corretora. O que acontece e o que você faria diferente?
*Gabarito:* vira day trade: retenção de 1% e o prejuízo só compensa day trade. Recomprar em outro dia (`06` §2).
*Erro típico:* "não importa o horário". Mesmo dia, mesmo fundo e mesma corretora caracterizam day trade.

**Q18** · O5 · decidir · → §4
Um conhecido sugere abrir uma holding para "organizar" sua carteira de FIIs. O que acontece com os proventos?
*Gabarito:* a isenção é só da pessoa física; na holding, o provento é tributado (o fundo retém 20%) e a venda também paga 20%. Para renda de FII isenta, a carteira fica na PF.
*Erro típico:* "empresa paga menos imposto". Para provento de FII, é o contrário.

**Q19** · O6 · refutar · → §5; M3 §5 · *checagem*
Refute por escrito, com dois casos reais: "FII é renda fixa, porque paga todo mês".
*Gabarito:* renda fixa tem valor ou taxa combinados e garantia; FII não tem vencimento nem garantia. Caso 1: IFIX −5,68% em 26/10/2026, todos os 97 fundos em queda (o capital varia). Caso 2: MXRF11 cortou de R$ 0,10 para R$ 0,095 em out/2026 (a renda varia). Pagar todo mês é costume; a lei manda distribuir 95% por semestre.
*Erro típico:* "o Tesouro também cai, então é igual". O Tesouro levado ao vencimento paga o combinado; o FII não tem vencimento.

**Q20** · O6 · interpretar · → §5, §5.1 · *teste da aula*
Em 26/10/2026, o IFIX caiu 5,68% e nenhum dos 97 fundos do índice subiu. No mesmo dia, o seu fundo caiu 4%. O que esses números dizem? Seu fundo piorou?
*Gabarito:* queda generalizada = movimento de mercado (algo que afeta todos, como juros e eleição), não do seu fundo. Ele caiu **menos** que a média. Não dá para concluir que piorou só por isso; a M7 §7 ensina as três conferências.
*Erro típico:* "caiu 4%, o fundo é ruim, vendo". Ignora o termômetro.

**Q21** · O6 · explicar · → §5.1
Explique o que é o IFIX e o que significa ele ser um índice de "retorno total".
*Gabarito:* índice da B3 que mostra o desempenho médio das cotas dos FIIs na bolsa; é uma carteira teórica, não um fundo. Retorno total = conta a variação do preço e os proventos.
*Erro típico:* "é um fundo que junta todos os FIIs". É um índice, uma régua.

**Q22** · O7 · achar · → §4, §6
Em que documento você confere quantos cotistas um FII tem e se ele cumpre a condição da isenção?
*Gabarito:* no informe mensal (padrão CVM), no Fundos.NET; a condição é ter pelo menos 100 cotistas.
*Erro típico:* procurar no site de ranking ou no relatório gerencial (pode até trazer, mas o dado oficial é o informe).

**Q23** · O7 · achar · → §3.1, §6
O fundo pagou bem mais que o normal num mês. Em que documento e em que campo você confirma se foi rendimento ou amortização?
*Gabarito:* aviso "Rendimentos e Amortizações" no Fundos.NET, que separa o valor de rendimento e o de amortização.
*Erro típico:* olhar só o extrato da corretora, que mostra o total creditado.

**Q24** · O7 · achar · → §0.1, §6
Onde você encontra a taxa de administração de um FII e se ele cobra taxa de performance (e sobre qual índice)?
*Gabarito:* no regulamento (e, em geral, também no relatório gerencial), no Fundos.NET.
*Erro típico:* "no aviso de rendimentos". O aviso traz provento e datas, não taxas.

**Q25** · O2 · achar · → §6
Descreva o passo a passo para classificar um fundo que você nunca viu, dizendo os dois documentos que abre e o que lê em cada um.
*Gabarito:* relatório gerencial (composição da carteira: imóveis, CRIs, cotas de FIIs, caixa → aplica a regra) e informe mensal (segmento e mandato declarados, para conferir).
*Erro típico:* classificar pelo nome do fundo ou pelo nome da gestora.

**Q26** · O8 · calcular · → §7
No livro de ofertas, a menor oferta de venda é R$ 9,52 e a maior de compra é R$ 9,40. Qual o spread em reais e em % (sobre R$ 9,40)? Se você comprasse 100 cotas e vendesse em seguida, perderia mais ou menos quanto?
*Gabarito:* R$ 0,12; 0,12 ÷ 9,40 ≈ **1,3%**. Perderia ≈ 100 × 0,12 = R$ 12 (fora custos).
*Erro típico:* achar que compra e vende "pelo preço da tela" sem perda.

**Q27** · O8 · decidir · → §7
Você quer comprar 300 cotas de um FII que negocia pouco por dia e tem spread largo. Usa ordem a mercado ou limitada? Por quê?
*Gabarito:* limitada: com pouca liquidez, a ordem a mercado pode "subir o livro" e comprar caro. Com a limitada você fixa o preço máximo, aceitando que pode não ser executada na hora.
*Erro típico:* "a mercado, porque é mais rápido". Rapidez sai cara em fundo de pouca liquidez.

**Q28** · O8 · calcular · → §0.1
Um FII tem patrimônio de R$ 800 milhões e taxa de administração de 1,1% ao ano sobre o patrimônio, e distribui R$ 80 milhões por ano. Quanto sai de taxa por ano, e que fração isso é do que ele distribui?
*Gabarito:* 1,1% × 800 mi = **R$ 8,8 milhões**; 8,8 ÷ 80 = **11%** do que distribui.
*Erro típico:* "1,1% é pouco". Comparado com a renda, é mais de um décimo dela.

**Q29** · O2 · refutar · → §2, §0.1
Um colega diz: "FoF é o melhor tipo, porque é diversificado e não tem custo extra". Responda.
*Gabarito:* é diversificado, mas paga taxa sobre taxa (a do FoF e a de cada fundo dentro), e parte da renda vem de vender cotas com lucro, que não se repete todo mês.
*Erro típico:* concordar porque "diversificar é sempre bom". Diversificação não apaga custo nem renda não recorrente.

**Q30** · O7 · refutar · → §6
"Não preciso abrir documento nenhum, o site de ranking já diz se é tijolo ou papel." Responda.
*Gabarito:* sites de ranking copiam os documentos oficiais e às vezes erram ou atrasam; a classificação que vale é a do relatório gerencial e do informe mensal no Fundos.NET.
*Erro típico:* "se muitos sites dizem igual, está certo". Podem copiar o mesmo erro.

**Q31** · O1 · explicar · → §0.1
Explique por que você nunca recebe um boleto da taxa de administração, mas paga por ela mesmo assim.
*Gabarito:* a taxa sai do caixa do fundo antes da distribuição; ela aparece como provento menor.
*Erro típico:* "o fundo não cobra nada de mim".

**Q32** · O3 · explicar · → §2.1
Explique por que fundos de tijolo de todos os segmentos tendem a cair quando os juros do Tesouro sobem.
*Gabarito:* com o Tesouro pagando mais, o aluguel do fundo passa a valer menos comparado com a renda fixa; a cota cai até o rendimento voltar a compensar (M3 §5; marcação a mercado aplicada ao FII).
*Erro típico:* "só cai se o aluguel cair". O preço reage ao juro mesmo com o aluguel igual.

**Q33** · O3 · diferenciar · → §2.1
Diferencie o que move a renda de um fundo de lajes corporativas e de um fundo de shoppings. Dê um exemplo de notícia que afetaria cada um.
*Gabarito:* lajes: vacância da região e aluguel por m² (ex.: muitos prédios novos no mesmo bairro); shoppings: movimento e vendas das lojas, consumo (ex.: queda das vendas do varejo). [análise, como no §2.1]
*Erro típico:* "todo tijolo é igual, é aluguel". O que move cada aluguel é diferente.

### Conferência nos dois sentidos (15/12/2026)
- **Toda pergunta aponta uma seção que ensina aquilo:** Q1–Q33 conferidas; o "como fazer" de Q22–Q25 está no §6 (documento e campo) e no §3.1 (aviso); as contas de Q4, Q11, Q13, Q14, Q15, Q16, Q26, Q28 têm fórmula e exemplo com **outros números** no §0, §0.1, §3, §3.1, §3.2, §4, §7. Q2 usa o imposto do aluguel direto, conferido em 2026-12-15 (Decreto 9.580/2018, art. 41).
- **Todo objetivo tem pergunta:** O1 (Q1, Q2, Q3, Q31) · O2 (Q5, Q6, Q7, Q25, Q29) · O3 (Q8, Q9, Q10, Q32, Q33) · O4 (Q4, Q11, Q12, Q13, Q14) · O5 (Q15, Q16, Q17, Q18) · O6 (Q19, Q20, Q21) · O7 (Q22, Q23, Q24, Q30) · O8 (Q26, Q27, Q28).
- **Todo item do mapa tem seção:** sim; os itens deixados para M4, M7, M8 e M9 estão listados no mapa.
- **Reler como aluno:** Q14 pede uma opção ("ceder o direito") que o §3.2 ensina (B3, Ofício DIE 482/2021); a resposta completa não depende dela.

## Decisões do dono que esta aula registrou
- Carteira na **pessoa física** (isenção do provento); nada em holding (`06-tributacao-pf.md`).
- Primeira carteira **só de FIIs**, com foco em renda mensal; o MXRF11 (papel) é o primeiro fundo.

---
Revisão 15/12/2026: mapa do assunto em 7 camadas (contra a trilha e a C-Pro I 2.6); conteúdo novo em §0.1 (taxas), §1.1 (tijolo × imóvel direto, Lei 8.668 art. 13), §2.1 (segmentos), §2.2 (típico × atípico, Lei 8.245), §2.3 (concentração), §3.1 (amortização), §3.2 (emissão e preferência, Res. CVM 175 Anexo III art. 29 e parte geral arts. 48 e 70), §5.1 (IFIX), §7 (comprar a primeira cota), §8 (fechamento no formato da escola); contas com exemplo em §0, §3, §4; objetivos O1–O8; banco de 33 perguntas com gabarito; exercício e checagens apontando o banco. Numeração §0–§6 mantida.
2026-12-15 — checagem de fatos: 2 confirmados (aluguel direto tributável; aluguel de shopping com parte sobre vendas), 3 corrigidos (preferência: de "em geral, quem já é cotista tem prioridade" para "a norma não garante; regulamento ou assembleia define", com cessão pela B3; lote mínimo: de "não verificado" para lote-padrão de 1 cota; liquidez de R$ 1 mi/dia: de "convenção" para "costume sem fonte, nenhuma norma"), 0 sem fonte (mantidos marcados).
Fontes da checagem (lidas 2026-12-15): Decreto 9.580/2018 (RIR), art. 41: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/decreto/d9580.htm · Res. CVM 175 consolidada, parte geral arts. 48 § 2º VII e 70 III: https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf · Res. CVM 175, Anexo III, art. 29: https://conteudo.cvm.gov.br/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid_Anexo03.pdf · B3, Ofício DIE 482/2021 (direito de preferência, data de corte, exercício ou cessão): https://www.b3.com.br/data/files/88/C1/E7/5E/3D81C710107B2DB7AC094EA8/482.2021-DIE%20-%20Ref.%20Direito%20de%20Preferencia%20na%20Subscricao%20de%20Cotas%20de%20Fundos%20de%20Investimento%20Admitidas%20a%20Negociacao.pdf · B3, notícia SIGR11 (lote-padrão de 1 cota): https://www.b3.com.br/pt_br/noticias/cotas-do-fii-sig-cap-comecam-a-ser-negociadas-na-b3.htm · Malls Brasil Plural FII, informe trimestral 1T2020 (aluguel mínimo + percentual sobre vendas): https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?cvm=true&id=96605
