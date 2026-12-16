# Aula 17.5 — Correlação: por que diversificar reduz risco

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 17 · Estratégias e composição de carteiras |
| Duração-alvo | ~10,0 min de narração (≈ 1.742 palavras a ~175 palavras/min; sem teto: o básico, a seção narrada "Aprofundando" e a demonstração "Com a IA") |
| Objetivo | Ao final, o aluno explica a **correlação** (de −1 a +1: o quanto dois investimentos andam juntos), calcula-a na mão com poucos meses e na planilha (CORREL), calcula a **volatilidade de uma carteira de dois ativos** pela fórmula (pesos, volatilidades e correlação), mostra com os casos +1, 0 e −1 por que o risco da carteira só é a média dos riscos quando a correlação é +1, e lê os limites: a correlação muda com o período e tende a subir nos meses ruins, e 22 meses são poucos pontos. Não ensina retorno ajustado ao risco nem a fronteira (aulas próprias do módulo). |
| Pré-requisito | Aula 17.4 (retorno da carteira, pesos, acumular e anualizar → aula 17.4 §2, A1, A3); aula 2.7 (desvio padrão e volatilidade, mensal × anual, DESVPAD.A, √12 → aula 2.7 A1, A2, A3; onde achar as séries → aula 2.7 A5); usa a correlação vista de passagem no beta (→ aula 12.6 A3), o arquivo de cotações da B3 (→ aula 4.5 A3), o ETF por dentro (→ aula 11.7 A4), o dia do IFIX (→ aula 6.11 §3) e o câmbio na conta em reais (→ aula 13.1 A1) |
| Fontes (internas, não narradas) | GRADE 17.5 ("explicar correlação e por que diversificar reduz risco"; C-Pro I 4; "a escrever (novo)") · `08-trilha-do-curso.md` §1 (C-Pro I: "risco e carteiras 20%") · promessas: aula 2.7 (fichas e A5: "módulo 17: a volatilidade de uma carteira (17.5)"), aula 12.6 A3 e módulo 12 README ("a correlação, que a GRADE só ensina em 17.5, é explicada na hora na 12.6 A3") · **carteira histórica do M17**: B3 COTAHIST 2025 e 2026 (fechamento do último pregão de cada mês: BOVA11, IVVB11, XFIX11), https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2025.ZIP e https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A2026.ZIP; BCB/SGS 4391 (CDI) e PTAX venda (dólar), https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lidos 2026-12-16) · 22 retornos mensais, fev/2025–nov/2026 (retorno de preço da cota): volatilidade mensal BOVA11 5,03%, IVVB11 3,99%, XFIX11 2,06%; anual 17,43%, 13,82%, 7,12%; correlação BOVA11×IVVB11 −0,61 (1ª metade −0,55; 2ª −0,68), BOVA11×XFIX11 +0,54 (0,46 → 0,74), BOVA11×dólar −0,61, XFIX11×IVVB11 −0,46 (−0,73 → −0,29); 50/50 BOVA11+IVVB11: volatilidade 2,06% ao mês, 7,12% ao ano, acumulado +31,58%; 50/50 BOVA11+XFIX11: 3,19% ao mês, 11,07% ao ano; C1 (50 CDI/30 XFIX11/20 BOVA11): 4,96% ao ano, out/2026 −2,27%, 22 meses +29,09%; C2 (40/25/15 + 20 IVVB11): 3,09% ao ano, out/2026 −0,88%, +26,85%; out/2026: BOVA11 −10,15%, XFIX11 −2,57%, IVVB11 +4,28%, dólar +4,64% · tudo **[análise]**, conta nossa · a explicação "o IVVB11 sobe quando o real cai" é **[análise]** (correlação não prova causa) · Da prática: **[análise]** |
| Caso real | **Dois pares de ETFs em 22 meses (fev/2025–nov/2026).** O ETF do Ibovespa e o ETF do S&P 500 em reais tiveram correlação de −0,61: metade em cada um oscilou 7,1% ao ano, menos que qualquer um dos dois sozinho (17,4% e 13,8%). O ETF do Ibovespa e o do IFIX tiveram +0,54, e a correlação subiu para 0,74 na segunda metade. Em outubro de 2026, a carteira C2, que troca parte da C1 pelo ETF do S&P 500, caiu 0,88% enquanto a C1 caiu 2,27%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-16): primeira versão (GRADE: "a escrever (novo)"). **Promessas cumpridas:** aula 2.7 (a volatilidade de uma carteira) → §2, A2; aula 12.6 A3 e módulo 12 README (a correlação explicada na hora; aqui, o ensino completo) → A1, A3, A4. **Decisões aplicadas por recomendação (dono avalia):** GRADE D6, D7; plano do M17: carteiras de referência C1 e C2; retorno ajustado ao risco não é nomeado nem calculado aqui. |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 20 s)

