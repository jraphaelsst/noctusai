# Aula 3.10 — A régua: CDI líquido e Tesouro IPCA+

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 3 · Renda fixa e Tesouro: a régua (aula de fechamento do módulo) |
| Duração-alvo | ~12,6 min de narração (≈ 2201 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno diz o que é a régua (o que o dinheiro rende sem risco de bolsa, líquido de imposto e no mesmo prazo); calcula as duas réguas do curso, o CDI líquido e o ganho real líquido do Tesouro IPCA+; escolhe a régua certa para cada uso e prazo; evita o erro de comparar régua bruta com renda isenta; usa a régua como custo de oportunidade e calcula o prêmio de um investimento com risco sobre ela; e atualiza a régua com os dados do dia. |
| Pré-requisito | Aulas 3.2 (líquido, equivalente bruto e custódia, → aula 3.2 A2, A3, A4), 3.8 (taxa do dia e taxa real da NTN-B, → aula 3.8 A4, A5), 3.9 (CDB e LCI/LCA, → aula 3.9 A3) e 1.5 (custo de oportunidade e regra de ouro, → aula 1.5 A2, A3); usa taxa real e caminho de volta (→ aula 1.4 A1), o imposto come a inflação (→ aula 1.4 A4), o CDI como régua (→ aula 2.3 A4), rentabilidade prometida, líquida e real e o caso poupança × CDB (→ aula 2.5 §3, A3), quando a marcação importa (→ aula 3.6 A3) e só o mesmo vencimento (→ aula 3.5 A3) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §4 (CDI líquido 11,60%; IPCA+ ≈ IPCA + 7,5%; ganho real líquido do IPCA+ 2035: 12,67% → 10,77% → 5,68%; prêmio = rendimento − régua; FII de 12% isento × 11,60%: 0,4 ponto), §4.1 (qual régua para qual uso e prazo; decisão do dono), §4.2 (régua bruta × renda isenta; caso do estudo de valuation), §1.1 (custo de oportunidade como taxa de desconto, aplicação), §8 (o que se abre mão; Da prática; Com a IA; frase-resumo), "Decisões do dono que esta aula registrou", pausa do §4.1, Checagem 2, Teste T1, banco P3, P5, P20, P26, exercício 2 · `05-valuation-e-preco-justo.md` §4c (caso MXRF11 com dados de out/2026: DY 12,84% isento; CDI líquido 11,60%; NTN-B 13,00% bruta e 11,05% líquida; prêmios +1,24, +1,79 e −0,16 ponto) · `02-metodo-de-analise-fii.md` §7 e Lei 11.033/2004, art. 3º, III (isenção do rendimento de FII para pessoa física, com condições ensinadas no módulo 6): https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2004/lei/L11033.htm (lido 2026-12-15) · GRADE, "Decisões do dono" (régua) e L1 ("poupança é o porto seguro", [análise]) · contas novas (FII de 9,5% e de 12%; tabela de prêmios): [conta nossa] |
| Caso real | O estudo de valuation do curso com o MXRF11 (dados de outubro de 2026): o mesmo fundo parece ter prêmio negativo contra a NTN-B bruta (−0,16 ponto) e positivo contra a líquida (+1,79) e contra o CDI líquido (+1,24). Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): reescrita do caderno C-M3 §4, §4.1, §4.2, §1.1 (aplicação; o conceito está na aula 1.5), §8 e "Decisões do dono" (GRADE). A régua como ferramenta de análise de um ativo fica aqui; a régua como benchmark da carteira é só mencionada (17.10). O prêmio exigido de cada fundo segue pendente (GRADE D8; o módulo 7 ensina as opções). Exercício do módulo, parte 2. Formato com Da prática em §5, Aprofundando em §6 e Com a IA em §7 (IA1, IA2), por mudança do dono de 2026-12-15. Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** um anúncio fictício, marcado "[exemplo]": "Fundo X: rende 12% ao ano, isento!". Ao lado, uma régua vazia. A pergunta: "12% é muito ou pouco?".

