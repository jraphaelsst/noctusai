# Aula 17.10 — Benchmark: com o que comparar a carteira

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~10,3 min de narração (≈ 1.795 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno escolhe o **benchmark** da carteira (e de cada classe) pela **finalidade**, antes de olhar o resultado — CDI líquido para renda e papel que acompanha os juros, Tesouro IPCA+ (ganho real) para o longo prazo, IFIX para o mercado de fundos imobiliários —; compara **na mesma conta** (líquido com líquido, retorno total com retorno total, mesmo período, mesma convenção de anualizar); monta um **benchmark composto** com os pesos-alvo da carteira; mede a carteira contra ele passo a passo, em mais de uma janela; e refuta "comparar o DY com o CDI" e "escolher a régua que favorece". |
| Pré-requisito | Aula 17.9 (pesos-alvo → aula 17.9 A1); aula 17.4 (retorno da carteira e anualizar → aula 17.4 A3); aula 6.11 (o IFIX: retorno total, carteira teórica, régua e não produto → aula 6.11 A3, A4); aula 7.7 (a mesma conta e o CDI líquido → aula 7.7 A1, A2); aula 7.2 (DY simples × composto → aula 7.2 A2); aula 3.10 (as duas réguas e qual para qual uso → aula 3.10 A2, A3); aula 11.7 (retorno total e ETF → aula 11.7 A3, A4); aula 5.3 (performance sobre um índice → aula 5.3 A3) |
| Fontes (internas, não narradas) | GRADE, linha 17.10 · **caderno C-M3 "Decisões do dono"** (régua: CDI líquido para papel e renda que acompanha juros; Tesouro IPCA+ para ganho real de longo prazo) · **caderno C-M6 §5.1** e aula 6.11 (IFIX: índice de retorno total da B3, carteira teórica, régua e não produto; IFIX como benchmark da carteira; 26/10/2026, −5,68%, nenhum dos 97 fundos subiu) · **caderno C-M7 §4.1** (DY simples × composto: o padrão da carteira e dos benchmarks fica em aberto, opções; exemplo MXRF11: 12 × R$ 0,095 = R$ 1,14 ÷ R$ 8,53 = 13,4% simples, ≈ 14,2% composto; o relatório do fundo, 1,07% ao mês → 13,62% ao ano; a pesquisa `05` usa simples e a `10` usa composta) · **CFA Institute, *Elements of an Investment Policy Statement for Individual Investors*, mai/2010**, https://rpc.cfainstitute.org/-/media/documents/article/position-paper/investment-policy-statement-individual-investors.pdf (lido 2026-12-16): 3b, "a benchmark for performance should be identified" por classe; "Overall fund returns, weighted according to strategic target allocations, may be constructed and compared with overall actual fund performance"; 4a, "objective, reliable mechanism for reporting investment performance" · **B3, COTAHIST 2025 e 2026** (lidos 2026-12-16), preços de fim de mês; **proventos de MXRF11, KNCR11 e KNIP11** pela base pública do Yahoo Finance, conferidos contra a pesquisa `10` (T4); **BCB, SGS** série 4391 (CDI mensal) e 433 (IPCA), lidos 2026-12-16 · contas, fev/2025–nov/2026 (22 meses) e dez/2025–nov/2026 (12 meses), **[análise]**: C1 (50% CDI, 30% XFIX11, 20% BOVA11, rebalanceada) 29,09% com o CDI bruto e 26,76% com o CDI líquido; CDI bruto 27,64%; CDI líquido (15% no resgate) 23,49%; CDI líquido aproximado mês a mês (85% do CDI de cada mês) 23,07%, 12m 11,91%; XFIX11 20,98% (12m 0,62%); BOVA11 43,07%; IPCA 8,75%; carteira da Bia [exemplo] = 80% nos três FIIs de papel em pesos iguais, retorno total, + 20% CDI líquido aproximado, rebalanceada: 26,37% (13,62% a.a.; 12m 10,31%); a mesma só com preço: 5,54%; benchmark composto 80% XFIX11 + 20% CDI líquido aproximado: 21,49% (12m 2,82%); MXRF11, proventos 12m R$ 1,1895, preço nov/2025 R$ 9,63, nov/2026 R$ 8,96: DY 13,3% sobre o preço atual, 12,4% sobre o preço inicial, retorno total 12m 5,33% · **[não verificado: se o XFIX11 distribui ou reinveste os rendimentos dos fundos; se distribuir, a série de preço subestima o retorno total do ETF]** · Da prática: **[análise]** |
| Caso real | A mesma carteira, cinco veredictos (caso de estudo, não recomendação; [análise], com uma carteira [exemplo] montada com fundos reais). Em 22 meses (fev/2025–nov/2026), uma carteira com 80% em três fundos de papel e 20% em renda fixa pós-fixada rendeu 26,4% com os proventos e 5,5% só no preço. Contra o CDI líquido (23,1%), ganhou; contra o IFIX via XFIX11 (21,0%) e contra o benchmark composto (21,5%), ganhou mais; só no preço, parecia perder de todos. E, nos últimos 12 meses, perdeu do CDI líquido (10,3% × 11,9%). O resultado depende da régua, da conta e da janela: por isso as três se escolhem antes. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (GRADE: "a escrever"). Traz o caderno C-M3 "Decisões", C-M6 §5.1 e C-M7 §4.1. **Promessas cumpridas:** caderno C-M3 "Decisões" e aula 3.10 (a régua como benchmark da carteira: CDI líquido para renda e papel; Tesouro IPCA+ para ganho real longo → §2, A1); caderno C-M6 §5.1 e aula 6.11 (IFIX como benchmark da carteira de FII; retorno total, carteira teórica, régua e não produto → A1, A2); caderno C-M7 §4.1 (DY simples × composto como padrão da carteira e dos benchmarks → A2, com as opções, GRADE D8); README do módulo 7 (comparar a carteira com a régua → A4). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6, D7; GRADE D8 (o padrão simples × composto: a aula mostra as duas opções e a regra — o mesmo dos dois lados — e não escolhe); carteira da Bia [exemplo]. **Desvio do plano:** o plano citava o CDI líquido de 12 meses como 11,98%; as contas desta aula dão 12,02% (15% no resgate) e 11,91% (aproximação mês a mês); a aula usa os números da própria conta, cada um com o método, e não usa o 11,98% [não conferido]. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um placar com "Minha carteira: +26%". Ao lado, um ponto de interrogação: "contra o quê?". Cinco placas aparecem uma a uma, cada uma com um resultado diferente: "ganhou", "ganhou", "perdeu", "ganhou", "perdeu".

**NARRAÇÃO:**
A carteira subiu vinte e seis por cento. Isso é bom? Depende: contra o quê, em que conta e em que período.
Nesta aula, o benchmark: a régua com que você compara a carteira. E por que ela se escolhe antes de olhar o resultado.

### 2. O conceito: a régua vem da finalidade, e a conta é a mesma dos dois lados (≈ 2 min)

**TELA:** um cartão "**Benchmark** = a alternativa que você teria se não montasse esta carteira; a régua contra a qual ela é medida". Uma tabela "finalidade → régua" (caderno C-M3; aula 3.10 A2): "renda que acompanha os juros, fundos de papel → **CDI líquido**" · "ganho acima da inflação no longo prazo → **Tesouro IPCA+** (juro real)" · "o mercado de fundos imobiliários → **IFIX** (aula 6.11 A3)" · "ações → **Ibovespa**". Embaixo, três regras: "1 · escolher **antes**, pela finalidade" · "2 · a **mesma conta** dos dois lados: líquido com líquido, retorno total com retorno total, mesmo período" · "3 · uma régua por classe e uma composta para a carteira (A3)". Rodapé: "CFA Institute, *Elements of an Investment Policy Statement*, 2010: 'um benchmark de desempenho deve ser identificado'".

**NARRAÇÃO:**
Benchmark é uma palavra em inglês para régua. É a alternativa que você teria se não montasse esta carteira, e contra ela você mede se o trabalho valeu a pena.
A régua vem da **finalidade**. Você já conhece as duas da aula três dez. Para a renda que acompanha os juros, como os fundos de papel, a régua é o CDI líquido: é a alternativa mais parecida, sem risco de cota. Para ganhar da inflação no longo prazo, a régua é o Tesouro IPCA mais, o juro real. Para o mercado de fundos imobiliários, o IFIX, o índice da aula seis onze. Para ações, o Ibovespa.
E duas regras que valem sempre.
Primeira: escolha a régua **antes** de ver o resultado. Quem escolhe depois sempre acha uma régua que perdeu.
Segunda: a **mesma conta** dos dois lados. Líquido com líquido, retorno total com retorno total, o mesmo período, a mesma forma de anualizar. A aula sete sete ensinou isso para um fundo; agora vale para a carteira inteira.
Um guia do CFA Institute, a associação internacional de analistas, para a política de investimento de pessoas físicas, de dois mil e dez, diz o mesmo: para cada classe, um benchmark identificado na política, escrito antes.

### 3. Exemplo real: a mesma carteira, cinco veredictos (≈ 2 min)

**TELA:** a carteira da Bia [exemplo]: "80% em três fundos de papel reais (MXRF11, KNCR11, KNIP11), pesos iguais · 20% em renda fixa pós-fixada · fev/2025–nov/2026, 22 meses". O resultado, com os proventos: "**+26,4%**". Depois, cinco placas lado a lado [análise]: "CDI líquido: +23,1% → **ganhou**" · "IFIX, via XFIX11: +21,0% → **ganhou**" · "composto 80% IFIX + 20% CDI líquido: +21,5% → **ganhou**" · "**só o preço** da carteira (5,5%) contra o CDI líquido → parece **perder**, conta errada" · "últimos 12 meses: carteira +10,3% × CDI líquido +11,9% → **perdeu**". Rodapé: "B3, COTAHIST; proventos via Yahoo Finance, conferidos; BCB, SGS; contas nossas · CDI líquido aproximado: 85% do CDI de cada mês · fundos reais usados como caso de estudo, não recomendação".

**NARRAÇÃO:**
Um caso com números reais. A carteira inventada da Bia: oitenta por cento em três fundos de papel de verdade, em partes iguais, e vinte por cento em renda fixa pós-fixada. Em vinte e dois meses, de fevereiro de dois mil e vinte e cinco a novembro de dois mil e vinte e seis, contando os proventos, ela rendeu vinte e seis vírgula quatro por cento.
Agora, cinco veredictos.
Contra o CDI líquido, vinte e três vírgula um: ganhou.
Contra o IFIX, medido pelo fundo de índice que o copia, vinte e um: ganhou.
Contra uma régua composta, oitenta por cento IFIX e vinte por cento CDI líquido, vinte e um e meio: ganhou.
Agora o erro. Se a Bia olhar só o preço das cotas, sem os proventos, a carteira rendeu cinco e meio por cento, e parece ter perdido de tudo. É a conta errada: os fundos de papel pagam quase tudo em proventos, e a régua do CDI conta os juros.
E o último: nos doze meses até novembro de dois mil e vinte e seis, a carteira rendeu dez vírgula três, e o CDI líquido, onze vírgula nove. Perdeu.
A mesma carteira, cinco veredictos. O que mudou foi a régua, a conta e a janela. Por isso as três se escolhem antes.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "régua escrita antes: um julgamento honesto da carteira". Do outro: "às vezes, a régua diz que a sua carteira perdeu · dá trabalho: proventos, imposto, mesmo período · uma régua só nunca conta tudo (risco fica para a aula seguinte)".

**NARRAÇÃO:**
O que você abre mão. Uma régua escrita antes é honesta, e às vezes ela diz que você perdeu. Dá trabalho: somar proventos, descontar imposto, alinhar as datas. E nenhuma régua conta tudo: duas carteiras com o mesmo retorno podem ter riscos muito diferentes, e isso é a próxima aula.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "escreva a régua na política, ao lado dos pesos, com a conta: 'carteira, retorno total líquido, contra X, mesmo período, olhado a cada 12 meses e desde o início'".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: escreva a régua na sua política, ao lado dos pesos, com a conta inteira. Retorno total líquido, contra qual régua, olhado a cada doze meses e desde o início. Escrita assim, ela não muda de ideia quando o resultado é ruim.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · escolher o benchmark pela finalidade", "A2 · a mesma conta: líquido, total e no mesmo período", "A3 · o benchmark composto", "A4 · medir a carteira contra o benchmark, passo a passo", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a régua vem da finalidade, escolhida antes, na mesma conta. Agora, cinco partes: escolher a régua de cada parte, os detalhes da mesma conta, a régua composta, a medição passo a passo e as crenças erradas.

#### A1 — Escolher o benchmark pela finalidade

**TELA:** uma tabela "parte da carteira → finalidade → régua → por quê". "Reserva → liquidez → CDI líquido (ou o Tesouro Selic) → é o que ela é". "Renda fixa pós → render com os juros → CDI líquido → mesma alternativa". "FII de papel → renda que acompanha juros → CDI líquido (aula 7.7 A2)". "FII de tijolo e a carteira de FII → o mercado de FII → IFIX (aula 6.11 A3)". "Ganho real de longo prazo (aposentadoria) → bater a inflação → IPCA + o juro real do Tesouro IPCA+ (aula 3.10 A1)". "Ações → o mercado → Ibovespa". Um cartão sobre o IFIX: "índice de **retorno total** da B3 · **carteira teórica**, régua e não produto · para investir nele, um ETF que o copia, com taxa (aula 6.11 A4; aula 11.7 A4)". Outro: "duas réguas para a mesma parte respondem duas perguntas: o CDI líquido responde 'valeu a pena correr o risco?'; o IFIX responde 'escolhi bem os fundos?'".

**NARRAÇÃO:**
Cada parte da carteira tem uma finalidade, e a finalidade escolhe a régua.
A reserva e a renda fixa pós-fixada: CDI líquido. É o que elas são.
Os fundos de papel, que dão renda que acompanha os juros: também o CDI líquido, como na aula sete sete.
Os fundos de tijolo e a carteira de fundos imobiliários como um todo: o IFIX. Lembre da aula seis onze: o IFIX é um índice de **retorno total**, que conta os proventos, e é uma carteira teórica, uma régua, não um produto. Quem quiser investir nele compra um fundo de índice que o copia, com taxa.
O dinheiro da aposentadoria, que precisa bater a inflação por muitos anos: a inflação mais o juro real que o Tesouro IPCA mais paga.
E repare numa coisa útil: duas réguas para a mesma parte respondem duas perguntas. Contra o CDI líquido, a pergunta é: valeu a pena correr o risco da cota? Contra o IFIX, a pergunta é outra: escolhi bem os fundos, ou teria sido melhor comprar o mercado inteiro? A Bia ganhou das duas no período longo. Se tivesse ganho do IFIX e perdido do CDI, a escolha dos fundos teria sido boa, e a decisão de estar em fundos imobiliários, não.

#### A2 — A mesma conta: líquido, total e no mesmo período

**TELA:** quatro regras com ✗ e ✓. "**1 · Líquido com líquido:** a carteira de FII isento × CDI **bruto** ✗ · × CDI líquido ✓ (aula 7.7 A2) · a C1 do módulo, 50% CDI, 30% XFIX11, 20% BOVA11: 29,1% com o CDI bruto, 26,8% com o CDI líquido". "**2 · Total com total:** só o preço × CDI ✗ (5,5% × 23,1%) · preço + proventos × CDI ✓ (26,4% × 23,1%) · o IFIX já é retorno total; um ETF que reinveste também; se distribui, some os proventos [não verificado para o XFIX11]". "**3 · Mesmo período:** a carteira de fev/2025 a nov/2026 contra o CDI do mesmo intervalo, nem um mês a mais". "**4 · Mesma forma de anualizar:** DY simples (soma de 12 meses ÷ preço) × composto (caderno C-M7; aula 7.2 A2) · MXRF11: 12 × R$ 0,095 ÷ R$ 8,53 = 13,4% simples ≈ 14,2% composto · o CDI anual é composto · as opções: (a) tudo composto; (b) tudo simples, com o CDI convertido · a aula não escolhe; a regra é o mesmo dos dois lados". Um cartão sobre o imposto: "CDI líquido de verdade = 15% sobre o ganho no resgate: 27,64% × 0,85 = 23,49% · a aproximação '85% de cada mês' dá 23,07% · escolha uma e use sempre a mesma".

**NARRAÇÃO:**
A mesma conta, em quatro regras.
**Líquido com líquido.** Os proventos dos fundos imobiliários são isentos para a pessoa física; o CDI paga imposto. Comparar com o CDI bruto faz qualquer fundo parecer pior. A carteira de exemplo do módulo, a C1, rendeu vinte e nove por cento com o CDI bruto na parte de renda fixa, e vinte e seis vírgula oito com o CDI líquido. Dois pontos de diferença só de conta.
**Total com total.** Preço mais proventos, contra o CDI, que já inclui os juros. O IFIX também já é retorno total. Um fundo de índice que reinveste os proventos também; se ele distribui, some os proventos.
**Mesmo período.** De fevereiro a novembro, contra o CDI de fevereiro a novembro. Nem um mês a mais.
**A mesma forma de anualizar.** O dividend yield pode ser somado de forma simples, doze proventos divididos pelo preço, ou de forma composta, como juros sobre juros, como na aula sete dois. Com o fundo do curso, treze vírgula quatro simples viram uns catorze vírgula dois compostos. O CDI anual é composto. O caderno do curso deixou em aberto qual padrão usar: tudo composto, ou tudo simples. A aula não escolhe. A regra é a mesma dos dois lados.
E até o imposto tem duas contas: quinze por cento sobre o ganho no resgate, ou uma aproximação de oitenta e cinco por cento do CDI de cada mês. Dão vinte e três e meio e vinte e três vírgula um. Escolha uma, e use sempre a mesma.

#### A3 — O benchmark composto

**TELA:** a conta do composto: "benchmark composto = Σ (peso-alvo da classe × régua da classe) · os pesos-alvo da política (aula 17.9 A1), não os pesos de hoje". A Bia: "80% FII → IFIX (via XFIX11) · 20% renda fixa → CDI líquido → composto mês a mês, rebalanceado". Resultado [análise]: "22 meses: carteira 26,4% × composto 21,5% → **+4,9 pontos** · 12 meses: 10,3% × 2,8% → **+7,5 pontos**". Um cartão: "o composto separa as duas decisões: a **alocação** (80/20) e a **seleção** (quais fundos)". A citação: "CFA IPS, 2010: retornos 'ponderados pelas alocações estratégicas-alvo' comparados com o desempenho real". Uma nota: "a C1 já é feita de índices (CDI, XFIX11, BOVA11): o composto dela com os mesmos pesos é ela mesma; o composto serve para a carteira que escolhe ativos".

**NARRAÇÃO:**
Uma carteira com várias classes pede uma régua com várias classes: o **benchmark composto**. A conta é a média ponderada das réguas, com os **pesos-alvo** da sua política, os da aula dezessete nove, e não os pesos de hoje.
Para a Bia: oitenta por cento IFIX e vinte por cento CDI líquido. Em vinte e dois meses, essa régua rendeu vinte e um e meio. A carteira, vinte e seis vírgula quatro. Quase cinco pontos acima. Nos últimos doze meses, a régua rendeu dois vírgula oito, e a carteira, dez vírgula três.
Por que o composto é útil? Porque ele separa duas decisões. A régua já tem a mesma **alocação** que a Bia escolheu, oitenta e vinte. Então a diferença entre a carteira e a régua mostra só a **seleção**: os fundos que ela escolheu, contra o mercado. O guia do CFA diz exatamente isso: retornos ponderados pelos pesos-alvo, comparados com o desempenho real.
Uma observação: se a sua carteira já é feita de índices, como a C1 do módulo, o composto com os mesmos pesos é ela mesma. O composto serve para quem escolhe ativos.

#### A4 — Medir a carteira contra o benchmark, passo a passo

**TELA:** cinco passos, cada um com a conta da Bia [análise]. "**1 · Escrever antes:** finalidade, régua, conta, janela (política)". "**2 · Retorno da carteira, mês a mês:** (valor final + proventos) ÷ valor inicial − 1, com aportes separados (aula 17.4 A4) · acumular (aula 17.4 A3)". "**3 · Retorno da régua, mesmos meses:** CDI (BCB, SGS 4391), IFIX ou o ETF (B3), IPCA (SGS 433)". "**4 · A diferença, em mais de uma janela:** desde o início (22 m): +3,3 pontos sobre o CDI líquido · +4,9 sobre o composto · 12 m: −1,6 sobre o CDI líquido · +7,5 sobre o composto". "**5 · O ganho real:** (1 + 26,37%) ÷ (1 + 8,75%) − 1 = **16,2%** acima do IPCA no período". Um cartão: "uma janela ruim não condena a carteira; várias janelas ruins contra a régua da finalidade, sim (critérios: aula 9.4 A3)".

**NARRAÇÃO:**
A medição, passo a passo.
Um: escrever antes, na política, a finalidade, a régua, a conta e a janela.
Dois: o retorno da carteira mês a mês, com os proventos, separando os aportes, como na aula dezessete quatro. E acumular.
Três: o retorno da régua nos mesmos meses. O CDI e o IPCA estão no site do Banco Central; o IFIX e os fundos de índice, na bolsa.
Quatro: a diferença, em mais de uma janela. Desde o início, a carteira da Bia ficou três pontos acima do CDI líquido e quase cinco acima do composto. Nos últimos doze meses, um vírgula seis abaixo do CDI líquido e sete e meio acima do composto. Leitura: os fundos que ela escolheu foram melhores que o mercado de fundos; mas, no último ano, estar em fundos imobiliários rendeu menos que ficar no CDI.
Cinco: o ganho real. Divida um mais o retorno por um mais a inflação. Vinte e seis vírgula quatro de retorno, com oito vírgula sete de inflação, dá dezesseis vírgula dois por cento acima da inflação no período.
E uma janela ruim não condena a carteira. Várias janelas ruins contra a régua da finalidade, sim: aí entra a revisão.

#### A5 — As crenças erradas

**TELA:** cinco frases com ✗. "'o DY do meu fundo é 13%, o CDI líquido é 12%: estou ganhando'" (MXRF11, 12 meses até nov/2026: DY 13,3% sobre o preço atual, mas o preço caiu de R$ 9,63 para R$ 8,96: retorno total **5,3%** × CDI líquido ~12%) · "'subiu 26%, está ótimo'" (contra o quê?) · "'o IFIX é a régua de qualquer carteira'" (só da parte em FII; e responde a pergunta da seleção) · "'perdi do CDI num ano, a estratégia falhou'" (janela única) · "'troco de régua quando a minha perde'" (escrever antes). Rodapé: "proventos e preços: Yahoo Finance e B3; contas nossas".

**NARRAÇÃO:**
Cinco crenças erradas.
"O dividend yield do meu fundo é treze por cento, e o CDI líquido é doze: estou ganhando." O fundo do curso, nos doze meses até novembro de dois mil e vinte e seis, pagou treze vírgula três por cento sobre o preço de hoje. Mas o preço caiu de nove e sessenta e três para oito e noventa e seis. O retorno total foi cinco vírgula três por cento. O yield é só a renda; o CDI líquido é o retorno inteiro. Não é a mesma conta.
"Subiu vinte e seis por cento, está ótimo." Contra o quê?
"O IFIX é a régua de qualquer carteira." É a régua da parte em fundos imobiliários, e responde se você escolheu bem os fundos, não se valeu a pena estar neles.
"Perdi do CDI num ano, a estratégia falhou." Uma janela não decide. Olhe desde o início e várias janelas.
"Troco de régua quando a minha perde." É exatamente o que a regra de escrever antes impede.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, escolher as réguas. Depois, a medição com o composto.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: as partes da minha carteira, a finalidade e o peso-alvo de cada uma] Para cada parte, sugira a régua pela finalidade (CDI líquido, Tesouro IPCA+, IFIX, Ibovespa) e diga por quê. Diga como calcular cada uma na mesma conta que a carteira (líquido, retorno total, mesmo período). Não recomende ativos". Confira: "régua pela finalidade, com o motivo ✓"; "sugeriu o CDI bruto para comparar com FII isento ✗"; "sugeriu o IFIX para a reserva de emergência ✗".

