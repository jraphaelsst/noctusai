# Aula 12.4 — Múltiplos: P/L, P/VP, EV/EBITDA e suas ressalvas

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 12 · Valuation básico |
| Duração-alvo | ~10,4 min de narração (≈ 1.820 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula P/L, P/VP, EV e EV/EBITDA a partir do preço, do número de ações e da DFP/ITR, usando o lucro e o patrimônio dos controladores e os 12 meses mais recentes; explica por que o EV soma a dívida e tira o caixa, e por que ele combina com o EBITDA; calcula o P/VP justificado de um banco, (ROE − g) ÷ (r − g), e diz o que o P/VP de mercado embute; compara uma empresa com pares e com a própria história sem cair nas armadilhas (pares não comparáveis, setor inteiro caro, ciclo, lucro não recorrente, datas misturadas); e refuta "P/L baixo é barato" e "P/VP abaixo de 1 é barato". |
| Pré-requisito | Aula 12.1 (abordagem relativa, → aula 12.1 A2); aula 11.1 (valor de mercado = preço × ações, → aula 11.1 A3); aula 10.3 (EBITDA pela regra da CVM, → aula 10.3 A3); aula 10.6 (12 meses, → aula 10.6 A5); aula 10.7 (ROE, → aula 10.7 A2); aula 10.8 (dívida líquida, → aula 10.8 A1); aula 10.9 (recorrente × não recorrente, → aula 10.9 A2); aula 7.6 (P/VP de FII, → aula 7.6 A2); custo de capital como estimativa (→ aula 12.3 A1) |
| Fontes (internas, não narradas) | GRADE 12.4 (C-Pro I 1.8.13 · AF6) · `05-valuation-e-preco-justo.md` §3 (múltiplos), §5 (P/L, EV/EBITDA; P/VP para bancos e P/VP justificado = (ROE − g)/(r − g); armadilhas do relativo: pares não comparáveis, setor caro, EBITDA ignora capex e capital de giro, lucro não recorrente, P/L baixo no pico do ciclo) · `09-analise-fundamentalista.md` AF6 ("múltiplos com ressalvas") · **CVM Dados Abertos, DFP 2025**, https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2025.zip (lido 2026-12-15): **WEG** (CD_CVM 005410, consolidado, R$ mil): lucro dos controladores 6.376.219 (3.11.01; 2024: 6.043 mi); PL consolidado 18.553 mi, não controladores 1.136 mi (2.03, 2.03.09); caixa 6.296 mi + aplicações 983 mi; empréstimos 3.549 mi + 1.042 mi; EBITDA 9,00 bi (aula 10.3) · **Itaú Unibanco** (CD_CVM 019348): lucro dos controladores 44.857 mi (2024: 41.085 mi); PL consolidado 215.076 mi, não controladores 10.575 mi (2024: 221.284 e 10.194); ações 5.617.743 mil ON + 5.409.126 mil PN (composição do capital) · **Brava Energia** (CD_CVM 025291): lucro 1.411 mi; PL 11.774 mi; EBIT 2.216 mi + depreciação e amortização 2.436 mi (EBITDA 4,65 bi, mesma conta da aula 10.8); dívida 1.040 + 15.408 mi; caixa 889 + aplicações 4.715 mi; 464.557.268 ações (14.166 em tesouraria) · **CVM Dados Abertos, ITR 2026** (itr_cia_aberta_2026.zip, lido 2026-12-15): WEG, lucro dos controladores 9M26 4.681 mi × 9M25 4.788 mi → 12 meses até set/2026 = 6,27 bi · **B3, COTAHIST** 2025 e 2026, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lido 2026-12-15): fechamentos de 14/12/2026 WEGE3 R$ 47,40, ITUB3 R$ 42,27, ITUB4 R$ 38,34, BRAV3 R$ 10,28; WEGE3 em 02/01/2025 R$ 52,72 · WEG, 4.197.317.998 ações (B3, aula 11.1) · todos os múltiplos, o P/VP justificado do Itaú (ROE 21,6%, r 15%, g 6%) e as leituras: **[análise]**, contas nossas · exemplos com empresas A–D: **[exemplo]** |
| Caso real | Três empresas, a mesma data (14/12/2026) e os números de 2025. A WEG: P/L ≈ 31 (31,7 com o lucro de 12 meses), P/VP ≈ 11,4, EV/EBITDA ≈ 21,9. O Itaú: P/L ≈ 9,9 e P/VP ≈ 2,2. A Brava Energia: P/L ≈ 3,4 e P/VP ≈ 0,41, mas um EV (R$ 15,6 bi) três vezes maior que o valor de mercado (R$ 4,8 bi), por causa da dívida: EV/EBITDA ≈ 3,4. Três setores, três negócios: nenhum múltiplo, sozinho, diz qual é "a barata". Casos de estudo, nunca recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (GRADE: `05` §3, `09` AF6). Não há seção do caderno destinada a esta aula. A origem do P/VP justificado e do P/L justificado (o modelo de Gordon) é da aula 12.5; o custo de capital é calculado na 12.6; aqui entram como premissa dada. Decisões aplicadas por recomendação (dono avalia): D2, D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** três cartões lado a lado, com a data 14/12/2026: "WEG · P/L 31", "Itaú · P/L 10", "Brava · P/L 3,4". Um balão: "qual é a mais barata?".

