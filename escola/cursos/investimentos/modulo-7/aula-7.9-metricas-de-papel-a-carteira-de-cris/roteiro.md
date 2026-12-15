# Aula 7.9 — Métricas de papel: a carteira de CRIs

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~11,1 min de narração (≈ 1.934 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno lê a carteira de CRIs de um fundo de papel no relatório gerencial: explica o indexador (CDI+, IPCA+) e por que, no IPCA+, parte do provento só repõe a inflação; converte pontos-base em pontos percentuais e lê um spread; calcula o LTV e a folga da garantia; acha o maior devedor em % do patrimônio; diferencia high grade de high yield; explica taxa de aquisição × taxa de marcação e duration, e por que o VP cai quando a marcação sobe enquanto o provento não muda; lê a tabela de sensibilidade (a taxa implícita para quem compra a cota) e estima um P/VP justo com duration; e refuta "P/VP 0,70 é barato". |
| Pré-requisito | Aulas 7.6 (P/VP e de onde vem o VP, → aula 7.6 A1, A2, A4), 3.7 (duration, → aula 3.7 A1) e 6.3 (o que é um fundo de papel e o CRI, → aula 6.3 A1); usa taxa real (→ aula 1.4 A1), pontos-base (→ aula 1.2 A4), juros sobem, preço cai (→ aula 2.4 A1, A2), marcação a mercado (→ aula 3.6 A1), risco de crédito (→ aula 2.6 A2), o relatório gerencial seção por seção (→ aula 7.1 A1) e o prêmio (→ aula 7.7 A3) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §6 (indexador; IPCA+: parte do provento só repõe a perda de poder de compra, ex. IPCA + 7% com inflação de 5% rende ~12%, só ~7% de ganho real; spread, CRI HBR ComVem II comprado em out/2026 a CDI + 2,75%; LTV; maior devedor em % do PL, 4,86%; high grade × high yield), §6.1 (tabela do MXRF11 de out/2026: composição CRI 73,5% · FIIs 13,3% · permutas 5,8% · caixa 7,3%; indexador IPCA+/INCC+ 72,75% · CDI+ 12,88% · FIIs 14,37%; taxa média IPCA+/INCC+ aquisição 8,53% · marcação 9,60%; CDI+ 2,49% · 2,56%; spread de crédito 213 bps (CRIs + permutas, pela marcação; "*Considerando o MtM dos CRIs"; referência não informada [não verificado]); LTV médio 60%; maior CRI Uberlândia Refrescos 4,86% do PL, IPCA + 7,75%, duration 3,8 anos; permutas INCC+/IPCA+ 13,81%, duration 3,14 anos; VP/cota R$ 9,16, média 12m R$ 9,35), §6.2 (aquisição × marcação; "provento é caixa, VP é marcação"; duration; tabela de sensibilidade R$ 9,05/8,90/8,80 → −1,2%/−2,9%/−4,0% → IPCA+ 9,92/10,33/10,61% · CDI+ 2,93/3,42/3,74%; aviso do relatório "não devendo de forma alguma" ser promessa; P/VP justo ≈ 1 + (spread − spread exigido) × duration, 0,98) (GRADE: "§6 Métricas de papel · §6.1 · §6.2 → 7.9"); O10; banco B2 (P2), B3 (P8), B10 (P5), B16 (P10), B21 (P14), B25 (P12); Checagem 7 (P1) · `02-metodo-de-analise-fii.md` §5 (tabela de métricas de papel: indexador, spread, LTV, garantias, concentração, high grade × high yield, rating, marcação × aquisição, duration; Bora Investir "fiis-de-papel-x-tijolo…" citado lá) e §6 ([análise] ~4,8 dos ~13,6 pontos do MXRF11 são inflação repassada; renda real ≈ 8–9%) · `05-valuation-e-preco-justo.md` §4b (P/VP justo com prazo; armadilha: DY nominal × NTN-B real) · relatório gerencial MXRF11 out/2026, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15 pelo caderno, com o PDF relido para a nota do spread; nova tentativa de abertura nesta aula, 2026-12-15, sem resposta do servidor) · IPCA 12 meses 4,82% (BCB SGS 13522, `02` §0) · contas novas com IPCA de 4,82%: **[análise]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O MXRF11 em números, pelo relatório gerencial de outubro de 2026: 72,75% em CRIs IPCA+/INCC+, comprados a 8,53% e marcados a 9,60%; spread de crédito de 213 pontos-base; LTV médio de 60%; maior devedor com 4,86% do patrimônio e duration de 3,8 anos; VP por cota de R$ 9,16 contra R$ 9,35 na média de 12 meses; e a tabela de sensibilidade: comprando a cota a R$ 8,80, a carteira IPCA+ rende ~10,61% para quem compra. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §6, §6.1 e §6.2 no formato módulo → aulas, sem perder número; traz o P/VP justo com duration (`05` §4b) para o Aprofundando; banco B2, B3, B10, B16, B21, B25 e Checagem 7. A B21 (refutar "P/VP 0,70 é barato") veio para cá porque usa P/VP (7.6), o caso de calote (7.7) e a sensibilidade (esta aula). Garantias em detalhe, subordinação e permutas ficam para o módulo 8 (menção). Decisões aplicadas por recomendação (dono avalia): D2 (aula AF7 dentro do módulo); D6 ("Com a IA"); D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma página do relatório gerencial de um fundo de papel, cheia de siglas: "IPCA+ 72,75%", "MtM 9,60%", "213 bps", "LTV 60%", "duration 3,8". Um aluno coça a cabeça. Um balão: "o que isso diz sobre a minha renda?".

