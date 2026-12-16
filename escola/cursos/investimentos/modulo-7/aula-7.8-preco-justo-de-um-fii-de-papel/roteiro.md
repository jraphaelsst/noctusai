# Aula 7.8 — Preço justo de um FII de papel

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 7 · FII II: métricas e documentos |
| Duração-alvo | ~9,7 min de narração (≈ 1.701 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno calcula o preço justo de um FII de papel pelo rendimento exigido (provento esperado de 12 meses ÷ (CDI líquido + prêmio exigido)); monta a tabela de preços para vários prêmios e lê onde o preço de hoje cai; mostra que o provento esperado pesa mais que o prêmio e por isso usa o provento **recorrente**, não o último pagamento repetido; critica o "preço-teto de Bazin" (dividendo ÷ 6%); e decide comprar, esperar ou procurar outro diante de um preço e de um prêmio exigido, sabendo que o preço justo vale o que valem as duas premissas. |
| Pré-requisito | Aula 7.7 (o prêmio sobre o CDI líquido, → aula 7.7 §2, A1, A3, A5); usa valor presente e custo de oportunidade (→ aula 1.5 A2), o preço de uma perpetuidade, renda ÷ taxa (→ aula 2.4 A1), o DY na soma simples (→ aula 7.2 A2), o DY recorrente (→ aula 7.3 A2) e o P/VP (→ aula 7.6 A1) |
| Fontes (internas, não narradas) | Caderno `M7-metricas-de-fii.md` §4.2 (pergunta de abertura "até que preço vale a pena pagar pela cota?"; preço justo = provento esperado 12m ÷ (CDI líquido + prêmio exigido); tabela do MXRF11 com R$ 1,14 por ano e CDI líquido 11,60%: 0 → R$ 9,83; 1,0 → 9,05; 1,5 → 8,70; 2,0 → 8,38; 3,0 → 7,81; leitura a R$ 8,53 entre 1,5 e 2,0, ~1,8; o provento pesa mais que o prêmio: provento de 0,095 → 0,090 com prêmio 2 leva o preço de R$ 8,38 a R$ 7,94, −R$ 0,44, enquanto o prêmio de 1,5 → 2,0 derruba só R$ 0,32; provento esperado = recorrente; CDI caindo derruba a renda dos CRIs CDI+; Bazin = mesma conta com 6% fixo, filtro e não preço justo; crença "o preço justo é o preço certo"; o que se abre mão; prêmio exigido em aberto) (GRADE: "§4.2 Preço justo de papel → 7.8"); O6 (parte); banco B20 (como P11, também no teste); Checagem 5 (como P5) · `05-valuation-e-preco-justo.md` §3 (Bazin: preço-teto = dividendo ÷ 6%, fonte do método T4 https://numerando.com.br/calculadoras/investimento/preco-teto-bazin; crítica [análise, via Gordon]: 6% = r − g; aceitar 6% com custo de capital de 15–18% supõe crescimento perpétuo de 9–12%; "filtro de yield, não valuation"; Gordon V0 = D1 ÷ (r − g), CFA "Discounted Dividend Valuation" 2026) e §4c (preço justo por yield exigido; tabela com P/VP: 1,07 · 1,03 · 0,99 · 0,95 · 0,92 · 0,85 sobre VP R$ 9,1639; tabela provento × yield exigido 0,085–0,100 × 11,6/12,6/13,6%; "projetar o provento de 12 meses pela curva de DI futuro, não pelo último pagamento"; o prêmio cobre crédito, iliquidez, taxa e queda do CDI) · `10-benchmarks-premio-papel.md` réguas (curva prefixada 2027 13,54%, 2029 13,83%, 2032 14,32% → "mercado não precifica corte relevante do CDI em 2–3 anos" [análise]; Tesouro Transparente CSV) e §4 (faixas) · relatório gerencial MXRF11 out/2026, Fundos.NET id 1399950, https://fnet.bmfbovespa.com.br/fnet/publico/exibirDocumento?id=1399950&cvm=true (lido 2026-12-15 pelo caderno): provento R$ 0,095; VP/cota R$ 9,16; resultado recorrente ≈ R$ 0,091 sem o ganho de capital (aula 7.3) · conta "R$ 19,00 pelo Bazin" e "crescimento implícito de 7,1% ao ano" no MXRF11: **[análise]**, contas nossas com a fórmula de `05` §3 · exemplos com fundos inventados: **[exemplo]** |
| Caso real | O MXRF11 em 15/12/2026: provento de R$ 0,095 por mês (R$ 1,14 por ano), cota a R$ 8,53. Pela tabela de preço justo com o CDI líquido de 11,60%, o preço fica entre o justo de 1,5 ponto de prêmio (R$ 8,70) e o de 2,0 pontos (R$ 8,38). Pelo Bazin, o "teto" seria R$ 19,00, mais que o dobro do preço. Caso de estudo, não recomendação. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Reescreve o caderno M7 §4.2 no formato módulo → aulas; traz de `05` §4c a coluna de P/VP e a tabela provento × rendimento exigido, e de `05` §3 a crítica do Bazin, ensinada com a perpetuidade da aula 2.4 A1; banco B20 (como P11 e no teste) e Checagem 5 (como P5). Decisões aplicadas por recomendação (dono avalia): **D8, prêmio exigido**: a aula monta a tabela com vários prêmios e não escolhe; **D8, DY simples × composto**: a tabela usa a soma simples, convenção dos exemplos do módulo; D2 (aula AF7 dentro do módulo); D6 ("Com a IA"); D7 ("Da prática" [análise]). |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** a cota de um fundo de papel num gráfico, caindo: "R$ 9,40 → R$ 9,00 → R$ 8,53". Um cursor parado sobre o preço. A pergunta: "até que preço vale a pena pagar?".

**NARRAÇÃO:**
A cota caiu. Ficou barata? Ou ainda está cara? A aula anterior perguntava que prêmio um preço te dá. Esta faz a pergunta ao contrário: você escolhe o prêmio que exige, e a conta diz até que preço vale a pena pagar.

### 2. O conceito: o preço justo pelo rendimento exigido (≈ 1 min 45 s)

**TELA:** a conta da aula 7.7 com uma seta invertida. Em cima: "prêmio = DY − CDI líquido" → "DY exigido = CDI líquido + prêmio exigido". Embaixo, a fórmula: "preço justo = provento esperado em 12 meses ÷ (CDI líquido + prêmio exigido)". Duas etiquetas nas premissas: "o provento que você projeta" e "o prêmio que você escolhe". Ao lado, a lembrança da aula 2.4: "renda ÷ taxa = preço".

**NARRAÇÃO:**
Na aula anterior, a conta ia do preço para o prêmio: dividendo sobre o preço, menos a régua. Agora, você a lê de trás para a frente.
Primeiro, decida quanto quer ganhar acima da régua. Esse é o **prêmio exigido**. Somado ao CDI líquido, ele dá o **rendimento exigido**: o dividend yield mínimo que você aceita.
Depois, pergunte: a que preço este fundo me paga esse rendimento? É só dividir. **Preço justo** é o provento que você espera receber em doze meses, dividido pelo rendimento exigido.
Você já viu essa conta, com outro nome. Na aula de juros e preço, uma renda igual todo ano valia a renda dividida pela taxa. É a mesma ideia: quanto maior a taxa que você exige, menor o preço que aceita pagar.
O preço justo não é uma verdade do mercado. É **o seu** preço máximo, e ele depende de duas premissas que você escolhe: o provento que projeta e o prêmio que exige.

### 3. Exemplo real: a tabela do fundo do curso (≈ 1 min 35 s)

**TELA:** a tabela do MXRF11, "provento R$ 0,095 × 12 = R$ 1,14 por ano · CDI líquido 11,60%": "prêmio 0 → rendimento exigido 11,60% → R$ 9,83"; "1,0 → 12,60% → R$ 9,05"; "1,5 → 13,10% → R$ 8,70"; "2,0 → 13,60% → R$ 8,38"; "3,0 → 14,60% → R$ 7,81". Uma linha horizontal "cota em 15/12/2026: R$ 8,53" cai entre as linhas de 1,5 e de 2,0. Rodapé: "soma simples · relatório gerencial out/2026, Fundos.NET id 1399950 · caso de estudo, não recomendação".

**NARRAÇÃO:**
O fundo do curso paga nove centavos e meio por mês: um real e catorze por ano. A régua é onze vírgula sessenta.
Se você não exigisse prêmio nenhum, aceitaria receber o mesmo que o CDI líquido. Um e catorze dividido por zero vírgula cento e dezesseis: nove reais e oitenta e três. Com um ponto de prêmio, doze vírgula sessenta por cento: nove e cinco. Com um ponto e meio, oito e setenta. Com dois pontos, oito e trinta e oito. Com três, sete e oitenta e um.
Em quinze de dezembro, a cota estava a oito e cinquenta e três. Fica entre o preço justo de um ponto e meio e o de dois. Ou seja: a esse preço, o fundo entrega perto de um vírgula oito ponto de prêmio, a mesma resposta da aula anterior pela soma simples. As duas contas são a mesma conta, vistas de lados diferentes.
Quem exige um ponto e meio acha o preço bom. Quem exige três acha caro e espera.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança. De um lado: "prêmio exigido alto", "preço justo baixo", "protege contra erro", "pode ficar de fora por muito tempo". Do outro: "prêmio exigido baixo", "preço justo alto", "entra logo", "paga pouco pelo risco". Etiqueta: "o preço justo não elimina a escolha; ele a deixa escrita".

**NARRAÇÃO:**
Um prêmio exigido alto protege você contra erro de projeção, mas pode deixar você esperando um preço que nunca chega. Um prêmio baixo deixa você entrar, mas paga pouco por um risco que é real. A conta não decide por você; ela deixa a sua escolha escrita, com número.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "monte a tabela com três prêmios e três proventos; o preço de hoje cai em algum lugar dela".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: nunca calcule um preço justo só. Monte uma tabela pequena, com três prêmios e três proventos possíveis. O preço de hoje cai em algum lugar dela, e você vê de uma vez o que precisa dar certo para a compra fazer sentido.

### 6. Aprofundando (≈ 5 min 10 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a conta de trás para a frente", "A2 · a tabela de prêmios", "A3 · o provento pesa mais que o prêmio", "A4 · o preço-teto de Bazin", "A5 · o que decide o preço justo, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: preço justo é o provento esperado dividido pela régua mais o prêmio. Agora, cinco partes: a conta passo a passo, como ler a tabela, por que o provento importa mais que o prêmio, um método famoso que usa a mesma conta de um jeito errado, e o que decide, no fim, o preço justo.

#### A1 — A conta de trás para a frente

**TELA:** quatro passos numerados. "1 · provento esperado por mês × 12 (só rendimento, recorrente)" → "2 · CDI de hoje × 0,85 = CDI líquido" → "3 · + prêmio exigido = rendimento exigido (em decimal)" → "4 · preço justo = passo 1 ÷ passo 3". Exemplo marcado "[exemplo]": "R$ 0,12 por mês → R$ 1,44 · 11,60% + 2,0 = 13,60% → 1,44 ÷ 0,136 = R$ 10,59". A conferência: "R$ 1,44 ÷ R$ 10,59 = 13,6% ✓". Embaixo: "e o P/VP do preço justo: R$ 10,59 ÷ VP".

**NARRAÇÃO:**
Quatro passos.
Um: o provento esperado por mês, vezes doze. Só rendimento, nunca amortização. E de preferência o recorrente, como a aula sobre renda que se repete ensinou.
Dois: o CDI de hoje vezes zero vírgula oitenta e cinco. O CDI líquido.
Três: some o prêmio que você exige. Escreva o resultado em decimal: treze vírgula seis por cento é zero vírgula cento e trinta e seis.
Quatro: divida o passo um pelo passo três.
Um exemplo inventado. Um fundo deve pagar doze centavos por mês, um real e quarenta e quatro por ano. Com prêmio de dois pontos, o rendimento exigido é treze vírgula sessenta. Um e quarenta e quatro dividido por zero vírgula cento e trinta e seis: dez reais e cinquenta e nove.
Confira sempre de volta: um e quarenta e quatro sobre dez e cinquenta e nove dá treze vírgula seis. Bate.
E, se quiser, divida o preço justo pelo valor patrimonial da cota. No fundo do curso, o preço justo de um ponto e meio, oito e setenta, é zero vírgula noventa e cinco vez o patrimônio. É o P/VP que essa exigência aceita.

#### A2 — A tabela de prêmios

**TELA:** a tabela do MXRF11 ganha uma coluna "P/VP (VP R$ 9,16)": "0 → R$ 9,83 → 1,07"; "1,0 → R$ 9,05 → 0,99"; "1,5 → R$ 8,70 → 0,95"; "2,0 → R$ 8,38 → 0,92"; "3,0 → R$ 7,81 → 0,85". Três faixas coloridas sobre a linha do preço de hoje: "abaixo do preço justo do seu prêmio: a sua conta aceita"; "acima: a sua conta não aceita"; "entre dois prêmios: o prêmio que o preço entrega". Um lembrete: "soma simples; com DY composto, a tabela muda".

**NARRAÇÃO:**
A tabela responde a três perguntas de uma vez.
Primeira: qual o prêmio que o preço de hoje entrega? Ache entre quais linhas o preço cai. A oito e cinquenta e três, entre um ponto e meio e dois.
Segunda: o preço passa pela sua exigência? Se você exige dois pontos, o seu preço máximo é oito e trinta e oito. A oito e cinquenta e três, a sua conta não aceita: espere ou procure outro. Se exige um e meio, aceita.
Terceira: que desconto sobre o patrimônio a sua exigência pede? A coluna do P/VP mostra. Para o fundo do curso, exigir dois pontos significa pagar no máximo zero vírgula noventa e dois vez o patrimônio. Sem prêmio nenhum, você pagaria um vírgula zero sete, acima do patrimônio.
Um cuidado de método: a tabela foi feita na soma simples. Se você comparar com um rendimento composto, de um site ou do relatório, vai achar o fundo mais barato do que ele é.

#### A3 — O provento pesa mais que o prêmio

**TELA:** a segunda tabela, provento × rendimento exigido: linhas "R$ 0,085 · 0,090 · 0,095 · 0,100"; colunas "11,6% · 12,6% · 13,6%". Destaque em duas setas, no fundo do curso com prêmio de 2 pontos: "provento 0,095 → 0,090: R$ 8,38 → R$ 7,94 (−R$ 0,44)" e "prêmio 1,5 → 2,0 com provento 0,095: R$ 8,70 → R$ 8,38 (−R$ 0,32)". Ao lado, o caso da aula 7.3: "resultado recorrente de out/2026 ≈ R$ 0,091 → preço justo com 2 pontos: 1,092 ÷ 0,136 = R$ 8,03". Um cartão: "CRI atrelado ao CDI: se o CDI cair, o provento cai junto (aula 7.7 A3); curva de juros de dez/2026 sem corte relevante em 2–3 anos [análise]".

**NARRAÇÃO:**
Qual das duas premissas mexe mais no preço? Com o fundo do curso e dois pontos de prêmio, um provento de nove centavos, em vez de nove e meio, leva o preço justo de oito e trinta e oito para sete e noventa e quatro: quarenta e quatro centavos a menos. Subir o prêmio exigido de um e meio para dois pontos derruba só trinta e dois centavos.
Um erro de meio centavo no provento pesa mais que meio ponto de exigência. Por isso, o provento esperado precisa ser **recorrente**, e não o último pagamento repetido. A aula sobre renda que se repete mostrou que, em outubro de 2026, sem o ganho da venda de CRIs, o resultado do fundo do curso era perto de nove centavos e um décimo. Com esse provento, o preço justo de dois pontos cai para oito e três.
E olhe para a frente. Num fundo com CRIs atrelados ao CDI, se o CDI cair, o provento cai junto. Em dezembro de 2026, a curva de juros do Tesouro, que você aprendeu a ler no módulo três, não mostrava corte relevante nos dois ou três anos seguintes, numa leitura nossa. Mas isso muda, e o preço justo muda com ela.

#### A4 — O preço-teto de Bazin

**TELA:** a fórmula popular "preço-teto = dividendo anual ÷ 6%". No fundo do curso: "R$ 1,14 ÷ 0,06 = R$ 19,00" ao lado de "cota R$ 8,53". Depois, a comparação: "Bazin: rendimento exigido fixo de 6%" × "régua de hoje: 11,60% + prêmio". Um cartão "[análise]": "com crescimento do provento: preço = provento ÷ (taxa − crescimento) → 6% = 13,1% − crescimento → o provento teria de crescer 7,1% ao ano, para sempre". Etiqueta final: "filtro de rendimento, não preço justo".

**NARRAÇÃO:**
Você vai encontrar na internet o **preço-teto de Bazin**: dividendo anual dividido por seis por cento. É a nossa conta, só que com o rendimento exigido travado em seis por cento, sem olhar os juros do dia.
No fundo do curso, daria um real e catorze dividido por zero vírgula zero seis: dezenove reais. Mais que o dobro do preço de mercado. Pela regra, "está barato". Mas seis por cento é bem menos que os onze vírgula sessenta que o CDI líquido pagava sem risco de bolsa. Quem aceita seis por cento num fundo arriscado aceita ganhar menos que a renda fixa.
Existe uma situação em que exigir pouco hoje faz sentido: quando o provento cresce todo ano. Com crescimento, a conta da perpetuidade vira provento dividido pela taxa menos o crescimento. Raciocínio nosso, com essa fórmula: para que seis por cento fosse justo para quem exige treze vírgula um, o provento teria de crescer sete vírgula um por cento ao ano, todo ano, para sempre. Num fundo de crédito, que repassa juros, isso não acontece.
O Bazin serve de **filtro** rápido de rendimento. Preço justo, não.

#### A5 — O que decide o preço justo, e as crenças erradas

**TELA:** uma árvore de decisão "[análise]": "preço de hoje ≤ preço justo do seu prêmio, com provento recorrente?" → "sim: a conta aceita (o resto do módulo e o módulo 8 dizem se o fundo é sólido)" · "não: espere ou procure outro". Um selo amarelo: "qual prêmio exigir: decisão sua; faixas de dez/2026 na aula 7.7 A5". Depois, três frases que ganham ✗: "o preço justo é o preço certo", "Bazin dá o preço-teto", "abaixo do preço justo, compro sem olhar mais nada".

**NARRAÇÃO:**
O preço justo é uma régua de decisão, não uma previsão. Se o preço de hoje está abaixo do preço justo do seu prêmio, calculado com o provento recorrente, a conta aceita. Isso não diz que o fundo é sólido: o resto deste módulo e o módulo oito tratam disso. Se está acima, a conta não aceita: espere, ou procure outro fundo que pague o seu prêmio.
Qual prêmio exigir continua sendo decisão sua. As faixas do mercado de dezembro de 2026 estão na aula anterior.
Agora, as crenças erradas.
"O preço justo é o preço certo." Ele vale o que valem as duas premissas: o provento que você projetou e o prêmio que escolheu. Erre o provento, e o preço justo erra junto.
"Bazin dá o preço-teto." Ele trava um rendimento de seis por cento e ignora a régua do dia.
"Abaixo do preço justo, compro sem olhar mais nada." Um preço muito abaixo do justo pode ser o mercado vendo um problema de crédito que a sua conta ainda não viu.

### 7. Com a IA (≈ 1 min 25 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, o básico: montar a tabela de preço justo. Depois, o aprofundamento: a sensibilidade ao provento e o Bazin.

#### IA1 — o básico com a IA

**TELA:** o pedido: "Um FII de papel deve pagar R$ 0,105 por mês. O CDI está em 13,65% e o IR é 15%. Monte uma tabela de preço justo para prêmios de 1, 2 e 3 pontos sobre o CDI líquido, na soma simples." A resposta aparece. Marcas: "R$ 1,26 por ano ✓"; "rendimentos exigidos 12,60%, 13,60%, 14,60% ✓"; "usou o CDI bruto (14,65%, 15,65%, 16,65%) ✗"; "dividiu o provento mensal pela taxa anual ✗". Lista "confira": "1 · provento anual", "2 · CDI líquido", "3 · refaça uma linha".

**NARRAÇÃO:**
Dê à IA o provento mensal, o CDI e os prêmios, e peça a tabela. Confira três coisas. O provento tem de estar anualizado: um erro comum é dividir o provento do mês pela taxa do ano, e o preço sai doze vezes menor. A régua tem de ser a líquida; se ela somar o prêmio ao CDI bruto, todos os preços saem baixos demais. E refaça uma linha à mão: um e vinte e seis dividido por zero vírgula cento e trinta e seis.

#### IA2 — aprofundando com a IA

**TELA:** dois pedidos com "confira". "1 · Refaça a tabela para proventos de R$ 0,095 e R$ 0,105, com prêmio de 2 pontos, e diga o que pesa mais." Confira: "R$ 8,38 × R$ 9,26 ✓; diz que o provento pesa mais ✓; 'o prêmio é o que mais importa' ✗". "2 · Qual o preço-teto de Bazin desse fundo, e ele é um preço justo?" Confira: "R$ 21,00 (1,26 ÷ 0,06) ✓; diz que é filtro e ignora a régua ✓; 'compre abaixo de R$ 21' ✗".

**NARRAÇÃO:**
Dois pedidos do aprofundamento.
Primeiro, a sensibilidade. Peça a tabela com dois proventos diferentes e pergunte o que pesa mais. A resposta certa mostra que um centavo a menos de provento derruba o preço mais do que meio ponto a mais de prêmio.
Segundo, o Bazin. Peça o preço-teto e pergunte se ele é um preço justo. Desconfie se a IA tratar o teto como preço de compra: seis por cento fixo ignora uma régua de onze vírgula sessenta.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: o que há dentro de um fundo de papel".

**NARRAÇÃO:**
Resumindo: preço justo é o provento esperado dividido pelo CDI líquido mais o prêmio que você exige. O provento pesa mais que o prêmio, então ele tem de ser o recorrente. E o Bazin é filtro, não preço justo.
Na próxima aula, você abre o fundo de papel por dentro: os CRIs, as taxas, as garantias, e por que o patrimônio da cota muda quando os juros mudam.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Você exige 2,5 pontos de prêmio sobre um CDI líquido de 11,60%. Um fundo de papel deve pagar R$ 0,08 por mês nos próximos 12 meses, de renda recorrente, e a cota está a R$ 7,20. Compra, espera ou procura outro? Mostre a conta. *(→ §2, A1, A5)*
2. Se o provento esperado cai, o preço justo sobe ou cai? E o que pesa mais: meio centavo de provento ou meio ponto de prêmio? *(→ A3)*
3. Um site diz que o preço-teto de Bazin de um fundo é R$ 15 e a cota está a R$ 9. O que você responde? *(→ A4)*

<details><summary>Respostas</summary>

1. Rendimento exigido = 11,60 + 2,5 = 14,1% → preço justo = 0,96 ÷ 0,141 ≈ **R$ 6,81**. A R$ 7,20, o DY simples é 13,3%, prêmio de ~1,7: abaixo do que você exige. Pela sua regra, não compra a esse preço: espera ou procura outro. Antes, confira se o R$ 0,08 é mesmo recorrente. (§2, A1, A5)
2. Cai: o provento está no numerador. E o provento costuma pesar mais: no fundo do curso, meio centavo a menos derrubou o preço justo em R$ 0,44, e meio ponto a mais de prêmio em R$ 0,32. (A3)
3. O Bazin usa 6% fixo, abaixo da régua de 11,60%: é filtro, não preço justo. Refaça com o CDI líquido mais o prêmio que você exige, e com o provento recorrente. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Escolha um fundo imobiliário de papel (caso de estudo, não recomendação). Ache o último rendimento e os dos últimos 12 meses nos avisos do Fundos.NET (aula 6.6 A4; aula 7.2 A1).
2. No relatório gerencial, veja se houve renda que não se repete e estime o provento recorrente (aula 7.3 A2, A3).
3. Calcule o CDI líquido de hoje (aula 7.7 A1; aula 3.10 A1).
4. Monte a tabela de preço justo com três prêmios (1, 2 e 3 pontos) e três proventos (o recorrente, ele menos 5% e ele mais 5%) (A1, A2, A3).
5. Diga em que lugar da tabela cai o preço de hoje e o prêmio que ele entrega; calcule também o preço-teto de Bazin e explique em uma frase por que ele não é o seu preço justo (A2, A4, A5).

## Frase-resumo

> **Preço justo é o provento esperado dividido pelo CDI líquido mais o prêmio que você exige. O provento pesa mais que o prêmio, então ele tem de ser o recorrente; e o Bazin é filtro, não preço justo.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Prêmio exigido | quanto você quer ganhar acima do CDI líquido para aceitar o risco do fundo |
| Rendimento exigido | CDI líquido + prêmio exigido: o DY mínimo que você aceita |
| Preço justo | provento esperado de 12 meses ÷ rendimento exigido; o seu preço máximo, não uma verdade do mercado |
| Provento esperado | o que você projeta receber em 12 meses; de preferência o recorrente, não o último pagamento repetido |
| Tabela de preço justo | preços justos para vários prêmios (e proventos); mostra onde o preço de hoje cai |
| Preço-teto de Bazin | dividendo anual ÷ 6%; filtro de rendimento, não preço justo |
| Crescimento do provento | quanto o provento sobe por ano; com ele, preço = provento ÷ (taxa − crescimento) |