**NARRAÇÃO:**
Um fundo diz que rende doze por cento ao ano, isento de imposto. Isso é muito ou pouco? Sozinho, o número não diz nada. Ele só ganha sentido quando você o coloca ao lado de outro número: o que o seu dinheiro renderia sem correr risco de bolsa. Esse número é a **régua**, e ela é o que o módulo inteiro construiu. Esta aula junta as peças.

### 2. O conceito: a régua (≈ 1 min 50 s)

**TELA:** uma régua com duas marcas. "Régua da renda que acompanha os juros: CDI líquido = 13,65% × 0,85 = 11,60%". "Régua do ganho real de longo prazo: Tesouro IPCA+ ≈ IPCA + 7,5% (bruto, levado ao vencimento)". Embaixo, a regra em letras grandes: "tudo que tem risco precisa pagar MAIS que a régua". E três condições: "líquida de imposto · no mesmo prazo · comparável (nominal com nominal, real com real)".

**NARRAÇÃO:**
A régua é o quanto o seu dinheiro rende **sem risco de bolsa**, depois do imposto e no mesmo prazo do que você quer medir. Todo investimento com risco precisa pagar mais do que ela. Senão, por que correr o risco?
O curso usa duas réguas.
A primeira é o **CDI líquido**. Com o CDI a treze vírgula sessenta e cinco por cento, um CDB de cem por cento do CDI, ou o Tesouro Selic, deixa no bolso, por mais de dois anos, uns onze vírgula sessenta por cento ao ano. É a régua do curto prazo, da reserva e de toda renda que sobe e desce com os juros.
A segunda é o **Tesouro IPCA mais**. Em dezembro de 2026, ele pagava a inflação mais uns sete e meio por cento ao ano, garantido pelo governo, para quem leva até o vencimento. É a régua do **ganho real** de longo prazo: quanto o dinheiro cresce acima da inflação, sem risco de bolsa.
E três condições para a régua servir. Ela tem de ser **líquida**, porque o que importa é o que sobra no bolso. Tem de ser do **mesmo prazo** do que você mede. E tem de ser **comparável**: um número nominal contra outro nominal, um real contra outro real.
Com a régua na mão, a pergunta da abertura vira uma conta: o **prêmio**, o rendimento do investimento menos a régua. Um fundo isento que rende doze por cento, contra um CDI líquido de onze vírgula sessenta, paga só zero vírgula quatro ponto a mais. Pouco, para o risco de a cota cair e de o rendimento ser cortado.

### 3. Exemplo real: o mesmo fundo, três réguas (≈ 1 min 30 s)

**TELA:** um caso de estudo, marcado "caso, não recomendação · estudo de valuation do curso, dados de outubro de 2026": "MXRF11 · rendimento dos últimos 12 meses sobre o preço: 12,84%, isento". Três barras ao lado. "Contra a NTN-B bruta, 13,00%: −0,16 ponto ✗ (comparação errada)". "Contra a NTN-B líquida, 11,05%: +1,79 ponto". "Contra o CDI líquido, 11,60%: +1,24 ponto". Rodapé: "o rendimento de FII é isento para a pessoa física, com condições (Lei 11.033, art. 3º, III; o módulo 6 detalha)".