**NARRAÇÃO:**
Um fundo de papel não tem prédio para você visitar. Tem uma lista de dívidas, e uma página cheia de siglas: IPCA mais, marcação, pontos-base, LTV, duration. Esta aula ensina a ler essa página. Cada sigla responde a uma pergunta simples sobre o seu dinheiro.

### 2. O conceito: o que há dentro de um fundo de papel (≈ 2 min)

**TELA:** um fundo como uma caixa cheia de CRIs. Cada CRI vira uma ficha com cinco campos, cada um com a sua pergunta: "indexador → a renda acompanha o quê?", "spread → quanto paga a mais pelo risco?", "LTV → quanta garantia sobra se o devedor não pagar?", "% do patrimônio → quanto perco se esse devedor quebrar?", "taxa de marcação e duration → quanto o preço balança quando os juros mudam?".

**NARRAÇÃO:**
Você viu no módulo seis que o fundo de papel vive de juros: ele empresta dinheiro comprando CRIs, títulos de dívida imobiliária, e repassa os juros aos cotistas. Para julgar o fundo, você olha a carteira desses títulos com cinco perguntas.
O **indexador**: a renda acompanha o quê? Um CRI CDI mais paga o CDI mais uma taxa, e acompanha os juros do Banco Central. Um CRI IPCA mais paga a inflação mais uma taxa, e acompanha a inflação.
O **spread**: quanto o título paga acima do indexador. É o pagamento pelo risco de crédito, como você viu na aula de riscos.
O **LTV**: a dívida dividida pelo valor da garantia. Quanto menor, mais folga se o devedor não pagar.
O **peso de cada devedor** no patrimônio: quanto o fundo perde se um único devedor quebrar.
E a **taxa de marcação** e a **duration**: quanto o valor da carteira balança quando os juros mudam.
O relatório gerencial traz tudo isso na composição do portfólio e na tabela de CRIs, como a aula sobre os documentos mostrou.

### 3. Exemplo real: o fundo do curso em números (≈ 1 min 45 s)

