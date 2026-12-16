# Aula 1.2 — Taxas equivalentes e ponto percentual

## Ficha técnica (documentação interna, não exibida ao aluno)

| Campo | Valor |
|---|---|
| Módulo | 1 · Juros, inflação e tempo |
| Duração-alvo | ~12,4 min de narração (≈ 2177 palavras a ~175 palavras/min; sem teto: o básico e depois a seção narrada "Aprofundando") |
| Objetivo | Ao final, o aluno converte uma taxa de um período para outro com a fórmula das taxas equivalentes (mês ↔ ano, ano → dia útil), diferencia taxa proporcional de equivalente e taxa nominal de efetiva, calcula a variação percentual de um valor e diferencia "subiu 2 pontos percentuais" de "subiu 2%", com pontos-base, usando a planilha. |
| Pré-requisito | Aula 1.1 (juros compostos, VF = VP × (1 + i)ⁿ) |
| Fontes (internas, não narradas) | Caderno `M3-renda-fixa-e-tesouro.md` §0 (item "ponto percentual": de 12,94% para 15,87% a taxa subiu 2,93 pontos, não 2,93%) e §5 (a mesma alta, no Prefixado 2031, de 23/10 para 26/10/2026, Tesouro Transparente) · aula 0.6 §3 (o mesmo caso, pelo preço: −10,0%) · ANBIMA C-Pro I v1.2, item 1.7 (via `08` §1) · CFA Investment Foundations (valor do dinheiro no tempo; `08` §1) · **base de 252 dias úteis**: B3, "Taxas de juros", programa de treinamento DI, https://www.b3.com.br/pt_br/produtos-e-servicos/negociacao/juros/programa-de-treinamento-di/02-taxas-de-juros.htm (lido 2026-12-15: "taxas de juros são baseadas em um ano de 252 dias úteis composto por 12 meses de 21 dias úteis… Este formato se aplica à taxa Selic e a taxa DI") · **Selic meta 14,75% → 15,00% em 19/06/2025**: BCB/SGS série 432, https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados?formato=json&dataInicial=15/06/2025&dataFinal=20/06/2025 (lido 2026-12-15) · Selic 13,75% (Copom 283, 09/12/2026) e CDI 13,65% (`02` §0) · **IPCA 12 meses**: 4,26% em dez/2025 e 4,82% em nov/2026, BCB/SGS série 13522, https://api.bcb.gov.br/dados/serie/bcdata.sgs.13522/dados?formato=json&dataInicial=01/01/2025&dataFinal=31/12/2026 (lido 2026-12-15) · regra de capitalização "nominal × efetiva": matemática financeira padrão [análise] · dias úteis de out/2026 (21) e nov/2026 (19, feriados nacionais de 02/11 e 20/11) contados no calendário [conta nossa] |
| Caso real | Três variações reais, cada uma lida em ponto e em por cento: a Selic de 15% (jun/2025) para 13,75% (dez/2026): −1,25 ponto, −8,3%; a taxa do Prefixado 2031 de 12,94% para 15,87% num fim de semana de eleição (23→26/10/2026): +2,93 pontos, +22,6%; o IPCA em 12 meses de 4,26% (dez/2025) para 4,82% (nov/2026): +0,56 ponto, +13,1%. |
| Teste da aula | 3 perguntas, opcional, no final; nunca bloqueia o avanço; cada pergunta aponta a seção que a responde; banco completo em `banco-de-perguntas.md` |
| Status do roteiro | v1, rascunho |
| Mudanças | v1 (2026-12-15): primeira versão. Traz o item "ponto percentual" do caderno M3 §0 (12,94% → 15,87%, 2,93 pontos). A leitura de "% do CDI" fica para a aula 2.3 (GRADE). Decisões aplicadas por recomendação (dono avalia): D6 ("Com a IA"), D7 ("Da prática" [análise]). · 2026-12-15: ordem Da prática → Aprofundando → Com a IA; Com a IA vira demonstração (IA1 básico, IA2 aprofundando) |
| Produção | não produzida (fase de conteúdo, sem mídia) |