**NARRAÇÃO:**
Um caso real, do estudo de valuation que o curso usa mais adiante. Um fundo imobiliário conhecido, o MXRF11, pagava em outubro de 2026 um rendimento de doze vírgula oitenta e quatro por cento ao ano sobre o preço da cota. Esse rendimento é isento de imposto de renda para a pessoa física, desde que o fundo e o investidor cumpram algumas condições da lei; o módulo de fundos imobiliários ensina quais.
Agora, três réguas. Contra a taxa **bruta** de um título IPCA mais do Tesouro da época, treze por cento ao ano, o fundo parece perder: prêmio negativo, de menos zero vírgula dezesseis ponto. Muita gente para aqui e conclui que o Tesouro ganha.
Só que a conta está errada. O Tesouro paga imposto; o fundo, não. Contra a mesma taxa **líquida**, onze vírgula zero cinco, o fundo paga um vírgula setenta e nove ponto a mais. E contra o CDI líquido, onze vírgula sessenta, um vírgula vinte e quatro ponto a mais.
O fundo não mudou. Mudou a régua. A conta certa é a segunda e a terceira, e qual das duas usar depende do tipo de fundo, como você vai ver no Aprofundando. Isto é um caso de estudo, não uma recomendação: o prêmio só diz quanto o fundo paga a mais; se isso vale o risco é outra pergunta.

### 4. O que você abre mão (≈ 35 s)

**TELA:** dois pratos de uma balança. "Segurança do Tesouro e do CDB com FGC" × "retorno: a régua é o teto do que se ganha sem risco de bolsa". Depois, mais dois: "título longo: trava uma taxa" × "sossego de preço (aula 3.6)"; "liquidez diária do Tesouro Selic" × "a chance de travar uma taxa alta por anos".

**NARRAÇÃO:**
A régua também tem o seu custo. A segurança do Tesouro e do CDB com FGC custa retorno: a régua é o teto do que se ganha sem risco de bolsa. Quem quer mais tem de aceitar algum risco.
Nos títulos longos, travar uma taxa custa o sossego de preço: ele oscila com os juros, como você viu na aula de marcação a mercado. E a liquidez diária do Tesouro Selic custa a chance de travar uma taxa alta por anos: se os juros caírem, ele cai junto.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": três caixas em ordem, "1 · reserva (Tesouro Selic, CDB de liquidez diária)", "2 · objetivos com data (título daquele prazo)", "3 · busca de renda (FII, crédito), sempre comparada com a régua líquida". Rodapé: "composição da carteira: módulo 17 (menção)".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: quem leva renda fixa a sério separa o dinheiro pela **data de uso** antes de olhar qualquer taxa. Primeiro a reserva, no Tesouro Selic. Depois os objetivos com data, num título daquele prazo. Só então a busca de renda, em fundos imobiliários ou crédito, comparada sempre com a régua líquida. Como montar a carteira inteira, o último módulo do curso ensina.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · as duas réguas, com as contas", "A2 · qual régua para qual uso e prazo", "A3 · líquido com líquido, real com real, prazo com prazo", "A4 · a régua como custo de oportunidade", "A5 · a régua na prática, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a régua é o que o dinheiro rende sem risco de bolsa, líquido e no mesmo prazo; o curso usa o CDI líquido e o Tesouro IPCA mais; e o prêmio é o rendimento menos a régua. Agora, cinco partes. As contas das duas réguas. Qual régua usar em cada caso. As três regras de comparação. A régua como custo de oportunidade. E como manter a régua atualizada, com as crenças erradas.

#### A1 — As duas réguas, com as contas

**TELA:** duas colunas. "CDI líquido: 13,65% × (1 − 0,15) = 11,60% (aproximação; conta exata em 2 anos: 11,71%, aula 3.2 A2) · Tesouro Selic acima da isenção de custódia: ≈ 11,5% (aula 3.2 A3)". "IPCA+ 2035, ganho real líquido: 1) nominal = 1,0749 × 1,0482 − 1 = 12,67% · 2) líquido = 12,67% × 0,85 = 10,77% · 3) real = 1,1077 ÷ 1,0482 − 1 = 5,68%". Um carimbo: "o IR levou 7,49 − 5,68 = 1,81 ponto do ganho real (aula 1.4 A4)".