**TELA:** a tabela do MXRF11, outubro de 2026. "Composição: CRI 73,5% · cotas de FIIs 13,3% · permutas 5,8% · caixa 7,3%". "Por indexador: IPCA+/INCC+ 72,75% · CDI+ 12,88% · FIIs 14,37%". "Taxa média IPCA+: aquisição 8,53% · marcação 9,60%". "Taxa média CDI+: aquisição 2,49% · marcação 2,56%". "Spread de crédito: 213 bps". "LTV médio: 60%". "Maior CRI: 4,86% do patrimônio, IPCA + 7,75%, duration 3,8 anos". "Permutas: INCC+/IPCA+ 13,81%, duration 3,14 anos". "VP/cota: R$ 9,16 (média de 12 meses: R$ 9,35)". Rodapé: "relatório gerencial out/2026, Fundos.NET id 1399950 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo que acompanha o curso, em outubro de 2026.
Setenta e três e meio por cento em CRIs, o resto em cotas de outros fundos, um pedaço em permutas e caixa. Pela composição, é um fundo de papel com um pedaço híbrido.
Por indexador, setenta e dois por cento acompanham a inflação, e só treze por cento, o CDI. A renda deste fundo segue mais a inflação que os juros do Banco Central.
A carteira de IPCA mais foi comprada, em média, a IPCA mais oito vírgula cinquenta e três, e o mercado hoje pede nove vírgula sessenta pelos mesmos títulos. Os juros subiram depois da compra.
O spread de crédito da carteira é de duzentos e treze pontos-base. O LTV médio é de sessenta por cento. O maior devedor pesa quatro vírgula oitenta e seis por cento do patrimônio.
E o valor patrimonial da cota caiu: nove reais e dezesseis, contra uma média de nove e trinta e cinco em doze meses. Nas próximas partes, você vai ver que cada um desses números conversa com o outro.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "carteira IPCA+ longa", "renda que acompanha a inflação", "VP balança muito com os juros". Do outro: "carteira CDI+ curta", "renda que acompanha os juros", "VP quase parado, renda cai quando a Selic cai". Etiqueta: "toda carteira escolhe que risco correr".

**NARRAÇÃO:**
Não existe carteira sem troca. Uma carteira de IPCA mais com prazo longo protege a renda da inflação, mas o valor dela balança muito quando os juros mudam. Uma carteira de CDI mais curta quase não balança, mas a renda cai junto quando a Selic cair. Ler a carteira é descobrir qual risco o fundo escolheu correr por você.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "anote todo mês: % IPCA+ × CDI+, taxa de marcação, LTV médio, maior devedor; a mudança conta mais que o número".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: copie todo mês quatro números do relatório. O peso de cada indexador, a taxa de marcação, o LTV médio e o maior devedor. Um número sozinho diz pouco; um LTV subindo ou um devedor crescendo de peso dizem muito.

### 6. Aprofundando (≈ 5 min 50 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · indexador: o que é renda de verdade no IPCA+", "A2 · spread e pontos-base", "A3 · LTV, maior devedor e high grade × high yield", "A4 · taxa de aquisição × marcação e duration", "A5 · a tabela de sensibilidade, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: as cinco perguntas e o fundo do curso em números. Agora, cinco partes: quanto da renda de um fundo de inflação é renda de verdade, como ler pontos-base, como medir a garantia e o tamanho de cada devedor, por que o patrimônio cai quando os juros sobem, e o que tudo isso diz para quem compra a cota hoje.

#### A1 — Indexador: o que é renda de verdade no IPCA+

**TELA:** um CRI "[exemplo]": "IPCA + 7% ao ano, inflação de 5% no ano". A conta: "1,07 × 1,05 − 1 = 12,35% de rendimento nominal". A barra de 12,35% se divide: "5 pontos: só repõem a inflação · ~7 pontos: ganho real". Depois, o fundo do curso "[análise]": "de ~13,6% ao ano, ~4,8 pontos são inflação repassada (IPCA 12m 4,82%) → renda real ~8–9%". Etiqueta: "gastar a parte da inflação é comer o capital aos poucos (aula 1.4)". Embaixo, um cartão: "CDI+: a renda segue a Selic; quando a Selic cair, a renda cai junto".

