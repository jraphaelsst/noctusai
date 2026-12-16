# Aula 17.6 — Risco sistemático × específico e o CAPM de novo

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~10,2 min de narração (≈ 1.784 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno separa o risco de um ativo em **sistemático** (o de mercado, que atinge todos: juros, recessão, eleição, câmbio) e **específico** (o do próprio ativo: o inquilino que sai, o devedor que atrasa, a fábrica que para); mostra com a conta que a diversificação derruba o específico e deixa um **piso** que não some; calcula o **beta da carteira** como média ponderada dos betas; explica, com o CAPM da aula 12.6, por que o mercado só paga prêmio pelo risco sistemático; e diz qual é o risco que sobra numa carteira só de fundos imobiliários. |
| Pré-requisito | Aula 17.5 (correlação e o risco de dois ativos → aula 17.5 A1, A2); aula 12.6 (CAPM e beta → aula 12.6 A1, A3); aula 2.6 (risco de mercado e de concentração → aula 2.6 A1, A4); aula 2.7 (desvio padrão → aula 2.7 A1); aula 6.4 (os juros movem todo o tijolo → aula 6.4 A2); aula 6.11 (o IFIX → aula 6.11 A3, A4); aula 8.3 (concentração dentro de um fundo → aula 8.3 A1) |
| Fontes (internas, não narradas) | GRADE, linha 17.6 ("separar o risco que a diversificação tira do que fica"; C-Pro I 4; era a v0 15.4) · `07` §7 ("FIIs de papel do mesmo gestor e indexador são **um** fator, não vários") · aula 12.6 (rf em reais 10,68%; prêmio do Brasil 7,30%, Damodaran jul/2026; beta da WEG 0,41 contra o BOVA11; a frase "o CAPM só cobra pelo risco que a diversificação não tira (módulo 17)" em A1) · **B3, COTAHIST 2025 e 2026**, https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP (lidos 2026-12-16): fechamentos do último pregão de cada mês, 31/01/2025 a 30/11/2026, de MXRF11, KNCR11, KNIP11, HGLG11, XPML11, XFIX11 e BOVA11 (22 retornos mensais de **preço**) · contas nossas **[análise]** (script `m17/f2calc.py`): desvio padrão anual de cada FII (MXRF11 6,10% · KNCR11 3,30% · KNIP11 7,85% · HGLG11 7,50% · XPML11 11,03%; média 7,16%); carteira com 20% em cada, rebalanceada todo mês: 4,94%; XFIX11 7,12%; correlação da carteira com o XFIX11 0,89 (R² 0,80); R² de cada fundo com o XFIX11: 0,19 a 0,59; betas contra o XFIX11 0,39 · 0,20 · 0,85 · 0,51 · 1,15 (média 0,62 = beta da carteira 0,62); betas contra o BOVA11 0,02 a 0,28; out/2026: quatro dos cinco caíram junto com o XFIX11 (−2,57%) · fórmula da carteira de n ativos iguais (σ²/n + (1 − 1/n) × covariância média) e a tabela de σ = 30%, ρ = 0,3: **[exemplo]**, conta nossa a partir da fórmula de dois ativos da aula 17.5 · 26/10/2026: IFIX −5,68%, todos os 97 fundos em queda (aula 6.11, caderno C-M6 §5.1) · **Econlib, "Harry Markowitz"** (Concise Encyclopedia of Economics), https://www.econlib.org/library/Enc/bios/Markowitz.html (lido 2026-12-16): Markowitz dividiu o Nobel de Economia de 1990 com William F. Sharpe e Merton H. Miller "for their pioneering work in the theory of financial economics" · Da prática: **[análise]** |
| Caso real | Cinco FIIs conhecidos do curso (MXRF11, KNCR11, KNIP11, HGLG11, XPML11), de fevereiro de 2025 a novembro de 2026, retorno de preço (casos de estudo, não recomendação): a volatilidade média de cada um era de 7,2% ao ano; juntos, 20% em cada, a carteira oscilou 4,9%. O risco caiu um terço. Mas 80% do sobe-e-desce da carteira passou a acompanhar o XFIX11, o ETF do IFIX: o que sobrou foi o risco do mercado de fundos imobiliários, que nenhum fundo a mais tira. Em outubro de 2026, quatro dos cinco caíram junto com o índice. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão, escrita do zero (era a v0 15.4; GRADE: "a escrever"). **Promessas cumpridas:** aula 2.6 (risco sistemático × específico, "só menção" → aqui §2, A1, A4); aula 12.6 A1 ("o CAPM só cobra pelo risco que a diversificação não tira (módulo 17)" → A3; "a conta de carteira por trás disso é assunto do módulo dezessete" → A1, A2); README do módulo 12 (correlação explicada na hora na 12.6 → aqui usada para o piso do risco, A1). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]); plano do módulo (dados de 22 meses, retorno de preço, como série de ensino). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** uma pilha de vinte cartões de ativos, um sobre o outro. Um termômetro de risco ao lado desce a cada cartão novo… e para num ponto, sem chegar ao zero. Um ponto de interrogação sobre o piso.