**NARRAÇÃO:**
Dê à IA as partes da carteira, a finalidade e o peso de cada uma, e peça a régua de cada parte, com o motivo e a conta. Dois erros típicos: o CDI bruto para comparar com fundo isento, e uma régua que não tem nada a ver com a finalidade, como o IFIX para a reserva.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexos: o valor da carteira mês a mês com aportes e proventos; o CDI mensal (BCB, SGS 4391); o IFIX ou o ETF mês a mês] Calcule o retorno da carteira mês a mês sem o efeito dos aportes, o benchmark composto com os meus pesos-alvo (80% IFIX, 20% CDI líquido = 85% do CDI de cada mês), acumule os dois desde o início e nos últimos 12 meses, e mostre a diferença. Mostre a fórmula de cada coluna". Confira: "mesmos meses dos dois lados ✓"; "usou os pesos de hoje no composto, e não os pesos-alvo ✗"; "contou o aporte como retorno ✗".

**NARRAÇÃO:**
No aprofundamento, entregue os valores mês a mês e as séries oficiais, e peça o composto com os seus pesos-alvo, nas duas janelas. Dois erros para pegar: usar os pesos de hoje no composto, e contar o aporte como se fosse retorno. Confira a fórmula de cada coluna.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: retorno ajustado ao risco, o índice de Sharpe".