**TELA:** dois gráficos de linha que balançam muito, cada um com o rótulo "oscila ~17% ao ano" e "oscila ~14% ao ano". Os dois se sobrepõem numa terceira linha, quase reta: "metade em cada um: ~7% ao ano". Um ponto de interrogação.

**NARRAÇÃO:**
Dois investimentos que balançam muito. Você põe metade em cada um, e a carteira balança menos que qualquer um dos dois sozinho. Parece truque, mas é conta, e aconteceu com dois ETFs da bolsa brasileira nos últimos dois anos.
O nome do que faz isso é **correlação**. Nesta aula, o que ela é, como se calcula, e por que ela é a razão de diversificar.

### 2. O conceito: o risco da carteira não é a média dos riscos (≈ 1 min 50 s)

**TELA:** uma régua de −1 a +1. "+1 · andam juntos: quando um sobe, o outro sobe na mesma proporção". "0 · nenhuma relação: um não diz nada do outro". "−1 · andam ao contrário: quando um sobe, o outro cai". Embaixo, dois quadros: "retorno da carteira = média ponderada dos retornos (aula 17.4) · sempre"; "risco da carteira = média ponderada dos riscos · **só se a correlação for +1**". Rodapé: "risco = volatilidade, o desvio padrão dos retornos (aula 2.7)".

**NARRAÇÃO:**
A **correlação** é um número de menos um a mais um que diz o quanto dois investimentos sobem e descem juntos. Você já a viu de passagem no beta, na aula doze seis; aqui ela ganha o lugar dela.
Mais um: andam juntos, sempre na mesma direção. Zero: um não diz nada sobre o outro. Menos um: andam ao contrário, quando um sobe o outro cai.
Agora a ideia central da aula. Na aula anterior, o retorno da carteira era a média ponderada dos retornos, sempre. O **risco** da carteira, não. Risco, aqui, é a volatilidade da aula dois sete: o desvio padrão dos retornos.
O risco da carteira só é a média dos riscos quando a correlação é mais um, quando tudo anda junto. Abaixo disso, os movimentos se compensam em parte: um mês ruim de um coincide com um mês menos ruim, ou bom, do outro. E a carteira balança menos que a média.
É por isso que diversificar reduz risco. Não é ter muitos ativos. É juntar ativos que não andam juntos. O retorno fica na média; o risco fica abaixo dela. Essa diferença é a única coisa grátis da carteira, e ela depende inteira da correlação.

### 3. Exemplo real: dois pares de ETFs em 22 meses (≈ 1 min 40 s)

**TELA:** dois cartões, fev/2025 a nov/2026, 22 meses. "**Par 1 · ETF do Ibovespa (BOVA11) + ETF do S&P 500 em reais (IVVB11)** · volatilidade anual 17,4% e 13,8% · correlação **−0,61** · metade em cada: **7,1% ao ano**". "**Par 2 · ETF do Ibovespa + ETF do IFIX (XFIX11)** · 17,4% e 7,1% · correlação **+0,54** · metade em cada: **11,1% ao ano**". Embaixo, outubro de 2026: "BOVA11 −10,15% · XFIX11 −2,57% · IVVB11 +4,28%". E as duas carteiras do módulo: "C1 (50 CDI · 30 IFIX · 20 Ibovespa): 4,96% ao ano · out/2026 −2,27% · 22 meses +29,09%" × "C2 (40 · 25 · 15 + 20 S&P 500): 3,09% ao ano · out/2026 −0,88% · +26,85%". Rodapé: "B3, COTAHIST; BCB/SGS · retornos de preço da cota · conta nossa [análise] · casos de estudo, não recomendação".

