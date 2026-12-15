# Aula 9.2 — Os elementos de uma tese séria: narrativa e números

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 9 · Tese de investimento: um ativo por escrito |
| Duração-alvo | ~8,4 min de narração (≈ 1.467 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno monta uma tese que liga **história** (narrativa) e **números**: lista os elementos de uma tese séria (a economia do ativo, o que o preço já embute, a visão diferente da do mercado, o valor por mais de um método, a **margem de segurança**, os riscos e os cenários, a base documentada); escreve a narrativa curta de um FII e a liga aos números que a sustentam; testa a narrativa com as três perguntas **possível, plausível, provável**; calcula o que o preço de hoje embute e a margem de segurança com as contas do módulo 7; e mantém a história honesta (mostrar a quem discorda, desconfiar de quando você **quer** que ela seja verdade). |
| Pré-requisito | Aula 9.1 (o que é tese → aula 9.1 §2, A4) e aula 8.9 (o checklist no MXRF11 → aula 8.9 §3); usa o prêmio sobre o CDI líquido (→ aula 7.7 A1), o preço justo e a conta de trás para a frente (→ aula 7.8 A1, A3), o P/VP (→ aula 7.6 A1), o quadro dos cenários (→ aula 7.13 A4) e as métricas de papel (→ aula 7.9 A3) |
| Fontes (internas, não narradas) | `07-tese-de-investimento.md` §3 (elementos e quem os defende: economia do ativo, visão diferente e gatilho, valor com mais de um método, riscos e cenários extremos — CFA Institute, *Equity Research Report Essentials*, T2, https://www.cfainstitute.org/-/media/documents/support/research-challenge/challenge/rc-equity-research-report-essentials.pdf; "variant perception" e "expectations investing starts with what we know, the stock price" — Mauboussin & Rappaport, T3, https://www.fool.com/investing/2022/01/19/expectations-investing-qanda-mauboussin-rappaport; margem de segurança, "the cornerstone of investment success" — Buffett, carta de 1992, T2, https://www.berkshirehathaway.com/letters/1992.html; base razoável e documentada — CFA Standard V(A), T2, https://www.cfainstitute.org/standards/professionals/code-ethics-standards/standards-of-practice-v-a; todas via `07`, lidas 2026-12-15) e §4 (Damodaran, *Narrative and Numbers*, 2023, T2, https://pages.stern.nyu.edu/~adamodar/pdfiles/country/narrative&numbersshort2023.pdf, via `07`: mapear → narrativa → testar possível, plausível, provável → ligar aos motores de valor → avaliar → manter o ciclo aberto; "nothing can destroy an investor more than hubris"; mostrar a quem discorda; "you stop asking questions"; narrativa curta do FII de papel e seus números: carrego, inadimplência, custo) (GRADE: "9.2 ← `07` §3–§4") · `09-analise-fundamentalista.md` §4 (AF8: tese no modelo `07`, premissas e metodologia) · Dados do MXRF11 (todos lidos 2026-12-15, com fonte nas aulas citadas): cota R$ 8,53 e provento R$ 0,095 (R$ 1,14 por ano), DY simples 13,4%, prêmio +1,8 sobre o CDI líquido de 11,60% (aula 7.7 §3); tabela do preço justo, prêmio 1,5 → R$ 8,70, 2,0 → R$ 8,38 (aula 7.8 §3); VP R$ 9,16, P/VP ≈ 0,93 (aulas 7.6 e 7.8); mandato ~80% high grade, LTV médio 60%, maior CRI 4,86% do PL, payout 12 meses ≈ 100,8%, recorrente ≈ R$ 0,091, fôlego ≈ 6 meses (aula 8.9 §3) · margem de segurança do MXRF11 nos dois prêmios e "prêmio que o preço entrega ≈ 1,8": **[análise]**, contas nossas com as fórmulas das aulas 7.7 e 7.8 · Da prática: **[análise]** · exemplos com fundos inventados: **[exemplo]** |
| Caso real | A narrativa curta do MXRF11 ("carteira de crédito imobiliário majoritariamente high grade, indexada a CDI e IPCA, que paga prêmio sobre o CDI líquido") posta ao lado dos números de dezembro de 2026 que a sustentam ou a enfraquecem: prêmio de +1,8 ponto, LTV médio 60%, maior CRI 4,9% do PL, mas payout de 12 meses ≈ 100,8% e renda recorrente abaixo do pago. A cota a R$ 8,53 embute um prêmio de ~1,8: entre o preço justo de 1,5 ponto (R$ 8,70) e o de 2,0 (R$ 8,38). Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão (era a v0 10.4, "Elementos de uma tese"). **Decisões aplicadas por recomendação (dono avalia):** GRADE D2 (AF8), D6, D7; GRADE D8: o **prêmio exigido** e a margem mínima são do investidor; a aula mostra a conta com dois prêmios e não escolhe. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** duas teses lado a lado. A da esquerda, só texto: "fundo bem gerido, carteira segura, ótimo para renda". A da direita, só números: "DY 13,4% · P/VP 0,93 · LTV 60%". Uma pergunta: "qual das duas diz por que ter o fundo?".

**NARRAÇÃO:**
Uma tese só com história é um anúncio. Uma tese só com números é uma planilha sem sentido. Nenhuma das duas diz por que ter o ativo. Nesta aula, você aprende a juntar as duas coisas: a narrativa e os números que a sustentam.

### 2. O conceito: narrativa ligada a números (≈ 1 min 55 s)

**TELA:** a narrativa curta de um fundo de papel, em uma linha: "uma carteira de crédito imobiliário, de devedores bons, indexada a CDI e IPCA, que paga um prêmio sobre a renda fixa líquida". Cada pedaço da frase ganha uma seta para um número: "crédito imobiliário → % em CRI" · "devedores bons → % high grade, LTV médio, maior devedor" · "indexada → % CDI e % IPCA" · "paga um prêmio → DY − CDI líquido" · "sustentável → payout de 12 meses, fôlego". Embaixo, os elementos de uma tese séria, em sete cartões: "1 · a economia do ativo · 2 · o que o preço já embute · 3 · onde você vê diferente do mercado · 4 · quanto vale, por mais de um método · 5 · a margem de segurança · 6 · os riscos e os cenários · 7 · tudo com fonte e data".

**NARRAÇÃO:**
A **narrativa** é a história do ativo em uma frase: o que ele é e por que paga. Para um fundo de papel, pode ser: uma carteira de crédito imobiliário, de devedores bons, indexada a CDI e IPCA, que paga um prêmio sobre a renda fixa líquida.
Agora, a regra: cada pedaço da frase precisa de um número. "Crédito imobiliário" pede quanto do fundo está em CRI. "Devedores bons" pede a fatia high grade, o LTV médio e o maior devedor. "Paga um prêmio" pede o DY menos o CDI líquido. E, se a história diz que a renda é sustentável, ela pede o payout de doze meses e o fôlego. Pedaço da história sem número é adjetivo.
Uma tese séria tem sete elementos. A economia do ativo: de onde vem o dinheiro e para onde vai. O que o preço de hoje já embute. Onde você vê diferente do mercado, se vê. Quanto vale, por mais de um método. A margem de segurança entre o valor e o preço. Os riscos e os cenários. E tudo com fonte e data.

### 3. Exemplo real: a narrativa do MXRF11 e os números de dezembro de 2026 (≈ 1 min 35 s)

**TELA:** a narrativa do fundo do curso, com cada pedaço ligado a um número e a uma cor. "Crédito imobiliário majoritariamente high grade → mandato ~80% high grade · LTV médio 60% · maior CRI 4,9% do PL ✓". "Paga prêmio sobre o CDI líquido → DY simples 13,4% − 11,60% = +1,8 ponto ✓". "Sustentável → payout de 12 meses ≈ 100,8%; recorrente ≈ R$ 0,091 × R$ 0,095 pagos; fôlego ≈ 6 meses ⚠". Rodapé: "relatório gerencial out/2026 · informes da CVM · cotação de 15/12/2026 · aulas 7.7, 8.9 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo do curso, com os números que você já calculou.
A narrativa: uma carteira de crédito imobiliário majoritariamente high grade, que paga prêmio sobre o CDI líquido.
"Majoritariamente high grade": o mandato fala em uns oitenta por cento; o LTV médio é de sessenta por cento; o maior CRI pesa uns cinco por cento do patrimônio. Esse pedaço se sustenta.
"Paga prêmio": a cota a oito e cinquenta e três, com noventa e cinco centavos por mês, rende uns treze vírgula quatro por cento ao ano na soma simples, contra onze e sessenta do CDI líquido. Prêmio de um vírgula oito ponto. Também se sustenta.
Mas, se a narrativa disser "renda sustentável", o número não acompanha: o fundo pagou praticamente tudo o que ganhou em doze meses, e em outubro pagou acima do resultado recorrente. Esse pedaço fica em amarelo. É exatamente isso que a ligação entre história e número faz: mostra qual pedaço da história está apoiado e qual está no ar.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. "Narrativa curta, presa a números: menos 'empolgante', mas cada frase pode ser conferida" × "narrativa longa e bonita: convence você mesmo, e esconde o pedaço sem número".

**NARRAÇÃO:**
O que você abre mão. Uma narrativa presa a números é menos empolgante: ela tira das frases tudo o que não pode ser conferido. A narrativa longa e bonita convence mais, inclusive você mesmo, e é justamente por isso que ela esconde o pedaço que não tem número por trás.

### 5. Da prática (≈ 20 s)

**TELA:** um cartão "[análise]": "quando você quer que a história seja verdade, você para de fazer perguntas. Mostre a tese a quem discorda".

**NARRAÇÃO:**
Um conselho, raciocínio nosso a partir de quem estuda valuation: o momento mais perigoso é quando você **quer** que a história seja verdade, porque aí você para de perguntar. Mostre a tese a alguém que discorda, e peça uma crítica específica, não uma opinião.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · possível, plausível, provável", "A2 · o que o preço já embute", "A3 · valor por dois métodos e a margem de segurança", "A4 · a visão diferente, os riscos e os cenários", "A5 · manter a história honesta, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: a narrativa em uma frase, cada pedaço com o seu número, e os sete elementos. Agora, cinco partes: como testar a narrativa, o que o preço já embute, o valor por dois métodos com a margem de segurança, a visão diferente com riscos e cenários, e como manter a história honesta.

#### A1 — Possível, plausível, provável

**TELA:** o ciclo de Aswath Damodaran, professor de finanças da Universidade de Nova York (*Narrative and Numbers*, 2023): "mapear o terreno → criar a narrativa → testar: é possível? plausível? provável? → ligar a narrativa aos motores de valor → avaliar → manter o ciclo aberto". Três filtros aplicados à frase "paga prêmio sobre o CDI líquido, com renda sustentável": "possível? sim, fundos de papel pagam prêmio" · "plausível? sim, se os devedores pagam e o fundo não paga mais do que ganha" · "provável? depende do número: payout ≈ 100,8% e recorrente abaixo do pago → a parte 'sustentável' ainda não passou". Rodapé: "Damodaran, NYU Stern, 2023 (via `07` §4) · aplicação ao MXRF11 [análise]".

**NARRAÇÃO:**
O professor Aswath Damodaran, da Universidade de Nova York, propõe testar toda narrativa com três filtros.
**Possível**: a história pode acontecer? Um fundo de papel pagar prêmio sobre o CDI líquido é possível; muitos pagam.
**Plausível**: ela faz sentido com o que se sabe? Sim, se os devedores pagam e o fundo não distribui mais do que ganha.
**Provável**: os números de hoje apontam para ela? Aqui, a parte "renda sustentável" ainda não passa: o fundo pagou praticamente tudo o que ganhou, e o recorrente ficou abaixo do pago.
A maioria das histórias ruins passa nos dois primeiros filtros e cai no terceiro. Depois do teste, você liga cada pedaço aos motores de valor, faz a conta, e mantém o ciclo aberto: quando os números mudam, a narrativa é testada de novo.

#### A2 — O que o preço já embute

**TELA:** a conta de trás para a frente da aula 7.8, aplicada ao preço de hoje. "Preço R$ 8,53 · provento R$ 1,14 por ano → rendimento que o preço entrega = 1,14 ÷ 8,53 ≈ 13,4% → prêmio que o preço embute ≈ 13,4 − 11,6 = 1,8 ponto". Uma frase de Mauboussin e Rappaport: "o investimento por expectativas começa pelo que sabemos: o preço". Embaixo, a pergunta: "você acha que 1,8 ponto paga o risco? Se exige 2,0, o preço está acima da sua conta; se exige 1,5, está abaixo". Rodapé: "[análise] · aulas 7.7 e 7.8".

**NARRAÇÃO:**
O segundo elemento é o que o preço já embute. Michael Mauboussin e Alfred Rappaport, autores de um livro sobre investir por expectativas, dizem que tudo começa pelo que sabemos: o preço.
No fundo do curso, a conta de trás para a frente da aula sete oito: um real e catorze por ano, divididos por oito e cinquenta e três, dão uns treze vírgula quatro por cento. Menos o CDI líquido, o preço embute um prêmio de um vírgula oito ponto.
A pergunta da tese não é "o fundo é bom?". É: um vírgula oito ponto paga o risco que eu vejo? Se você exige dois pontos, o preço está acima da sua conta. Se exige um e meio, está abaixo. O prêmio exigido é seu; a aula não escolhe por você.

#### A3 — Valor por dois métodos e a margem de segurança

**TELA:** dois métodos, lado a lado. "Método 1 · preço justo pelo yield exigido (aula 7.8): prêmio 1,5 → R$ 8,70 · prêmio 2,0 → R$ 8,38". "Método 2 · P/VP (aula 7.6): VP R$ 9,16 · preço R$ 8,53 → P/VP ≈ 0,93, desconto de ~7% sobre o patrimônio". A margem: "margem de segurança = (valor − preço) ÷ valor · prêmio 1,5: (8,70 − 8,53) ÷ 8,70 ≈ 2% · prêmio 2,0: (8,38 − 8,53) ÷ 8,38 ≈ −2% (sem margem)". Uma citação: "Buffett, 1992: a margem de segurança é a pedra fundamental do sucesso no investimento". E um lembrete: "o provento pesa mais que o prêmio (aula 7.8): se o provento cai, o valor cai junto". Rodapé: "[análise] · caso de estudo, não recomendação".

**NARRAÇÃO:**
Valor por mais de um método, porque cada método tem um ponto cego.
O primeiro é o preço justo pelo rendimento exigido, da aula sete oito. Com um prêmio de um e meio, o fundo vale oito e setenta. Com dois, oito e trinta e oito.
O segundo é o P/VP, da aula sete seis: o patrimônio por cota é de nove e dezesseis, e o preço, oito e cinquenta e três. Desconto de uns sete por cento.
A **margem de segurança** é a distância entre o valor que você calculou e o preço que paga, dividida pelo valor. Com o prêmio de um e meio: oito e setenta menos oito e cinquenta e três, dividido por oito e setenta, uns dois por cento. Com o prêmio de dois, a margem é negativa: não há margem.
Warren Buffett chamou a margem de segurança de pedra fundamental do investimento, na carta de 1992. Ela existe porque o valor é uma estimativa. E lembre da aula sete oito: o provento pesa mais que o prêmio. Se o provento cai, o valor cai junto, e uma margem pequena some.

#### A4 — A visão diferente, os riscos e os cenários

**TELA:** três blocos. "Visão diferente: onde eu discordo do preço? · ou: 'nenhuma: compro carrego, não preço errado'". "Riscos que ameaçam a tese: cada um com o número que o mede (ex.: payout, inadimplência, maior devedor)". "Cenários (quadro da aula 7.13): base · Selic cai (renda dos CRIs CDI+ cai) · inflação cai (renda dos IPCA+ cai) · crise de crédito → efeito na renda e no preço, com as premissas escritas". Rodapé: "CFA Institute, *Equity Research Report Essentials* (via `07` §3)".

**NARRAÇÃO:**
Três elementos que andam juntos.
A **visão diferente**: onde você discorda do que o preço embute. Num fundo de renda, a resposta honesta muitas vezes é "nenhuma": você não está comprando um preço errado, está comprando o carrego, a renda de cada mês. Escrever isso é melhor do que inventar uma vantagem que você não tem.
Os **riscos** que ameaçam a tese, cada um com o número que o mede: o payout para a renda, a inadimplência para o crédito, o maior devedor para a concentração.
E os **cenários**, que você montou na aula sete treze: o cenário base, a Selic caindo, a inflação caindo, uma crise de crédito. Para cada um, o efeito na renda e no preço, com as premissas escritas. O manual de relatórios do instituto CFA pede o mesmo: riscos que ameaçam a tese e cenários extremos, não só o cenário em que tudo dá certo.

#### A5 — Manter a história honesta, e as crenças erradas

**TELA:** três regras de Damodaran: "nada destrói mais um investidor do que a arrogância" · "mostre a análise a quem discorda e exija críticas específicas" · "quando você quer que a história seja verdade, para de perguntar". Uma regra do código de conduta dos analistas CFA: "base razoável e documentada para cada conclusão". Depois, quatro frases com ✗: "'quanto mais longa a tese, melhor'", "'um método de valor basta'", "'se o fundo é bom, qualquer preço serve'", "'visão diferente é obrigatória'".

**NARRAÇÃO:**
Para manter a história honesta, três regras do mesmo Damodaran: nada destrói mais um investidor do que a arrogância; mostre a análise a quem discorda e exija críticas específicas; e desconfie de quando você quer que a história seja verdade. O código de conduta dos analistas CFA acrescenta: cada conclusão precisa de uma base razoável e documentada.
E quatro crenças erradas.
"Quanto mais longa a tese, melhor." Não: o que importa é cada frase ter um número.
"Um método de valor basta." Cada método tem um ponto cego; dois métodos que discordam são uma informação.
"Se o fundo é bom, qualquer preço serve." Sem margem de segurança, um corte de provento leva o valor para baixo do que você pagou.
"Visão diferente é obrigatória." Num fundo de renda, "compro o carrego" é uma resposta válida, se for honesta.

### 7. Com a IA (≈ 1 min 30 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, ligar a narrativa aos números. Depois, testar e fazer as contas.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[anexo: a tabela do checklist que eu montei, com fontes] Escreva a narrativa do fundo em uma frase e ligue cada pedaço a um número da tabela. Pedaço sem número: marque 'sem número'". Confira: "cada pedaço com número e fonte da minha tabela ✓"; "inventou um número que não está na tabela ✗"; "usou adjetivo ('gestão excelente') sem número ✗".

**NARRAÇÃO:**
Dê à IA a tabela do checklist que você montou, com as fontes, e peça a narrativa em uma frase, com cada pedaço ligado a um número da tabela. Dois erros típicos: ela trazer um número que não está nos seus documentos, e ela usar um adjetivo, como "gestão excelente", sem número nenhum.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Com preço R$ X, provento anual R$ Y, CDI líquido Z% e VP W: (1) qual prêmio o preço embute? (2) preço justo com prêmio de 1,5 e de 2,0; (3) margem de segurança em cada um; (4) P/VP. Mostre cada conta". Confira: "contas mostradas e refeitas por você ✓"; "usou DY composto em uma conta e simples na outra ✗ (aula 7.7)"; "calculou a margem sobre o preço, e não sobre o valor ✗"; "chamou de 'preço-alvo' ✗ (não é recomendação)".

**NARRAÇÃO:**
No aprofundamento, peça as contas: o prêmio que o preço embute, o preço justo com dois prêmios, a margem de segurança em cada um e o P/VP, com cada conta mostrada. Refaça pelo menos uma. Três erros típicos: misturar DY simples e composto, calcular a margem sobre o preço em vez de sobre o valor, e chamar o resultado de "preço-alvo", que é linguagem de recomendação.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: do checklist à tese de uma página".

**NARRAÇÃO:**
Resumindo: uma tese séria é uma história curta em que cada pedaço tem um número, testada com possível, plausível e provável, com o valor por mais de um método e uma margem de segurança.
Na próxima aula, você junta tudo num modelo de uma página, a partir das seis perguntas do checklist.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. A narrativa "fundo de tijolo com galpões bem localizados e inquilinos de primeira linha" tem quais pedaços sem número? Que número você pediria para cada um? *(→ §2; aula 8.4 A4)*
2. Um fundo de papel custa R$ 96, paga R$ 12,48 por ano e o CDI líquido é 11,6%. Qual prêmio o preço embute? Com prêmio exigido de 2 pontos, qual o preço justo e a margem de segurança? *(→ A2, A3)*
3. A narrativa "renda sustentável" passa em possível e plausível, mas o payout de 12 meses é 104% e o fôlego é de 2 meses. O que você escreve na tese? *(→ A1)*

<details><summary>Respostas</summary>

1. "Bem localizados" (pede a região e a vacância da região ou o laudo), "primeira linha" (pede quem são, o peso do maior inquilino e o tipo de contrato), e implicitamente "renda estável" (vacância física e financeira, WALT). (§2; aula 8.4 A4)
2. 12,48 ÷ 96 = 13,0% → prêmio 13,0 − 11,6 = **1,4 ponto**. Preço justo com 2 pontos: 12,48 ÷ 0,136 ≈ **R$ 91,76**. Margem = (91,76 − 96) ÷ 91,76 ≈ **−4,6%**: sem margem na sua conta. (A2, A3)
3. Que a parte "sustentável" **não passou em provável**: o fundo paga mais do que ganha e a reserva dura pouco. A narrativa muda (ex.: "renda alta hoje, com corte provável") ou a tese não é escrita como "renda sustentável". (A1)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 45 min, fora do vídeo)

1. Use as três frases do exercício da aula 9.1 e a tabela do checklist do seu fundo (aula 8.9).
2. Escreva a narrativa do fundo em uma frase e ligue cada pedaço a um número da tabela, com a fonte (§2). Marque "sem número" onde faltar.
3. Teste a narrativa com possível, plausível e provável (A1).
4. Calcule o prêmio que o preço embute, o preço justo com dois prêmios à sua escolha, a margem de segurança em cada um e o P/VP (A2, A3).
5. Escreva a visão diferente (ou "nenhuma: compro o carrego") e três riscos, cada um com o número que o mede (A4).

## Frase-resumo

> **Uma tese séria é uma história curta em que cada pedaço tem um número. Teste a história (possível, plausível, provável), pergunte o que o preço já embute, e só compre com margem de segurança.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Narrativa | a história do ativo em uma frase: o que ele é e por que paga |
| Motores de valor | os números que fazem o valor mudar (no FII de papel: prêmio, inadimplência, custo, provento) |
| Possível, plausível, provável | os três filtros de Damodaran: pode acontecer? faz sentido? os números de hoje apontam para isso? |
| O que o preço embute | o rendimento (e o prêmio) que você recebe pagando o preço de hoje |
| Margem de segurança | (valor calculado − preço) ÷ valor calculado: a folga para o erro da estimativa |
| Visão diferente | onde você discorda do que o preço embute; num fundo de renda, pode ser "nenhuma: compro o carrego" |
| Carrego | a renda que o ativo paga enquanto você o tem |
| Base documentada | cada conclusão com fonte e data, como pede o código de conduta dos analistas CFA |