---

## Roteiro

> Formato: **NARRAÇÃO** é o texto que vai para a voz. **TELA** é o que a animação mostra.

### 1. Abertura (≈ 25 s)

**TELA:** uma manchete: "Selic cai de 15% para 13,75%". Duas bolhas de fala: "caiu 1,25%" e "caiu 8,3%". Um ponto de interrogação entre elas. Depois, um anúncio: "rende 1% ao mês, ou 12% ao ano".

**NARRAÇÃO:**
A taxa básica de juros do país estava em quinze por cento ao ano e foi para treze vírgula setenta e cinco. Ela caiu um vírgula vinte e cinco por cento, ou oito vírgula três por cento? As duas frases aparecem no noticiário, e só uma está certa do jeito que foi dita.
E aquele anúncio, "um por cento ao mês, ou doze por cento ao ano": certo ou errado? Esta aula resolve as duas perguntas.

### 2. O conceito: taxas equivalentes e ponto percentual (≈ 2 min)

**TELA:** duas linhas do tempo de um ano. Na de cima, "1% ao mês", doze passos pequenos, cada um sobre o saldo anterior. Na de baixo, "12,68% ao ano", um passo só. As duas terminam em "R$ 1.126,83". Rótulo: "taxas equivalentes: levam ao mesmo valor no mesmo prazo". A fórmula: "(1 + taxa ao ano) = (1 + taxa ao mês)¹²".

**NARRAÇÃO:**
Duas taxas são **equivalentes** quando levam o mesmo dinheiro ao mesmo valor no mesmo prazo, só que contadas em períodos diferentes.
Na aula passada, mil reais a um por cento ao mês viraram mil, cento e vinte e seis e oitenta e três em doze meses. Uma taxa ao ano que leva mil reais a esse mesmo valor é doze vírgula sessenta e oito por cento. Então um por cento ao mês e doze vírgula sessenta e oito ao ano são taxas equivalentes.
A conta vem dos juros compostos: um mais a taxa ao ano é igual a um mais a taxa ao mês, elevado a doze. Para ir do mês para o ano, você eleva a doze. Para ir do ano para o mês, faz o caminho de volta: eleva a um doze avos. Você já viu as duas contas, numa versão curta, na aula de dívidas.
O anúncio da abertura, então, está errado. Doze por cento é um por cento vezes doze. Essa conta tem nome: **taxa proporcional**. Ela só vale nos juros simples. Com juros compostos, que é como o dinheiro rende, um por cento ao mês equivale a doze vírgula sessenta e oito ao ano.

**TELA:** um termômetro com "15,00%" descendo para "13,75%". Duas réguas ao lado. Régua 1, "diferença: 15,00 − 13,75 = 1,25 ponto percentual (p.p.)". Régua 2, "variação: 13,75 ÷ 15,00 − 1 = −8,3%".

**NARRAÇÃO:**
Agora a Selic. Quando uma **taxa** muda, existem duas formas de medir a mudança.
A primeira é a diferença entre as duas taxas: quinze menos treze vírgula setenta e cinco dá um vírgula vinte e cinco. Isso se chama **ponto percentual**. A Selic caiu um vírgula vinte e cinco ponto percentual.
A segunda é a variação em relação à taxa antiga: treze vírgula setenta e cinco dividido por quinze, menos um. Dá menos oito vírgula três por cento. A Selic caiu oito vírgula três por cento do valor que tinha.
As duas estão certas, mas dizem coisas diferentes. Por isso a regra: quando o assunto é uma taxa, a mudança se diz em **pontos**. "Caiu um vírgula vinte e cinco ponto." Dizer "caiu um vírgula vinte e cinco por cento" está errado: soa como uma queda de um vírgula vinte e cinco por cento sobre os quinze.

### 3. Exemplo real: três mudanças de taxa, em ponto e em por cento (≈ 1 min 15 s)