**NARRAÇÃO:**
As contas das duas réguas, com os números de dezembro de 2026.
O **CDI líquido**: treze vírgula sessenta e cinco vezes um menos quinze por cento. Onze vírgula sessenta. É uma aproximação: a conta exata, pelo ganho total, dá um pouco mais, onze vírgula setenta e um em dois anos, como a aula três ponto dois mostrou. Para comparar opções, a aproximação basta. O Tesouro Selic, acima da isenção da custódia, fica em uns onze e meio: praticamente a mesma régua.
O **ganho real líquido do IPCA mais**, em três passos. Um: a taxa nominal. Um vírgula zero sete quatro nove vezes um vírgula zero quatro oito dois, menos um: doze vírgula sessenta e sete por cento. Dois: tire o imposto de quinze por cento. Sobram dez vírgula setenta e sete. Três: desconte a inflação. Um vírgula um zero sete sete dividido por um vírgula zero quatro oito dois, menos um: cinco vírgula sessenta e oito por cento reais.
Repare: a taxa real anunciada era sete vírgula quarenta e nove, e sobram cinco vírgula sessenta e oito. A diferença é o imposto, que incide também sobre a parte do ganho que só repôs a inflação, como a aula um ponto quatro mostrou. É por isso que a régua real tem de ser **líquida**.

#### A2 — Qual régua para qual uso e prazo

**TELA:** uma tabela de quatro linhas. "Reserva de emergência, dinheiro que pode ser preciso a qualquer hora → Tesouro Selic / CDI líquido (quase não oscila; sai no dia)". "FII de papel com dívidas atreladas ao CDI, ou qualquer renda que sobe e desce com os juros → CDI líquido (os dois andam com a Selic)". "FII de tijolo, ou renda que tende a acompanhar a inflação no longo prazo → IPCA+ longo, real e líquido (os dois protegem o poder de compra)". "Objetivo com data marcada (ex.: daqui a 3 anos) → título com vencimento perto da data, Prefixado ou IPCA+ (a taxa daquele prazo, sem risco de marcação se levar ao fim)". Rodapé: "régua da carteira do curso: CDI líquido para papel e renda que acompanha juros; IPCA+ para ganho real de longo prazo".

**NARRAÇÃO:**
Uma régua só serve se for **comparável** com o que você está medindo. Quatro casos.
Para a **reserva de emergência**, ou dinheiro que pode ser preciso a qualquer hora, a régua é o Tesouro Selic ou o CDI líquido. Eles quase não oscilam e saem no dia.
Para um **fundo imobiliário de papel**, que vive de juros de dívidas atreladas ao CDI, ou para qualquer renda que sobe e desce com os juros, a régua é o CDI líquido. Os dois andam com a Selic.
Para um **fundo imobiliário de tijolo**, que vive de aluguéis reajustados pela inflação, ou qualquer renda que tende a acompanhar a inflação no longo prazo, a régua é o IPCA mais de prazo longo, em termos reais e líquidos. Os dois protegem o poder de compra.
E para um **objetivo com data marcada**, como um dinheiro para daqui a três anos, a régua é um título com vencimento perto dessa data. Você trava a taxa daquele prazo e, levando até o fim, não depende da marcação a mercado.
Esta é também a régua que o curso adota para analisar fundos imobiliários: CDI líquido para os fundos de papel e para a renda que acompanha os juros; Tesouro IPCA mais como referência de ganho real de longo prazo. Quanto de prêmio exigir de cada fundo, o curso deixa em aberto: o módulo de métricas ensina as opções.

#### A3 — Líquido com líquido, real com real, prazo com prazo

**TELA:** três regras, cada uma com um erro riscado e a versão certa. "Líquido com líquido: FII 12,84% isento × NTN-B 13,00% bruta ✗ → × 11,05% líquida ✓". "Real com real: FII de tijolo 9,5% isento × CDI 13,65% ✗ → renda que acompanha a inflação × IPCA+ real líquido 5,68% ✓ [análise]". "Prazo com prazo: objetivo em 3 anos × IPCA+ 2045 ✗ → × título de ~3 anos ✓". E o atalho para isento × tributado: "equivalente bruto = isento ÷ (1 − alíquota): 12% ÷ 0,85 = 14,1% (aula 3.2 A4)".