**NARRAÇÃO:**
Três ações. Uma custa trinta e um anos de lucro, outra dez, outra pouco mais de três. A resposta parece óbvia: a de três é a pechincha. Ao final desta aula, você vai saber por que essa conta, sozinha, não responde nada, e o que perguntar antes de comparar.

### 2. O conceito: preço dividido por um número da empresa (≈ 1 min 5 s)

**TELA:** uma régua horizontal com a palavra "múltiplo = preço ÷ um número da empresa". Três linhas aparecem: "P/L = valor de mercado ÷ lucro (ou preço ÷ lucro por ação)"; "P/VP = valor de mercado ÷ patrimônio líquido"; "EV/EBITDA = (valor de mercado + dívida − caixa) ÷ EBITDA". Embaixo: "abordagem relativa: comparar com pares e com a própria história (aula 12.1 A2)".

**NARRAÇÃO:**
Um **múltiplo** é o preço de uma empresa dividido por algum número dela. Diz quantas vezes aquele número o mercado está cobrando.
O mais famoso é o **P/L**, preço sobre lucro. Divida o valor de mercado pelo lucro do ano, ou, o que dá no mesmo, o preço da ação pelo lucro por ação. Um P/L de dez quer dizer: você paga dez reais por real de lucro anual. Você já fez essa conta na aula onze ponto um, sem o nome.
O segundo é o **P/VP**, preço sobre valor patrimonial. Divida o valor de mercado pelo patrimônio líquido do balanço. Você o conheceu nos fundos imobiliários; aqui, ele mede quantas vezes o patrimônio contábil o mercado paga.
O terceiro é o **EV/EBITDA**. O **EV**, sigla em inglês para valor da firma, é o preço da empresa inteira, com a dívida: valor de mercado, mais a dívida, menos o caixa. Ele é dividido pelo EBITDA, a geração operacional da aula dez ponto três.
Múltiplo é a **abordagem relativa** da aula doze ponto um: ele não calcula um valor próprio, compara. Contra quem? Contra empresas parecidas, os **pares**, e contra a própria empresa em outros anos.

### 3. Exemplo real: WEG, Itaú e Brava no mesmo dia (≈ 1 min 5 s)