**NARRAÇÃO:**
Os números reais, com vinte e dois meses de retornos mensais, de fevereiro de 2025 a novembro de 2026.
Primeiro par: o ETF do Ibovespa e o ETF do índice americano S&P 500, cotado em reais. Sozinhos, oscilaram dezessete e catorze por cento ao ano. A correlação entre eles foi de menos zero vírgula sessenta e um. Metade em cada um: sete por cento ao ano. Menos que qualquer um dos dois.
Segundo par: o ETF do Ibovespa e o ETF do IFIX. Correlação de mais zero vírgula cinquenta e quatro. Metade em cada um: onze por cento ao ano. Ainda abaixo da média dos dois, que seria doze e pouco, mas bem menos ganho.
Outubro de 2026 mostra o porquê: o ETF do Ibovespa caiu dez por cento, o do IFIX caiu dois e meio, e o do S&P 500 em reais subiu quatro.
E as carteiras do módulo. A C dois troca um pedaço da C um pelo ETF do S&P 500. Em outubro, a C um caiu dois vírgula vinte e sete por cento; a C dois, zero vírgula oitenta e oito. Nos vinte e dois meses, a volatilidade caiu de cinco para três por cento ao ano.

### 4. O que você abre mão (≈ 30 s)

**TELA:** uma balança, com os números da C1 e da C2. "C2: menos oscilação (3,09% × 4,96% ao ano) e menor queda em out/2026" × "C1: acumulou mais no período (+29,09% × +26,85%), porque o Ibovespa subiu muito". Um aviso: "o ativo que reduz o risco costuma ser o que foi mal quando o outro foi bem".

**NARRAÇÃO:**
O que você abre mão. O ativo que reduz o risco é, por definição, o que vai mal quando o outro vai bem. Nesse período, a bolsa brasileira subiu muito, e a C dois, mais estável, acumulou menos que a C um. Diversificar é aceitar que sempre haverá um pedaço da carteira indo pior que o resto.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "antes de pôr um ativo novo, calcule a correlação dele com o que você já tem; correlação alta = mais do mesmo".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: antes de pôr um ativo novo na carteira, calcule a correlação dele com o que você já tem. Se for alta, você não está diversificando; está comprando mais do mesmo com outro nome.

### 6. Aprofundando (≈ 6 min)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · a correlação: o que é e como se calcula", "A2 · o risco de dois ativos, passo a passo", "A3 · três casos: +1, 0 e −1", "A4 · a correlação muda: o mês ruim", "A5 · onde achar os dados, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: o risco da carteira fica abaixo da média quando a correlação é menor que um. Agora, cinco partes: a conta da correlação, a fórmula do risco de dois ativos, os três casos extremos, os limites, e onde achar os dados.

#### A1 — A correlação: o que é e como se calcula

**TELA:** uma tabela [exemplo], quatro meses. "A: +4, −2, +3, −1 · média 1". "B: −1, +3, +1, +1 · média 1". Colunas: "desvio de A: +3, −3, +2, −2" · "desvio de B: −2, +2, 0, 0" · "produto: −6, −6, 0, 0 → soma −12". Três passos: "1 · covariância = soma dos produtos ÷ (n − 1) = −12 ÷ 3 = −4". "2 · volatilidades (aula 2.7 A1): A = √(26 ÷ 3) ≈ 2,94 · B = √(8 ÷ 3) ≈ 1,63". "3 · correlação = covariância ÷ (vol. A × vol. B) = −4 ÷ (2,94 × 1,63) ≈ **−0,83**". A planilha: "=CORREL(B2:B5;C2:C5) → −0,83". Um gráfico de pontos ao lado, com os quatro meses descendo da esquerda para a direita.

**NARRAÇÃO:**
A conta da correlação tem três passos, e o primeiro é parecido com o do desvio padrão da aula dois sete. Vamos com quatro meses inventados.
O investimento A rendeu quatro, menos dois, três e menos um: média de um. O B rendeu menos um, três, um e um: média de um também.
**Passo um.** Para cada mês, o desvio de cada um em relação à sua média, e o produto dos dois desvios. Quando os dois estão acima da média, ou os dois abaixo, o produto é positivo: andaram juntos. Quando um está acima e o outro abaixo, é negativo. Aqui, os produtos somam menos doze. Divida por três, o número de meses menos um, como no desvio padrão: menos quatro. Esse número é a **covariância**.
**Passo dois.** A volatilidade de cada um, como na aula dois sete: dois vírgula nove quatro e um vírgula seis três.
**Passo três.** A correlação é a covariância dividida pelo produto das duas volatilidades: menos zero vírgula oitenta e três. Dividir pelas volatilidades é o que prende o número entre menos um e mais um.
Na planilha, uma função faz tudo: CORREL, com as duas colunas de retornos.