**NARRAÇÃO:**
Você juntou vinte investimentos diferentes. O risco caiu. Mas não chegou a zero, e não chega nem com cem.
Por quê? Porque existem dois tipos de risco, e a diversificação só mata um deles. Nesta aula, qual risco sai, qual fica, e por que o mercado só paga por um deles.

### 2. O conceito: o risco que sai e o risco que fica (≈ 2 min)

**TELA:** um círculo "risco total de um ativo" dividido em duas fatias. Fatia cinza: "**risco específico** (ou diversificável): o que acontece só com este ativo · o inquilino que sai · o devedor que atrasa · a fábrica que para · o gestor que erra". Fatia vermelha: "**risco sistemático** (ou de mercado): o que atinge quase todos ao mesmo tempo · juros · recessão · eleição · câmbio". Embaixo, duas setas: "diversificar → a fatia cinza encolhe" · "a fatia vermelha fica". E uma linha: "o **beta** (aula 12.6) mede quanto do sistemático o ativo carrega".

**NARRAÇÃO:**
O risco de qualquer investimento tem duas partes.
A primeira é o **risco específico**: o que pode acontecer só com aquele ativo. O principal inquilino de um fundo vai embora. Um devedor de um título para de pagar. Uma fábrica pega fogo. Um gestor erra. É o risco de concentração que você viu na aula dois seis, olhado por dentro de cada ativo.
A segunda é o **risco sistemático**, também chamado de risco de mercado: o que atinge quase todos ao mesmo tempo. Os juros sobem. A economia entra em recessão. Uma eleição assusta. O câmbio dispara.
A diferença importa porque elas reagem de jeito diferente à diversificação. O risco específico de um ativo não tem nada a ver com o de outro: o inquilino de um galpão não sabe nada do devedor de um título. Quando você junta muitos, os azares de um são compensados pela sorte de outro, e a fatia específica encolhe. Já o sistemático pega todos na mesma direção. Juntar mais ativos que caem juntos não compensa nada.
Por isso o risco de uma carteira bem diversificada tem um **piso**: o risco do mercado. E a medida de quanto desse risco de mercado cada ativo carrega você já conhece da aula doze seis: é o **beta**.

### 3. Exemplo real: cinco fundos, um terço a menos de risco, e um piso (≈ 1 min 45 s)

**TELA:** cinco barras, a volatilidade anual de cada fundo, de fevereiro de 2025 a novembro de 2026, retorno de preço: "MXRF11 6,1% · KNCR11 3,3% · KNIP11 7,9% · HGLG11 7,5% · XPML11 11,0% · média 7,2%". Uma sexta barra, mais baixa: "carteira com 20% em cada, rebalanceada todo mês: 4,9%". Uma sétima: "XFIX11 (ETF do IFIX): 7,1%". Um cartão: "correlação da carteira com o XFIX11: 0,89 → 80% do sobe-e-desce da carteira acompanha o mercado de FII (0,89² ≈ 0,80)". Outro: "cada fundo sozinho: de 19% a 59%". Embaixo, outubro de 2026: "XFIX11 −2,6% · MXRF11 −3,2% · KNCR11 −1,3% · KNIP11 −4,1% · XPML11 −2,9% · HGLG11 +1,1%". Rodapé: "B3, COTAHIST 2025–2026; contas nossas [análise] · retorno de preço, 22 meses · casos de estudo, não recomendação".

