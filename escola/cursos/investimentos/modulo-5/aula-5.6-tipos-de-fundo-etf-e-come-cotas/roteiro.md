# Aula 5.6 — Tipos de fundo, ETF e o come-cotas

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 5 · Fundos: a estrutura |
| Duração-alvo | ~9,7 min de narração (≈ 1.705 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno classifica um fundo financeiro pela classe da CVM (renda fixa, ações, cambial, multimercado), com a regra de cada uma (80% no fator de risco; 67% em ações; vários fatores), reconhece as outras categorias (FII, Fiagro, FIDC, FIP, fundo de índice); explica o que é um ETF (fundo de índice, aberto pela regra, negociado na bolsa, sem performance, sem alavancagem) e a diferença entre gestão passiva e ativa; explica o come-cotas (imposto retido no último dia útil de maio e de novembro, a 15% ou 20%, com o complemento no resgate pela tabela regressiva), calcula um come-cotas e diz quais fundos não têm (ações, FII, Fiagro, ETF de ações); sabe que o IOF dos primeiros 30 dias vale no resgate de fundos, menos nos de ações; e refuta "come-cotas é imposto a mais" e "fundo de ações é isento". |
| Pré-requisito | Aulas 5.4 (aberto × fechado, → aula 5.4 §2, A5) e 3.2 (tabela regressiva e IOF, → aula 3.2 §2, A1); usa a cota (→ aula 5.1 A2) e a ordem na bolsa (→ aula 4.4 §2) |
| Fontes (internas, não narradas) | GRADE: "a escrever" · **Res. CVM 175, texto consolidado**, https://conteudo.cvm.gov.br/cvm_institucional/export/sites/cvm/legislacao/resolucoes/anexos/100/resol175consolid.pdf (lido 2026-12-15): sumário (Anexos Normativos I FIF, II FIDC, III FII, IV FIP, V fundos de índice, VI Fiagro, XI previdenciários, entre outros); art. 3º, VIII (categoria: classificação pela política de investimentos, um Anexo por categoria); Anexo Normativo I, art. 49 (renda fixa: principal fator de risco "a variação de taxa de juros, índice de preços ou ambos"), art. 51 (renda fixa: "no mínimo, 80%" no fator de risco), arts. 52–54 (sufixos "Curto Prazo", "Referenciada", "Simples"), art. 56 (ações: principal fator de risco "a variação de preços de ações"; "67%, no mínimo" em ações, BDR-Ações, cotas de fundos de ações e ETFs de ações), art. 57 (cambial: moeda estrangeira ou cupom cambial; 80% no mínimo), art. 58 (multimercado: "vários fatores de risco, sem compromisso de concentração em nenhum fator em específico"); Anexo Normativo V, art. 2º (fundo de índice: carteira que "vise refletir as variações e rentabilidade de um índice de referência"; índice com metodologia pública e gratuita), art. 3º (vedadas classes alavancadas, inversas ou sintéticas), art. 5º (regime aberto; cotas negociadas no mercado secundário), art. 7º (vedada taxa de performance), art. 10 (valor patrimonial da cota), arts. 12–13 (integralização e resgate com carteira de ativos; lotes mínimo e máximo) · **CVM, Dados Abertos, cadastro de classes (Res. 175)**, https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip (arquivo de 15/12/2026, lido 2026-12-15): classes ativas: FIF 25.391 (multimercado 13.579; renda fixa 7.515; ações 4.101; FMP-FGTS 93; cambial 65; sem classificação 38); FIDC 4.436; FIP 2.155; FII 1.398; Fiagro 328; fundos de índice (FIIM) 254 · **Lei 14.754/2023**, https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2023/lei/l14754.htm (lido 2026-12-15): art. 17 (IRRF "no último dia útil dos meses de maio e novembro" ou na distribuição, amortização ou resgate, se antes; 15% na data periódica e o complemento até as alíquotas do art. 1º da Lei 11.033 no resgate; nos fundos do art. 6º da Lei 11.053, 20% e complemento; § 2º e § 5º, custo e base de cálculo: valor patrimonial da cota menos o custo de aquisição, acrescido do que já foi tributado; § 6º perdas compensáveis só com ganhos do mesmo fundo ou de outro do mesmo administrador, no mesmo regime; § 8º vale para fundos "constituídos sob a forma de condomínio aberto ou fechado"); art. 18 (FIP, ETF exceto renda fixa e FIDC que sejam entidades de investimento) e parágrafo único (FIA); art. 21 (FIA: no mínimo 67% em ações e ativos listados no artigo); art. 24 (esses fundos: 15% na distribuição, amortização ou resgate; § 1º "não ficarão sujeitos à tributação periódica"); art. 39, I e VII (preservadas as regras de FII e Fiagro, Lei 8.668/1993, e de ETF de renda fixa, Lei 13.043/2014); a página do Planalto marca ao lado desses artigos "Vide Medida Provisória nº 1.303, de 2025", com "Vigência encerrada" · **Lei 11.033/2004**, art. 1º, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11033.htm (lido 2026-12-15): 22,5% até 180 dias; 20% de 181 a 360; 17,5% de 361 a 720; 15% acima de 720 (§ 3º, que tratava dos fundos de ações, revogado pela Lei 14.754) · **Lei 11.053/2004**, art. 6º, https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/l11053.htm (lido 2026-12-15): fundos com "prazo médio igual ou inferior a 365" dias; 22,5% até 6 meses, 20% acima · **Decreto 6.306/2007**, art. 32, https://www.planalto.gov.br/ccivil_03/_ato2007-2010/2007/decreto/d6306.htm (lido 2026-12-15): IOF de "um por cento ao dia sobre o valor do resgate… limitado ao rendimento", pela tabela do Anexo; § 1º, II, aplica-se "ao resgate de cotas de fundos de investimento"; § 2º, IV, alíquota zero no resgate de cotas de fundos de ações · calendário: 31/05/2026 é domingo, então o último dia útil de maio de 2026 é sexta, 29/05; 30/11/2026 é segunda: conta nossa · "o come-cotas é cobrado cancelando cotas do cotista": **[não verificado: a lei fala em retenção na fonte; a forma (redução da quantidade de cotas) é a prática conhecida do mercado, sem texto oficial lido]** · exemplo de come-cotas com três datas: **[exemplo]**, contas nossas · "antes de 2024, muitos fundos fechados escapavam do come-cotas": **[análise]** a partir do § 8º do art. 17 da Lei 14.754, que passou a incluí-los (o texto anterior não foi relido) · "a regra passou a valer em 2024": Lei 14.754, art. 47, II ("a partir de 1º de janeiro de 2024, quanto aos demais dispositivos"), lido 2026-12-15 · art. 21, § 3º da Lei 14.754 (FIA que sai do mínimo de 67% passa à regra geral, salvo se não cair abaixo de 50%, regularizar em 30 dias e não repetir em 12 meses), lido 2026-12-15 · regra de tributação da venda de cota de ETF na bolsa: **[não verificado]**, não narrada (a venda de ETF de ações é ensinada nas aulas 11.7 e 11.8) |
| Caso real | O calendário do come-cotas em 2026, pela Lei 14.754: sexta-feira, 29 de maio (o último dia útil de maio, porque o dia 31 caiu num domingo), e segunda-feira, 30 de novembro. Desde 2024 a regra vale também para fundos fechados, salvo as exceções da lei. E o retrato dos tipos no cadastro da CVM em 15/12/2026: 13.579 classes multimercado, 7.515 de renda fixa, 4.101 de ações, 65 cambiais e 254 fundos de índice ativos. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão, escrita do zero (a GRADE marca "a escrever"). A tributação do FII não entra (é a 6.9); a venda de cota de ETF na bolsa e o ETF de renda fixa ficam só mencionados (venda de ETF de ações: aulas 11.7 e 11.8; ETF de renda fixa: [não verificado]). v1.1 (2026-12-15): a menção apontava para o módulo 13, que trata de câmbio e derivativos; corrigida para as aulas 11.7 e 11.8. Formato novo do roteiro (dono, 2026-12-15). Decisões aplicadas por recomendação (dono avalia): D6, D7. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um extrato de fundo com duas linhas destacadas: "29/05 · IR come-cotas · −71,43 cotas" e "30/11 · IR come-cotas · −67,69 cotas". Pergunta: "quem comeu as minhas cotas?".

**NARRAÇÃO:**
Você não resgatou nada, não vendeu nada, e duas vezes por ano o número de cotas do seu fundo diminui. Não é erro nem golpe. É o imposto que o mercado apelidou de come-cotas. Para entender quem paga e quem não paga, primeiro é preciso saber que tipo de fundo você tem.

### 2. O conceito: o tipo diz o que tem dentro, e o imposto segue o tipo (≈ 2 min)

**TELA:** quatro caixas de fundos financeiros: "Renda fixa · ≥ 80% em juros e índices de preços". "Ações · ≥ 67% em ações". "Cambial · ≥ 80% em moeda estrangeira". "Multimercado · vários fatores, sem compromisso". Ao lado, outras categorias: "imobiliário (FII) · agronegócio (Fiagro) · direitos creditórios (FIDC) · participações (FIP) · fundo de índice (ETF)". Embaixo, um calendário: "come-cotas: último dia útil de maio e de novembro · 15% (ou 20% nos de curto prazo)". Rodapé: "Res. CVM 175, Anexo I, arts. 49–58 · Lei 14.754/2023, art. 17".

**NARRAÇÃO:**
Os fundos que um banco oferece no dia a dia são, na regra da CVM, **fundos de investimento financeiro**, e cada um tem uma classe que diz o que tem dentro.
O de **renda fixa** tem pelo menos oitenta por cento em ativos que dependem de juros e inflação, como os títulos que você viu no módulo três. O de **ações**, pelo menos sessenta e sete por cento em ações. O **cambial**, pelo menos oitenta por cento ligado a moeda estrangeira, como o dólar. E o **multimercado** mistura vários riscos, sem obrigação de se concentrar em nenhum.
Fora dessa família há outras categorias, cada uma com regra própria: imobiliários, do agronegócio, de direitos creditórios, de participações em empresas, e os **fundos de índice**, os ETFs, que copiam um índice e são negociados na bolsa.
E o imposto segue o tipo. Na maioria dos fundos, não se espera o resgate para cobrar: duas vezes por ano, no último dia útil de maio e de novembro, o fundo retém imposto sobre o que a cota rendeu. Quinze por cento, ou vinte nos fundos de curto prazo. É o **come-cotas**. Quando você resgata, paga só a diferença até a tabela regressiva. E alguns fundos não têm come-cotas: os de ações, os imobiliários e os ETFs de ações.

### 3. Exemplo real: as datas de 2026 e o mapa dos tipos (≈ 1 min 20 s)

**TELA:** um calendário de 2026. Maio: o dia 31 é domingo, riscado; um círculo em "sexta, 29/05". Novembro: um círculo em "segunda, 30/11". Etiqueta: "Lei 14.754/2023: vale para fundos abertos e fechados, salvo exceções (desde 2024)". Depois, um gráfico de barras: "classes ativas no cadastro da CVM, 15/12/2026: multimercado 13.579 · renda fixa 7.515 · ações 4.101 · cambial 65 · fundos de índice 254 · FII 1.398". Rodapé: "Planalto, Lei 14.754/2023, art. 17 · CVM, Dados Abertos".

**NARRAÇÃO:**
Em 2026, as datas do come-cotas foram duas. Maio terminou num domingo, então o último dia útil foi sexta-feira, vinte e nove. Em novembro, segunda-feira, trinta. Nesses dois dias, quem tinha fundo de renda fixa ou multimercado viu a quantidade de cotas diminuir.
A lei que fixa essas datas é de dezembro de 2023 e passou a valer em 2024. Ela trouxe uma mudança grande: antes, muitos fundos fechados escapavam do come-cotas; agora, a regra vale para abertos e fechados, com as exceções que a própria lei lista.
E o cadastro da CVM mostra como os tipos se distribuem hoje: mais de treze mil classes multimercado, sete mil e quinhentas de renda fixa, quatro mil de ações, só sessenta e cinco cambiais, e duzentos e cinquenta e quatro fundos de índice.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Fundo: diversificação, gestão, praticidade". "Mas: come-cotas antecipa o imposto, e a cota cancelada para de render". Ao lado: "título direto (CDB, Tesouro): imposto só no resgate ou no cupom (aula 3.2)".

**NARRAÇÃO:**
O come-cotas não aumenta a alíquota, mas antecipa o pagamento. E a parte que vai para o imposto mais cedo deixa de render para você até o resgate. Comparado com um título comprado direto, que só paga imposto no resgate ou nos cupons, o fundo sujeito a come-cotas tem esse custo a mais, pequeno ano a ano, crescente com o tempo.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "compare fundo e título direto pelo líquido: depois de taxa e do come-cotas".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quando comparar um fundo de renda fixa com um título comprado direto, compare o rendimento líquido, depois da taxa do fundo e do efeito do come-cotas. É ali que muita diferença aparece.

### 6. Aprofundando (≈ 6 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as classes por dentro", "A2 · o ETF: o fundo que copia um índice", "A3 · o come-cotas, passo a passo", "A4 · quem não tem come-cotas, e o IOF", "A5 · classificar um fundo, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: quatro classes de fundo financeiro, outras categorias, e o come-cotas em maio e novembro. Agora, cinco partes: as classes por dentro, o ETF, a conta do come-cotas, quem não tem come-cotas e o IOF, e como classificar um fundo, com as crenças erradas.

#### A1 — As classes por dentro

**TELA:** quatro cartões. "Renda fixa: principal risco = juros e/ou índice de preços · ≥ 80% no fator · sufixos: 'Curto Prazo' (títulos de até 375 dias, prazo médio < 60 dias), 'Referenciada' (≥ 95% acompanhando um índice, como o DI), 'Simples' (≥ 95% em títulos públicos ou de baixo risco) · performance, em regra, proibida ao público em geral". "Ações: principal risco = preço de ações · ≥ 67% em ações, BDR-Ações, cotas de fundos de ações, ETFs de ações". "Cambial: ≥ 80% em moeda estrangeira ou cupom cambial". "Multimercado: vários fatores; pode ter ações, juros, câmbio, derivativos". Rodapé: "Anexo I, arts. 49–58".

**NARRAÇÃO:**
Cada classe tem uma regra mínima, e o nome do fundo tem de bater com ela.
O de **renda fixa** tem como principal risco os juros, a inflação ou os dois, com pelo menos oitenta por cento nisso. Ele pode ganhar sobrenomes. "Curto prazo", quando só tem títulos de prazo curtíssimo. "Referenciado", quando quase tudo acompanha um índice, como o DI. "Simples", quando quase tudo está em títulos públicos ou de baixo risco. E, como você viu na aula das taxas, o renda fixa vendido ao público em geral, em regra, não cobra performance.
O de **ações** tem pelo menos sessenta e sete por cento em ações e ativos parecidos, como cotas de outros fundos de ações e ETFs de ações.
O **cambial**, pelo menos oitenta por cento ligado a moeda estrangeira.
E o **multimercado** pode combinar tudo, juros, ações, câmbio, derivativos. É o mais flexível, e por isso o regulamento dele precisa ser lido com mais cuidado: o nome diz pouco sobre o risco.

#### A2 — O ETF: o fundo que copia um índice

**TELA:** um índice, "Ibovespa", com a sua lista de ações e pesos. Ao lado, um fundo com a mesma lista: "ETF = fundo de índice". Regras: "carteira que busca refletir o índice · índice com metodologia pública · proibido: alavancado, inverso, sintético · sem taxa de performance · classe aberta, mas você compra e vende na bolsa · emissão e resgate direto: só em lotes, com a cesta de ativos". Duas setas: "gestão passiva: copiar o índice" × "gestão ativa: tentar bater o índice". Uma etiqueta: "a venda de cota de ETF na bolsa tem regra de imposto própria (aulas 11.7 e 11.8)".

**NARRAÇÃO:**
O **ETF**, ou fundo de índice, é um fundo que tenta copiar um índice de mercado, como o Ibovespa. Ele compra as mesmas ações, nos mesmos pesos. Isso se chama **gestão passiva**: o gestor não escolhe, ele replica. O contrário é a **gestão ativa**, em que o gestor escolhe ativos tentando bater o índice, e cobra por isso.
A regra da CVM é rígida com o ETF. O índice precisa ter a metodologia pública. O fundo não pode ser alavancado, nem inverso, nem copiar o índice com derivativos. E não pode cobrar taxa de performance.
Uma curiosidade da aula passada: pela regra, o ETF é um fundo **aberto**. Mas você não aplica nem resgata no fundo. Você compra e vende a cota na bolsa, como uma ação, com a ordem que aprendeu no módulo quatro. A criação e o resgate de cotas no próprio fundo existem, mas só em lotes grandes, entregando ou recebendo a cesta de ativos do índice.
A tributação da venda de cota de ETF na bolsa tem regra própria, que o módulo de investir fora volta a tratar.

#### A3 — O come-cotas, passo a passo

**TELA:** uma linha do tempo com números, marcada "[exemplo]". "02/01/2026: aplica R$ 10.000 · cota R$ 1,000 → 10.000 cotas". "29/05: cota R$ 1,050 → rendimento R$ 500 → IR 15% = R$ 75 → 75 ÷ 1,05 = 71,43 cotas canceladas → ficam 9.928,57". "30/11: cota R$ 1,100 → rendimento desde maio: 0,05 × 9.928,57 = R$ 496,43 → IR 15% = R$ 74,46 → 67,69 cotas canceladas → ficam 9.860,88". "15/02/2027 (409 dias → alíquota 17,5%): resgate, cota R$ 1,120 → bruto R$ 11.044,18". "IR no resgate: 17,5% × R$ 197,22 (rendimento desde novembro) = R$ 34,51 + complemento de 2,5 pontos sobre o que já pagou 15% (R$ 996,43) = R$ 24,91". "Líquido: R$ 10.984,76 · imposto total: R$ 208,88". Comparação: "sem come-cotas, o mesmo fundo: 17,5% × R$ 1.200 = R$ 210 → líquido R$ 10.990". Nota: "o come-cotas não muda a alíquota; antecipa. A diferença (≈ R$ 5) é o rendimento que as cotas canceladas deixaram de dar".

**NARRAÇÃO:**
Agora a conta, num fundo de renda fixa de longo prazo inventado.
Você aplica dez mil reais em janeiro, com a cota a um real: dez mil cotas. No fim de maio, a cota está em um e cinco centavos. Você ganhou quinhentos reais. O fundo retém quinze por cento: setenta e cinco reais. Para pagar, cancela cotas suas: setenta e cinco dividido por um e cinco, setenta e uma cotas e pouco. Por isso o apelido: o imposto come cotas.
No fim de novembro, a cota está em um e dez. Desde maio, você ganhou cinco centavos por cota, quatrocentos e noventa e seis reais. Mais quinze por cento, mais cotas canceladas.
Em fevereiro de 2027, quatrocentos e nove dias depois da aplicação, você resgata, com a cota a um e doze. Pela tabela regressiva, o prazo cai na faixa de dezessete e meio por cento. O fundo cobra dezessete e meio sobre o que rendeu desde novembro, e mais a **diferença** sobre o que já tinha sido taxado a quinze: dois e meio pontos.
No fim, você pagou duzentos e oito reais de imposto, e recebeu dez mil novecentos e oitenta e quatro. Se não houvesse come-cotas, pagaria duzentos e dez, sobre um ganho de mil e duzentos, e receberia dez mil novecentos e noventa. A alíquota foi a mesma. A diferença, uns cinco reais, é o que as cotas canceladas deixaram de render.
Duas regras finas. Nos fundos de **curto prazo**, de carteira com prazo médio de até um ano, o come-cotas é de vinte por cento, e a tabela no resgate tem só duas faixas: vinte e dois e meio e vinte. E, se o fundo der prejuízo num resgate, a perda só pode ser compensada com ganhos do mesmo fundo, ou de outro fundo do mesmo administrador, no mesmo regime de imposto.

#### A4 — Quem não tem come-cotas, e o IOF

**TELA:** uma tabela. "Com come-cotas (maio e novembro): renda fixa, multimercado, cambial, abertos ou fechados". "Sem come-cotas: fundo de ações (≥ 67% em ações): 15% só no resgate (Lei 14.754, arts. 18 e 24) · FII e Fiagro: regras próprias (art. 39; aula 6.9) · ETF de ações: sem tributação periódica (art. 24) · ETF de renda fixa: lei própria (Lei 13.043)". Embaixo: "IOF: resgate em até 30 dias → tabela regressiva sobre o rendimento (aula 3.2) · fundos de ações: alíquota zero (Decreto 6.306, art. 32)".

**NARRAÇÃO:**
Quem escapa do come-cotas?
O **fundo de ações**, desde que mantenha os sessenta e sete por cento em ações: paga quinze por cento sobre o ganho, só no resgate, sem tabela regressiva e sem come-cotas. Mas não é isento. Se a carteira sair do mínimo, ele cai na regra geral.
Os **fundos imobiliários** e os do agronegócio têm regras próprias, que a lei preserva. As do fundo imobiliário têm aula própria no módulo seis.
Os **ETFs de ações** também não têm tributação periódica. E os ETFs de renda fixa seguem uma lei à parte.
E o **IOF**? A mesma tabela dos primeiros trinta dias que você viu no módulo três vale para o resgate de cotas de fundos: quem resgata cedo perde parte do rendimento. A exceção são os fundos de ações, com alíquota zero.

#### A5 — Classificar um fundo, e as crenças erradas

**TELA:** o passo a passo: "1 · o nome traz a classe ('Renda Fixa', 'Ações', 'Multimercado', 'Cambial', 'Fundo de Índice')"; "2 · confira na lâmina ou no regulamento: categoria e política (aula 5.5)"; "3 · confira a composição da carteira do mês: o mínimo da classe está lá?"; "4 · o regulamento diz se busca o tratamento de longo prazo (imposto)". Depois, quatro frases que ganham ✗: "come-cotas é imposto a mais", "fundo de ações é isento", "todo fundo tem come-cotas", "ETF é um fundo de ações qualquer".

**NARRAÇÃO:**
Como classificar um fundo? O nome tem de trazer a classe. Confirme no regulamento ou na lâmina, na categoria e na política. Depois, olhe a composição da carteira do mês: o mínimo da classe está lá? E veja se o regulamento busca o tratamento de longo prazo, que define a alíquota do come-cotas.
Agora, as crenças erradas.
"Come-cotas é um imposto a mais." Não: é antecipação do mesmo imposto. O custo é o rendimento perdido das cotas canceladas.
"Fundo de ações é isento." Paga quinze por cento no resgate. Só não tem come-cotas.
"Todo fundo tem come-cotas." Ações, imobiliários e ETFs de ações, não.
"ETF é um fundo de ações qualquer." É um fundo que copia um índice, sem gestor escolhendo ações e sem performance, negociado na bolsa.

### 7. Com a IA (≈ 1 min 35 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: classificar fundos e dizer quem tem come-cotas. Depois, o aprofundamento: a conta do come-cotas e as exceções.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Classifique estes fundos pela regra da CVM e diga quais têm come-cotas: [lista de nomes de exemplo: 'XYZ Renda Fixa Referenciado DI', 'ABC Ações', 'Fundo de Índice Ibovespa', 'QWE Multimercado', 'FII Galpões']." A resposta aparece. Marcas: "renda fixa, ações, ETF, multimercado, FII ✓"; "come-cotas: renda fixa e multimercado ✓"; "'fundo de ações tem come-cotas' ✗"; "'FII é isento de tudo' ✗". Lista "confira": "1 · a classe bate com o nome?"; "2 · as exceções do come-cotas"; "3 · pediu a lei (Lei 14.754/2023)?".

**NARRAÇÃO:**
Dê à IA uma lista de nomes de exemplo e peça a classe e quem tem come-cotas.
Confira três pontos. A classe bate com o nome? As exceções estão certas: ações, imobiliários e ETFs de ações sem come-cotas? E peça a lei. Assistentes de IA às vezes descrevem regras antigas, de antes de 2024, quando fundos fechados escapavam do come-cotas.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Fundo de renda fixa de longo prazo: aplico R$ 8.000 com cota R$ 2,00; no come-cotas de maio a cota está em R$ 2,08. Quanto de imposto e quantas cotas saem?" Confira: "rendimento R$ 320; IR R$ 48; 48 ÷ 2,08 = 23,08 cotas ✓; 'IR de 22,5%' ✗ (come-cotas é 15% no longo prazo)". "2 · Esse mesmo fundo, resgatado com 200 dias: quanto mais de imposto sobre o que já pagou 15%?" Confira: "faixa 20% → complemento de 5 pontos ✓; 'nada, já pagou' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento, com números novos.
Primeiro, um come-cotas de maio. Confira a alíquota: no longo prazo, quinze por cento na data periódica, não a da tabela; e confira a conversão do imposto em cotas, dividindo pelo valor da cota do dia.
Segundo, o resgate antes de completar um ano. Se a IA disser que não há mais nada a pagar, porque o come-cotas já pagou, está errada: no resgate, o fundo cobra o complemento até a faixa da tabela regressiva.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: o tipo do fundo diz o que tem dentro, renda fixa, ações, cambial ou multimercado, e o ETF copia um índice na bolsa. Na maioria dos fundos, o imposto é antecipado em maio e novembro pelo come-cotas, a quinze ou vinte por cento, e completado no resgate; ações, imobiliários e ETFs de ações não têm come-cotas.
Na próxima aula, a última do módulo: onde achar qualquer fundo e baixar os documentos, na CVM e no Fundos.NET.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. No come-cotas de novembro, a cota do seu fundo de renda fixa (longo prazo) passou de R$ 3,40 (último come-cotas) para R$ 3,57, e você tem 5.000 cotas. Quanto de imposto e quantas cotas são canceladas? *(→ A3)*
2. Um fundo de ações ficou com só 55% da carteira em ações durante três meses. O que muda no imposto de quem tem cotas dele? Onde você conferiria isso? *(→ A1, A4, A5)*
3. Você vai precisar do dinheiro em 20 dias. Por que resgatar um fundo de renda fixa agora pode render quase nada? *(→ A4)*

<details><summary>Respostas</summary>

1. Rendimento: 0,17 × 5.000 = R$ 850; IR 15% = **R$ 127,50**; 127,50 ÷ 3,57 ≈ **35,71 cotas**. (A3)
2. Ele saiu do mínimo de 67% em ações: os cotistas deixam o regime de fundo de ações (15% só no resgate) e caem na regra geral, com come-cotas. Confira a composição da carteira de cada mês. (A1, A4, A5)
3. No resgate em até 30 dias, há IOF sobre o rendimento, pela tabela regressiva (aula 3.2), além do imposto de renda da primeira faixa. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Refaça numa planilha o exemplo da parte A3, mudando a cota de 30/11 para R$ 1,090 e a do resgate para R$ 1,115. Quanto imposto no total, e quanto líquido? (A3)
2. Para os cinco nomes de exemplo do IA1, escreva a classe e se tem come-cotas, sem ajuda (A1, A2, A4).
3. Escreva em duas linhas por que o come-cotas não aumenta a alíquota, mas tem um custo (§4, A3).

## Frase-resumo

> **O tipo do fundo diz o que tem dentro, e o ETF copia um índice na bolsa; na maioria dos fundos, o imposto é antecipado em maio e novembro pelo come-cotas, a 15% ou 20%, e completado no resgate; ações, imobiliários e ETFs de ações não têm come-cotas.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Fundo de investimento financeiro (FIF) | a categoria dos fundos de renda fixa, ações, cambial e multimercado |
| Classe renda fixa | ≥ 80% em ativos ligados a juros e índices de preços |
| Classe ações | ≥ 67% em ações e ativos parecidos |
| Classe cambial | ≥ 80% ligado a moeda estrangeira |
| Classe multimercado | vários fatores de risco, sem concentração obrigatória |
| ETF (fundo de índice) | fundo que busca refletir um índice, negociado na bolsa, sem performance |
| Gestão passiva / ativa | copiar um índice / escolher ativos tentando batê-lo |
| Come-cotas | IR retido no último dia útil de maio e novembro sobre o rendimento da cota |
| Fundo de longo / curto prazo (imposto) | come-cotas de 15% e tabela de 4 faixas / 20% e tabela de 2 faixas |
| Complemento no resgate | a diferença entre o que o come-cotas pagou e a alíquota da tabela no prazo |
| IOF regressivo | imposto sobre o rendimento no resgate em até 30 dias (zero em fundos de ações) |
| Compensação de perdas | prejuízo de um fundo só abate ganhos do mesmo fundo ou do mesmo administrador, no mesmo regime |