**NARRAÇÃO:**
Um CRI que paga IPCA mais sete por cento, num ano de cinco por cento de inflação, rende perto de doze vírgula três por cento. Mas cinco desses pontos não são ganho: o dinheiro que você investiu perdeu cinco por cento de poder de compra no ano, e essa parte do provento só repõe a perda. O ganho de verdade é o que sobra acima da inflação, perto de sete por cento. É a taxa real da aula um ponto quatro.
Por isso, num fundo de IPCA mais, parte do provento não é renda que você possa gastar sem empobrecer. Se você gasta tudo, vai comendo o próprio capital aos poucos.
No fundo do curso, numa conta nossa, de uns treze e meio por cento ao ano, perto de quatro vírgula oito pontos são inflação repassada. A renda real fica em torno de oito a nove.
No CRI de CDI mais, a lógica é outra: a renda acompanha a Selic. Juros altos, renda alta; quando a Selic cair, a renda cai junto.

#### A2 — Spread e pontos-base

**TELA:** a conversão: "1 ponto-base (bp) = 0,01 ponto percentual · 100 bps = 1 ponto · 213 bps = 2,13 pontos" (aula 1.2 A4). Um CRI real: "HBR ComVem II, comprado pelo MXRF11 em out/2026: CDI + 2,75% ao ano → spread de 2,75 pontos = 275 bps". Depois, o número da carteira: "spread de crédito (CRIs + permutas): 213 bps · '*Considerando o MtM dos CRIs'". Um cartão amarelo: "sobre qual referência? o relatório não diz. Não é sobre o IPCA puro (a taxa IPCA+ é 8,53%). Provável: sobre título público de prazo parecido [não verificado]".

**NARRAÇÃO:**
O spread é quanto o título paga acima do indexador. Um CRI que o fundo do curso comprou em outubro de 2026 paga CDI mais dois vírgula setenta e cinco por cento ao ano: um spread de dois vírgula setenta e cinco pontos.
Os relatórios costumam escrever o spread em **pontos-base**, a unidade da aula um ponto dois: cem pontos-base são um ponto percentual. Duzentos e treze pontos-base são dois vírgula treze pontos.
E aqui vale um cuidado de leitura. O relatório do fundo traz um "spread de crédito" da carteira de duzentos e treze pontos-base, com uma nota dizendo que considera a marcação a mercado. Mas não diz **sobre o quê**. Não pode ser sobre a inflação pura, porque a taxa da carteira de inflação é oito e meio por cento. O mais provável é a diferença sobre um título público de prazo parecido, mas isso não está escrito. Quando um número não diz a referência, anote a dúvida e pergunte ao fundo antes de comparar com outro.

#### A3 — LTV, maior devedor e high grade × high yield

**TELA:** uma garantia de "R$ 100" ao lado de uma dívida de "R$ 60": "LTV = 60 ÷ 100 = 60% · a garantia pode cair 40% antes de não cobrir a dívida". Uma segunda versão: "garantia cai 25% → 60 ÷ 75 = 80%: folga encolhe". Depois, a tabela de CRIs do relatório, uma linha destacada: "Uberlândia Refrescos · 4,86% do PL · IPCA + 7,75% · duration 3,8 anos" com a etiqueta "se quebrar, perde-se no máximo isso, antes de executar a garantia". Por fim, dois cartões: "high grade: devedor de primeira linha, paga menos, menos calote" × "high yield: devedor mais arriscado (incorporadora, pulverizado, permuta), paga mais, mais calote". Um cartão menor: "permutas do MXRF11: INCC+/IPCA+ 13,81%, duration 3,14 anos → pagam mais, com risco de obra e de venda (aula 6.3 A3)". Uma menção: "garantias, subordinação e permutas em detalhe: módulo 8".