**NARRAÇÃO:**
Vamos medir com dados de verdade. Cinco fundos imobiliários que você conhece do curso, de fevereiro de dois mil e vinte e cinco a novembro de dois mil e vinte e seis, só com a variação do preço.
Sozinhos, eles oscilaram, em média, sete vírgula dois por cento ao ano. Juntos, vinte por cento em cada, a carteira oscilou quatro vírgula nove. O risco caiu um terço, só por juntar.
Agora o outro lado. Compare essa carteira com o XFIX11, um fundo de índice que copia o IFIX, o termômetro dos fundos imobiliários da aula seis onze. A correlação entre os dois foi de zero vírgula oito nove. Elevando ao quadrado, uns oitenta por cento do sobe-e-desce da carteira acompanharam o mercado de fundos imobiliários. Com cada fundo sozinho, essa parte ia de dezenove a cinquenta e nove por cento: o resto era a vida própria de cada um.
Ou seja: juntar os cinco tirou boa parte da vida própria. O que ficou foi, quase todo, o mercado.
Outubro de dois mil e vinte e seis mostra isso. O índice caiu dois vírgula seis por cento. Quatro dos cinco caíram junto. Nenhum azar específico explica quatro quedas no mesmo mês. É o risco que fica.
Uma ressalva: são só vinte e dois meses, e só preço, sem os rendimentos. Serve para ver o mecanismo, não para prever o próximo ano.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "diversificar: menos risco específico · nenhum azar sozinho derruba a carteira". Do outro: "mas um grande acerto também pesa pouco · mais ativos para acompanhar · mais custos". Embaixo: "o sistemático não sai com mais do mesmo".

**NARRAÇÃO:**
O que você abre mão. Diversificar tira o peso de cada azar, mas também o peso de cada acerto: se um fundo dobrar, ele é só uma parte da carteira. Cada ativo novo é mais um relatório para ler e, às vezes, mais custo. E o risco sistemático não sai com mais do mesmo. Para mexer nele, é preciso misturar coisas que reagem diferente, o assunto das próximas aulas.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "antes de comprar o próximo ativo, pergunte: que risco novo ele traz? Se a resposta for 'o mesmo de sempre', ele não diversifica".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de comprar o próximo ativo, pergunte que risco **novo** ele traz. Se a resposta for "o mesmo dos outros", ele aumenta a carteira, mas não diversifica.

### 6. Aprofundando (≈ 6 min 30 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · quanto risco sai a cada ativo a mais", "A2 · o beta da carteira", "A3 · o CAPM de novo: por que o específico não é pago", "A4 · em FII: o risco que fica", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o risco específico sai com a diversificação; o sistemático fica. Agora, cinco partes: a conta de quanto risco sai a cada ativo a mais, o beta de uma carteira, o CAPM revisitado, o risco que sobra numa carteira de fundos imobiliários, e as crenças erradas.

#### A1 — Quanto risco sai a cada ativo a mais

**TELA:** a fórmula da aula 17.5 estendida, marcada "[exemplo]": "n ativos, pesos iguais, mesma volatilidade σ, mesma correlação ρ entre todos: variância da carteira = σ²/n + (1 − 1/n) × ρ × σ²". Os números: "σ = 30% · ρ = 0,3". Uma tabela: "1 ativo: 30,0% · 2: 24,2% · 5: 19,9% · 10: 18,3% · 20: 17,4% · 50: 16,8% · infinitos: 16,4%". Um gráfico: a curva que despenca e depois deita. Uma linha tracejada no fim: "piso = √(ρ × σ²) = √(0,3 × 0,09) = 16,4% → o risco sistemático". Um cartão: "com ρ = 0 o piso seria zero; com ρ = 1, não sai nada".

**NARRAÇÃO:**
Quanto risco sai a cada ativo a mais? A conta vem da fórmula de dois ativos da aula dezessete cinco, estendida para muitos.
Imagine ativos inventados, todos com volatilidade de trinta por cento ao ano, e todos com correlação de zero vírgula três entre si. Com pesos iguais, a variância da carteira tem duas partes: a volatilidade ao quadrado dividida pelo número de ativos, mais a correlação vezes a volatilidade ao quadrado, vezes um menos um sobre n.
A primeira parte é o específico: ela é dividida por n e some quando n cresce. A segunda é o sistemático: ela quase não muda.
Os números. Um ativo: trinta por cento. Dois: vinte e quatro. Cinco: perto de vinte. Dez: dezoito. Vinte: dezessete e pouco. Cinquenta: dezesseis vírgula oito. E, com infinitos ativos, o risco para em dezesseis vírgula quatro: a raiz de zero vírgula três vezes zero vírgula zero nove.
Repare na forma da curva. Os primeiros ativos tiram muito risco; do décimo em diante, quase nada. E o piso depende só da correlação. Se ela fosse zero, o piso seria zero. Se fosse um, nada sairia. Na vida real, os ativos de um mesmo mercado têm correlação positiva, e o piso existe.

