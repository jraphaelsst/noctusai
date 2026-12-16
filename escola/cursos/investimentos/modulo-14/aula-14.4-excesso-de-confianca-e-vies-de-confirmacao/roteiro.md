# Aula 14.4 — Excesso de confiança e viés de confirmação

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 14 · Comportamento e vieses |
| Duração-alvo | ~8,1 min de narração (≈ 1.418 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica o **excesso de confiança** (superestimar o que sabe, o próprio controle e a própria habilidade; atribuir o acerto a si e o erro ao azar) e o **viés de confirmação** (procurar, lembrar e interpretar só o que confirma o que já pensa), e como um alimenta o outro; reconhece os sinais na própria tese (ler só quem concorda, reinterpretar o fato ruim, trocar a razão de ter); calcula o custo de operar demais com o estudo de Barber e Odean; faz um **teste de calibração**; e usa as defesas já aprendidas (campo "quem discordou", visão diferente, critérios escritos, régua como comparação do próprio resultado), mais a busca ativa pelo argumento contrário. |
| Pré-requisito | Aula 14.1 (viés; erro de cálculo × erro de emoção → aula 14.1 A1) e aula 9.4 (critérios escritos antes; diário com "quem discordou" → aula 9.4 A3, A4); usa o desvio da tese (→ aula 9.1 A3), a visão diferente e os riscos (→ aula 9.2 A4), fato × opinião (→ aula 9.6 §2), os custos de operar (→ aula 4.6 A5), a armadilha do day trade no imposto (→ aula 6.10 A3) e a régua (→ aula 3.10 A3) |
| Fontes (internas, não narradas) | GRADE v1, linha 14.4 ("reconhecer a busca só pelo que confirma a tese"; CFA L1; a escrever · `07` §5) · `07-tese-de-investimento.md` §5 (desvio da tese [análise]; diário: "a good outcome doesn't mean you made a good decision", Annie Duke, Wharton 2020, via `07`) · **CVM, Série CVM Comportamental, vol. 1, *Vieses do Investidor* (2015)**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/cvm-comportamental/volume-1-vieses-do-investidor.pdf (lido 2026-12-16): cap. 4, Viés de Confirmação ("interpretarem informações de forma a confirmar suas próprias convicções"; "ignorar informações que contradigam suas crenças"; o consumidor satisfeito que dá mais peso às opiniões favoráveis sobre a empresa; dicas: comparar fontes, discutir com quem pensa diferente); cap. 6, Autoconfiança Excessiva (superestimar conhecimento e contribuição; "atribuindo seus eventuais erros a fatores externos"; "relação estreita com o viés de Confirmação"; a confiança "depende mais da narrativa… do que da quantidade e qualidade desses dados"; o sucesso em mercado em alta subestimando o acaso; estudo de 2006 com 300 gestores, 74% acima da média, **[não verificado na primária]**; mais negociações → mais custos → retorno menor; dicas: questionar a própria competência, "registre, sempre com a data, as situações em que tomou decisões erradas", calcular custos de transação) · **CVM, *Perfil e Comportamento dos Investidores 2024* (fev/2025)**, https://www.gov.br/investidor/pt-br/educacional/publicacoes-educacionais/pesquisas/relatorio-perfil-e-comportamento-do-investidor-2024.pdf (lido 2026-12-16): autoconfiança excessiva em 41,84% da amostra em 2024, contra 36,18% em 2022; *hot hand fallacy* 49,07% (p. 60–61, 67) · **Brad Barber e Terrance Odean, "Trading Is Hazardous to Your Wealth", *The Journal of Finance* 55(2), abr/2000, p. 773–806**, https://faculty.haas.berkeley.edu/odean/papers%20current%20versions/individual_investor_performance_final.pdf (lido 2026-12-15): 66.465 domicílios, corretora de desconto, 1991–1996; os que mais operam, 11,4% ao ano × mercado 17,9%; domicílio médio 16,4% líquido e giro de 75% ao ano (resumo, p. 773); quase nenhuma diferença no retorno bruto entre os que operam muito (giro mensal acima de 8,8%) e os que operam pouco; líquido, 11,4% × 18,5% (p. 774); "Overconfidence can explain high trading levels and the resulting poor performance" · **Fernando Chague, Rodrigo De-Losso e Bruno Giovannetti, "Day trading for a living?", FGV EESP, Textos para Discussão 525, fev/2020**, https://econpapers.repec.org/paper/fgveesptd/525.htm (resumo lido 2026-12-16): todas as pessoas físicas que começaram a fazer day trade no mercado futuro de ações brasileiro entre 2013 e 2015 e persistiram por pelo menos 300 dias; "97% of them lost money, only 0.4% earned more than a bank teller (US$54 per day)"; "We find no evidence of learning by day trading" · o teste de calibração (intervalos de 90%) e a conta de dez anos: **[exemplo]** e conta nossa; o estudo clássico de calibração não foi aberto e não é citado · Da prática: **[análise]** |
| Caso real | Dois estudos. Barber e Odean (2000): 66.465 famílias americanas de 1991 a 1996; antes dos custos, quem operava muito e quem operava pouco ganhava quase o mesmo; depois dos custos, quem mais operava ganhou 11,4% ao ano, contra 18,5% de quem operava pouco e 17,9% do mercado. E o day trade no Brasil (Chague, De-Losso e Giovannetti, FGV, 2020): de quem começou entre 2013 e 2015 e insistiu por 300 dias ou mais, 97% perderam dinheiro, e os autores não encontraram sinal de aprendizado. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão, escrita do zero (GRADE: "a escrever · `07` §5"); de `07` §5 vêm o desvio da tese e o diário (aqui como defesa contra a confirmação). **Decisões aplicadas por recomendação (dono avalia):** GRADE D6 (Com a IA), D7 (Da prática [análise]). Concentração e diversificação da carteira são estratégia: só menção (módulo de estratégias). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 15 s)