**NARRAÇÃO:**
Três regras, cada uma contra um erro comum.
**Líquido com líquido.** O rendimento de fundo imobiliário é isento; o do Tesouro e do CDB, não. Comparar o fundo com a taxa bruta faz o fundo parecer pior do que é: foi o erro do exemplo. Se preferir comparar no bruto, faça ao contrário: leve o isento ao equivalente bruto. Doze por cento isento dividido por zero vírgula oitenta e cinco: catorze vírgula um bruto.
**Real com real.** Um fundo de tijolo que rende nove e meio por cento ao ano, isento, com aluguéis reajustados pela inflação, parece perder para o CDI de treze vírgula sessenta e cinco. Mas, se a renda dele acompanhar a inflação, boa parte do retorno dele vem dessa correção, que não aparece nos nove e meio. A comparação mais justa é com uma régua real, o IPCA mais líquido, de cinco vírgula sessenta e oito. Isto é raciocínio nosso, e o módulo de métricas mostra a conta com dados; aqui, a lição é: não compare um número que tem a inflação por fora com outro que a tem por dentro.
**Prazo com prazo.** Para um dinheiro de três anos, a régua é um título de uns três anos, não um IPCA mais de 2045, que paga outra taxa e balança muito mais. É a mesma regra da inflação implícita: só se comparam vencimentos parecidos.
Em uma frase: líquido com líquido, real com real, mesmo prazo com mesmo prazo.

#### A4 — A régua como custo de oportunidade

**TELA:** a régua vira uma porta: "a alternativa que você tem à mão". A fórmula: "prêmio = rendimento do investimento − régua (no mesmo critério)". Uma tabela marcada "[exemplo]": "FII de papel, 12,0% isento → prêmio sobre o CDI líquido: +0,4 ponto"; "FII de papel, 13,1% isento → +1,5 ponto"; "FII de papel, 11,0% isento → −0,6 ponto: paga menos que a régua sem risco". Rodapé: "a régua como taxa de desconto: aula 1.5 A2, A3 · o preço justo de um FII: módulo 7 · a régua como benchmark da carteira: aula 17.10 (menção)".

**NARRAÇÃO:**
Na aula um ponto cinco, você viu que o **custo de oportunidade** é o que você ganharia na melhor alternativa comparável. A régua é exatamente isso: a alternativa sem risco de bolsa que está sempre à mão. Todo dinheiro que você põe em outra coisa abre mão dela.
Por isso, o primeiro número de qualquer análise é o **prêmio**: o rendimento menos a régua, no mesmo critério. Um fundo de papel isento que rende doze por cento paga zero vírgula quatro ponto sobre o CDI líquido. Um que rende treze vírgula um, um vírgula cinco ponto. E um que rende onze por cento paga menos que a régua: zero vírgula seis ponto a menos do que você teria sem risco de bolsa. Esse último precisaria de um motivo muito bom para existir na sua análise.
O prêmio é o pagamento pelo risco: de a cota cair, de o rendimento ser cortado, de um devedor não pagar. Quanto prêmio é suficiente é uma decisão, não uma conta, e o módulo de métricas ensina as opções.
A régua também vira **taxa de desconto**: quando você trouxer a valor presente o que um investimento vai pagar, a taxa começa na régua e soma o prêmio. Com a regra de ouro da aula um ponto cinco: fluxo real com taxa real, fluxo nominal com taxa nominal. É assim que o curso vai calcular o preço justo de um fundo imobiliário. E, no último módulo, a mesma régua serve para medir a carteira inteira.

#### A5 — A régua na prática, e as crenças erradas