#### A2 — O beta da carteira

**TELA:** uma tabela "beta contra o XFIX11, fev/2025–nov/2026 [análise]": "MXRF11 0,39 · KNCR11 0,20 · KNIP11 0,85 · HGLG11 0,51 · XPML11 1,15". A conta: "beta da carteira = 0,2 × 0,39 + 0,2 × 0,20 + 0,2 × 0,85 + 0,2 × 0,51 + 0,2 × 1,15 = 0,62". Ao lado, a mesma carteira medida direto: "beta medido da carteira = 0,62 ✓". Embaixo, outra tabela: "beta contra o BOVA11: de 0,02 a 0,28". Uma etiqueta: "beta é sempre contra um mercado: diga qual". Lembrete: "WEG: β 0,41 contra o BOVA11 (aula 12.6 A3)".

**NARRAÇÃO:**
Na aula doze seis, você calculou o beta de uma ação: quanto ela balança quando o mercado balança. O beta de uma carteira é mais simples ainda: é a média dos betas, ponderada pelos pesos.
Com os cinco fundos, medindo contra o XFIX11: zero vírgula três nove, zero vírgula dois, zero vírgula oito cinco, zero vírgula cinco um e um vírgula um cinco. Com vinte por cento em cada, a média dá zero vírgula seis dois. E, se você medir o beta da carteira direto, com os retornos dela, sai o mesmo zero vírgula seis dois. A conta confere.
O que isso diz? Que, para cada um por cento que o mercado de fundos imobiliários subiu ou caiu no período, a carteira tendeu a andar uns zero vírgula seis.
Um cuidado importante: o beta é sempre contra **um** mercado, e você precisa dizer qual. Medidos contra o BOVA11, o fundo do Ibovespa, os betas desses mesmos fundos ficam entre zero vírgula zero dois e zero vírgula dois oito. Eles quase não seguem a bolsa de ações. Seguem o mercado deles.

#### A3 — O CAPM de novo: por que o específico não é pago

**TELA:** a fórmula da aula 12.6 A1: "retorno exigido = taxa livre + β × prêmio". Os números da aula 12.6: "taxa livre em reais 10,68% · prêmio do Brasil 7,30%". Dois ativos inventados, marcados "[exemplo]", com a mesma volatilidade total de 30%: "Ativo P: β 0,4 (quase todo o risco é específico) → 10,68% + 0,4 × 7,30% = 13,6%" e "Ativo Q: β 1,2 (quase todo o risco é de mercado) → 10,68% + 1,2 × 7,30% = 19,4%". Uma frase no centro: "o mercado paga pelo risco que você não consegue tirar de graça". Embaixo: "Markowitz, Sharpe e Miller: Nobel de Economia de 1990 (Econlib)".

**NARRAÇÃO:**
Agora, o porquê de tudo isso para o CAPM.
O CAPM, da aula doze seis, diz que o retorno exigido de um ativo é a taxa livre de risco mais o beta vezes o prêmio. Com os números daquela aula: taxa livre em reais de dez vírgula seis oito por cento, prêmio do Brasil de sete vírgula três.
Repare que a fórmula não tem a volatilidade total. Tem só o beta. Veja dois ativos inventados, os dois com volatilidade de trinta por cento. O primeiro tem beta de zero vírgula quatro: quase todo o risco dele é específico. O retorno exigido dá treze vírgula seis por cento. O segundo tem beta de um vírgula dois: quase todo o risco é de mercado. Exigido: dezenove vírgula quatro.
Mesmo balanço total, seis pontos de diferença. Por quê? Porque o risco específico qualquer um tira de graça, juntando ativos, como você viu na parte um. Se um ativo pagasse um prêmio só pelo risco específico, todo mundo o compraria dentro de uma carteira diversificada, onde esse risco some, e o preço subiria até o prêmio desaparecer. O que sobra pago é o risco que ninguém consegue tirar.
A consequência prática é dura: quem concentra tudo num ativo carrega um risco pelo qual o mercado não paga. Esse raciocínio rendeu o Nobel de Economia de mil novecentos e noventa a Harry Markowitz, William Sharpe e Merton Miller.