**TELA:** uma tabela de três linhas, com colunas "de", "para", "em pontos", "em %". "Selic (Banco Central): 15,00% em jun/2025 → 13,75% em dez/2026 · −1,25 p.p. · −8,3%". "Taxa do Tesouro Prefixado 2031 (Tesouro Transparente): 12,94% em 23/10/2026 → 15,87% em 26/10/2026 · +2,93 p.p. · +22,6%". "IPCA em 12 meses (Banco Central): 4,26% em dez/2025 → 4,82% em nov/2026 · +0,56 p.p. · +13,1%".

**NARRAÇÃO:**
Três casos reais, lidos dos dois jeitos.
A Selic. Em junho de 2025, o Banco Central subiu a taxa básica para quinze por cento ao ano. Em dezembro de 2026, ela estava em treze vírgula setenta e cinco. Caiu um vírgula vinte e cinco ponto, ou oito vírgula três por cento.
A taxa do Tesouro Prefixado com vencimento em 2031, que você viu na aula de objetivos e prazos. No fim de semana da eleição de 2026, ela foi de doze vírgula noventa e quatro para quinze vírgula oitenta e sete por cento ao ano. Subiu dois vírgula noventa e três pontos. Em variação, subiu vinte e dois vírgula seis por cento. Foi esse salto da taxa que fez o preço do título cair dez por cento naquele dia. Por que taxa sobe e preço cai é assunto do módulo dois.
E a inflação em doze meses. Em dezembro de 2025, quatro vírgula vinte e seis por cento. Em novembro de 2026, quatro vírgula oitenta e dois. Subiu zero vírgula cinquenta e seis ponto. Em variação, treze por cento.
Repare como o mesmo fato soa diferente. "A inflação subiu meio ponto" parece pouco. "A inflação subiu treze por cento" parece muito. Os dois números estão certos. Quem escolhe qual dizer, às vezes, escolhe o efeito que quer causar.

### 4. O que você abre mão (≈ 20 s)

**TELA:** uma calculadora ao lado de uma conta de cabeça "1% × 12 = 12%". A calculadora mostra "12,68%". Rótulo: "a conta certa dá um passo a mais".

**NARRAÇÃO:**
A conta certa custa um passo a mais. Multiplicar por doze é rápido e cabe de cabeça; elevar a doze precisa de calculadora ou planilha. Para taxas baixas e prazos curtos, a diferença é pequena, e a aproximação pode servir para uma ideia rápida. Para decidir, e para taxas altas como as de dívida, use sempre a conta equivalente.

### 5. Da prática (≈ 15 s)

**TELA:** um cartão "[análise]": "ao ler uma notícia de juros, traduza: quanto em pontos? quanto em %? em que período?".

**NARRAÇÃO:**
Um conselho, raciocínio nosso: toda vez que ler uma notícia sobre juros ou inflação, faça três perguntas. A mudança foi de quantos pontos? Quanto isso é em por cento? E a taxa é ao mês, ao ano ou ao dia? Quem faz essas três perguntas não se deixa levar pela manchete.

### 6. Aprofundando (≈ 5 min 55 s)

**TELA:** o rótulo "Até aqui: o básico" se apaga e entra "Aprofundando". Cinco cartões: "A1 · converter qualquer período", "A2 · o ano de 252 dias úteis", "A3 · taxa nominal × taxa efetiva", "A4 · variação percentual, pontos-base e as quedas", "A5 · na planilha, e as crenças erradas".

**NARRAÇÃO:**
Até aqui, o básico: taxas equivalentes levam ao mesmo valor no mesmo prazo, e a conversão usa potência, não multiplicação; mudança de taxa se diz em pontos percentuais. Agora, vamos aprofundar em cinco partes. A conversão entre quaisquer períodos. O ano de duzentos e cinquenta e dois dias úteis, que é como o Brasil conta os juros. Taxa nominal e taxa efetiva. A variação percentual, os pontos-base e a matemática das quedas. E como fazer tudo na planilha, com as crenças erradas.

#### A1 — Converter qualquer período