**NARRAÇÃO:**
Resumindo: a régua vem da finalidade e se escreve antes; a conta é a mesma dos dois lados, líquida, total e no mesmo período; e uma carteira com várias classes se mede contra uma régua composta com os pesos-alvo.
Na próxima aula: duas carteiras com o mesmo retorno e riscos diferentes. Qual foi melhor?

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Qual a régua para (a) a reserva de emergência, (b) os fundos de papel, (c) a parte da aposentadoria que precisa bater a inflação por 20 anos? *(→ §2, A1)*
2. Uma carteira tem pesos-alvo 70% FII e 30% renda fixa. Num ano, o IFIX rendeu 8% e o CDI líquido 12%. Qual o retorno do benchmark composto? *(→ A3)*
3. Um fundo pagou 12% de DY em 12 meses, e a cota caiu 6% no mesmo período. O CDI líquido rendeu 11%. O fundo ganhou do CDI líquido? *(→ A2, A5)*

<details><summary>Respostas</summary>

1. (a) CDI líquido (ou o Tesouro Selic); (b) CDI líquido; (c) IPCA + o juro real do Tesouro IPCA+. (§2, A1)
2. 0,7 × 8% + 0,3 × 12% = 5,6% + 3,6% = **9,2%** (num período de um ano, a média ponderada; em vários meses, acumular mês a mês). (A3)
3. Não: o retorno total foi cerca de 12% − 6% ≈ **6%** (mais exatamente, depende de quando os proventos foram pagos), contra 11% do CDI líquido. O DY sozinho não é a mesma conta. (A2, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 50 min, fora do vídeo)