**TELA:** uma pilha de dez textos sobre o mesmo fundo: nove com 👍 e um com 👎. Uma barra de confiança sobe a cada texto lido: "60% … 75% … 90%". Uma pergunta: "você está mais certo, ou só mais confiante?".

**NARRAÇÃO:**
Você leu dez textos sobre o fundo que quer comprar. Nove elogiam; um critica. A sua confiança subiu de sessenta para noventa por cento.
Pergunta: você está mais certo, ou só mais confiante? E mais uma: quem escolheu esses dez textos?

### 2. O conceito: o que eu sei, e o que eu procuro (≈ 55 s)

**TELA:** dois cartões ligados por setas circulares. "**Excesso de confiança**: superestimar o que sabe, o próprio controle e a própria habilidade · acerto = mérito meu · erro = azar". "**Viés de confirmação**: procurar, lembrar e interpretar só o que confirma o que já penso". As setas: "confirmação → mais confiança → menos procura do contrário → mais confirmação". Embaixo, três efeitos na prática: "operar demais" · "ignorar o sinal da própria tese" · "trocar a razão de ter (desvio da tese, aula 9.1)". Rodapé: "CVM, *Vieses do Investidor*, 2015, cap. 4 e 6".

**NARRAÇÃO:**
Dois vieses que andam juntos.
O **excesso de confiança** é superestimar o que você sabe, o quanto controla e o quanto é bom nisso. Um sinal clássico: quando dá certo, foi mérito; quando dá errado, foi azar, ou o mercado.
O **viés de confirmação** é procurar, lembrar e interpretar só o que confirma o que você já pensa. Não é mentir para si; é a cabeça escolhendo, sem você perceber, o que entra.
A cartilha da CVM diz que um tem relação estreita com o outro, e é fácil ver por quê. Você procura o que confirma, encontra, fica mais confiante, e procura ainda menos o contrário. O círculo se fecha.
Na prática, isso aparece de três jeitos. Operar demais, porque você acha que sabe a hora certa. Ignorar o sinal da sua própria tese, porque a notícia ruim "não é bem assim". E o desvio da tese da aula nove um: a razão original falha, e você encontra outra, rapidinho, para continuar com o ativo.