**TELA:** uma tabela marcada "caso de estudo · preços de 14/12/2026 · números de 2025 (CVM)". Colunas: "valor de mercado · lucro · P/L · PL · P/VP · EV · EV/EBITDA". Linhas: "WEG: 198,9 · 6,38 · 31,2 · 17,42 · 11,4 · 197,4 · 21,9"; "Itaú: 444,8 · 44,86 · 9,9 · 204,5 · 2,2 · — (banco) · —"; "Brava: 4,8 · 1,41 · 3,4 · 11,77 · 0,41 · 15,6 · 3,4". Rodapé: "R$ bilhões; lucro e PL dos controladores; contas nossas".

**NARRAÇÃO:**
Três empresas, o mesmo dia: catorze de dezembro de dois mil e vinte e seis, com os números de dois mil e vinte e cinco tirados da CVM.
A WEG vale na bolsa cerca de cento e noventa e nove bilhões e lucrou seis vírgula quatro para os seus acionistas. P/L de trinta e um. O patrimônio dos acionistas é de dezessete vírgula quatro bilhões: P/VP de onze.
O Itaú vale quatrocentos e quarenta e cinco bilhões e lucrou quarenta e cinco. P/L de dez. P/VP de dois vírgula dois.
A Brava Energia, petroleira, vale menos de cinco bilhões e lucrou um vírgula quatro. P/L de três vírgula quatro. P/VP de zero vírgula quatro: a bolsa paga menos da metade do patrimônio contábil.
Agora olhe a coluna do EV. Na WEG, quase igual ao valor de mercado, porque ela tem mais caixa que dívida. Na Brava, quinze vírgula seis bilhões: mais de três vezes o valor das ações. Quem compra a Brava inteira leva junto uma dívida de quase onze bilhões.
São um fabricante de motores, um banco e uma petroleira endividada. Comparar o P/L dos três é comparar maçã, banco e barril.

### 4. O que você abre mão (≈ 20 s)

**TELA:** um espelho com a etiqueta "o múltiplo reflete o mercado". Dois cadeados: "não diz o valor, diz o preço relativo" · "se o setor todo estiver caro, o 'barato' do setor também está".

**NARRAÇÃO:**
O múltiplo é rápido e usa dados que qualquer um acha. O preço disso: ele não calcula valor nenhum. Ele diz se a empresa está mais cara ou mais barata que as outras. Se o setor inteiro estiver caro, a mais barata do setor continua cara. Para dizer quanto vale, você vai precisar do fluxo de caixa das próximas aulas.

### 5. Da prática (≈ 10 s)

**TELA:** um cartão "[análise]": "antes de concluir 'barato', explique a diferença".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quando um múltiplo parecer baixo, não conclua nada. Escreva primeiro por que ele é baixo. Se você não acha a explicação, ainda não entendeu a empresa.

### 6. Aprofundando (≈ 6 min 5 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · P/L: o preço certo sobre o lucro certo", "A2 · P/VP e o P/VP justificado dos bancos", "A3 · EV e EV/EBITDA", "A4 · pares e história, sem armadilha", "A5 · múltiplo é um DCF resumido".

**NARRAÇÃO:**
Até aqui, o básico: três múltiplos e uma comparação que não funciona. Agora, cinco partes: como fazer o P/L com os números certos, o P/VP e o caso dos bancos, o EV por dentro, como comparar sem cair em armadilha, e o que um múltiplo diz por baixo.

#### A1 — P/L: o preço certo sobre o lucro certo

**TELA:** três ajustes, um embaixo do outro, na WEG. "1 · lucro dos controladores, não o consolidado: 6,38, não 6,78 (aula 10.3)". "2 · mesma data: preço de dez/2026 ÷ lucro de 2025 mistura datas → 12 meses até set/2026 = 6,27 (aula 10.6 A5) → P/L 31,7". "3 · lucro recorrente: tire o que não se repete (aula 10.9 A2)". Ao lado, o inverso: "1 ÷ 31,7 = 3,2% ao ano de lucro sobre o preço × CDI 13,65%".