#### A4 — Em FII: o risco que fica

**TELA:** dois quadros. "Específico em FII (sai com mais fundos de verdade diferentes): inquilino que sai · imóvel que vaga · devedor de CRI que atrasa (aula 8.3) · gestor que erra". "Sistemático do mercado de FII (fica numa carteira só de FII): juros e juro real (aula 6.4 A2) · o humor da bolsa · imposto sobre o setor". Um caso: "26/10/2026: IFIX −5,68%, os 97 fundos do índice em queda (aula 6.11)". Uma conta [análise]: "carteira de 5 FIIs: R² 0,80 com o XFIX11 → somar o 6º, o 7º, o 8º FII mexe pouco nesse número". Uma seta para fora do quadro: "para mexer no sistemático: outras classes que reagem diferente (aula 17.5; diversificar de verdade é a próxima-próxima aula)".

**NARRAÇÃO:**
E numa carteira só de fundos imobiliários? Separe os dois riscos.
O específico é o que você estudou no checklist: o inquilino que sai, o imóvel que vaga, o devedor de um título que atrasa, como na aula oito três, ou o gestor que erra. Esse sai quando você junta fundos realmente diferentes.
O sistemático do mercado de fundos imobiliários fica. São os juros, que, como você viu na aula seis quatro, mexem com todo o tijolo de uma vez. É o humor da bolsa. É uma mudança de imposto que atinja o setor inteiro. Vinte e seis de outubro de dois mil e vinte e seis é o retrato: o IFIX caiu cinco vírgula seis oito por cento, e todos os noventa e sete fundos do índice caíram.
Com a nossa carteira de cinco fundos, oitenta por cento do movimento já seguia o índice. Somar o sexto, o sétimo e o oitavo fundo mexe pouco nesse número. Para baixar o risco que sobra, é preciso misturar classes que reagem de outro jeito aos mesmos choques, como a renda fixa pós-fixada ou ativos ligados ao dólar. A conta disso é a da correlação, da aula dezessete cinco, e as dimensões de uma diversificação de verdade vêm logo adiante no módulo.

#### A5 — As crenças erradas

**TELA:** quatro frases com ✗. "'Com vinte ativos, eu não tenho mais risco'" → o piso de 16,4% do exemplo. "'Ativo mais arriscado sempre paga mais'" → só o risco sistemático é pago (P × Q). "'Beta baixo = investimento seguro'" → KNCR11 β 0,20 contra o XFIX11, e o específico continua lá; MXRF11, com β 0,39, teve a maior queda mensal de 22,4% desde 2021 (aula 8.8). "'Diversificar é perder dinheiro'" → diversificar tira um risco que não é pago.

**NARRAÇÃO:**
Quatro crenças erradas.
"Com vinte ativos, eu não tenho mais risco." Tem: o piso. No exemplo, dezesseis vírgula quatro por cento, mesmo com infinitos ativos.
"Ativo mais arriscado sempre paga mais." Só o risco de mercado tem prêmio. O risco específico, que você pode tirar diversificando, não é pago.
"Beta baixo quer dizer investimento seguro." O beta mede só a parte de mercado. Um ativo com beta baixo pode ter muito risco próprio. O fundo do curso, com beta de zero vírgula três nove contra o índice, já teve uma queda mensal de vinte e dois por cento, como você viu na aula oito oito.
"Diversificar é perder dinheiro." Diversificar tira justamente o risco pelo qual ninguém paga. O que você perde é a chance de um acerto concentrado, não o prêmio.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, separar os riscos de uma carteira. Depois, fazer as contas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Tenho 6 fundos imobiliários [lista com segmento e tipo]. Para cada um, liste dois riscos específicos e diga quais riscos de mercado todos compartilham. Não recomende compra nem venda". Confira: "separou os riscos do fundo dos riscos do mercado ✓"; "chamou 'juros' de risco específico de um fundo ✗"; "disse 'com 6 fundos o risco está diversificado' ✗".