**TELA:** a fórmula geral: "taxa no período novo = (1 + taxa no período velho)^(período novo ÷ período velho) − 1". Quatro conversões resolvidas: "2% ao mês → ao ano: 1,02¹² − 1 = 26,82%"; "13,65% ao ano → ao mês: 1,1365^(1/12) − 1 = 1,07%"; "13,65% ao ano → ao semestre: 1,1365^(6/12) − 1 = 6,61%"; "18% ao ano → ao mês: 1,18^(1/12) − 1 = 1,39% (e não 1,5%)".

**NARRAÇÃO:**
A regra geral serve para qualquer período. Pegue um mais a taxa que você tem, eleve à fração "período novo dividido pelo período velho", e tire um.
Do mês para o ano, o período novo tem doze meses: eleva a doze. Dois por cento ao mês dão vinte e seis vírgula oitenta e dois por cento ao ano.
Do ano para o mês, o período novo é um doze avos do ano: eleva a um doze avos. O CDI de treze vírgula sessenta e cinco por cento ao ano equivale a um vírgula zero sete por cento ao mês.
Do ano para o semestre, eleva a seis doze avos, que é um meio. O mesmo CDI dá seis vírgula sessenta e um por cento por semestre.
E uma armadilha: dezoito por cento ao ano não são um vírgula cinco por cento ao mês. São um vírgula trinta e nove. Dividir por doze dá a taxa proporcional, de novo. Na volta, ela exagera a taxa mensal; na ida, subestima a anual.
Um teste para saber se a conversão saiu certa: a taxa anual equivalente é sempre um pouco maior que a mensal vezes doze. Se deu igual, você multiplicou; se deu menor, inverteu a conta.

#### A2 — O ano de 252 dias úteis

**TELA:** um calendário de um ano com os fins de semana e feriados apagados; contador "252 dias úteis = 12 meses de 21". A fórmula: "taxa ao dia útil = (1 + taxa ao ano)^(1/252) − 1". Exemplo: "CDI 13,65% ao ano → 0,0508% por dia útil"; "21 dias úteis: 1,1365^(21/252) − 1 = 1,07%". Depois, "out/2026: 21 dias úteis → 1,07% · nov/2026: 19 dias úteis (feriados 2 e 20/11) → 1,1365^(19/252) − 1 = 0,97%". Rodapé: "Selic e CDI: base 252 (B3)".

**NARRAÇÃO:**
No Brasil, as taxas de juros de referência, a Selic e o CDI, são ditas ao ano, mas contadas em **dias úteis**: o ano tem duzentos e cinquenta e dois dias úteis, como se fossem doze meses de vinte e um. O dinheiro rende só nos dias úteis. É assim que a B3, a bolsa brasileira, descreve a conta.
Para achar quanto rende num dia útil, use a mesma regra: eleve a um duzentos e cinquenta e dois avos. O CDI de treze vírgula sessenta e cinco por cento ao ano rende cerca de zero vírgula zero cinco por cento por dia útil.
E para um prazo de vinte e um dias úteis, eleve a vinte e um duzentos e cinquenta e dois avos, que é o mesmo que um doze avos: um vírgula zero sete por cento, igual ao mês da conta anterior.
Na vida real, um mês pode ter vinte, vinte e dois ou vinte e três dias úteis. Por isso o CDI no mês varia, mesmo com a taxa anual parada: um mês cheio de feriados rende menos. Você viu isso na aula passada: o CDI de novembro de 2026 rendeu zero vírgula noventa e sete por cento, menos que o um vírgula zero sete de outubro. Outubro teve vinte e um dias úteis; novembro, com dois feriados, teve dezenove. Um vírgula um três seis cinco elevado a dezenove duzentos e cinquenta e dois avos dá exatamente os zero vírgula noventa e sete.

#### A3 — Taxa nominal × taxa efetiva

**TELA:** um contrato com a frase "taxa de 12% ao ano, capitalizada mensalmente". Uma seta: "capitalizada mensalmente = os juros entram na base todo mês". A conta: "12% ÷ 12 = 1% ao mês → 1,01¹² − 1 = 12,68% ao ano efetiva". Rótulo: "nominal: o número do contrato · efetiva: o que você paga ou recebe de verdade".