**NARRAÇÃO:**
O P/L tem três cuidados.
Primeiro, o lucro certo. A DRE consolidada mostra o lucro do grupo inteiro, mas uma parte é dos sócios minoritários das controladas. O que é do acionista da WEG é o lucro dos controladores: seis vírgula três oito bilhões, não seis vírgula sete oito.
Segundo, a mesma data. O preço é de dezembro de dois mil e vinte e seis; o lucro, de dois mil e vinte e cinco. O certo é usar os últimos doze meses, que você aprendeu a montar com os ITRs na aula dez ponto seis: seis vírgula dois sete bilhões até setembro. O P/L sobe de trinta e um vírgula dois para trinta e um vírgula sete, porque o lucro parou de crescer em dois mil e vinte e seis.
Terceiro, o lucro recorrente. Se houve venda de um imóvel ou um crédito tributário que não se repete, tire, como na aula dez ponto nove.
E um truque útil: inverta o P/L. Um dividido por trinta e um vírgula sete dá três vírgula dois por cento. É o lucro de um ano sobre o preço pago. O CDI paga treze vírgula seis cinco. Quem paga esse preço aposta que o lucro vai crescer muito. Guarde essa conta: ela volta no fim da aula.

#### A2 — P/VP, e o P/VP justificado dos bancos

**TELA:** a conta da WEG: "PL dos controladores = 18,55 − 1,14 = 17,42 → P/VP = 198,9 ÷ 17,42 = 11,4". Depois, o Itaú: "PL dos controladores = 215,08 − 10,58 = 204,50 → P/VP = 444,8 ÷ 204,5 = 2,18 · ROE médio 2025 = 44,86 ÷ 207,8 = 21,6%". Um quadro "[análise]": "P/VP justificado = (ROE − g) ÷ (r − g)" e a conta "(21,6% − 6%) ÷ (15% − 6%) = 1,73". Ao lado, o caminho inverso: "com P/VP 2,18 → r ≈ 6% + 15,6% ÷ 2,18 = 13,2%". Rodapé: "r = retorno exigido (aula 12.3 A1; calculado na 12.6) · g = crescimento perpétuo (premissas didáticas)".

**NARRAÇÃO:**
No P/VP, o mesmo cuidado: use o patrimônio dos controladores. Na WEG, dezessete vírgula quatro bilhões, e um P/VP de onze vírgula quatro.
Um P/VP de onze é absurdo? Não necessariamente. O patrimônio é o que os sócios colocaram e deixaram na empresa. Se esse dinheiro rende trinta e dois por cento ao ano, o ROE da aula dez ponto sete, faz sentido pagar várias vezes por ele.
Essa ideia tem uma conta, que vale sobretudo para bancos, onde o patrimônio é a matéria-prima do negócio. O **P/VP justificado** é o ROE menos o crescimento, dividido pelo retorno exigido menos o crescimento. A origem da fórmula é o modelo da próxima aula; aqui, use-a pronta.
No Itaú, o ROE médio de dois mil e vinte e cinco foi de vinte e um vírgula seis por cento. Com um retorno exigido de quinze por cento, a estimativa da aula doze ponto três, e um crescimento de seis, o P/VP justificado é um vírgula sete três. O mercado paga dois vírgula um oito.
Isso não diz que o banco está caro. Diz o que o preço embute: ou o ROE vai ser maior que vinte e um vírgula seis, ou o mercado exige só uns treze por cento, não quinze. Qual das duas você acredita? Essa é a pergunta da análise.
E nos fundos de papel, da aula sete ponto seis, a âncora era um, porque o patrimônio já é marcado a mercado. Numa empresa, o patrimônio é contábil, a custo, e o P/VP pode ficar longe de um por anos.

#### A3 — EV e EV/EBITDA