#### A2 — O risco de dois ativos, passo a passo

**TELA:** a fórmula grande: "variância da carteira = w₁² σ₁² + w₂² σ₂² + 2 · w₁ · w₂ · ρ · σ₁ · σ₂ · volatilidade = √variância". Legenda: "w = peso · σ = volatilidade · ρ = correlação". A conta do par 1, em volatilidade mensal: "0,25 × 5,03² + 0,25 × 3,99² + 2 × 0,5 × 0,5 × (−0,61) × 5,03 × 3,99" = "6,33 + 3,98 − 6,08 = 4,23" → "√4,23 ≈ **2,06% ao mês**" → "× √12 ≈ **7,1% ao ano** (aula 2.7 A3)". Ao lado, riscado: "média das volatilidades: (5,03 + 3,99) ÷ 2 = 4,51% ✗". Rodapé: "conferido com a série da carteira 50/50: desvio padrão de 2,06% ao mês ✓ · conta nossa [análise]".

**NARRAÇÃO:**
Agora a fórmula do risco de uma carteira de dois ativos. Ela tem três parcelas.
As duas primeiras são o risco de cada um sozinho: o peso ao quadrado vezes a volatilidade ao quadrado.
A terceira é a que importa: duas vezes os dois pesos, vezes a correlação, vezes as duas volatilidades. É a parcela da correlação. Quando a correlação é positiva, ela soma risco; quando é negativa, ela tira.
O resultado é a variância. A raiz quadrada dela é a volatilidade da carteira.
Com o par um, em volatilidade mensal: o ETF do Ibovespa oscilou cinco vírgula zero três por cento ao mês; o do S&P 500, três vírgula noventa e nove. Pesos de meio cada. As duas primeiras parcelas dão seis vírgula três três e três vírgula nove oito. A terceira, com a correlação negativa, dá menos seis vírgula zero oito. Total, quatro vírgula dois três. A raiz: dois vírgula zero seis por cento ao mês. Multiplique pela raiz de doze, como na aula dois sete: sete vírgula um por cento ao ano.
Conferimos com a série real da carteira meio a meio: o desvio padrão deu os mesmos dois vírgula zero seis. A média simples das volatilidades daria quatro e meio: mais que o dobro.

#### A3 — Três casos: correlação +1, 0 e −1

**TELA:** três barras, todas com 50% em cada ETF do par 1 e as volatilidades anuais 17,43% e 13,82%. "ρ = +1 → 15,6% (a média: nenhum ganho)". "ρ = 0 → 11,1%". "ρ = −1 → 1,8% (e com 44% no primeiro e 56% no segundo, zero)". Uma quarta barra, pontilhada: "ρ real = −0,61 → 7,1%". Uma curva desce da esquerda para a direita. Rodapé: "casos teóricos com as volatilidades reais [análise] · correlação −1 perfeita quase não existe".

**NARRAÇÃO:**
Para ver o papel da correlação, troque só ela e mantenha o resto: metade em cada ETF, com as volatilidades anuais reais.
**Correlação mais um.** A terceira parcela fica no máximo, e a carteira oscila quinze vírgula seis por cento ao ano, que é exatamente a média das duas. Nenhum ganho de diversificar.
**Correlação zero.** A terceira parcela some. A carteira oscila onze vírgula um.
**Correlação menos um.** A terceira parcela tira tudo o que pode: um vírgula oito por cento. Com quarenta e quatro por cento no primeiro e cinquenta e seis no segundo, o risco seria zero: um compensaria exatamente o outro.
A correlação real, de menos zero vírgula sessenta e um, deu sete vírgula um, entre os casos de zero e de menos um.
A regra que sai daqui: quanto menor a correlação, maior o ganho de diversificar. Correlação de menos um perfeita, na vida real, quase não existe; a teoria mostra o limite.

#### A4 — A correlação muda: o mês ruim

**TELA:** uma tabela "correlação, 1ª metade × 2ª metade dos 22 meses": "BOVA11 × XFIX11: 0,46 → 0,74" · "XFIX11 × IVVB11: −0,73 → −0,29" · "BOVA11 × IVVB11: −0,55 → −0,68". Um cartão "26/10/2026: IFIX −5,68%, os 97 fundos do índice em queda no mesmo dia (aula 6.11 §3)". Outro: "por que o S&P 500 em reais foi contra a bolsa brasileira? correlação do BOVA11 com o dólar: −0,61 · quando o real cai, o ETF em reais sobe (aula 13.1 A1) [análise]". Rodapé: "22 meses = 22 pontos: estimativa com muito ruído".