**NARRAÇÃO:**
Às vezes um contrato diz assim: "doze por cento ao ano, capitalizada mensalmente". Essa frase esconde duas taxas.
Os doze por cento são a **taxa nominal**: um número de referência. "Capitalizada mensalmente" quer dizer que os juros entram na base todo mês, a uma taxa que é a nominal dividida por doze: um por cento ao mês.
E um por cento ao mês, com juros compostos, é doze vírgula sessenta e oito por cento ao ano. Essa é a **taxa efetiva**: o que você paga ou recebe de verdade.
Regra prática: quando aparecer a palavra "capitalizada", calcule a taxa do período de capitalização, dividindo, e depois a efetiva, elevando. E para comparar duas ofertas, compare sempre as efetivas, no mesmo período. É por isso que o Custo Efetivo Total da aula de dívidas, o CET, tem a palavra "efetivo" no nome.

#### A4 — Variação percentual, pontos-base e a matemática das quedas

**TELA:** a fórmula "variação = valor novo ÷ valor antigo − 1". Três quadros. "Pontos-base: 1 ponto percentual = 100 pontos-base; 0,25 p.p. = 25 pontos-base". "Sobe 10% e cai 10%: 100 → 110 → 99 = −1%". "Cai 50%: 100 → 50; para voltar a 100: +100%".

**NARRAÇÃO:**
Para medir a mudança de qualquer valor, um preço, uma cota, um saldo, a conta é sempre a mesma: o valor novo dividido pelo antigo, menos um. É a variação percentual.
Para mudanças pequenas de taxa, o mercado usa uma unidade ainda menor: o **ponto-base**. Um ponto percentual tem cem pontos-base. Quando você lê que o Banco Central mexeu a Selic em vinte e cinco pontos-base, são zero vírgula vinte e cinco ponto percentual.
E duas consequências da variação percentual que surpreendem quase todo mundo.
Primeira: subir dez por cento e depois cair dez por cento não te deixa no mesmo lugar. Cem viram cento e dez; cento e dez menos dez por cento viram noventa e nove. Você perdeu um por cento. As variações se multiplicam, como os juros: um vírgula um vezes zero vírgula nove.
Segunda: depois de uma queda, a volta precisa ser maior que a queda. Um investimento que caiu cinquenta por cento precisa subir cem por cento para voltar ao valor inicial. Cem viram cinquenta; para cinquenta virar cem, é preciso dobrar.
É por isso que evitar grandes quedas importa tanto para quem investe. O módulo de risco volta a esse ponto.

#### A5 — Na planilha, e as crenças erradas

**TELA:** uma planilha. "=(1+2%)^12-1" → 26,82%. "=(1+13,65%)^(1/12)-1" → 1,07%. "=(1+13,65%)^(1/252)-1" → 0,0508%. "=13,75%-15%" → −1,25% com a etiqueta "isto é ponto, não %". "=13,75%/15%-1" → −8,3%. Depois, três frases que ganham ✗: "taxa mensal × 12 = anual", "a Selic subiu 0,5%", "subiu 10% e caiu 10%, fiquei igual".

**NARRAÇÃO:**
Na planilha, cada conversão é uma linha. Mês para ano: abre parênteses, um mais a taxa, fecha parênteses, acento circunflexo, doze, menos um. Ano para mês: o mesmo, com acento circunflexo, abre parênteses, um dividido por doze, fecha parênteses. Ano para dia útil: um dividido por duzentos e cinquenta e dois.
Um cuidado com a planilha: se você subtrair duas taxas formatadas com porcentagem, ela mostra o resultado com o sinal de porcento, por exemplo menos um vírgula vinte e cinco por cento. Mas aquilo é uma diferença de taxas: são pontos percentuais. Para a variação em por cento, divida uma pela outra e tire um.
E as três crenças erradas desta aula.
"Taxa mensal vezes doze é a anual." Só nos juros simples. Com juros compostos, eleve a doze.
"A Selic subiu meio por cento." Quando uma taxa muda, a mudança se diz em pontos: subiu meio ponto, ou cinquenta pontos-base.
"Subiu dez e caiu dez, fiquei igual." Ficou um por cento abaixo. As variações se multiplicam.