**TELA:** um prédio rotulado "a empresa inteira". Duas chaves para comprá-lo: "ações (valor de mercado)" e "dívida (assumida pelo comprador)"; uma gaveta "caixa (vem junto)". A fórmula: "EV = valor de mercado + dívida − caixa e aplicações + não controladores". WEG: "198,9 + 4,59 − 7,28 + 1,14 = 197,4 → ÷ EBITDA 9,00 = 21,9". Brava: "4,78 + 16,45 − 5,60 = 15,62 → ÷ EBITDA 4,65 = 3,4". Embaixo, dois alertas: "EBITDA ignora capex: WEG investiu 2,69 com depreciação de 1,00" · "arrendamentos: some à dívida ou tire do EBITDA, nunca só um lado (aula 10.8 A1)".

**NARRAÇÃO:**
Por que o EV existe? Imagine comprar a empresa inteira. Você paga as ações, mas assume a dívida, e leva o caixa que está na gaveta. O preço verdadeiro é o valor de mercado, mais a dívida, menos o caixa. Se a empresa tem sócios minoritários em controladas, soma-se a parte deles também, porque o EBITDA consolidado inclui o que é deles.
E por que dividir pelo EBITDA? Porque o EBITDA é a geração da operação antes dos juros: ele pertence a quem emprestou e a quem é sócio. O EV também. Numerador e denominador falam do mesmo dono. O P/L, ao contrário, usa o lucro depois dos juros, só do sócio.
Na WEG, o EV é cento e noventa e sete bilhões, e o EV/EBITDA, vinte e um vírgula nove. Na Brava, quinze vírgula seis bilhões sobre quatro vírgula seis cinco: três vírgula quatro.
Duas ressalvas. O EBITDA não desconta o investimento para manter a empresa. A WEG investiu dois vírgula sete bilhões em dois mil e vinte e cinco, quase três vezes a depreciação. Numa petroleira, a depreciação é o poço que se esgota: o EBITDA alto não fica todo no bolso. E os arrendamentos: se você soma o aluguel à dívida, o EBITDA tem de ser o que já exclui esse aluguel. Os dois lados combinados, como na aula dez ponto oito.

#### A4 — Pares e história, sem armadilha

**TELA:** uma lista de cinco armadilhas com um ✗ cada. "1 · pares não comparáveis: banco não tem EBITDA; WEG × Itaú × Brava". "2 · o setor inteiro caro". "3 · o ciclo: P/L baixo no pico do lucro (petróleo, minério, aço)". "4 · lucro não recorrente". "5 · datas e moedas misturadas". Ao lado, a WEG contra ela mesma: "02/01/2025: R$ 52,72 ÷ LPA 2024 R$ 1,44 = P/L 36,6 · 14/12/2026: R$ 47,40 ÷ LPA 12m R$ 1,49 = 31,7". Rodapé: "contas nossas, COTAHIST e CVM".

**NARRAÇÃO:**
Comparar é o coração dos múltiplos. Cinco armadilhas.
Uma: pares que não são pares. Banco não tem EBITDA, porque juro é a receita dele; compare banco com banco, por P/L e P/VP.
Duas: o setor inteiro caro. Ser o mais barato de um setor caro não é ser barato.
Três: o ciclo. Uma petroleira ou mineradora lucra muito quando o preço do produto está no alto. O lucro do ano incha e o P/L encolhe, bem no pior momento de comprar. Nesses setores, olhe o lucro de vários anos, não de um.
Quatro: o lucro que não se repete. Cinco: datas e moedas misturadas.
A outra comparação é com a própria história. No começo de dois mil e vinte e cinco, a WEG custava trinta e seis vezes o lucro do ano anterior. Hoje, trinta e um vírgula sete. Ficou mais barata? Em relação a ela mesma, sim. Mas o lucro também parou de crescer. Múltiplo menor com crescimento menor pode ser só o mercado ajustando a expectativa.

#### A5 — Múltiplo é um DCF resumido, e as crenças erradas