### 3. Exemplo real: quem opera mais, e o day trade no Brasil (≈ 55 s)

**TELA:** o estudo de Barber e Odean (*The Journal of Finance*, abr/2000): "66.465 famílias · uma corretora americana · 1991 a 1996". Duas barras "antes dos custos": "operam muito ≈ operam pouco". Três barras "depois dos custos, ao ano": "operam muito: 11,4%" · "operam pouco: 18,5%" · "mercado: 17,9%". Depois, o estudo brasileiro (Chague, De-Losso e Giovannetti, FGV, 2020): "quem começou no day trade no mercado futuro de ações entre 2013 e 2015 e insistiu por 300 dias ou mais: 97% perderam dinheiro · só 0,4% ganharam mais que um bancário (US$ 54 por dia) · sem sinal de aprendizado". Rodapé: "casos de estudo".

**NARRAÇÃO:**
Dois estudos. O primeiro, de Brad Barber e Terrance Odean, publicado em 2000, acompanhou mais de sessenta e seis mil famílias americanas de 1991 a 1996.
Antes dos custos, quem comprava e vendia muito e quem quase não mexia ganhavam praticamente o mesmo. Depois dos custos, a diferença apareceu: quem mais operava ganhou onze vírgula quatro por cento ao ano; quem operava pouco, dezoito e meio; o mercado, dezessete vírgula nove. Os autores concluem que o excesso de confiança explica tanta operação, e o resultado pior.
O segundo é brasileiro, de pesquisadores da FGV. Eles olharam todas as pessoas que começaram a fazer day trade no mercado futuro de ações entre 2013 e 2015 e insistiram por pelo menos trezentos dias. Noventa e sete por cento perderam dinheiro. Só zero vírgula quatro por cento ganharam mais do que o salário de um caixa de banco. E os autores não encontraram sinal de aprendizado: insistir não melhorou o resultado.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma balança. "Procurar o contrário: tempo, desconforto, às vezes desistir de uma ideia de que você gostava" × "só confirmar: a sensação boa de estar certo, até o dia em que não está".

**NARRAÇÃO:**
O que você abre mão. Procurar de propósito o argumento contrário dá trabalho e incomoda; às vezes, você desiste de uma ideia de que gostava. E um cuidado: confiança de menos também atrapalha, porque paralisa. O objetivo não é duvidar de tudo; é ter a confiança do tamanho do que você sabe.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de comprar, escreva o melhor argumento contra a sua tese, como se fosse defendê-lo. Se não conseguir escrever, você ainda não entende o ativo".

**NARRAÇÃO:**
Um hábito, raciocínio nosso: antes de comprar, escreva o melhor argumento contra a sua tese, como se você tivesse que defendê-lo num debate. Se não conseguir escrever um bom, você ainda não entende o ativo o bastante para comprar.

### 6. Aprofundando (≈ 4 min 15 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta de operar demais", "A2 · o teste de calibração", "A3 · a confirmação dentro da tese", "A4 · mérito ou mercado?", "A5 · as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: os dois vieses, o círculo entre eles e os estudos. Agora, cinco partes: a conta de operar demais, um teste para medir a sua confiança, como a confirmação aparece dentro da tese, como separar mérito de mercado, e as crenças erradas.

#### A1 — A conta de operar demais

**TELA:** a conta em dez anos, com os números do estudo, "[conta nossa]": "R$ 10.000 a 18,5% ao ano por 10 anos: 10.000 × 1,185^10 ≈ R$ 54.600". "R$ 10.000 a 11,4% ao ano por 10 anos: 10.000 × 1,114^10 ≈ R$ 29.400". "Diferença: ≈ R$ 25.200, quase o valor investido duas vezes e meia". Depois, a versão brasileira, ligada às aulas anteriores: "cada operação: tarifas da B3, spread, corretagem (aula 4.6) · venda com lucro: imposto (módulos 6 e 11) · day trade: regras e imposto próprios (aula 6.10)". Uma nota: "a CVM recomenda calcular o impacto dos custos e ver se dá para operar menos".