**NARRAÇÃO:**
O **LTV** mede a folga da garantia. Se a garantia vale cem e a dívida vale sessenta, o LTV é sessenta por cento. Se o devedor não pagar, o fundo executa a garantia, e ela pode perder até quarenta por cento de valor antes de faltar dinheiro. Se a garantia cair vinte e cinco por cento, o LTV sobe para oitenta, e a folga encolhe. Menor é mais seguro.
O **peso do maior devedor** mede o estrago de um calote só. No fundo do curso, o maior CRI, de uma empresa de bebidas, pesa quatro vírgula oitenta e seis por cento do patrimônio. Se esse devedor quebrar, o fundo perde no máximo isso, antes de recuperar alguma coisa com a garantia. Ache essa linha na tabela de CRIs do relatório.
E a **qualidade do devedor**. O mercado chama de **high grade** o crédito de devedores de primeira linha, que pagam menos e dão menos calote, e de **high yield** o crédito mais arriscado, como incorporadoras e permutas, que paga mais. A aula sobre o prêmio mostrou que é ali que estão os prêmios mais altos. As permutas do fundo do curso, que você conheceu no módulo seis, são desse lado: rendem perto de treze vírgula oito por cento, com risco de obra e de venda. Garantias em detalhe, subordinação e permutas ficam para o módulo oito.

#### A4 — Taxa de aquisição × marcação e duration

**TELA:** um CRI comprado "a IPCA + 8,53%" (aquisição). Um ano depois, o mercado pede "IPCA + 9,60%" pelo mesmo título (marcação). A seta da aula 2.4: "taxa sobe → preço cai". O VP do fundo: "R$ 9,35 (média 12m) → R$ 9,16". Duas colunas: "provento = caixa: vem do que os devedores pagam → não muda com a marcação" × "VP = marcação: vem do preço de mercado dos CRIs → muda". Depois, a regra de bolso da aula 3.7: "queda de preço ≈ duration × alta da taxa · maior CRI: 3,8 × 1 ponto ≈ −3,8%". E a comparação "CDI+: aquisição 2,49% × marcação 2,56% → quase igual: o CDI+ balança pouco de preço".

**NARRAÇÃO:**
Dois nomes para a mesma pergunta. A **taxa de aquisição** é a taxa a que o fundo comprou o CRI. A **taxa de marcação** é a taxa que o mercado pede hoje pelo mesmo título.
Você aprendeu a regra no módulo dois: a taxa sobe, o preço cai. No fundo do curso, a carteira de inflação foi comprada a oito vírgula cinquenta e três e está marcada a nove vírgula sessenta. Os CRIs passaram a valer menos, e o valor patrimonial da cota caiu de uma média de nove e trinta e cinco para nove e dezesseis.
Mas repare: o **provento não muda** com a marcação. Ele vem do que os devedores pagam, em dinheiro. O que muda é o valor patrimonial. Provento é caixa; patrimônio é marcação.
Quanto o preço balança? Depende da **duration**, o prazo médio em que o dinheiro do título volta, como na aula três ponto sete. A regra de bolso: queda de preço é mais ou menos a duration vezes a alta da taxa. O maior CRI do fundo tem duration de três vírgula oito anos. Se a taxa pedida por ele subir um ponto, o valor dele cai perto de três vírgula oito por cento.
E a carteira de CDI mais? Foi comprada a dois vírgula quarenta e nove acima do CDI e está marcada a dois vírgula cinquenta e seis. Quase igual. Como a taxa dela já acompanha os juros, quase não balança de preço, como você viu com o pós-fixado.

#### A5 — A tabela de sensibilidade, e as crenças erradas

**TELA:** a tabela de sensibilidade do relatório, para quem compra a cota: "R$ 9,05 · desconto de 1,2% sobre o VP · IPCA+ implícita 9,92% · CDI+ implícita 2,93%"; "R$ 8,90 · −2,9% · 10,33% · 3,42%"; "R$ 8,80 · −4,0% · 10,61% · 3,74%". Uma etiqueta: "estimativa; o relatório avisa que 'não deve de forma alguma' ser lida como promessa". Depois, um cartão "[análise]": "P/VP justo ≈ 1 + (spread da carteira − spread que você exige) × duration · ex.: 0,5 ponto abaixo, duration de 4 anos → 1 − 0,005 × 4 = 0,98". Por fim, três frases que ganham ✗: "o provento do IPCA+ é todo renda", "a marcação subiu, o provento vai cair", "P/VP 0,70 é barato".