**TELA:** um passo a passo "atualizar a régua": "1. CDI anualizado do dia: BCB/SGS (aula 3.8 A5) → × 0,85". "2. Taxa real do IPCA+ do prazo que você quer: planilha do Tesouro Transparente (aula 3.8 A4)". "3. IPCA de 12 meses: BCB/SGS → nominal, líquido, real (A1)". "4. Anote a data". Depois, quatro frases que ganham ✗: "poupança é o porto seguro", "uma régua serve para tudo", "bater o CDI bruto é ser bom", "a régua é um número fixo".

**NARRAÇÃO:**
A régua muda com os juros. Quando a Selic cai, o CDI líquido cai junto; quando o mercado exige mais do governo, a taxa do IPCA mais sobe. Por isso, atualize a régua antes de cada análise, em quatro passos. Um: o CDI do dia no Banco Central, vezes zero vírgula oitenta e cinco. Dois: a taxa real do IPCA mais do prazo que você quer, na planilha oficial, como a aula três ponto oito ensinou. Três: o IPCA de doze meses, para as contas da A1. Quatro: anote a data. Régua sem data não serve.
E quatro crenças erradas.
"A poupança é o porto seguro." Ela é segura e líquida, mas em doze meses até novembro de 2026 rendeu oito vírgula vinte e cinco por cento, contra uns onze vírgula sessenta e sete líquidos de um CDB de cem por cento do CDI, como você viu na aula dois ponto cinco. Segura, mas abaixo da régua. Este julgamento é nosso.
"Uma régua serve para tudo." Não: reserva, fundo de papel, fundo de tijolo e objetivo com data pedem réguas diferentes.
"Bater o CDI bruto é ser bom." Um investimento isento que rende menos que o CDI bruto pode estar acima da régua líquida. E um que rende mais pode estar só correndo mais risco.
"A régua é um número fixo." Os onze vírgula sessenta e os cinco vírgula sessenta e oito são de dezembro de 2026. No ano que vem, serão outros.

### 7. Com a IA (≈ 50 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "qual é hoje o CDI líquido de IR para mais de 2 anos e o ganho real líquido do Tesouro IPCA+ 2035? Cite a data e a fonte de cada número". Um cartão "confira": "a data é de hoje? ✓/✗" · "usou 15% de IR? ✓" · "descontou o IR antes da inflação? ✓".

**NARRAÇÃO:**
No básico, peça à IA as duas réguas de hoje, com data e fonte de cada número. Confira se a data é de hoje: a IA costuma usar uma taxa velha, da memória, em vez da do dia. E confira se ela descontou o imposto antes de tirar a inflação, como na A1.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "um FII de papel rende 12,5% ao ano isento. Compare com a régua certa, mostre o prêmio e diga que régua usou e por quê". Um cartão "confira", com três erros que ganham ✗: "comparou com a taxa bruta do Tesouro", "usou o IPCA+ para um fundo de CDI", "disse que o Tesouro não tem risco nenhum".

**NARRAÇÃO:**
No aprofundando, dê à IA um fundo de papel que rende doze e meio por cento isento, e peça o prêmio sobre a régua certa, dizendo qual régua usou. Três erros comuns. Ela compara a taxa bruta do Tesouro com a renda isenta do fundo, o erro do exemplo da aula. Ela escolhe a régua errada para o tipo de fundo: o IPCA mais para um fundo de CDI. E ela diz que o Tesouro não tem risco nenhum, esquecendo a marcação a mercado de quem vende antes.

### 8. Fechamento (≈ 40 s)

**TELA:** o módulo em uma linha do tempo: "3.1 emprestar · 3.2 líquido · 3.3 os três títulos · 3.4 cupom · 3.5 implícita e curva · 3.6 marcação · 3.7 duration · 3.8 a taxa do dia · 3.9 CDB, LCI, LCA · 3.10 a régua". Depois, a frase-resumo sozinha.

