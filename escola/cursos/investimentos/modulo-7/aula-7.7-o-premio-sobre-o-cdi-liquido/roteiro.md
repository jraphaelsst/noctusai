# Aula 7.7 — O prêmio sobre o CDI líquido

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~11,0 min de narração (≈ 1.922 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o prêmio de um FII sobre o CDI líquido sempre na mesma conta (DY simples com régua de hoje, ou DY de 12 meses com o CDI de 12 meses, e diz qual usou); explica por que a régua é o CDI **líquido** para um rendimento isento; diz do que o prêmio é feito (crédito, oscilação da cota, taxa, risco de o provento cair com os juros, risco de imposto novo); estima os anos para recuperar uma queda (≈ queda ÷ prêmio); lê as faixas de prêmio do mercado em 15/12/2026 sem tratá-las como regra; e refuta "prêmio alto é barganha". |
| Pré-requisito | Aulas 7.2 (DY, soma simples × composta, → aula 7.2 A2; DY passado × projetado, → aula 7.2 A4) e 3.10 (a régua, → aula 3.10 A1, A3, A4); usa o prêmio já apresentado (→ aula 6.11 A5), comparar isento com tributado (→ aula 3.9 A3), taxa alta é preço de risco (→ aula 3.9 A4), risco de crédito (→ aula 2.6 A2) e a matemática das quedas (→ aula 1.2 A4); o DY recorrente (→ aula 7.3 A2) entra como cuidado |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §4 (régua: CDI 13,65% − 15% de IR = 11,60%; prêmio = DY − CDI líquido; MXRF11 a R$ 8,53 em 15/12/2026: ~+2,6 composto, ~+1,8 simples; por que exigir prêmio: cota oscila, MXRF11 já caiu 22% num mês, Gramado Parks 2023 até 18% num dia, taxa de gestão; anos para recuperar ≈ queda ÷ prêmio, 10% ÷ 1,5 ≈ 6,7 anos) e §4.1 (DY simples × composto no prêmio: a diferença, ~0,8 ponto, é maior que muitos prêmios) (GRADE: "§4 → 7.7", "§4.1 → 7.2 (a conta) e 7.7 (no prêmio)"); O6 (parte); banco B7 (como P3); Checagem 4 (como P1); decisão pendente "prêmio exigido para FII de papel; benchmarks em `10`" · `10-benchmarks-premio-papel.md` (retrato de 15/12/2026): réguas (CDI 13,65%, líquido 11,60%, SGS 4389; CDI 12m 14,10%, líquido 11,98%, SGS 12; LCI/LCA ~85–86% do CDI [T4, Seu Dinheiro 24/09/2026]); regra de comparação (DY 12m × CDI líquido 12m; DY projetado × CDI líquido de hoje); pares (MXRF11 P/VP 0,93, DY 12m 13,9%, prêmio 12m +1,9, projetado +2,6; KNCR11 +0,9; RECR11 +7,6 com P/VP 0,72); §2 (mediana dos 15 fundos ~+2,4; série jan/2023–nov/2026: p10 +0,45, p25 +0,84, mediana +1,36, p75 +1,94, p90 +2,72, máximo +3,66 em jan/2025) [análise: preço Yahoo + CDI BCB]; §3 (do que o prêmio é feito: piso isento LCA; crédito no mesmo gestor, KNCR ~CDI+2,0% × KNUQ ~CDI+4,6–4,9%; Gramado Parks; volatilidade, maior queda mensal desde 2021: KNCR −7,5%, MXRF −22,4%, KNIP −27,2%; corte de juros: o prêmio encolhe ~0,15 ponto por ponto de CDI; PL 6.155/2026 [não verificado]); §4 (faixas de referência: high grade CDI +0,9 a +1,4; high grade/misto IPCA +1 a +3,3; high yield de gestora grande +2,5 a +3,5; high yield independente com desconto forte +4 a +7,6, "o mercado está precificando risco de crédito, não oferecendo barganha"; leitura ~+1,5–2 high grade, +3 ou mais high yield) · `05-valuation-e-preco-justo.md` §4c (MXRF11 a R$ 8,88: +1,24 sobre o CDI líquido; +1,79 sobre a NTN-B líquida; −0,16 contra a NTN-B bruta) · **InfoMoney**, "Quatro FIIs de papel reportam atraso no pagamento de CRIs…", https://www.infomoney.com.br/onde-investir/quatro-fiis-de-papel-reportam-atraso-no-pagamento-de-cris-ligados-a-pelo-menos-7-projetos-cotas-despencam/ (lido 2026-12-15): 29/03/2023, obrigações de CRIs da Forte Securitizadora não honradas em 20/03/2023; no dia, DEVA11 −18,03%, VSLH11 −13,43%, HCTR11 −13,37%, TORD11 −9,67% · ligação desses CRIs ao grupo Gramado Parks: InfoMoney, "FIIs HCTR11, DEVA11 e VSLH11 vão executar garantias de CRIs inadimplentes da Gramado Parks", https://www.infomoney.com.br/?p=2126021 (título lido na busca de 2026-12-15) · "anos para recuperar ≈ queda ÷ prêmio": **[análise]**, regra prática de `10` §3 · faixas e série histórica: **[análise]**, retrato datado, não regra · PL 6.155/2026 (imposto em papéis novos): **[não verificado]**, texto sancionado não lido · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O MXRF11 a R$ 8,53 em 15/12/2026, provento de R$ 0,095: DY simples 13,4% e composto 14,2%; contra o CDI líquido de 11,60%, prêmio de +1,8 ponto numa conta e +2,6 na outra. Ao lado, o caso de março de 2023 (CRIs da Forte Securitizadora ligados ao grupo Gramado Parks): no dia, fundos de papel caíram até 18%. E a tabela de 16 fundos de papel de 15/12/2026, com prêmios de −0,4 a +7,6 pontos. Casos de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §4 e a parte do §4.1 que trata do prêmio, no formato módulo → aulas; traz de `10` as duas regras de comparação, os componentes do prêmio, as faixas de 15/12/2026 e o caso de março de 2023 conferido no InfoMoney; banco B7 (como P3) e Checagem 4 (como P1). Decisões aplicadas por recomendação (dono avalia): **D8, prêmio exigido**: a aula mostra as faixas e não escolhe; **D8, DY simples × composto**: ensina os dois e usa a soma simples como convenção dos exemplos do módulo, com o composto ao lado quando a fonte usa composto; D2 (aula AF7 dentro do módulo); D6 ("Com a IA"); D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas colunas lado a lado. "Fundo imobiliário: rende 13,4% ao ano, isento" e "CDI líquido: 11,60% ao ano, sem risco de bolsa". Entre elas, uma pergunta: "1,8 ponto a mais… paga o risco?".

**NARRAÇÃO:**
Um fundo imobiliário paga treze vírgula quatro por cento ao ano, isento. Sem risco de bolsa, você ganharia onze vírgula sessenta. A diferença é um vírgula oito ponto. É muito ou é pouco? Esta aula ensina a fazer essa conta sempre do mesmo jeito, e a pensar no que ela precisa pagar.

### 2. O conceito: o prêmio (≈ 1 min 50 s)

**TELA:** uma régua horizontal marcada "CDI líquido 11,60% (aula 3.10)". Acima dela, uma barra "DY do fundo". O pedaço que passa da régua ganha uma cor e o nome "prêmio". A fórmula: "prêmio = DY − CDI líquido". Três etiquetas embaixo: "mesmo período", "mesma conta (simples com simples)", "líquido com líquido".

**NARRAÇÃO:**
Você já conhece a régua do módulo três: o que o dinheiro rende sem risco de bolsa, depois do imposto. Hoje, o CDI de treze vírgula sessenta e cinco por cento, menos quinze por cento de imposto, dá onze vírgula sessenta.
O fundo imobiliário tem risco: a cota oscila, a renda pode cair, um devedor pode não pagar. Por isso, ele só vale a pena se pagar **mais** que a régua. Essa diferença tem nome: **prêmio**. É o dividend yield do fundo menos o CDI líquido, em pontos percentuais.
Por que líquido? Porque o rendimento do fundo imobiliário é isento para a pessoa física, nas condições da aula de imposto do módulo seis. Do lado do fundo, não sai imposto nenhum. Do lado da renda fixa, sai. Para comparar o que fica no seu bolso nos dois lados, a régua tem de ser a líquida.
E um cuidado que muda tudo: a conta do prêmio só vale se os dois lados forem medidos do mesmo jeito. Mesmo período. Mesma forma de anualizar, a soma simples ou a composta da aula sobre o dividend yield. E sempre dizendo qual conta você usou. Prêmio é uma diferença pequena entre dois números grandes; um descuido de método engole a diferença inteira.

### 3. Exemplo real: o mesmo fundo, dois prêmios (≈ 1 min 30 s)

**TELA:** o MXRF11 em 15/12/2026: "cota R$ 8,53 · provento R$ 0,095 por mês". Duas contas. "Soma simples: 12 × 0,095 = R$ 1,14 · 1,14 ÷ 8,53 = 13,4% · prêmio = 13,4 − 11,6 = +1,8 ponto". "Composta: (1 + 0,095 ÷ 8,53)¹² − 1 = 14,2% · prêmio = 14,2 − 11,6 = +2,6 pontos". Uma chave entre as duas: "0,8 ponto de diferença só pela conta". Rodapé: "relatório gerencial out/2026, Fundos.NET id 1399950; cotação de 15/12/2026 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo que acompanha o curso, o MXRF onze, fechou a cota a oito reais e cinquenta e três no dia quinze de dezembro de 2026. O último provento foi de nove centavos e meio por mês.
Na soma simples, doze proventos dão um real e catorze por ano. Divididos por oito e cinquenta e três, treze vírgula quatro por cento. Menos a régua de onze vírgula sessenta: um prêmio de um vírgula oito ponto.
Na conta composta, que supõe reinvestir cada provento, o mesmo fundo rende catorze vírgula dois. Prêmio: dois vírgula seis pontos.
O fundo é o mesmo, o dia é o mesmo, o provento é o mesmo. Só a conta mudou, e o prêmio mudou quase pela metade. O relatório do fundo e muitos sites usam a conta composta; outros usam a simples. Se você comparar o composto de um fundo com o simples de outro, ou com uma régua medida de outro jeito, vai escolher pelo método, não pelo fundo.
Nos exemplos deste módulo, a convenção é a soma simples, com o composto ao lado quando a fonte usa composto.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "prêmio que eu exijo alto", "menos fundos passam", "posso ficar de fora por muito tempo". Do outro: "prêmio que eu exijo baixo", "muitos fundos passam", "pago pouco pelo risco". Etiqueta: "o prêmio é a sua troca: risco por pontos a mais".

**NARRAÇÃO:**
Medir o prêmio tem um custo: você precisa decidir quanto exige, e toda escolha tem um lado ruim. Exigir muito protege contra erro, mas pode deixar você de fora de bons fundos por muito tempo. Exigir pouco deixa você entrar, mas recebe pouco por um risco que é real.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "escreva a conta ao lado do número: 'prêmio +1,8 (simples, preço de hoje, CDI de hoje)'".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca anote um prêmio sozinho. Escreva junto a conta, o preço e a régua: soma simples, preço de hoje, CDI de hoje. Daqui a três meses, é isso que vai deixar você comparar com honestidade.

### 6. Aprofundando (≈ 5 min 20 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta, sempre na mesma conta", "A2 · por que o CDI líquido", "A3 · do que o prêmio é feito", "A4 · anos para recuperar uma queda", "A5 · as faixas do mercado, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: prêmio é o dividend yield menos o CDI líquido, na mesma conta. Agora, cinco partes: as duas formas certas de fazer a conta, por que a régua é a líquida, o que o prêmio precisa pagar, uma conta para medir o tamanho do risco, e o que o mercado estava pagando em dezembro de 2026.

#### A1 — A conta, sempre na mesma conta

**TELA:** duas linhas de conta, cada uma com um selo "par certo". "Olhando para trás: DY dos últimos 12 meses (soma dos 12 rendimentos ÷ preço de hoje) × CDI líquido dos últimos 12 meses: 14,10% × 0,85 = 11,98%". "Olhando para a frente: DY projetado (último rendimento × 12 ÷ preço de hoje) × CDI líquido de hoje: 13,65% × 0,85 = 11,60%". Embaixo, dois pares com ✗: "DY de 12 meses × CDI de hoje" e "DY composto × tabela feita na soma simples". Um lembrete: "só rendimento, sem amortização (aula 6.7 A5)".

**NARRAÇÃO:**
Existem duas formas certas de fazer a conta, e cada uma tem o seu par.
Olhando **para trás**: o dividend yield dos últimos doze meses, que é a soma dos doze rendimentos dividida pelo preço de hoje, contra o CDI líquido dos **mesmos** doze meses. Em dezembro de 2026, o CDI acumulado em doze meses foi catorze vírgula dez por cento; líquido, onze vírgula noventa e oito.
Olhando **para a frente**: o dividend yield projetado, que é o último rendimento vezes doze, dividido pelo preço de hoje, contra o CDI líquido de **hoje**, onze vírgula sessenta.
O erro é cruzar os pares: o rendimento do ano passado contra o CDI de hoje, ou o composto de um lado e o simples do outro. Quando os juros estão mudando, o par cruzado fabrica prêmio onde não há, ou esconde prêmio onde há.
Dois cuidados que vêm de aulas anteriores. Some só o rendimento, nunca a amortização. E, se o provento tem uma parte que não se repete, faça a conta também com o dividend yield recorrente. Um prêmio que só existe por causa da venda de um imóvel não é prêmio: é um mês bom.

#### A2 — Por que o CDI líquido

**TELA:** três réguas empilhadas para o MXRF11 com os dados de outubro de 2026 (cota R$ 8,88, DY simples 12,84%): "contra a NTN-B bruta (13,00%): −0,16 ✗", "contra a NTN-B líquida (11,05%): +1,79", "contra o CDI líquido (11,60%): +1,24 ✓ a referência natural de um fundo de CRI". Ao lado, a conta do "equivalente bruto": "13,4% isento ÷ 0,85 = 15,7% de uma aplicação com 15% de IR". Um cartão menor: "LCI e LCA a ~85% do CDI ≈ 11,60% isento: o piso isento com garantia do FGC [T4]".

**NARRAÇÃO:**
A aula da régua mostrou o erro clássico com este mesmo fundo, com os dados de outubro. Contra a taxa **bruta** do Tesouro IPCA mais, ele parecia pagar menos que a renda fixa: um prêmio negativo. Contra a taxa **líquida**, o prêmio era positivo. Comparar renda isenta com régua bruta faz qualquer fundo isento parecer pior do que é.
Outra forma de ver a mesma coisa é o **equivalente bruto**: quanto uma aplicação tributada precisaria pagar para deixar o mesmo no bolso. Treze vírgula quatro isento, dividido por zero vírgula oitenta e cinco, dá quinze vírgula sete por cento. Os relatórios chamam isso de "gross-up". A comparação é a mesma; só muda o lado em que se faz a conta.
E por que o CDI, e não o Tesouro IPCA mais? Porque, para um fundo de crédito imobiliário, que paga juros mês a mês e cuja renda acompanha os juros, o CDI líquido é a alternativa mais parecida. O IPCA mais é a régua para ganho real de longo prazo, como a aula três ponto dez separou.
Um detalhe de mercado: as letras de crédito imobiliário e do agronegócio, isentas, pagavam em 2026 algo perto de oitenta e cinco por cento do CDI, segundo a imprensa. Isso dá os mesmos onze vírgula sessenta, isentos e com garantia do fundo garantidor. É o piso: o fundo imobiliário tem de pagar acima disso pelo risco da cota.

#### A3 — Do que o prêmio é feito

**TELA:** uma barra "prêmio" dividida em fatias, cada uma com um cartão. "1 · crédito: no mesmo gestor, high grade CDI + ~2,0% × high yield CDI + ~4,6 a 4,9% (dez/2026)". "2 · oscilação da cota: pior mês desde 2021 — KNCR11 −7,5%, MXRF11 −22,4%, KNIP11 −27,2%". "3 · calote: 29/03/2023, CRIs da Forte Securitizadora (caso Gramado Parks) não pagos → no dia, DEVA11 −18,0%, VSLH11 −13,4%, HCTR11 −13,4%, TORD11 −9,7%". "4 · taxa do fundo (aula 5.3)". "5 · juros caindo: CDI −1 ponto → renda de CRI CDI+ −~1 ponto, CDI líquido −0,85 → prêmio −~0,15". "6 · imposto novo em discussão (PL 6.155/2026) [não verificado]". Rodapé: "InfoMoney, 29/03/2023; estudo `10`, 15/12/2026 · casos de estudo".

**NARRAÇÃO:**
O prêmio não é lucro extra. É pagamento por riscos que a régua não tem. Seis deles.
Um: o **crédito**. Num fundo de papel, quem paga é o devedor do CRI. Devedor mais arriscado paga mais. No mesmo gestor, em dezembro de 2026, os créditos de primeira linha pagavam perto de CDI mais dois por cento, e os mais arriscados, perto de CDI mais quatro e meio a cinco. Taxa alta é preço de risco, como na aula de CDB.
Dois: a **oscilação da cota**. A régua não balança; o fundo, sim. No pior mês desde 2021, o fundo do curso caiu vinte e dois por cento. Outro fundo de papel de grande gestora caiu vinte e sete.
Três: o **calote**. Em vinte e nove de março de 2023, fundos de papel avisaram que CRIs de uma securitizadora, ligados ao grupo de parques Gramado Parks, não tinham sido pagos. No mesmo dia, um deles caiu dezoito por cento; outros dois, treze.
Quatro: a **taxa** do fundo, que sai do patrimônio antes da distribuição.
Cinco: os **juros caindo**. Se o CDI cai um ponto, a renda de um CRI atrelado ao CDI cai perto de um ponto. Mas o CDI líquido cai só zero vírgula oitenta e cinco, porque ele já perdia o imposto. Resultado: o prêmio encolhe uns zero vírgula quinze ponto a cada ponto de corte.
Seis: o **imposto**. Em dezembro de 2026, havia um projeto de lei que poderia tributar parte da renda de títulos novos dentro dos fundos. O texto final não tinha sido conferido, então fica como risco em aberto.

#### A4 — Anos para recuperar uma queda

**TELA:** a fórmula "anos para recuperar ≈ queda ÷ prêmio" com o selo "[análise]: regra prática". Exemplo: "queda de 10%, prêmio de 1,5 ponto → 10 ÷ 1,5 ≈ 6,7 anos". Uma linha do tempo com sete anos, a cota caindo no ano zero e a "sobra" de 1,5 ponto por ano enchendo o buraco. Embaixo: "aproximação: ignora juros compostos e a volta da cota quando os juros caem; e lembre (aula 1.2 A4): depois de cair 10%, é preciso subir 11,1% para voltar".

**NARRAÇÃO:**
Uma conta simples dá tamanho ao risco. Suponha que a cota caia dez por cento e não volte. Quanto tempo o prêmio leva para pagar esse prejuízo?
Se o fundo paga um vírgula cinco ponto acima da régua, cada ano devolve um vírgula cinco ponto. Dez divididos por um vírgula cinco: perto de **seis vírgula sete anos** recebendo a mais só para empatar com quem ficou na renda fixa.
É uma regra prática, raciocínio nosso. Ela ignora os juros compostos e ignora que a cota pode voltar quando os juros caem. E lembre da aula de variação percentual: depois de uma queda de dez por cento, a volta precisa ser de onze vírgula um.
Mas a ideia vale: com prêmio pequeno, uma queda moderada leva anos para ser paga. Com a queda de vinte e dois por cento do fundo do curso e um prêmio de um vírgula oito, seriam mais de doze anos.

#### A5 — As faixas do mercado, e as crenças erradas

**TELA:** uma tabela "retrato de 15/12/2026 [análise], não é regra": "high grade CDI: +0,9 a +1,4" · "high grade ou misto IPCA: +1 a +3,3" · "high yield de gestora grande: +2,5 a +3,5" · "high yield independente, cota com desconto forte: +4 a +7,6 · o mercado está cobrando o risco de crédito, não dando barganha". Ao lado, a série de 2023 a 2026 de 15 fundos de papel: "mediana +1,36 · 90% das vezes abaixo de +2,72 · máximo +3,66 (jan/2025)". Um selo amarelo: "qual prêmio exigir: decisão sua; a aula não escolhe". Depois, três frases que ganham ✗: "prêmio alto = barganha", "isento, então compara com o CDI bruto", "o prêmio é garantido".

**NARRAÇÃO:**
Quanto o mercado estava pagando? Um estudo do curso, com dezesseis fundos de papel em quinze de dezembro de 2026, achou faixas que ajudam a calibrar o olho. Fundos de crédito de primeira linha atrelados ao CDI pagavam de zero vírgula nove a um vírgula quatro ponto de prêmio. Fundos mistos ou de IPCA, de um a três vírgula três. Fundos de crédito mais arriscado de gestoras grandes, de dois e meio a três e meio. E fundos de crédito arriscado com a cota muito abaixo do patrimônio chegavam a sete vírgula seis.
Na série de 2023 a 2026, a mediana do prêmio foi um vírgula trinta e seis ponto, e só em uma de cada dez vezes passou de dois vírgula setenta e dois. Dezembro de 2026 estava perto do topo.
Isso é retrato, não regra. Qual prêmio **você** exige é decisão sua, e o curso mostra as opções sem escolher por você.
Agora, as crenças erradas.
"Prêmio alto é barganha." Os prêmios de seis e sete pontos estavam nos fundos de crédito mais arriscado. O mercado estava cobrando o risco de calote, não dando presente.
"O fundo é isento, então eu comparo com o CDI bruto." Isento compara com líquido.
"O prêmio é garantido." O prêmio de hoje depende do provento de amanhã e do preço de amanhã. Nenhum dos dois é combinado.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: calcular o prêmio. Depois, o aprofundamento: os pares certos e o tamanho do risco.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um FII paga R$ 0,095 por mês e a cota está a R$ 8,53. O CDI está em 13,65% ao ano. Calcule o prêmio sobre o CDI líquido, na soma simples, e diga a conta que usou." A resposta aparece. Marcas: "DY simples 13,4% ✓"; "CDI líquido 11,60% ✓"; "prêmio contra o CDI bruto, −0,3 ✗"; "DY composto contra uma régua simples sem avisar ✗". Lista "confira": "1 · líquido com líquido", "2 · a conta declarada", "3 · refaça a divisão".

**NARRAÇÃO:**
Dê à IA o provento, o preço e o CDI, e peça o prêmio na soma simples, dizendo a conta usada. Confira três coisas. A régua tem de ser a líquida: um erro comum é subtrair o CDI bruto e concluir que o fundo paga menos que a renda fixa. A conta tem de ser a que você pediu: assistentes costumam anualizar de forma composta sem avisar. E refaça a divisão: um real e catorze sobre oito e cinquenta e três.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Este fundo pagou R$ 1,02 nos últimos 12 meses e a cota está a R$ 7,90. O CDI dos últimos 12 meses foi 14,10% e o de hoje é 13,65%. Calcule o prêmio olhando para trás." Confira: "12,9% − 11,98% ≈ +0,9 ✓; usou 11,60% (CDI de hoje) ✗". "2 · Com esse prêmio, quantos anos para recuperar uma queda de 8%?" Confira: "8 ÷ 0,9 ≈ 9 anos, como aproximação ✓; 'prêmio garantido, recupera com certeza' ✗; esquece que é regra prática ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, o par certo. Dê à IA os rendimentos dos últimos doze meses e os dois CDIs, o do ano e o de hoje, e peça o prêmio olhando para trás. Confira se ela usou o CDI líquido dos doze meses. O erro típico é misturar o passado do fundo com a régua de hoje.
Segundo, o tamanho do risco. Peça os anos para recuperar uma queda. A resposta certa divide a queda pelo prêmio e diz que é uma aproximação. Desconfie de qualquer frase que trate o prêmio como garantido.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: de trás para a frente, o preço justo".

**NARRAÇÃO:**
Resumindo: prêmio é o dividend yield menos o CDI líquido, sempre na mesma conta e dizendo qual. Ele paga crédito, oscilação, taxa e juros caindo, e quanto exigir é decisão sua.
Na próxima aula, a mesma conta de trás para a frente: você escolhe o prêmio que exige e descobre até que preço vale pagar pela cota.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Um fundo paga R$ 0,11 por mês e a cota está a R$ 10,40. Com o CDI a 13,65%, qual o prêmio na soma simples? Um amigo diz que, pela conta composta, o prêmio é maior. Ele está certo, e o que você responde? *(→ §2, §3, A1)*
2. Um site mostra um FII "rendendo 1,5 ponto abaixo do CDI". Você descobre que ele comparou o DY isento com o CDI bruto. O que muda na leitura? *(→ §2, A2)*
3. Dois fundos de papel: um de crédito de primeira linha com prêmio de +1,2 ponto; outro, com a cota a 0,70 do patrimônio, com prêmio de +6,5. Qual é a "barganha"? *(→ A3, A5)*

<details><summary>Respostas</summary>

1. 12 × 0,11 = 1,32; 1,32 ÷ 10,40 = 12,7%; prêmio ≈ 12,7 − 11,6 = +1,1 ponto (simples). O composto dá mais (≈ 13,5%, prêmio ≈ +1,9), mas não é "mais prêmio": é outra conta. Compare sempre na mesma conta e diga qual usou. (§2, §3, A1)
2. A comparação está errada: renda isenta se compara com a régua líquida (11,60%). O DY é 13,65 − 1,5 = 12,15%; contra o CDI líquido de 11,60%, o prêmio é de **+0,55 ponto**: positivo, embora pequeno. Refaça a conta antes de concluir. (§2, A2)
3. Nenhum dos dois é "barganha" pela conta. O prêmio de +6,5 com a cota muito abaixo do patrimônio é o mercado cobrando risco de crédito; o +1,2 é a faixa de crédito de primeira linha. A escolha depende de quanto prêmio você exige por cada risco. (A3, A5)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo imobiliário de papel (caso de estudo, não recomendação) e ache os avisos de rendimento dos últimos 12 meses no Fundos.NET (aula 6.6 A4; aula 7.2 A1).
2. Calcule o DY de 12 meses e o DY projetado, na soma simples, com o preço de hoje (aula 7.2 A2, A4).
3. Ache o CDI de hoje e o acumulado em 12 meses no Banco Central (aula 3.8 A5) e calcule os dois CDIs líquidos (§2; aula 3.10 A1).
4. Calcule o prêmio pelos dois pares certos (A1) e escreva ao lado a conta, o preço e a régua (§5).
5. Com o menor dos dois prêmios, calcule os anos para recuperar uma queda de 10% (A4) e diga, em uma frase, em que faixa da tabela de dezembro de 2026 o fundo caiu e o que isso diz sobre o risco (A5).

## Frase-resumo

> **Prêmio é o dividend yield menos o CDI líquido, sempre na mesma conta e dizendo qual. Ele paga crédito, oscilação, taxa e juros caindo; prêmio alto costuma ser risco cobrado, não presente.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Prêmio | DY do fundo − CDI líquido, em pontos percentuais, na mesma conta |
| CDI líquido | o CDI depois de 15% de imposto de renda: 13,65% × 0,85 = 11,60% (15/12/2026) |
| DY de 12 meses / DY projetado | soma dos 12 últimos rendimentos ÷ preço de hoje / último rendimento × 12 ÷ preço de hoje |
| Equivalente bruto (gross-up) | quanto uma aplicação tributada precisa pagar para deixar o mesmo que uma isenta: taxa isenta ÷ 0,85 |
| High grade / high yield | crédito de devedor de primeira linha, que paga menos / crédito mais arriscado, que paga mais |
| Securitizadora | empresa que transforma dívidas imobiliárias em CRIs e os vende aos investidores |
| Anos para recuperar | regra prática: queda ÷ prêmio |
| Faixa de prêmio | o que o mercado pagava num dia, por tipo de fundo; retrato, não regra |