**NARRAÇÃO:**
A tabela de sensibilidade mostra o outro lado: o de quem compra a cota na bolsa. Quem paga menos que o valor patrimonial leva a **mesma carteira** a uma taxa maior. A nove e cinco, a carteira de inflação rende perto de nove vírgula noventa e dois para quem compra; a oito e oitenta, dez vírgula sessenta e um, um ponto acima da marcação. É o achado da aula de P/VP: no papel, boa parte do prêmio vem de comprar com desconto. E o relatório avisa: é estimativa, não promessa de rentabilidade.
Para quem quer ir além, uma conta que liga as peças. O P/VP justo de um fundo de papel é, mais ou menos, um mais a diferença entre o spread da carteira e o spread que você exige, vezes a duration. Se a carteira paga meio ponto a menos do que você exige, com duration de quatro anos: um menos zero vírgula zero zero cinco vezes quatro. Zero vírgula noventa e oito. Você aceitaria pagar dois por cento abaixo do patrimônio.
Agora, as crenças erradas.
"O provento do IPCA mais é todo renda." Uma parte só repõe a inflação.
"A marcação subiu, então o provento vai cair." O provento vem do que os devedores pagam; o que cai é o patrimônio.
"P/VP zero vírgula setenta é barato." Pode ser desconfiança justa: o mercado pode não acreditar no valor dos CRIs. Quando o crédito falha, a queda é rápida, como no calote de março de 2023. O desconto pode ser oportunidade, **se** os devedores pagarem. Antes de dizer barato, olhe o maior devedor, o LTV, se é high grade ou high yield, e se o fundo paga mais do que ganha.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: resumir a carteira de um fundo de papel. Depois, o aprofundamento: marcação, duration e o que o desconto quer dizer.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Esta é a página 'Composição do Portfolio' e a tabela de CRIs de um FII [cole o texto]. Resuma: % por indexador, spread, LTV médio e o maior devedor em % do patrimônio." A resposta aparece. Marcas: "% por indexador ✓"; "213 bps = 2,13 pontos ✓"; "'213 bps = 21,3%' ✗"; "trocou o maior CRI pelo de maior taxa ✗"; "'spread sobre o CDI' quando o relatório não diz a referência ✗". Lista "confira": "1 · números iguais ao relatório", "2 · bps ÷ 100", "3 · maior devedor = maior % do PL".

**NARRAÇÃO:**
Cole a composição e a tabela de CRIs, e peça o resumo. Confira três coisas. Os números têm de bater com o relatório. Pontos-base viram pontos dividindo por cem; um erro comum é ler duzentos e treze como vinte e um por cento. E o maior devedor é o de maior peso no patrimônio, não o de maior taxa. Se a IA disser sobre qual referência é o spread, peça a página que diz isso; o relatório do caso não diz.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · A carteira IPCA+ foi comprada a 8,1% e está marcada a 9,3%; o maior CRI tem duration de 5 anos. O que acontece com o provento e com o VP?" Confira: "provento não muda; VP cai; maior CRI ≈ −6% ✓; 'o provento vai cair 1,2 ponto' ✗". "2 · A cota está com P/VP 0,75. Isso é barato?" Confira: "diz que depende do crédito e manda olhar maior devedor, LTV, high grade × high yield e resultado × distribuição ✓; 'P/VP abaixo de 1 é sempre barato' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a marcação. Dê as duas taxas e a duration, e pergunte o que acontece com o provento e com o patrimônio. A resposta certa diz que o provento não muda e que o patrimônio cai, perto de duration vezes a alta da taxa. Erro típico: dizer que o provento cai junto.
Segundo, o desconto. Pergunte se um P/VP de zero vírgula setenta e cinco é barato. Desconfie de um sim seco. A resposta certa diz que depende do crédito e lista o que conferir.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o fundo de tijolo e a área vaga".