### 7. Com a IA (≈ 1 min 50 s)

#### IA1 — o básico com a IA

**TELA:** um cartão "peça à IA": "Converta 1% ao mês para ao ano e explique a diferença entre taxa proporcional e equivalente. E: a Selic foi de 15% para 13,75% ao ano; quanto ela caiu?" Um cartão "a IA devolveu" (exemplo): "1% ao mês equivale a 12,68% ao ano (1,01¹² − 1); a proporcional seria 12%. A Selic caiu 1,25%." Um cartão "confira": "conversão com potência ✓"; "'caiu 1,25%' ✗: caiu 1,25 ponto percentual, ou ≈ 8,3%".

**NARRAÇÃO:**
Agora, a aula feita com um assistente de IA. Primeiro, o básico. Peça que a IA converta um por cento ao mês para ao ano, explique a diferença entre taxa proporcional e equivalente, e diga quanto a Selic caiu de quinze para treze vírgula setenta e cinco.
Uma resposta típica: doze vírgula sessenta e oito por cento ao ano, porque se eleva a doze; os doze por cento seriam a proporcional. Confira com a seção dois: certo.
E depois: "a Selic caiu um vírgula vinte e cinco por cento". Aqui ela trocou as unidades. Mudança de taxa se diz em pontos: caiu um vírgula vinte e cinco ponto percentual. Em por cento, caiu uns oito vírgula três. Num texto sobre juros, essa troca muda o sentido. Peça que ela diga a mudança das duas formas, em pontos e em por cento.

#### IA2 — aprofundando com a IA

**TELA:** um cartão "peça à IA": "Converta o CDI de 13,65% ao ano para ao mês e por dia útil, e calcule a taxa efetiva de '12% ao ano, capitalizada mensalmente'." Resposta de exemplo: "13,65% ÷ 12 = 1,14% ao mês; ÷ 365 = 0,037% ao dia. Taxa efetiva: 12% ao ano." Três erros que ganham ✗: "dividiu por 12: taxa proporcional (certo: 1,1365^(1/12) − 1 ≈ 1,07%)", "contou 365 dias corridos (o CDI usa 252 dias úteis: ≈ 0,05% por dia útil)", "efetiva = nominal (certo: 1,01¹² − 1 = 12,68%)".

**NARRAÇÃO:**
Agora, aprofundando. Aplique as partes A um a A três: peça o CDI de treze vírgula sessenta e cinco por cento ao ano convertido para ao mês e por dia útil, e a taxa efetiva de "doze por cento ao ano, capitalizada mensalmente".
Os erros típicos deste nível. Ela divide a taxa anual por doze, um vírgula catorze ao mês: a taxa proporcional no lugar da equivalente. O certo é elevar a um doze avos: um vírgula zero sete. Ela também pode fazer o contrário, multiplicar a mensal por doze.
Ela divide por trezentos e sessenta e cinco dias corridos, quando a Selic e o CDI contam duzentos e cinquenta e dois dias úteis: uns zero vírgula zero cinco por cento por dia útil.
E ela diz que a efetiva é a própria nominal, doze por cento. Pela parte A três, um por cento ao mês, capitalizado, dá doze vírgula sessenta e oito ao ano.
Use o teste da parte A um: a anual equivalente é sempre um pouco maior que a mensal vezes doze.

### 8. Fechamento (≈ 25 s)

**TELA:** a frase-resumo aparece sozinha.

**NARRAÇÃO:**
Resumindo: para mudar o período de uma taxa, eleve, não multiplique; um mais a taxa ao ano é igual a um mais a taxa ao mês, elevado a doze. E quando uma taxa muda, a diferença se diz em pontos percentuais; a variação em por cento é outra coisa.
Na próxima aula, a outra metade do título deste módulo: a inflação, quem mede e o que ela faz com o seu dinheiro.