**NARRAÇÃO:**
Três limites, e eles importam mais do que a fórmula.
**Um: a correlação muda.** Divida os vinte e dois meses ao meio. Entre o ETF do Ibovespa e o do IFIX, a correlação foi de zero vírgula quarenta e seis para zero vírgula setenta e quatro. Entre o do IFIX e o do S&P 500, de menos zero vírgula setenta e três para menos zero vírgula vinte e nove. O número que você calcula é do passado.
**Dois: ela tende a subir nos dias ruins.** Em vinte e seis de outubro de 2026, os noventa e sete fundos do IFIX caíram juntos, como a aula seis onze mostrou. Ativos parecidos, que no dia a dia andam meio separados, andam juntos no susto. A diversificação falha um pouco justamente quando você mais precisa dela.
**Três: entenda a razão antes de confiar.** O ETF do S&P 500 é cotado em reais. Quando o Brasil vai mal, o real costuma cair, e o ETF em reais sobe. A correlação do ETF do Ibovespa com o dólar foi de menos zero vírgula sessenta e um. Essa é a nossa leitura, e a correlação sozinha não prova a causa; mas uma relação com motivo tende a durar mais que uma coincidência.
E vinte e dois meses são só vinte e dois pontos. Trate o número como estimativa.

#### A5 — Onde achar os dados, e as crenças erradas

**TELA:** um roteiro de planilha. "1 · Preços de fechamento do último pregão de cada mês: arquivo histórico da B3 (aula 4.5 A3) · CDI: SGS 4391 (aula 2.7 A5)". "2 · Retorno mensal = preço ÷ preço anterior − 1". "3 · =CORREL(retornos A; retornos B) · =DESVPAD.A(…) (aula 2.7 A2)". "4 · fórmula do A2, ou a coluna da carteira mês a mês e DESVPAD.A dela". Depois, quatro frases que ganham ✗: "'Diversificar é ter muitos ativos'" · "'Correlação negativa: quando um cai, o outro sempre sobe'" · "'O risco da carteira é a média dos riscos'" · "'A correlação que calculei vale para sempre'". Ao lado: "97 fundos caíram juntos" · "é tendência, não regra" · "só com ρ = +1" · "0,46 → 0,74".

**NARRAÇÃO:**
Onde achar os dados para fazer com a sua carteira. Os preços de fechamento do último pregão de cada mês estão no arquivo histórico da B3, como na aula quatro cinco. O CDI está no sistema de séries do Banco Central, como na aula dois sete. Calcule o retorno de cada mês, e use CORREL e DESVPAD.A. Para conferir a fórmula, monte a coluna da carteira mês a mês e tire o desvio padrão dela; os dois caminhos têm de bater.
E quatro crenças erradas.
"Diversificar é ter muitos ativos." Dez fundos imobiliários parecidos são quase um só: no dia vinte e seis de outubro, os noventa e sete do índice caíram juntos.
"Correlação negativa quer dizer que, quando um cai, o outro sempre sobe." É tendência, não regra; houve meses em que os dois ETFs do par um caíram juntos.
"O risco da carteira é a média dos riscos." Só com correlação mais um.
"A correlação que calculei vale para sempre." Ela mudou de zero quarenta e seis para zero setenta e quatro em menos de dois anos.

### 7. Com a IA (≈ 1 min 20 s)

**TELA:** uma janela de conversa com um assistente de IA, marcada "demonstração". Duas etiquetas: "IA1 · o básico com a IA" e "IA2 · aprofundando com a IA".

**NARRAÇÃO:**
Agora, com um assistente de IA ao lado. Primeiro, a correlação de dois ativos. Depois, o risco de uma carteira.

#### IA1 — o básico com a IA

**TELA:** o pedido: "[duas colunas de retornos mensais, mesmos meses] Calcule a correlação mostrando a covariância e as duas volatilidades. Diga o que o número significa e com quantos meses foi calculado". Confira: "usou os mesmos meses nas duas colunas ✓"; "correlação entre −1 e +1 ✓"; "calculou com preços em vez de retornos ✗ (A1, A5)"; "'correlação −0,6 prova que um protege o outro' ✗ (A4)".