**NARRAÇÃO:**
Dê à IA a lista dos seus fundos e peça dois riscos específicos de cada um, e os riscos de mercado que todos compartilham. Dois erros típicos: chamar os juros de risco de um fundo só, quando atingem todos; e concluir que seis fundos já são uma carteira diversificada. Confira se ela separou as duas fatias.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "[anexo: retornos mensais de 5 fundos e do XFIX11] Calcule o beta de cada fundo contra o XFIX11, o beta da carteira com pesos iguais pela média ponderada, e confira medindo o beta da carteira direto. Diga contra qual índice mediu". Confira: "média ponderada = beta medido ✓"; "mediu contra o Ibovespa sem avisar ✗"; "usou o desvio padrão no lugar do beta no CAPM ✗"; "somou os betas em vez de ponderar ✗".

**NARRAÇÃO:**
No aprofundamento, peça o beta de cada fundo contra o índice, o beta da carteira pela média ponderada, e a conferência medindo direto: os dois números têm de bater. Três erros para pegar: medir contra o Ibovespa sem dizer, pôr a volatilidade total no lugar do beta no CAPM, e somar os betas em vez de ponderar pelos pesos.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: fronteira eficiente e alocação estratégica".

**NARRAÇÃO:**
Resumindo: diversificar tira o risco específico, e o que fica é o risco de mercado, medido pelo beta; o mercado só paga prêmio por esse que fica.
Na próxima aula: se não dá para tirar todo o risco, que combinação dá o maior retorno para cada nível de risco? A fronteira eficiente.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Ativos inventados com volatilidade de 20% e correlação de 0,5 entre todos. Qual o risco da carteira com 4 ativos iguais, e qual o piso com infinitos? *(→ A1)*
2. Uma carteira tem 50% num fundo de beta 0,8 e 50% num de beta 0,3 (contra o mesmo índice). Qual o beta da carteira? Se o índice cair 10%, quanto ela tende a cair? *(→ A2)*
3. Dois ativos têm a mesma volatilidade; um tem beta 0,5 e o outro beta 1,5. Com taxa livre de 10% e prêmio de 6%, qual o retorno exigido de cada, e por que são diferentes? *(→ A3; aula 12.6 A1)*

<details><summary>Respostas</summary>

1. Variância = 0,04/4 + (1 − 1/4) × 0,5 × 0,04 = 0,01 + 0,015 = 0,025 → **≈ 15,8%**. Piso = √(0,5 × 0,04) = √0,02 ≈ **14,1%**. (A1)
2. 0,5 × 0,8 + 0,5 × 0,3 = **0,55**; com o índice −10%, a carteira tende a cair **≈ 5,5%** (tendência, não promessa: o específico ainda mexe). (A2)
3. 10% + 0,5 × 6% = **13%** e 10% + 1,5 × 6% = **19%**. O CAPM só paga o risco sistemático (o beta); o específico se tira de graça diversificando e não tem prêmio. (A3)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 40 min, fora do vídeo)

1. Escolha 4 fundos imobiliários (ou ações) e um índice de referência para eles (para FII, o XFIX11 ou o IFIX; para ações, o BOVA11). Baixe 12 a 24 fechamentos mensais no COTAHIST da B3, como na aula 12.6 A3.
2. Calcule a volatilidade anual de cada um e a da carteira com pesos iguais (aula 2.7 A2; aula 17.5 A2). Quanto o risco caiu? (§3)
3. Calcule o beta de cada um contra o índice e o beta da carteira pela média ponderada; confira medindo direto (A2).
4. Responda por escrito: que parte do risco da sua carteira é do mercado (R² = correlação²), e que classe de ativo poderia baixar o que sobra (A4)?

## Frase-resumo

> **Diversificar tira o risco específico; o que fica é o risco de mercado, medido pelo beta — e o mercado só paga prêmio por esse que fica.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Risco específico (diversificável) | o que pode acontecer só com aquele ativo (inquilino, devedor, fábrica, gestor); some quando se juntam muitos ativos diferentes |
| Risco sistemático (de mercado) | o que atinge quase todos ao mesmo tempo (juros, recessão, eleição, câmbio); não sai com mais ativos do mesmo mercado |
| Piso do risco | o risco que sobra numa carteira com muitos ativos; depende da correlação entre eles |
| Beta da carteira | média dos betas dos ativos, ponderada pelos pesos; sempre contra um índice dito |
| R² | correlação ao quadrado: a parte do sobe-e-desce de um ativo que acompanha o índice |
| CAPM (de novo) | retorno exigido = taxa livre + beta × prêmio: só o risco sistemático é pago |