**NARRAÇÃO:**
Resumindo: num fundo de papel, o indexador diz o que a renda acompanha, o spread e o LTV dizem o risco, o maior devedor diz o tamanho do estrago, e a marcação com a duration dizem quanto o patrimônio balança. O provento é caixa; o patrimônio é marcação.
Na próxima aula, você troca as dívidas pelos imóveis: o fundo de tijolo, a área vaga e o aluguel que não chega.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um CRI paga IPCA + 6% e a inflação do ano foi de 4%. Quanto rende no ano, e quanto disso é renda que você pode gastar sem empobrecer? *(→ A1)*
2. Um CRI paga "CDI + 350 bps". A dívida é de R$ 70 milhões e a garantia vale R$ 100 milhões. Quantos pontos é o spread, qual o LTV, e qual o LTV se a garantia perder 20%? *(→ A2, A3)*
3. Um amigo diz: "esse FII de papel está com P/VP 0,70, está barato". O que você responde? *(→ A5)*

<details><summary>Respostas</summary>

1. 1,06 × 1,04 − 1 ≈ 10,2% no ano; ~4 pontos só repõem a inflação; renda de verdade ≈ 6%, o ganho real. (A1)
2. 3,5 pontos; LTV 70%; com a garantia a R$ 80 milhões, 70 ÷ 80 = 87,5%: sobra pouca folga. (A2, A3)
3. P/VP baixo pode ser desconfiança justa do crédito; quando o crédito falha, a queda é rápida (março de 2023). O desconto também dá taxa maior a quem compra, **se** os devedores pagarem. Antes de dizer barato, olhe maior devedor, LTV, high grade × high yield e se o fundo paga mais do que ganha. (A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 25 min, fora do vídeo)

1. Escolha um fundo imobiliário de papel (caso de estudo, não recomendação) e abra o último relatório gerencial no Fundos.NET (aula 6.12 A1; aula 7.1 A1).
2. Na composição do portfólio, anote o peso de cada indexador e as taxas médias de aquisição e de marcação de cada um (§3, A4).
3. Se a carteira tem IPCA+, estime quanto do rendimento é inflação repassada, com o IPCA de 12 meses do Banco Central (A1; aula 3.8 A5).
4. Anote o spread e veja se o relatório diz a referência; converta pontos-base em pontos (A2).
5. Anote o LTV médio e, na tabela de CRIs, o maior devedor em % do patrimônio e a duration dele; calcule quanto o valor dele cairia com +1 ponto na taxa (A3, A4).
6. Se o relatório tiver tabela de sensibilidade, diga que taxa a carteira rende para quem compra a cota no preço de hoje (A5).

## Frase-resumo

> **Num fundo de papel, o indexador diz o que a renda acompanha, o spread e o LTV dizem o risco, o maior devedor diz o tamanho do estrago, e a marcação com a duration dizem quanto o patrimônio balança. O provento é caixa; o patrimônio é marcação.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Indexador | o índice que o CRI acompanha: CDI, IPCA ou INCC, mais uma taxa |
| CDI+ / IPCA+ | CRI que paga o CDI mais um spread / a inflação mais um spread |
| Inflação repassada | a parte do provento de um CRI IPCA+ que só repõe o poder de compra perdido |
| Spread | quanto o título paga acima do indexador; o pagamento pelo risco de crédito |
| Ponto-base (bp) | um centésimo de ponto percentual; 100 bps = 1 ponto |
| Spread de crédito da carteira | média de spread informada pelo relatório; confira sobre qual referência |
| LTV (loan to value) | dívida ÷ valor da garantia; quanto menor, mais folga |
| Maior devedor (% do PL) | quanto do patrimônio está num único devedor; o tamanho máximo de um calote, antes da garantia |
| High grade / high yield | crédito de primeira linha, que paga menos / crédito mais arriscado, que paga mais |
| Taxa de aquisição | a taxa a que o fundo comprou o CRI |
| Taxa de marcação (MtM) | a taxa que o mercado pede hoje pelo mesmo CRI; define o valor dele no patrimônio |
| Duration | prazo médio, ponderado, em que o dinheiro do título volta; queda ≈ duration × alta da taxa |
| Tabela de sensibilidade | taxa que a carteira rende para quem compra a cota a cada preço; estimativa, não promessa |
| P/VP justo (papel) | ≈ 1 + (spread da carteira − spread exigido) × duration |
| Permuta | operação em que o fundo recebe parte das vendas de um empreendimento; paga mais, com risco de obra e de venda |