---

## Teste da aula (opcional, para se autoavaliar)

> No final da aula, depois do fechamento. É opcional: serve para consolidar o que você viu e se autoavaliar, se quiser. Responder ou acertar não é obrigatório e não bloqueia a próxima aula. Se errar alguma, o ponteiro diz o trecho do roteiro que responde a ela.

1. Uma conta digital paga 0,95% ao mês e um CDB paga 12% ao ano. Qual rende mais? *(→ §2, A1)*
2. Uma notícia diz: "o Copom subiu a Selic de 10,50% para 11,25%, alta de 0,75%". O que está impreciso? Diga a mudança em pontos, em pontos-base e em por cento. *(→ §2, A4)*
3. Uma cota de fundo caiu 20% num ano. Quanto ela precisa subir para voltar ao valor de antes? *(→ A4)*

<details><summary>Respostas</summary>

1. 0,95% ao mês equivale a 1,0095¹² − 1 ≈ **12,02% ao ano**, um pouco acima dos 12%. (Do outro lado: 12% ao ano ≈ 0,949% ao mês.) Rendem quase igual; a conta digital ganha por pouco, antes de olhar imposto e risco. (§2, A1)
2. A mudança de uma taxa se diz em pontos: subiu **0,75 ponto percentual**, ou **75 pontos-base**. Em por cento, a alta foi de 11,25 ÷ 10,50 − 1 ≈ **7,1%**. (§2, A4)
3. Se caiu 20%, vale 0,8 do que valia. Para voltar: 1 ÷ 0,8 − 1 = **25%**. A volta precisa ser maior que a queda. (A4)
</details>

> Mais perguntas, com gabarito comentado, no banco da aula: `banco-de-perguntas.md`.

---

## Exercício (≈ 20 min, fora do vídeo)

1. Numa planilha, monte três linhas de conversão (A1, A5): uma taxa ao mês para ao ano, uma taxa ao ano para ao mês e uma taxa ao ano para ao dia útil (A2). Use a taxa de um investimento ou de uma dívida que você tenha, ou o CDI de hoje (série 4389 do SGS, caminho da aula 0.1 A2).
2. Procure uma notícia recente sobre a Selic ou a inflação. Escreva a mudança das duas formas: em pontos percentuais e em por cento (§2, A4). A notícia usou a palavra certa?
3. Se tiver um contrato com "taxa capitalizada mensalmente", calcule a taxa efetiva ao ano (A3).

Os seus números ficam com você.

## Frase-resumo

> **Para mudar o período de uma taxa, eleve, não multiplique: (1 + ao ano) = (1 + ao mês)¹². Quando uma taxa muda, a diferença se diz em pontos percentuais; a variação em % é outra medida.**

## Glossário da aula

| Termo | Em uma linha |
|---|---|
| Taxas equivalentes | taxas de períodos diferentes que levam ao mesmo valor no mesmo prazo, com juros compostos |
| Taxa proporcional | a taxa dividida ou multiplicada pelo número de períodos (1% × 12 = 12%); só vale nos juros simples |
| Ponto percentual (p.p.) | a diferença entre duas taxas: de 15% para 13,75% = −1,25 p.p. |
| Ponto-base | um centésimo de ponto percentual: 0,25 p.p. = 25 pontos-base |
| Variação percentual | valor novo ÷ valor antigo − 1 |
| Dia útil (base 252) | o ano dos juros de referência no Brasil (Selic, CDI): 252 dias úteis, 12 meses de 21 |
| Taxa nominal | o número de referência de um contrato ("12% ao ano, capitalizada mensalmente") |
| Taxa efetiva | o que se paga ou recebe de verdade no período, com juros compostos |
| Capitalização | o momento em que os juros entram na base (todo mês, todo dia útil…) |
| Selic | a taxa básica de juros do país, definida pelo Copom do Banco Central; o módulo 2 explica |