1. Para cada parte da sua carteira (ou da carteira inventada da Bia), escreva a finalidade e a régua (A1). Dados pessoais ficam fora do repositório.
2. Escreva a conta: líquido ou bruto, retorno total, a janela, e o padrão de anualizar (simples ou composto, igual dos dois lados) (A2).
3. Monte o benchmark composto com os pesos-alvo da aula 17.9 (A3).
4. Com 12 meses de dados (o seu extrato, ou as séries do BCB e da B3), meça a carteira contra cada régua, desde o início e nos últimos 12 meses (A4).
5. Calcule o ganho real contra o IPCA do período (A4).
6. Escreva, em duas frases, o que cada diferença diz: sobre a alocação, e sobre a seleção.

## Frase-resumo

> **A régua vem da finalidade e se escreve antes; compare na mesma conta — líquido, retorno total, mesmo período — e meça a carteira contra uma régua composta com os pesos-alvo, em mais de uma janela.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Benchmark | a régua: a alternativa contra a qual a carteira é medida |
| Benchmark composto | média ponderada das réguas de cada classe, com os pesos-alvo da política |
| Retorno total | variação do preço mais os proventos do período |
| Mesma conta | líquido com líquido, total com total, mesmo período, mesma forma de anualizar |
| Ganho real | (1 + retorno) ÷ (1 + inflação) − 1 |
| Alocação × seleção | o que a régua composta separa: quanto em cada classe × quais ativos dentro dela |