**NARRAÇÃO:**
Veja o que sete pontos ao ano fazem em dez anos. Dez mil reais a dezoito e meio por cento ao ano viram cerca de cinquenta e quatro mil e seiscentos. A onze vírgula quatro, viram cerca de vinte e nove mil e quatrocentos. A diferença, cerca de vinte e cinco mil reais, é duas vezes e meia o que foi investido. E, lembre, antes dos custos os dois grupos ganhavam quase o mesmo.
No Brasil, cada operação tem os custos da aula quatro seis: tarifas da B3, spread e corretagem, quando houver. Cada venda com lucro pode pagar imposto. E o day trade tem regras e imposto próprios, como você viu na aula seis dez.
A cartilha da CVM sugere exatamente essa conta: calcular o impacto dos custos e perguntar se dá para operar menos. Quase sempre dá.

#### A2 — O teste de calibração

**TELA:** um teste, marcado "[exemplo]". "Para cada pergunta, dê um intervalo em que você tem 90% de certeza de que a resposta está: 1 · quanto a B3 cobra de tarifas numa compra de R$ 1.000? 2 · em que ano é a lei dos FIIs? 3 · quantas pessoas e empresas entraram no esquema de 10% ao mês julgado pela CVM em 2023? 4 · qual a Selic em dezembro de 2026? 5 · quantos anos o Nasdaq levou para voltar ao pico de 2000?". A regra: "com 90% de certeza, você deveria errar no máximo 1 em 10". "Se errou 4 de 5: seus intervalos são estreitos demais = confiança maior que o conhecimento". As respostas aparecem depois de o aluno responder, com a aula de onde vêm: "1 · R$ 0,30 (aula 4.6) · 2 · 1993 (aula 6.1) · 3 · pelo menos 8.976 (aula 4.8) · 4 · 13,75% ao ano (aula 4.8) · 5 · 15 anos e 1 mês (aula 14.2)". Fora do curso, toda pergunta de calibração precisa de resposta com fonte.

**NARRAÇÃO:**
Um teste rápido para medir a sua confiança, não o seu conhecimento. Para cada pergunta, você não chuta um número: dá um intervalo, de tanto a tanto, em que tem noventa por cento de certeza de que a resposta está.
Se os seus intervalos forem honestos, você deve errar no máximo um em cada dez. Faça cinco perguntas, ou dez. As cinco da tela vêm de aulas do curso: a tarifa da B3, o ano da lei dos fundos imobiliários, o tamanho do golpe da aula quatro oito, a Selic e os anos que o Nasdaq levou para voltar.
O que costuma acontecer é errar muito mais que um em dez. Não porque a pessoa não sabe as respostas, mas porque os intervalos são estreitos demais. O tamanho do intervalo mede a confiança; o acerto mede o conhecimento. Quando a confiança é maior que o conhecimento, o intervalo fica curto.
Na tese, é a mesma coisa: um cenário único, sem faixa, é um intervalo de largura zero.

#### A3 — A confirmação dentro da tese

**TELA:** quatro sinais, cada um com a defesa que você já aprendeu. "1 · só lê o relatório do gestor e quem elogia → separar fato de opinião (aula 9.6) e procurar quem critica". "2 · o fato ruim vira 'não é bem assim' ('o corte é saudável') → o critério escrito antes decide, não a reinterpretação (aula 9.4)". "3 · a razão de ter muda ('comprei pela renda, mas está barato') → desvio da tese (aula 9.1)". "4 · ninguém discorda de você → o campo 'quem discordou' do diário e a 'visão diferente' da tese (aulas 9.4 e 9.2)". Embaixo, as dicas da cartilha da CVM: "comparar fontes diferentes · discutir com quem pensa diferente".

**NARRAÇÃO:**
Dentro da tese, a confirmação aparece de quatro jeitos, e você já tem uma defesa para cada um.
Um: você só lê o relatório do gestor e os textos que elogiam. Defesa: separar fato de opinião, como na aula nove seis, e procurar de propósito quem critica o fundo.
Dois: o fato ruim é reinterpretado. O provento caiu, e a frase vira "o corte é saudável". Defesa: o critério escrito antes, da aula nove quatro. Ele decide se o fato tocou a tese, não a interpretação de hoje.
Três: a razão de ter muda. Comprou pela renda, a renda caiu, e agora "está barato". É o desvio da tese da aula nove um.
Quatro: ninguém discorda de você. Defesa: o campo "quem discordou" do diário, e a "visão diferente" da tese, da aula nove dois. Se o campo está sempre vazio, você não está procurando.