**TELA:** uma lupa sobre o "P/L 31,7" revela por dentro: "lucro de 3,2% ao ano sobre o preço · régua 13,65% · a diferença precisa vir do crescimento". Depois, três frases que ganham ✗. "P/L baixo é barato" → "Brava: dívida e ciclo (A3, A4)". "P/VP abaixo de 1 é barato" → "Brava 0,41: a bolsa duvida do patrimônio; aula 7.6". "O múltiplo médio do setor é o preço justo" → "é o preço do setor, não o valor (§4)".

**NARRAÇÃO:**
Todo múltiplo esconde uma conta de fluxo de caixa. Quando o mercado paga trinta e um vezes o lucro, recebe três vírgula dois por cento ao ano, enquanto a renda fixa paga treze. Só faz sentido se o lucro crescer muito, por muito tempo. As próximas aulas transformam essa frase em conta: o crescimento que o preço embute, na doze ponto cinco, e o fluxo de caixa descontado, na doze ponto sete.
Três crenças erradas.
"P/L baixo é barato." A Brava tem P/L de três: tem também uma dívida maior que o valor das ações e um lucro que depende do preço do petróleo.
"P/VP abaixo de um é barato." Às vezes é desconfiança: o mercado acha que o patrimônio do balanço não vale o que diz, como nos fundos com desconto da aula sete ponto seis.
"O múltiplo médio do setor é o preço justo." É o preço que o setor está cobrando. Valor é outra conta.

### 7. Com a IA (≈ 55 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA. Primeiro, as contas básicas dos múltiplos. Depois, o EV e a comparação, onde ela mais erra.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Uma empresa tem 500 milhões de ações a R$ 30,00, lucro dos controladores de R$ 1,2 bilhão e patrimônio dos controladores de R$ 6 bilhões. Calcule P/L e P/VP, mostrando as contas." Marcas: "valor de mercado R$ 15 bi ✓ · P/L 12,5 ✓ · P/VP 2,5 ✓". Lista "confira": "1 · multiplicou o preço pelas ações? ✓" · "2 · usou o lucro dos controladores? ✓" · "3 · disse 'está barata'? ✗ (sem pares, não dá para dizer)".

**NARRAÇÃO:**
Dê os números e peça as contas. Confira três coisas: ela multiplicou o preço pelo número de ações antes de dividir? Usou o lucro e o patrimônio dos controladores? E, se ela concluir "está barata" sem comparar com ninguém, corte: um múltiplo sozinho não diz isso.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · A empresa acima tem dívida de R$ 9 bi e caixa de R$ 1 bi; EBITDA de R$ 3 bi. Calcule o EV/EBITDA." Confira: "EV = 15 + 9 − 1 = 23 → 7,7 ✓; dividiu o valor de mercado (15) pelo EBITDA = 5,0 ✗". "2 · Compare com uma concorrente de EV/EBITDA 6 e diga qual escolher." Confira: "pediu datas, setor e ciclo? ✓ · recomendou comprar? ✗ (método, não recomendação)". Um rodapé: "erros típicos: lucro consolidado no lugar do dos controladores · preço de hoje sobre lucro de dois anos atrás · EV/EBITDA para banco".