**NARRAÇÃO:**
Este módulo começou com uma ideia simples: renda fixa é emprestar dinheiro. Passou pelo imposto, pelos títulos do Tesouro, pelo preço que balança, pela taxa do dia e pelos bancos. E terminou num número: a régua.
Resumindo: a régua é o que o dinheiro rende sem risco de bolsa, líquido de imposto e no mesmo prazo. Tudo que tem risco precisa pagar mais que ela.
No próximo módulo, o curso sai da renda fixa e entra na bolsa: como uma ordem de compra chega até lá, e de volta para o seu extrato.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você vai julgar um fundo imobiliário de lajes corporativas cujos contratos de aluguel são corrigidos pela inflação. Qual régua usa, e por quê? *(→ A2, A3)*
2. Você precisa de R$ 30 mil daqui a 3 anos para a entrada de um imóvel. Prefixado com vencimento em 3 anos, IPCA+ 2045 ou Tesouro Selic? Por quê? *(→ A2, A3; usa aula 3.6 A3)*
3. Alguém diz: "esse fundo paga 11,9% isento e a NTN-B paga 12,6% — o Tesouro ganha". Responda, supondo IR de 15%. *(→ §3, A3)*

<details><summary>Respostas</summary>

1. O IPCA+ de prazo longo, em termos reais e líquidos: a renda do fundo tende a acompanhar a inflação, como a do IPCA+. (A2, A3)
2. O título com vencimento na data (Prefixado de ~3 anos, ou um IPCA+ curto): trava a taxa daquele prazo sem risco de marcação, se levado ao fim. O IPCA+ 2045 teria de ser vendido a preço de mercado, oscilando muito e com custo de desfazer; o Tesouro Selic serve se a data puder mudar. (A2, A3; aula 3.6 A3)
3. Comparação errada: bruto contra isento. A NTN-B líquida é 12,6 × 0,85 = 10,71%; o fundo paga 11,9 − 10,71 = **+1,19 ponto** de prêmio. (§3, A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício do módulo, parte 2 (≈ 30 min, fora do vídeo)

> A parte 1 está na aula 3.8: achar a taxa real da NTN-B do dia e calcular o ganho real **líquido** levando até o vencimento. Use aqui os números que você achou lá.

1. Atualize as duas réguas com os dados do dia (A5): o CDI líquido (CDI × 0,85) e o ganho real líquido da NTN-B que você achou na parte 1 (A1). Anote a data.
2. Use a régua como custo de oportunidade (A4). Um fundo imobiliário hipotético rende 11,5% ao ano, isento. Calcule: (a) o equivalente bruto (A3); (b) o prêmio sobre o CDI líquido de hoje (A4); (c) o ganho real dele com o IPCA de 12 meses, pela fórmula da aula 1.4 A1, e a diferença para o ganho real líquido da NTN-B (A3).
3. Escreva três linhas: contra qual régua o prêmio faz mais sentido, se o fundo for de papel ou se for de tijolo (A2)? O prêmio que você achou parece pagar o risco de a cota cair e de o rendimento ser cortado? Não há resposta única: justifique.

## Frase-resumo

> **A régua é o que o dinheiro rende sem risco de bolsa, líquido de imposto e no mesmo prazo; tudo que tem risco precisa pagar mais que ela.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Régua | o que o dinheiro rende sem risco de bolsa, líquido de imposto e no mesmo prazo |
| CDI líquido | CDI depois do IR (≈ CDI × 0,85 acima de 2 anos); régua da renda que acompanha os juros |
| Ganho real líquido | o que sobra depois do imposto e da inflação; régua do longo prazo (IPCA+) |
| Prêmio | rendimento do investimento menos a régua, no mesmo critério |
| Custo de oportunidade | o que você ganharia na melhor alternativa comparável (aula 1.5) |
| Equivalente bruto | taxa isenta ÷ (1 − alíquota) |
| FII de papel / de tijolo | fundo imobiliário que vive de juros de dívidas / de aluguéis (módulo 6 detalha) |
| Taxa de desconto | taxa usada para trazer a valor presente; começa na régua e soma o prêmio |
