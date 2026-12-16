# Aula 1.4 — Taxa real

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Juros, inflação e tempo |
| Duração-alvo | ~11,9 min de narração (≈ 2075 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno calcula a taxa real pela fórmula de Fisher (e o caminho de volta, da real para a nominal), explica por que subtrair exagera, casa os períodos da taxa e da inflação, diferencia a taxa real que já aconteceu da esperada, lembra que o imposto incide também sobre a parte que só repôs a inflação, e mostra com casos reais por que "rendeu 10%" pode ser pouco ou até prejuízo. |
| Pré-requisito | Aulas 1.2 (taxas equivalentes, mesmo período) e 1.3 (inflação, IPCA, acumular) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §1 (taxa real = (1 + taxa) ÷ (1 + inflação) − 1; CDI 13,65% e IPCA 4,82% → 8,42%; crença "é só subtrair": 8,83%; caminho de volta: IPCA + 7,49% com 4,82% → 12,67%; pausa: 11% e 4% → 6,73% × 7%), §2 (pegadinha: o IR incide sobre todo o ganho, inclusive a parte que só repôs a inflação), banco P1 (12% e 5% → 6,67%) · `05-valuation-e-preco-justo.md` §1 (Fisher: (1 + nominal) = (1 + real) × (1 + inflação); taxa real do CDI 8,42%) · aula 0.4 A3 (CDB 100% do CDI por 1 ano: 11,26% líquido) · `08` §5 item 6 (crenças erradas) · ANBIMA CPA v1.2 item 1.3.1, taxa nominal × real (via caderno M3, "Mapa do assunto") · **CDI mensal**, BCB/SGS série 4391, https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2021&dataFinal=31/12/2021 e …2015 (lido 2026-12-15): acumulado 2021 = 4,44%; 2015 = 13,26% [conta nossa sobre a série]; nov/2026 = 0,97% · **poupança**, BCB/SGS série 195 (rentabilidade no período, depósitos do dia 1º), https://api.bcb.gov.br/dados/serie/bcdata.sgs.195/dados?formato=json&dataInicial=01/01/2021&dataFinal=31/12/2021 (lido 2026-12-15): acumulado 2021 = 2,99% [conta nossa] · **IPCA 12 meses**, BCB/SGS série 13522 (lido 2026-12-15): dez/2015 10,67%; dez/2021 10,06%; IPCA de nov/2026 0,36% (série 433) · **expectativas de inflação**: BCB, Focus — Relatório de Mercado, semanal, ex.: https://www.bcb.gov.br/content/focus/focus/R20261002.pdf (existência e periodicidade conferidas em 2026-12-15; nenhum número do Focus é usado na aula) · BCB, Calculadora do Cidadão, Correção de valores, abas "Índices de preços" e "CDI", https://www3.bcb.gov.br/CALCIDADAO/publico/exibirFormCorrecaoValores.do?method=exibirFormCorrecaoValores (lido 2026-12-15) |
| Caso real | 2021: o CDI rendeu 4,44% e a poupança 2,99%, com o IPCA em 10,06%. Taxa real: −5,11% e −6,42%. Quem "ganhou" na poupança terminou o ano comprando 6,4% menos. E 2015: o CDI rendeu 13,26% com IPCA de 10,67%, ganho real de só 2,34%; quem "rendeu 10%" naquele ano perdeu 0,61% de poder de compra. Contra dez/2026: CDI 13,65% e IPCA 4,82%, real de 8,42%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz do caderno M3 o §1 inteiro (fórmula, crença da subtração, caminho de volta, pausa e P1 do banco). A aplicação da taxa real à régua (Tesouro IPCA+, NTN-B do dia) fica em 3.3 e 3.10, como na GRADE; o IR da renda fixa em detalhe fica em 3.2 (aqui, só a ideia de que ele incide sobre a parte que repôs a inflação, com a tabela já vista na aula 0.4 A3). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um extrato de poupança de 2021: "saldo inicial R$ 1.000,00 · rendimento + R$ 29,90 · saldo final R$ 1.029,90", com uma seta verde. Ao lado, um carrinho de supermercado que custava R$ 1.000 em janeiro de 2021 e custa R$ 1.100,60 em dezembro. A seta verde fica vermelha.

**NARRAÇÃO:**
Em 2021, quem deixou mil reais na poupança terminou o ano com mil e trinta. O extrato mostrava rendimento positivo, em verde.
Mas, no mesmo ano, os preços subiram dez por cento. O que custava mil reais em janeiro custava mil e cem em dezembro. Esse poupador ganhou ou perdeu? Esta aula ensina a conta que responde: a taxa real.

### 2. O conceito: taxa nominal e taxa real (≈ 1 min 15 s)

**TELA:** duas réguas. A de cima, "taxa nominal: quanto o dinheiro cresceu em reais". A de baixo, "taxa real: quanto o poder de compra cresceu". A fórmula: "taxa real = (1 + taxa nominal) ÷ (1 + inflação) − 1". Exemplo com os números de dezembro de 2026: "CDI 13,65% · IPCA 4,82% → 1,1365 ÷ 1,0482 − 1 = 8,42%". Ao lado, riscada: "13,65 − 4,82 = 8,83%".

**NARRAÇÃO:**
Todo rendimento que você vê num extrato é uma **taxa nominal**: quanto o dinheiro cresceu em reais. Atenção: na aula de taxas equivalentes, "nominal" era outra coisa, o número do contrato antes da capitalização. Aqui, nominal quer dizer "antes de descontar a inflação". A mesma palavra, dois usos; o contexto diz qual é.
A **taxa real** é quanto o seu **poder de compra** cresceu. É a taxa nominal descontada a inflação.
A conta tem nome: fórmula de Fisher, de um economista americano. Divida um mais a taxa nominal por um mais a inflação, e tire um.
Com os números de dezembro de 2026: o CDI de treze vírgula sessenta e cinco por cento, e a inflação de quatro vírgula oitenta e dois. Um vírgula um três seis cinco dividido por um vírgula zero quatro oito dois, menos um. Dá **oito vírgula quarenta e dois por cento de ganho real**.
Por que dividir, e não subtrair? Porque a inflação também incide sobre o que você ganhou. O rendimento chega em reais que, eles também, compram menos no fim do ano. A subtração, treze sessenta e cinco menos quatro oitenta e dois, dá oito vírgula oitenta e três: uma ideia aproximada, mas que exagera o ganho. Com taxas baixas o erro é pequeno; com taxas altas, cresce. Para decidir, use a divisão.

### 3. Exemplo real: 2021 e 2015 (≈ 1 min 15 s)

**TELA:** uma tabela com dados do Banco Central (SGS). "2021: CDI 4,44% · poupança 2,99% · IPCA 10,06%". A conta: "CDI: 1,0444 ÷ 1,1006 − 1 = −5,11%"; "poupança: 1,0299 ÷ 1,1006 − 1 = −6,42%". Depois, "2015: CDI 13,26% · IPCA 10,67% → +2,34%"; "quem rendeu 10% em 2015: 1,10 ÷ 1,1067 − 1 = −0,61%". Por fim, "dez/2026: CDI 13,65% · IPCA 4,82% → +8,42%".

**NARRAÇÃO:**
Três anos, três histórias, com os dados do Banco Central.
Em 2021, o CDI rendeu quatro vírgula quarenta e quatro por cento no ano, e a poupança, dois vírgula noventa e nove. A inflação foi de dez vírgula zero seis. A taxa real do CDI: um vírgula zero quatro quatro quatro dividido por um vírgula um zero zero seis, menos um. Menos cinco vírgula onze por cento. A da poupança: menos seis vírgula quarenta e dois.
Os extratos mostravam rendimento positivo. Mas quem tinha mil reais na poupança terminou o ano com um dinheiro que comprava o que novecentos e trinta e seis compravam em janeiro. Esse é o poupador da abertura: ele perdeu.
Em 2015, o CDI rendeu treze vírgula vinte e seis por cento. Parece ótimo. Mas a inflação foi de dez vírgula sessenta e sete. Ganho real: dois vírgula trinta e quatro. E quem comemorou "rendi dez por cento" naquele ano, na verdade, perdeu zero vírgula sessenta e um por cento de poder de compra.
Agora compare com dezembro de 2026: um CDI parecido com o de 2015, treze vírgula sessenta e cinco, e uma inflação de menos da metade. Ganho real de oito vírgula quarenta e dois. A mesma taxa nominal pode ser muita ou pouca. Quem decide é a inflação do mesmo período.

### 4. O que você abre mão (≈ 30 s)

**TELA:** um contrato de CDB com "13,65% ao ano" em destaque e, embaixo, em letras pequenas, "ganho real: depende da inflação que ainda vai acontecer". Um ponto de interrogação sobre o ano seguinte.

**NARRAÇÃO:**
A taxa real tem um preço: ela só é conhecida depois. Quando você aplica, sabe a taxa nominal, ou pelo menos o indexador. A inflação dos próximos doze meses, ninguém sabe. Uma aplicação com rendimento nominal garantido não tem ganho real garantido.
Existem investimentos que travam a taxa real, pagando a inflação mais uma taxa fixa, como o Tesouro IPCA mais. Mas, como você viu na aula de objetivos, eles têm outros custos: o preço oscila no caminho. O módulo de renda fixa mostra essa troca.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "sempre que ouvir 'rendeu X%', pergunte: e a inflação no mesmo período? e depois do imposto?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: sempre que alguém disser "esse investimento rendeu tanto por cento", faça duas perguntas. Qual foi a inflação no mesmo período? E quanto sobra depois do imposto? Sem essas duas respostas, o número não diz se a pessoa ficou mais rica.

### 6. Aprofundando (≈ 6 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta, e o caminho de volta", "A2 · o mesmo período", "A3 · o real que já aconteceu e o esperado", "A4 · o imposto come também a inflação", "A5 · na prática, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: taxa real é o ganho de poder de compra, e a conta é dividir, não subtrair. Agora, vamos aprofundar em cinco partes. A conta passo a passo e o caminho de volta. Por que a taxa e a inflação precisam ser do mesmo período. A diferença entre o ganho real que já aconteceu e o esperado. O imposto, que incide também sobre a parte que só repôs a inflação. E como fazer na prática, com as crenças erradas.

#### A1 — A conta, e o caminho de volta

**TELA:** três passos: "1. taxa e inflação como número: 11% → 1,11; 4% → 1,04"; "2. divida: 1,11 ÷ 1,04 = 1,0673"; "3. tire 1: 6,73%". Ao lado, "subtração: 11 − 4 = 7% (exagera)". Depois, o caminho de volta: "nominal = (1 + real) × (1 + inflação) − 1"; "IPCA + 7,49% com inflação de 4,82% → 1,0749 × 1,0482 − 1 = 12,67%". Por fim, um quadro "o erro da subtração cresce com as taxas": "exemplo no nível de 1994: aplicação de 50% ao mês com inflação de 47% ao mês → real = 1,50 ÷ 1,47 − 1 = 2,0%; subtração = 3%".

**NARRAÇÃO:**
A conta em três passos. Um: escreva a taxa e a inflação como "um mais". Onze por cento vira um vírgula onze; quatro por cento, um vírgula zero quatro. Dois: divida. Um vírgula onze dividido por um vírgula zero quatro dá um vírgula zero seis sete três. Três: tire um. Seis vírgula setenta e três por cento de ganho real. A subtração daria sete, um pouco mais.
A mesma fórmula serve no sentido contrário. Se você sabe a taxa real e a inflação, acha a nominal: um mais a real, vezes um mais a inflação, menos um. O Tesouro IPCA mais com vencimento em 2035 pagava, em dezembro de 2026, a inflação mais sete vírgula quarenta e nove por cento ao ano. Com a inflação de quatro vírgula oitenta e dois, isso equivale a uma taxa nominal de doze vírgula sessenta e sete. Essa conta de volta é útil para comparar um título que paga inflação mais uma taxa com um que paga uma taxa fixa; o módulo três usa isso.
E uma conta para ver o tamanho do erro da subtração. Num mês de inflação de quarenta e sete por cento, como em 1994, uma aplicação que rendesse cinquenta por cento no mês teria um ganho real de um vírgula cinquenta dividido por um vírgula quarenta e sete, menos um: dois por cento. A subtração diria três. Um erro de cinquenta por cento sobre o ganho. Com taxas altas, só a divisão serve.

#### A2 — O mesmo período

**TELA:** dois cartões. Certo: "novembro de 2026: CDI no mês 0,97% · IPCA no mês 0,36% → 1,0097 ÷ 1,0036 − 1 = 0,61% real no mês". Errado, riscado: "CDI ao ano 13,65% ÷ IPCA do mês 0,36%". E um terceiro: "12 meses com 12 meses: CDI acumulado de dez/2025 a nov/2026 × IPCA em 12 meses de nov/2026 (série 13522)".

**NARRAÇÃO:**
A regra das taxas equivalentes vale aqui também: a taxa e a inflação precisam ser do **mesmo período**. Mês com mês, doze meses com doze meses, os mesmos doze meses.
Em novembro de 2026, o CDI rendeu zero vírgula noventa e sete por cento no mês, e o IPCA do mês foi zero vírgula trinta e seis. Ganho real no mês: um vírgula zero zero nove sete dividido por um vírgula zero zero três seis, menos um. Zero vírgula sessenta e um por cento.
O erro comum é misturar: a taxa do CDI ao ano com a inflação de um mês, ou o rendimento de um investimento em 2026 com a inflação de 2025. A conta sai, mas não quer dizer nada.
Para um ano, junte os doze meses do investimento, multiplicando, e compare com o IPCA acumulado nos mesmos doze meses, que é a série treze mil quinhentos e vinte e dois, do mês final.

#### A3 — O real que já aconteceu e o esperado

**TELA:** uma linha do tempo cortada em "hoje". À esquerda, "passado: taxa real realizada = (1 + taxa que rendeu) ÷ (1 + inflação que aconteceu) − 1". À direita, "futuro: taxa real esperada = (1 + taxa contratada) ÷ (1 + inflação esperada) − 1". Dois cenários para os próximos 12 meses, com CDI de 13,65%: "inflação de 4% → real de 9,28%"; "inflação de 6% → real de 7,22%". Rodapé: "expectativas do mercado: Relatório Focus, Banco Central, semanal".

**NARRAÇÃO:**
A taxa real existe em dois tempos.
A do passado, que já aconteceu, é a que fizemos até agora: com a taxa que o investimento rendeu e a inflação que de fato houve. É uma medida de resultado. Diz se você ganhou.
A do futuro é uma estimativa. Você conhece a taxa contratada, mas não a inflação que vai vir. Então faz cenários. Se o CDI ficar em treze vírgula sessenta e cinco pelos próximos doze meses e a inflação for de quatro por cento, o ganho real será de nove vírgula vinte e oito. Se a inflação for de seis, sete vírgula vinte e dois. Uma diferença de dois pontos de inflação come dois pontos de ganho real, aproximadamente.
Para ter uma ideia da inflação esperada, o Banco Central publica toda semana as projeções de bancos, gestoras e outras instituições do mercado, num relatório chamado **Focus**. É uma expectativa, não uma promessa: o mercado erra, como todo mundo.
E é aqui que um título que paga a inflação mais uma taxa fixa muda o jogo: ele troca a incerteza da inflação por uma taxa real combinada na compra, para quem leva até o vencimento. O módulo três ensina a comparar os dois tipos.

#### A4 — O imposto come também a inflação

**TELA:** uma barra de ganho de um CDB de 100% do CDI por um ano: "ganho bruto 13,65%", dividida em duas partes, "repôs a inflação: 4,82%" e "ganho real". Um carimbo "IR de 17,5% sobre a barra inteira". As contas: "bruto: 1,1365 ÷ 1,0482 − 1 = 8,42% real"; "líquido: 11,26% (aula 0.4) → 1,1126 ÷ 1,0482 − 1 = 6,14% real".

**NARRAÇÃO:**
Um detalhe que pesa: o imposto de renda da renda fixa incide sobre **todo** o ganho nominal, inclusive a parte que só repôs a inflação. Ele não sabe o que é ganho real.
Lembra da aula de reserva de emergência? Um CDB de cem por cento do CDI, por um ano, rende treze vírgula sessenta e cinco bruto e onze vírgula vinte e seis líquido, com a alíquota de dezessete e meio por cento. A taxa real bruta é de oito vírgula quarenta e dois. A real líquida, de onze vírgula vinte e seis contra quatro vírgula oitenta e dois de inflação, é de seis vírgula catorze.
O imposto levou dois vírgula trinta e nove pontos do ganho nominal e dois vírgula vinte e oito do ganho real, que era bem menor. No nominal, foi um corte de dezessete e meio por cento; no real, de vinte e sete por cento. O imposto pesa mais sobre o ganho real do que a alíquota sugere. Quanto maior a inflação, maior esse efeito.
Por isso, ao comparar investimentos, a régua certa é a taxa real **líquida**: depois do imposto e depois da inflação. O módulo de renda fixa detalha o imposto de cada produto.

#### A5 — Na prática, e as crenças erradas

**TELA:** uma planilha: "A1: taxa nominal 13,65% · A2: inflação 4,82% · A3: =(1+A1)/(1+A2)-1 → 8,42%". Depois, a Calculadora do Cidadão, duas telas: "Correção de valores → CDI: R$ 1.000 de jan/2021 a dez/2021" e "Correção de valores → Índices de preços → IPCA: mesmo valor, mesmas datas"; "real = valor pelo CDI ÷ valor pelo IPCA − 1". Por fim, três frases que ganham ✗: "taxa real é subtrair", "rendeu, então ganhei", "poupança protege da inflação".

**NARRAÇÃO:**
Na planilha, é uma linha: abre parênteses, um mais a taxa, fecha, dividido por, abre parênteses, um mais a inflação, fecha, menos um.
E há um jeito oficial de conferir um período passado sem montar nada: a Calculadora do Cidadão, que você usou na aula de inflação. Ela corrige um valor pelo CDI e, em outra aba, pelo IPCA. Corrija mil reais pelo CDI de janeiro a dezembro de um ano, e depois pelo IPCA, nas mesmas datas. Divida o primeiro resultado pelo segundo e tire um. É a taxa real do período.
E três crenças erradas.
"Taxa real é a taxa menos a inflação." É uma aproximação que exagera o ganho, e o erro cresce com as taxas. A conta é dividir.
"Rendeu, então ganhei." Em 2021, o CDI rendeu e a poupança rendeu, e os dois perderam para a inflação. Rendimento positivo não é ganho real.
"A poupança protege da inflação." Em 2021, a poupança rendeu dois vírgula noventa e nove contra dez vírgula zero seis de inflação: menos seis vírgula quarenta e dois por cento em poder de compra. Ela pode proteger em alguns anos e não em outros; não existe garantia.

### 7. Com a IA (≈ 1 min 35 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Meu investimento rendeu 11% em 12 meses, e a inflação dos mesmos 12 meses foi de 4%. Qual foi o meu ganho real? Mostre a conta." Um cartão "a IA devolveu" (exemplo): "Taxa real é o ganho de poder de compra. Ganho real = 11% − 4% = 7%." Um cartão "confira": "conceito ✓"; "subtraiu ✗: 1,11 ÷ 1,04 − 1 = 6,73%".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça: "meu investimento rendeu onze por cento em doze meses, e a inflação dos mesmos doze meses foi de quatro. Qual foi o meu ganho real? Mostre a conta".
Uma resposta típica explica bem o conceito, o ganho de poder de compra, e depois subtrai: onze menos quatro, sete por cento.
Confira com a seção dois: a conta é dividir, não subtrair. Um vírgula onze dividido por um vírgula zero quatro, menos um: seis vírgula setenta e três. A subtração sai um pouco maior que o certo, e o erro cresce quando as taxas são altas. Peça a conta escrita, e diga qual fórmula você quer.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Um CDB de 100% do CDI rendeu 13,65% brutos em 12 meses, com IR de 17,5%. Calcule o ganho real líquido, com o IPCA dos mesmos 12 meses, e diga de que mês a que mês é a inflação usada." Resposta de exemplo: "IPCA: 4,26%. Ganho real: 1,1365 ÷ 1,0426 − 1 = 9,0%. Esse é o seu ganho." Marcas: "dividiu ✓"; "inflação de outro período, de memória ✗ (dez/2025–nov/2026: 4,82%, SGS 13522)"; "taxa real bruta chamada de ganho ✗ (líquida: 11,26% → real líquida 1,1126 ÷ 1,0482 − 1 = 6,14%)".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A dois e A quatro: passe um CDB de cem por cento do CDI que rendeu treze vírgula sessenta e cinco por cento brutos em doze meses, e peça o ganho real líquido, com a inflação dos mesmos doze meses, dizendo de que mês a que mês ela vai.
Os erros típicos deste nível. Ela usa uma inflação de outro período, de memória: o IPCA de 2025, quatro vírgula vinte e seis, no lugar dos quatro vírgula oitenta e dois dos mesmos doze meses do investimento. Confira na série treze mil quinhentos e vinte e dois.
E ela calcula a taxa real bruta, nove por cento, e chama de ganho, esquecendo que o imposto incide sobre o ganho nominal inteiro, inclusive a parte que só repôs a inflação. Com os onze vírgula vinte e seis líquidos e a inflação certa, o ganho real líquido é de seis vírgula catorze.
Desta vez ela dividiu, como devia. Confira mesmo assim.

### 8. Fechamento (≈ 30 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: a taxa real é o quanto o seu poder de compra cresceu. A conta é um mais a taxa, dividido por um mais a inflação do mesmo período, menos um. Uma taxa nominal alta pode ser pouca se a inflação for alta, e o imposto incide também sobre a parte que só repôs a inflação.
Na próxima aula, a taxa vira ferramenta de decisão: quanto vale hoje um dinheiro que só chega no futuro, e o que é custo de oportunidade.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um investimento rendeu 9% num ano em que a inflação foi 6%. Qual o ganho real? E pela subtração? *(→ §2, A1)*
2. Você pode escolher entre um título que paga 12,5% ao ano e outro que paga a inflação mais 7% ao ano, pelo mesmo prazo. A partir de que inflação o segundo rende mais? *(→ A1, A3)*
3. Um amigo diz: "no ano passado o meu fundo rendeu 6% e a inflação foi 5%; ganhei 1% de verdade". Você sabe que ele pagou 15% de IR sobre o ganho. Ele ganhou mesmo? *(→ A4)*

<details><summary>Respostas</summary>

1. 1,09 ÷ 1,06 − 1 ≈ **2,83%**. Pela subtração, 3%, que exagera. (§2, A1)
2. O de inflação + 7% rende mais quando (1,07) × (1 + inflação) > 1,125, ou seja, inflação > 1,125 ÷ 1,07 − 1 ≈ **5,14%**. Abaixo disso, o prefixado ganha. (A1, A3)
3. Líquido: 6% × (1 − 0,15) = 5,1%. Real líquido: 1,051 ÷ 1,05 − 1 ≈ **0,10%**. Praticamente zero: o imposto, que incidiu também sobre a parte que só repôs a inflação, levou quase todo o ganho real. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Na Calculadora do Cidadão (A5), corrija R$ 1.000 pelo CDI e pelo IPCA, de janeiro a dezembro do último ano fechado. Calcule a taxa real do CDI naquele ano.
2. Faça o mesmo com a poupança (aba "Poupança" da calculadora). Qual teve ganho real maior?
3. Se você tiver um investimento, pegue o rendimento líquido dos últimos 12 meses no extrato e o IPCA em 12 meses do mesmo mês final (série 13522, aula 1.3 A5). Calcule o ganho real líquido (A2, A4).

Os seus números ficam com você.

## Frase-resumo

> **Taxa real = (1 + taxa) ÷ (1 + inflação do mesmo período) − 1. Dividir, não subtrair. "Rendeu X%" sem a inflação e o imposto não diz se você ficou mais rico.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Taxa nominal (aqui) | quanto o dinheiro cresceu em reais, antes de descontar a inflação |
| Taxa real | quanto o poder de compra cresceu: (1 + nominal) ÷ (1 + inflação) − 1 |
| Fórmula de Fisher | (1 + nominal) = (1 + real) × (1 + inflação) |
| Juro real negativo | quando a inflação supera o rendimento: o poder de compra cai, mesmo com rendimento positivo |
| Taxa real realizada | a do passado, com a inflação que aconteceu |
| Taxa real esperada | a do futuro, com uma inflação estimada (cenários) |
| Relatório Focus | publicação semanal do Banco Central com as projeções de inflação e juros do mercado |
| Taxa real líquida | o ganho de poder de compra depois do imposto e da inflação |
| Tesouro IPCA+ | título do governo que paga a inflação mais uma taxa real fixa; o módulo 3 explica |