**NARRAÇÃO:**
Dê à IA duas colunas de retornos mensais, dos mesmos meses, e peça a correlação mostrando a covariância e as volatilidades. Dois erros típicos: calcular com os preços em vez dos retornos, o que infla a correlação de quase tudo que sobe no tempo, e tratar o número como prova de proteção.

#### IA2 — aprofundando com a IA

**TELA:** o pedido: "Com volatilidades mensais de [σ₁] e [σ₂] e correlação [ρ], calcule a volatilidade mensal e anual de carteiras com 0%, 25%, 50%, 75% e 100% no primeiro ativo. Mostre a fórmula de dois ativos. Depois refaça com a correlação de [ρ + 0,3]". Confira: "a 50% bate com a conta do A2 ✓"; "anualizou com √12 ✓"; "fez a média ponderada das volatilidades ✗ (§2, A2)"; "esqueceu o 2 da terceira parcela ✗".

**NARRAÇÃO:**
No aprofundamento, peça a volatilidade de cinco combinações de pesos, mensal e anual, e depois repita com uma correlação mais alta, para ver o ganho sumir. Dois erros para pegar: a média ponderada das volatilidades, e a terceira parcela da fórmula sem o dois.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha. Depois, a ponte: "próxima aula: risco sistemático × específico, e o CAPM de novo".

**NARRAÇÃO:**
Resumindo: o retorno da carteira é a média dos retornos, mas o risco só é a média dos riscos quando tudo anda junto; quanto menor a correlação, mais a carteira oscila abaixo da média. E a correlação muda, e sobe nos dias ruins.
Na próxima aula: quanto risco sai a cada ativo que você acrescenta, e qual risco nenhuma diversificação tira.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Dois ativos oscilam 6% e 4% ao mês, com correlação de 0,2. Qual a volatilidade mensal de uma carteira com 50% em cada? *(→ A2)*
2. Com os mesmos ativos, qual seria a volatilidade se a correlação fosse +1? E −1? *(→ A3)*
3. Você calculou correlação de −0,5 entre dois ativos com 18 meses de dados. Cite dois motivos para não contar com ela como garantia. *(→ A4)*

<details><summary>Respostas</summary>

1. 0,25 × 36 + 0,25 × 16 + 2 × 0,25 × 0,2 × 6 × 4 = 9 + 4 + 2,4 = 15,4 → √15,4 ≈ **3,92% ao mês** (a média seria 5%). (A2)
2. +1: (6 + 4) ÷ 2 = **5%** (a média); −1: |0,5 × 6 − 0,5 × 4| = **1%**. (A3)
3. A correlação muda com o período; tende a subir nos dias ruins; 18 meses são poucos pontos (estimativa com ruído); correlação não prova causa. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 45 min, fora do vídeo) — o exercício do módulo, parte 5

1. Escolha dois investimentos da sua carteira, ou dois ETFs, e baixe os preços de fechamento do último pregão de cada mês dos últimos 24 meses no arquivo histórico da B3 (A5; aula 4.5 A3).
2. Calcule os retornos mensais, a volatilidade de cada um (DESVPAD.A) e a correlação (CORREL).
3. Calcule a volatilidade de uma carteira 50/50 pela fórmula do A2 e confira com o desvio padrão da coluna da carteira.
4. Repita a correlação com só a primeira e só a segunda metade dos meses (A4). Anote se mudou, e quanto.

## Frase-resumo

> **O retorno da carteira é a média dos retornos; o risco só é a média dos riscos quando tudo anda junto. Quanto menor a correlação, mais a carteira oscila abaixo da média — e a correlação muda, e sobe nos dias ruins.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Correlação (ρ) | número de −1 a +1 que diz o quanto dois investimentos sobem e descem juntos |
| Covariância | média dos produtos dos desvios dos dois em relação às suas médias (÷ n − 1) |
| CORREL | função da planilha que dá a correlação de duas colunas |
| Volatilidade de dois ativos | √(w₁²σ₁² + w₂²σ₂² + 2·w₁·w₂·ρ·σ₁·σ₂) |
| Diversificar | juntar ativos que não andam juntos, para o risco ficar abaixo da média |
| Correlação instável | a correlação muda com o período e tende a subir nos dias ruins |