#### A4 — Mérito ou mercado?

**TELA:** um aluno, marcado "[exemplo]": "meu fundo rendeu 15% no ano: sou bom nisso". Ao lado, a régua do mesmo período: "CDI líquido no ano: ~11,6% (aula 3.10)" e "fundos parecidos no ano: +17%". Uma seta: "o seu resultado contra a régua e contra os parecidos, no mesmo período". Embaixo, a dica da CVM: "examine se o resultado positivo pode ser atribuído a uma estratégia que se repete ou a fatores fora do seu controle" e "registre, com data, as decisões erradas". E um dado da pesquisa da CVM de 2024: "autoconfiança excessiva: 36,18% (2022) → 41,84% (2024) da amostra".

**NARRAÇÃO:**
O excesso de confiança se alimenta de acertos, e o mercado em alta distribui acertos para todo mundo.
Um exemplo. Seu fundo rendeu quinze por cento no ano, e você conclui: sou bom nisso. Antes de concluir, compare no mesmo período: a régua líquida rendeu perto de onze e meio; fundos parecidos com o seu, dezessete. Você ganhou da régua, e ficou atrás dos parecidos. O mérito pode ter sido do mercado.
A cartilha da CVM sugere a mesma pergunta: o resultado veio de algo que você repete, ou de fatores fora do seu controle? E sugere uma coisa difícil: registrar, com data, as decisões erradas.
Na pesquisa da CVM com investidores, a autoconfiança excessiva apareceu em quarenta e dois por cento da amostra em 2024, e vinha subindo desde 2022.

#### A5 — As crenças erradas

**TELA:** quatro frases com ✗. "'Quanto mais informação, melhor eu decido'". "'Acertei, então eu sei'". "'Day trade é questão de estudar e praticar'". "'Quem discorda é porque não entendeu'".

**NARRAÇÃO:**
Quatro crenças erradas.
"Quanto mais informação, melhor eu decido." A cartilha da CVM diz que a confiança depende mais da história que você consegue montar do que da qualidade dos dados. Mais informação escolhida por você pode só aumentar a confiança.
"Acertei, então eu sei." Um acerto mistura decisão e sorte; é o "resulting" da aula nove um.
"Day trade é questão de estudar e praticar." No estudo da FGV, quem insistiu trezentos dias ou mais não melhorou: noventa e sete por cento perderam.
"Quem discorda é porque não entendeu." Às vezes. E às vezes ele viu o que você não quis ver. A única forma de saber é escrever o argumento dele e responder com fatos.

### 7. Com a IA (≈ 55 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. E um alerta antes: a IA pode ser o seu viés de confirmação mais eficiente, se você deixar.

#### IA1 — o básico com a IA

**TELA:** dois pedidos lado a lado. ✗ "Confirme que a minha tese sobre este fundo está correta". ✓ "[anexo: a minha tese] Faça o papel de um analista que acha esta tese errada. Escreva os 5 melhores argumentos contra ela, cada um ligado a um número ou fato do documento. Não suavize". Confira no pedido ✗: "a resposta concorda e elogia ✗". No pedido ✓: "argumentos ligados a fatos ✓"; "argumentos genéricos ('o mercado é imprevisível') ✗".

**NARRAÇÃO:**
Se você pede à IA "confirme que a minha tese está certa", ela tende a confirmar: é a confirmação terceirizada. Peça o contrário: que ela faça o papel de quem acha a tese errada, com os cinco melhores argumentos, cada um ligado a um fato do seu documento. Erro típico: argumentos genéricos, que servem para qualquer ativo.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos. "1 · Com os números do estudo de Barber e Odean (2000), calcule quanto R$ 10.000 viram em 10 anos a 18,5% e a 11,4% ao ano". "2 · Monte 10 perguntas de calibração sobre fundos imobiliários, com a resposta e a fonte de cada uma". Confira: "1,185^10 e 1,114^10 ✓"; "usa juros simples ✗"; "cita o estudo com números diferentes ✗ (confira: 11,4% · 18,5% · 17,9%)"; "dá respostas sem fonte, ou com fonte que não abre ✗".