**NARRAÇÃO:**
Dois pedidos.
O primeiro, o EV da parte A três. O erro típico da IA é dividir o valor de mercado pelo EBITDA, esquecendo a dívida. Aqui, daria cinco, quando o certo é sete vírgula sete.
O segundo, a comparação. Uma boa resposta pergunta o setor, as datas e o momento do ciclo antes de concluir. Uma resposta ruim manda comprar a de múltiplo menor. Outros erros comuns: usar o lucro consolidado, misturar o preço de hoje com o lucro de dois anos atrás, e calcular EV/EBITDA de banco.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: um múltiplo é o preço dividido por um número da empresa. P/L, P/VP e EV/EBITDA comparam, não avaliam; e só comparam bem com o lucro certo, na mesma data, contra pares de verdade e fora do pico do ciclo.
Na próxima aula, o primeiro modelo que calcula um valor: o de dividendos, de Gordon, e as regras de bolso de Bazin e de Graham.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A empresa A tem valor de mercado de R$ 12 bi, dívida de R$ 10 bi, caixa de R$ 2 bi e EBITDA de R$ 4 bi. A empresa B, do mesmo setor, tem valor de mercado de R$ 18 bi, sem dívida, caixa de R$ 2 bi e o mesmo EBITDA. Qual tem o menor EV/EBITDA? E o menor P/L, se as duas lucram R$ 1,5 bi? *(→ A3, A1)*
2. Uma mineradora tem P/L 4 num ano em que o minério bateu recorde. Um amigo diz que "está de graça". O que você pergunta antes? *(→ A4, A5)*
3. Um banco tem ROE de 18%, e você exige 14% com crescimento de 5%. Qual o P/VP justificado? Se o mercado paga 1,0, o que isso embute? *(→ A2)*

<details><summary>Respostas</summary>

1. EV de A = 12 + 10 − 2 = **20** → 20 ÷ 4 = **5,0**; EV de B = 18 − 2 = **16** → **4,0**. B tem o menor EV/EBITDA. Pelo P/L, A = 12 ÷ 1,5 = **8** e B = 18 ÷ 1,5 = **12**: A parece mais barata só porque a dívida não aparece no P/L. (A3, A1)
2. Se o lucro é de pico de ciclo: qual o lucro médio de vários anos? Qual o P/L com esse lucro? E a dívida (EV)? P/L baixo no pico é armadilha. (A4, A5)
3. (18% − 5%) ÷ (14% − 5%) = 13 ÷ 9 ≈ **1,44**. Pagando 1,0, o mercado embute ROE menor que 18% ou retorno exigido maior que 14% (ou ambos). (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha uma companhia aberta (como caso de estudo) e duas do mesmo setor. Ache o preço de fechamento de um dia e o número de ações (→ aula 11.1 A3) e monte o lucro dos controladores dos últimos 12 meses com a DFP e os ITRs (→ aula 10.6 A5).
2. Calcule P/L, P/VP (com o PL dos controladores) e EV/EBITDA das três (A1–A3). Para o EV, use a dívida e o caixa do último balanço (→ aula 10.8 A1).
3. Escreva duas linhas explicando a maior diferença entre elas, passando pela lista de armadilhas da parte A4. Não conclua "compre": descreva o que o preço embute (A5).

## Frase-resumo

> **Múltiplo compara, não avalia: P/L, P/VP e EV/EBITDA só dizem algo com o lucro e o patrimônio certos, na mesma data, contra pares de verdade e fora do pico do ciclo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Múltiplo | o preço da empresa dividido por um número dela (lucro, patrimônio, EBITDA) |
| P/L | valor de mercado ÷ lucro dos controladores (ou preço ÷ LPA): quantos reais se paga por real de lucro anual |
| Lucro sobre o preço (inverso do P/L) | 1 ÷ P/L: o lucro de um ano como porcentagem do preço |
| P/VP | valor de mercado ÷ patrimônio líquido dos controladores |
| P/VP justificado | (ROE − g) ÷ (r − g): o P/VP que um ROE, um crescimento e um retorno exigido sustentam; usado em bancos |
| EV (valor da firma) | valor de mercado + dívida − caixa e aplicações (+ não controladores): o preço da empresa inteira |
| EV/EBITDA | EV ÷ EBITDA: preço da empresa inteira por real de geração operacional |
| Pares | empresas do mesmo setor e modelo de negócio, usadas na comparação |
| Abordagem relativa | avaliar pelo preço de empresas parecidas, não por um valor próprio |
| Ciclo | sobe e desce do lucro de setores ligados a preços de produtos (petróleo, minério, aço) |
| Lucro de 12 meses | soma dos quatro trimestres mais recentes, montada com a DFP e os ITRs |