**NARRAÇÃO:**
No aprofundamento, peça a conta dos dez anos com os números do estudo, e confira duas coisas: que ela usou juros compostos, e que os números do estudo são os certos: onze vírgula quatro, dezoito e meio e dezessete vírgula nove. Depois, peça perguntas de calibração sobre fundos imobiliários, com a fonte de cada resposta. Erro típico: respostas sem fonte, ou com uma fonte que você não consegue abrir. Uma pergunta de calibração com resposta errada mede a IA, não você.

### 8. Fechamento (≈ 20 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: manada e influência".

**NARRAÇÃO:**
Resumindo: confiança não é acerto, e quem procura só o que confirma fica cada vez mais confiante e cada vez menos certo. Procure de propósito o argumento contrário, compare o seu resultado com a régua, e opere menos.
Na próxima aula: quando a confirmação vem de fora, da multidão e de quem vende opinião.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Com R$ 20.000, quanto se tem em 8 anos a 16% ao ano e a 10% ao ano? Qual a diferença? *(→ A1)*
2. O provento do seu fundo caiu 20% e você pensa: "é temporário, o gestor explicou". Que sinal de confirmação é esse, e qual a defesa? *(→ A3)*
3. Em 10 perguntas de calibração com intervalos de 90%, você errou 5. O que isso diz? *(→ A2)*

<details><summary>Respostas</summary>

1. 20.000 × 1,16^8 ≈ R$ 65.600; 20.000 × 1,10^8 ≈ R$ 42.900; diferença ≈ R$ 22.700. (A1)
2. Reinterpretar o fato ruim ("não é bem assim"). Defesa: o critério escrito antes decide se o corte tocou a tese (aula 9.4); ouvir o gestor é ouvir a opinião de quem tem interesse (aula 9.6). (A3)
3. Com intervalos honestos de 90%, você erraria cerca de 1 em 10; errar 5 mostra intervalos estreitos demais: confiança maior que o conhecimento. (A2)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 45 min, fora do vídeo) — o exercício do módulo, dia 3

1. Faça o teste de calibração com 10 perguntas (A2): peça a alguém, ou a uma IA (IA2), que monte as perguntas com a resposta e a fonte, sem você ver as respostas. Conte quantas o seu intervalo de 90% errou.
2. Pegue a tese do módulo 9. Escreva os 5 melhores argumentos contra ela (§5), cada um ligado a um fato. Responda a cada um com fatos, ou anote "não sei responder".
3. Liste as 5 últimas fontes que você leu sobre esse ativo. Quantas eram a favor? Procure uma que critique e leia-a até o fim (A3).
4. Conte quantas operações você fez nos últimos 12 meses e o custo total delas (aula 4.6 A5). No diário de 30 dias, registre a linha do dia 3: o resultado da calibração e o argumento contrário mais difícil.

## Frase-resumo

> **Confiança não é acerto. Quem procura só o que confirma fica mais confiante e menos certo: procure de propósito o argumento contrário, compare o resultado com a régua e opere menos.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Excesso de confiança | superestimar o que sabe, o próprio controle e a própria habilidade |
| Viés de confirmação | procurar, lembrar e interpretar só o que confirma o que já se pensa |
| Calibração | o quanto a sua confiança bate com o seu acerto (intervalos de 90% devem errar ~1 em 10) |
| Giro (da carteira) | quanto da carteira é comprado e vendido num período; giro alto = muitas operações |
| Retorno bruto × líquido | antes × depois dos custos (e do imposto) |
| Day trade | comprar e vender o mesmo ativo no mesmo dia |
| Argumento contrário | o melhor caso contra a sua tese, escrito por você como se fosse defendê-lo |
